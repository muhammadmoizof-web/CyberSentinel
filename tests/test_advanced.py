
import pytest

from cybersentinel.advanced import schedule_recovery
from cybersentinel.loader import load_json
from cybersentinel.models import Asset, Scenario


def test_reference_scenario_two_engineers():
    scenario = load_json("data/scenarios/reference_bank.json")
    result = schedule_recovery(scenario, engineers=2)

    assert len(result.tasks) == 8
    assert result.engineer_count == 2
    assert result.total_hours == 16.0
    assert result.total_loss == pytest.approx(11624.0)


@pytest.mark.parametrize("engineers", [1, 2, 3])
def test_engineer_counts(engineers):
    scenario = load_json("data/scenarios/reference_bank.json")
    result = schedule_recovery(scenario, engineers=engineers)

    assert len(result.tasks) == 8
    assert result.engineer_count == engineers
    assert result.total_hours > 0


def test_dependencies_are_satisfied():
    scenario = load_json("data/scenarios/reference_bank.json")
    result = schedule_recovery(scenario, engineers=3)

    finish_times = {
        task.asset_id: task.finish_hour
        for task in result.tasks
    }

    for task in result.tasks:
        asset = scenario.asset_map[task.asset_id]

        for prerequisite in asset.prerequisites:
            assert finish_times[prerequisite] <= task.start_hour


def test_engineer_tasks_do_not_overlap():
    scenario = load_json("data/scenarios/reference_bank.json")
    result = schedule_recovery(scenario, engineers=3)

    for engineer_id in range(1, 4):
        tasks = sorted(
            (
                task for task in result.tasks
                if task.engineer_id == engineer_id
            ),
            key=lambda task: task.start_hour,
        )

        for first, second in zip(tasks, tasks[1:]):
            assert first.finish_hour <= second.start_hour


def test_invalid_engineer_count():
    scenario = load_json("data/scenarios/reference_bank.json")

    for count in (0, -1, 1.5, True):
        with pytest.raises(ValueError):
            schedule_recovery(scenario, engineers=count)


def test_empty_scenario():
    scenario = Scenario(
        name="empty",
        incident_type="test",
        assets=(),
    )

    result = schedule_recovery(scenario, engineers=2)

    assert result.tasks == ()
    assert result.total_hours == 0.0
    assert result.total_loss == 0.0


def test_circular_dependencies_rejected():
    scenario = Scenario(
        name="circular",
        incident_type="test",
        assets=(
            Asset(
                id="A",
                restore_hours=2,
                cost_per_hour=100,
                importance=10,
                prerequisites=("B",),
            ),
            Asset(
                id="B",
                restore_hours=2,
                cost_per_hour=100,
                importance=10,
                prerequisites=("A",),
            ),
        ),
    )

    with pytest.raises(ValueError):
        schedule_recovery(scenario, engineers=2)
