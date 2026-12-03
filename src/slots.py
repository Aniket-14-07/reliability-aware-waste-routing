"""Option 1 (decision D15): published collection slots under day-to-day uncertainty.

Why: in the real area, travel is only ~6% of an auto tipper's working time (M2 stress test), so
traffic alone cannot make households late against the 06:30-11:00 window. What residents feel is
WHEN the tipper comes ("arrival times are inconsistent", Deccan Herald). So each plan publishes a
collection SLOT of fixed width W per collection point, and we ask how often the truck keeps it.

Day-to-day uncertainty (one scenario = one working day), all mean-1 or mean-preserving:
  start delay   d_v  ~ Uniform(0, U)            per truck   (contract start 06:30 vs reported 07:30)
  service       s_i * xi_v * eta_i              xi_v = truck-day factor (crew size, absenteeism)
                                                eta_i = point factor (households not ready, etc.)
                                                both lognormal, mean 1, CV c_truck / c_point
  travel        base_ij * F_j                   city x ward lognormal factors (src/traffic.py)

Rules (decision D4 kept): if the truck reaches a point before its slot opens it WAITS;
the point is ON TIME if service starts no later than the slot end. Minutes late = max(0, start - slot end).

Common random numbers: every plan is scored on the SAME scenarios; truck v of every plan gets the
same (d_v, xi_v). TRAIN scenarios are used to set slots / choose parameters, TEST to score (D7).
"""
from dataclasses import dataclass

import numpy as np

from src.traffic import make_scenarios


def _lognormal_cv(rng, cv, size):
    """Lognormal with mean 1 and coefficient of variation cv."""
    if cv <= 0:
        return np.ones(size)
    s = np.sqrt(np.log(1 + cv ** 2))
    return rng.lognormal(mean=-s ** 2 / 2, sigma=s, size=size)


@dataclass
class Uncertainty:
    start_delay_max: float = 60.0     # U, minutes
    cv_truck: float = 0.15            # truck-day service factor
    cv_point: float = 0.20            # point-level service factor
    traffic_intensity: float = 1.0    # scales traffic sigmas (src/traffic.py)

    def label(self):
        return (f"U={self.start_delay_max:g} cvT={self.cv_truck:g} cvP={self.cv_point:g} "
                f"traffic x{self.traffic_intensity:g}")


def make_days(inst, n_days, seed, unc: Uncertainty):
    rng = np.random.default_rng(seed + 7)          # separate stream from traffic
    V = inst.n_vehicles
    return {
        "F": make_scenarios(inst, n_days, seed, unc.traffic_intensity),
        "delay": rng.uniform(0, unc.start_delay_max, size=(n_days, V)),
        "xi": _lognormal_cv(rng, unc.cv_truck, (n_days, V)),
        "eta": _lognormal_cv(rng, unc.cv_point, (n_days, inst.n + 1)),
    }


def nominal_days(inst):
    """A single 'everything as planned' day: no delay, all factors 1."""
    V = inst.n_vehicles
    return {"F": np.ones((1, inst.n + 1)), "delay": np.zeros((1, V)),
            "xi": np.ones((1, V)), "eta": np.ones((1, inst.n + 1))}


def simulate_slots(inst, plan, days, slot_start=None):
    """Service start times, shape (n_days, n+1). slot_start=None -> no waiting (free-running truck)."""
    S = days["F"].shape[0]
    start = np.full((S, inst.n + 1), np.nan)
    for v, route in enumerate(plan):
        t = days["delay"][:, v].copy()
        prev = 0
        for j in route:
            t = t + inst.base_min[prev, j] * days["F"][:, j]
            if slot_start is not None:
                t = np.maximum(t, slot_start[j])
            start[:, j] = t
            t = t + inst.service[j] * days["xi"][:, v] * days["eta"][:, j]
            prev = j
    return start


# ---------- slot-setting rules ----------------------------------------------------------------

def slots_nominal(inst, plan, W):
    """Model A rule: centre each slot on the planned (nothing-goes-wrong) time. This is what a
    planner publishes from a deterministic timetable."""
    t = simulate_slots(inst, plan, nominal_days(inst))[0]
    return _centre(inst, t, W)


def slots_median(inst, plan, W, train_days):
    """'Honest' rule: centre each slot on the MEDIAN arrival over TRAIN days (no peeking at TEST)."""
    t = np.nanmedian(simulate_slots(inst, plan, train_days), axis=0)
    return _centre(inst, t, W)


