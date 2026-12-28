"""The three gates of 2026-12-19 in front of a paid submit / a question: the start frame is in the box, a wrong product gets new
words, a picture Fix settled is not asked about again."""
import json
import os
import time

import askgate
import pytest
import test_clipjob

cj = test_clipjob.cj
ASKS = "Sequence of actions (start from the attached start-frame image, the previous shot's last frame):"


@pytest.fixture
def wrench(tmp_path, monkeypatch):
    """Shot 1 approved, shot 2 about to be sent."""
    for n in ("START_FRAME_OK", "SAME_PROMPT_OK"):
        monkeypatch.delenv(n, raising=False)
    for n in ("cta_order_check", "name_check", "look_check", "cast_check", "spec_check", "shade_check", "vo_rate_check", "hands_check",
              "lite_action_check", "plate_check", "squat_model_check", "shots_gate_check"):
        monkeypatch.setattr(cj, n, lambda j, k: None)                 # the prompt rules have their own tests
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"ref")
    j = cj.new_job("w-1", "presenter", "Thing", "https://s.shopee.co.th/x", 2, [str(ref)], character="น้องคิม", model="omni",
                   workdir=str(tmp_path))
    cj.set_production(j, "auto")
    (tmp_path / "s1.mp4").write_bytes(b"one")
    j["shots"][0].update(state="approved", file=str(tmp_path / "s1.mp4"), gates={})
    (tmp_path / "shot2.txt").write_text(ASKS, encoding="utf-8")
    (tmp_path / "shot1_last.jpg").write_bytes(b"frame")
    return j, tmp_path


def frame(j, d, **kw):
    cj.note_start_frame(j, 2, {"file": str(d / "shot1_last.jpg"), "from": 1, "faceless": [], **kw})


def chips(d, *rows):
    p = d / "chips2.json"
    p.write_text("Installed 2 packages\n" + json.dumps({"ok": True, "reader": "chip_read", "box": "flow-prompt-box", "chips": list(rows)}), encoding="utf-8")
    return str(p)


def row(d, name, verdict="match"):
    f = d / name
    return {"chip": "c", "verdict": verdict, "best": name, "sig": cj.ref_sig(str(f)) if f.exists() else "0"}


def test_shot_2_is_not_sent_without_its_start_frame(wrench):
    j, d = wrench
    with pytest.raises(cj.Refused, match="no start frame was made"):
        cj.reserve(j, 2, None)
    frame(j, d)
    with pytest.raises(cj.Refused, match="needs the chip check"):
        cj.reserve(j, 2, None)
    with pytest.raises(cj.Refused, match=r"not in the prompt box \(chips: ref1.jpg"):      # what the wrench job sent
        cj.reserve(j, 2, None, chips=chips(d, row(d, "ref1.jpg")))
    (d / "wrench_start.jpg").write_bytes(b"frame")                                         # the upload copy, renamed
    cj.reserve(j, 2, None, chips=chips(d, row(d, "ref1.jpg"), row(d, "wrench_start.jpg")))
    assert j["shots"][1]["state"] == "submitting" and j["shots"][1]["attempts"][-1]["prompt_sig"]


def test_the_command_line_carries_the_chip_check(wrench, monkeypatch, capsys):
    """`reserve JOB 2 --wait --chips F` end to end: the first version parsed --chips and dropped it."""
    j, d = wrench
    monkeypatch.setattr(cj, "DIR", str(d / "jobs")); monkeypatch.setattr(cj, "has_face", lambda img: True)
    monkeypatch.setattr(cj, "last_frame", lambda src, out: out)
    monkeypatch.setattr(cj.time, "sleep", lambda s: waits.append(s))
    waits = []
    cj.save(j)
    assert cj.main(["startframe", "w-1", "2"]) == 0
    nxt = json.loads(capsys.readouterr().out)["next"]
    c = chips(d, row(d, "ref1.jpg"), row(d, "shot1_last.jpg"))
    assert "--chips" in nxt and c in nxt                                              # the file name it tells IU to use
    assert cj.main(["reserve", "w-1", "2", "--wait"]) == 1
    for pace in ([None], [time.time(), None]):                                        # at once, and after the pacing sleep
        left = list(pace)
        monkeypatch.setattr(cj, "pacing_get", lambda: left.pop(0))
        assert cj.main(["reserve", "w-1", "2", "--wait", "--chips", c]) == 0
        jj = cj.load("w-1"); assert jj["shots"][1]["state"] == "submitting"
        jj["shots"][1].update(state="pending", attempts=[]); cj.save(jj)
    assert len(waits) == 1


