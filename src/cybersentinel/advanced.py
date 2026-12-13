
"""Advanced recovery scheduling for CyberSentinel AI."""

from __future__ import annotations

from dataclasses import dataclass

from cybersentinel.models import Scenario


@dataclass(frozen=True)
class ScheduledTask:
    """One restoration task assigned to an engineer."""

    asset_id: str
    engineer_id: int
    start_hour: float
    finish_hour: float
    loss_rate: float


@dataclass(frozen=True)
class ScheduleResult:
    """Output of a multi-engineer recovery schedule."""

    tasks: tuple[ScheduledTask, ...]
    total_hours: float
    total_loss: float
    engineer_count: int


def schedule_recovery(
    scenario: Scenario,
    engineers: int = 2,
) -> ScheduleResult:
    """Create a dependency-aware, parallel recovery schedule.

    Ready assets are prioritized by hourly business loss.
    This is a greedy heuristic, not a guaranteed optimal schedule.
    """

    if not isinstance(engineers, int) or isinstance(engineers, bool):
        raise ValueError("Engineers must be an integer.")

    if engineers < 1:
        raise ValueError("At least one engineer is required.")

    assets = {
        asset.id: asset
        for asset in scenario.assets
        if asset.compromised
    }

    if not assets:
        return ScheduleResult((), 0.0, 0.0, engineers)

    completed = set()
    running = {}
    tasks = []

    current_time = 0.0
    next_engineer = 1

    while len(completed) < len(assets):

        # Finish every task completed at the current time.
        finished = [
            engineer_id
            for engineer_id, task in running.items()
            if task.finish_hour <= current_time
        ]

        for engineer_id in finished:
            task = running.pop(engineer_id)
            completed.add(task.asset_id)

        assigned = {
            task.asset_id for task in running.values()
        }

        # Find assets whose dependencies are satisfied.
        ready = [
            asset
            for asset in assets.values()
            if asset.id not in completed
            and asset.id not in assigned
            and all(
                prerequisite in completed
                or prerequisite not in assets
                for prerequisite in asset.prerequisites
            )
        ]

        # Higher business loss gets higher priority.
        ready.sort(
            key=lambda asset: (-asset.loss_rate, asset.id)
        )

        free_engineers = [
            engineer_id
            for engineer_id in range(1, engineers + 1)
            if engineer_id not in running
        ]

        for engineer_id, asset in zip(free_engineers, ready):
            if asset.restore_hours <= 0:
                raise ValueError(
                    "Restore hours must be positive."
                )

            task = ScheduledTask(
                asset_id=asset.id,
                engineer_id=engineer_id,
                start_hour=current_time,
                finish_hour=current_time + asset.restore_hours,
                loss_rate=asset.loss_rate,
            )

            running[engineer_id] = task
            tasks.append(task)

        if not running:
            if len(completed) == len(assets):
                break

            raise ValueError(
                "Recovery cannot proceed. Check dependencies."
            )

        # Move the clock to the next completed task.
        current_time = min(
            task.finish_hour for task in running.values()
        )

    total_hours = max(
        task.finish_hour for task in tasks
    )

    total_loss = sum(
        task.loss_rate * task.finish_hour
        for task in tasks
    )

    return ScheduleResult(
        tasks=tuple(tasks),
        total_hours=total_hours,
        total_loss=total_loss,
        engineer_count=engineers,
    )
