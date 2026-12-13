"""Command-line interface to synthetic incident recovery comparisons (Phase 3)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from cybersentinel.charts import save_comparison_charts
from cybersentinel.explain import explain_plan, plan_steps
from cybersentinel.loader import ScenarioError, load_csv, load_json
from cybersentinel.metrics import ALGORITHMS, compare, comparison_rows
from cybersentinel.problem import RecoveryProblem
from cybersentinel.search.base import SearchLimitExceeded


def build_parser() -> argparse.ArgumentParser:
    """Describe supported commands and options; all paths are user-provided."""
    parser = argparse.ArgumentParser(description="CyberSentinel AI: offline recovery planner (synthetic data)")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("run", "compare", "explain"):
        cmd = sub.add_parser(command, help=f"{command} a synthetic recovery scenario")
        cmd.add_argument("scenario", type=Path, help="Path to a JSON or CSV scenario")
        cmd.add_argument("--node-limit", type=int, default=100000, help="Maximum expanded nodes per algorithm")
        if command in ("run", "explain"):
            cmd.add_argument("--algorithm", choices=list(ALGORITHMS), default="A*")
        if command == "compare":
            cmd.add_argument("--algorithms", nargs="+", choices=list(ALGORITHMS), default=list(ALGORITHMS))
            cmd.add_argument("--csv", type=Path, help="Save results table as CSV")
            cmd.add_argument("--json", type=Path, help="Save measured results as JSON")
            cmd.add_argument("--charts", type=Path, help="Directory for four PNG charts")
    return parser


def _load(path: Path) -> RecoveryProblem:
    if path.suffix.lower() == ".json":
        return RecoveryProblem(load_json(path))
    if path.suffix.lower() == ".csv":
        return RecoveryProblem(load_csv(path))
    raise ValueError("Use a .json or .csv scenario file.")


def _save_rows(path: Path, rows: list[dict[str, object]], *, json_format: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        if json_format:
            json.dump(rows, handle, indent=2)
        else:
            flattened = [{**row, "plan": " -> ".join(row["plan"]),
                          "metadata": json.dumps(row["metadata"])} for row in rows]
            writer = csv.DictWriter(handle, fieldnames=list(flattened[0]))
            writer.writeheader()
            writer.writerows(flattened)


def _print_comparison(results: list) -> None:
    print(f"{'Algorithm':<12} {'Cost':>12} {'Expanded':>10} {'Generated':>10} {'Frontier':>10} {'Time(ms)':>12} {'Memory(KB)':>12}")
    for result in results:
        print(f"{result.algorithm:<12} {result.cost:>12,.2f} {result.nodes_expanded:>10} "
              f"{result.nodes_generated:>10} {result.max_frontier:>10} "
              f"{result.elapsed_ms:>12.3f} {result.peak_memory_kb:>12.2f}")


def main(argv: list[str] | None = None) -> int:
    """Run a single algorithm, compare algorithms, or explain a plan."""
    args = build_parser().parse_args(argv)
    try:
        problem = _load(args.scenario)
        if args.command == "compare":
            results = compare(problem, args.algorithms, node_limit=args.node_limit)
            _print_comparison(results)
            rows = comparison_rows(results)
            if args.csv:
                _save_rows(args.csv, rows, json_format=False)
                print(f"Saved CSV: {args.csv}")
            if args.json:
                _save_rows(args.json, rows, json_format=True)
                print(f"Saved JSON: {args.json}")
            if args.charts:
                for path in save_comparison_charts(results, args.charts):
                    print(f"Saved chart: {path}")
        else:
            result = compare(problem, (args.algorithm,), node_limit=args.node_limit)[0]
            if args.command == "explain":
                print(explain_plan(problem, result))
            else:
                print(f"Algorithm: {result.algorithm}")
                print(f"Plan: {' -> '.join(result.plan)}")
                print(f"Cost: ${result.cost:,.2f}")
                for step in plan_steps(problem, result.plan):
                    print(f"{step['step']}. {step['asset']}: "
                          f"{step['start_hours']:g}-{step['finish_hours']:g} h, "
                          f"loss ${step['step_cost']:,.2f}; {step['reason']}")
        print("Synthetic data. Educational prototype.")
        return 0
    except (ScenarioError, ValueError, OSError, SearchLimitExceeded, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
