# CyberSentinel AI Build Journal

## Phase 0: Planning and architecture

Defined project scope, mathematical cost model, reference acceptance targets, UI requirements, risks, architecture, and phased roadmap. No code was written or tested in Phase 0.

## Phase 1: Domain models, input validation, dependency graphs, core recovery problem

**What was built and why:** Created type-safe Asset, Scenario, Action, State, and Result objects; strict JSON and CSV validation; NetworkX dependency graph helpers; and the single-engineer recovery problem exactly as formulated in the master prompt. Added five synthetic scenarios, ATT&CK mapping CSV, attacker-reachable link CSV, and automated unit tests.

**How it works:** (1) The loader checks the scenario's fields, ranges, references, and cycles. (2) The graph represents prerequisite-to-dependent edges and computes topological layers and the longest dependency chain. (3) The recovery problem starts with all compromised assets down. (4) At each state it lists legal restores alphabetically, calculates the cost based on the loss rate before restoration, and removes the restored asset. (5) The A* heuristic adds each down asset's own minimum unavoidable loss.

**Tiny example:** Assets A and B are independent, with A requiring 2 hours at loss 100/hour and B requiring 3 hours at loss 50/hour. Restore A first: 2*(100+50)+3*50=450; restore B first: 3*(100+50)+2*100=650.

**UI connection:** These functions will power Scenario selection and upload, the Overview tab, Network Graph, legal recovery steps, and algorithm calculations. The UI itself is not built during this phase.

**Run and test:** From the project root, install dependencies and run `python -m pytest -v`. The exact measured test count and output are shown in the Phase 1 delivery response. Sample inspect command: `python -c "from pathlib import Path; from cybersentinel.loader import load_json; from cybersentinel.graph import available_now; s=load_json(Path('data/scenarios/reference_bank.json')); print(available_now(s))"`. Expected: `['AUTH', 'DB', 'EMAIL', 'FILE', 'WS']`.

**Viva sentences:**
- `models.py`: immutable dataclasses define what an asset, incident, action, and result mean.
- `loader.py`: user data is parsed and checked before it becomes a valid recovery scenario.
- `graph.py`: NetworkX represents asset dependencies and derives safe restoration layers and the critical dependency chain.
- `problem.py`: the mathematical recovery objective is expressed as states, legal actions, step losses, and an A* lower bound.
- `__init__.py`: exposes commonly used package classes.
- `pyproject.toml`: makes the source-layout project installable across operating systems.
- `requirements.txt`: pins the immediate Phase 1 development dependencies.
- `conftest.py`: supplies reusable test data.
- `test_models.py`: checks dataclass behavior and loss rates.
- `test_loader.py`: checks valid files and rejects malformed or unsafe scenario inputs.
- `test_graph.py`: validates edge direction, restoration layers, and critical path.
- `test_problem.py`: verifies legal transitions, loss calculations, and heuristic consistency.
- Scenario JSON files: provide repeatable, synthetic cybersecurity incident inputs.
- `mitre_map.csv`: contains a small offline lookup of known MITRE ATT&CK techniques.
- `network_links.csv`: records example attacker-reachable connections, distinct from prerequisites.

**Known limitations:** BFS, DFS, UCS, A*, full metrics, benchmark, Streamlit dashboard, and PDF reporting are later phases. PyVis export requires its dependency to be installed. The examples are synthetic, not live incident data. `large_synthetic` contains 14 assets and is intended for guarded benchmarking rather than unrestricted exhaustive search.

## Phase 2: BFS, DFS, UCS, A* and measured search metrics

**What was built and why:** Added a shared SearchAlgorithm interface, four search implementations, a measurement wrapper using perf_counter/tracemalloc, a comparison helper, acceptance tests, and brute-force cross-checks. Search algorithms must be independently comparable using the same recovery problem.

