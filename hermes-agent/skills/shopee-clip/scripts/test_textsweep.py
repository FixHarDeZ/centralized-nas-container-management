"""textsweep.py: text that stays put at a frame edge = Flow-drawn chrome; print moving with the product is not."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textsweep as ts

IG = ("onikuma", (0.08, 0.03, 0.30, 0.07), 0.95)          # the handle in onikuma-t27's Instagram frame (top band)


def frames(*per_t):
    return [(round(i * ts.STEP, 2), items) for i, items in enumerate(per_t)]


def test_a_pinned_handle_at_the_top_is_flagged():
    """onikuma-t27 2026-11-29: Fix's own 📝 render opened on an Instagram post frame for 0-2.2 s."""
    v = ts.verdict(ts.tracks(frames([IG], [IG], [IG], [IG], [], [], [])))
    assert [(p["text"], p["t0"], p["t1"], p["zone"]) for p in v["flag"]] == [("onikuma", 0.0, 2.0, "top")]
    assert "onikuma" in ts.note(v) and "0.0-2.0" in ts.note(v)


def test_print_that_moves_with_the_product_is_not_pinned():
    moving = [[("deli", (0.30 + 0.06 * i, 0.50, 0.40 + 0.06 * i, 0.53), 0.9)] for i in range(6)]
    assert ts.tracks(frames(*moving)) == []


def test_a_short_flash_or_one_misread_is_not_pinned():
    assert ts.tracks(frames([IG], [IG], [], [], [])) == []                        # 1 s, 2 reads
    wobble = [("onikuma", IG[1], 0.95), ("onlkuma", IG[1], 0.9), ("onikuma", IG[1], 0.95)]
    assert ts.tracks(frames([wobble[0]], [wobble[1]], [], [wobble[2]]))[0]["n"] == 3  # a letter off, a missed frame


def test_edge_print_on_a_close_up_with_mid_frame_print_is_only_listed():
    """saga3-switch 2026-11-29: the held case filled the frame — NINTENDO SWITCH / SQUARE ENIX at the edges."""
    top = ("NINTENDO", (0.1, 0.05, 0.4, 0.09), 0.9)
    mid = ("DESTINIES UNITED", (0.2, 0.4, 0.8, 0.45), 0.9)
    v = ts.verdict(ts.tracks(frames(*[[top, mid]] * 6)))
    assert v["flag"] == [] and {p["text"] for p in v["listed"]} == {"NINTENDO", "DESTINIES UNITED"}
    assert ts.note(v) == ""
