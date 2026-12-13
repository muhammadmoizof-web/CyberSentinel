"""CyberSentinel AI Phase 7 Streamlit dashboard (seven working tabs).

Run from the repository root: streamlit run app.py
All incident data and reference results are synthetic and educational.
"""
from __future__ import annotations

import io
import json
import time
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

def apply_custom_ui() -> None:
    """Presentation-only SOC theme. No changes to the recovery engine."""
    st.markdown(r"""
    <style>
    :root { --soc-cyan:#32dfca; --soc-pink:#fa799b; --soc-muted:#91a9c3; --soc-line:rgba(109,195,215,.17); }
    .stApp, [data-testid="stAppViewContainer"] {
      background-color:#060d1b;
      background-image:
        radial-gradient(ellipse at 72% 12%,rgba(0,195,191,.14),transparent 47%),
        radial-gradient(ellipse at 8% 82%,rgba(35,83,182,.13),transparent 45%),
        linear-gradient(rgba(38,192,192,.035) 1px,transparent 1px),
        linear-gradient(90deg,rgba(38,192,192,.035) 1px,transparent 1px),
        linear-gradient(135deg,#050b16,#091527 65%,#060d1b);
      background-size:auto,auto,42px 42px,42px 42px,auto;
      background-attachment:fixed;
    }
    [data-testid="stAppViewContainer"]::before {
      content:"0100110  001101  101010  011001  110010   //  SYSTEM MONITOR  //  0x1A  0x7F";
      position:fixed; top:7rem; right:2%; width:27%; max-width:360px;
      word-break:break-all; pointer-events:none; z-index:0; opacity:1;
      word-break:break-all; pointer-events:none; z-index:0; opacity:1;
    }
    [data-testid="stMainBlockContainer"] { position:relative; z-index:1; }
    .block-container { max-width:1600px; padding-top:1.1rem; padding-bottom:3rem; }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#0b1525,#08101e 72%,#070c16); border-right:1px solid var(--soc-line); }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.55rem; }
    h1,h2,h3,h4 { color:#f3f8ff!important; letter-spacing:-.025em; }
    p,small,label { color:#d9e6f3; }
    .soc-topbar { display:flex;align-items:center;justify-content:space-between;gap:18px;padding:11px 19px;margin-bottom:18px;
      border:1px solid var(--soc-line);border-radius:15px;background:rgba(12,23,42,.9);box-shadow:0 10px 30px #0004; }
    .soc-brand { display:flex;align-items:center;gap:14px; }
    .soc-mark { background:linear-gradient(145deg,#1c4b67,#123039);border:1px solid #41cabc77;border-radius:12px;
      color:#48efd8;font-size:25px;padding:10px 14px; }
    .soc-brand-name { font-weight:800;font-size:22px;letter-spacing:-.05em;color:#f4faff; }
    .soc-brand-sub { font-size:11px;color:#94aeca;letter-spacing:.08em;text-transform:uppercase; }
    .soc-tag { color:#8bead8;font-size:11px;font-weight:700;letter-spacing:.13em;text-transform:uppercase;
      border:1px solid #35d6c155;padding:9px 13px;border-radius:30px;background:#35d6c111;white-space:nowrap; }
    .soc-hero {padding:23px 28px 21px;border:1px solid #35d6c144;border-left:4px solid #35d6c1;
      background:linear-gradient(110deg,rgba(18,38,61,.97),rgba(10,25,43,.9));border-radius:16px;
      margin:1rem 0 1.15rem;box-shadow:0 10px 35px #0003; }
    .soc-eyebrow { color:#4ce5d3;font-size:11px;font-weight:750;letter-spacing:.2em;text-transform:uppercase;margin-bottom:9px; }
    .soc-headline {font-size:clamp(25px,3vw,34px);font-weight:800;color:#f5faff;letter-spacing:-.04em;line-height:1.2;}
    .soc-description {font-size:14px;color:#afc4d9;margin-top:9px;}
    .soc-section {color:#d9eeff;font-size:17px;font-weight:750;margin:18px 0 10px;letter-spacing:-.02em;}
    .soc-subcaption {font-size:12px;color:#8fa8bf;margin:8px 0 18px;}
    div[data-testid="stMetric"] { background:linear-gradient(180deg,rgba(22,39,63,.98),rgba(9,20,37,.97));
      border:1px solid var(--soc-line);border-radius:14px;padding:16px 18px;
      box-shadow:inset 0 1px #ffffff08,0 9px 27px #0003;min-height:112px; }
    [data-testid="stMetricLabel"] { color:#acbfd3!important;font-size:13px!important; }
    [data-testid="stMetricValue"] { color:#f5faff!important;font-weight:800!important;letter-spacing:-.035em; }
    .stTabs [data-baseweb="tab-list"] {gap:7px;overflow-x:auto;border-bottom:1px solid #35d6c133;padding-bottom:4px;}
    .stTabs [data-baseweb="tab"] {padding:10px 13px;background:#102036;border:1px solid #284057;
      border-radius:9px;color:#c0d5e8;white-space:nowrap;font-weight:600;}
    .stTabs [aria-selected="true"] {background:#123c47!important;color:#6ef0dc!important;border-color:#46dbce!important;}
    .stButton>button[kind="primary"], .stButton>button[data-testid="stBaseButton-primary"] {
      background:linear-gradient(90deg,#087e80,#13b6a8)!important;color:white!important;border:0;
      box-shadow:0 7px 24px #12b8ae30; }
    .stButton>button, .stDownloadButton>button {border-radius:9px;transition:transform .15s ease,border-color .15s ease;}
    .stButton>button:hover,.stDownloadButton>button:hover {border-color:#36dec9!important;transform:translateY(-1px);}
    [data-testid="stDataFrame"], [data-testid="stTable"], [data-testid="stExpander"] {
      background:rgba(10,22,39,.88);border:1px solid var(--soc-line);border-radius:12px;overflow:hidden; }
    [data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--soc-line)!important;border-radius:14px!important;
      background:rgba(11,23,42,.90);}
    [data-testid="stSelectbox"] [data-baseweb="select"], [data-testid="stNumberInput"] input {
      border-color:#34546a; }
    .soc-pill {display:inline-block;padding:4px 10px;border-radius:20px;font-weight:700;font-size:11px;
      background:#29c9b722;border:1px solid #29c9b755;color:#6ef0dc;}
    @media(max-width:760px){.soc-tag{display:none}.soc-topbar{padding:10px}.soc-brand-name{font-size:18px}.soc-hero{padding:18px}}
    </style>
    """, unsafe_allow_html=True)