def _centre(inst, t, W):
    a = np.full(inst.n + 1, -np.inf)
    for j in inst.stops:
        a[j] = max(t[j] - W / 2, 0.0)              # a slot cannot open before 06:30
    return a


# ---------- scoring ---------------------------------------------------------------------------

def score(inst, plan, slot_start, W, days, weight="points"):
    """Per-day on-time shares by ward, plus point-level reliability and lateness."""
    st = simulate_slots(inst, plan, days, slot_start)
    stops = np.array(inst.stops)
    end = slot_start[stops] + W
    on = st[:, stops] <= end + 1e-9                               # (S, n_stops)
    late = np.maximum(st[:, stops] - end, 0)
    hh = inst.demand[stops].astype(float)
    out = {"p": on.mean(axis=0), "late_mean": late.mean(axis=0), "stops": stops,
           "slot_end_after_11": int((end > inst.win_end[stops]).sum()),
           "R_day": {}, "R": {}, "R_hh": {}}
    for w in inst.wards:
        m = np.array([inst.ward[i] == w for i in stops])
        out["R_day"][w] = on[:, m].mean(axis=1)                   # share of ward's points on time, per day
        out["R"][w] = float(out["R_day"][w].mean())
        out["R_hh"][w] = float((on[:, m] * hh[m]).sum(axis=1).mean() / hh[m].sum())
    R = out["R"]
    out["gap"] = max(R.values()) - min(R.values())
    out["min_R"] = min(R.values())
    out["late_mean_all"] = float(late.mean())
    out["late_p95_point"] = float(np.percentile(late, 95, axis=0).max())
    return out


# ---------- Model C: one slot update at 08:00 using only what is known by then (decision D2) ---

H_MAX = 4          # calibration buckets: 1, 2, 3, 4+ points ahead of the truck at 08:00
MIN_CAL = 30       # minimum calibration cases per (route, bucket)


def _subset(days, idx):
    return {k: v[idx] for k, v in days.items()}


def _arrivals(inst, plan, days, slot_start):
    """Arrival times BEFORE waiting (on time iff arrival <= slot end), shape (n_days, n+1)."""
    S = days["F"].shape[0]
    arr = np.full((S, inst.n + 1), np.nan)
    for v, route in enumerate(plan):
        t = days["delay"][:, v].copy()
        prev = 0
        for j in route:
            t = t + inst.base_min[prev, j] * days["F"][:, j]
            arr[:, j] = t
            t = np.maximum(t, slot_start[..., j]) + inst.service[j] * days["xi"][:, v] * days["eta"][:, j]
            prev = j
    return arr


def _update_slots(inst, plan, slot_start0, W, days, draws, tau, notice, rule, record=None):
    """Core of Model C. At tau each truck's started points are observed; every point not yet
    started is re-forecast by rolling the route forward from the truck's estimated state with
    the forecast `draws` (TRAIN days). rule(samples (S, M), h (S,), v) -> new slot start (S,), where h
    = how many points ahead of the truck the point is. The new slot replaces the old one only if
    it opens >= `notice` min after tau. If `record` is a list, (route, point, day mask, median fc, h)
    are appended for every not-yet-started point (used for calibration)."""
    S = days["F"].shape[0]
    M = draws["F"].shape[0]
    slot = np.tile(slot_start0, (S, 1))                         # per-day slot starts
    st0 = simulate_slots(inst, plan, days, slot_start0)         # observed state up to tau
    n_upd = 0
    for v, route in enumerate(plan):
        if not route:
            continue
        route = list(route)
        obs = st0[:, route] <= tau                              # started by 08:00?
        k_last = obs.sum(axis=1) - 1                            # index of last started point (-1 = none)
        # nominal timetable for this route, used to estimate the truck's slowdown so far
        nom = np.cumsum([inst.base_min[a, b] + (inst.service[a] if a else 0.0)
                         for a, b in zip([0] + route[:-1], route)])
        rows = np.arange(S)
        s_first = st0[:, route[0]]
        s_last = st0[rows, np.array(route)[np.maximum(k_last, 0)]]
        span_obs = s_last - s_first
        span_nom = nom[np.maximum(k_last, 0)] - nom[0]
        r = np.where((k_last >= 1) & (span_nom > 0), span_obs / np.where(span_nom > 0, span_nom, 1), 1.0)
        r = np.clip(r, 0.5, 3.0)
        svc_last = inst.service[np.array(route)[np.maximum(k_last, 0)]]
        # not started anything yet -> it left the depot at its (now known) start delay
        ready = np.where(k_last >= 0, np.maximum(tau, s_last + svc_last * r), days["delay"][:, v])
        t = np.repeat(ready[:, None], M, axis=1)
        prev = np.where(k_last >= 0, np.array(route)[np.maximum(k_last, 0)], 0)
        for pos, j in enumerate(route):
            todo = k_last < pos                                 # day rows where j not yet started
            if not todo.any():
                continue
            t_new = t + inst.base_min[prev, j][:, None] * draws["F"][None, :, j]
            h = pos - k_last
            if record is not None:
                record.append((v, j, todo, np.median(t_new, axis=1), h))
            new_a = rule(t_new, h, v)
            allow = todo & (new_a >= tau + notice)
            slot[allow, j] = new_a[allow]
            n_upd += int(allow.sum())
            svc = inst.service[j] * r[:, None] * draws["eta"][None, :, j]
            t = np.where(todo[:, None], np.maximum(t_new, slot[:, j][:, None]) + svc, t)
            prev = np.where(todo, j, prev)
    return slot, n_upd / S


