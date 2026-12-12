# Reliable and Equitable Collection Slots for Door-to-Door Waste Collection under Stochastic Delays: Evidence from Bengaluru

MSc Data Science research project, Department of Computer Science, CHRIST University, Bengaluru.
Authors: Abel Mathews, Aliya Zuha, Aniket Agarwal, Dr Vinay K (guide).

**Paper:** [`paper/main.pdf`](paper/main.pdf) (IEEE two-column draft) · Word copy:
[`paper/Reliable_Waste_Collection_Slots_Draft.docx`](paper/Reliable_Waste_Collection_Slots_Draft.docx)

## Question

If the city published a 60-minute collection slot for every street, how often would the auto tipper keep that
promise when start times, service times and traffic vary from day to day, and would the promise be equally
reliable for every neighbourhood?

| Model | Routes | Slot rule |
|---|---|---|
| **A** current practice | distance-first (real wards) / one vehicle per microplan block (synthetic) | timetable: slot centred on the planned time |
| A+ fairness check | same as A | expected-value timetable (includes the average late start) |
| **B** reliability-aware, static | workload-balanced | equal-reliability: slot end at the 90th percentile of simulated arrival |
| **C** reliability-aware, dynamic | workload-balanced | Model B + one calibrated slot re-announcement at 08:00 |

Monte Carlo replay is the **testing method** (slots set on TRAIN days, scored on 1,000-2,000 held-out TEST days
with common random numbers), not a model.

## Results

**30 synthetic wards, 60-minute slots** (mean across wards; paired comparisons in `results/paper/tables.md`):

| | On time | Neighbourhood gap | Worst point | Promise later than median arrival | Visits after 11:00 |
|---|---|---|---|---|---|
| Model A | 0.607 | 0.144 | 0.48 | -23 min (too early) | 9.4% |
| A+ (check) | 0.883 | 0.121 | 0.71 | +1 min | 9.4% |
| Model B | 0.906 | **0.049** | **0.85** | +6.5 min | 4.1% |
| Model C | **0.912** | 0.052 | 0.83 | +4.4 min | 4.1% |

- Model B beats A+ on the neighbourhood gap in 30/30 wards and on the on-time share in 29/30.
- The **slot rule**, not the routes, drives reliability and equity (Bq90 on status-quo blocks: 0.905, gap 0.050).
  Balanced workloads add 0.66 km per ward, cut the heaviest load from 1,808 to 1,178 households and halve visits
  after 11:00.
- Model C adds 0.7 points over B (29/30 wards) and promises 2.1 min earlier, but does not improve equity. Its
  08:00 forecast must be calibrated: uncalibrated, the update loses 4.7 points (all 30 wards).

**Real wards** (2,000 test days): Dodda Bidarakallu A 0.625 / A+ 0.902 / B 0.908 / C 0.923; Nagasandra
0.611 / 0.899 / 0.907 / 0.914. Model C's first-vs-last-stop gap is 0.00-0.02 (A+ 0.15-0.17).

**Sensitivity** (10 scenarios x 2 wards): C is best in 14/20 cases; A+ in the other 6, all easy conditions (low
service variability, 90-min slots, 750-household norm). B and C stay between 0.891 and 0.937 in every case;
A+ ranges 0.72-0.96. Models B and C hit a reliability *target*; they do not maximise the average.

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
bash reproduce.sh            # every number, table and figure in the paper (~1 hour); --paper also rebuilds PDF + Word
```

Results are **identical on every machine** with the pinned packages: random days use fixed seeds, and OR-Tools
first builds a feasible plan, then improves it for a fixed 1,000 solutions rather than a fixed time (decision
D34; verified by re-running from a fresh clone in a clean environment). `python -m pytest -q` runs 62 tests
(~70 s).

## Repository

```
paper/                 the paper: main.tex (+ main_ieeetran.tex for Overleaf), sections/, figs/, refs.bib,
                       main.pdf, Word copy; make_figures.py, fill_tables.py, make_docx.py build its parts
results/paper/         every number in the paper (tables.md is the readable version)
results/tables/        raw experiment outputs (CSV) behind those tables
experiments/           run_m3.py (real wards + sensitivity), run_mc.py + analyse_mc.py (30 synthetic wards),
                       calibration_check.py (Model C), build_paper.py (paper tables);
                       run_toy.py and run_m2.py are earlier validation milestones (toy check, solver vs exact)
src/                   real_instance.py (wards, OSM roads, collection points), synth.py (synthetic wards),
                       ortools_solver.py (routing), slots.py (uncertainty, slot rules, 08:00 update),
                       evaluate.py, enumerate_solver.py (exact solver for small checks), instance.py, traffic.py
data/raw/              ward boundaries (KML), OSM road network, BBMP microplans; sources in data/raw/README.md
data/config/           every real-area parameter with its source label
data/derived/          derived real-ward inputs (collection points, travel matrices, microplan blocks)
data/synthetic/        toy instance used by the tests
docs/decision_log.md   every modelling decision (D1-D34) and why
docs/literature_review.md  abstract-level review of the 39 references
tests/                 62 tests
```

## Data

All inputs are public: GBA ward boundaries (2025, via OpenCity), OpenStreetMap roads, Census 2011 population,
and BBMP solid-waste ward microplans (2017). Variability of start times, service and traffic is assumed (no GPS
data exist for Bengaluru's auto tippers) and tested in the sensitivity analysis. The depot location is not public;
a placeholder is used and tested. Details: `data/raw/README.md`, `data/config/real_area.json`, and Table II of
the paper.
