"""countcue.py: the finger count and its number pills land on the words (yoole-se-dryer 2026-12-24)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import countcue as cc  # noqa: E402
import recipe  # noqa: E402

VO = "ใครเคยเป่าผมแล้วผมชี้ฟูบ้าง อาจเพราะไดร์เดิมลมร้อนเกินไป ตัวนี้ไอออนลบ 200 ล้าน หนึ่งแห้งไว สองลดผมชี้ฟู สามด้ามเบาค่ะ"


def spec(*acts, vo=VO):
    return {"shots": [{"actions": list(acts), "vo": vo}]}


SENT = spec("(0-4 วิ) She dries her hair", "(4-7 วิ) She holds the dryer beside her cheek, while her left hand raises ONE finger",
            "(7-10 วิ) her left hand shows two fingers and then three fingers in turn, smiling")
GOOD = spec("(0-6.5 วิ) She dries her hair", "(6.5-7.5 วิ) her left hand raises one finger as she says the first reason",
            "(7.5-8.5 วิ) two fingers as she says the second reason", "(8.5-10 วิ) three fingers as she says the third reason")


def test_the_estimate_is_near_what_was_measured():
    assert all(abs(a - b) < 0.5 for a, b in zip(cc.spoken_at(VO, 10), (6.42, 7.46, 8.90)))
    assert cc.spoken_at("ไดร์ตัวนี้แห้งไว", 10) == [] == cc.spoken_at("หนึ่งเดียวในใจ", 10)


def test_the_prompt_that_shipped_is_refused_and_the_suggested_one_passes():
    p = cc.spec_problems(SENT, [10])
    assert len(p) == 1 and "two and three fingers" in p[0] and "one finger(s) from 4 s" in p[0] and "as she says the first reason" in p[0]
    assert cc.spec_problems(GOOD, [10]) == []


@pytest.mark.parametrize("s", [
    spec("(0-3 วิ) her index finger points at the dial", "(3-10 วิ) two fingers hold the clip"), {"shots": []},
    spec("(0-4 วิ) raises one finger", "(4-10 วิ) raises two fingers", vo="ลองดูตัวนี้เลยค่ะ")])
def test_no_count_no_word(s):
    assert cc.spec_problems(s, [10]) == []


def chars(*words):
    out = []
    for w, t0, t1 in words:
        out += [(c, t0 + i * (t1 - t0) / len(w), t0 + (i + 1) * (t1 - t0) / len(w)) for i, c in enumerate(w)]
    return out


HEARD = chars(("ไอออนลบสองร้อยล้าน", 4.6, 6.3), ("หนึ่ง", 6.42, 6.7), ("แห้งไว", 6.7, 7.1), ("สอง", 7.46, 7.7), ("ลดผมชี้ฟู", 7.7, 8.62),
              ("สาม", 8.9, 9.1), ("ด้ามเบาค่ะ", 9.1, 9.82))


def pill(t, a, b):
    return {"text": t, "start": a, "end": b}


def test_number_pills_move_onto_the_words():
    out, notes = cc.snap([pill("1", 4.6, 5.8), pill("2", 5.9, 7.5), pill("3", 7.6, 9.4)], HEARD, 9.9)
    assert [p["start"] for p in out] == [6.32, 7.36, 8.8] and len(notes) == 3              # not the สอง of 200 ล้าน
    assert all(a["end"] < b["start"] for a, b in zip(out, out[1:])) and all(p["end"] - p["start"] >= 0.8 for p in out)
    assert cc.snap(out, HEARD, 9.9) == (out, [])


def test_another_pill_makes_room_or_the_plan_stays():
    plan = [pill("Ion Care", 4.6, 6.6), pill("1", 6.7, 7.3), pill("2", 7.4, 8.0)]
    out, _ = cc.snap(plan, HEARD, 9.9)
    assert out[0]["end"] == 6.27 and out[1]["start"] == 6.32
    plan[0] = pill("Ion Care", 6.0, 6.6)
    out, notes = cc.snap(plan, HEARD, 9.9)
    assert out == plan and "no room" in notes[0]


def test_other_pills_are_left_alone():
    plan = [pill("2 BATTERIES", 1.0, 2.0), pill("Fast Dry", 3.0, 4.0)]
    assert cc.snap(plan, HEARD, 9.9) == (plan, [])
    assert cc.snap([pill("1", 1, 2), pill("2", 2.1, 3)], [], 9.9)[1][0].endswith("not heard in the voice")


def test_the_recipe_says_it():
    assert "ข้อละ 1 action" in recipe.RECIPES["rc-5"]["beats"]