def test_an_old_frame_or_an_old_chip_check_does_not_count(wrench):
    j, d = wrench
    frame(j, d)
    c = chips(d, row(d, "shot1_last.jpg"))
    os.utime(c, (time.time() - 900,) * 2)
    with pytest.raises(cj.Refused, match="older than this start frame"):
        cj.reserve(j, 2, None, chips=c)
    (d / "s1.mp4").write_bytes(b"another take")
    with pytest.raises(cj.Refused, match="out of date"):
        cj.reserve(j, 2, None, chips=chips(d, row(d, "shot1_last.jpg")))
    with pytest.raises(cj.Refused, match="not an output of chip_read"):
        frame(j, d); cj.reserve(j, 2, None, chips=str(d / "shot2.txt"))


def test_when_no_frame_is_needed(wrench, monkeypatch):
    j, d = wrench
    frame(j, d, file=None, **{"from": None}); j["shots"][1]["start_frame"]["faceless"] = [1]
    cj.start_frame_gate(j, 2)                                                              # no face to start from
    frame(j, d, file=None, **{"from": None})
    with pytest.raises(cj.Refused, match="out of date"):                                   # `startframe` before the file was in
        cj.start_frame_gate(j, 2)
    j["shots"][1].pop("start_frame")
    (d / "shot2.txt").write_text("a prompt that starts anywhere", encoding="utf-8")
    cj.start_frame_gate(j, 2)
    (d / "shot2.txt").write_text(ASKS, encoding="utf-8")
    monkeypatch.setenv("START_FRAME_OK", "1"); cj.start_frame_gate(j, 2)


def regen(j, d, gates=None):
    """Shot 1 was rendered from shot1.txt and Fix tapped 🔁."""
    (d / "shot1.txt").write_text("a nail gun", encoding="utf-8")
    s = j["shots"][0]
    s.update(state="regen_approved", gates=gates or {},
             attempts=[{"via": "auto", "reserved_at": cj.iso(), "ready_at": cj.iso(), "prompt_sig": cj.ref_sig(str(d / "shot1.txt")),
                        "ref_sigs": cj.ref_sigs(j)}])
    return s


@pytest.mark.parametrize("said,refused", [("Gen ใหม่สินค้าไม่ตรง", True), ("ทรงเพี้ยน", True), ("ตัวละครหน้าไม่เหมือน", False),
                                           ("เอาใหม่ เสียงเบาไป", False), (None, False)])
def test_a_wrong_product_needs_new_words(wrench, monkeypatch, said, refused):
    j, d = wrench
    regen(j, d)
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [(1, said)] if said else None)
    if refused:
        with pytest.raises(cj.Refused, match="word for word"):
            cj.reserve(j, 1, None)
        (d / "shot1.txt").write_text("the long teal barrel tool", encoding="utf-8")
    cj.reserve(j, 1, None)


def test_a_new_picture_or_a_failed_product_check_needs_new_words(wrench, monkeypatch):
    j, d = wrench
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [])
    regen(j, d, {"identity": {"ok": False, "kind": "drift"}})
    with pytest.raises(cj.Refused, match="product check failed"):
        cj.same_prompt_gate(j, 1)
    regen(j, d, {"identity": {"ok": False, "kind": "presenter"}}); cj.same_prompt_gate(j, 1)
    (d / "ref1.jpg").write_bytes(b"another picture")
    with pytest.raises(cj.Refused, match="another one now"):
        cj.same_prompt_gate(j, 1)
    monkeypatch.setenv("SAME_PROMPT_OK", "1"); cj.same_prompt_gate(j, 1)
    monkeypatch.delenv("SAME_PROMPT_OK")
    j["shots"][0]["attempts"][-1].pop("ready_at"); cj.same_prompt_gate(j, 1)               # Flow failed: nothing was drawn


