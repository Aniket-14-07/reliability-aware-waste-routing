# Reliability-Aware Waste Collection Routing (Bengaluru)

MSc Data Science research project, CHRIST (Deemed to be University), Bengaluru.
Team: Abel Mathews, Aliya Zuha, Aniket Agarwal. Guide: Dr. Vinay K.

**Title (D26, to confirm with guide):** *Reliability-Aware Routing for Door-to-Door Waste Collection under Stochastic Delays: Published Collection Slots and Neighbourhood Service Equity in Bengaluru*

**Question:** If every street gets a published collection slot, how often does the auto tipper keep that promise when start times, service times and traffic vary from day to day, and is the promise equally reliable for every neighbourhood? Three models (D27):

| Model | Routes | Slot rule |
|---|---|---|
| **A** current practice | distance-first (real wards) / microplan blocks (synthetic) | timetable: slot centred on the planned time |
| (A+ fairness check) | same as A | expected-value timetable (includes the average late start) |
| **B** reliability-aware, static | balanced workload | equal-reliability: slot end at the 90th percentile of simulated arrival |
| **C** reliability-aware, dynamic | balanced workload | Model B + one calibrated slot update at 08:00 |

Monte Carlo is the **testing method** (1,000-2,000 held-out random days, common random numbers), not a model.

**Paper first draft (2026-12-10):** `paper/main.pdf` (sources in `paper/`, literature notes in `docs/literature_review.md`).

## Final results (2026-12-11, deterministic solver D34) - paper tables and figures in `results/paper/`

`results/paper/tables.md` has all tables; `bash reproduce.sh` regenerates every number from scratch.

**30 synthetic wards, 60-min slots (mean, paired 95% CI across wards):**

| | On time | Neighbourhood gap | Worst point | Promise later than median by | Visits after 11:00 |
|---|---|---|---|---|---|
| Model A | 0.607 | 0.144 | 0.48 | -23 min (too early) | 9.4% |
| A+ (check) | 0.883 | 0.121 | 0.71 | +1 min | 9.4% |
| Model B | 0.906 | **0.049** | **0.85** | +6.5 min | 4.1% |
| Model C | **0.912** | 0.052 | 0.83 | +4.4 min | 4.1% |

- B vs A: +29.9 pts on time, gap -0.094, worst point +0.38 (better in 30/30 wards). B vs A+: +2.3 pts (29/30), gap -0.072 (30/30).
- C vs B: +0.7 pts on time (29/30 wards, p < 0.001) and promises 2.1 min earlier; gap unchanged (p = 0.36); worst point -2.6 pts. The update helps the average and the promise time, not equity.
- Balanced workloads cost +0.66 km per ward (1.4%) and cut the heaviest load from ~1,808 to ~1,178 households.
- The slot rule, not the routes, drives reliability and equity: Bq90 on status-quo blocks gives 0.905 / gap 0.050.

**Real wards (2,000 test days):** Dodda Bidarakallu A 0.625 / A+ 0.902 / B 0.908 / C 0.923; Nagasandra 0.611 / 0.899 / 0.907 / 0.914. Model C has a first-vs-last-stop gap of 0.00-0.02 (A+ 0.15-0.17, A 0.35-0.42).

**Sensitivity (10 scenarios x 2 wards = 20 cases):** C has the highest on-time share in 14/20. A+ wins the other 6, all EASY cases (service variability x0.5, 90-min slots, 750-HH fleet norm), where it reaches 0.93-0.96 while B and C stay near their 90% target. B and C stay between 0.891 and 0.937 in every case; A+ ranges 0.72-0.96 and falls to 0.72 with 30-min slots and 0.81 with 90-min start delays. Model B/C are a reliability *target*, not a maximiser.

**Model C method note (D28/D31):** the 08:00 re-forecast is calibrated on held-out TRAIN days (split conformal, per route and per number of points ahead). Without calibration the update lowers reliability on all 30 synthetic wards (0.858 vs 0.906 static; re-announced slots kept 72% vs 89% calibrated), because the forecast's spread ignores the error in the truck's estimated slowdown.

> **Data honesty.** Every parameter is labelled OBSERVED / SOURCED / DERIVED / ASSUMED in `data/config/real_area.json`. Road network and ward boundaries are OBSERVED. Window and fleet norm are SOURCED. Point placement and demand are DERIVED. Speeds, household size and service time are ASSUMED until calibrated. Traffic randomness is SYNTHETIC. The depot is a PLACEHOLDER until `data/raw/facilities.json` is filled. No result here describes actual GBA/BBMP collection performance.

## Status

