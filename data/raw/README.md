# Raw data (OBSERVED)

| File | Source | Downloaded | Licence | Notes |
|---|---|---|---|---|
| `gba-369-wards-december-2025.kml` | OpenCity, "GBA Wards Delimitation 2025" — https://data.opencity.in/dataset/gba-wards-delimitation-2025 | Nov 2026 | Public Domain (per OpenCity) | Final 369 GBA wards with population fields (appear to be 2011-census based). 8 geometries are invalid — fix with `make_valid()`. |
| `nagasandra_dbk_drive.graphml` | OpenStreetMap via OSMnx 2.x, `graph_from_bbox((77.47502, 13.00929, 77.51505, 13.05608), network_type="drive")` | 18 Nov 2026 | ODbL (© OpenStreetMap contributors) | Nagasandra + Dodda Bidarakallu wards + 500 m buffer. 5,901 nodes, 14,837 directed edges, 895 km of edge length; largest strongly connected component = 5,868 nodes. Only 84 edges carry `maxspeed`, so speeds will be imputed (DERIVED). |

Not used: the 225-ward KML (old BBMP delimitation, superseded), the draft-delimitation population CSV (draft numbers differ from final), and the processing-plant CSV (no coordinates or date).

## Facility locations (MISSING - needed from the team)

Copy `facilities_TEMPLATE.json` to `facilities.json` and fill in the auto-tipper mustering point (depot) and the secondary transfer point, with how you confirmed each. Context from the press: Doddabidarakallu itself hosts one of BBMP's seven waste-processing plants (~11 acres, RR Nagar zone), but that is where compactors go, not auto tippers. OSM/Nominatim could not be queried from the build environment, so no coordinates have been taken from maps yet.

## BBMP SWM Ward Microplans 2017 (added 2026-11-23)

`microplan/bbmp_microplan_2017_ward40_doddabidarakallu.pdf` - 20 block data sheets (households, road km, commercial units, pushcarts, primary vehicle). Extracted to `data/derived/microplan_ward40_blocks.csv`. Used to calibrate the synthetic wards (src/synth.py).
`microplan/bbmp_microplan_2017_ward39_chokkasandra.pdf` - ward template: 20,842 HH, 28 planned 750-HH blocks, 19 luggage autos, 15 pushcarts (block sheets repeat the 750-HH template, so only ward totals are used).
Source: OpenCity (data.opencity.in), BBMP SWM microplans, 2017. Old (198-ward) numbering.
