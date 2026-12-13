"""Algorithm comparison metrics for the later CLI and Streamlit dashboard."""
from __future__ import annotations

from dataclasses import asdict
from typing import Iterable

from .models import Result
from .problem import RecoveryProblem
from .search import AStar, BFS, DFS, UCS, SearchAlgorithm

ALGORITHMS: dict[str, type[SearchAlgorithm]] = {
    "BFS": BFS, "DFS": DFS, "UCS": UCS, "A*": AStar,
}


def compare(problem: RecoveryProblem, algorithms: Iterable[str] = ("BFS", "DFS", "UCS", "A*"),
            *, node_limit: int | None = None) -> list[Result]:
    """Run selected algorithms independently and return recorded measurements."""
    results: list[Result] = []
    for name in algorithms:
        if name not in ALGORITHMS:
            raise ValueError(f"Unknown algorithm {name!r}; choose {list(ALGORITHMS)}")
        results.append(ALGORITHMS[name](node_limit=node_limit).search(problem))
    return results


def comparison_rows(results: Iterable[Result]) -> list[dict[str, object]]:
    """Prepare plain dictionaries, ready for CSV, JSON or a DataFrame."""
    values = list(results)
    optimum = min((r.cost for r in values if r.algorithm in ("UCS", "A*")), default=None)
    return [{**asdict(result), "optimal": optimum is not None and abs(result.cost - optimum) < 1e-8,
             "optimality_gap_pct": None if optimum in (None, 0) else (result.cost / optimum - 1) * 100}
            for result in values]
