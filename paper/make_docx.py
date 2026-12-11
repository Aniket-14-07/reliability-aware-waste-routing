"""Word (.docx) version of the paper draft, for review and comments (single column).

The PDF from main.tex stays the submission version. This script rebuilds the same text, tables, equations,
figures and numbered references into a .docx with pandoc.

Run after compiling main.tex (it reads main.aux / main.bbl for reference numbers):
    cd paper && latexmk -pdf main.tex && python make_docx.py
Output: paper/Reliability_Waste_Collection_Draft.docx
"""
import os
import re
import subprocess

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build_docx")
OUT = os.path.join(HERE, "Reliability_Waste_Collection_Draft.docx")
SECTIONS = ["introduction", "related_work", "problem", "models", "experiments", "results", "discussion",
            "conclusion"]
TITLE = ("Reliability-Aware Routing for Door-to-Door Waste Collection under Stochastic Delays: "
         "Published Collection Slots and Neighbourhood Service Equity in Bengaluru")
ALGORITHM = r"""
\paragraph{Algorithm 1: 08:00 slot update of Model C (one day).}
Input: routes $\pi_v$; Model B slots $a$; forecast draws $\{F^m,\eta^m\}_{m=1}^{M}$; offsets $\hat Q_{v,h}$.
\begin{enumerate}
\item For each vehicle $v$:
\item \quad $k\gets$ last point of $\pi_v$ started by $\theta$; observe its start $B_k$.
\item \quad $\hat r_v\gets$ observed / nominal time from first to last started point, clipped to $[0.5,3]$.
\item \quad $t^m\gets\max(\theta,\,B_k+s_k\hat r_v)$ for all $m$ ($t^m\gets d_v$ if nothing started).
\item \quad For each point $j$ after $k$ on $\pi_v$, $h=1,2,\dots$:
\item \quad\quad $A^m_j\gets t^m+\tau_{\mathrm{prev},j}F^m_j$ for all $m$; $m_j\gets\mathrm{median}_m A^m_j$.
\item \quad\quad $a'\gets\max(0,\,m_j+\hat Q_{v,\min(h,4)}-W)$.
\item \quad\quad If $a'\geq\theta+30$ then $a_j\gets a'$ (re-announce with notice).
\item \quad\quad $t^m\gets\max(A^m_j,a_j)+s_j\hat r_v\eta^m_j$ for all $m$.
\item Return the updated slots $a$.
\end{enumerate}
"""


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def figures():
    os.makedirs(BUILD, exist_ok=True)
    for f in os.listdir(os.path.join(HERE, "figs")):
        if f.endswith(".pdf"):
            run(["pdftoppm", "-r", "300", "-png", "-singlefile", os.path.join(HERE, "figs", f),
                 os.path.join(BUILD, f[:-4])])
    # framework diagram (TikZ) -> standalone PNG
    src = open(os.path.join(HERE, "sections", "models.tex")).read()
    tikz = src[src.index(r"\begin{tikzpicture}"):src.index(r"\end{tikzpicture}") + len(r"\end{tikzpicture}")]
    with open(os.path.join(BUILD, "fig_framework.tex"), "w") as fh:
        fh.write("\\documentclass[border=4pt]{standalone}\n\\usepackage[T1]{fontenc}\\usepackage{mathptmx}"
                 "\\usepackage{tikz}\\usetikzlibrary{positioning,arrows.meta,fit}\n\\begin{document}\n"
                 + tikz + "\n\\end{document}\n")
    run(["pdflatex", "-interaction=nonstopmode", "fig_framework.tex"], cwd=BUILD, stdout=subprocess.DEVNULL)
    run(["pdftoppm", "-r", "300", "-png", "-singlefile", "fig_framework.pdf", "fig_framework"], cwd=BUILD)


def citations():
    aux = open(os.path.join(HERE, "main.aux")).read()
    num = dict(re.findall(r"\\bibcite\{([^}]+)\}\{(\d+)\}", aux))
    bbl = open(os.path.join(HERE, "main.bbl")).read()
    items = re.findall(r"\\bibitem\{([^}]+)\}\s*(.*?)(?=\\bibitem|\\end\{thebibliography\})", bbl, re.S)
    refs = "\\section*{References}\n\\begin{enumerate}\n"
    for key, text in sorted(items, key=lambda kv: int(num[kv[0]])):
        text = re.sub(r"\\newblock\s*", "", text).strip()
        text = re.sub(r"\\url\{([^}]*)\}", r"\1", text)
        refs += f"\\item[{{[{num[key]}]}}] {text}\n"
    return num, refs + "\\end{enumerate}\n"