**How it works:** (1) Each algorithm starts with the frozenset of assets still down. (2) It requests legal next restorations in alphabetical order. (3) BFS removes the oldest frontier state first; DFS removes the newest state first; UCS removes the lowest accrued loss; A* removes the lowest accrued loss plus an admissible estimate. (4) Parent pointers reconstruct a completed plan. (5) The wrapper records counts, elapsed time, and traced peak memory.

**Tiny example:** With independent A (2 hours, loss 100/hour) and B (3 hours, loss 50/hour), A->B costs 450, while B->A costs 650. UCS and A* choose the lower-cost sequence. BFS prioritizes fewest restorations and is not guaranteed to minimize cost.

**UI connection:** `metrics.compare` and `comparison_rows` will power the Algorithm Comparison tab, while each Result's ordered plan will power the Recovery Plan and replay tabs. Phase 2 does not implement the UI.

**Run and test:** `python -m pytest -v` from the installed project root; or run the Python comparison example from README. The bank's measured acceptance results are BFS 19553 / 72 expanded, DFS 32880 / 9, UCS 16888 / 43, A* 16888 / 24. Timing and memory vary by machine.

**Viva sentences:**
- `search/base.py`: establishes the common planner interface, memory/time profiling, node limit, and parent reconstruction.
- `search/bfs.py`: searches with a FIFO queue and returns the first minimum-step valid recovery plan.
- `search/dfs.py`: searches deeply using a LIFO stack with alphabetical successor pushes.
- `search/ucs.py`: selects the lowest actual accumulated loss using a stable priority queue.
- `search/astar.py`: improves search ordering using actual accumulated loss plus an admissible future-loss heuristic.
- `search/__init__.py`: publishes algorithm classes for callers.
- `metrics.py`: runs multiple algorithms independently and prepares comparable result records.
- `test_search.py`: checks reference costs, node counts, metrics, limits, and API behavior.
- `test_optimality.py`: validates UCS and A* against brute-force enumeration on reproducible random DAGs, with additional Hypothesis properties when installed.

**Known limitations:** Timing and peak-memory values are dependent on platform and runtime. The 14-asset safeguard prevents unbounded large searches unless a node limit is provided. Hypothesis tests require installing the pinned Hypothesis dependency. CLI, dashboard, visual charts and PDF export belong to later phases. Only the sequential one-engineer model is implemented.

**Measured Phase 2 verification (Python 3.13 environment):** `70 passed in 0.67s` under coverage. Source statement coverage was 91% overall. Reference costs and expanded-node targets matched exactly. The Hypothesis package was not available locally and network installation failed; its optional property test was therefore not collected, while 30 reproducible seeded brute-force tests ran successfully. These figures describe this run only and can vary on other machines.

## Phase 3: CLI, comparison charts, and explainable plans

**What was built and why:** Implemented `cli.py` with `run`, `compare`, and `explain` commands; `charts.py` for four static PNG comparison plots; and `explain.py` for legal-restoration reasoning and cost schedules. All results come from the existing search and recovery modules, not hardcoded outputs.

**How it works, step by step:** (1) `cli.py` parses the scenario path, requested algorithm(s), export options, and node limit. (2) The loader reads and validates JSON/CSV. (3) The shared search interface runs selected algorithms and measures cost, speed, memory, and search size. (4) `plan_steps` replays an actual plan, summing the currently-down loss rates and documenting prerequisites. (5) `charts.py` plots the measured results using Matplotlib's offline Agg backend. (6) `compare` can export CSV and JSON with the same measurements printed to the console.

**Tiny example:** With two independent systems A (2 hours, loss $100/hour) and B (3 hours, loss $50/hour), A then B costs $450, whereas B then A costs $650. The explanation records the active loss rate and restoration completion time for each step.

**Dashboard feature connection:** CLI output and `plan_steps` will supply the Recovery Plan table and explanations in tab 3 and tab 9. `comparison_rows` and `save_comparison_charts` support comparison visuals in tab 4. The Streamlit interface itself is scheduled for Phase 4.

