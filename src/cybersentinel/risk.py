
"""Risk assessment for synthetic cybersecurity recovery scenarios."""

from __future__ import annotations

from dataclasses import dataclass

from cybersentinel.models import Scenario


@dataclass(frozen=True)
class AssetRisk:
    """Risk assessment result for one compromised asset."""

    asset_id: str
    importance: int
    business_impact: float
    cvss: float | None
    risk_score: float
    risk_level: str


def calculate_risk_score(
    importance: int,
    business_impact: float,
    cvss: float | None = None,
) -> float:
    """Calculate a normalized risk score between 0 and 100."""

    if isinstance(importance, bool) or not isinstance(
        importance, int
    ) or not 1 <= importance <= 10:
        raise ValueError("Importance must be between 1 and 10.")

    if (
        isinstance(business_impact, bool)
        or not isinstance(business_impact, (int, float))
        or not 0 <= business_impact
    ):
        raise ValueError("Business impact must be non-negative.")

    if cvss is not None:
        if (
            isinstance(cvss, bool)
            or not isinstance(cvss, (int, float))
            or not 0 <= cvss <= 10
        ):
            raise ValueError("CVSS must be between 0 and 10.")

    importance_score = importance / 10

    impact_score = min(float(business_impact) / 1000, 1.0)

    if cvss is None:
        score = (
            importance_score * 0.55
            + impact_score * 0.45
        )
    else:
        score = (
            importance_score * 0.40
            + impact_score * 0.35
            + (cvss / 10) * 0.25
        )

    return round(score * 100, 2)


def classify_risk(score: float) -> str:
    """Convert a numerical score into a risk category."""

    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 25:
        return "Medium"
    return "Low"


def assess_scenario_risk(
    scenario: Scenario,
) -> tuple[AssetRisk, ...]:
    """Rank compromised assets by their estimated risk scores."""

    results = []

    for asset in scenario.assets:
        if not asset.compromised:
            continue

        business_impact = (
            asset.cost_per_hour * asset.restore_hours
        )

        cvss = getattr(asset, "cvss", None)

        score = calculate_risk_score(
            importance=asset.importance,
            business_impact=business_impact,
            cvss=cvss,
        )

        results.append(
            AssetRisk(
                asset_id=asset.id,
                importance=asset.importance,
                business_impact=business_impact,
                cvss=cvss,
                risk_score=score,
                risk_level=classify_risk(score),
            )
        )

    return tuple(
        sorted(
            results,
            key=lambda item: item.risk_score,
            reverse=True,
        )
    )
