#!/usr/bin/env bash
# Reproduce every number, table and figure in the paper from scratch (about 1 hour on a laptop).
# Results are deterministic: OR-Tools stops after a fixed number of solutions (decision D34),
# so a re-run gives the same numbers on any machine with the pinned package versions.
#   python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
#   bash reproduce.sh            # add --paper to also rebuild the PDF (needs LaTeX) and the Word copy
set -euo pipefail
cd "$(dirname "$0")"
python -m pytest -q                                   # 61 tests
python -m experiments.run_m3                          # real wards, sensitivity      -> results/tables/m3_*
rm -f results/tables/mc_per_ward.csv                  # run_mc resumes from this file; delete for a true re-run
python -m experiments.run_mc 30                       # 30 synthetic wards           -> results/tables/mc_*
python -m experiments.analyse_mc                      # all-policy summaries
python -m experiments.calibration_check               # Model C calibration check    -> results/tables/calibration_check.csv
python -m experiments.build_paper                     # paper tables                 -> results/paper/tables.md
python -m paper.make_figures                          # paper figures                -> paper/figs/
if [[ "${1:-}" == "--paper" ]]; then
  (cd paper && latexmk -pdf -interaction=nonstopmode main.tex && python make_docx.py)
fi
echo "Done. Compare results/paper/tables.md with the numbers in the paper."
