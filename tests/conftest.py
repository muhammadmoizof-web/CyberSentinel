from pathlib import Path

import pytest

from cybersentinel.loader import load_json


@pytest.fixture
def scenario_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "scenarios"


@pytest.fixture
def bank(scenario_dir):
    return load_json(scenario_dir / "reference_bank.json")