| Milestone | What | Status |
|---|---|---|
| M1 | Toy end-to-end: 6 stops, 2 wards, 2 trucks, exact solver, traffic simulator, reliability metrics | **Done** |
| M2 | OR-Tools Model A, checked against M1 exact answers; real road network for Nagasandra + Dodda Bidarakallu | **Done** (depot = placeholder until facilities.json) |
| M3 | Published slots under uncertainty: Models A, B, C on the real area + sensitivity | **Done** (depot = placeholder) |
| M4 | Monte Carlo policy study: 30 synthetic wards calibrated on BBMP microplan + real network; 5 slot policies x 2 workload designs x 3 slot widths | **Done** |
| M5 | Three-model framing (D27); Model C = Bq90 + calibrated 08:00 update (D28); re-run everything; paper tables and figures | **Done** (2026-12-03) |
| M6 | Paper writing | First draft done (2026-12-10), team review next |

## Quick start

```bash
pip install -r requirements.txt
bash reproduce.sh                # EVERYTHING in the paper, from scratch (~1 h); add --paper to rebuild PDF + Word
# or step by step:
python -m pytest -q              # 62 tests should pass (~70 s)
python -m experiments.run_m3     # (~25 min) real wards, 6 slot policies x 2 route designs, sensitivity
rm -f results/tables/mc_per_ward.csv   # run_mc RESUMES from this file - delete it for a true re-run
python -m experiments.run_mc 30  # (~20 min) Monte Carlo over 30 synthetic wards
python -m experiments.analyse_mc # all-policy summary tables + figures
python -m experiments.calibration_check  # (~15 min) raw vs calibrated 08:00 update, 30 wards
python -m experiments.build_paper # paper tables -> results/paper/tables.md
python -m paper.make_figures     # paper figures -> paper/figs/
```

**Reproducibility (D34, 2026-12-11).** Results are identical on every re-run and every machine with the pinned
packages: OR-Tools first builds a feasible plan, then improves it for a fixed 1,000 solutions instead of a fixed
time (a time limit made balanced routes depend on machine speed). Random days use fixed seeds. Verified by a fresh
clone + clean virtual environment re-run.

```bash
python -m experiments.run_toy    # M1 table -> results/tables/toy_m1.csv
python -m experiments.run_m2     # M2 (~4 min): solver comparison (uses the legacy time-limited search on purpose)
```

## Earlier milestones (kept for the record; numbers superseded by the final results above)

## M2 results (2026-11-18)

**Solver check.** OR-Tools Model A gives the exact optimum on the toy and on 40 random tiny instances (41/41; 8 infeasible, both agree). Table: `results/tables/m2_ortools_vs_exact.csv`.

**Real area.** 60 collection points on real Nagasandra + Dodda Bidarakallu streets (30 each, split by population), 12,686 households, full one-way-aware travel-time matrix. Median network speed 16.6 km/h (TomTom 2025 city average is also 16.6 km/h). Dodda Bidarakallu has 95 km of collection streets vs 42 km in Nagasandra for a similar population, so its points are more spread out. Files: `data/derived/`, map `results/figures/m2_real_points_and_model_a.png`.

**Model A on the real area (PLACEHOLDER depot, so not a result):** best 57.7 km with 13-14 auto tippers; different search settings differ by up to 10.7% in distance, so Model A must be best-of-several runs (`m2_real_model_a_stability.csv`).

### D14 resolved -> option 1 (see M3)

## M3 results (2026-11-20) - published collection slots

Travel is ~6% of an auto tipper's day, so the question became: **how often does the truck arrive by the end of the slot it promised?** Each ward runs its own fleet (D16). All three models use the same distance-first routes; only the slot rule differs (D17). 2,000 test days, common random numbers, 95% CIs.

| Ward | A timetable | B simulation-based | C + 08:00 update | first stop (B) | last stop (B) |
|---|---|---|---|---|---|
| Dodda Bidarakallu (8 trucks) | 0.625 | 0.893 | 0.929 | 0.985 | 0.833 |
| Nagasandra (7 trucks) | 0.613 | 0.890 | 0.918 | 0.987 | 0.810 |

Paired gains: B-A = +0.27 (CI +/-0.005), C-B = +0.03 (CI +/-0.002) in both wards.

Findings (all PLACEHOLDER depot; depot sensitivity shows <=0.03 change):
1. **Most of the gain comes from how slots are set, not from routing.** Makespan-balanced routes change B by <=0.01.
2. **A's low score is mostly bias:** its timetable ignores the average start delay. With start delay up to 30 min instead of 60, A rises to 0.83 (B 0.92).
3. **No meaningful ward gap** (<=2.9 points in every case). **Unreliability is positional:** later stops in a route are less reliable (B: 0.98 first vs 0.81-0.83 last). C narrows this.
4. Ordering A < B < C holds in all 9 sensitivity cases (`results/tables/m3_sensitivity.csv`).

