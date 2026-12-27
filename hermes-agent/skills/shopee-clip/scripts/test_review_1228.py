"""Gates of the 2026-12-28 review: one thing in one place, the ordered movement, usual sizes, the look before ✅, a lost sentence, a bare «ต่อ», the
cover's own frame, the count on her fingers, words that touch or claim too much, vision reads per take."""
import json
import os
import time
import types

import autogfx as ag
import claimrule
import countcue
import footrule
import heldrule
import orderact
import orderread
import pytest
import shaperead
import test_clipjob
import thainum
import turngate
import typicalsize
from test_review_1226 import db, home  # noqa: F401

cj = test_clipjob.cj
SHOE = "รองเท้ากีฬาผู้ชายผู้หญิง พื้นรูระบายอากาศ น้ำหนักเบา Dr. Walker"
SOFA = "NIUYEAN โซฟาเป่าลมเดี่ยวพร้อมที่วางเท้าและปั๊มลมไฟฟ้า"


def board(scene, hands="ซ้าย ว่าง / ขวา ว่าง", vo="ใส่สบายมาก", gfx='headline "เบา"', cam="ดันเข้า"):
    return f'1. [🧑 10 วิ] {scene} — มือ: {hands} · สินค้า อยู่ในเฟรมจนจบ — พากย์: "{vo}" — กราฟิก: {gfx} — กล้อง: {cam}'


# ---------------------------------------------------------------- 1. one thing, one place
SET = "a living room with the sofa and small black electric air pump arranged neatly on the rug"
WALK = "(0-4 วิ) She walks in, right hand holding the small black electric air pump"


def spec(hands, acts=(WALK,), set_=SET, **kw):
    return {"set": set_, "shots": [{"hands": [hands], "actions": list(acts), **kw}]}


def test_the_pump_is_in_her_hand_or_on_the_rug():
    bad = heldrule.spec_problems(spec("left = at her side; right = holds the small black electric air pump; products = sofa on the rug"))
    assert len(bad) == 1 and "air pump" in bad[0] and "two of them" in bad[0]
    assert heldrule.spec_problems(spec("left = at her side; right = points at the air pump")) == []
    assert heldrule.spec_problems(spec("right = holds the small black electric air pump", set_="a living room with the sofa on the rug")) == []
    assert heldrule.spec_problems(spec("right = holds the small black electric air pump", acts=["She picks up the small black air pump from the rug"])) == []


@pytest.mark.parametrize("hands,act", [("left = holds the game case; right = at rest", "raises the game case beside her cheek at shoulder height"),
                                       ("left = holds the left edge of the black mainboard; right = points", "the black mainboard standing on the mat"),
                                       ("left = holds the card; right = flat on the table", "the card tilted to the lens")])
def test_a_thing_held_up_or_touched_is_fine(hands, act):
    assert heldrule.spec_problems(spec(hands, acts=[act], set_="a table")) == []


def test_the_board_keeps_the_pump_in_one_place():
    scene = "เดินเข้ามาในห้องที่วางโซฟาพร้อมปั๊มลมไฟฟ้าสีดำไว้บนพรม"
    assert "ปั๊มลมไฟฟ้าสีดำ" in heldrule.board_problems(board(scene, "ซ้าย ว่าง / ขวา ถือปั๊มลมไฟฟ้าสีดำขนาดเล็ก"))[0]
    assert heldrule.board_problems(board(scene, "ซ้าย ว่าง / ขวา ชี้ที่ปั๊มลมไฟฟ้าสีดำ")) == []
    assert heldrule.board_problems(board("หยิบ" + scene, "ซ้าย ว่าง / ขวา ถือปั๊มลมไฟฟ้าสีดำ")) == []


def shoe(act="She stands with both shoes on her feet", hand="left = at side; right = at side", **kw):
    return {"size": "as long as her foot", "shots": [{"actions": [act], "hands": [hand], **kw}]}


