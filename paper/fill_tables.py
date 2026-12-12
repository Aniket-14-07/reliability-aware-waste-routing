"""Regenerate the bodies of Tables IV (real wards), V (synthetic) and VI (sensitivity) in
paper/sections/results.tex from results/paper/*.csv, so no number is typed by hand.
Run from repo root after experiments.build_paper:  python paper/fill_tables.py
"""
import re
import pandas as pd

R = "results/paper"
TEX = "paper/sections/results.tex"


def f3(x):
    return f"{x:.3f}"


def signed(x, d=1):
    return ("$+" if x >= 0 else "$-") + f"{abs(x):.{d}f}$"


def real_rows():
    t = pd.read_csv(f"{R}/table2_real_wards.csv")
    out = []
    for w, g in t.groupby("ward", sort=False):
        veh = int(g.vehicles.iloc[0])
        out.append(f"\\multirow{{4}}{{*}}{{{w} ({veh} veh.)}}")
        best = {c: g[c].max() for c in ["on_time", "worst_point", "last_stop"]}
        best.update({c: g[c].min() for c in ["first_minus_last", "mean_min_late"]})
        for _, r in g.iterrows():
            lab = {"Model A": "A", "A+ (check)": "A+", "Model B": "B", "Model C": "C"}[r.model]
            def b(c, s):
                return f"\\textbf{{{s}}}" if abs(r[c] - best[c]) < 1e-9 and lab in ("B", "C") else s
            upd = f"{r.updates_per_day:.1f}" if r.updates_per_day > 0 else "--"
            out.append(f" & {lab:2s} & {b('on_time', f3(r.on_time))} & {b('worst_point', f3(r.worst_point))} & "
                       f"{f3(r.first_stop)} & {b('last_stop', f3(r.last_stop))} & "
                       f"{b('first_minus_last', f3(r.first_minus_last))} & {b('mean_min_late', f'{r.mean_min_late:.2f}')} & "
                       f"{signed(r.promise_shift_min)} & {upd} & {r.km:.2f} \\\\")
        out.append("\\midrule")
    return "\n".join(out[:-1])


