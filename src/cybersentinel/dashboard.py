"""Pure data adapters for the Phase 4 Streamlit dashboard.

No Streamlit imports here: these helpers are straightforward to unit-test.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict
from pathlib import Path

import networkx as nx

from .explain import plan_steps
from .graph import critical_path, dependency_graph
from .models import Result, Scenario
from .problem import RecoveryProblem


def scenario_rows(scenario: Scenario) -> list[dict[str, object]]:
    """Tabular asset catalog with explicit (non-adjusted) loss rates."""
    return [dict(asset=a.id, restore_hours=a.restore_hours, cost_per_hour=a.cost_per_hour,
                 importance=a.importance, loss_rate=a.loss_rate,
                 prerequisites=", ".join(a.prerequisites) or "None",
                 compromised=a.compromised, cvss=a.cvss) for a in scenario.assets]


def statuses(scenario: Scenario, plan: tuple[str, ...], step: int) -> dict[str, str]:
    """Map assets to their state after applying exactly `step` plan actions."""
    if not 0 <= step <= len(plan):
        raise ValueError("Replay step must be between 0 and the plan length.")
    if not set(plan) <= set(scenario.compromised_ids):
        raise ValueError("Plan includes an asset that was not compromised.")
    restored = set(plan[:step])
    return {a.id: ("restored" if not a.compromised or a.id in restored else "compromised")
            for a in scenario.assets}


def dependency_graph_figure(scenario: Scenario, plan: tuple[str, ...], step: int,
                            show_dependencies: bool = True,
                            highlight_critical: bool = False):
    """Return a Plotly graph with deterministic layout and status colors."""
    import plotly.graph_objects as go

    graph = dependency_graph(scenario)
    position = nx.spring_layout(graph, seed=17) if graph.number_of_nodes() else {}
    current = statuses(scenario, plan, step)
    path, _ = critical_path(scenario)
    critical_edges = set(zip(path, path[1:])) if highlight_critical else set()
    fig = go.Figure()
    if show_dependencies:
        for source, target in sorted(graph.edges):
            x0, y0 = position[source]
            x1, y1 = position[target]
            marked = (source, target) in critical_edges
            fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines",
                                     line=dict(color="#fbbf24" if marked else "#64748b",
                                               width=4 if marked else 1.7),
                                     showlegend=False, hoverinfo="skip"))
            # Arrowheads identify prerequisite -> dependent direction.
            fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref="x", yref="y",
                               axref="x", ayref="y", showarrow=True, arrowhead=2,
                               arrowsize=1, arrowwidth=1.5,
                               arrowcolor="#fbbf24" if marked else "#64748b")
    palette = {"compromised": "#ef4444", "restored": "#22c55e"}
    assets = scenario.asset_map
    for status in ("compromised", "restored"):
        names = sorted(name for name in graph.nodes if current[name] == status)
        fig.add_trace(go.Scatter(x=[position[a][0] for a in names],
                                 y=[position[a][1] for a in names], mode="markers+text",
                                 text=names, textposition="top center", name=status.title(),
                                 marker=dict(color=palette[status], size=25,
                                             line=dict(color="#0f172a", width=2)),
                                 customdata=[[assets[a].restore_hours, assets[a].loss_rate] for a in names],
                                 hovertemplate="%{text}<br>Restore: %{customdata[0]} h<br>Loss: $%{customdata[1]:.2f}/h<extra></extra>"))
    fig.update_layout(template="plotly_dark", height=510, margin=dict(l=10, r=10, t=15, b=15),
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      paper_bgcolor="#0b1220", plot_bgcolor="#0b1220", legend=dict(orientation="h"))
    return fig


def comparison_table(results: list[Result]) -> list[dict[str, object]]:
    """Use only computed optimal costs as an optimality certificate."""
    optimum = min((r.cost for r in results if r.algorithm in ("UCS", "A*")), default=None)
    rows = []
    for result in results:
        same_cost = optimum is not None and abs(result.cost - optimum) < 1e-7
        rows.append({"algorithm": result.algorithm, "cost": result.cost,
                     "nodes_expanded": result.nodes_expanded,
                     "nodes_generated": result.nodes_generated,
                     "max_frontier": result.max_frontier,
                     "elapsed_ms": result.elapsed_ms,
                     "peak_memory_kb": result.peak_memory_kb,
                     "optimal": "Yes" if same_cost else ("No" if optimum is not None else "Unknown"),
                     "gap_pct": None if optimum is None or optimum == 0 else
                     100 * (result.cost / optimum - 1)})
    return rows


def csv_bytes(rows: list[dict[str, object]]) -> bytes:
    """Export an auditable table without involving the filesystem."""
    if not rows:
        return b""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def results_json(scenario: Scenario, results: list[Result]) -> bytes:
    """Serialize only real measured results; no synthetic benchmark claims."""
    data = {"scenario": scenario.name, "synthetic": True,
            "results": [asdict(result) for result in results]}
    return json.dumps(data, indent=2).encode("utf-8")


def recovery_rows(scenario: Scenario, result: Result) -> list[dict[str, object]]:
    """Table of verified legal recovery steps."""
    return plan_steps(RecoveryProblem(scenario), result.plan)


def mitre_rows(incident_type: str, path: Path) -> list[dict[str, str]]:
    """Look up bundled offline MITRE labels (not live ATT&CK verification)."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return [row for row in csv.DictReader(handle) if row["incident_type"] == incident_type]