from cybersentinel.dashboard import (
    comparison_table, csv_bytes, dependency_graph_figure, mitre_rows,
    recovery_rows, results_json, scenario_rows,
)
from cybersentinel.explain import explain_plan
from cybersentinel.graph import available_now, critical_path
from cybersentinel.generator import generate_random_scenario
from cybersentinel.loader import ScenarioError, load_csv, load_json
from cybersentinel.metrics import compare
from cybersentinel.models import Result, Scenario
from cybersentinel.problem import RecoveryProblem
from cybersentinel.report import generate_pdf_report
from cybersentinel.risk import assess_scenario_risk
from cybersentinel.search.base import SearchLimitExceeded
from cybersentinel.advanced import schedule_recovery
from cybersentinel.search.weighted_astar import WeightedAStar
from cybersentinel.simulation import monte_carlo_recovery

ROOT = Path(__file__).resolve().parent
SCENARIOS = ROOT / "data" / "scenarios"
ALGORITHMS = ("BFS", "DFS", "UCS", "A*")

st.set_page_config(page_title="CyberSentinel AI", page_icon="🛡️", layout="wide")
apply_custom_ui()

def reset() -> None:
    """Clear analysis and replay, but keep persisted uploaded scenario selection."""
    for key in ("results", "active_scenario", "replay_step", "analysis_error"):
        st.session_state.pop(key, None)


def load_selected(name: str, upload) -> Scenario:
    """Load a named bundled scenario or a strictly parsed upload."""
    if upload is None:
        return load_json(SCENARIOS / f"{name}.json")
    if len(upload.getvalue()) > 1_000_000:
        raise ScenarioError("Uploaded scenario exceeds 1 MB.")
    if upload.name.lower().endswith(".json"):
        return load_json(io.StringIO(upload.getvalue().decode("utf-8-sig")))
    if upload.name.lower().endswith(".csv"):
        return load_csv(io.StringIO(upload.getvalue().decode("utf-8-sig")), name=Path(upload.name).stem)
    raise ScenarioError("Upload a .json or .csv file.")