@pytest.mark.parametrize("said,picked", [
    (["ใช้รูปนี้แหละ"], True), (["ใช้รูปนี้แหละ แต่ปรับ prompt ช่วยลดเพี้ยนได้ไหม"], True), (["clarify: ใช้รูปนี้ได้เลย เครื่องเป่าลม"], True),
    (["clarify: ใช้รูป Makita นี้"], True), (["ใช้รูปนี้ได้ไหม"], False), (["ไม่ใช้รูปนี้"], False), (["ทำเลย"], False), ([], False),
    (["ใช้รูปนี้แหละ", "clarify: ไม่ใช่ ส่งรูปของ Matikaili มาแทน"], False)])
def test_his_word_on_the_picture(monkeypatch, said, picked):
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [(i, x) for i, x in enumerate(said)])
    assert bool(cj.picture_words({"created": cj.iso()})) is picked


def test_his_words_stop_at_his_next_order(monkeypatch):
    """The real pair of 2026-12-19: nailgun-1 cancelled 18:53, markura-blower ordered 18:58, answered 19:06."""
    order = "ลองดู Markura เครื่องเป่าลม " + "ก" * 150 + " https://s.shopee.co.th/5VXnEIrrzk ทำคลิป shopee 8 วิ"
    rows = [(1, "Gen ใหม่สินค้าไม่ตรง"), (2, order), (3, "clarify: ใช้รูปนี้ได้เลย เครื่องเป่าลม")]
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [r for r in rows if r[0] > since])
    monkeypatch.setattr(cj, "_epoch", lambda x: x)
    assert cj.picture_words({"created": 0}) is None and cj.picture_words({"created": 2})
    assert [t for _, t in cj.job_words({}, 0)] == ["Gen ใหม่สินค้าไม่ตรง"]


DRILL = {"questions": [{"question": "รูปนี้เป็นสว่านไร้สาย Matikaili ไม่ใช่ปืนยิงตะปู ควรทำคลิปเป็นอย่างไรคะ",
                        "choices": ["ส่งรูปปืนยิงตะปู Matikaili จริงมาให้ (แนะนำที่สุด)", "ใช้รูปสว่านนี้อย่างเดียว แม้จะเป็นสว่านไร้สายก็ตาม"]}]}


def test_the_second_picture_question_is_refused_the_first_is_not():
    assert askgate.gate(DRILL, {"job": "nailgun-1"}) == (None, [])
    msg, kinds = askgate.gate(DRILL, {"job": "nailgun-1", "picked": "ใช้รูปนี้แหละ"})
    assert kinds == ["picture"] and "«ใช้รูปนี้แหละ»" in msg and "photo nailgun-1 --use" in msg
    assert askgate.gate(DRILL, {"job": "g", "picked": "ใช้รูปนี้แหละ", "footage": True}) == (None, [])


@pytest.mark.parametrize("q,c", [
    ("ช็อต 2 สินค้าไม่ตรง ไอยูเสนอให้รันใหม่ (ใช้รูปพัดลมล้วน ≈8 เครดิต)", ["ลองใหม่ รูปพัดลมอย่างเดียว", "ยกเลิกงาน"]),
    ("ฉากเดียวหรือสองฉาก ภาพอาจเบี้ยวตอนเปลี่ยนฉาก เลือกแบบไหนดี", ["ฉากเดียวทั้งคลิป", "2 ฉากตามบอร์ด"]),
    ("ขอยืนยันโหมดก่อนลงบอร์ด", ["📦 graphic ล้วน (ภาพสินค้า ไม่มีคน)", "🧑 presenter + graphic"]),
    ("ชั้นใช้งานกี่ชั้น? อ่านรูปได้ 3 / 4 / 5 ไม่ตรงกัน", ["3 ชั้น", "4 ชั้น"]),
    ("บอร์ดไขควง 8 วิ ผ่านไหมคะ", ["ผ่าน + ฟิกกดเอง 📝 (Lite)", "ผ่าน + ให้ไอยูกด 🤖 (Lite)"])])
