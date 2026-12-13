"""Exhaustive baseline for small acyclic dependency systems."""
import random

import pytest

from cybersentinel.loader import from_dict
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search import AStar, BFS, UCS


def brute_force(problem):
    """Try every valid ordering, independent from the search algorithms."""
    def visit(state, cost):
        if not state:
            return cost
        return min(visit(state - {asset}, cost + problem.step_cost(state, asset))
                   for asset in problem.actions(state))
    return visit(problem.initial_state, 0.0)


def random_problem(seed, size):
    rng = random.Random(seed)
    ids = [f"A{i}" for i in range(size)]
    assets = []
    for i, asset_id in enumerate(ids):
        prerequisites = [d for d in ids[:i] if rng.random() < 0.3]
        assets.append({"id": asset_id, "restore_hours": rng.randint(1, 5),
                       "cost_per_hour": rng.randint(1, 40), "importance": rng.randint(1, 10),
                       "prerequisites": prerequisites})
    return RecoveryProblem(from_dict({"name": "seeded", "incident_type": "other", "assets": assets}))


@pytest.mark.parametrize("seed", range(30))
def test_seeded_small_graphs_match_brute_force(seed):
    problem = random_problem(seed, 2 + seed % 5)
    expected = brute_force(problem)
    assert UCS().search(problem).cost == pytest.approx(expected)
    assert AStar().search(problem).cost == pytest.approx(expected)
    assert len(BFS().search(problem).plan) == len(problem.initial_state)


def test_zero_cost_edges_and_ties():
    problem = RecoveryProblem(from_dict({"name":"zero", "incident_type":"other", "assets":[
        {"id":"A", "restore_hours":0, "cost_per_hour":0,"importance":1},
        {"id":"B", "restore_hours":1, "cost_per_hour":0,"importance":1},
    ]}))
    assert UCS().search(problem).cost == AStar().search(problem).cost == 0


# Hypothesis is part of the pinned project requirements, but is not installed
# in every offline execution environment. These property tests run whenever
# it is available; the above seeded brute-force tests always run.
try:
    from hypothesis import given, settings, strategies as st
except ImportError:
    st = None

if st is not None:
    @settings(max_examples=60, deadline=None)
    @given(st.integers(min_value=0, max_value=100000),
           st.integers(min_value=1, max_value=6))
    def test_hypothesis_astar_equals_brute_force(seed, size):
        problem = random_problem(seed, size)
        assert AStar().search(problem).cost == pytest.approx(brute_force(problem))