def sidebar() -> tuple[str, object, list[str], int, bool]:
    """Render Phase 4 controls; reserve unimplemented advanced controls for Phase 6."""
    with st.sidebar:
        st.header("Incident settings")
        name = st.selectbox("Scenario", sorted(p.stem for p in SCENARIOS.glob("*.json")),
                            index=sorted(p.stem for p in SCENARIOS.glob("*.json")).index("reference_bank"),
                            help="Select one bundled synthetic incident scenario.")
        upload = st.file_uploader("Upload JSON or CSV", type=["json", "csv"],
                                  help="Optional custom scenario; maximum size 1 MB.")
        if st.button("Load scenario", use_container_width=True, help="Validate and preview the chosen incident."):
            reset()
            try:
                st.session_state.active_scenario = load_selected(name, upload)
                st.success("Scenario loaded. Press Run analysis.")
            except (ScenarioError, ValueError, UnicodeError) as exc:

                st.error(str(exc))

        st.divider()
        st.subheader("Random Scenario Generator")

        random_assets = st.number_input(
            "Number of Assets",
            min_value=1,
            max_value=14,
            value=8,
            step=1,
            key="random_asset_count",
        )

        random_seed = st.number_input(
            "Random Seed",
            min_value=0,
            max_value=100000,
            value=42,
            step=1,
            key="random_seed",
        )

        if st.button(
            "Generate Random Scenario",
            use_container_width=True,
        ):
            try:
                generated_scenario = generate_random_scenario(
                    num_assets=int(random_assets),
                    seed=int(random_seed),
                )

                reset()
                st.session_state.active_scenario = generated_scenario

                st.success(
                    "Random scenario generated successfully. "
                    "Press Run analysis."
                )

            except ValueError as exc:
                st.error(f"Generation failed: {exc}")

        st.subheader("Algorithms")
        enabled = [a for a in ALGORITHMS if st.checkbox(a, value=True, key=f"algorithm_{a}",
                    help=f"Include {a} when running the recovery comparison.")]
        st.checkbox("Weighted A* (Phase 6a)", value=False, disabled=True,
                    help="Weighted A* is scheduled for Phase 6a.")
        st.slider("Weight w (Phase 6a)", 1.0, 3.0, 1.0, disabled=True,
                  help="Weighted A* heuristic multiplier, added in Phase 6a.")
        st.slider("Engineers k (Phase 6a)", 1, 4, 1, disabled=True,
                  help="Parallel-engineer scheduling is added in Phase 6a.")
        st.slider("Risk weight (Phase 6b)", 0.0, 1.0, 0.0, disabled=True,
                  help="CVSS-adjusted recovery rates are added in Phase 6b.")
        node_limit = int(st.number_input("Node limit", min_value=1, max_value=2_000_000,
                        value=100_000, step=1000, help="Maximum search expansions per algorithm."))
        run = st.button("Run analysis", type="primary", use_container_width=True,
                        help="Run selected algorithms on the active scenario.")
        if st.button("Reset", use_container_width=True, help="Clear search results and replay."):
            reset()
            st.rerun()
        st.caption("Random scenario generation is added in Phase 6c.")
    return name, upload, enabled, node_limit, run


def analyze(name: str, upload, enabled: list[str], limit: int) -> None:
    """Run the search and replace cached results only on success."""
    if not enabled:
        st.error("Select at least one algorithm before running analysis.")
        return
    try:
        scenario = st.session_state.get("active_scenario") or load_selected(name, upload)
        if len(scenario.compromised_ids) > 14:
            st.warning("More than 14 compromised assets: search can grow exponentially.")
        with st.spinner("Calculating restoration plans..."):
            results = compare(RecoveryProblem(scenario), enabled, node_limit=limit)
        st.session_state.update(active_scenario=scenario, results=results, replay_step=0)
    except (ScenarioError, SearchLimitExceeded, ValueError, UnicodeError, OSError) as exc:
        st.error(f"Analysis could not finish: {exc}")


