"""reserve asks for chipcheck.py's output (chips_gate): the tests of everything else say the box was checked. test_regen_gates.py
tests the gate itself with CHIPS_OK unset. OPUSREAD_OFF: no test may call Claude on Fix's subscription (`claude` is on PATH on both machines)."""
import os

import pytest

os.environ["OPUSREAD_OFF"] = "1"


@pytest.fixture(autouse=True)
def _chips_seen(monkeypatch):
    monkeypatch.setenv("CHIPS_OK", "tests")
