"""reserve asks for chipcheck.py's output (chips_gate): the tests of everything else say the box was checked. test_regen_gates.py
tests the gate itself with CHIPS_OK unset."""
import pytest


@pytest.fixture(autouse=True)
def _chips_seen(monkeypatch):
    monkeypatch.setenv("CHIPS_OK", "tests")