def overview(scenario: Scenario) -> None:
    """Data-driven SOC overview with dashboard panels and the original detail tables."""
    import html

    assets = scenario.asset_map
    down = scenario.compromised_ids
    risks = assess_scenario_risk(scenario)
    st.markdown("""
    <div class="soc-hero">
       <div class="soc-eyebrow">Security operations center / recovery intelligence</div>
       <div class="soc-headline">Incident overview</div>
       <div class="soc-description">Explore incident impact, asset exposure and recovery readiness using synthetic scenario data.</div>
    </div>
    """, unsafe_allow_html=True)

    summary = st.columns(4)
    metrics = (
        ("Compromised assets", len(down)),
        ("Hourly business loss", f"${sum(assets[a].loss_rate for a in down):,.0f}"),
        ("Recovery workload", f"{sum(assets[a].restore_hours for a in down):g} h"),
        ("Ready to restore", len(available_now(scenario))),
    )
    for cell, (label, value) in zip(summary, metrics):
        cell.metric(label, value)

    st.markdown(
        f'<div class="soc-subcaption">Scenario: <b>{html.escape(str(scenario.name))}</b> &nbsp; · &nbsp; '
        f'Incident: <span class="soc-pill">{html.escape(str(scenario.incident_type))}</span> &nbsp; · &nbsp; '
        'Synthetic educational data</div>', unsafe_allow_html=True
    )

    st.markdown('<div class="soc-section">Threat and asset intelligence</div>', unsafe_allow_html=True)
    left, right = st.columns([1, 1.45], gap="medium")
    risk_colors = {"Critical":"#f16c8c", "High":"#ffb86b", "Medium":"#d5b3ff", "Low":"#4ce0cb"}
    with left:
        with st.container(border=True):
            st.markdown("**Risk severity distribution**")
            levels = ("Critical", "High", "Medium", "Low")
            counts = {k: sum(r.risk_level == k for r in risks) for k in levels}
            if risks:
                risk_frame = pd.DataFrame({"Severity": list(levels), "Assets": [counts[k] for k in levels]})
                risk_frame = risk_frame[risk_frame.Assets > 0]
                donut = px.pie(risk_frame, names="Severity", values="Assets", hole=.68,
                               color="Severity", color_discrete_map=risk_colors)
                donut.update_traces(textinfo="none", hovertemplate="%{label}: %{value} assets<extra></extra>",
                                    marker=dict(line=dict(color="#0d1b2e", width=3)))
                donut.update_layout(height=285, margin=dict(l=4,r=4,t=4,b=4),
                                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                    font=dict(color="#cadbeb"), legend=dict(orientation="h",y=-.12,x=.5,xanchor="center"),
                                    annotations=[dict(text=f"<b>{len(risks)}</b><br>ASSESSED",x=.5,y=.5,
                                                      showarrow=False,font=dict(color="#eafaff",size=17))])
                st.plotly_chart(donut, use_container_width=True, key="soc_risk_donut")
            else:
                st.info("No compromised assets to assess.")
            a, b = st.columns(2)
            a.metric("Critical", counts["Critical"])
            b.metric("High", counts["High"])
    with right:
        with st.container(border=True):
            st.markdown("**Highest-risk assets**")
            if risks:
                risk_frame = pd.DataFrame([
                    {"Asset":r.asset_id,"Risk score":r.risk_score,"Severity":r.risk_level}
                    for r in risks
                ]).sort_values("Risk score",ascending=False).head(8)
                bars = px.bar(risk_frame, x="Risk score", y="Asset", orientation="h",
                              color="Severity", color_discrete_map=risk_colors, text="Risk score")
                bars.update_yaxes(categoryorder="total ascending",title=None,
                                  tickfont=dict(color="#c9deef"), showgrid=False)
                bars.update_xaxes(range=[0,max(100,float(risk_frame["Risk score"].max()) * 1.12)],
                                  gridcolor="rgba(121,165,196,.12)",title=None)
                bars.update_traces(textposition="outside", cliponaxis=False)
                bars.update_layout(height=346,margin=dict(l=3,r=34,t=8,b=15),
                                   paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                                   font=dict(color="#c9deef"),legend=dict(orientation="h",y=-.17,x=.5,xanchor="center"))
                st.plotly_chart(bars,use_container_width=True,key="soc_risk_assets")
            else:
                st.info("No asset risks for the selected scenario.")

    left, right = st.columns([1.45, 1],gap="medium")
    with left:
        with st.container(border=True):
            st.markdown("**Restoration workload by asset**")
            workload = pd.DataFrame([
                {"Asset": asset_id, "Restore hours": assets[asset_id].restore_hours}
                for asset_id in down
            ])
            if not workload.empty:
                plot = px.bar(workload.sort_values("Restore hours",ascending=False),x="Asset",y="Restore hours",
                              color="Restore hours",color_continuous_scale=["#168995","#51e4d3"])
                plot.update_layout(height=268,showlegend=False,coloraxis_showscale=False,
                                   paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                                   font=dict(color="#c9deef"),margin=dict(l=4,r=4,t=10,b=10))
                plot.update_yaxes(gridcolor="rgba(121,165,196,.12)",title=None)
                plot.update_xaxes(title=None)
                st.plotly_chart(plot,use_container_width=True,key="soc_restore_workload")
            else:
                st.info("No compromised assets.")
    with right:
        with st.container(border=True):
            st.markdown("**Incident context**")
            st.write(scenario.description or "No incident description provided.")
            st.caption("Offline MITRE ATT&CK reference mapping is available below, when bundled for this incident type.")
            st.markdown("<span class='soc-pill'>Offline analysis · No live detection</span>",unsafe_allow_html=True)

    with st.expander("MITRE ATT&CK mapping and full asset inventory", expanded=False):
        mitre = mitre_rows(scenario.incident_type, ROOT / "data" / "mitre_map.csv")
        if mitre:
            st.markdown("**Offline MITRE ATT&CK reference mapping**")
            st.dataframe(pd.DataFrame(mitre),use_container_width=True,hide_index=True)
        else:
            st.info("No bundled ATT&CK mapping for this incident type.")
        st.markdown("**Scenario asset inventory**")
        st.dataframe(pd.DataFrame(scenario_rows(scenario)),hide_index=True,use_container_width=True)


