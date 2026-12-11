# Paper — first draft (10 Dec 2026)

| File | What |
|---|---|
| `main.pdf` | Compiled draft (IEEE conference layout, 9 pages) |
| `main.tex` | Builds here with standard LaTeX: `cd paper && latexmk -pdf main.tex` |
| `main_ieeetran.tex` | Same paper with the official `IEEEtran` class — compile on Overleaf (upload the whole `paper/` folder) |
| `sections/*.tex` | One file per section; edit these, both main files pick them up |
| `refs.bib` | 39 references, all checked against publisher/index records |
| `figs/*.pdf` | Vector figures; regenerate with `python -m paper.make_figures` (run from repo root) |
| `make_figures.py` | Figure code (reads `results/tables/*.csv`) |
| `Reliability_Waste_Collection_Draft.docx` | Word review copy (single column); rebuild with `python make_docx.py` after compiling main.tex |

Numbers in the text come from `results/paper/tables.md` (built by `experiments/build_paper.py`) and
`results/tables/calibration_check.csv` (built by `experiments/calibration_check.py`). If an experiment is re-run,
regenerate both, then update the numbers in `sections/results.tex`, `abstract.tex` and `conclusion.tex`.

Red bracketed text = placeholders the team must fill: department, emails, repository URL, acknowledgement,
author order / guide as co-author.

Venue not chosen yet. 9 pages fits most journals; many IEEE conferences cap at 6–8 pages. To shorten: move Table I
and Algorithm 1 to an appendix, merge Figs. 4 and 6, and cut Section II-D to two sentences.

Literature notes: `../docs/literature_review.md` (abstract-level; five papers marked READ IN FULL).
