"""Breadth-first search: first-discovered minimum-step recovery plan."""
from collections import deque

from ..models import State
from ..problem import RecoveryProblem
from .base import SearchAlgorithm, plan_cost, reconstruct


class BFS(SearchAlgorithm):
    name = "BFS"

    def _solve(self, problem: RecoveryProblem) -> tuple[tuple[str, ...], float, int, int, int]:
        initial = problem.initial_state
        frontier = deque([initial])
        visited = {initial}
        parents: dict[State, tuple[State, str]] = {}
        expanded, generated, maximum = 0, 1, 1
        while frontier:
            self.check_limit(expanded)
            state = frontier.popleft()
            expanded += 1
            if problem.is_goal(state):
                plan = reconstruct(parents, state, initial)
                return plan, plan_cost(problem, plan), expanded, generated, maximum
            for action in problem.successors(state):
                if action.next_state in visited:
                    continue
                visited.add(action.next_state)
                parents[action.next_state] = (state, action.asset_id)
                frontier.append(action.next_state)
                generated += 1
            maximum = max(maximum, len(frontier))
        raise RuntimeError("No feasible recovery sequence found.")
