# Paper — final draft v4 (16 Dec 2026)

| File | What |
|---|---|
| `main.pdf` | Compiled draft (IEEE conference layout, 9 pages) |
| `fill_tables.py` | Writes Tables IV-VI in `sections/results.tex` from `results/paper/*.csv` (no hand-typed numbers) |
| `main.tex` | Builds here with standard LaTeX: `cd paper && latexmk -pdf main.tex` |
| `main_ieeetran.tex` | Same paper with the official `IEEEtran` class — compile on Overleaf (upload the whole `paper/` folder) |
| `sections/*.tex` | One file per section; edit these, both main files pick them up |
| `refs.bib` | 39 references, all checked against publisher/index records |
| `figs/*.pdf` | Vector figures; regenerate with `python -m paper.make_figures` (run from repo root) |
| `make_figures.py` | Figure code (reads `results/tables/*.csv`) |
| `Reliable_Waste_Collection_Slots_Draft.docx` | Word review copy (single column); rebuild with `python make_docx.py` after compiling main.tex |

Numbers in the text come from `results/paper/tables.md` (built by `experiments/build_paper.py`) and
`results/tables/calibration_check.csv` (built by `experiments/calibration_check.py`). After a re-run (`bash reproduce.sh`),
run `python paper/fill_tables.py` to refresh Tables IV-VI, then check the numbers quoted in the prose of
`sections/results.tex`, `abstract.tex`, `discussion.tex` and `conclusion.tex`.

Venue not chosen yet. 9 pages fits most journals; many IEEE conferences cap at 6–8 pages. To shorten: move Table I
and Algorithm 1 to an appendix, merge Figs. 4 and 6, and cut Section II-D to two sentences.

Literature notes: `../docs/literature_review.md` (abstract-level; five papers marked READ IN FULL).