Figure: `results/figures/m3_reliability_by_position.png`. Questions for the guide: `docs/questions_for_guide.md`.

## M4 results (2026-11-23) - Monte Carlo policy study (paper's main evidence)

Working title: *From Timetables to Reliable Collection Slots: A Monte Carlo Policy Analysis of Door-to-Door Waste Collection in Bengaluru* (D20).

30 synthetic wards whose blocks are resampled from BBMP's 2017 microplan for ward 40 (530-2,305 households per vehicle) and whose travel times follow the real road network. 60-min slots, 1,000 test days per ward, paired 95% CIs across wards.

| Policy | On time (balanced) | Neighbourhood gap | Promise later by |
|---|---|---|---|
| A  timetable (nothing goes wrong) | 0.607 | 0.249 | -23 min (too early) |
| A+ expected-value timetable | 0.885 | 0.129 | +1 min |
| B  Monte Carlo median | 0.876 | 0.141 | 0 |
| Bq90 equal-reliability slots | 0.905 | **0.048** | +7 min |
| C  B + 08:00 update | **0.908** | 0.111 | 0 |

- A -> A+ is the big win (+27.8 pts): publish times that include the average late start.
- Monte Carlo median slots (B) add nothing over A+; Monte Carlo pays off for **equal-reliability slots (Bq90)**, which cut the neighbourhood gap by two-thirds, and stay near 90% even with 30-min slots (others 0.70-0.75).
- **Balanced workloads** (no vehicle over ~1.05 x average) do not change slot reliability but cut visits after 11:00 from 9.4% to 4.5% and the heaviest load from ~1,808 to ~1,179 households, for +1.4 km per ward.
- The real two-ward case study shows the same pattern (A+ >= B in 18/18 sensitivity cases).

Tables: `results/tables/mc_summary.csv`, `mc_paired.csv`. Figures: `mc_policy_tradeoff.png`, `mc_slot_width.png`. Paper plan: `docs/paper_outline.md`.

## How the model works (simple version)

1. **Plan.** Model A picks the shortest routes that are on time with normal traffic. Model B also demands that every ward is on time in at least `rho` of the practice (TRAIN) traffic days.
2. **Simulate.** Each traffic day slows every trip by a random factor: one city-wide factor x one factor for the ward the trip ends in. Factors average 1.
3. **Score.** On 2,000 new (TEST) traffic days, the same for every model:
   - `p_i` = share of days stop *i* is served on time
   - `R_w` = average `p_i` in ward *w*
   - gap = best ward minus worst ward; `min_R` = worst ward
4. **Timing rule.** Truck waits if early; on time means service starts by the window end.

## Files

```
data/raw/        real inputs (see data/raw/README.md for sources)
data/synthetic/  made-up inputs, clearly labelled
src/instance.py          load an instance, build distance & time matrices
src/traffic.py           seeded traffic scenarios (TRAIN seed 1001, TEST seed 2002)
src/evaluate.py          simulate a plan, compute p_i, R_w, gap, min_R, minutes late
src/enumerate_solver.py  exact solver for tiny instances (tries all 2,520 plans)
src/ortools_solver.py    Model A with OR-Tools (any size), float re-check of every plan
src/slots.py             slot model, uncertainty, slot policies A, A+, B, Bq90, C, Cq90 (calibrated 08:00 update)
experiments/build_paper.py  final paper tables + figures (results/paper/)
src/synth.py             synthetic wards calibrated on BBMP microplan + real network
docs/paper_outline.md    paper structure, numbers, figures to use
src/real_instance.py     real wards + OSM roads -> collection points + travel-time matrix
data/config/real_area.json  every real-area parameter with its source label
experiments/run_m2.py    M2 experiment
experiments/run_toy.py   M1 experiment
tests/test_toy.py        acceptance tests
docs/decision_log.md     every modelling decision and why
```

## M1 hand check (route depot -> 2 -> 6 -> 5 -> 4, no traffic)

Road km = straight-line km x 1.3. Speed 18 km/h into ward A, 12 km/h into ward B. Service 20 min. Window 30–150 min (07:00–09:00, t=0 is 06:30).

| Leg | km | minutes | arrive | start | leave |
|---|---|---|---|---|---|
| depot -> 2 | 2.76 | 9.19 | 9.19 | **30.00** (waits) | 50.00 |
| 2 -> 6 | 4.16 | 20.81 | 70.81 | 70.81 | 90.81 |
| 6 -> 5 | 1.30 | 6.50 | 97.31 | 97.31 | 117.31 |
| 5 -> 4 | 1.45 | 7.27 | 124.58 | 124.58 | 144.58 |

All starts are before 150, so all four stops are on time. `tests/test_toy.py` checks these exact numbers.