def syn_rows():
    t = pd.read_csv(f"{R}/table3_synthetic.csv").set_index("model")
    p = pd.read_csv(f"{R}/table3b_synthetic_paired.csv")
    M = ["Model A", "A+ (check)", "Model B", "Model C"]

    def row(label, vals, bold=None):
        cells = [f"\\textbf{{{v}}}" if bold is not None and i == bold else v for i, v in enumerate(vals)]
        return f"{label} & " + " & ".join(cells) + " \\\\"
    import numpy as np
    on = [t.loc[m, "on_time"] for m in M]; gap = [t.loc[m, "nbhd_gap"] for m in M]
    wp = [t.loc[m, "worst_point"] for m in M]
    rows = [row("On time", [f3(x) for x in on], int(np.argmax(on))),
            row("\\quad 95\\% CI", [f"$\\pm${t.loc[m, 'on_time_ci95']:.3f}" for m in M]),
            row("Neighbourhood gap", [f3(x) for x in gap], int(np.argmin(gap))),
            row("\\quad 95\\% CI", [f"$\\pm${t.loc[m, 'nbhd_gap_ci95']:.3f}" for m in M]),
            row("Worst point", [f3(x) for x in wp], int(np.argmax(wp))),
            row("Promise shift (min)", [signed(t.loc[m, "promise_shift_min"]) for m in M]),
            row("Visits after 11:00", [f"{100 * t.loc[m, 'visits_after_11']:.1f}\\%" for m in M]),
            row("Heaviest load (HH)", [f"{t.loc[m, 'max_load_hh']:,.0f}" for m in M]),
            row("Distance (km)", [f"{t.loc[m, 'km']:.2f}" for m in M]),
            row("Updates per day", ["--", "--", "--", f"{t.loc['Model C', 'updates_per_day']:.1f}"])]

    def g(comp, metric):
        return p[(p.comparison == comp) & (p.metric == metric)].iloc[0]

    def pv(x):
        return "$p<0.001$" if x < 0.001 else f"$p={x:.2f}$"
    ba, bap = g("Model B - Model A", "on_time"), g("Model B - A+ (check)", "on_time")
    bapg = g("Model B - A+ (check)", "nbhd_gap")
    cb, cbg, cbw, cbs = (g("Model C - Model B", m) for m in ("on_time", "nbhd_gap", "worst_point", "promise_shift_min"))
    rows += ["\\midrule",
             "\\multicolumn{5}{@{}l@{}}{\\textit{Paired differences (mean; wards improved of 30)}} \\\\",
             f"B$-$A on time & \\multicolumn{{4}}{{l}}{{{signed(ba.mean_diff, 3)}; {ba.wards_improved}}} \\\\",
             f"B$-$A+ on time / gap & \\multicolumn{{4}}{{l}}{{{signed(bap.mean_diff, 3)}; {bap.wards_improved} \\quad / \\quad "
             f"{signed(bapg.mean_diff, 3)}; {bapg.wards_improved}}} \\\\",
             f"C$-$B on time & \\multicolumn{{4}}{{l}}{{{signed(cb.mean_diff, 3)[:-1]}\\pm{cb.ci95:.3f}$; {cb.wards_improved} "
             f"({pv(cb.p_value)})}} \\\\",
             f"C$-$B gap / worst point & \\multicolumn{{4}}{{l}}{{{signed(cbg.mean_diff, 3)} ({pv(cbg.p_value)}) / "
             f"{signed(cbw.mean_diff, 3)} ({pv(cbw.p_value)})}} \\\\",
             f"C$-$B promise shift & \\multicolumn{{4}}{{l}}{{{signed(cbs.mean_diff)}~min; {cbs.wards_improved}}} \\\\"]
    return "\n".join(rows)


def sens_rows():
    t = pd.read_csv(f"{R}/table4_sensitivity.csv")
    lab = {"base": "Base case", "start delay U=30": "Start delay $U$=30", "start delay U=90": "Start delay $U$=90",
           "service CV x0.5": "Service CV $\\times$0.5", "service CV x1.5": "Service CV $\\times$1.5",
           "traffic x2": "Traffic var.\\ $\\times$2", "slot width 30": "Slot width 30", "slot width 90": "Slot width 90",
           "fleet norm 750 HH": "Norm 750 HH/veh.", "depot at farthest point": "Depot farthest"}
    M = ["Model A", "A+ (check)", "Model B", "Model C"]
    out = []
    for sc in lab:
        cells = []
        for w in ["Dodda Bidarakallu", "Nagasandra"]:
            r = t[(t.scenario == sc) & (t.ward == w)].iloc[0]
            for m in M:
                s = f"{r[m]:.3f}"[1:]
                cells.append(f"\\textbf{{{s}}}" if m == r.best else s)
        out.append(f"{lab[sc]:24s}& " + " & ".join(cells) + " \\\\")
    return "\n".join(out)


def splice(tex, label, body, start_after, end_before):
    i = tex.index(f"\\label{{{label}}}")
    a = tex.index(start_after, i) + len(start_after)
    b = tex.index(end_before, a)
    return tex[:a] + "\n" + body + "\n" + tex[b:]


tex = open(TEX).read()
tex = splice(tex, "tab:real", real_rows(),
             "Promise shift (min) & Updates/day & km \\\\\n\\midrule", "\\bottomrule")
tex = splice(tex, "tab:syn", syn_rows(), " & A & A+ & B & C \\\\\n\\midrule", "\\bottomrule")
tex = splice(tex, "tab:sens", sens_rows(), "Scenario & A & A+ & B & C & A & A+ & B & C \\\\\n\\midrule", "\\bottomrule")
open(TEX, "w").write(tex)
print("tables IV, V, VI regenerated from", R)
