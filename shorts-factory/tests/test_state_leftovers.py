"""A state file from before the removals of 2026-11-30 must not hold the bot."""
from app import state as st


def test_a_leftover_brief_goes_back_to_idle():
    state = {"mode": "shop", "shop": {"id": "p261020150000", "phase": "review"}}
    assert st.drop_removed_leftovers(state) is True
    assert state["mode"] == "idle" and "shop" not in state


def test_every_flow_wait_is_dropped():
    state = {"mode": "review", "parked": {"clip_id": "a"}, "storyboard_wait": {"token": "t"},
             "clip_wait": {"kind": "studio", "clip_id": "20261015-170226-065"}}
    assert st.drop_removed_leftovers(state) is True
    assert state["mode"] == "review"
    assert not set(state) & set(st.REMOVED_WAITS)


def test_a_clean_state_is_left_alone():
    state = {"mode": "idle", "uploads": {}}
    assert st.drop_removed_leftovers(state) is False and state == {"mode": "idle", "uploads": {}}
