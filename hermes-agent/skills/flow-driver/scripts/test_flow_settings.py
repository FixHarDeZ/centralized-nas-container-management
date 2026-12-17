"""flow_settings.py: which tab, and when Flow 'shows' the asked length (no Chrome needed).

Run: uv run --with pytest pytest -q hermes-agent/skills/flow-driver/scripts/test_flow_settings.py
"""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("flow_settings", os.path.join(HERE, "flow_settings.py"))
fs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fs)

PROJECT = "https://labs.google/fx/tools/flow.google/project/b618"


def tab(url, kind="page"):
    return {"type": kind, "url": url, "webSocketDebuggerUrl": "ws://" + url[-8:]}


def test_only_the_project_page_is_driven():
    assert fs.pick_tab([tab(PROJECT), tab(PROJECT + "/edit/00f9"), tab("about:blank")]) == "ws://" + PROJECT[-8:]
    with pytest.raises(SystemExit, match="found 0"):
        fs.pick_tab([tab(PROJECT + "/edit/00f9")])                 # a clip page has no prompt bar
    with pytest.raises(SystemExit, match="found 2"):
        fs.pick_tab([tab(PROJECT), tab(PROJECT + "?x=1")])


def test_the_length_counts_only_when_flow_shows_it():
    """pliers 12-17: the slider value moved but the label did not; only what Flow prints is read."""
    assert fs.shows({"label": "10 Sec"}, 10)
    assert fs.shows({"label": "8 Sec", "trigger": "Video · 360p · 10s\ncrop_9_16\nx1"}, 10)   # the live trigger text
    assert not fs.shows({"label": "8 Sec", "trigger": "Video · 360p · 8s\ncrop_9_16\nx1", "value": "7"}, 10)
    assert not fs.shows({"trigger": "Video · 360p · 10s"}, 1)
    assert not fs.shows({}, 10)


def test_seconds_outside_the_plan_are_refused():
    with pytest.raises(SystemExit, match="3-10"):
        fs.main(["--seconds", "12"])
