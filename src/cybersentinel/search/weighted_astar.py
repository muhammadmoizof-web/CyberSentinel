
"""Weighted A* search for cybersecurity recovery planning."""

from __future__ import annotations

import math
from heapq import heappop, heappush
from itertools import count

from ..models import State
from ..problem import RecoveryProblem
from .base import SearchAlgorithm, reconstruct


class WeightedAStar(SearchAlgorithm):
    """A* search with a configurable heuristic weight."""

    def __init__(
        self,
        weight: float = 1.5,
        node_limit: int | None = None,
    ) -> None:
        if (
            isinstance(weight, bool)
            or not isinstance(weight, (int, float))
            or not math.isfinite(weight)
            or weight < 1.0
        ):
            raise ValueError("Weight must be a finite number >= 1.0")

        super().__init__(node_limit=node_limit)
        self.weight = float(weight)
        self.name = f"Weighted A* (w={self.weight:g})"

    def _solve(
        self,
        problem: RecoveryProblem,
    ) -> tuple[tuple[str, ...], float, int, int, int]:

        initial = problem.initial_state

        frontier = [
            (
                self.weight * problem.heuristic(initial),
                0.0,
                0,
                initial,
            )
        ]

        best_g: dict[State, float] = {initial: 0.0}
        parents: dict[State, tuple[State, str]] = {}
        counter = count(1)

        expanded = 0
        generated = 1
        maximum = 1

        while frontier:
            _, cost, _, state = heappop(frontier)

            if cost > best_g[state]:
                continue

            self.check_limit(expanded)
            expanded += 1

            if problem.is_goal(state):
                return (
                    reconstruct(parents, state, initial),
                    cost,
                    expanded,
                    generated,
                    maximum,
                )

            for action in problem.successors(state):
                new_cost = cost + action.step_cost

                if new_cost < best_g.get(
                    action.next_state,
                    float("inf"),
                ):
                    best_g[action.next_state] = new_cost

                    parents[action.next_state] = (
                        state,
                        action.asset_id,
                    )

                    priority = (
                        new_cost
                        + self.weight
                        * problem.heuristic(action.next_state)
                    )

                    heappush(
                        frontier,
                        (
                            priority,
                            new_cost,
                            next(counter),
                            action.next_state,
                        ),
                    )

                    generated += 1

            maximum = max(maximum, len(frontier))

        raise RuntimeError(
            "No feasible recovery sequence found."
        )
