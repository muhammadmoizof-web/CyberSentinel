"""Save four offline comparison charts using Matplotlib's noninteractive backend."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .models import Result


METRICS = (
    ("cost", "Recovery loss ($)", "cost"),
    ("nodes_expanded", "Nodes expanded", "nodes_expanded"),
    ("elapsed_ms", "Elapsed time (ms)", "elapsed_ms"),
    ("peak_memory_kb", "Peak traced memory (KB)", "peak_memory_kb"),
)


def save_comparison_charts(results: Iterable[Result], directory: str | Path) -> list[Path]:
    """Create four independent PNGs; return the paths that were written."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = list(results)
    if not rows:
        raise ValueError("At least one algorithm result is required to draw charts.")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for field, ylabel, filename in METRICS:
        fig, ax = plt.subplots(figsize=(7, 4))
        try:
            ax.bar([row.algorithm for row in rows], [getattr(row, field) for row in rows])
            ax.set_ylabel(ylabel)
            ax.set_xlabel("Algorithm")
            ax.set_title(f"CyberSentinel AI: {ylabel}")
            ax.grid(axis="y", alpha=0.2)
            fig.tight_layout()
            path = directory / f"comparison_{filename}.png"
            fig.savefig(path, dpi=140)
            saved.append(path)
        finally:
            plt.close(fig)
    return saved
