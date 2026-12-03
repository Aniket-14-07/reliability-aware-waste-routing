"""Synthetic ward generator: calibration and design invariants."""
import numpy as np
import pandas as pd

from src.synth import MICROPLAN, make_ward, plan_balanced, plan_status_quo


def test_blocks_come_from_microplan_and_households_conserved():
    w = make_ward(3)
    mp = set(pd.read_csv(MICROPLAN).households)
    assert set(w.meta["block_hh"].astype(int)) <= mp
    assert abs(w.demand.sum() - w.meta["block_hh"].sum()) <= len(w.stops)   # rounding only


def test_status_quo_serves_each_block_with_its_own_vehicle():
    w = make_ward(4)
    plan = plan_status_quo(w)
    blk = w.meta["block"]
    for b, r in enumerate(plan):
        assert set(blk[r]) == {b}
    assert sorted(j for r in plan for j in r) == w.stops


def test_balanced_uses_same_points_and_caps_load():
    w = make_ward(5)
    plan, cap = plan_balanced(w)
    assert sorted(j for r in plan for j in r) == w.stops
    assert max(w.demand[r].sum() for r in plan) <= cap
    assert cap <= 1.16 * w.demand.sum() / w.n_vehicles
