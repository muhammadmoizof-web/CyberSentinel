"""Phase 3 command-line integration and generated-file tests."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from cli import main
from cybersentinel.charts import save_comparison_charts
from cybersentinel.explain import explain_plan, plan_steps
from cybersentinel.loader import load_json
from cybersentinel.metrics import compare
from cybersentinel.problem import RecoveryProblem


BANK = Path(__file__).resolve().parents[1] / "data/scenarios/reference_bank.json"


def test_run_reference(capsys):
    assert main(["run", str(BANK), "--algorithm", "A*"]) == 0
    output = capsys.readouterr().out
    assert "Cost: $16,888.00" in output
    assert "Prer" not in output or "Prerequisites" in output
    assert "8. WS:" in output


def test_explain_reference(capsys):
    assert main(["explain", str(BANK), "--algorithm", "UCS"]) == 0
    output = capsys.readouterr().out
    assert "minimum-cost" in output
    assert "Step 8: restore WS" in output
    assert "synthetic data" in output


def test_compare_exports(capsys, tmp_path):
    csv_path, json_path = tmp_path / "data.csv", tmp_path / "data.json"
    plots = tmp_path / "plots"
    assert main(["compare", str(BANK), "--csv", str(csv_path),
                 "--json", str(json_path), "--charts", str(plots)]) == 0
    assert len(list(plots.glob("comparison_*.png"))) == 4
    assert all(path.stat().st_size > 1000 for path in plots.glob("*.png"))
    rows = json.loads(json_path.read_text())
    assert len(rows) == 4
    assert [r["cost"] for r in rows] == [19553, 32880, 16888, 16888]
    with csv_path.open(newline="") as f:
        assert len(list(csv.DictReader(f))) == 4
    assert "Saved chart" in capsys.readouterr().out


def test_missing_file(capsys, tmp_path):
    assert main(["run", str(tmp_path / "missing.json")]) == 2
    assert "Error:" in capsys.readouterr().err


def test_unsupported_extension(capsys, tmp_path):
    assert main(["run", str(tmp_path / "file.py")]) == 2
    assert "Use a .json or .csv" in capsys.readouterr().err


def test_reached_node_limit(capsys):
    assert main(["compare", str(BANK), "--node-limit", "1"]) == 2
    assert "node limit" in capsys.readouterr().err


def test_empty_chart_results(tmp_path):
    with pytest.raises(ValueError, match="At least one"):
        save_comparison_charts([], tmp_path)


def test_plan_steps_validation():
    problem = RecoveryProblem(load_json(BANK))
    with pytest.raises(ValueError):
        plan_steps(problem, ("APP", "DB"))
    result = compare(problem, ["A*"])[0]
    rows = plan_steps(problem, result.plan)
    assert rows[-1]["cumulative_cost"] == pytest.approx(16888)
    assert "minimum-cost" in explain_plan(problem, result)


def test_nonoptimal_algorithm_explanation():
    problem = RecoveryProblem(load_json(BANK))
    result = compare(problem, ["BFS"])[0]
    assert "does not guarantee" in explain_plan(problem, result)