def test_other_questions_are_not_about_the_picture(q, c):
    assert not askgate.doubts_picture(q, c)


def test_wait_cannot_ask_it_either(monkeypatch):
    j = {"job": "n", "mode": "presenter", "created": cj.iso()}
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [(1, "ใช้รูปนี้แหละ")])
    assert "Use it" in cj.picture_wait_refusal(j, "รอฟิกส่งรูปปืนยิงตะปูแบบโล่งๆ")
    assert cj.picture_wait_refusal(j, "รอฟิกกด ✅ ช็อต 1") is None
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: [])
    assert cj.picture_wait_refusal(j, "รอฟิกส่งรูปปืนยิงตะปูแบบโล่งๆ") is None


# ---- shot 1's chips (yoole-se-dryer 2026-12-24)
@pytest.fixture
def boxed(wrench, monkeypatch):
    """Shot 1 of a 🧑 job about to be sent, no frame to start from."""
    monkeypatch.delenv("CHIPS_OK")
    j, d = wrench
    monkeypatch.setattr(cj, "CHAR_DIR", str(d)); (d / "น้องคิม.jpg").write_bytes(b"face")
    j["shots"][0].update(state="pending", file=None, gates=None)
    return j, d


def test_shot_1_needs_product_and_character_in_the_box(boxed):
    j, d = boxed
    with pytest.raises(cj.Refused, match="needs the chip check") as e:
        cj.reserve(j, 1, None)
    msg = str(e.value)                                              # the whole command, with the files of this job
    assert f"--expect {d}/ref1.jpg" in msg and "น้องคิม.jpg" in msg and "chip_read.py" in msg and f"--out {d}/chips1.json" in msg and f"--chips {d}/chips1.json" in msg
    with pytest.raises(cj.Refused, match="the character น้องคิม not in the prompt box"):
        cj.reserve(j, 1, None, chips=chips(d, row(d, "ref1.jpg")))
    with pytest.raises(cj.Refused, match="the product picture not in the prompt box"):
        cj.reserve(j, 1, None, chips=chips(d, row(d, "ref1.jpg", "no-match"), row(d, "น้องคิม.jpg")))
    with pytest.raises(cj.Refused, match="a wrong picture is in the prompt box"):
        cj.reserve(j, 1, None, chips=chips(d, row(d, "ref1.jpg"), row(d, "น้องคิม.jpg"), row(d, "น้องเนย.jpg", "WRONG")))
    with pytest.raises(cj.Refused, match="not an output of chip_read"):
        cj.reserve(j, 1, None, chips=str(d / "shot2.txt"))
    assert not j["shots"][0]["attempts"]                            # nothing reserved by a refusal
    cj.reserve(j, 1, None, chips=chips(d, row(d, "ref1.jpg", "unsure"), row(d, "น้องคิม.jpg")))
    assert j["shots"][0]["state"] == "submitting"


def test_a_picture_nobody_listed_stops_the_start(boxed):
    """Advisor 12-28: product and character were there, and a stray of another job would have gone into the paid gen with them."""
    j, d = boxed
    with pytest.raises(cj.Refused, match="does not belong"):
        cj.reserve(j, 1, None, chips=chips(d, row(d, "ref1.jpg"), row(d, "น้องคิม.jpg"), row(d, "x.jpg", "no-match")))
    assert not j["shots"][0]["attempts"]


def test_a_stray_beside_the_start_frame_stops_too(wrench):
    j, d = wrench
    frame(j, d)
    for bad in ("no-match", "WRONG"):
        with pytest.raises(cj.Refused, match="does not belong") as e:
            cj.reserve(j, 2, None, chips=chips(d, row(d, "ref1.jpg"), row(d, "shot1_last.jpg"), row(d, "x.jpg", bad)))
    assert f"--expect {d}/shot1_last.jpg" in str(e.value) and f"--expect {d}/ref1.jpg" in str(e.value)      # the frame is in the command, so it reads as no stray


