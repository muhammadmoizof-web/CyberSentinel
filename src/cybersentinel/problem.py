"""Exact sequential single-engineer incident-recovery search problem."""
from __future__ import annotations

from dataclasses import dataclass

from .models import Action, Scenario, State


@dataclass(frozen=True)
class RecoveryProblem:
    """State is the immutable set of compromised assets still down."""

    scenario: Scenario

    @property
    def initial_state(self) -> State:
        return self.scenario.compromised_ids

    @staticmethod
    def is_goal(state: State) -> bool:
        return not state

    def actions(self, state: State) -> list[str]:
        """List legal actions deterministically by alphabetical asset ID."""
        self._check_state(state)
        return sorted(asset_id for asset_id in state
                      if all(dep not in state for dep in self.scenario.asset_map[asset_id].prerequisites))

    def _check_state(self, state: State) -> None:
        if not state <= self.initial_state:
            raise ValueError("State includes assets outside the compromised set.")

    def step_cost(self, state: State, asset_id: str) -> float:
        """t(a) times total loss rate in the BEFORE-action state."""
        if asset_id not in self.actions(state):
            raise ValueError(f"Restoring '{asset_id}' is not legal in this state.")
        assets = self.scenario.asset_map
        return assets[asset_id].restore_hours * sum(assets[asset].loss_rate for asset in state)

    def transition(self, state: State, asset_id: str) -> State:
        """Return a new immutable state after restoring the selected asset."""
        if asset_id not in self.actions(state):
            raise ValueError(f"Restoring '{asset_id}' is not legal in this state.")
        return state - {asset_id}

    def successors(self, state: State) -> list[Action]:
        """Generate legal actions in a predictable order with their costs."""
        return [Action(asset, state - {asset}, self.step_cost(state, asset))
                for asset in self.actions(state)]

    def heuristic(self, state: State) -> float:
        """Admissible and consistent lower bound for A*.

        Admissible: every remaining asset a must stay down for at least its
        own restoration time t(a) after the current state. Its remaining
        contribution to the total loss is thus >= r(a)*t(a); summing these
        nonnegative contributions never exceeds the true remaining cost.

        Consistent: when restoring a, h(S)-h(S-{a}) = r(a)*t(a).
        The step cost equals t(a)*sum(r(x) for x in S), which is at least
        r(a)*t(a), because all loss rates are nonnegative. Therefore
        h(S) <= cost(S,a) + h(S-{a}). Also h(empty) == 0.
        """
        self._check_state(state)
        assets = self.scenario.asset_map
        return sum(assets[a].loss_rate * assets[a].restore_hours for a in state)

    def evaluate_plan(self, plan: list[str] | tuple[str, ...]) -> float:
        """Sum exact transition losses; reject incomplete or illegal plans."""
        state = self.initial_state
        total = 0.0
        for asset in plan:
            total += self.step_cost(state, asset)
            state = state - {asset}
        if not self.is_goal(state):
            raise ValueError("Plan does not restore every compromised asset.")
        return total