@pytest.mark.parametrize("kw", [{"hand": "left = holds the shoe midsole toward camera; right = at side"},
                                {"act": "Both shoes on her feet, she lifts her left hand and holds the midsole toward the lens"},
                                {"extra": ["ซูมกระแทกตอนยื่นพื้นรองเท้า"]}])
def test_no_shoe_in_a_hand(kw):
    assert "in a hand" in footrule.spec_problems(shoe(**kw), SHOE)[0]


@pytest.mark.parametrize("act", ["Both shoes on her feet, she lifts one foot slightly so the orange side of the shoe shows",
                                 "Both sandals on his feet, his left hand points at the strap while his right hand holds up two fingers",
                                 "Shoes worn on her feet, never lifted, held or brought toward the camera"])
def test_the_foot_shows_the_shoe(act):
    s = shoe(act=act)
    s["product"] = ["No holding: the shoes are never lifted, held or brought toward the camera"]
    assert footrule.spec_problems(s, SHOE) == []


def test_the_board_hand_field_has_no_shoe():
    worn = "สวมรองเท้าสีส้มที่เท้าทั้งสองข้าง"
    assert "in a hand" in footrule.board_problems(board(worn, "ซ้าย ยื่นพื้นรองเท้าเข้าหากล้อง / ขวา ว่าง"), SHOE)[0]
    for ok in ("ซ้าย ชี้ลงไปที่รองเท้าบนเท้า / ขวา ว่าง", "ซ้าย ว่าง / ขวา ยกเท้าให้เห็นพื้นรองเท้า"):
        assert footrule.board_problems(board(worn, ok), SHOE) == []


# ---------------------------------------------------------------- 2. the movement he ordered
@pytest.mark.parametrize("words,acts", [
    ("ทำคลิป shopee 10 วิ ตัวละครผู้หญิง ใส่สินค้าวิ่งที่สวน", ["วิ่ง"]), ("ตัวละครผู้ชาย กำลังขันก๊อกน้ำ", ["ขัน"]), ("ตัวละครผู้หญิง เดินหน้าห้าง", ["เดิน"]),
    ("ผู้หญิง ใส่สีดำ หมุนตัวให้เห็นหลัง ถือตัวสีขาวโชว์ด้วย", ["หมุนตัว"]), ("กำลังปวดหลัง และใช้สินค้าอยู่", ["ใช้สินค้า"]),
    ("ใช้สินค้าฉีดผมและตัว พูดว่าหอมมาก และกำลังจะออกจากบ้าน", ["ฉีด"]), ("ตัวละครผู้ชายพูดอีสาน ใช้สินค้าให้ดูตัดหญ้า เกี่ยวข้าว", ["ตัด"]),
    ("ฉากเป็นสนามวิ่ง แล้วตัวละครใส่ชุดวิ่ง", None), ("ฉากร้านขายคอม", None), ("ที่ร้านรับประกอบคอม", None), ("เห็นบันไดเลื่อน", None),
    ("hook พูดประมาณว่า วิ่งเร็วกว่านี้มีอีกไหม", None), ("ขายประมาณว่าแข็งแรง ใช้ตัดไม้ได้", None), ("ใช้ตัวละครน้องมุก", None), ("ให้ไอยูใช้ได้เลย", None)])
def test_what_he_asks_her_to_do(words, acts):
    assert orderread.read(words).get("acts") == acts


def test_the_board_draws_it():
    stand = board("น้องปุ้ยยืนในสวนสาธารณะ สวมรองเท้า", vo="ใส่วิ่งสบาย", cam="เดินตาม")
    assert "วิ่ง" in orderact.problems(["วิ่ง"], stand)[0]                    # in the voice only
    assert orderact.problems(["วิ่ง"], board("น้องปุ้ยวิ่งเหยาะๆ ในสวน")) == [] == orderact.problems(["ใช้สินค้า"], stand) == orderact.problems(None, stand)
    assert "เดิน" in orderact.problems(["เดิน"], stand)[0]                    # the camera walks, not she
    assert orderact.problems(["เจาะ", "ขัน"], board("เขาเจาะผนัง")) == [] and "ขัน" in orderact.notes(["เจาะ", "ขัน"], board("เขาเจาะผนัง"))[0]