def network_tab(scenario: Scenario, results: list[Result]) -> None:
    """Replay one measured recovery plan on a dependency graph."""
    st.subheader("Network graph and recovery replay")
    if not results:
        st.info("Run analysis to enable the recovery replay.")
        return
    chosen = st.selectbox("Replay algorithm", [r.algorithm for r in results],
                          key="replay_algorithm", help="Choose which recovery sequence to animate.")
    result = next(r for r in results if r.algorithm == chosen)
    step = min(st.session_state.get("replay_step", 0), len(result.plan))
    a, b, c = st.columns(3)
    if a.button("Prev step", disabled=step == 0, help="Undo the latest replay step."):
        step -= 1
    if b.button("Next step", disabled=step == len(result.plan), help="Restore the next asset."):
        step += 1
    autoplay = c.button("Auto-play", disabled=step == len(result.plan),
                         help="Automatically replay all remaining restore actions.")
    step = st.slider("Recovery step", 0, len(result.plan), step,
                     help="Move to any point in the restoration sequence.")
    st.session_state.replay_step = step
    x, y = st.columns(2)
    deps = x.toggle("Show dependencies", value=True,
                    help="Show prerequisite-to-dependent arrows.")
    critical = y.toggle("Highlight critical path", value=False,
                        help="Highlight the longest chain by restoration hours.")
    st.toggle("Highlight attack path (Phase 6b)", disabled=True,
              help="Network attack paths will be available in Phase 6b.")
    panel = st.empty()
    detail = st.empty()
    def draw(current: int) -> None:
        panel.plotly_chart(dependency_graph_figure(scenario, result.plan, current, deps, critical),
                           use_container_width=True, key=f"graph_{chosen}_{current}_{deps}_{critical}")
        detail.caption(f"Step {current}/{len(result.plan)}. Green: restored; red: compromised. "
                       "Amber edge: critical dependency chain.")
    draw(step)
    if autoplay:
        for current in range(step + 1, len(result.plan) + 1):
            time.sleep(0.3)
            draw(current)
        st.session_state.replay_step = len(result.plan)
    chain, hours = critical_path(scenario)
    st.caption(f"Dependency critical path: {' → '.join(chain)} ({hours:g} hours). "
               "This is not necessarily the lowest-cost recovery order.")


