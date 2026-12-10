# Literature review (from abstracts) — Dec 2026

Every entry was checked against the publisher or an indexing record (RePEc, dblp, DOI) and its abstract was read. Full texts were NOT read; the team should read the five marked **[READ IN FULL]** before submission, because the paper leans on them. BibTeX: `paper/refs.bib`.

## 1. Promised / self-imposed time windows (closest to our problem)

| Key | Paper | What it does (from abstract) | How we use it |
|---|---|---|---|
| spliet2015twavrp **[READ IN FULL]** | Spliet & Gabor, *Transportation Science* 49(4), 2015 | Introduces the time window assignment VRP: windows are fixed before demand is known, then routes must respect them; branch-price-and-cut minimises expected cost. | Our "published slot" is a time-window assignment. Difference: their uncertainty is demand and objective is cost; ours is time and objective is reliability/equity. |
| spliet2015discrete | Spliet & Desaulniers, *EJOR* 244(2), 2015 | Discrete version: pick each customer's window from a candidate set, two-stage stochastic program. | Same family; supports "slots chosen from a menu" framing. |
| jabali2015sitw **[READ IN FULL]** | Jabali, Leus, Van Woensel & de Kok, *OR Spectrum* 37(2), 2015 | Self-imposed time windows: the carrier quotes the window and then strives to respect it; travel-time disruptions; time buffers uphold service. | The concept we adopt. Our slot end at the 90th percentile is a buffer chosen by a reliability target. |
| vareias2019reliability **[READ IN FULL]** | Vareias, Repoussis & Tarantilis, *Transportation Science* 53(1), 2019 | Self-imposed windows with stochastic travel times; measures customer service reliability; large neighbourhood search. | Closest methodological neighbour: reliability of promised windows. We add service-time and start-delay uncertainty, a public-service equity lens, and a mid-morning update. |
| hoogeboom2021robust | Hoogeboom, Adulyasak, Dullaert & Jaillet, *Transportation Science* 55(2), 2021 | Robust routing + window assignment with uncertain travel and service times; minimise risk of violating windows (requirements violation index). | Alternative (robust, distribution-free) way to set windows; we use simulation quantiles instead. |
| agatz2011timeslot | Agatz, Campbell, Fleischmann & Savelsbergh, *Transportation Science* 45(3), 2011 | Which delivery time slots to offer per zip code, balancing cost and service. | Time slots in attended home delivery; motivates slot design as a planning decision. |
| ulmer2019cable **[READ IN FULL]** | Ulmer & Thomas, *Transportation Science* 53(3), 2019 | Estimating arrival times to quote to customers when future requests are uncertain; state-dependent estimate raises service level. | Arrival-time communication; our Model C is a simpler, operational version (one update, calibrated). |
| ulmer2024optimal | Ulmer, Goodson & Thomas, *Transportation Science* 58(2), 2024 | Optimal service time windows decoupled from routing; reliable and narrow windows under arrival-time uncertainty. | Supports separating "route" from "promise"; our Models B/C set promises on fixed routes. |

## 2. Stochastic vehicle routing

| Key | Paper | What it does | How we use it |
|---|---|---|---|
| gendreau1996svrp | Gendreau, Laporte & Séguin, *EJOR* 88(1), 1996 | Classic review of stochastic VRP variants. | Background citation. |
| oyola2018review | Oyola, Arntzen & Woodruff, *EURO J. Transp. Logist.* 7(3), 2018 | Updated 20-year review of SVRP models. | Background; positions travel/service-time uncertainty. |
| laporte1992stt | Laporte, Louveaux & Mercure, *Transportation Science* 26(3), 1992 | VRP with stochastic service and travel times; penalty for route duration over a limit; exact for moderate sizes. | Origin of stochastic-time routing. |
| tas2013soft | Taş, Dellaert, Van Woensel & de Kok, *C&OR* 40(1), 2013 | Stochastic travel times with soft windows; transport + early/late service costs; tabu search. | Penalty-based alternative to our probability target. |
| ehmke2015service **[READ IN FULL]** | Ehmke, Campbell & Urban, *EJOR* 240(2), 2015 | SVRPTW with chance constraints guaranteeing a customer service level. | Closest to our "every point at least 90%" idea; they constrain routes, we set slots. |
| errico2018hard | Errico, Desaulniers, Gendreau, Rei & Rousseau, *EURO J. Transp. Logist.* 7(3), 2018 | Hard windows, stochastic service times, chance-constrained route success probability. | Service-time uncertainty, which dominates in our setting (≈50 min per collection point). |

