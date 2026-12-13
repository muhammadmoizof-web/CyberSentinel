
import pytest

from cybersentinel.loader import load_json
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search.astar import AStar
from cybersentinel.search.weighted_astar import WeightedAStar


@pytest.fixture
def problem():
    scenario = load_json(
        "data/scenarios/reference_bank.json"
    )
    return RecoveryProblem(scenario)


def test_weight_one_matches_standard_astar(problem):
    standard = AStar().search(problem)
    weighted = WeightedAStar(weight=1.0).search(problem)

    assert weighted.cost == pytest.approx(standard.cost)
    assert weighted.nodes_expanded == standard.nodes_expanded


@pytest.mark.parametrize("weight", [1.0, 1.5, 2.0, 3.0])
def test_weighted_astar_returns_valid_plan(problem, weight):
    result = WeightedAStar(weight=weight).search(problem)

    assert len(result.plan) == 8
    assert len(set(result.plan)) == 8
    assert set(result.plan) == set(problem.initial_state)
    assert result.cost > 0
    assert result.nodes_expanded > 0


def test_weighted_astar_cost_is_not_below_optimal(problem):
    optimal = AStar().search(problem)
    weighted = WeightedAStar(weight=2.0).search(problem)

    assert weighted.cost >= optimal.cost


def test_weighted_astar_reduces_nodes_on_reference(problem):
    standard = AStar().search(problem)
    weighted = WeightedAStar(weight=2.0).search(problem)

    assert weighted.nodes_expanded < standard.nodes_expanded


@pytest.mark.parametrize(
    "weight",
    [0, 0.5, -1, True, float("inf"), float("nan"), "2"],
)
def test_invalid_weights_rejected(weight):
    with pytest.raises(ValueError):
        WeightedAStar(weight=weight)


def test_invalid_node_limit_rejected():
    with pytest.raises(ValueError):
        WeightedAStar(weight=1.5, node_limit=0)


def test_empty_scenario():
    from cybersentinel.models import Scenario

    scenario = Scenario(
        name="empty",
        incident_type="test",
        assets=(),
    )

    result = WeightedAStar(weight=1.5).search(
        RecoveryProblem(scenario)
    )

    assert result.plan == ()
    assert result.cost == 0
