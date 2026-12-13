"""Acceptance, algorithmic behavior, and metrics tests."""
import math

import pytest

from cybersentinel.metrics import compare, comparison_rows
from cybersentinel.models import Asset, Scenario
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search import AStar, BFS, DFS, UCS, SearchLimitExceeded


def test_reference_costs_counts_and_order(bank):
    results = {r.algorithm: r for r in compare(RecoveryProblem(bank))}
    assert {name: results[name].cost for name in results} == {
        "BFS": 19553, "DFS": 32880, "UCS": 16888, "A*": 16888,
    }
    assert {name: results[name].nodes_expanded for name in results} == {
        "BFS": 72, "DFS": 9, "UCS": 43, "A*": 24,
    }
    expected = ("AUTH", "DB", "PAY", "APP", "WEB", "EMAIL", "FILE", "WS")
    assert results["UCS"].plan == expected
    assert results["A*"].plan == expected
    assert results["A*"].nodes_expanded <= results["UCS"].nodes_expanded
    assert len(results["BFS"].plan) == len(bank.compromised_ids)


@pytest.mark.parametrize("algorithm", [BFS, DFS, UCS, AStar])
def test_results_have_measured_diagnostics(bank, algorithm):
    problem = RecoveryProblem(bank)
    result = algorithm().search(problem)
    assert problem.evaluate_plan(result.plan) == pytest.approx(result.cost)
    assert result.nodes_generated >= result.nodes_expanded
    assert 1 <= result.max_frontier <= result.nodes_generated
    assert result.elapsed_ms >= 0
    assert result.peak_memory_kb >= 0


def test_node_limit_and_bad_limit(bank):
    with pytest.raises(SearchLimitExceeded, match="node limit"):
        BFS(node_limit=1).search(RecoveryProblem(bank))
    with pytest.raises(ValueError, match="positive"):
        UCS(node_limit=0)


def test_empty_state_terminates():
    problem = RecoveryProblem(Scenario("nothing down", "other", (Asset("OK", 1, 1, 1, compromised=False),)))
    for algorithm in [BFS, DFS, UCS, AStar]:
        r = algorithm().search(problem)
        assert (r.plan, r.cost, r.nodes_expanded) == ((), 0, 1)


def test_comparison_rows(bank):
    rows = comparison_rows(compare(RecoveryProblem(bank)))
    assert [r["algorithm"] for r in rows] == ["BFS", "DFS", "UCS", "A*"]
    assert rows[-1]["optimal"] is True
    assert rows[0]["optimal"] is False
    assert math.isclose(rows[2]["optimality_gap_pct"], 0)
    with pytest.raises(ValueError, match="Unknown algorithm"):
        compare(RecoveryProblem(bank), ["INVALID"])


def test_guard_for_15_assets():
    assets = tuple(Asset(f"A{i:02d}", 1, 2, 3) for i in range(15))
    problem = RecoveryProblem(Scenario("large", "other", assets))
    with pytest.raises(ValueError, match="14"):
        AStar().search(problem)
    with pytest.raises(SearchLimitExceeded):
        AStar(node_limit=1).search(problem)
