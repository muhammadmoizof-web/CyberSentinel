"""Uniform-cost search using a stable heap and best-known cost per state."""
from heapq import heappop, heappush
from itertools import count

from ..models import State
from ..problem import RecoveryProblem
from .base import SearchAlgorithm, reconstruct


class UCS(SearchAlgorithm):
    name = "UCS"

    def _solve(self, problem: RecoveryProblem) -> tuple[tuple[str, ...], float, int, int, int]:
        initial = problem.initial_state
        frontier = [(0.0, 0.0, 0, initial)]
        best_g = {initial: 0.0}
        parents: dict[State, tuple[State, str]] = {}
        counter = count(1)
        expanded, generated, maximum = 0, 1, 1
        while frontier:
            _, cost, _, state = heappop(frontier)
            if cost > best_g[state]:
                continue
            self.check_limit(expanded)
            expanded += 1
            if problem.is_goal(state):
                return reconstruct(parents, state, initial), cost, expanded, generated, maximum
            for action in problem.successors(state):
                new_cost = cost + action.step_cost
                if new_cost < best_g.get(action.next_state, float("inf")):
                    best_g[action.next_state] = new_cost
                    parents[action.next_state] = (state, action.asset_id)
                    heappush(frontier, (new_cost, new_cost, next(counter), action.next_state))
                    generated += 1
            maximum = max(maximum, len(frontier))
        raise RuntimeError("No feasible recovery sequence found.")
