"""Generate an offline CyberSentinel AI incident recovery PDF report."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from .explain import plan_steps
from .problem import RecoveryProblem


NAVY = colors.HexColor("#14243A")
CYAN = colors.HexColor("#087E9B")


def _table(rows, widths=None):
    """Create a readable table with a repeating header."""
    table = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EFF4F8")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def generate_pdf_report(scenario, results) -> bytes:
    """Return PDF bytes for a scenario and its measured search results."""
    if not results:
        raise ValueError("At least one search result is required.")

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=38, leftMargin=38,
        topMargin=42, bottomMargin=42,
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"],
        textColor=NAVY, fontSize=19, leading=24,
        alignment=TA_CENTER, spaceAfter=16,
    ))

    story = []

    def heading(text):
        story.append(Spacer(1, 13))
        story.append(Paragraph(escape(text), styles["Heading2"]))
        story.append(Spacer(1, 6))

    def paragraph(text):
        story.append(Paragraph(escape(str(text)), styles["BodyText"]))
        story.append(Spacer(1, 7))

    story.append(Paragraph(
        "CyberSentinel AI<br/>Incident Recovery Report",
        styles["ReportTitle"],
    ))

    paragraph("Scenario: " + scenario.name)
    paragraph("Incident type: " + scenario.incident_type)
    paragraph("Synthetic data. Educational prototype.")

    heading("1. Incident Overview")
    paragraph(scenario.description or "Synthetic cybersecurity incident.")
    paragraph(
        f"Compromised assets: {len(scenario.compromised_ids)}"
    )

    heading("2. Affected Assets")
    asset_rows = [[
        "Asset", "Restore (h)", "Loss ($/h)", "Depends on"
    ]]
    for asset in scenario.assets:
        if asset.compromised:
            asset_rows.append([
                asset.id,
                f"{asset.restore_hours:g}",
                f"{asset.loss_rate:,.2f}",
                ", ".join(asset.prerequisites) or "None",
            ])
    story.append(_table(asset_rows, [72, 89, 103, 255]))

    heading("3. Algorithm Comparison")
    compare_rows = [[
        "Algorithm", "Cost ($)", "Expanded", "Time (ms)"
    ]]
    for result in results:
        compare_rows.append([
            result.algorithm,
            f"{result.cost:,.2f}",
            str(result.nodes_expanded),
            f"{result.elapsed_ms:.3f}",
        ])
    story.append(_table(compare_rows, [110, 140, 125, 144]))

    optimal_results = [
        r for r in results if r.algorithm in ("UCS", "A*")
    ]
    selected = min(
        optimal_results or results,
        key=lambda r: r.cost,
    )

    heading("4. Selected Recovery Plan")
    paragraph("Algorithm: " + selected.algorithm)
    paragraph("Total modeled loss: $" + f"{selected.cost:,.2f}")
    paragraph("Recovery order: " + " -> ".join(selected.plan))

    problem = RecoveryProblem(scenario)
    steps = plan_steps(problem, selected.plan)

    step_rows = [[
        "Step", "Asset", "Start (h)", "Finish (h)", "Loss ($)"
    ]]
    for step in steps:
        step_rows.append([
            str(step["step"]),
            step["asset"],
            f'{step["start_hours"]:g}',
            f'{step["finish_hours"]:g}',
            f'{step["step_cost"]:,.2f}',
        ])
    story.append(_table(step_rows, [60, 90, 110, 110, 149]))

    heading("5. Recovery Explanation")
    for step in steps:
        paragraph(
            f'Step {step["step"]}: restore {step["asset"]}. '
            f'{step["reason"]}. '
            f'Step loss: ${step["step_cost"]:,.2f}.'
        )

    heading("6. Assumptions and Limitations")
    paragraph(
        "The core model uses one engineer, sequential non-preemptive "
        "restoration, fixed restoration times and prerequisite constraints."
    )
    paragraph(
        "The system plans recovery after detection. It does not detect "
        "attacks or automatically perform incident remediation."
    )
    paragraph(
        "Costs, incident information and asset values are synthetic. "
        "Execution time and memory measurements depend on the computer."
    )

    doc.build(story)
    return buffer.getvalue()
