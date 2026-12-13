
"""Monte Carlo recovery simulation for CyberSentinel AI."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import mean

from cybersentinel.models import Scenario


@dataclass(frozen=True)
class SimulationResult:
    """Summary of simulated recovery outcomes."""

    iterations: int
    mean_hours: float
    p50_hours: float
    p90_hours: float
    mean_loss: float
    p90_loss: float
    recovery_hours: tuple[float, ...]
    recovery_losses: tuple[float, ...]


def percentile(values: list[float], percent: float) -> float:
    """Calculate a percentile using linear interpolation."""

    ordered = sorted(values)

    if not ordered:
        raise ValueError("Values cannot be empty.")

    position = (len(ordered) - 1) * percent / 100
    lower = math.floor(position)
    upper = math.ceil(position)

    return (
        ordered[lower]
        + (ordered[upper] - ordered[lower])
        * (position - lower)
    )


def monte_carlo_recovery(
    scenario: Scenario,
    plan: tuple[str, ...],
    iterations: int = 1000,
    uncertainty: float = 0.20,
    seed: int = 42,
) -> SimulationResult:
    """Simulate sequential restoration with uncertain durations.

    Each restoration duration is sampled uniformly within
    +/- uncertainty of the original estimated duration.
    """

    if isinstance(iterations, bool) or not isinstance(iterations, int) or iterations < 1:
        raise ValueError("Iterations must be a positive integer.")

    if (
        isinstance(uncertainty, bool)
        or not isinstance(uncertainty, (int, float))
        or not math.isfinite(uncertainty)
        or not 0 <= uncertainty < 1
    ):
        raise ValueError("Uncertainty must be between 0 and 1.")

    assets = {
        asset.id: asset
        for asset in scenario.assets
        if asset.compromised
    }

    if len(plan) != len(assets) or set(plan) != set(assets):
        raise ValueError("Plan must contain every compromised asset exactly once.")

    completed = set()
    for asset_id in plan:
        asset = assets[asset_id]
        if any(
            prerequisite in assets and prerequisite not in completed
            for prerequisite in asset.prerequisites
        ):
            raise ValueError("Plan violates asset dependencies.")
        completed.add(asset_id)

    rng = random.Random(seed)
    hours_results: list[float] = []
    loss_results: list[float] = []

    for _ in range(iterations):
        elapsed = 0.0
        total_loss = 0.0

        for asset_id in plan:
            asset = assets[asset_id]

            duration = asset.restore_hours * rng.uniform(
                1 - uncertainty,
                1 + uncertainty,
            )

            elapsed += duration
            total_loss += asset.loss_rate * elapsed

        hours_results.append(elapsed)
        loss_results.append(total_loss)

    return SimulationResult(
        iterations=iterations,
        mean_hours=mean(hours_results),
        p50_hours=percentile(hours_results, 50),
        p90_hours=percentile(hours_results, 90),
        mean_loss=mean(loss_results),
        p90_loss=percentile(loss_results, 90),
        recovery_hours=tuple(hours_results),
        recovery_losses=tuple(loss_results),
    )