**Run and test:** After installing dependencies and the package, run `python -m pytest -v`. For a real CLI smoke check, use `python cli.py compare data/scenarios/reference_bank.json --csv outputs/results.csv --json outputs/results.json --charts outputs/charts`. Expected reference costs: BFS $19,553, DFS $32,880, UCS and A* $16,888; four PNG charts, one CSV file and one JSON file. Measured time/memory depend on the machine.

**Viva-ready file explanations:**
- `cli.py`: turns validated recovery scenarios into usable terminal commands and export options.
- `src/cybersentinel/explain.py`: explains which prerequisites allow each action and calculates its actual hour-by-hour cost contribution.
- `src/cybersentinel/charts.py`: creates four offline comparison charts from measured algorithm results.
- `tests/test_cli.py`: checks command output, export files, errors, node limits, chart output and explanation correctness.
- `README.md`: documents the exact command-line usage and assumptions.
- `requirements.txt` and `pyproject.toml`: declare the Matplotlib requirement for offline chart creation.
- `docs/BUILD_JOURNAL.md`: records implementation decisions and viva-ready explanations.

**Known limitations:** This phase uses the Phase 2 single-engineer sequential model. The explanations document observed legal order and costs but do not assert speculative business decisions. Chart plots are static PNGs, not yet dashboard interactions. Streamlit UI and PDF report creation are still future phases. Data is synthetic.

## Phase 4: Streamlit dashboard (initial tabs)

Status: Implemented. Run locally using `streamlit run app.py`.

### What was built and why
Added `app.py` and `src/cybersentinel/dashboard.py` to present the existing tested
search model through a visual, dark-friendly interface. The active tabs are
Overview, Network Graph, Recovery Plan, Algorithm Comparison, and Explain and Report.
These are tabs 1-4 and 9 of the final nine-tab specification.

### How it works
1. Select a bundled scenario or upload a validated JSON/CSV scenario (max 1 MB).
2. Select BFS, DFS, UCS and/or A* and set the expansion limit.
3. Press Run analysis to store calculated results in Streamlit session state.
4. Review KPIs and the asset table; replay the plan step by step on the directed graph.
5. Read individual step costs, explore four comparison charts, and download CSV/JSON.
6. The Explain tab produces rule-based reasons from tested Phase 3 logic.

Example: in reference_bank, A* restores AUTH before DB, then PAY, APP, WEB,
EMAIL, FILE and WS for modeled loss $16,888, with 24 expanded nodes.

### Dashboard features powered
`app.py` powers the sidebar and five working tabs; `dashboard.py` prepares
network figures, tables, incident MITRE lookup, status replay and exports.
The attack-path, weighted search, multi-engineer and risk controls are disabled
and labeled with their future phases rather than silently pretending to work.
PDF report and generated user-guide PDF buttons are also disabled until phases 5/8.

### Run and test
Windows: activate `.venv`, `python -m pip install -r requirements.txt`,
`python -m pip install -e .`, `python -m pytest -v`, `streamlit run app.py`.
Mac/Linux: same commands using the platform's virtual-environment activation.
Expected: five visible tabs, working controls and scenario comparisons.
Tests: `python -m pytest tests/test_dashboard.py -v`.

### Viva-ready file descriptions
- `app.py`: Streamlit user interface and session-state orchestration.
- `dashboard.py`: testable transformations of scenario and measured search data into graph and download content.
- `test_dashboard.py`: validates replay, tables, chart assembly, offline mapping and exports.

### Known limitations
No live attack detection or remediation. Synthetic loss rates. Single engineer.
No advanced scheduling/what-if/scalability/Monte Carlo or PDFs in this phase.
Graph visualizes prerequisites but not network reachability or compromise spread.
Offline MITRE mappings are static lookups, not detected behaviors.
