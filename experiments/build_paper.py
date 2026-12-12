"""Final paper tables (decision D27: three models + one fairness check). Figures: paper/make_figures.py.

    Model A  current practice      : distance-first routes / microplan blocks + timetable slots (A)
    (A+)     fairness check        : same routes + expected-value timetable (A+)
    Model B  reliability-aware     : balanced routes + equal-reliability slots (Bq90)
    Model C  reliability-aware,    : Model B + one calibrated re-announcement at 08:00 (Cq90)
             dynamic
Monte Carlo is the TESTING method (replay of held-out random days), not a model.

Inputs (run first):  python -m experiments.run_m3 ; python -m experiments.run_mc 30 ;
                     python -m experiments.analyse_mc
Outputs: results/paper/table1_data.csv ... table4_sensitivity.csv,
         tables.md (all four tables in one readable file).

Run from repo root:  python -m experiments.build_paper
"""
import os

import numpy as np
import pandas as pd
from scipy import stats

OUT = "results/paper"
T = "results/tables"
W0 = 60
# model -> (route design in run_m3, policy key, label)
REAL = {"Model A": ("distance-first", "A"), "A+ (check)": ("distance-first", "A+"),
        "Model B": ("balanced", "Bq90"), "Model C": ("balanced", "Cq90")}
SYN = {"Model A": ("status quo", "A"), "A+ (check)": ("status quo", "A+"),
       "Model B": ("balanced", "Bq90"), "Model C": ("balanced", "Cq90")}
LONG = {"Model A": "Model A  current practice (timetable)",
        "A+ (check)": "A+  expected-value timetable (check)",
        "Model B": "Model B  balanced routes + equal-reliability slots",
        "Model C": "Model C  Model B + 08:00 update"}