## 3. Waste collection routing (incl. India)

| Key | Paper | What it does | How we use it |
|---|---|---|---|
| belien2014msw | Beliën, De Boeck & Van Ackere, *Transportation Science* 48(1), 2014 | Review of MSW collection and management problems, mainly VRPs. | Field review. |
| hess2024survey | Hess, Dragomir, Doerner & Vigo, *CEJOR* 32(2), 2024 | Recent survey of waste-collection routing; notes uncertain demand, personnel, risk, sustainability. | Shows reliability of promised times is not a standard objective — our gap. |
| kim2006wcvrptw | Kim, Kim & Sahoo, *C&OR* 33(12), 2006 | Real-life waste VRPTW with disposal trips, lunch breaks, route compactness and workload balance. | Precedent for time windows and workload balance in waste routing. |
| nuortio2006waste | Nuortio, Kytöjoki, Niska & Bräysy, *Expert Syst. Appl.* 30(2), 2006 | Waste route planning in Finland; stochastic waste accumulation. | Earlier stochastic waste routing (demand side, not time). |
| das2015kolkata | Das & Bhattacharyya, *Waste Management* 43, 2015 | MIP + heuristic minimising route length for MSW collection and transport (Indian context). | Indian waste routing is distance-first — our Model A. |
| kala2023delhi | Kala & Sodhi, *Transp. Res. E* 176, 2023 | South Delhi: ward-wise manual routing; nearest-neighbour (−1.57%) and MILP (−4.05%) cost reductions in a low-tech setting. | Same ward-wise structure as Bengaluru; again cost-focused. |
| priyadarshi2023dynamic | Priyadarshi, Maratha, Anish & Kumar, *Sci. Rep.* 13, 2023 | Chandigarh: agent-based dynamic re-routing of smart-bin collection; up to 45% less distance. | Dynamic routing in India targets distance; we target promise reliability. |

## 4. Equity

| Key | Paper | What it does | How we use it |
|---|---|---|---|
| marsh1994equity | Marsh & Schilling, *EJOR* 74(1), 1994 | Framework and ~20 equity measures for public facility siting. | Justifies range (best − worst) as an equity measure. |
| karsu2015inequity | Karsu & Morton, *EJOR* 245(2), 2015 | Review of inequity-averse optimisation; equitability vs balance; Rawlsian, index and aggregation approaches. | Our slot rule is Rawlsian-like (same floor for every point). |
| matl2018equity | Matl, Hartl & Vidal, *Transportation Science* 52(2), 2018 | Survey of workload equity in VRPs; choice of equity function matters. | Our balanced-workload design; we separate workload equity (crews) from service equity (residents). |
| huang2012relief | Huang, Smilowitz & Balcik, *Transp. Res. E* 48(1), 2012 | Relief routing: efficiency vs efficacy vs equity of arrival times. | Equity of *arrival time* in public routing — closest to our neighbourhood gap. |

## 5. Methods, tools, policy, context

| Key | Source | Use |
|---|---|---|
| angelopoulos2023conformal | Angelopoulos & Bates, *Found. Trends ML* 16(4), 2023 | Split-conformal calibration of the 08:00 forecast (Model C). |
| boeing2017osmnx | Boeing, *CEUS* 65, 2017 | Road network from OpenStreetMap. |
| ortools_routing | Furnon & Perron, OR-Tools routing library | Routing solver. |
| kaza2018whatawaste | World Bank, 2018 | Global importance of collection. |
| moefcc2026swm, pib2026swm | SWM Rules 2026 (in force 1 Apr 2026; superseded SWM Rules 2016) | Legal duty of door-to-door collection; online tracking of all SWM stages. |
| newskarnataka2026gps | News Karnataka, Jul 2026 | BSWML: none of 5,150 auto tippers have GPS; complaints of irregular schedules. |
| dh_irregular, dh2026norm | Deccan Herald | Residents: vehicles miss schedules; BSWML norm ≈ 750 households per auto tipper. |
| cw2026pilot | Construction World, 2026 | GPS pilot on 36 auto tippers in HSR Layout (Aug 2026). |

## Gap statement (for the introduction)
Time-window assignment and stochastic routing papers optimise cost or a service level for commercial deliveries; waste-collection papers (including all Indian studies found) optimise distance or cost. None we found treats the *published collection time* of a municipal service as a promise whose reliability should be equal across neighbourhoods, nor tests a calibrated mid-morning re-announcement. That is the gap this paper fills.
