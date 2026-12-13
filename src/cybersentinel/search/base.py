"""Shared search interface, safety guards, and measured diagnostics."""
from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter
import tracemalloc
from typing import Callable

from ..models import Result, State
from ..problem import RecoveryProblem


class SearchLimitExceeded(RuntimeError):
    """Search stopped before exhausting its configured expansion budget."""


class SearchAlgorithm(ABC):
    """Base interface for deterministic restoration planners."""

    name: str

    def __init__(self, node_limit: int | None = None) -> None:
        if node_limit is not None and node_limit < 1:
            raise ValueError("node_limit must be a positive integer or None")
        self.node_limit = node_limit

    def check_limit(self, expanded: int) -> None:
        if self.node_limit is not None and expanded >= self.node_limit:
            raise SearchLimitExceeded(
                f"{self.name}: node limit {self.node_limit} reached before finding a plan."
            )

    @abstractmethod
    def _solve(self, problem: RecoveryProblem) -> tuple[tuple[str, ...], float, int, int, int]:
        """Return plan, cost, expanded, generated, peak frontier."""

    def search(self, problem: RecoveryProblem) -> Result:
        """Time and memory-profile one complete search using tracemalloc."""
        if len(problem.initial_state) > 14 and self.node_limit is None:
            raise ValueError("More than 14 compromised assets: supply a node_limit.")
        tracing_before = tracemalloc.is_tracing()
        if not tracing_before:
            tracemalloc.start()
        start_current, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        started = perf_counter()
        try:
            plan, cost, expanded, generated, max_frontier = self._solve(problem)
            elapsed_ms = (perf_counter() - started) * 1000
            _, peak_bytes = tracemalloc.get_traced_memory()
        finally:
            if not tracing_before:
                tracemalloc.stop()
        return Result(plan, cost, expanded, generated, max_frontier,
                      elapsed_ms, max(0, peak_bytes - start_current) / 1024,
                      algorithm=self.name)


def reconstruct(parents: dict[State, tuple[State, str]], goal: State, initial: State) -> tuple[str, ...]:
    """Walk parent links without duplicating plan lists for every queued state."""
    out: list[str] = []
    state = goal
    while state != initial:
        state, asset = parents[state]
        out.append(asset)
    return tuple(reversed(out))


def plan_cost(problem: RecoveryProblem, plan: tuple[str, ...]) -> float:
    """Calculate the exact path cost through the shared problem model."""
    return problem.evaluate_plan(plan)