def test_a_regen_needs_a_new_chip_check(boxed):
    j, d = boxed
    c = chips(d, row(d, "ref1.jpg"), row(d, "น้องคิม.jpg"))
    os.utime(c, (time.time() - 300,) * 2)
    j["shots"][0].update(state="regen_approved", attempts=[{"via": "auto", "reserved_at": cj.iso()}])
    with pytest.raises(cj.Refused, match="older than the last submit"):
        cj.reserve(j, 1, None, chips=c)


def test_one_of_two_refs_is_enough_and_hands_has_no_character(boxed):
    j, d = boxed
    (d / "back.jpg").write_bytes(b"back"); j["refs"].append(str(d / "back.jpg")); j["mode"] = "hands"
    cj.chips_gate(j, 1, chips(d, row(d, "back.jpg")))


def test_when_the_chip_check_is_not_asked(boxed, monkeypatch):
    j, d = boxed
    j["plate"] = {"state": "used"}; cj.chips_gate(j, 1)
    j["plate"] = {"state": "skipped"}
    with pytest.raises(cj.Refused):
        cj.chips_gate(j, 1)
    monkeypatch.setenv("CHIPS_OK", "both chips seen by their own bytes"); cj.chips_gate(j, 1)
    assert "both chips seen" in j["events"][-1]["msg"]              # on the job, for the review


def test_shot_2_without_a_frame_needs_its_chips(boxed):
    j, d = boxed
    j["shots"][0].update(state="approved", file=str(d / "s1.mp4"), gates={})
    (d / "shot2.txt").write_text("a prompt that starts anywhere", encoding="utf-8")
    with pytest.raises(cj.Refused, match="needs the chip check"):
        cj.reserve(j, 2, None)
    cj.reserve(j, 2, None, chips=chips(d, row(d, "ref1.jpg"), row(d, "น้องคิม.jpg")))


# ---- a tap on the picture of the job ahead (pomelo-minicarry / yoole-se-dryer 2026-12-24)
ASKED = {"question": "งาน Pomelo Mini Carry รอคำตอบอยู่คะ ใช้รูปนี้ทำคลิปได้ไหม (งาน Yoole ไดร์คิว 2 รออยู่)?",
         "user_response": "✅ ใช้รูปนี้ (Recommended)", "status": "answered"}


@pytest.mark.parametrize("status", ["open", "delivered"])
def test_a_tap_about_the_job_ahead_stays_about_it_after_its_delivery(tmp_path, monkeypatch, status):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    fresh = lambda s: cj.iso(cj.now() - s)     # open_jobs() drops an open job untouched for ACTIVE_FRESH_H (24 h): a fixed
    ahead = {"job": "pomelo-minicarry", "product": "Pomelo Mini Carry", "status": status, "created": fresh(5180),
             "updated": fresh(4400), "shots": [], "events": []}          # date 24 h old left partners() empty and the tap
    j = {"job": "yoole-se-dryer", "product": "Yoole ไดร์", "status": "open", "created": fresh(5000),  # read as this job's
         "updated": fresh(4300), "queued_behind": ["pomelo-minicarry"], "shots": [], "events": []}
    for x in (ahead, j):
        (tmp_path / f"{x['job']}.json").write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    t0 = cj._epoch(j["created"])
    own = {"question": "Yoole ไดร์: บอร์ดนี้ผ่านไหมคะ", "user_response": "ผ่าน 🤖", "status": "answered"}
    db = test_clipjob.hermes_db(tmp_path / "state.db", [
        (t0 + 480, "tool", json.dumps({"responses": [ASKED]}, ensure_ascii=False), "clarify"),
        (t0 + 4000, "tool", json.dumps({"responses": [own]}, ensure_ascii=False), "clarify")])
    monkeypatch.setattr(cj, "HERMES_DB", db)
    assert [t for _, t in cj.board_replies(t0, j=j)] == ["clarify: ผ่าน 🤖"]
    assert not cj.picture_words(j)
    ahead_words = [t for _, t in cj.board_replies(t0, j=ahead)]
    assert "clarify: ✅ ใช้รูปนี้ (Recommended)" in ahead_words
