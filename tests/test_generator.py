
"""Automated tests for the random scenario generator."""

import pytest

from cybersentinel.generator import generate_random_scenario
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search.astar import AStar


def test_generates_eight_assets():
    scenario = generate_random_scenario(num_assets=8, seed=42)

    assert len(scenario.assets) == 8
    assert scenario.name == "random_8_assets_seed_42"
    assert scenario.incident_type == "ransomware"


def test_same_seed_is_reproducible():
    first = generate_random_scenario(num_assets=8, seed=42)
    second = generate_random_scenario(num_assets=8, seed=42)

    assert first == second


def test_different_seeds_generate_different_scenarios():
    first = generate_random_scenario(num_assets=8, seed=42)
    second = generate_random_scenario(num_assets=8, seed=99)

    assert first.assets != second.assets


@pytest.mark.parametrize("count", [1, 5, 8, 14])
def test_valid_asset_counts(count):
    scenario = generate_random_scenario(num_assets=count)

    assert len(scenario.assets) == count


def test_asset_values_are_valid():
    scenario = generate_random_scenario(num_assets=10)

    for asset in scenario.assets:
        assert 1 <= asset.restore_hours <= 8
        assert 50 <= asset.cost_per_hour <= 500
        assert 1 <= asset.importance <= 10
        assert asset.compromised is True


def test_asset_ids_are_unique():
    scenario = generate_random_scenario(num_assets=14)

    ids = [asset.id for asset in scenario.assets]

    assert len(ids) == len(set(ids))


def test_dependencies_are_acyclic():
    scenario = generate_random_scenario(num_assets=14)

    completed = set()

    for asset in scenario.assets:
        assert set(asset.prerequisites).issubset(completed)
        completed.add(asset.id)


def test_generated_scenario_can_be_solved():
    scenario = generate_random_scenario(num_assets=8, seed=42)

    result = AStar().search(RecoveryProblem(scenario))

    assert len(result.plan) == 8
    assert set(result.plan) == {a.id for a in scenario.assets}
    assert result.cost >= 0


@pytest.mark.parametrize(
    "count",
    [0, -1, 15, 100, 1.5, True, "8"],
)
def test_invalid_asset_counts(count):
    with pytest.raises(ValueError):
        generate_random_scenario(num_assets=count)


@pytest.mark.parametrize(
    "incident",
    ["", "   ", None, 123],
)
def test_invalid_incident_types(incident):
    with pytest.raises(ValueError):
        generate_random_scenario(incident_type=incident)


@pytest.mark.parametrize("seed", [1.5, True, "42", None])
def test_invalid_seeds(seed):
    with pytest.raises(ValueError):
        generate_random_scenario(seed=seed)


def test_custom_incident_type():
    scenario = generate_random_scenario(
        num_assets=5,
        incident_type="data breach",
        seed=10,
    )

    assert scenario.incident_type == "data breach"
