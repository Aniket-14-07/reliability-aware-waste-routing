# Paper outline (2026-12-03, three-model framing D27)

**Title (D26, to confirm with guide):** Reliability-Aware Routing for Door-to-Door Waste Collection under Stochastic Delays: Published Collection Slots and Neighbourhood Service Equity in Bengaluru

**Type:** policy paper with a simulation study. All tables and figures: `results/paper/` (regenerate with `python -m experiments.build_paper`; `tables.md` is the readable version).

## 1. Introduction (team)
- Door-to-door collection is the city's main contact with households. Residents complain auto tippers come at unpredictable times (Deccan Herald). No auto tipper is GPS-tracked (BSWML: 0 of 5,150), so reliability is not measured today.
- Research question: if the city published a collection slot for every street, how should routes and slots be planned so that the promise is kept reliably and equally across neighbourhoods, under day-to-day delays?
- Contributions: (1) a slot-reliability formulation of stochastic CVRPTW for municipal waste collection; (2) three models compared on a real two-ward case and 30 synthetic wards calibrated on BBMP microplans; (3) a calibrated (split-conformal) mid-morning slot update; (4) policy recommendations.

## 2. Related work (team; 15-20 papers)
Time-window assignment VRP; VRP with stochastic travel/service times; municipal solid waste collection routing (India); service equity in public services; (new) conformal / quantile forecasting of arrival times.

## 3. Data - Table 1 (`table1_data.csv`)

## 4. Method
- 4.1 Routing: CVRPTW, OR-Tools, verified against exact enumeration (41/41). Distance-first vs balanced (global-span cost; synthetic: max 1.05 x average load).
- 4.2 Uncertainty: start delay U(0, 60); service x truck-day (CV 0.15) and point (CV 0.20) lognormal factors; traffic lognormal (city x ward). TRAIN days set slots; held-out TEST days score them (common random numbers).
- 4.3 Slots: 60-min published slot per collection point; truck waits if early; on time = service starts by slot end.
- 4.4 Three models: A (timetable), B (balanced + slot end at 90th percentile), C (B + one update at 08:00 with 30-min notice). A+ (expected-value timetable) as a fairness check.
- 4.5 Model C calibration (D28): TRAIN split into forecast draws / calibration days; offset = 90th percentile of forecast error per route and per points-ahead bucket. Explain why: uncalibrated update fell to 0.84 vs 0.91.
- 4.6 Evaluation: Monte Carlo replay; real wards 2,000 test days; synthetic wards 1,000 test days each, 30 wards, paired t-tests across wards.
- 4.7 Metrics: on-time share, worst point, neighbourhood (microplan block) gap, first-vs-last stop gap, minutes late, promise shift, visits after 11:00, km.

## 5. Results
- 5.1 Study area - Fig 1 (`fig1_map.png`).
- 5.2 Real wards - Table 2, Fig 2. A 0.61-0.62; A+ 0.90; B 0.90; C 0.91-0.92. Unreliability is positional: A+ last stop 0.82-0.85; B 0.89-0.90; C 0.91-0.92 (first-last gap 0.00-0.02). C - B = +1.2 to +1.5 pts (paired, same days, balanced routes).
- 5.3 Synthetic wards - Table 3, Fig 3. A 0.607 / A+ 0.883 / B 0.905 / C 0.912. Gap 0.144 / 0.121 / 0.048 / 0.052. B beats A+ in 29/30 wards on time and 30/30 on gap; promises ~6 min later. C vs B: +0.6 pts, promises 2.2 min earlier, gap unchanged, worst point -2.4 pts. Balanced workloads: visits after 11:00 9.4% -> 4.3%, max load 1,808 -> 1,178 HH, +1.1 km.
- 5.4 Slot width - Fig 4: with 30-min slots only B and C stay near 90% (A+ 0.71, A 0.34).
- 5.5 Sensitivity - Table 4: C best in 14/20; A+ best in 6/20 easy cases. B and C stay within 0.886-0.937 in all cases; A+ 0.72-0.96.

## 6. Discussion / policy recommendations
1. Never publish times from an ideal timetable (biggest single failure: ignores the average late start).
2. Set each slot end at a common reliability target (Model B): this is what makes promises equal across neighbourhoods and robust to hard conditions. Cost: promises ~6-7 min later than the typical arrival.
3. A calibrated 08:00 re-announcement (Model C) adds a little reliability and earlier promises; it does not improve equity. Do not update from an uncalibrated forecast.
4. Cap workload per vehicle (balanced blocks) so collection ends by 11:00.
5. In easy conditions a simple expected-value timetable is enough; Monte Carlo pays off when variability is high or slots are narrow.
6. GPS-track auto tippers so the variability parameters can be measured.

## 7. Limitations
- Variability parameters assumed (no public data); sensitivity grid reported.
- Census 2011 population; microplan from 2017; one ward's microplan calibrates all synthetic wards.
- Depot location is a placeholder (results change by <= 0.03).
- Collection points aggregate streets; multi-trip operation not modelled.
- Balanced routes come from time-limited OR-Tools runs (run-to-run differences ~0.001 in on-time share).
- Model B/C target 90%; a different target trades reliability against later promises.

## 8. Future work
City-scale (virtual city); calibrate with GPS data; choose the reliability target per ward with residents.
