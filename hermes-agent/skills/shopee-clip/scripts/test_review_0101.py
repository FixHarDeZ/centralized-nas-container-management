"""Gates of the 2027-01-01 review: an approved board is never left standing, no 🎬 clip without sound, no still picture at the end of a ✋ clip with a 3D insert."""
import json
import os
import shutil
import subprocess
import time

import headshot
import insert3d as i3
import product_build as pb
import pytest
import test_clipjob
import turngate as tg
from test_insert3d import STEPS, TALK, fake
from test_review_1226 import db, home, tap  # noqa: F401

cj = test_clipjob.cj
NSO = "บัตร Nintendo Switch Online 12 เดือน"
PICK = "IVORYBABY ไม้จิ้มฟันพลาสติก 2 ด้าน ไม้จิ้มฟันก้างปลา พร้อมกล่อง"
GO = "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈10 เครดิต)"


# ---------------------------------------------------------------- an approved board
def toothpick(home, answer, later=()):
    """30 December 23:05-23:35: the turn starts on the ✅ of NSO, delivers NSO, asks for the board of the next order and stops."""
    t = time.time() - 3600
    cj.save({**cj.intake_job("nso-membership-1", NSO, mode="presenter"), "status": "delivered", "stage": None})
    j = cj.intake_job("toothpick-ivorybaby-1", PICK, mode="presenter")
    j.update(queued_behind=["nso-membership-1"], board={"sent": cj.iso(t), "hook_id": "gadget-7"}, photo={"file": "ref1.jpg"},
             events=[{"ts": cj.iso(t - 1300), "msg": "wait: รูปไม่ตรงกับลิงก์ เลือก (1) ทำต่อด้วยรูปนี้ (2) ส่งรูปที่ถูกต้องมา"}])
    cj.save(j)
    db(home / "state.db", [
        (t + 45, "user", "✅ ผ่าน ช็อต 1 · nso-membership-1", None),
        (t + 500, "tool", tap("บอร์ด IVORYBABY ไม้จิ้มฟันพลาสติก 2 ด้าน · 1 ช็อต 10 วิ ผ่านไหมคะ", answer), "clarify"),
        (t + 503, "assistant", "ฟิกคะ คลิป NSO ส่งแล้ว ไอยูกำลังเริ่มรอบ Flow ต่อค่ะ", None), *((t + 600 + i, r, x, None) for i, (r, x) in enumerate(later))])


def test_his_go_on_a_board_is_followed_whatever_the_turn_began_with(home):
    toothpick(home, GO)
    res = cj.turn_gate("s")
    assert res["job"] == "toothpick-ivorybaby-1" and "clipjob.py new toothpick-ivorybaby-1" in res["continue"]


@pytest.mark.parametrize("answer", ["ไม่ผ่าน เปลี่ยนคำพูด", "ขอดูก่อน"])
def test_an_answer_that_is_no_go_does_not_start_it(home, answer):
    toothpick(home, answer)
    assert "new toothpick-ivorybaby-1" not in str(cj.turn_gate("s").get("continue"))


def test_his_stop_after_the_go_holds(home):
    toothpick(home, GO, [("user", "หยุดก่อน"), ("assistant", "ค่ะ")])
    assert cj.turn_gate("s")["why"] == "Fix said stop"


def test_a_board_he_has_not_answered_wakes_nobody():
    j = {"job": "x-1", "status": "open", "stage": "intake", "mode": "presenter", "shots": [], "events": [], "board": {"sent": "200"}}
    assert not tg.board_answered(j, [(100.0, GO)], float)                       # a go from before this board
    assert not tg.board_answered({**j, "board": {}}, [(300.0, GO)], float)
    assert tg.board_answered(j, [(300.0, GO)], float)
    assert not tg.board_answered({**j, "stage": None, "shots": [{"k": 1}]}, [(300.0, GO)], float)


# ---------------------------------------------------------------- 🎬 without sound
def clip(path, sound):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=180x320:r=10:d=8", "-f", "lavfi", "-i", sound, "-t", "8", "-pix_fmt", "yuv420p", str(path)], check=True)
    return str(path)


def test_a_film_with_no_sound_after_the_voice_is_refused(tmp_path, monkeypatch):
    j = {"job": "g-1", "mode": "gameplay", "events": [], "created": cj.iso()}
    monkeypatch.setattr(cj, "job_words", lambda *a, **k: [])
    why = cj.silent_problems(j, clip(tmp_path / "a.mp4", "sine=d=5,apad"))
    assert len(why) == 1 and "from 5.0 s for 3.0 s" in why[0] and "ducked" in why[0]
    assert cj.silent_problems(j, clip(tmp_path / "b.mp4", "sine=d=7,apad")) == []                       # a second of tail is fine
    assert cj.silent_problems(j, clip(tmp_path / "c.mp4", "sine=d=8,volume=0.05")) == []                # a quiet bed is sound
    monkeypatch.setattr(cj, "job_words", lambda *a, **k: [(1.0, "เอาคลิปเงียบ ไม่ต้องมีเสียง")])
    assert cj.silent_problems(j, str(tmp_path / "a.mp4")) == []


