"""Monte Carlo policy study on synthetic wards (decisions D21-D23).

For each of N synthetic wards (calibrated on BBMP microplan blocks + the real road network,
see src/synth.py) and each combination of
    workload design : status quo (one vehicle per microplan block) | balanced (OR-Tools re-partition)
    slot policy     : A  deterministic timetable (nothing goes wrong)
                      A+ expected-value timetable (average delays, no simulation)
                      B  Monte Carlo median slots
                      Bq equal-reliability slots (slot end = 90th percentile of TRAIN arrival)
                      C  B + one re-announcement at 08:00 (median)
                      Cq90 Bq90 + one re-announcement at 08:00 (90th percentile) - D27 Model C
    slot width W    : 30, 60, 90 min
we score 1,000 TEST days (common random numbers) after setting slots on 300 TRAIN days.

Equity unit = NEIGHBOURHOOD = the original microplan block (same households in both designs).
Results are appended per ward to results/tables/mc_per_ward.csv (safe to stop and resume).

Run from repo root:  python -m experiments.run_mc [N_WARDS]     (~25 s per ward)
"""
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd

from src.slots import (Uncertainty, make_days, promise_shift, promise_shift_dynamic, score, score_dynamic, simulate_slots,
                       slots_mean_timetable, slots_median, slots_nominal, slots_quantile)
from src.synth import make_ward, plan_balanced, plan_status_quo
from src.traffic import TEST_SEED, TRAIN_SEED

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = "results/tables/mc_per_ward.csv"
UNC = Uncertainty(start_delay_max=60, cv_truck=0.15, cv_point=0.20)
N_TRAIN, N_TEST, WIDTHS = 300, 1000, (30, 60, 90)
WINDOW_END = 270.0     # 11:00


def km(inst, plan):
    return float(sum(inst.dist_km[[0] + r[:-1], r].sum() + inst.dist_km[r[-1], 0] for r in plan if r))


def evaluate(inst, plan, design, seed, tr, te):
    rows = []
    stops = np.array(inst.stops)
    free = simulate_slots(inst, plan, te)                       # no slots: when would trucks arrive?
    after11 = float((free[:, stops] > WINDOW_END).mean())       # share of visits starting after 11:00
    loads = [inst.demand[r].sum() for r in plan if r]
    for W in WIDTHS:
        pol = {"A": slots_nominal(inst, plan, W),
               "A+": slots_mean_timetable(inst, plan, W, UNC),
               "B": slots_median(inst, plan, W, tr),
               "Bq90": slots_quantile(inst, plan, W, tr, 0.9)}
        res = {k: score(inst, plan, a, W, te) for k, a in pol.items()}
        res["C"] = score_dynamic(inst, plan, pol["B"], W, te, tr)
        pol["C"] = pol["B"]
        res["Cq90"] = score_dynamic(inst, plan, pol["Bq90"], W, te, tr, q=0.9)   # D27 Model C
        pol["Cq90"] = pol["Bq90"]
        for k, r in res.items():
            P = r["p"]
            Rb = np.array(list(r["R"].values()))
            rows.append({
                "ward_seed": seed, "design": design, "policy": k, "W": W,
                "R": P.mean(), "min_p": P.min(),
                "updates_per_day": r.get("n_updated_per_day", 0.0), "p10_p": np.percentile(P, 10),
                "nbhd_min_R": Rb.min(), "nbhd_gap": Rb.max() - Rb.min(),
                "late_mean_min": r["late_mean_all"],
                "slot_ends_after_11_share": float((pol[k][stops] + W > WINDOW_END).mean()),
                "promise_shift_min": (promise_shift_dynamic(inst, plan, r, W, tr) if "slot_days" in r
                                      else promise_shift(inst, plan, pol[k], W, tr)),
                "visits_after_11_share": after11, "km": km(inst, plan),
                "max_load_hh": max(loads), "load_cv": float(np.std(loads) / np.mean(loads)),
            })
    return rows


def main(n_wards):
    os.makedirs("results/tables", exist_ok=True)
    done = set(pd.read_csv(OUT).ward_seed) if os.path.exists(OUT) else set()
    for seed in range(1, n_wards + 1):
        if seed in done:
            continue
        t = time.time()
        inst = make_ward(seed)
        tr = make_days(inst, N_TRAIN, TRAIN_SEED + seed, UNC)
        te = make_days(inst, N_TEST, TEST_SEED + seed, UNC)
        rows = evaluate(inst, plan_status_quo(inst), "status quo", seed, tr, te)
        bal, _ = plan_balanced(inst)
        rows += evaluate(inst, bal, "balanced", seed, tr, te)
        pd.DataFrame(rows).to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
        print(f"ward {seed}: {inst.n} points, {inst.demand.sum()} HH, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
