"""Dependency graph, topological restoration layers and longest work chain."""
from __future__ import annotations

from pathlib import Path

import networkx as nx

from .models import Scenario, State


def dependency_graph(scenario: Scenario) -> nx.DiGraph:
    """Build prerequisite -> dependent edges, retaining all assets."""
    graph = nx.DiGraph()
    for asset in scenario.assets:
        graph.add_node(asset.id, restore_hours=asset.restore_hours,
                       loss_rate=asset.loss_rate, compromised=asset.compromised)
    for asset in scenario.assets:
        for prerequisite in asset.prerequisites:
            graph.add_edge(prerequisite, asset.id)
    return graph


def topological_layers(scenario: Scenario) -> list[list[str]]:
    """Group assets that have all predecessors in earlier layers."""
    graph = dependency_graph(scenario)
    return [sorted(layer) for layer in nx.topological_generations(graph)]


def available_now(scenario: Scenario, remaining: State | None = None) -> list[str]:
    """Legal restorations for the current compromised state."""
    remaining = scenario.compromised_ids if remaining is None else remaining
    if not remaining <= frozenset(scenario.asset_map):
        raise ValueError("State contains an unknown asset ID.")
    return sorted(asset_id for asset_id in remaining
                  if not (set(scenario.asset_map[asset_id].prerequisites) & remaining))


def critical_path(scenario: Scenario) -> tuple[list[str], float]:
    """Longest prerequisite chain by sum of restore hours (not optimal plan)."""
    graph = dependency_graph(scenario)
    scores: dict[str, float] = {}
    paths: dict[str, tuple[str, ...]] = {}
    for node in nx.topological_sort(graph):
        parents = sorted(graph.predecessors(node))
        previous = max(parents, key=lambda p: (scores[p], tuple(-ord(c) for c in p))) if parents else None
        scores[node] = graph.nodes[node]["restore_hours"] + (scores[previous] if previous else 0)
        paths[node] = (*paths[previous], node) if previous else (node,)
    if not scores:
        return [], 0.0
    end = sorted(scores, key=lambda n: (-scores[n], n))[0]
    return list(paths[end]), scores[end]


def export_pyvis(scenario: Scenario, destination: str | Path) -> Path:
    """Write an interactive offline HTML dependency graph (needs pyvis)."""
    try:
        from pyvis.network import Network
    except ImportError as exc:
        raise RuntimeError("Install pyvis to export the interactive network graph.") from exc
    network = Network(height="650px", width="100%", directed=True, bgcolor="#111827", font_color="white")
    for asset in scenario.assets:
        network.add_node(asset.id, label=asset.id, color="#ef4444" if asset.compromised else "#22c55e",
                         title=f"{asset.restore_hours:g}h; loss rate {asset.loss_rate:g}/h")
        for prerequisite in asset.prerequisites:
            network.add_edge(prerequisite, asset.id)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    network.write_html(str(path), notebook=False, open_browser=False)
    return path
