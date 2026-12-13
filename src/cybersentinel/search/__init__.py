"""Four classical search algorithms with a common `.search(problem)` interface."""
from .astar import AStar
from .bfs import BFS
from .dfs import DFS
from .ucs import UCS
from .base import SearchAlgorithm, SearchLimitExceeded

__all__ = ["AStar", "BFS", "DFS", "UCS", "SearchAlgorithm", "SearchLimitExceeded"]