def plan_tab(scenario: Scenario, results: list[Result]) -> None:
    """Detailed auditable sequential recovery table and exports."""
    st.subheader("Recovery plan")
    if not results:
        st.info("Run analysis to see a recovery plan.")
        return
    algorithm = st.selectbox("Algorithm", [r.algorithm for r in results],
                             key="plan_algorithm", help="Select an algorithm's computed plan.")
    result = next(r for r in results if r.algorithm == algorithm)
    rows = recovery_rows(scenario, result)
    st.metric("Modeled recovery loss", f"${result.cost:,.2f}")
    st.write("**Order:** " + " → ".join(result.plan))
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    x, y = st.columns(2)
    x.download_button("Download plan CSV", data=csv_bytes(rows), file_name="recovery_plan.csv",
                      mime="text/csv", help="Save the current plan's full step table.")
    if y.button("Copy plan", help="Display copyable recovery order in a text box."):
        st.session_state.copy_plan = " -> ".join(result.plan)
    if st.session_state.get("copy_plan"):
        st.code(st.session_state.copy_plan)
        st.caption("Use the copy icon on the code block to copy the plan.")
    st.caption("Gantt scheduling becomes available with multiple engineers in Phase 6a.")


def comparison_tab(results: list[Result]) -> None:
    """Four plots and a measured comparison table."""
    st.subheader("Algorithm comparison")
    if not results:
        st.info("Run analysis to compare the selected algorithms.")
        return
    rows = comparison_table(results)
    frame = pd.DataFrame(rows)
    best = frame.cost.min()
    st.success(f"Best measured plan cost: ${best:,.2f}. "
               "Optimality is certified only when UCS or A* has been run successfully.")
    st.dataframe(frame.style.apply(lambda col: ["background-color:#134e4a" if v == best
                                      else "" for v in col] if col.name == "cost"
                                     else ["" for _ in col], axis=0),
                 hide_index=True, use_container_width=True)
    left, right = st.columns(2)
    for col, field, title in ((left, "cost", "Recovery loss ($)"),
                              (right, "nodes_expanded", "Nodes expanded"),
                              (left, "elapsed_ms", "Execution time (ms)"),
                              (right, "peak_memory_kb", "Peak traced memory (KB)")):
        with col:
            fig = px.bar(frame, x="algorithm", y=field, title=title,
                         color="algorithm", template="plotly_dark")
            fig.update_layout(showlegend=False, paper_bgcolor="#0b1220", plot_bgcolor="#0b1220")
            st.plotly_chart(fig, use_container_width=True)
    st.download_button("Download comparison CSV", csv_bytes(rows), "comparison.csv", "text/csv",
                       help="Export measured algorithm statistics.")
    st.caption("Time and memory reflect this execution and differ between computers.")


def report_tab(scenario: Scenario, results: list[Result]) -> None:
    """Explanations and JSON export; PDF reports are assigned to Phase 5."""
    st.subheader("Explain and report")
    if not results:
        st.info("Run analysis to generate a recovery explanation.")
        return
    algorithm = st.selectbox("Explain algorithm", [r.algorithm for r in results],
                             key="explain_algorithm", help="Pick the plan to explain.")
    result = next(r for r in results if r.algorithm == algorithm)
    st.text(explain_plan(RecoveryProblem(scenario), result))
    st.info("Assumptions: synthetic data; one engineer; sequential non-preemptive recovery; "
            "fixed restore times; dependencies must be satisfied. "
            "This is a planning prototype, not attack detection or automated remediation.")
    st.download_button("Download results JSON", results_json(scenario, results),
                       "cybersentinel_results.json", "application/json",
                       help="Export real calculated plans and metrics.")
    pdf_data = generate_pdf_report(scenario, results)
    st.download_button(
        label="Download PDF Report",
        data=pdf_data,
        file_name="CyberSentinel_Incident_Report.pdf",
        mime="application/pdf",
        help="Download the incident recovery report.",
    )
    st.button("Download User Guide PDF (Phase 8)", disabled=True,
              help="Generated PDF user guide is delivered in Phase 8.")


