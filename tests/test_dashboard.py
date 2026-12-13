"""Phase 4 tests for dashboard data, not dependent on Streamlit's UI runtime."""
from pathlib import Path
import csv
import io
import json

import pytest

from cybersentinel.dashboard import (comparison_table, csv_bytes, dependency_graph_figure,
                                     mitre_rows, recovery_rows, results_json, scenario_rows, statuses)
from cybersentinel.loader import load_json
from cybersentinel.metrics import compare
from cybersentinel.problem import RecoveryProblem

ROOT = Path(__file__).resolve().parents[1]

@pytest.fixture(scope="module")
def reference():
    return load_json(ROOT / "data" / "scenarios" / "reference_bank.json")

@pytest.fixture(scope="module")
def search_results(reference):
    return compare(RecoveryProblem(reference))


def test_scenario_catalog(reference):
    rows = scenario_rows(reference)
    assert len(rows) == 8
    assert next(r for r in rows if r["asset"] == "DB")["loss_rate"] == 500


def test_replay_statuses(reference, search_results):
    result = search_results[-1]
    before = statuses(reference, result.plan, 0)
    assert all(v == "compromised" for v in before.values())
    one = statuses(reference, result.plan, 1)
    assert one["AUTH"] == "restored" and one["DB"] == "compromised"
    after = statuses(reference, result.plan, 8)
    assert all(v == "restored" for v in after.values())
    with pytest.raises(ValueError):
        statuses(reference, result.plan, 9)


def test_graph_figure(reference, search_results):
    pytest.importorskip("plotly")
    fig = dependency_graph_figure(reference, search_results[-1].plan, 4, True, True)
    assert len(fig.data) > 2
    assert fig.layout.height == 510


def test_measured_comparison(reference, search_results):
    table = comparison_table(search_results)
    assert [(r["algorithm"], r["cost"], r["optimal"]) for r in table] == [
        ("BFS", 19553, "No"), ("DFS", 32880, "No"),
        ("UCS", 16888, "Yes"), ("A*", 16888, "Yes")]
    limited = comparison_table(search_results[:2])
    assert all(r["optimal"] == "Unknown" for r in limited)


def test_csv_and_json_exports(reference, search_results):
    rows = recovery_rows(reference, search_results[-1])
    assert len(rows) == 8 and sum(r["step_cost"] for r in rows) == 16888
    parsed = list(csv.DictReader(io.StringIO(csv_bytes(rows).decode("utf-8-sig"))))
    assert parsed[-1]["asset"] == "WS"
    doc = json.loads(results_json(reference, search_results))
    assert doc["scenario"] == "reference_bank"
    assert doc["synthetic"] is True
    assert doc["results"][-1]["cost"] == 16888
    assert csv_bytes([]) == b""


def test_offline_mitre(reference):
    data = mitre_rows(reference.incident_type, ROOT / "data" / "mitre_map.csv")
    assert {r["technique_id"] for r in data} == {"T1021", "T1486", "T1490"}
