
import pytest

from cybersentinel.loader import load_json
from cybersentinel.models import Asset, Scenario
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search.astar import AStar
from cybersentinel.simulation import (
    monte_carlo_recovery,
    percentile,
)


@pytest.fixture
def reference():
    scenario = load_json("data/scenarios/reference_bank.json")
    plan = AStar().search(RecoveryProblem(scenario)).plan
    return scenario, plan


def test_simulation_runs_1000_iterations(reference):
    scenario, plan = reference
    result = monte_carlo_recovery(
        scenario, plan, iterations=1000, seed=42
    )

    assert result.iterations == 1000
    assert len(result.recovery_hours) == 1000
    assert len(result.recovery_losses) == 1000
    assert result.mean_hours > 0
    assert result.mean_loss > 0


def test_simulation_is_reproducible(reference):
    scenario, plan = reference

    first = monte_carlo_recovery(
        scenario, plan, iterations=100, seed=42
    )
    second = monte_carlo_recovery(
        scenario, plan, iterations=100, seed=42
    )

    assert first == second


def test_zero_uncertainty_matches_baseline(reference):
    scenario, plan = reference
    optimal = AStar().search(RecoveryProblem(scenario))

    result = monte_carlo_recovery(
        scenario, plan, iterations=100, uncertainty=0
    )

    assert result.mean_hours == pytest.approx(27.0)
    assert result.mean_loss == pytest.approx(optimal.cost)
    assert result.p90_loss == pytest.approx(optimal.cost)


def test_percentile_calculation():
    values = [10, 20, 30, 40, 50]

    assert percentile(values, 50) == 30
    assert percentile(values, 90) == pytest.approx(46)


def test_percentile_empty_values():
    with pytest.raises(ValueError):
        percentile([], 50)


@pytest.mark.parametrize("iterations", [0, -1, 1.5, True])
def test_invalid_iterations(reference, iterations):
    scenario, plan = reference

    with pytest.raises(ValueError):
        monte_carlo_recovery(
            scenario, plan, iterations=iterations
        )


@pytest.mark.parametrize(
    "uncertainty",
    [-0.1, 1.0, 1.5, True, float("nan"), float("inf")],
)
def test_invalid_uncertainty(reference, uncertainty):
    scenario, plan = reference

    with pytest.raises(ValueError):
        monte_carlo_recovery(
            scenario, plan, uncertainty=uncertainty
        )


def test_duplicate_plan_rejected(reference):
    scenario, plan = reference

    bad_plan = plan[:-1] + (plan[0],)

    with pytest.raises(ValueError):
        monte_carlo_recovery(scenario, bad_plan)


def test_dependency_violation_rejected(reference):
    scenario, plan = reference

    bad_plan = ("APP",) + tuple(
        asset for asset in plan if asset != "APP"
    )

    with pytest.raises(ValueError):
        monte_carlo_recovery(scenario, bad_plan)


def test_empty_scenario():
    scenario = Scenario(
        name="empty",
        incident_type="test",
        assets=(),
    )

    result = monte_carlo_recovery(
        scenario, (), iterations=10
    )

    assert result.mean_hours == 0
    assert result.mean_loss == 0