def test_used_is_a_note_only():
    assert "USED" in orderact.notes(["ใช้สินค้า"], board("ถือซองแผ่นแปะโชว์ใกล้กล้อง"))[0]
    assert orderact.notes(["ใช้สินค้า"], board("แกะแผ่นแล้วแปะที่หลังช่วงล่าง")) == []


def intake(home, title, text, **kw):  # noqa: F811
    j = {**cj.intake_job("t-1", title, mode="presenter"), **kw}
    os.makedirs(j["workdir"], exist_ok=True)
    with open(os.path.join(j["workdir"], "board.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    db(home / "state.db", [])
    return j


def test_the_board_check_refuses_and_the_override_opens(home, monkeypatch):  # noqa: F811
    j = intake(home, "เสื้อกีฬา", board("น้องปุ้ยยืนในสวน"), order={"acts": ["วิ่ง"]})
    with pytest.raises(cj.Refused, match="no shot line draws it"):
        cj.words_board_check(j)
    monkeypatch.setenv("ORDER_ACT_OK", "1")
    cj.words_board_check(j)


# ---------------------------------------------------------------- 3. the usual size of its kind
@pytest.mark.parametrize("title,cm", [
    ("Resident Evil Requiem Anniversary Edition (PS5, R3/ASIA, ENG)", 17), ("SWITCH-2 KIRBY (GAME KEY CARD) (ENG)", 17), ("WD 1 TB SSD M.2 SATA BLUE", 8),
    ("ASROCK Mainboard B760M PG Lightning DDR5", 24.4), ("Cooler Master MWE Gold V4 1000 FM (Power Supply)", 15), ("Deli ถ่านกระดุม CR2032", 2),
    ("Le Specs Duskfall Sunglasses", 14.5), (SHOE, 26), ("SONY DualSense Wireless Controller (White)", 16),
    ("ชั้นวางแผ่นเกม PS5 18 แผ่น", None), ("GameSir X3 Pro จอยเกมมือถือ", None), ("SSD M.2 enclosure USB-C", None), ("MSI GeForce RTX 5070 Ti", None),
    ("Nintendo Switch 2 เครื่อง Console Zelda Edition", None), ("รองเท้าเด็กหัดเดิน", None), ("เคสสำหรับ iPhone Duo", None), ("ชั้นวางรองเท้า", None),
    ("Computer Set AMD Ryzen 5 DDR5 16GB", None)])
def test_a_kind_with_a_standard_size(title, cm):
    assert (typicalsize.of(title) or {}).get("cm") == cm


def test_a_usual_size_warns_and_never_fails(monkeypatch):
    monkeypatch.delenv("CLIPJOB_NO_SCALE", raising=False)
    monkeypatch.setattr(cj, "order_title", lambda j: j.get("product"))
    seen = []

    def run(cmd, **k):
        seen.append(cmd)
        return types.SimpleNamespace(stdout=json.dumps({"ok": False, "ratio": 2.3, "est_cm": 40, "note": "สินค้าใหญ่กว่าของจริง ~2.3 เท่า"}))
    monkeypatch.setattr(cj.subprocess, "run", run)
    j = {"job": "t", "product": "Resident Evil (PS5, R3/ASIA, ENG)", "mode": "presenter", "refs": ["r.jpg"], "shots": [], "events": []}
    rs = cj.set_real_size(j, None, unknown="no size in the listing")
    assert rs["max_cm"] is None and rs["typical"]["cm"] == 17                   # nothing that refuses reads it
    g = cj.scale_gate(j, "/x.mp4")
    assert g["ok"] and g["warn"] and "ขนาดทั่วไป" in g["note"] and seen[0][seen[0].index("--real-cm") + 1] == "17.0"
    j["product"] = SHOE
    cj.set_real_size(j, None, unknown="none")
    assert cj.scale_gate(j, "/x.mp4")["ok"] is False and "--real-cm" not in seen[1]        # a shoe by the lens: not measured against her face
    j["real_size"] = {"text": "30 cm", "max_cm": 30.0}
    assert cj.scale_gate(j, "/x.mp4")["ok"] is False and "30.0" in seen[2]


# ---------------------------------------------------------------- 4. the look before his ✅
def looked(verdict="wrong"):
    return {"job": "t", "shots": [{"k": 1, "state": "submitted", "idcheck": {"look": {"verdict": verdict, "differences": ["เก้าอี้มี 3 ขา", "สีเข้มกว่า"]}}}]}


def test_match_is_refused_on_a_file_the_look_calls_wrong(monkeypatch):
    match, drift = cj.parse_identity("match"), cj.parse_identity("drift:เก้าอี้มี 3 ขา")
    with pytest.raises(cj.Refused, match='--identity "drift:เก้าอี้มี 3 ขา / สีเข้มกว่า"'):
        cj.look_match_gate(looked(), 1, match)
    for j, i in ((looked(), drift), (looked("minor"), match), (looked("same"), match), (looked(), None), ({"job": "t", "shots": [{"k": 1}]}, match)):
        assert cj.look_match_gate(j, 1, i) is None
    monkeypatch.setenv("LOOK_OK", "1")
    assert cj.look_match_gate(looked(), 1, match) is None


def test_fix_is_not_told_to_gen_again_for_the_look_alone(monkeypatch):
    sent = []
    monkeypatch.setattr(cj, "run", lambda cmd: (0, "", ""))
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append(p["text"]))
    look = cj.look_note({"verdict": "wrong", "differences": ["a"]})
    j = test_clipjob.job(shots=1)
    for extra, words in (({}, "รับได้ = ผ่าน"), ({"cta": {"ok": False, "note": "x"}}, "แนะนำ gen ใหม่")):
        cj.shot(j, 1).update(state="in_review", file="/s.mp4", gates={"probe": {"ok": True}, "identity": cj.parse_identity("drift:a"), "look": look, **extra})
        cj.send_review(j, 1)
        assert words in sent[-1]
    assert "แนะนำ gen ใหม่" not in sent[0]


# ---------------------------------------------------------------- 5. a sentence Flow dropped
def rep(**p):
    return {"scenes": [{"phrases": [{"text": "หนึ่งทรงรี", "status": "matched"}, {"text": "สามของแท้ประกันครบ", "status": "SKIPPED", "free": "SKIPPED", **p}]}]}


def test_a_lost_sentence_goes_to_fix():
    j = {"mode": "presenter"}
    lost = cj.lost_lines(j, rep())
    assert len(lost) == 1 and "สามของแท้ประกันครบ" in lost[0] and cj.open_flags(lost, []) == lost
    assert cj.open_flags(lost, cj.parse_acks(["สามของแท้ประกันครบ=ฟิก: ส่งแบบนี้ได้"])) == []
    assert cj.lost_lines(j, rep(free="matched")) == cj.lost_lines(j, rep(text="สอง")) == cj.lost_lines({"mode": "gameplay"}, rep()) == cj.lost_lines(j, {}) == []
    assert cj.lost_lines(j, rep(status="fallback")) == []


# ---------------------------------------------------------------- 6. «ต่อ» is no verdict on a board
@pytest.mark.parametrize("t,bare", [("ต่อ", True), ("ทำต่อครับ", True), ("clarify: ต่อ", True), ("ไปต่อ", True), ("ต่อเลย", False), ("ต่อได้เลย", False), ("ผ่าน", False),
                                    ("ผ่าน ต่อ", False), ("Ok", False), ("ผ่านผมกดเอง", False)])
def test_bare_go_on(t, bare):
    assert turngate.bare_go_on(t) is bare


@pytest.mark.parametrize("said,go", [(["ต่อ"], False), (["ผ่าน", "ต่อ"], True), (["ต่อเลย"], True), (["ต่อ", "ผ่านผมกดเอง"], True)])
def test_the_board_waits_for_his_verdict(home, said, go):  # noqa: F811
    t = time.time() - 3600
    j = cj.intake_job("tixx-1", "Tixx Desk Fan 35W", mode="hands")
    j.update(board={"sent": cj.iso(t), "hook_id": "gadget-10"}, photo={"file": "ref1.jpg"})
    cj.save(j)
    db(home / "state.db", [(t + 60 * i, "user", x, None) for i, x in enumerate(said, 1)])
    step = turngate.intake_step(j, [(t + 60 * i, x) for i, x in enumerate(said, 1)][::-1], cj._epoch)
    if go:
        assert "ต่อ" != cj.board_gate(j, "hands")["answer"] and "`clipjob.py new" in step[1]
    else:
        assert "no go for it" in step[1]
        with pytest.raises(cj.Refused, match="not that this board is right"):
            cj.board_gate(j, "hands")


# ---------------------------------------------------------------- 7. the cover's own frame
def test_the_cover_uses_the_clips_own_frame(tmp_path, monkeypatch):
    raw = tmp_path / "shot1_a1.mp4"
    j = {**test_clipjob.job(shots=1), "workdir": str(tmp_path)}
    cj.shot(j, 1)["attempts"].append({"file_in": str(raw)})
    assert cj.hero_problem(j, "c.jpg", "file:ref1.jpg") is None                # the shot is gone (an old job): nothing to take a frame from
    raw.write_bytes(b"x")
    why = cj.hero_problem(j, "c.jpg", "file:ref1.jpg")
    assert "hero_pick.py" in why and str(raw) in why and "HERO_OK" in why
    assert cj.hero_problem(j, "c.jpg", str(raw)) is None
    monkeypatch.setenv("HERO_OK", "1")
    assert cj.hero_problem(j, "c.jpg", "file:ref1.jpg") is None and cj.hero_problem(j, "c.jpg", "file:out.jpg")     # only the listing picture is let in


# ---------------------------------------------------------------- 8. the count on her fingers
def heard(text):
    """What post_presenter.asr hands over: numbers in words, no tone marks, 0.1 s a letter."""
    s = "".join(c for c in thainum.digits_to_thai(text) if c not in "่้๊๋ ")
    return [(c, i / 10, (i + 1) / 10) for i, c in enumerate(s)]


@pytest.mark.parametrize("line", ["สามเหตุผล หนึ่ง พื้นรูระบายอากาศเย็นสบาย สอง น้ำหนักเบาเดินไม่ล้า สาม ใส่ได้ทุกวัน มีสีดำ",
                                  "3 เหตุผล 1 พื้นรูระบายอากาศเย็นสบาย 2 น้ำหนักเบาเดินไม่ล้า 3 ใส่ได้ทุกวัน มีสีดำ"])
def test_pills_land_on_the_words_as_they_are_heard(line):
    pills = [{"text": f"{n}-X", "start": s, "end": s + 1.8} for n, s in ((1, .2), (2, 3.6), (3, 7.6))]
    out, notes = countcue.snap(pills, heard(line), 12.0)
    text = "".join(c for c, _, _ in heard(line))
    for p, w in zip(out, ("หนึง", "สอง", "สาม")):
        at = text.index(w, 9) / 10
        assert abs(p["start"] - (at - countcue.LEAD)) < 0.02, notes
    assert len(countcue.count_times(heard(line), 3)) == 3                      # «สีดำ» is not the fourth


def test_the_whole_count_in_one_row_is_refused():
    s = {"shots": [{"vo": "หนึ่ง เบา สอง นุ่ม สาม ทน", "actions": ["(0-8 วิ) she smiles"], "hands": ["left = at side; right = raised, fingers counting 1-2-3"]}]}
    why = countcue.spec_problems(s, [8])
    assert len(why) == 1 and "one action" in why[0] and "three fingers" in why[0]
    s["shots"][0].update(hands=["right = holds up one finger"], actions=[
        "(0.5-2.5 วิ) he holds up one finger as he says the first reason", "(2.6-5.2 วิ) he holds up two fingers as he says the second reason"])
    assert not [w for w in countcue.spec_problems(s, [8]) if "names no moment" in w or "one action:" in w]       # a man counts too


# ---------------------------------------------------------------- 9. letters that touch, words that claim too much
def test_a_sub_keeps_off_the_headline():
    rect = lambda t, size, y: (200, y, 520, y + size * 1.2)                                     # noqa: E731
    subs, rects = [[2.1, 3.5, "a"]], [[209, 434, 429, 542]]
    face = [(0.0, 9.0, (200, 160, 400, 361))]
    entry, _ = ag.place_headline("x", 0.6, 3.2, face, [], subs, rect, sub_rects=rects)
    assert entry["y"] >= 542 + ag.HEAD_GAP or entry["y"] + entry["size"] * 1.2 <= 434 - ag.HEAD_GAP
    wall = [(0.0, 9.0, (0, 602, 720, 1280))]                                                     # no room for the gap: it may touch, it is not left out
    entry, _ = ag.place_headline("x", 0.6, 3.2, face, [], subs, rect, products=wall, sub_rects=rects)
    assert entry and entry["y"] >= 542


def test_a_loose_pump_is_not_built_in():
    said = ["มีที่วางเท้ากับปั๊มไฟฟ้าในตัว พับเก็บง่าย"]
    assert "ปั๊มไฟฟ้าในตัว" in claimrule.inbuilt_problems(SOFA, said)[0]
    for title, words in ((SOFA, ["แถมปั๊มไฟฟ้า"]), (SOFA + " ปั๊มในตัว", said), ("พาวเวอร์แบงค์ พร้อมไฟ LED", ["ไฟในตัว"]), ("พัดลม พร้อมแบตเตอรี่ 4000mAh", ["แบตในตัว"]),
                         ("โซฟา", said), (SOFA, ["มีปั๊มครบจบในตัวเดียว"])):
        assert claimrule.inbuilt_problems(title, words) == []
    assert claimrule.inbuilt_problems("สว่านไร้สาย พร้อมแบต 2 ก้อน", ["แบตอึดในตัว"])


def test_a_width_is_not_measured_by_another_parts_length():
    body = "A black double-cutaway body with rounded horns joined to a long thin neck."
    assert shaperead.no_cross(body + " The body is about twice as wide as the neck is long.") == body
    ok = body + " The body is about twice as long as it is wide. The neck is as long as the body."
    assert shaperead.no_cross(ok) == ok and shaperead.no_cross("") == ""


# ---------------------------------------------------------------- 10. a read per take
def test_every_take_has_its_read():
    j = test_clipjob.job(shots=2, mode="presenter", prod="auto")
    a = cj.shot(j, 1)["attempts"]
    a.append({"via": "auto"})
    assert cj.vision_budget(j) == 7
    a[0]["ready_at"] = "2026-12-27T10:00:00"                                    # a 🤖 take in Flow: dr-walker had four, no file_in on any
    a += [{"via": "auto", "ready_at": "x"}, {"via": "auto", "file_in": "a3.mp4"}, {"via": "auto"}]
    assert cj.vision_budget(j) == 9                                            # the failed fourth has nothing to read
    cj.shot(j, 2)["attempts"].append({"via": "prompt", "file_in": "b.mp4"})
    assert cj.vision_budget(j) == 9

