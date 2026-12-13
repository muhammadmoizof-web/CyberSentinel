"""Strict JSON/CSV scenario parsing with friendly validation failures."""
from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path
from typing import Any, Mapping

import networkx as nx

from .models import Asset, Scenario


class ScenarioError(ValueError):
    """A scenario is invalid or cannot be safely parsed."""


def _number(value: Any, field: str, *, minimum: float = 0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioError(f"{field} must be a finite number.")
    if not math.isfinite(value) or value < minimum:
        raise ScenarioError(f"{field} must be finite and at least {minimum}.")
    return float(value)


def _required_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioError(f"{field} must be a non-empty string.")
    return value.strip()


def _asset(raw: Any, index: int) -> Asset:
    if not isinstance(raw, dict):
        raise ScenarioError(f"assets[{index}] must be an object.")
    label = f"assets[{index}]"
    for key in ("id", "restore_hours", "cost_per_hour", "importance"):
        if key not in raw:
            raise ScenarioError(f"{label} is missing required field '{key}'.")
    importance = raw["importance"]
    if type(importance) is not int or not 1 <= importance <= 10:
        raise ScenarioError(f"{label}.importance must be an integer from 1 to 10.")
    deps = raw.get("prerequisites", [])
    if not isinstance(deps, (list, tuple)) or any(not isinstance(d, str) or not d.strip() for d in deps):
        raise ScenarioError(f"{label}.prerequisites must be a list of asset IDs.")
    if len(deps) != len(set(deps)):
        raise ScenarioError(f"{label}.prerequisites contains duplicates.")
    compromised = raw.get("compromised", True)
    if type(compromised) is not bool:
        raise ScenarioError(f"{label}.compromised must be true or false.")
    cvss = raw.get("cvss")
    score = None if cvss is None else _number(cvss, f"{label}.cvss")
    if score is not None and score > 10:
        raise ScenarioError(f"{label}.cvss must be between 0 and 10.")
    return Asset(
        id=_required_str(raw["id"], f"{label}.id"),
        restore_hours=_number(raw["restore_hours"], f"{label}.restore_hours"),
        cost_per_hour=_number(raw["cost_per_hour"], f"{label}.cost_per_hour"),
        importance=importance, prerequisites=tuple(deps),
        compromised=compromised, cvss=score,
    )


def validate_scenario(scenario: Scenario) -> Scenario:
    """Check IDs, dependencies, and cycles across the entire asset catalog."""
    if not scenario.assets:
        raise ScenarioError("Scenario must include at least one asset.")
    ids = [a.id for a in scenario.assets]
    if len(ids) != len(set(ids)):
        raise ScenarioError("Duplicate asset ID found.")
    graph = nx.DiGraph()
    graph.add_nodes_from(ids)
    for asset in scenario.assets:
        for prerequisite in asset.prerequisites:
            if prerequisite not in ids:
                raise ScenarioError(f"Asset '{asset.id}' requires unknown asset '{prerequisite}'.")
            if prerequisite == asset.id:
                raise ScenarioError(f"Asset '{asset.id}' cannot depend on itself.")
            graph.add_edge(prerequisite, asset.id)
    if not nx.is_directed_acyclic_graph(graph):
        raise ScenarioError("Asset dependencies contain a cycle. Remove circular prerequisites.")
    return scenario


def from_dict(raw: Any) -> Scenario:
    """Build a validated Scenario from decoded JSON-compatible data."""
    if not isinstance(raw, dict):
        raise ScenarioError("Scenario document must be a JSON object.")
    for key in ("name", "incident_type", "assets"):
        if key not in raw:
            raise ScenarioError(f"Scenario is missing required field '{key}'.")
    rows = raw["assets"]
    if not isinstance(rows, list):
        raise ScenarioError("Scenario.assets must be a list.")
    description = raw.get("description", "")
    if not isinstance(description, str):
        raise ScenarioError("Scenario.description must be a string.")
    return validate_scenario(Scenario(
        name=_required_str(raw["name"], "name"),
        incident_type=_required_str(raw["incident_type"], "incident_type"),
        assets=tuple(_asset(row, i) for i, row in enumerate(rows)),
        description=description,
    ))


def load_json(source: str | bytes | Path | io.TextIOBase) -> Scenario:
    """Load JSON from a file path or open text stream, not executable code."""
    try:
        if hasattr(source, "read"):
            raw = json.load(source)
        else:
            with Path(source).open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ScenarioError(f"Cannot load JSON scenario: {exc}") from exc
    return from_dict(raw)


def load_csv(source: str | Path | io.TextIOBase, *, name: str = "uploaded_csv", incident_type: str = "other") -> Scenario:
    """Load flat asset rows; prerequisites use semicolon-separated IDs."""
    try:
        if hasattr(source, "read"):
            rows = list(csv.DictReader(source))
        else:
            with Path(source).open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        converted = [_csv_asset(row) for row in rows]
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ScenarioError(f"Cannot load CSV scenario: {exc}") from exc
    return from_dict({"name": name, "incident_type": incident_type, "assets": converted})


def _csv_asset(row: Mapping[str, str | None]) -> dict[str, Any]:
    """Normalize CSV strings to the same strict schema as JSON."""
    try:
        converted: dict[str, Any] = {
            "id": row["id"], "restore_hours": float(row["restore_hours"]),
            "cost_per_hour": float(row["cost_per_hour"]), "importance": int(row["importance"]),
        }
    except (KeyError, ValueError, TypeError) as exc:
        raise ScenarioError(f"CSV row has missing or invalid required fields: {exc}") from exc
    converted["prerequisites"] = [s.strip() for s in (row.get("prerequisites") or "").split(";") if s.strip()]
    flag = (row.get("compromised") or "true").strip().lower()
    if flag not in ("true", "false"):
        raise ScenarioError("CSV compromised must be 'true' or 'false'.")
    converted["compromised"] = flag == "true"
    if row.get("cvss") not in (None, ""):
        try:
            converted["cvss"] = float(row["cvss"])
        except (TypeError, ValueError) as exc:
            raise ScenarioError("CSV cvss must be numeric.") from exc
    return converted


def load_scenario(path: str | Path) -> Scenario:
    """Dispatch by file suffix, and reject unsupported upload formats."""
    path = Path(path)
    if path.suffix.lower() == ".json":
        return load_json(path)
    if path.suffix.lower() == ".csv":
        return load_csv(path)
    raise ScenarioError("Unsupported scenario format. Upload a .json or .csv file.")
