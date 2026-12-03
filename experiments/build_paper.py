"""Final paper tables and figures (decision D27: three models + one fairness check).

    Model A  current practice      : distance-first routes / microplan blocks + timetable slots (A)
    (A+)     fairness check        : same routes + expected-value timetable (A+)
    Model B  reliability-aware     : balanced routes + equal-reliability slots (Bq90)
    Model C  reliability-aware,    : Model B + one calibrated re-announcement at 08:00 (Cq90)
             dynamic
Monte Carlo is the TESTING method (replay of held-out random days), not a model.

Inputs (run first):  python -m experiments.run_m3 ; python -m experiments.run_mc 30 ;
                     python -m experiments.analyse_mc
Outputs: results/paper/table1_data.csv ... table4_sensitivity.csv, fig1_map.png ... fig4_slot_width.png,
         tables.md (all four tables in one readable file).

Run from repo root:  python -m experiments.build_paper
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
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
# validated categorical palette, fixed order (dataviz reference slots 1-4; contrast WARN ->
# every series also has a marker shape + direct label, and every figure has a table)
COLOR = dict(zip(REAL, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]))
MARKER = dict(zip(REAL, ["o", "s", "D", "^"]))
INK, MUTED = "#0b0b0b", "#52514e"


def spread(ys, gap):
    """Nudge label y-positions apart so no two are closer than `gap` (keeps order)."""
    order = np.argsort(ys)
    out = np.array(ys, float)
    for a, b in zip(order[:-1], order[1:]):
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out


def end_labels(ax, pts, gap, dx=8):
    """Direct labels at line ends, de-collided. pts = [(label, x, y)]."""
    ys = spread([y for _, _, y in pts], gap)
    for (lab, x, y), yl in zip(pts, ys):
        ax.annotate(lab, (x, y), xytext=(x, yl), textcoords="data", fontsize=8, color=INK, va="center",
                    ha="left", annotation_clip=False)


def ci(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def style(ax):
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(alpha=.25)
    ax.tick_params(colors=MUTED)


# ---------------------------------------------------------------------------------------------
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
def fig_map():
    from src.real_instance import build
    import geopandas as gpd
    from shapely.geometry import Point
    inst, pts, seg, wards, G = build()
    utm = 32643
    w = wards.to_crs(utm)
    s = seg.to_crs(utm) if seg.crs else seg
    p = gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.lon, pts.lat), crs=4326).to_crs(utm)
    dep = gpd.GeoSeries([Point(G.nodes[inst.meta["depot_osm"]]["x"], G.nodes[inst.meta["depot_osm"]]["y"])],
                        crs=4326).to_crs(utm).iloc[0]
    xy = {int(r.point_id): (r.geometry.x, r.geometry.y) for _, r in p.iterrows()}
    # sub-instance index k (ward_subset) = k-th point of that ward in point_id order
    sub2pid = {ward: dict(enumerate([0] + sorted(g.point_id.astype(int)))) for ward, g in pts.groupby("ward")}
    pr = pd.read_csv(f"{T}/m3_point_reliability.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    for ax, routes, title in [(axes[0], "distance-first", "Model A routes: distance-first"),
                              (axes[1], "balanced", "Models B and C routes: balanced workload")]:
        w.boundary.plot(ax=ax, color=INK, linewidth=0.9)
        s.plot(ax=ax, color="#b9b8b3", linewidth=0.4)
        q = pr[(pr.routes == routes) & (pr.model == "A")]
        cmap = plt.get_cmap("tab20")
        k = 0
        for (ward, v), g in q.sort_values("position").groupby(["ward", "vehicle"]):
            ids = [sub2pid[ward][int(j)] for j in g.point]
            path = [(dep.x, dep.y)] + [xy[i] for i in ids]
            ax.plot([a for a, _ in path], [b for _, b in path], "-", color=cmap(k % 20), lw=1.3, alpha=.9)
            k += 1
        p.plot(ax=ax, color="#fcfcfb", edgecolor=INK, markersize=p.households / 4, zorder=4, linewidth=.6)
        ax.plot(dep.x, dep.y, marker="*", ms=16, color=INK, zorder=5)
        ax.set_title(title, fontsize=10, color=INK)
        ax.set_axis_off()
    for ax in axes:
        x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
        for ward, g in p.groupby("ward"):
            c = g.geometry.union_all().centroid
            west = c.x < np.mean([x0, x1])
            ax.annotate(ward, (c.x, c.y), xytext=(x0 if west else x1, y1), textcoords="data", fontsize=9,
                        color=INK, ha="left" if west else "right", va="top", weight="bold",
                        arrowprops=dict(arrowstyle="-", color=MUTED, lw=.8),
                        bbox=dict(boxstyle="round,pad=0.2", fc="#fcfcfb", ec="none"))
    fig.suptitle(f"Study area: {len(p)} collection points (circle size = households, Census 2011), "
                 "star = depot (placeholder).\nLines show visiting order only; trucks drive on the real road network.",
                 fontsize=9.5, color=MUTED)
    plt.tight_layout()
    fig.savefig(f"{OUT}/fig1_map.png", dpi=200)
    plt.close(fig)


def fig_position():
    pr = pd.read_csv(f"{T}/m3_point_reliability.csv")
    wards = list(pr.ward.unique())
    fig, axes = plt.subplots(1, len(wards), figsize=(11, 4.2), sharey=True)
    for ax, w in zip(np.atleast_1d(axes), wards):
        ends = []
        for m, (routes, pol) in REAL.items():
            g = pr[(pr.ward == w) & (pr.routes == routes) & (pr.model == pol)]
            k = g.groupby("position").p_on_time.mean()
            ax.plot(k.index, k.values, "-", marker=MARKER[m], color=COLOR[m], lw=2, ms=8,
                    mec="#fcfcfb", mew=1.5, label=LONG[m])
            ends.append((m.split(" (")[0], k.index[-1] + 0.12, k.values[-1]))
        end_labels(ax, ends, 0.04)
        ax.set_xlim(right=max(e[1] for e in ends) + 0.6)
        ax.axhline(0.9, color=MUTED, lw=1, ls="--")
        ax.set_title(w, fontsize=10, color=INK)
        ax.set_xlabel("position of the collection point in its route", color=MUTED)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
        ax.set_ylim(0, 1.02)
        style(ax)
    np.atleast_1d(axes)[0].set_ylabel("P(served by end of published slot)", color=MUTED)
    np.atleast_1d(axes)[0].legend(fontsize=8, loc="lower left", frameon=False)
    fig.suptitle(f"Real wards: on-time reliability by route position (2,000 test days, {W0}-min slots; "
                 "dashed line = 90% target)", fontsize=10)
    plt.tight_layout()
    fig.savefig(f"{OUT}/fig2_reliability_by_position.png", dpi=200)
    plt.close(fig)


def fig_tradeoff(t3):
    fig, ax = plt.subplots(figsize=(6.6, 4.6))
    for _, r in t3.iterrows():
        m = r.model
        ax.errorbar(r.nbhd_gap, r.on_time, xerr=r.nbhd_gap_ci95, yerr=r.on_time_ci95, fmt=MARKER[m], ms=10,
                    color=COLOR[m], mec="#fcfcfb", mew=2, elinewidth=1.2, capsize=0, label=LONG[m])
        off = {"Model B": (10, -14), "Model C": (10, 6)}.get(m, (4, 9))
        ax.annotate(m.split(" (")[0], (r.nbhd_gap, r.on_time), xytext=off, textcoords="offset points",
                    fontsize=9, color=INK)
    ax.set_xlabel("neighbourhood gap (best - worst block on-time share)", color=MUTED)
    ax.set_ylabel("share of visits on time (by slot end)", color=MUTED)
    style(ax)
    ax.legend(fontsize=8, loc="lower left", frameon=False)
    ax.set_title(f"30 synthetic wards, {W0}-min slots (mean, 95% CI). Up and left is better.", fontsize=10)
    plt.tight_layout()
    fig.savefig(f"{OUT}/fig3_policy_tradeoff.png", dpi=200)
    plt.close(fig)


def fig_width():
    s = pd.read_csv(f"{T}/mc_summary.csv")
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ends = []
    for m, (des, pol) in SYN.items():
        r = s[(s.design == des) & (s.policy == pol)].sort_values("W")
        ax.errorbar(r.W, r.R, yerr=r.R_ci95, fmt="-" + MARKER[m], color=COLOR[m], lw=2, ms=8,
                    mec="#fcfcfb", mew=1.5, capsize=0, label=LONG[m])
        ends.append((m.split(" (")[0], 92.5, r.R.iloc[-1]))
    end_labels(ax, ends, 0.022)
    ax.axhline(0.9, color=MUTED, lw=1, ls="--")
    ax.annotate("90% target", (30, 0.9), xytext=(0, 4), textcoords="offset points", fontsize=8, color=MUTED)
    ax.set_xticks([30, 60, 90])
    ax.set_xlim(25, 104)
    ax.set_xlabel("published slot width (min)", color=MUTED)
    ax.set_ylabel("share of visits on time", color=MUTED)
    ax.set_title("Slot width vs reliability, 30 synthetic wards (mean, 95% CI)", fontsize=10)
    style(ax)
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    plt.tight_layout()
    fig.savefig(f"{OUT}/fig4_slot_width.png", dpi=200)
    plt.close(fig)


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
    fig_map(); fig_position(); fig_tradeoff(t3); fig_width()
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