def calibrate_update(inst, plan, slot_start0, W, calib_days, draws, tau=90.0, q=0.9):
    """Split-conformal calibration of the 08:00 forecast on TRAIN days only.
    Returns offsets Q[v, h] (route v, h = 1..H_MAX points ahead): the q-quantile of (actual
    arrival - median forecast) on the calibration days, per route so that every neighbourhood
    keeps ~q reliability (a single ward-wide offset widened the neighbourhood gap); routes with
    fewer than MIN_CAL cases use the ward-wide value (last row). Why: the forecast's own sample spread ignores the error in
    the estimated truck slowdown, so its raw 90th percentile is kept only ~70% of the time (tested
    on synthetic ward 1). Calibrating on held-out TRAIN days restores the intended reliability."""
    rec = []
    _update_slots(inst, plan, slot_start0, W, calib_days, draws, tau, np.inf,
                  lambda t_new, h, v: np.zeros(t_new.shape[0]), record=rec)
    arr = _arrivals(inst, plan, calib_days, slot_start0)
    V = len(plan)
    err = {}                                         # (vehicle or None=pooled, h bucket) -> errors
    for v, j, todo, med, h in rec:
        hb = np.clip(h, 1, H_MAX)
        for b in range(1, H_MAX + 1):
            m = todo & (hb == b)
            if m.any():
                e = arr[m, j] - med[m]
                err.setdefault((v, b), []).append(e)
                err.setdefault((None, b), []).append(e)
    Q = np.zeros((V + 1, H_MAX + 1))                 # row V = pooled
    last = 0.0
    for b in range(1, H_MAX + 1):
        e = np.concatenate(err.get((None, b), [np.array([])]))
        if len(e) >= MIN_CAL:
            last = float(np.quantile(e, q))
        Q[V, b] = last
    for v in range(V):
        for b in range(1, H_MAX + 1):
            e = np.concatenate(err.get((v, b), [np.array([])]))
            Q[v, b] = float(np.quantile(e, q)) if len(e) >= MIN_CAL else Q[V, b]
    return Q