def main() -> None:
    """Run the seven-tab educational recovery dashboard."""
    st.markdown("""
    <div class="soc-topbar">
      <div class="soc-brand"><div class="soc-mark">⬡</div>
      <div><div class="soc-brand-name">CyberSentinel AI</div>
      <div class="soc-brand-sub">Incident response · Recovery optimization</div></div></div>
      <div class="soc-tag">● Synthetic SOC workspace</div>
    </div>
    """, unsafe_allow_html=True)
    name, upload, enabled, limit, run = sidebar()
    if run:
        analyze(name, upload, enabled, limit)
    try:
        scenario = st.session_state.get("active_scenario") or load_selected(name, None)
    except (ScenarioError, ValueError, OSError) as exc:
        st.error(f"Cannot load scenario: {exc}")
        return
    results: list[Result] = st.session_state.get("results", [])
    
    
    tabs = st.tabs([
        "1. Overview",
        "2. Network Graph",
        "3. Recovery Plan",
        "4. Algorithm Comparison",
        "5. Risk Assessment",
        "6. Advanced Features",
        "7. Explain and Report",
    ])

    with tabs[0]:
        overview(scenario)
    with tabs[1]:
        network_tab(scenario, results)
    with tabs[2]:
        plan_tab(scenario, results)
    with tabs[3]:
        comparison_tab(results)

    with tabs[4]:
        st.subheader("Cybersecurity Risk Assessment")

        risks = assess_scenario_risk(scenario)

        if not risks:
            st.info("No compromised assets to assess.")
        else:
            critical = sum(r.risk_level == "Critical" for r in risks)
            high = sum(r.risk_level == "High" for r in risks)

            col1, col2, col3 = st.columns(3)
            col1.metric("Assets Assessed", len(risks))
            col2.metric("Critical Risk", critical)
            col3.metric("High Risk", high)

            risk_rows = [
                {
                    "Asset": r.asset_id,
                    "Importance": r.importance,
                    "Business Impact ($)": r.business_impact,
                    "CVSS": r.cvss,
                    "Risk Score": r.risk_score,
                    "Risk Level": r.risk_level,
                }
                for r in risks
            ]

            st.dataframe(
                pd.DataFrame(risk_rows),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("### Asset Risk Score Comparison")

            risk_chart = pd.DataFrame(risk_rows)[
                ["Asset", "Risk Score"]
            ].set_index("Asset")

            st.bar_chart(risk_chart)

            st.markdown("### Risk Level Distribution")

            risk_counts = {
                level: sum(
                    r.risk_level == level for r in risks
                )
                for level in ("Critical", "High", "Medium", "Low")
            }

            risk_distribution = pd.DataFrame(
                {
                    "Risk Level": list(risk_counts.keys()),
                    "Assets": list(risk_counts.values()),
                }
            ).set_index("Risk Level")

            st.bar_chart(risk_distribution)

            st.markdown("### Export Risk Assessment")

            risk_csv = pd.DataFrame(risk_rows).to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                label="Download Risk Assessment CSV",
                data=risk_csv,
                file_name="CyberSentinel_Risk_Assessment.csv",
                mime="text/csv",
                key="download_risk_csv",
            )

            risk_json = pd.DataFrame(risk_rows).to_json(
                orient="records",
                indent=2,
            )

            st.download_button(
                label="Download Risk Assessment JSON",
                data=risk_json,
                file_name="CyberSentinel_Risk_Assessment.json",
                mime="application/json",
                key="download_risk_json",
            )

            risk_summary = {
                "scenario": scenario.name,
                "total_assets": len(risks),
                "critical_risk": risk_counts["Critical"],
                "high_risk": risk_counts["High"],
                "medium_risk": risk_counts["Medium"],
                "low_risk": risk_counts["Low"],
                "highest_risk_asset": risks[0].asset_id,
                "highest_risk_score": risks[0].risk_score,
            }

            st.download_button(
                label="Download Risk Summary JSON",
                data=json.dumps(risk_summary, indent=2),
                file_name="CyberSentinel_Risk_Summary.json",
                mime="application/json",
                key="download_risk_summary",
            )

            st.caption(
                "Educational risk scoring based on asset "
                "importance, estimated business impact, "
                "and available CVSS scores. "
                "Recovery dependencies must still be respected."
            )
    
    with tabs[5]:
        st.subheader("Advanced Recovery Features")

        st.markdown("### Multi-Engineer Recovery Scheduling")

        engineer_count = st.selectbox(
            "Number of Recovery Engineers",
            options=[1, 2, 3],
            index=1,
            key="advanced_engineers",
        )

        try:
            schedule = schedule_recovery(
                scenario,
                engineers=engineer_count,
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Engineers", engineer_count)
            col2.metric(
                "Total Recovery Time",
                f"{schedule.total_hours:.2f} hours",
            )
            col3.metric(
                "Estimated Business Loss",
                f"${schedule.total_loss:,.2f}",
            )

            st.markdown("#### Recovery Schedule")

            schedule_rows = [
                {
                    "Asset": task.asset_id,
                    "Engineer": task.engineer_id,
                    "Start (h)": task.start_hour,
                    "Finish (h)": task.finish_hour,
                }
                for task in schedule.tasks
            ]

            st.dataframe(
                pd.DataFrame(schedule_rows),
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                "Greedy multi-engineer scheduling using "
                "synthetic educational data. "
                "Optimality is not guaranteed."
            )

        except (ValueError, RuntimeError) as exc:
            st.error(f"Scheduling failed: {exc}")

        st.divider()
        st.markdown("### Weighted A* Search")

        weight = st.slider(
            "Heuristic Weight",
            min_value=1.0,
            max_value=3.0,
            value=1.5,
            step=0.5,
            key="advanced_weight",
        )

        if st.button("Run Weighted A*", key="run_weighted_astar"):
            try:
                weighted_result = WeightedAStar(
                    weight=weight,
                    node_limit=100000,
                ).search(RecoveryProblem(scenario))

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Recovery Cost",
                    f"${weighted_result.cost:,.2f}",
                )
                col2.metric(
                    "Nodes Expanded",
                    weighted_result.nodes_expanded,
                )
                col3.metric(
                    "Execution Time",
                    f"{weighted_result.elapsed_ms:.2f} ms",
                )

                st.write(
                    "Recovery Order:",
                    " → ".join(weighted_result.plan),
                )

                st.caption(
                    "Weighted A* uses f(n) = g(n) + w × h(n). "
                    "Weights greater than 1 may produce "
                    "non-optimal recovery plans."
                )

            except (ValueError, RuntimeError) as exc:
                st.error(f"Weighted A* failed: {exc}")

        st.divider()
        st.markdown("### Monte Carlo Recovery Simulation")

        iterations = st.number_input(
            "Number of Simulations",
            min_value=100,
            max_value=10000,
            value=1000,
            step=100,
            key="advanced_iterations",
        )

        uncertainty = st.slider(
            "Recovery Duration Uncertainty (%)",
            min_value=0,
            max_value=50,
            value=20,
            step=5,
            key="advanced_uncertainty",
        )

        if st.button("Run Monte Carlo Simulation", key="run_monte_carlo"):
            try:
                from cybersentinel.search.astar import AStar

                baseline = AStar(
                    node_limit=100000
                ).search(RecoveryProblem(scenario))

                simulation = monte_carlo_recovery(
                    scenario,
                    baseline.plan,
                    iterations=int(iterations),
                    uncertainty=uncertainty / 100,
                    seed=42,
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Mean Recovery Time",
                    f"{simulation.mean_hours:.2f} hours",
                )
                col2.metric(
                    "P90 Recovery Time",
                    f"{simulation.p90_hours:.2f} hours",
                )
                col3.metric(
                    "Mean Business Loss",
                    f"${simulation.mean_loss:,.2f}",
                )

                st.metric(
                    "P90 Business Loss",
                    f"${simulation.p90_loss:,.2f}",
                )

                st.caption(
                    "Monte Carlo simulation uses synthetic data "
                    "and variable restoration durations. "
                    "Results are estimates, not guarantees."
                )

            except (ValueError, RuntimeError) as exc:
                st.error(f"Monte Carlo simulation failed: {exc}")

    
    with tabs[6]:
        report_tab(scenario, results)


if __name__ == "__main__":
    main()