def simplify_tables(t):
    """pandoc cannot read note rows, cmidrules or @{} in column specs: turn note rows into a paragraph
    after the table, expand \\multicolumn{k}{l}{x} into x plus empty cells, drop cmidrules and @{}."""
    def fix(env):
        notes = []
        def note(m):
            notes.append(m.group(1))
            return ""
        env = re.sub(r"\\multicolumn\{\d+\}\{@\{\}p\{[^}]*\}@\{\}\}\{(.*?)\}\s*\\end\{tabular\}",
                     lambda m: (notes.append(m.group(1)) or "") + "\\end{tabular}", env, flags=re.S)
        env = re.sub(r"\\multicolumn\{(\d+)\}\{@\{\}l@\{\}\}\{(.*?)\}\s*\\\\",
                     lambda m: m.group(2) + " &" * (int(m.group(1)) - 1) + r" \\", env)
        env = re.sub(r"\\multicolumn\{(\d+)\}\{l\}\{(.*?)\}",
                     lambda m: m.group(2) + " &" * (int(m.group(1)) - 1), env)
        env = re.sub(r"\\cmidrule(\([a-z]+\))?\{[^}]*\}", "", env)
        env = env.replace("@{}", "").replace("\\quad ", "")
        env = env.replace("{table*}", "{table}")
        env = re.sub(r"\\textbf\{\{\[\}", "{[}", env)
        if notes:
            env = env.replace("\\end{table}", "\\end{table}\n\n\\emph{Note.} " + notes[0] + "\n")
        return env
    return re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", lambda m: fix(m.group(0)), t, flags=re.S)


def plain_numbers(t):
    """Simple math (signed numbers, +/-, p-values) as plain text so it reads cleanly in Word tables."""
    t = t.replace(r"$\pm$", "\u00b1").replace(r"$-$", "\u2212").replace(r"$\times$", "\u00d7")
    t = re.sub(r"\$([+-]?)(\d[\d.,]*)\$", lambda m: m.group(1).replace("-", "\u2212") + m.group(2), t)
    t = re.sub(r"\$\\pm\s*([\d.]+)\$", lambda m: "\u00b1" + m.group(1), t)
    t = re.sub(r"\$([+-]?)([\d.]+)\\pm([\d.]+)\$",
               lambda m: m.group(1).replace("-", "\u2212") + m.group(2) + "\u00b1" + m.group(3), t)
    t = re.sub(r"\$p\s*([<=])\s*([\d.]+)\$", lambda m: f"p {m.group(1)} {m.group(2)}", t)
    return t


def body(num):
    def cite(m):
        return "{[}" + ", ".join(num[k.strip()] for k in m.group(1).split(",")) + "{]}"

    out = []
    for s in ["abstract"] + SECTIONS:
        t = open(os.path.join(HERE, "sections", s + ".tex")).read()
        if s == "abstract":
            t = t.replace(r"\begin{abstract}", r"\paragraph{Abstract.}").replace(r"\end{abstract}", "")
            t = t.replace(r"\begin{IEEEkeywords}", r"\paragraph{Index Terms.}").replace(r"\end{IEEEkeywords}", "")
        t = re.sub(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}",
                   lambda m: r"\includegraphics[width=0.8\textwidth]{fig_framework.png}", t, flags=re.S)
        t = re.sub(r"\\begin\{algorithm\}.*?\\end\{algorithm\}", lambda m: ALGORITHM, t, flags=re.S)
        t = re.sub(r"\\includegraphics\[[^\]]*\]\{figs/([^}]+)\.pdf\}",
                   lambda m: r"\includegraphics[width=\textwidth]{" + m.group(1) + ".png}", t)
        t = re.sub(r"~?\\cite\{([^}]+)\}", lambda m: " " + cite(m), t)
        t = re.sub(r"\\footnote\{\\todo\{([^}]*)\}\}", r" \\todo{\1}", t)
        t = re.sub(r"\\todo\{([^}]*)\}", r"\\textbf{{[}TO FILL: \1{]}}", t)
        t = t.replace(r"\footnotesize", "").replace(r"\scriptsize", "")
        t = re.sub(r"\\setlength\{\\tabcolsep\}\{[^}]*\}", "", t)
        t = re.sub(r"L\{([^}]*)\}", r"p{\1}", t)               # custom ragged column type -> p
        t = re.sub(r"\\multirow\{\d+\}\{\*\}\{([^}]*)\}", r"\1", t)
        t = simplify_tables(t)
        t = plain_numbers(t)
        t = t.replace("{figure*}", "{figure}")              # pandoc drops captions of figure*
        t = t.replace(r"\1\{", r"\mathbf{1}\{").replace(r"\E[", r"\mathbb{E}[")
        out.append(t)
    return "\n".join(out)