def score_dynamic(inst, plan, slot_start0, W, days, train_days, tau=90.0, notice=30.0, weight="points",
                  q=None):
    """Model C. Start from the static slots slot_start0. At time tau (08:00 = 90 min after 06:30)
    each truck reports which points it has started and when. Every point not yet started is
    re-forecast and its slot RE-ANNOUNCED - but only if the new slot opens at least `notice`
    minutes after tau (residents need warning); otherwise the old slot stays.
    Information used: start times observed up to tau only (no peeking at TEST days).

    q=None : slot centred on the MEDIAN forecast over all TRAIN draws (pairs with rule B).
    q=0.9  : decision D27 Model C = Bq90 + 08:00 update. TRAIN days are split in two: the first
             half are forecast draws, the second half calibrates the forecast error
             (calibrate_update); the new slot END = median forecast + Q[h].
    Returns the same dict as score() plus 'n_updated_per_day', 'slot_days' and 'start'."""
    stops = np.array(inst.stops)
    if q is None:
        rule = lambda t_new, h, v: np.maximum(np.median(t_new, axis=1) - W / 2, 0.0)
        slot, n_upd = _update_slots(inst, plan, slot_start0, W, days, train_days, tau, notice, rule)
    else:
        M = train_days["F"].shape[0]
        draws, calib = _subset(train_days, slice(0, M // 2)), _subset(train_days, slice(M // 2, M))
        Q = calibrate_update(inst, plan, slot_start0, W, calib, draws, tau, q)
        rule = lambda t_new, h, v: np.maximum(np.median(t_new, axis=1) + Q[v, np.clip(h, 1, H_MAX)] - W, 0.0)
        slot, n_upd = _update_slots(inst, plan, slot_start0, W, days, draws, tau, notice, rule)
    # re-simulate the whole day with per-day slots
    S = days["F"].shape[0]
    start = np.full((S, inst.n + 1), np.nan)
    for v, route in enumerate(plan):
        t = days["delay"][:, v].copy()
        prev = 0
        for j in route:
            t = t + inst.base_min[prev, j] * days["F"][:, j]
            t = np.maximum(t, slot[:, j])
            start[:, j] = t
            t = t + inst.service[j] * days["xi"][:, v] * days["eta"][:, j]
            prev = j
    end = slot[:, stops] + W
    on = start[:, stops] <= end + 1e-9
    late = np.maximum(start[:, stops] - end, 0)
    hh = inst.demand[stops].astype(float)
    out = {"p": on.mean(axis=0), "late_mean": late.mean(axis=0), "stops": stops,
           "slot_end_after_11": int((end.mean(axis=0) > inst.win_end[stops]).sum()),
           "R_day": {}, "R": {}, "R_hh": {}, "n_updated_per_day": n_upd,
           "slot_days": slot[:, stops], "start": start[:, stops]}
    for w in inst.wards:
        m = np.array([inst.ward[i] == w for i in stops])
        out["R_day"][w] = on[:, m].mean(axis=1)
        out["R"][w] = float(out["R_day"][w].mean())
        out["R_hh"][w] = float((on[:, m] * hh[m]).sum(axis=1).mean() / hh[m].sum())
    R = out["R"]
    out["gap"] = max(R.values()) - min(R.values())
    out["min_R"] = min(R.values())
    out["late_mean_all"] = float(late.mean())
    out["late_p95_point"] = float(np.percentile(late, 95, axis=0).max())
    return out


def slots_mean_timetable(inst, plan, W, unc):
    """A+ rule: a careful deterministic planner. Uses EXPECTED values (average start delay U/2,
    average service and travel) instead of 'nothing goes wrong', but no simulation."""
    days = nominal_days(inst)
    days["delay"] = np.full_like(days["delay"], unc.start_delay_max / 2)
    t = simulate_slots(inst, plan, days)[0]
    return _centre(inst, t, W)


def slots_quantile(inst, plan, W, train_days, q=0.9):
    """B-q rule (equal-reliability slots): slot END at the q-quantile of TRAIN arrival, so every
    point aims for the same on-time chance q regardless of its position in the route.
    Cost: slots of late-route points are published later than their median arrival."""
    t = np.nanquantile(simulate_slots(inst, plan, train_days), q, axis=0)
    a = np.full(inst.n + 1, -np.inf)
    for j in inst.stops:
        a[j] = max(t[j] - W, 0.0)
    return a


def promise_shift(inst, plan, slot_start, W, train_days):
    """Minutes by which the slot midpoint sits AFTER the median arrival (positive = promise later)."""
    med = np.nanmedian(simulate_slots(inst, plan, train_days), axis=0)
    s = np.array(inst.stops)
    return float(np.mean(slot_start[s] + W / 2 - med[s]))


def promise_shift_dynamic(inst, plan, res, W, train_days):
    """promise_shift for a dynamic (Model C) result: uses the per-day slots actually announced
    after the 08:00 update (res['slot_days']), averaged over test days."""
    med = np.nanmedian(simulate_slots(inst, plan, train_days), axis=0)
    s = np.array(inst.stops)
    return float(np.mean(res["slot_days"].mean(axis=0) + W / 2 - med[s]))
