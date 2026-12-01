"""End card with a sub over it: the card picture shrinks into the room between the CTA pill and the sub band.

sth-ps5 2026-11-30: the crop card filled the window (y 278-820) and the CTA sub "พรีออเดอร์ได้แล้ว" sat on the
title's HEAVEN letters. Fix 2026-12-01: shrink the card, keep the sub where it is (below the window is under
every platform's caption UI)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_v5 as b  # noqa: E402


def test_card_room_is_between_the_pill_and_the_sub_band():
    top, bottom = b.card_room(pill_y=210, sub_marginv=465)
    assert top >= 252 and bottom <= 685          # pill box ends y 252, a 2-line sub starts ~y 685
    assert bottom - top >= 400


def test_a_crop_card_is_scaled_into_the_room_and_centred():
    x0, y0, w, h = b.card_box(720, 542, 262, 677, 720)   # sth-ps5's card: 720x542 in the window
    assert y0 >= 262 and y0 + h <= 677
    assert abs(w / h - 720 / 542) < 0.02         # aspect kept
    assert abs((x0 + w / 2) - 360) <= 1          # centred


def test_a_card_that_already_fits_is_only_moved_never_enlarged():
    x0, y0, w, h = b.card_box(720, 405, 262, 677, 720)   # a "wide" 16:9 card
    assert (w, h) == (720, 405) and x0 == 0 and 262 <= y0 and y0 + h <= 677


def test_subs_over_the_card_decide_the_fit():
    ev = [(18.0, 20.4, "a"), (21.0, 23.5, "พรีออเดอร์ได้แล้ว")]
    assert b.subs_over(ev, 20.9, 25.0)
    assert not b.subs_over(ev[:1], 20.9, 25.0)
