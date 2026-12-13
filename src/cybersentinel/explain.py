"""Offline, rule-based explanations of why a recovery plan is legal and costly."""
from __future__ import annotations

from .models import Result
from .problem import RecoveryProblem


def plan_steps(problem: RecoveryProblem, plan: tuple[str, ...]) -> list[dict[str, object]]:
    """Produce auditable step-by-step costs, timings, and dependency reasons."""
    # Validate the entire plan before returning a partially correct-looking report.
    problem.evaluate_plan(plan)
    assets = problem.scenario.asset_map
    state = problem.initial_state
    elapsed = 0.0
    total = 0.0
    steps: list[dict[str, object]] = []
    for index, asset_id in enumerate(plan, 1):
        asset = assets[asset_id]
        rate = sum(assets[name].loss_rate for name in state)
        cost = problem.step_cost(state, asset_id)
        reason = (
            "Prerequisites already restored: " + ", ".join(asset.prerequisites)
            if asset.prerequisites else "No prerequisites"
        )
        start = elapsed
        elapsed += asset.restore_hours
        total += cost
        steps.append({"step": index, "asset": asset_id, "start_hours": start,
                      "finish_hours": elapsed, "running_loss_rate": rate,
                      "step_cost": cost, "cumulative_cost": total, "reason": reason})
        state = state - {asset_id}
    return steps


def explain_plan(problem: RecoveryProblem, result: Result) -> str:
    """Describe the measured recovery plan without inventing causal explanations."""
    steps = plan_steps(problem, result.plan)
    lines = [f"Scenario: {problem.scenario.name} ({problem.scenario.incident_type})",
             f"Algorithm: {result.algorithm}",
             f"Recovery order: {' -> '.join(result.plan) if result.plan else '(none)'}",
             f"Total modeled business loss: ${result.cost:,.2f}",
             "The model assumes one engineer, sequential restoration, and synthetic data."]
    for row in steps:
        lines.append(
            f"Step {row['step']}: restore {row['asset']} from hour "
            f"{row['start_hours']:g} to {row['finish_hours']:g}. "
            f"{row['reason']}. While restoring, the remaining assets lose "
            f"${row['running_loss_rate']:,.2f}/hour; step loss ${row['step_cost']:,.2f}."
        )
    if result.algorithm in ("UCS", "A*"):
        lines.append("This plan is minimum-cost under the stated nonnegative-cost model.")
    else:
        lines.append("This traversal does not guarantee a minimum-cost plan.")
    lines.append("The order follows the modeled costs and constraints; it is not an attack-remediation instruction.")
    return "\n".join(lines)