def ci(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def table1():
    rows = [
        ("Ward boundaries (GBA 369 wards, Dec 2025)", "Greater Bengaluru Authority KML", "Observed"),
        ("Road network, Nagasandra + Dodda Bidarakallu", "OpenStreetMap (osmnx)", "Observed"),
        ("Population", "Census 2011 (via ward KML)", "Observed, 2011"),
        ("Household size 3.71", "Census 2011, old BBMP wards 14, 15, 39, 40", "Derived"),
        ("Workload per vehicle: 20 blocks, 530-2,305 HH (mean 1,147, CV 0.38)",
         "BBMP SWM microplan 2017, ward 40", "Observed"),
        ("Deployed vehicles: 19 autos for 20,842 HH", "BBMP SWM microplan 2017, ward 39", "Observed"),
        ("Shift 06:30, households served by 11:00", "BBMP/BSWML scope of work", "Sourced"),
        ("Vehicle norm: 1 per 750-1,000 HH", "BBMP; microplan", "Sourced"),
        ("Travel time = 0.69 + 4.64 x straight-line km (R2 0.82), detour 1.40",
         "Fitted on the real OSM network", "Derived"),
        ("Start delay U(0, 60) min; service CV 0.15 (truck-day) and 0.20 (point); traffic lognormal",
         "No public data (no GPS on auto tippers)", "Assumed, sensitivity tested"),
        ("Depot location", "Not public", "Placeholder, sensitivity tested"),
    ]
    d = pd.DataFrame(rows, columns=["Item", "Source", "Status"])
    d.to_csv(f"{OUT}/table1_data.csv", index=False)
    return d


def table2():
    d = pd.read_csv(f"{T}/m3_base_results.csv")
    fleet = pd.read_csv(f"{T}/m3_fleet.csv").set_index("ward")
    out = []
    for w in d.ward.unique():
        for m, (routes, pol) in REAL.items():
            r = d[(d.ward == w) & (d.routes == routes) & (d.model == pol)].iloc[0]
            out.append({"ward": w, "households": int(fleet.loc[w, "households"]),
                        "vehicles": int(fleet.loc[w, "fleet_used_for_feasibility"]), "model": m,
                        "routes": routes, "slot_rule": pol, "on_time": r.R, "on_time_ci95": r.R_ci95,
                        "worst_point": r.min_p, "first_stop": r.first_stop_p, "last_stop": r.last_stop_p,
                        "first_minus_last": r.position_gap, "mean_min_late": r.late_mean_min,
                        "promise_shift_min": r.promise_shift_min,
                        "updates_per_day": r.slot_updates_per_day, "km": r.distance_km})
    t = pd.DataFrame(out)
    # paired differences on identical test days (from run_m3)
    pr = []
    for w in d.ward.unique():
        for routes, comp in [("balanced", "Cq90-Bq90"), ("distance-first", "Cq90-Bq90")]:
            name = f"{comp.split('-')[0]}-{comp.split('-')[1]} (paired)"
            s = d[(d.ward == w) & (d.routes == routes) & (d.model == name)]
            if len(s):
                pr.append({"ward": w, "routes": routes, "difference": comp, "mean": s.R.iloc[0],
                           "ci95": s.R_ci95.iloc[0]})
    t.round(4).to_csv(f"{OUT}/table2_real_wards.csv", index=False)
    pd.DataFrame(pr).round(4).to_csv(f"{OUT}/table2b_real_wards_paired.csv", index=False)
    return t, pd.DataFrame(pr)


def table3():
    d = pd.read_csv(f"{T}/mc_per_ward.csv")
    d = d[d.W == W0]
    n = d.ward_seed.nunique()
    metrics = {"R": "on_time", "nbhd_gap": "nbhd_gap", "nbhd_min_R": "worst_nbhd", "min_p": "worst_point",
               "late_mean_min": "mean_min_late", "promise_shift_min": "promise_shift_min",
               "visits_after_11_share": "visits_after_11", "max_load_hh": "max_load_hh", "km": "km",
               "updates_per_day": "updates_per_day"}
    out, per = [], {}
    for m, (des, pol) in SYN.items():
        s = d[(d.design == des) & (d.policy == pol)].set_index("ward_seed").sort_index()
        per[m] = s
        row = {"model": m, "workload": des, "slot_rule": pol, "n_wards": n}
        for k, v in metrics.items():
            row[v] = s[k].mean()
            if k in ("R", "nbhd_gap", "min_p", "promise_shift_min"):
                row[v + "_ci95"] = ci(s[k])
        out.append(row)
    t = pd.DataFrame(out)
    pr = []
    for a, b in [("Model A", "A+ (check)"), ("Model A", "Model B"), ("A+ (check)", "Model B"),
                 ("Model B", "Model C"), ("Model A", "Model C")]:
        for k in ("R", "nbhd_gap", "min_p", "promise_shift_min", "visits_after_11_share"):
            diff = per[b][k] - per[a][k]
            p = stats.ttest_1samp(diff, 0).pvalue if diff.std() > 0 else np.nan
            pr.append({"comparison": f"{b} - {a}", "metric": metrics[k], "mean_diff": diff.mean(),
                       "ci95": ci(diff), "p_value": float(f"{p:.2g}"), "n_wards": len(diff),
                       "wards_improved": int((diff > 0).sum()) if k in ("R", "min_p") else int((diff < 0).sum())})
    t.round(4).to_csv(f"{OUT}/table3_synthetic.csv", index=False)
    pr = pd.DataFrame(pr).round(4)
    pr.to_csv(f"{OUT}/table3b_synthetic_paired.csv", index=False)
    return t, pr


def table4():
    s = pd.read_csv(f"{T}/m3_sensitivity.csv")
    b = pd.read_csv(f"{T}/m3_base_results.csv")
    s = pd.concat([b[b.model.isin(["A", "A+", "Bq90", "Cq90"])].assign(scenario="base"), s])
    out = []
    for (sc, w), g in s.groupby(["scenario", "ward"], sort=False):
        row = {"scenario": sc, "ward": w}
        for m, (routes, pol) in REAL.items():
            r = g[(g.routes == routes) & (g.model == pol)]
            row[m] = r.R.iloc[0]
            row[m + " first-last"] = r.position_gap.iloc[0]
        out.append(row)
    t = pd.DataFrame(out)
    t["best"] = t[list(REAL)].idxmax(axis=1)
    t["B >= 0.85"] = t["Model B"] >= 0.85
    t.round(4).to_csv(f"{OUT}/table4_sensitivity.csv", index=False)
    return t


# ---------------------------------------------------------------------------------------------
def md(df, cols=None, fmt="{:.3f}"):
    df = df[cols] if cols else df
    head = "| " + " | ".join(df.columns) + " |\n|" + "---|" * len(df.columns) + "\n"
    body = ""
    for _, r in df.iterrows():
        body += "| " + " | ".join(fmt.format(v) if isinstance(v, (float, np.floating)) else str(v)
                                  for v in r.values) + " |\n"
    return head + body


def main():
    os.makedirs(OUT, exist_ok=True)
    t1 = table1()
    t2, t2b = table2()
    t3, t3b = table3()
    t4 = table4()
    with open(f"{OUT}/tables.md", "w") as f:
        f.write("# Paper tables (generated by experiments/build_paper.py - do not edit by hand)\n\n")
        f.write("Model A = current practice (distance-first routes / microplan blocks + timetable slots); "
                "A+ = expected-value timetable on the same routes (fairness check); Model B = balanced routes + "
                "equal-reliability slots (slot end at 90th percentile); Model C = Model B + one calibrated "
                "re-announcement at 08:00. Monte Carlo = testing method (held-out random days).\n\n")
        f.write("## Table 1. Data and assumptions\n\n" + md(t1) + "\n")
        f.write("## Table 2. Real wards (2,000 test days, 60-min slots)\n\n" + md(
            t2, ["ward", "vehicles", "model", "on_time", "on_time_ci95", "worst_point", "first_stop", "last_stop",
                 "first_minus_last", "mean_min_late", "promise_shift_min", "updates_per_day", "km"]) + "\n")
        f.write("Paired differences in on-time share (same test days):\n\n" + md(t2b, fmt="{:.4f}") + "\n")
        f.write(f"## Table 3. Thirty synthetic wards ({W0}-min slots; mean and 95% CI across wards)\n\n" + md(
            t3, ["model", "workload", "slot_rule", "on_time", "on_time_ci95", "nbhd_gap", "nbhd_gap_ci95",
                 "worst_point", "promise_shift_min", "visits_after_11", "max_load_hh", "km", "updates_per_day"])
                + "\n")
        f.write("Paired comparisons (same ward, same days); 'wards_improved' counts wards where the second-named "
                "model is better:\n\n" + md(t3b, fmt="{:.4f}") + "\n")
        f.write("## Table 4. Sensitivity, real wards (on-time share; one change at a time)\n\n" +
                md(t4, ["scenario", "ward"] + list(REAL) + ["best"]) + "\n")
        wins = t4.best.value_counts().to_dict()
        f.write(f"Best model across {len(t4)} ward x scenario cases: {wins}\n")
    print(open(f"{OUT}/tables.md").read())


if __name__ == "__main__":
    main()
