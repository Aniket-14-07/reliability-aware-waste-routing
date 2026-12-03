"""Synthetic wards for the Monte Carlo policy study (decision D21).

Every synthetic ward is built from two REAL calibrations, nothing else:
  1. Blocks (one primary vehicle each) are resampled from BBMP's 2017 microplan for old ward 40
     (Doddabidarakallu): 20 blocks, households 530-2,305 (mean 1,147, CV 0.38), road length
     6.2-24.4 km per block; (households, road km) pairs are resampled TOGETHER to keep their
     correlation (r = 0.55).  Source: data/derived/microplan_ward40_blocks.csv
  2. Geometry and travel follow the real Nagasandra + Dodda Bidarakallu OSM network:
     road density 22 km of collection street per km2; travel minutes = 0.69 + 4.64 x straight-line km
     (R2 = 0.82); road km = 1.40 x straight-line km (median detour factor).

Layout: block centres on a jittered grid; each block occupies area road_km / 22 km2 around its
centre; collection points (1 per 2.5 km of road, at least 2) are scattered uniformly in that area;
the block's households are split across its points. Depot = ward centre.
Two designs share the SAME points:
  status quo : each vehicle serves exactly its own microplan block (as BBMP does)
  balanced   : points re-partitioned by OR-Tools so no vehicle exceeds 1.05 x average households
"""
import math

import numpy as np
import pandas as pd

from src.instance import Instance

MICROPLAN = "data/derived/microplan_ward40_blocks.csv"
ROAD_DENSITY = 22.0              # km of collection street per km2 (real wards: 95/4.24, 42/1.91)
T_INTERCEPT, T_SLOPE = 0.69, 4.64  # minutes = a + b * straight-line km (fit on real matrix)
DETOUR = 1.40                    # road km per straight-line km (median, real matrix)
KM_PER_POINT = 2.5


def make_ward(seed, n_blocks=12, service_min_per_hh=0.2, window_end=270.0):
    rng = np.random.default_rng(seed)
    mp = pd.read_csv(MICROPLAN)
    pick = mp.sample(n=n_blocks, replace=True, random_state=int(rng.integers(1 << 31)))
    hh_b, km_b = pick.households.values.astype(float), pick.road_km.values.astype(float)

    side = math.ceil(math.sqrt(n_blocks))
    cell = math.sqrt(km_b.mean() / ROAD_DENSITY)                 # km, side of an average block
    xy, block, hh = [[0.0, 0.0]], [-1], [0.0]
    order = rng.permutation(n_blocks)
    for b in range(n_blocks):
        g = order[b]
        cx = (g % side + 0.5 + rng.uniform(-.15, .15)) * cell
        cy = (g // side + 0.5 + rng.uniform(-.15, .15)) * cell
        half = math.sqrt(km_b[b] / ROAD_DENSITY) / 2
        n_pts = max(2, int(round(km_b[b] / KM_PER_POINT)))
        share = rng.dirichlet(np.full(n_pts, 4.0))               # mild unevenness between streets
        for k in range(n_pts):
            xy.append([cx + rng.uniform(-half, half), cy + rng.uniform(-half, half)])
            block.append(b)
            hh.append(hh_b[b] * share[k])
    xy = np.array(xy)
    xy[0] = xy[1:].mean(axis=0)                                   # depot at ward centre
    E = np.linalg.norm(xy[:, None] - xy[None], axis=2)
    T = np.where(E > 0, T_INTERCEPT + T_SLOPE * E, 0.0)
    D = DETOUR * E
    hh = np.rint(hh).astype(int)
    n = len(hh) - 1
    inst = Instance(
        n=n, ward=["depot"] + [f"block{b:02d}" for b in block[1:]],
        demand=hh, service=hh * service_min_per_hh,
        win_start=np.zeros(n + 1), win_end=np.r_[1e6, np.full(n, window_end)],
        capacity=int(1e6), n_vehicles=n_blocks, dist_km=D, base_min=T,
        traffic={"global_sigma": 0.2, "ward_sigma": {f"block{b:02d}": 0.15 for b in range(n_blocks)}},
        meta={"block": np.array(block), "block_hh": hh_b, "block_km": km_b, "xy": xy, "seed": seed},
    )
    return inst


def _route_one(inst, stops, time_limit):
    """Shortest route through `stops` for one vehicle (no time windows: block is fixed)."""
    from src.ortools_solver import solve_model_a
    keep = [0] + list(stops)
    ix = np.ix_(keep, keep)
    sub = Instance(n=len(stops), ward=["depot"] + ["x"] * len(stops), demand=inst.demand[keep],
                   service=inst.service[keep], win_start=np.zeros(len(keep)),
                   win_end=np.r_[1e6, np.full(len(stops), 1e6)], capacity=int(1e9), n_vehicles=1,
                   dist_km=inst.dist_km[ix], base_min=inst.base_min[ix], traffic={})
    plan, _ = solve_model_a(sub, time_limit_s=time_limit)
    return [keep[j] for j in plan[0]]


def plan_status_quo(inst, time_limit=1):
    """One vehicle per microplan block, visiting only its block's points (shortest order)."""
    blk = inst.meta["block"]
    return [_route_one(inst, [j for j in inst.stops if blk[j] == b], time_limit)
            for b in range(inst.n_vehicles)]


def plan_balanced(inst, slack=1.05, time_limit=10):
    """Same points, re-partitioned: shortest routes such that no vehicle exceeds `slack` x the
    average households per vehicle (workload balancing). No 11:00 constraint, same as status quo,
    so the comparison isolates the effect of balancing."""
    import copy
    from src.ortools_solver import solve_model_a
    s = copy.deepcopy(inst)
    s.capacity = int(math.ceil(slack * inst.demand.sum() / inst.n_vehicles))
    s.win_end = np.r_[1e6, np.full(inst.n, 1e6)]
    for extra in (0, .05, .10):
        s.capacity = int(math.ceil((slack + extra) * inst.demand.sum() / inst.n_vehicles))
        plan, info = solve_model_a(s, time_limit_s=time_limit, first_solution="PARALLEL_CHEAPEST_INSERTION")
        if plan is not None:
            return plan, s.capacity
    raise RuntimeError("balanced plan not found")
