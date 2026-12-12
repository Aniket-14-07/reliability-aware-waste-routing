"""Summarise the Monte Carlo policy study (results/tables/mc_per_ward.csv).

Outputs
  results/tables/mc_summary.csv  mean and 95% CI across synthetic wards, per design x policy x W
  results/tables/mc_paired.csv   paired differences (same ward, same days) for the key comparisons
  results/figures/mc_policy_tradeoff.png   reliability vs neighbourhood gap (W = 60)
  results/figures/mc_slot_width.png        reliability by slot width

The unit of replication is the synthetic ward (n = number of wards); CIs use the t distribution.
"""
import numpy as np
import pandas as pd
from scipy import stats

IN = "results/tables/mc_per_ward.csv"
POLICIES = ["A", "A+", "B", "Bq90", "C", "Cq90"]
LABEL = {"A": "A  timetable", "A+": "A+ expected-value timetable", "B": "B  Monte Carlo median",
         "Bq90": "Bq90 equal-reliability", "C": "C  B + 08:00 update",
         "Cq90": "Cq90  Bq90 + 08:00 update"}
# validated categorical palette, fixed order (dataviz skill reference palette, slots 1-5)
METRICS = ["R", "min_p", "p10_p", "nbhd_min_R", "nbhd_gap", "late_mean_min",
           "slot_ends_after_11_share", "promise_shift_min", "visits_after_11_share", "km",
           "max_load_hh", "load_cv", "updates_per_day"]


def ci(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def main():
    d = pd.read_csv(IN)
    n = d.ward_seed.nunique()
    g = d.groupby(["design", "W", "policy"])
    summ = g[METRICS].mean().round(4)
    for m in ["R", "nbhd_gap", "min_p", "promise_shift_min"]:
        summ[m + "_ci95"] = g[m].apply(ci).round(4)
    summ = summ.reset_index()
    summ["n_wards"] = n
    summ.to_csv("results/tables/mc_summary.csv", index=False)

    # paired comparisons
    key = ["ward_seed", "design", "W"]
    piv = d.pivot_table(index=key, columns="policy", values=["R", "nbhd_gap", "min_p", "promise_shift_min"])
    rows = []
    for (a, b) in [("A", "A+"), ("A+", "B"), ("B", "Bq90"), ("B", "C"), ("Bq90", "Cq90"), ("A+", "Cq90")]:
        for (des, W), sub in piv.groupby(level=["design", "W"]):
            for m in ["R", "nbhd_gap", "min_p", "promise_shift_min"]:
                diff = sub[(m, b)] - sub[(m, a)]
                t = stats.ttest_1samp(diff, 0)
                rows.append({"comparison": f"{b} - {a}", "design": des, "W": W, "metric": m,
                             "mean_diff": round(diff.mean(), 4), "ci95": round(ci(diff), 4),
                             "p_value": float(f"{t.pvalue:.2g}"), "n_wards": len(diff)})
    # workload design: balanced - status quo (same ward, same policy)
    pd2 = d.pivot_table(index=["ward_seed", "W", "policy"], columns="design",
                        values=["R", "nbhd_gap", "visits_after_11_share", "slot_ends_after_11_share", "km", "max_load_hh"])
    for (W, pol), sub in pd2.groupby(level=["W", "policy"]):
        for m in ["R", "nbhd_gap", "visits_after_11_share", "slot_ends_after_11_share", "km", "max_load_hh"]:
            diff = sub[(m, "balanced")] - sub[(m, "status quo")]
            t = stats.ttest_1samp(diff, 0) if diff.std() > 0 else None
            rows.append({"comparison": "balanced - status quo", "design": pol, "W": W, "metric": m,
                         "mean_diff": round(diff.mean(), 4), "ci95": round(ci(diff), 4),
                         "p_value": float(f"{t.pvalue:.2g}") if t else np.nan, "n_wards": len(diff)})
    pd.DataFrame(rows).to_csv("results/tables/mc_paired.csv", index=False)

    s60 = summ[summ.W == 60]
    show = ["design", "policy", "R", "R_ci95", "nbhd_gap", "min_p", "promise_shift_min",
            "slot_ends_after_11_share", "visits_after_11_share", "km", "max_load_hh"]
    print(f"n = {n} wards, W = 60")
    print(s60[show].to_string(index=False))


if __name__ == "__main__":
    main()
