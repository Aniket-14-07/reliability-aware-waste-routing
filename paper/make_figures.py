"""Publication figures for the paper (vector PDF, IEEE column sizes, Times-style type).

Run from repo root after the experiments:  python -m paper.make_figures
Inputs : results/tables/{m3_point_reliability,mc_summary,mc_per_ward,calibration_check}.csv
Outputs: paper/figs/fig_map.pdf, fig_position.pdf, fig_tradeoff.pdf, fig_width.pdf, fig_calibration.pdf
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from scipy import stats

T = "results/tables"
OUT = "paper/figs"
COL, FULL = 3.5, 7.16                       # IEEE single / double column width (in)

for f in font_manager.findSystemFonts():
    if "texgyretermes" in f.lower():
        font_manager.fontManager.addfont(f)
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Liberation Serif", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True,
    "ytick.right": True, "lines.linewidth": 1.1, "lines.markersize": 4, "legend.frameon": False,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "pdf.fonttype": 42})

# model -> (route design in run_m3, design in run_mc, policy key, style)
M = {
    "Model A":   dict(real="distance-first", syn="status quo", pol="A",    c="0.45", ls="--", mk="o", mfc="white"),
    "Model A+":  dict(real="distance-first", syn="status quo", pol="A+",   c="0.0",  ls=":",  mk="s", mfc="white"),
    "Model B":   dict(real="balanced",       syn="balanced",   pol="Bq90", c="#1f4e79", ls="-", mk="D", mfc="#1f4e79"),
    "Model C":   dict(real="balanced",       syn="balanced",   pol="Cq90", c="#b5541b", ls="-", mk="^", mfc="#b5541b"),
}


def style(m):
    s = M[m]
    return dict(color=s["c"], ls=s["ls"], marker=s["mk"], mfc=s["mfc"], mec=s["c"], mew=0.8)


def ci(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


# ------------------------------------------------------------------------------------------------
def fig_map():
    import geopandas as gpd
    from shapely.geometry import Point
    from src.real_instance import build
    inst, pts, seg, wards, G = build()
    utm = 32643
    w = wards.to_crs(utm)
    s = seg.to_crs(utm) if seg.crs else seg
    p = gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.lon, pts.lat), crs=4326).to_crs(utm)
    node = G.nodes[inst.meta["depot_osm"]]
    dep = gpd.GeoSeries([Point(node["x"], node["y"])], crs=4326).to_crs(utm).iloc[0]
    xy = {int(r.point_id): (r.geometry.x, r.geometry.y) for _, r in p.iterrows()}
    sub2pid = {ward: dict(enumerate([0] + sorted(g.point_id.astype(int)))) for ward, g in pts.groupby("ward")}
    pr = pd.read_csv(f"{T}/m3_point_reliability.csv")
    cmap = plt.get_cmap("tab20b")
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.6))
    for ax, routes, lab in [(axes[0], "distance-first", "(a) Distance-first routes (Model A)"),
                            (axes[1], "balanced", "(b) Workload-balanced routes (Models B and C)")]:
        s.plot(ax=ax, color="0.82", linewidth=0.25, zorder=1)
        w.boundary.plot(ax=ax, color="0.0", linewidth=0.8, zorder=2)
        q = pr[(pr.routes == routes) & (pr.model == "A")]
        for k, ((ward, v), g) in enumerate(q.sort_values("position").groupby(["ward", "vehicle"])):
            path = [(dep.x, dep.y)] + [xy[sub2pid[ward][int(j)]] for j in g.point]
            ax.plot([a for a, _ in path], [b for _, b in path], "-", color=cmap(k % 20), lw=0.9, zorder=3)
        ax.scatter(p.geometry.x, p.geometry.y, s=p.households / 9, facecolor="white", edgecolor="0.0",
                   linewidth=0.5, zorder=4)
        ax.plot(dep.x, dep.y, marker="s", ms=5, color="0.0", zorder=5)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(lab, fontsize=8, y=-0.07)
    # ward names, scale bar, north arrow (left panel only)
    ax = axes[0]
    for ward, g in p.groupby("ward"):
        poly = w.geometry.iloc[int(np.argmax([geom.contains(g.geometry).sum() for geom in w.geometry]))]
        c = poly.representative_point()
        dy = -900 if ward.startswith("Dodda") else 1200
        for a in axes:
            a.text(c.x, c.y + dy, ward, fontsize=7, style="italic", ha="center", va="center",
                   bbox=dict(fc="white", ec="none", pad=0.5, alpha=0.9), zorder=6)
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    bx, by = x0 + 0.04 * (x1 - x0), y0 + 0.04 * (y1 - y0)
    ax.plot([bx, bx + 1000], [by, by], color="0.0", lw=1.6, solid_capstyle="butt", zorder=6)
    ax.plot([bx, bx + 500], [by, by], color="white", lw=0.8, solid_capstyle="butt", zorder=7)
    ax.text(bx + 500, by + 0.025 * (y1 - y0), "1 km", ha="center", fontsize=7)
    nx, ny = x0 + 0.06 * (x1 - x0), y1 - 0.14 * (y1 - y0)
    ax.annotate("", xy=(nx, ny + 0.08 * (y1 - y0)), xytext=(nx, ny),
                arrowprops=dict(arrowstyle="-|>", color="0.0", lw=0.8))
    ax.text(nx, ny + 0.095 * (y1 - y0), "N", ha="center", fontsize=8)
    # legend: point size and depot
    for hh in (200, 500, 900):
        axes[1].scatter([], [], s=hh / 9, facecolor="white", edgecolor="0.0", linewidth=0.5, label=f"{hh} HH")
    axes[1].plot([], [], "s", ms=5, color="0.0", label="Depot (placeholder)")
    axes[1].legend(loc="lower right", fontsize=6.5, handletextpad=0.3, borderpad=0.2, labelspacing=0.5)
    plt.subplots_adjust(wspace=0.02)
    fig.savefig(f"{OUT}/fig_map.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def fig_position():
    pr = pd.read_csv(f"{T}/m3_point_reliability.csv")
    wards = list(pr.ward.unique())
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 2.3), sharey=True)
    for i, (ax, w) in enumerate(zip(axes, wards)):
        for m, s in M.items():
            g = pr[(pr.ward == w) & (pr.routes == s["real"]) & (pr.model == s["pol"])]
            k = g.groupby("position").p_on_time.mean()
            ax.plot(k.index, k.values, label=m, **style(m))
        ax.axhline(0.9, color="0.6", lw=0.6, ls="-", zorder=0)
        ax.set_xlabel("Position of collection point in its route")
        ax.set_xticks(range(1, int(pr[pr.ward == w].position.max()) + 1))
        ax.set_ylim(0.4, 1.02)
        ax.text(0.02, 0.04, f"({'ab'[i]}) {w}", transform=ax.transAxes, fontsize=8)
    axes[0].set_ylabel("P(served by end of slot)")
    axes[1].legend(loc="lower right", ncol=2, columnspacing=1.0, handlelength=2.4)
    plt.subplots_adjust(wspace=0.06)
    fig.savefig(f"{OUT}/fig_position.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def fig_tradeoff():
    d = pd.read_csv(f"{T}/mc_per_ward.csv")
    d = d[d.W == 60]
    fig, ax = plt.subplots(figsize=(COL, 2.5))
    for m, s in M.items():
        g = d[(d.design == s["syn"]) & (d.policy == s["pol"])]
        ax.scatter(g.nbhd_gap, g.R, s=7, marker=s["mk"], facecolor="none" if s["mfc"] == "white" else s["c"],
                   edgecolor=s["c"], linewidth=0.5, alpha=0.45, zorder=2)
        ax.errorbar(g.nbhd_gap.mean(), g.R.mean(), xerr=ci(g.nbhd_gap), yerr=ci(g.R), fmt=s["mk"], ms=6,
                    color=s["c"], mfc=s["mfc"], mec=s["c"], mew=1.0, elinewidth=0.8, capsize=2, zorder=4,
                    label=m)
    ax.set_xlabel("Neighbourhood gap (best $-$ worst block on-time share)")
    ax.set_ylabel("Share of visits on time")
    ax.legend(loc="center right", handletextpad=0.2)
    fig.savefig(f"{OUT}/fig_tradeoff.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def fig_width():
    s_ = pd.read_csv(f"{T}/mc_summary.csv")
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    for m, s in M.items():
        r = s_[(s_.design == s["syn"]) & (s_.policy == s["pol"])].sort_values("W")
        ax.errorbar(r.W, r.R, yerr=r.R_ci95, capsize=2, elinewidth=0.6, label=m, **style(m))
    ax.axhline(0.9, color="0.6", lw=0.6, zorder=0)
    ax.set_xticks([30, 60, 90])
    ax.set_xlim(22, 98)
    ax.set_xlabel("Published slot width (min)")
    ax.set_ylabel("Share of visits on time")
    ax.legend(loc="lower right")
    fig.savefig(f"{OUT}/fig_width.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def fig_calibration():
    d = pd.read_csv(f"{T}/calibration_check.csv")
    fig, axes = plt.subplots(1, 2, figsize=(COL, 2.2), gridspec_kw=dict(width_ratios=[1.25, 1]))
    ax = axes[0]
    cols = ["R_static_Bq90", "R_raw_update", "R_calibrated_Cq90"]
    for _, r in d.iterrows():
        ax.plot([0, 1, 2], r[cols].values, color="0.75", lw=0.4, zorder=1)
    for i, c in enumerate(cols):
        ax.errorbar(i, d[c].mean(), yerr=ci(d[c]), fmt="o", ms=4, color="0.0", capsize=2, zorder=3)
    ax.set_xticks([0, 1, 2], ["Static\n(Model B)", "Raw\nupdate", "Calibrated\n(Model C)"])
    ax.set_xlim(-0.4, 2.4)
    ax.set_ylabel("Share of visits on time")
    ax.text(0.03, 0.04, "(a)", transform=ax.transAxes)
    ax = axes[1]
    a, b = d.updated_on_time_raw, d.updated_on_time_calibrated
    ax.boxplot([a, b], widths=0.5, medianprops=dict(color="0.0"), flierprops=dict(ms=2),
               boxprops=dict(lw=0.6), whiskerprops=dict(lw=0.6), capprops=dict(lw=0.6))
    ax.axhline(0.9, color="#b5541b", lw=0.7, ls="--")
    ax.set_xticks([1, 2], ["Raw", "Calibrated"])
    ax.set_ylabel("On-time share of re-announced slots")
    ax.text(0.05, 0.04, "(b)", transform=ax.transAxes)
    plt.subplots_adjust(wspace=0.55)
    fig.savefig(f"{OUT}/fig_calibration.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in (fig_position, fig_tradeoff, fig_width, fig_calibration, fig_map):
        try:
            f()
            print("ok", f.__name__)
        except FileNotFoundError as e:
            print("skipped", f.__name__, e)
