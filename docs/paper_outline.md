# Paper outline (working draft, 2026-11-23)

**Working title:** From Timetables to Reliable Collection Slots: A Monte Carlo Policy Analysis of Door-to-Door Waste Collection in Bengaluru

**Type:** policy paper with a simulation study (decision D20).

## 1. Problem (why this matters)
- Door-to-door collection is the city's main contact point with households. Residents complain that auto tippers come at unpredictable times (Deccan Herald). No auto tipper is GPS-tracked (BSWML: 0 of 5,150), so the city cannot even measure reliability today.
- Research question: if the city published a collection slot for every street, which way of setting slots and workloads would make those promises reliable and fair across neighbourhoods?

## 2. Data (all public; state every label)
| Item | Source | Label |
|---|---|---|
| Ward boundaries (GBA 369 wards, Dec 2025) | GBA KML | Observed |
| Road network (Nagasandra + Dodda Bidarakallu) | OpenStreetMap | Observed |
| Population | Census 2011 (in ward KML) | Observed, 2011 |
| Household size 3.71 | Census 2011, old BBMP wards 14, 15, 39, 40 | Derived |
| Workload per vehicle (blocks) | BBMP SWM Microplan 2017, ward 40: 20 blocks, 530-2,305 HH | Observed |
| Deployed vehicles | Microplan 2017, ward 39: 19 autos for 20,842 HH | Observed |
| Shift start 06:30, households by 11:00 | BBMP/BSWML scope; BBMP mustering 5:30-6:30 (2025) | Sourced |
| Vehicle norm 1 per 750-1,000 HH | BBMP (BPAC); microplan | Sourced |
| Day-to-day variability (start delay, service, traffic) | none public | Assumed, sensitivity |

## 3. Method
- 3.1 Routing: CVRPTW with OR-Tools, verified against exact enumeration (41/41 tiny instances).
- 3.2 Uncertainty model: start delay U(0, U), service x truck-day and point lognormal factors, traffic lognormal (city x ward). TRAIN / TEST days with common random numbers.
- 3.3 Slot policies: A, A+, B, Bq90, C (definitions in decision D22).
- 3.4 Workload designs: status quo (microplan blocks) vs balanced (OR-Tools, max 1.05 x average load).
- 3.5 Synthetic wards: 30 wards, blocks resampled from the ward 40 microplan, geometry and travel calibrated on the real network (travel = 0.69 + 4.64 x straight-line km, R2 0.82).
- 3.6 Metrics: on-time share, minimum point reliability, neighbourhood gap, promise shift, visits after 11:00, distance.

## 4. Results
- 4.1 Case study, real wards (Table: results/tables/m3_base_results.csv; Fig: m3_reliability_by_position.png). The ward gap is small; unreliability depends on position in the route.
- 4.2 Monte Carlo, 30 synthetic wards (Table: mc_summary.csv, mc_paired.csv; Fig: mc_policy_tradeoff.png, mc_slot_width.png).
  - A -> A+: +27.8 pts on-time (p < 1e-40). The biggest failure of a timetable is ignoring the average start delay.
  - A+ vs B: B is 0.9 pts LOWER. Monte Carlo median slots add nothing over an expected-value timetable.
  - B -> Bq90: +2.9 pts on-time, neighbourhood gap 0.14 -> 0.05, worst point 0.72 -> 0.85, at the cost of promising ~7 min later.
  - B -> C (08:00 update): +3.2 pts on-time, gap -0.03 (balanced design).
  - Balanced vs status quo: same on-time share, but visits after 11:00 fall from 9.4% to 4.5% and the heaviest vehicle load from ~1,808 to ~1,179 HH, for +1.4 km per ward.
  - With 30-min slots only Bq90 stays near 90% (0.89 vs 0.70-0.75 for the others).
- 4.3 Sensitivity (real wards, 9 cases x 2 wards = 18): A+ >= B in 18/18; Bq90 narrows the first-vs-last-stop gap in 16/18; C has the highest on-time share in 12/18 and Bq90 in the other 6 - exactly the hard cases (start delay up to 90 min, service variability x1.5, 30-min slots).

## 5. Policy recommendations
1. Never publish times from an ideal timetable. Use at least expected values (including the average late start).
2. If fairness across neighbourhoods matters, or when conditions are hard (long start delays, high variability, narrow slots), set each slot end at a common reliability target (e.g. the 90th percentile); this needs Monte Carlo. In easier conditions, the 08:00 update gives the higher average.
3. Re-announce remaining slots once mid-morning (08:00).
4. Cap the workload per vehicle (balanced blocks) so collection finishes by 11:00.
5. Start GPS tracking of auto tippers, so these parameters can be measured instead of assumed.

## 6. Limitations (state plainly)
- Variability parameters are assumed (no public data); results are reported across a sensitivity grid.
- Census 2011 population; microplan from 2017.
- Collection points are aggregates; multi-trip operation (500 kg tipper capacity) is not modelled.
- Depot locations are placeholders (results change by <= 0.03).
- Synthetic wards are calibrated on one ward's microplan (ward 40).

## 7. Future work
Virtual-city scale-up; combine Bq90 with the 08:00 update; calibrate with GPS data once available.
