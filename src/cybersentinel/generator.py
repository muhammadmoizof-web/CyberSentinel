
"""Generate reproducible synthetic cybersecurity recovery scenarios."""

from __future__ import annotations

import random

from cybersentinel.models import Asset, Scenario


def generate_random_scenario(
    num_assets: int = 8,
    incident_type: str = "ransomware",
    seed: int = 42,
) -> Scenario:
    """Create a synthetic incident with valid, acyclic dependencies."""

    if (
        isinstance(num_assets, bool)
        or not isinstance(num_assets, int)
        or not 1 <= num_assets <= 14
    ):
        raise ValueError("Number of assets must be between 1 and 14.")

    if not isinstance(incident_type, str) or not incident_type.strip():
        raise ValueError("Incident type must be a non-empty string.")

    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("Seed must be an integer.")

    rng = random.Random(seed)
    assets = []

    for index in range(num_assets):
        asset_id = f"ASSET_{index + 1:02d}"

        restore_hours = float(rng.randint(1, 8))
        cost_per_hour = float(rng.randint(50, 500))
        importance = rng.randint(1, 10)

        previous_ids = [asset.id for asset in assets]

        dependency_count = rng.randint(
            0, min(2, len(previous_ids))
        )

        prerequisites = tuple(
            rng.sample(previous_ids, dependency_count)
        )

        assets.append(
            Asset(
                id=asset_id,
                restore_hours=restore_hours,
                cost_per_hour=cost_per_hour,
                importance=importance,
                prerequisites=prerequisites,
                compromised=True,
            )
        )

    return Scenario(
        name=f"random_{num_assets}_assets_seed_{seed}",
        incident_type=incident_type.strip(),
        assets=tuple(assets),
        description=(
            "Synthetic randomly generated cybersecurity "
            "recovery scenario for educational testing."
        ),
    )
