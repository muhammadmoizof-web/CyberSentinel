
"""Automated tests for the CyberSentinel risk assessment module."""

import pytest

from cybersentinel.generator import generate_random_scenario
from cybersentinel.loader import load_json
from cybersentinel.risk import (
    assess_scenario_risk,
    calculate_risk_score,
    classify_risk,
)


def test_risk_score_without_cvss():
    score = calculate_risk_score(
        importance=8,
        business_impact=500,
    )
    assert score == 66.5


def test_risk_score_with_cvss():
    score = calculate_risk_score(
        importance=8,
        business_impact=500,
        cvss=9.0,
    )
    assert score == 72.0


def test_risk_score_minimum():
    assert calculate_risk_score(1, 0) == 5.5


def test_risk_score_maximum():
    assert calculate_risk_score(10, 1000, 10) == 100.0


def test_business_impact_is_capped():
    assert calculate_risk_score(10, 1000) == (
        calculate_risk_score(10, 10000)
    )


@pytest.mark.parametrize(
    "score, expected",
    [
        (0, "Low"),
        (24.99, "Low"),
        (25, "Medium"),
        (49.99, "Medium"),
        (50, "High"),
        (74.99, "High"),
        (75, "Critical"),
        (100, "Critical"),
    ],
)
def test_risk_classification(score, expected):
    assert classify_risk(score) == expected


@pytest.mark.parametrize(
    "importance",
    [0, -1, 11, 1.5, True, None, "5"],
)
def test_invalid_importance(importance):
    with pytest.raises(ValueError):
        calculate_risk_score(importance, 500)


@pytest.mark.parametrize(
    "impact",
    [-1, True, None, "500"],
)
def test_invalid_business_impact(impact):
    with pytest.raises(ValueError):
        calculate_risk_score(5, impact)


@pytest.mark.parametrize(
    "cvss",
    [-1, 10.1, True, "9", None],
)
def test_cvss_validation(cvss):
    if cvss is None:
        assert calculate_risk_score(5, 500, cvss) >= 0
    else:
        with pytest.raises(ValueError):
            calculate_risk_score(5, 500, cvss)


def test_reference_scenario_risk_count():
    scenario = load_json("data/scenarios/reference_bank.json")
    risks = assess_scenario_risk(scenario)

    assert len(risks) == 8


def test_risks_are_sorted_descending():
    scenario = load_json("data/scenarios/reference_bank.json")
    risks = assess_scenario_risk(scenario)

    scores = [risk.risk_score for risk in risks]
    assert scores == sorted(scores, reverse=True)


def test_reference_highest_risk_asset():
    scenario = load_json("data/scenarios/reference_bank.json")
    risks = assess_scenario_risk(scenario)

    assert risks[0].asset_id == "PAY"
    assert risks[0].risk_score == 88.0
    assert risks[0].risk_level == "Critical"


def test_generated_scenario_risk_assessment():
    scenario = generate_random_scenario(
        num_assets=8,
        seed=42,
    )
    risks = assess_scenario_risk(scenario)

    assert len(risks) == 8

    for risk in risks:
        assert 0 <= risk.risk_score <= 100
        assert risk.risk_level in {
            "Low",
            "Medium",
            "High",
            "Critical",
        }


def test_risk_assessment_is_reproducible():
    scenario = generate_random_scenario(
        num_assets=8,
        seed=42,
    )

    first = assess_scenario_risk(scenario)
    second = assess_scenario_risk(scenario)

    assert first == second


def test_empty_scenario_risk_assessment():
    from cybersentinel.models import Scenario

    scenario = Scenario(
        name="empty_risk_test",
        incident_type="test",
        assets=(),
    )

    risks = assess_scenario_risk(scenario)

    assert risks == [] or risks == ()