def test_deliver_asks_for_the_sound(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    assert cj.main(["new", "g-3", "--mode", "gameplay", "--product", "Thing", "--link", "https://s.shopee.co.th/x", "--workdir", str(tmp_path / "w")]) == 0
    f = clip(tmp_path / "f.mp4", "sine=d=5,apad")
    assert cj.main(["deliver", "g-3", "--final", f, "--hashtags", test_clipjob.TAGS, "--caption", "c", "--cover", "none.jpg"]) == 1
    assert "no sound at all from 5.0 s" in capsys.readouterr().err


# ---------------------------------------------------------------- ✋ + 3D: the end of the clip
def test_the_rest_of_shot_1_closes_a_clip_that_would_stand_still():
    lay = i3.lay_shots([6, 4], 0.04, 1, 2.5, 6.44, 14.5)                         # gigabyte-x870e: shot 2 ended at 10.4 of 14.5 s
    assert lay["rest"] == (lay["cut"], 6.0) and lay["resume"] is None
    lay = i3.lay_shots([6, 4], 0.04, 1, 2.5, 6.44, 12.0)                         # no more of it than the voice needs
    a, b = lay["rest"]
    assert 6.44 + 4 - 0.04 + (b - a) == pytest.approx(12.0, abs=0.01)
    assert i3.lay_shots([6, 4], 0.04, 1, 2.5, 6.44, 11.0)["rest"] is None        # under a second: the held frame is not seen
    assert i3.lay_shots([3.3, 4], 0.04, 1, 2.5, 6.44, 14.5)["rest"] is None      # nothing left of shot 1
    assert i3.lay_shots([8], 0.04, 1, 2.5, 6.44, 14.5)["rest"] is None           # one shot goes on as before


def test_make_puts_it_last_and_no_gate_takes_it_for_a_shot_of_the_board(tmp_path, monkeypatch):
    plan = {"shots": ["shot1_raw.mp4", "shot2_raw.mp4"], "from_take": "t.wav", "xfade": 0.04, "tail": 9}
    got, cuts = fake(tmp_path, monkeypatch, plan, {"after_shot": 1, "steps": STEPS})
    out = json.load(open(got["plan"]))
    ins3, names = out["insert3d"], [os.path.basename(s) for s in out["shots"]]
    assert names == ["shot1_a.mp4", "insert3d_ring.mp4", "shot2_raw.mp4", "shot1_b.mp4"] and names[ins3["rest"]] == "shot1_b.mp4"
    assert cuts[1][2] == cuts[0][3]                                              # it goes on where it stopped
    durs = [cuts[0][3], ins3["dur"], 8.0, cuts[1][3] - cuts[1][2]]
    tl, total = json.load(open(tmp_path / "subs.timeline.json")), TALK[-1][1] + 9
    assert pb.insert_problem(ins3, out["shots"], durs, 0.04, tl, []) == ""
    assert pb.fit(sum(durs) - 0.04 * 3, TALK[-1][1], 9)[2] == []
    spans = pb.board_spans(out["shots"], durs, 0.04, total, ins3)
    assert [s["k"] for s in spans] == [1, 2] and len(headshot.spans({"shot_spans": spans})[1]) == 1
    board = "1. [✋ 8 วิ] มือเปิดกล่อง\n2. [✋ 8 วิ] มือเสียบสาย"
    assert pb.shown_flags(durs, 0.04, total, board, (), {ins3["index"], ins3["rest"]}) == []


STILL = "footage 10.4s is 4.1s shorter than the VO (14.5s) — last frame frozen that long; add a shot or cut VO phrases"


def test_ius_own_look_does_not_close_a_still_end(monkeypatch):
    said = [(1.0, "ผ่าน + ให้ไอยูกด")]
    monkeypatch.setattr(cj, "job_words", lambda j, since, rows=None: [x for x in said if x[0] > since])
    j = {**test_clipjob.job(shots=1, mode="hands"), "events": [{"ts": cj.iso(50), "msg": "decide shot 1: approve"}]}

    def still(value):
        return cj.still_end_flags(j, [STILL, "pill over the product"], cj.parse_acks([f"last frame frozen={value}"]))
    assert still("frames still move at 11-14 s (checked), no freeze") == [STILL]
    assert still("ฟิก: ผ่าน + ให้ไอยูกด") == [STILL]                                # his go on the board is no word about the end
    said.append((100.0, "ส่งเลย ภาพนิ่งไม่เป็นไร"))
    assert still("ฟิก: ส่งเลย ภาพนิ่งไม่เป็นไร") == []
    probs = " ".join(cj.deliver_problems(j, {"flags": [STILL]}, {"headlines": [{"text": "x"}]}, test_clipjob.TAGS, cj.parse_acks(["last frame frozen=no freeze"])))
    assert "Your own look does not close this one" in probs and "FLAG(s)" not in probs
