"""Acceptance criteria AC-01 to AC-20, using the same data as examples/delegation/verify.py."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "delegation"))
from scenarios import SCENARIOS  # noqa: E402
from verify import run_scenario  # noqa: E402


@pytest.mark.parametrize("steps", [s[2] for s in SCENARIOS], ids=[s[0] for s in SCENARIOS])
def test_acceptance_criterion(steps, tmp_path):
    for operation, given, expected, actual, _ in run_scenario(steps, tmp_path):
        assert actual == expected, f"{operation} {given}"
