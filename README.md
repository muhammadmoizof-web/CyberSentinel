# CyberSentinel AI (Phases 1 to 7)

An educational, offline, synthetic-data framework for reasoning about incident recovery. It does **not** detect attacks, execute real remediation, or compete with commercial SOAR software.

## Install

Python 3.10+ is required. From this directory:

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -v
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -v
```

## Try the recovery model

```python
from pathlib import Path
from cybersentinel.loader import load_json
from cybersentinel.graph import available_now, critical_path
from cybersentinel.problem import RecoveryProblem

scenario = load_json(Path('data/scenarios/reference_bank.json'))
problem = RecoveryProblem(scenario)
print(available_now(scenario))
print(critical_path(scenario))
print(problem.evaluate_plan(['AUTH','DB','PAY','APP','WEB','EMAIL','FILE','WS']))
```

Expected outputs: `['AUTH', 'DB', 'EMAIL', 'FILE', 'WS']`, `(['DB', 'APP', 'WEB'], 11.0)`, and `16888.0`.

## Scenario formats

JSON: top-level `name`, `incident_type`, and an `assets` list. Each asset must have `id`, `restore_hours`, `cost_per_hour`, and integer `importance` (1..10). Optional: `prerequisites` list, `compromised` boolean, `cvss` (0..10). All asset IDs are unique, prerequisite IDs must exist, and dependency cycles are forbidden.

CSV: columns `id,restore_hours,cost_per_hour,importance,prerequisites,compromised,cvss`; use semicolons for multiple prerequisites. `compromised` is `true` or `false`.

## Limits

Phases 1 to 7 include the cybersecurity incident recovery model, BFS, DFS, UCS, A* search algorithms, command-line interface, rule-based explanations, network visualization, Streamlit dashboard, PDF and JSON reporting, random scenario generation, multi-engineer recovery scheduling, Weighted A* search, Monte Carlo recovery simulation, and cybersecurity risk assessment with CSV and JSON exports. All incident scenarios and business impact values are synthetic and intended for educational testing.

## Phase 2: compare four search algorithms

```python
from cybersentinel.loader import load_json
from cybersentinel.problem import RecoveryProblem
from cybersentinel.metrics import compare, comparison_rows

problem = RecoveryProblem(load_json('data/scenarios/reference_bank.json'))
for result in compare(problem):
    print(result.algorithm, result.cost, result.nodes_expanded, result.plan)
```

Expected reference costs/expanded nodes: BFS `19553 / 72`, DFS `32880 / 9`, UCS `16888 / 43`, A* `16888 / 24`. Actual timing and peak memory depend on your computer. `node_limit` can be passed to `compare` for guarded searches. The newly added property test uses Hypothesis when installed. The offline build environment used to validate Phase 2 could not download Hypothesis, so its additional randomized property test was not executed there; seeded brute-force tests are always run.

## Phase 3: command-line tool and comparison charts

After installing the project with `python -m pip install -e .`, run the following from the repository root:

```bash
python cli.py run data/scenarios/reference_bank.json --algorithm 'A*'
python cli.py explain data/scenarios/reference_bank.json --algorithm 'A*'
python cli.py compare data/scenarios/reference_bank.json --csv outputs/comparison.csv --json outputs/comparison.json --charts outputs/charts
python -m pytest -v
```

On Windows PowerShell the quoted `A*` argument also works. The `run` command prints an ordered schedule and costs; `explain` prints a rule-based explanation; `compare` prints cost, expanded/generated nodes, maximum frontier, elapsed milliseconds and traced peak memory. The optional export switches write a CSV table, JSON results and four individual PNG bar charts. The charts work without internet access or a display server. CSV/JSON numerical times and memory are measured per run and vary by machine.

`--node-limit 10000` is the default protection for command-line analysis. Reaching the limit before finding a plan returns exit status 2 with a clear error. To reduce runtime for large scenarios, select `--algorithms A* UCS` when comparing. The current project also includes a Streamlit dashboard, PDF and JSON reporting, multi-engineer recovery scheduling, Weighted A* search, Monte Carlo recovery simulation, and cybersecurity risk assessment. These features use synthetic educational data and do not perform real-world incident remediation.


## Phase 4: interactive dashboard

Install Phase 4's pinned Streamlit, Plotly and pandas dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -v
streamlit run app.py
```

Open the local browser page shown by Streamlit (normally `http://localhost:8501`).
Select **reference_bank**, keep A* (or all four algorithms) checked, and press
**Run analysis**. The reference scenario should show A* cost **$16,888** and
24 nodes expanded. Tabs available now: Overview, Network Graph (replay), Recovery
Plan (CSV export), Algorithm Comparison (four Plotly charts and CSV), and
Explain and Report (rule-based explanation, results JSON).

The **Load scenario** button validates optional JSON or CSV uploads. If a custom
file is selected, press Load scenario and then Run analysis. Reset clears results.
The selected replay algorithm supports previous/next step, step slider and
one-click Auto-play. Compromised nodes are red; restored nodes are green; the
longest dependency chain can be highlighted in amber. Dependencies are
prerequisite arrows, not attack propagation.

**Phase boundaries:** The final specification has nine tabs. Phase 4 implements
only tabs 1-4 and 9. PDF report and guide export, weighted A*, multi-engineer
scheduling, attack paths, risk weighting, editable what-if data, Monte Carlo and
scalability benchmarks are not implemented yet. Future-stage controls are
explicitly labeled and disabled instead of implying functionality. The application
uses synthetic incidents and does not detect attacks or perform remediation.


## Streamlit Dashboard (Phases 4 to 7)

CyberSentinel AI includes an interactive Streamlit dashboard for exploring synthetic cybersecurity incidents, comparing recovery algorithms, and assessing recovery risks.

### Run the Dashboard

Activate the virtual environment and run the following command from the project root:

```powershell
python -m streamlit run app.py
```

Open the dashboard in your browser:

http://localhost:8501

### Dashboard Features

The dashboard contains seven tabs:

1. **Overview:** Displays incident information, compromised assets, estimated losses, restoration hours, and offline MITRE ATT&CK reference mappings.

2. **Network Graph:** Visualizes asset dependencies and supports step-by-step recovery replay, including critical-path highlighting.

3. **Recovery Plan:** Displays the recovery sequence, estimated business losses, restoration timing, and dependency information.

4. **Algorithm Comparison:** Compares BFS, DFS, UCS, and A* using recovery cost, nodes expanded, execution time, memory usage, and optimality information.

5. **Risk Assessment:** Evaluates compromised assets using asset importance, estimated business impact, and available CVSS scores. Includes risk classification, comparison charts, and CSV/JSON exports.

6. **Advanced Features:** Includes multi-engineer recovery scheduling, Weighted A* search, and Monte Carlo recovery simulation.

7. **Explain and Report:** Provides explanations of recovery decisions and allows users to export analysis results in JSON and PDF formats.

### Random Scenario Generator

Users can generate synthetic cybersecurity incident scenarios by specifying the number of assets and a random seed.

Generated scenarios can be analyzed using the available recovery algorithms and risk assessment features.

### Important Limitations

CyberSentinel AI is an educational recovery planning prototype. It uses synthetic incident data and estimated business impacts.

It does not detect real cyberattacks, execute remediation commands, or guarantee optimal results for every algorithm or advanced scheduling method.
