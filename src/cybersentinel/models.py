"""Typed domain objects for synthetic incident recovery planning."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypeAlias

State: TypeAlias = frozenset[str]


@dataclass(frozen=True)
class Asset:
    """An asset's restoration effort, business impact, and dependencies."""

    id: str
    restore_hours: float
    cost_per_hour: float
    importance: int
    prerequisites: tuple[str, ...] = ()
    compromised: bool = True
    cvss: float | None = None

    @property
    def loss_rate(self) -> float:
        """Hourly business loss while the asset is unavailable."""
        return self.cost_per_hour * self.importance / 10


@dataclass(frozen=True)
class Scenario:
    """A synthetic incident with an asset catalog and an incident type."""

    name: str
    incident_type: str
    assets: tuple[Asset, ...]
    description: str = ""

    @property
    def asset_map(self) -> dict[str, Asset]:
        return {asset.id: asset for asset in self.assets}

    @property
    def compromised_ids(self) -> State:
        return frozenset(asset.id for asset in self.assets if asset.compromised)


@dataclass(frozen=True)
class Action:
    """One legal restoration transition and its incremental loss."""

    asset_id: str
    next_state: State
    step_cost: float


@dataclass(frozen=True)
class Result:
    """Common future search algorithm output, with measured diagnostics."""

    plan: tuple[str, ...]
    cost: float
    nodes_expanded: int
    nodes_generated: int
    max_frontier: int
    elapsed_ms: float
    peak_memory_kb: float
    algorithm: str = ""
    metadata: dict[str, str | float | int] = field(default_factory=dict)
