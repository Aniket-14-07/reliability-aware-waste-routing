"""Why Model C needs a calibrated update (decision D28), checked on all 30 synthetic wards.

For each ward (balanced routes, 60-min slots) compare, on the same 1,000 TEST days:
  Bq90        static equal-reliability slots (Model B)
  raw-update  08:00 re-announcement at the raw 90th percentile of the rolled-forward forecast
  Cq90        08:00 re-announcement, split-conformal calibrated (Model C)
Both updates use the same forecast draws (first half of TRAIN days); only the calibration differs.
Also reports the on-time share among (day, point) pairs whose slot was actually changed.

Run from repo root:  python -m experiments.calibration_check   (~8 min)
Output: results/tables/calibration_check.csv
"""
import os
import time

import numpy as np
import pandas as pd

from experiments.run_mc import N_TEST, N_TRAIN, UNC
from src.slots import _subset, _update_slots, make_days, score, score_dynamic, slots_quantile
from src.synth import make_ward, plan_balanced
from src.traffic import TEST_SEED, TRAIN_SEED

W, TAU, NOTICE, Q = 60.0, 90.0, 30.0, 0.9
OUT = "results/tables/calibration_check.csv"


def resimulate(inst, plan, slot, days):
    """Start times on each day given per-day slot starts (truck waits if early)."""
    S = days["F"].shape[0]
    start = np.full((S, inst.n + 1), np.nan)
    for v, route in enumerate(plan):
        t = days["delay"][:, v].copy()
        prev = 0
        for j in route:
            t = np.maximum(t + inst.base_min[prev, j] * days["F"][:, j], slot[:, j])
            start[:, j] = t
            t = t + inst.service[j] * days["xi"][:, v] * days["eta"][:, j]
            prev = j
    return start


def main():
    rows = []
    for seed in range(1, 31):
        t0 = time.time()
        inst = make_ward(seed)
        tr = make_days(inst, N_TRAIN, TRAIN_SEED + seed, UNC)
        te = make_days(inst, N_TEST, TEST_SEED + seed, UNC)
        plan, _ = plan_balanced(inst)
        stops = np.array(inst.stops)
        a = slots_quantile(inst, plan, W, tr, Q)
        static = score(inst, plan, a, W, te)
        draws = _subset(tr, slice(0, N_TRAIN // 2))
        raw_rule = lambda t_new, h, v: np.maximum(np.quantile(t_new, Q, axis=1) - W, 0.0)
        slot_raw, n_raw = _update_slots(inst, plan, a, W, te, draws, TAU, NOTICE, raw_rule)
        st_raw = resimulate(inst, plan, slot_raw, te)
        on_raw = st_raw[:, stops] <= slot_raw[:, stops] + W + 1e-9
        upd_raw = slot_raw[:, stops] != a[stops][None, :]
        cal = score_dynamic(inst, plan, a, W, te, tr, q=Q)
        on_cal = cal["start"] <= cal["slot_days"] + W + 1e-9
        upd_cal = cal["slot_days"] != a[stops][None, :]
        rows.append({"ward_seed": seed,
                     "R_static_Bq90": static["p"].mean(),
                     "R_raw_update": on_raw.mean(), "R_calibrated_Cq90": on_cal.mean(),
                     "updated_on_time_raw": on_raw[upd_raw].mean() if upd_raw.any() else np.nan,
                     "updated_on_time_calibrated": on_cal[upd_cal].mean() if upd_cal.any() else np.nan,
                     "updates_per_day_raw": n_raw, "updates_per_day_calibrated": cal["n_updated_per_day"]})
        print(f"ward {seed}: {time.time() - t0:.0f} s  static {rows[-1]['R_static_Bq90']:.3f} "
              f"raw {rows[-1]['R_raw_update']:.3f} cal {rows[-1]['R_calibrated_Cq90']:.3f}", flush=True)
    d = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    d.round(4).to_csv(OUT, index=False)
    print(d.drop(columns="ward_seed").describe().round(3))


if __name__ == "__main__":
    main()