def number_captions(tex):
    """pandoc drops LaTeX numbering: prefix captions with Fig. n / Table N (roman) in source order."""
    fig, tab = 0, 0
    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    labels = {}
    parts = re.split(r"(\\begin\{(?:figure\*?|table\*?)\}.*?\\end\{(?:figure\*?|table\*?)\})", tex, flags=re.S)
    for i, p in enumerate(parts):
        m = re.match(r"\\begin\{(figure|table)", p)
        if not m:
            continue
        lab = re.search(r"\\label\{([^}]+)\}", p)
        if m.group(1) == "figure":
            fig += 1; name = f"Fig. {fig}."; labels[lab.group(1) if lab else ""] = str(fig)
        else:
            name = f"TABLE {roman[tab]}."; tab += 1; labels[lab.group(1) if lab else ""] = roman[tab - 1]
        parts[i] = re.sub(r"\\caption\{", lambda _m: r"\caption{" + name + " ", p, count=1)
    tex = "".join(parts)
    # cross-references to figures, tables, sections, equations and the algorithm
    aux = open(os.path.join(HERE, "main.aux")).read()
    for k, v in re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", aux):
        labels.setdefault(k, v)
    tex = re.sub(r"\\eqref\{([^}]+)\}", lambda m: f"({labels.get(m.group(1), '?')})", tex)
    tex = re.sub(r"\\ref\{([^}]+)\}", lambda m: labels.get(m.group(1), "?"), tex)
    return tex


def style_docx(path):
    d = Document(path)
    by = {st.name.lower(): st for st in d.styles}
    for name in ["Normal", "Body Text", "First Paragraph", "Compact", "Abstract", "Caption", "Image Caption",
                 "Table Caption"]:
        if name.lower() in by:
            st = by[name.lower()]
            st.font.name = "Times New Roman"
            st.font.size = Pt(10 if "Caption" in name else 11)
            if st._element.rPr is not None and st._element.rPr.rFonts is not None:
                st._element.rPr.rFonts.set(
                    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", "Times New Roman")
    for name, size in [("Title", 18), ("Heading 1", 13), ("Heading 2", 11.5), ("Heading 4", 11)]:
        if name.lower() in by:
            st = by[name.lower()]
            st.font.name = "Times New Roman"; st.font.size = Pt(size); st.font.color.rgb = RGBColor(0, 0, 0)
            st.font.bold = name != "Heading 2"
            st.font.italic = name == "Heading 2"
    # author block right after the title
    title = d.paragraphs[0]
    anchor = title._p
    for line in reversed(["Abel Mathews\u00b9, Aliya Zuha\u00b2, Aniket Agarwal\u00b3, Dr Vinay K\u2074",
                          "\u00b9,\u00b2,\u00b3Masters in Data Science, \u2074Assistant Professor",
                          "Department of Computer Science, CHRIST University, Bengaluru, India"]):
        new = d.add_paragraph(line)
        new.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in new.runs:
            r.font.name = "Times New Roman"; r.font.size = Pt(10.5)
            r.italic = not line.startswith("Abel")
        anchor.addnext(new._p)
    # highlight placeholders in red (from "[TO FILL" to the closing bracket)
    for p in d.paragraphs:
        on = False
        for r in p.runs:
            if "TO FILL" in r.text or r.text.strip().startswith("[") and r.bold:
                on = True
            if on:
                r.font.color.rgb = RGBColor(0xC0, 0, 0)
                if "]" in r.text:
                    on = False
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        r.font.size = Pt(9); r.font.name = "Times New Roman"
    d.save(path)


def main():
    figures()
    num, refs = citations()
    tex = number_captions(body(num))
    doc = ("\\documentclass{article}\n\\usepackage{amsmath,amssymb,graphicx,booktabs}\n"
           f"\\title{{{TITLE}}}\n\\begin{{document}}\n\\maketitle\n{tex}\n{refs}\n\\end{{document}}\n")
    src = os.path.join(BUILD, "paper_docx.tex")
    open(src, "w").write(doc)
    run(["pandoc", src, "-f", "latex", "-t", "docx", "-o", OUT, "--resource-path", BUILD])
    style_docx(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
