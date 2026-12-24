"""shaperead.py + its four places in clipjob (photo, board --check, shots, idcheck), the particle / refused-face / cloth gates.
No network: the model is a fake. Wordings are the real ones of the 2026-12-20 replay (28 jobs)."""
import json
import subprocess

import pytest
import shaperead as sr
import toolshape
from test_clipjob import cj, roster  # noqa: F401

ATMOS = ["A long, flat black slab with three identical round, gold-bladed fans, joined by a thick black tube to a small, thick, black "
         "octagonal block with a gold rim, about one-third the slab's length."] * 2


def row(part, kind, a, b):
    return {"part": part, "kind": kind, "a": a, "b": b}


@pytest.mark.parametrize("r,hit", [
    (row("pump block", "form", "octagonal block", "round pump block"), True),
    (row("fans", "colour", "gold-bladed fans", "black fans"), True),
    (row("grip", "form", "turquoise pistol grip", "teal thick block rounded corners"), True),          # nailgun-1 12-19
    (row("front section", "form", "smooth turquoise cylinder", "teal thick block rounded corners"), True),
    (row("body form", "form", "thick block with feet", "flat rectangular body"), True),
    (row("tubes", "number", "two identical tubes", "exactly one tube"), True),
    (row("block", "form", "black block", "black box"), False),
    (row("front face", "form", "hexagonal mesh front face", "flat slab with hexagonal cut-outs"), False),
    (row("slab", "colour", "grey slab", "silver slab"), False),
    (row("feet", "number", "four small round feet", "no feet mentioned"), False),
    (row("rear fan", "number", "white rear fan", "not mentioned"), False),
    (row("button", "form", "square button", "round button"), False),          # a 40 px rounded square, read both ways
    (row("handle", "form", "yellow rectangular handle", "yellow U-shaped handle"), False),
    (row("grip", "form", "turquoise pistol grip", "trigger grip at rear"), False), ({}, False)])
def test_what_counts_as_a_contradiction(r, hit):
    assert sr.contradicts(r) is hit


class Fake:
    """Answers by the request: outlines, the text comparison, the P/Q question on the reference or the shot."""
    def __init__(self, differs, truth):
        self.differs, self.truth, self.n = differs, truth, 0

    def __call__(self, img, text):
        self.n += 1
        if text.startswith("Two people"):
            return json.dumps({"differs": self.differs})
        if text.startswith("The picture shows ONE"):
            flipped = f"P) {self.differs[0]['b']}" in text
            side = self.truth[img]
            return json.dumps({"1": {"a": "Q" if flipped else "P", "b": "P" if flipped else "Q"}.get(side, "X")})
        return "a round black pump block" if text == sr.ASK_SHOT else '{"en": "a black octagonal  block", "th": "บล็อกแปดเหลี่ยมสีดำ"}'


PUMP = [row("pump block", "form", "octagonal block", "round pump block")]


def test_the_pictures_decide_not_the_comparison():
    assert sr.check_spec("ref", ATMOS, "a round pump block", Fake(PUMP, {"ref": "a"}))["rows"] == PUMP
    assert sr.check_spec("ref", ATMOS, "a round pump block", Fake(PUMP, {"ref": "b"}))["rows"] == []      # the outline was the wrong one
    assert sr.check_spec("ref", ATMOS, "a round pump block", Fake(PUMP, {"ref": None}))["rows"] == []
    assert sr.check_shot("ref", "sheet", ATMOS, Fake(PUMP, {"ref": "a", "sheet": "b"}))["rows"] == PUMP
    assert sr.check_shot("ref", "sheet", ATMOS, Fake(PUMP, {"ref": "a", "sheet": "a"}))["rows"] == []
    f = Fake([], {})
    assert sr.check_spec("ref", ATMOS, "x", f)["rows"] == [] and f.n == 2                                 # nothing proposed: no picture call
    two = [row("tubes", "number", "two identical tubes", "one slab")]
    assert sr.check_shot("ref", "sheet", ATMOS, Fake(two, {"ref": "a", "sheet": "b"}))["rows"] == []       # a tile hides parts


@pytest.mark.parametrize("first,second,out", [("P", "Q", "a"), ("Q", "P", "b"), ("P", "P", None), ("A", "Q", "a"), ("X", "Q", None), ("", "", None)])
def test_both_orders_must_agree(first, second, out):
    seq = iter([first, second])
    assert sr.picks("ref", PUMP, lambda i, t: json.dumps({"1": next(seq)})) == [out]


def test_a_count_comes_from_the_prompt_outline_only():
    two = [row("units", "number", "two identical units", "one unit")]
    seq = iter([[], two]); assert sr.differ([("a", "b")] * 2, "x", ("number",), lambda i, t: json.dumps({"differs": next(seq)})) == []


REFUSED = "The request was rejected because it was considered high risk"        # yoole-se-dryer 2026-12-24, stored as `drawn`


def test_a_refusal_is_not_an_outline():
    assert not sr.is_outline(REFUSED) and not sr.is_outline("") and not sr.is_outline("I cannot help with this picture")
    assert all(sr.is_outline(t) for t in ATMOS)
    seq = iter([REFUSED, "a round black block"])
    assert sr.outline_of("sheet", lambda i, t: next(seq)) == "a round black block"         # asked once more
    f = Fake(PUMP, {"ref": "a", "sheet": "b"})
    with pytest.raises(RuntimeError, match="no outline"):
        sr.check_shot("ref", "sheet", ATMOS, lambda i, t: REFUSED if t == sr.ASK_SHOT else f(i, t))
    n = iter([REFUSED, REFUSED, *["a round black block"] * 4])                              # one of the two reads is enough
    assert sr.check_shot("ref", "sheet", ATMOS, lambda i, t: next(n) if t == sr.ASK_SHOT else f(i, t))["rows"] == PUMP
    assert "error" in sr.read_ref("ref", lambda i, t: json.dumps({"en": REFUSED, "th": "x"}))


def test_read_ref_and_retry():
    assert sr.read_ref("ref", Fake([], {})) == {"en": ["a black octagonal block"] * 2, "th": "บล็อกแปดเหลี่ยมสีดำ"}
    assert "error" in sr.read_ref("ref", lambda i, t: "sorry")
    seq = iter([sr.urllib.error.HTTPError("u", 429, "", {}, None), KeyError("choices"), "ok"])

    def flaky():
        x = next(seq)
        if isinstance(x, Exception):
            raise x
        return x
    assert sr.retry(flaky, sleep=lambda s: None) == "ok"
    with pytest.raises(TimeoutError):
        sr.within(lambda: sr.time.sleep(1), 0.01)                              # the answer that never comes
    with pytest.raises(sr.urllib.error.HTTPError):
        sr.retry(lambda: (_ for _ in ()).throw(sr.urllib.error.HTTPError("u", 401, "", {}, None)), sleep=lambda s: None)


# ---------------------------------------------------------------- clipjob
@pytest.fixture
def atmos(tmp_path, monkeypatch):
    """A 📦 job whose picture was read as ATMOS; calls[...] = what shaperead was asked."""
    (tmp_path / "ref1.jpg").write_bytes(b"pic")
    j = cj.new_job("at-1", "product", "Cooler Master MasterLiquid Atmos II", "", 1, [str(tmp_path / "ref1.jpg")], workdir=str(tmp_path),
                   model="omni360")
    j["photo"] = {"file": str(tmp_path / "ref1.jpg"), "verdict": "card"}
    j["calls"] = []
    ans = {"ref": {"en": ATMOS, "th": "แผงยาวสีดำ พัดลมทองสามตัว หัวปั๊มแปดเหลี่ยมดำ"}, "spec": {"rows": PUMP}, "shot": {"rows": PUMP, "seen": "a round cap"}}
    monkeypatch.setattr(cj, "shaperead", lambda what, ref, *a, data=None, timeout=90: (j["calls"].append(what), ans[what])[1])
    return j, ans


def spec(**k):
    return {"product": ["Product structure: a round pump block", "Stray-prop prohibition: no hands"], **k}


def test_the_outline_is_read_once_and_becomes_the_shape_line(atmos):
    j, ans = atmos; ans["spec"] = {"rows": []}; s = spec(shape="a round thing from memory")
    assert cj.spec_shape(j, s)[0] == [] and "octagonal" in s["shape"]                  # his picture, not IU's line
    cj.spec_shape(j, spec(shape="a round thing from memory"))
    assert j["calls"] == ["ref", "spec"]                                               # same picture, same words: no second call


def test_words_against_the_picture_are_refused_until_one_of_them_changes(atmos):
    j, ans = atmos
    p = cj.spec_shape(j, spec())[0]
    assert len(p) == 1 and "the picture = octagonal block, your words = round pump block" in p[0] and "--shape" in p[0]
    cj.set_shape(j, "a long black slab with three black fans, then a round black block on a tube")     # he ordered the other option
    s = spec(); assert cj.spec_shape(j, s)[0] == [] and s["shape"].startswith("a long black slab")
    with pytest.raises(cj.Refused):
        cj.set_shape(j, "a 360 mm slab with three black fans and a block")


def test_a_read_that_failed_never_refuses(atmos, tmp_path):
    j, ans = atmos; ans["spec"] = {"error": "x"}
    assert cj.spec_shape(j, spec())[0] == []
    j["photo"].pop("shape"); ans["ref"] = {"error": "x"}; s = spec()
    assert cj.spec_shape(j, s) == ([], "") and "shape" not in s
    j["photo"] = None
    assert cj.spec_shape(j, spec()) == ([], "")


def test_a_tool_keeps_its_own_shape_and_gets_the_read_when_it_has_none(atmos):
    j, ans = atmos; ans["spec"] = {"rows": []}; j["product"] = "Matikaili ประแจไฟฟ้าไร้สาย"
    s = spec(shape="front to rear: a steel pin"); cj.spec_shape(j, s)
    assert s["shape"] == "front to rear: a steel pin"
    s = spec(); cj.spec_shape(j, s)
    assert "octagonal" in s["shape"]


def test_the_read_outline_never_trips_the_graphics_gate():
    import shotbuild
    t = toolshape.prompt_words("A blue slab with a black label, a pill-shaped inset and 2 caption strips")
    assert t == "A blue slab with a black panel, a oval inset and strip strips" and shotbuild.style_word_hits(t) == []


@pytest.mark.parametrize("outline,pack", [
    ("A light blue rectangular box with a flat front. Inside are two identical blue squeeze tubes.", True),                      # senka
    ("Two identical blue squeeze tubes, each with a flat, crimped top edge", True),
    ("A short, thick cylinder. Several identical cylinders in different solid colours are stacked in a pyramid.", True),        # trashbag
    ("A red plastic case with a hinged lid contains two rows of seven dark grey metal pieces", True),                           # screw extractor
    (ATMOS[0], False), ("Two round silver mesh heads sit atop a thick black block", False),
    ("A tall grey block. Inside, there are two round fans and a rectangular box at the top.", False),
    ("A single white slab folded into three stacked layers", False)])
def test_a_picture_of_a_pack(outline, pack):
    assert toolshape.is_pack(outline) is pack


def test_a_pack_never_enters_the_prompt_by_itself(atmos, tmp_path):
    j, ans = atmos; ans["ref"] = {"en": ["Two identical blue squeeze tubes, side by side"] * 2, "th": "หลอดสองอัน"}
    ans["spec"] = {"rows": [row("tubes", "number", "two identical tubes", "one tube")]}; s = spec()
    probs, note = cj.spec_shape(j, s)
    assert probs == [] and "shape" not in s and "several pieces" in note and "--shape" in note and cj.shape_line(j["photo"]["shape"]) == ""
    ans["spec"]["rows"].append(row("cap", "colour", "blue cap", "white cap")); j.pop("shape_check")
    assert "cap: the picture = blue cap" in cj.spec_shape(j, spec())[0][0]                             # the colour still counts
    cj.set_shape(j, "a blue squeeze tube with a flat top edge and a short round cap"); s = spec(); cj.spec_shape(j, s)
    assert s["shape"].startswith("a blue squeeze tube")


def test_the_board_carries_the_outline_in_thai(atmos, tmp_path):
    j, _ = atmos; b = tmp_path / "board.txt"; b.write_text("บอร์ด", encoding="utf-8")
    res = {}; cj.photo_board_check(j, res)
    assert res["shape_line"] == "🔎 ทรงจากรูปจริง: แผงยาวสีดำ พัดลมทองสามตัว หัวปั๊มแปดเหลี่ยมดำ" and "shape_line" in res["warning"]
    b.write_text(res["shape_line"], encoding="utf-8")
    res = {}; cj.photo_board_check(j, res)
    assert res == {}


def test_a_shot_drawn_unlike_the_picture_warns_fix_and_does_not_stop(atmos):
    j, ans = atmos; cj.photo_shape(j)
    got = cj.shape_check(j, "/s.mp4")
    assert got["verdict"] == "change"
    cj.shot(j, 1)["idcheck"] = {"shape": got}
    g = cj.shape_gate(j, 1)
    assert g["warn"] and cj.gates_passed({"shape": g}) and "รูปจริง = octagonal block; ในคลิป = round pump block" in g["note"]
    ans["shot"] = {"rows": [], "seen": "x"}; cj.shot(j, 1)["idcheck"] = {"shape": cj.shape_check(j, "/s.mp4")}
    assert cj.shape_gate(j, 1) is None
    ans["shot"] = {"error": "x"}
    got = cj.shape_check(j, "/s.mp4")
    assert got["verdict"] == "unread"
    cj.shot(j, 1)["idcheck"] = {"shape": got}; g = cj.shape_gate(j, 1)
    assert g["info"] and g["ok"] and "อ่านช็อตนี้ไม่ได้" in g["note"]


def test_an_outline_written_by_hand_is_checked_too(atmos):
    """mali / knife-holder / pomelo 12-22..24: `photo --shape` switched the shot's shape check off."""
    j, _ = atmos
    with pytest.raises(cj.Refused, match="English"):
        cj.set_shape(j, "กระเป๋าถือทรงโท้ต ผ้า สีเบจ ตัวกว้าง สาย หนังแบน สีดำ")
    cj.set_shape(j, "one flat black slab with a round pump block beside it")
    assert cj.shape_check(j, "/s.mp4")["verdict"] == "change"
    j["product"] = "ผ้าห่มนวม"
    assert cj.shape_check(j, "/s.mp4") is None                                              # cloth: folds read as parts


def test_an_unread_parts_check_is_said(atmos):
    j, _ = atmos; ok = {"ok": True, "note": ""}
    cj.shot(j, 1)["idcheck"] = {"parts": {"verdict": "unread", "flags": []}}
    g = cj.parts_gate(j, 1, ok, None)
    assert g["info"] and g["ok"] and "อ่านช็อตนี้ไม่ได้" in g["note"]
    cj.shot(j, 1)["idcheck"] = {"parts": {"verdict": "ok", "flags": []}}
    assert cj.parts_gate(j, 1, ok, None) is None


def test_the_parts_check_looks_inside_the_shot(monkeypatch):
    import sys
    import types

    import partcheck as pc
    cap = types.SimpleNamespace(get=lambda k: {1: 24.0, 2: 144.0}[k])                  # a 6 s shot
    monkeypatch.setitem(sys.modules, "cv2", types.SimpleNamespace(VideoCapture=lambda v: cap, CAP_PROP_FPS=1, CAP_PROP_FRAME_COUNT=2))
    t = pc.times_in("x.mp4")
    assert len(t) == 6 and t == sorted(t) and t[-1] < 5.9


@pytest.mark.parametrize("title,soft", [
    ("ErgoLab ผ้านวมเส้นใยไผ่ออร์แกนิก", True), ("ชุดผ้าปูที่นอน 6 ฟุต", True), ("ผ้าเช็ดตัวนาโน", True), ("Cotton blanket 150x200", True),
    ("ถุงซักผ้านวม", False), ("เครื่องดูดไรฝุ่นที่นอน ผ้าห่ม", False), ("ไม้แขวนผ้าม่าน", False), ("Towel rack stainless", False),
    ("ผ้าเบรกมอเตอร์ไซค์", False), ("Yuedpao เสื้อยืดโอเวอร์ไซส์", False), (None, False),
    ("ผ้าอ้อมสาลู มัสลิน 6 ชั้น", True), ("Muslin swaddle 120x120", True), ("ผ้าอ้อมสำเร็จรูป MamyPoko", False),
    ("ผ้าอ้อมผู้ใหญ่แบบเทป", False)])                                     # review 12-22 (mali)
def test_which_titles_are_cloth(title, soft):
    assert toolshape.is_soft(title) is soft


def test_cloth_keeps_the_size_reading_and_drops_the_alarm(monkeypatch):
    j = cj.new_job("du-1", "presenter", "ErgoLab ผ้านวมเส้นใยไผ่", "", 1, ["/r.jpg"], character="น้องมุก")
    monkeypatch.delenv("CLIPJOB_NO_SCALE")
    out = '{"ok": false, "ratio": 0.4, "est_cm": 60, "note": "สินค้าเล็กกว่าของจริง ~2.5 เท่า"}'
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, out, ""))
    g = cj.scale_gate(j, "/x.mp4")
    assert g["ok"] and g["info"] and "2.5 เท่า" in g["note"]
    assert cj.scale_gate(j, "/x.mp4", fix_review=True) == g                    # 📝: the reading is said there too
    j["product"] = "พาวเวอร์แบงค์"
    assert cj.scale_gate(j, "/x.mp4")["ok"] is False
    cj.shot(j, 1)["idcheck"] = {"parts": {"verdict": "soft", "flags": ["fold: a; b"]}}
    assert cj.parts_gate(j, 1, {"ok": True, "note": ""}, None)["info"]


# ---------------------------------------------------------------- the particle
def test_particles_fit_the_speaker(roster):  # noqa: F811
    wrong = cj.said_by_the_wrong_one
    assert wrong("เคยโกนแล้วระคายผิวบ้างคะ? เครื่องนี้", "น้องคิม") == "คะ" and wrong("ดีค่ะ", "น้องคิม") == "ค่ะ"
    for fine in ("ได้คะแนนเต็ม", "ผักคะน้า", "ไม้แคะหู", "ดีครับ", "ระคายผิวบ้างไหม"):
        assert wrong(fine, "น้องคิม") == ""
    assert wrong("ดีครับ", "น้องมุก") == "ครับ" and wrong("ผมนุ่มขึ้นค่ะ", "น้องมุก") == ""          # ผม = hair
    assert wrong("ดีค่ะ", None) == "" and wrong("ดีครับ", None, "family") == "ครับ" and wrong("ดีค่ะ", "น้องคิม", "family") == ""


def test_the_board_and_the_shots_refuse_it(roster, tmp_path, monkeypatch):  # noqa: F811
    j = cj.intake_job("sh-2", "เครื่องโกนหนวด", workdir=str(tmp_path)); j["mode"] = "presenter"
    line = '🎬 Storyboard น้องคิม\n1. [P 8 วิ] ถือโชว์ — พากย์: "เคยโกนแล้วระคายผิวบ้างคะ" — มือ: ซ้าย ถือสินค้า / ขวา ว่าง\n'
    (tmp_path / "board.txt").write_text(line, encoding="utf-8")
    with pytest.raises(cj.Refused, match="shot 1: น้องคิม is a man and says คะ"):
        cj.particle_board_check(j)
    (tmp_path / "board.txt").write_text(line.replace("น้องคิม", "น้องมุก"), encoding="utf-8")
    cj.particle_board_check(j)
    (tmp_path / "board.txt").write_text(line.replace("น้องคิม", ""), encoding="utf-8")
    cj.particle_board_check(j)                                                                     # nobody named: no guess
    j["character"] = "น้องคิม"
    assert "shot 1 vo" in cj.particle_problems(j, {"shots": [{"vo": "ดีค่ะ"}]})[0]
    monkeypatch.setenv("VO_PARTICLE_OK", "1")
    assert cj.particle_problems(j, {"shots": [{"vo": "ดีค่ะ"}]}) == []


# ---------------------------------------------------------------- a face Flow refused
def test_a_refused_face_rests_and_the_next_one_is_taken(roster, tmp_path, monkeypatch, capsys):  # noqa: F811
    import os
    ch = cj.CHAR_DIR
    with open(os.path.join(ch, "male.txt"), "w", encoding="utf-8") as f:
        f.write("น้องคิม | short hair\nน้องเอิร์ธ | stubble\n")
    open(os.path.join(ch, "น้องเอิร์ธ.jpg"), "wb").write(b"x")
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "now", lambda: roster)
    j = cj.new_job("sv-1", "presenter", "เครื่องโกนหนวด", "", 1, ["/r.jpg"], character="น้องเอิร์ธ", workdir=str(tmp_path)); cj.save(j)
    assert cj.main(["face-refused", "sv-1", "--why", "prominent people card, twice, also with another start frame"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["refused"] == "น้องเอิร์ธ" and out["pick"] == "น้องคิม" and "do not ask Fix who" in out["next"]
    cj.character_check("น้องคิม", roster)                                       # `new` takes him without CLIPJOB_CHAR_OK
    assert cj.character_pool(roster, male=True)["refused"] == ["น้องเอิร์ธ"]
    late = roster + (cj.FACE_REFUSED_DAYS + 1) * 86400
    assert "refused" not in cj.character_pool(late, male=True)                # he comes back by himself


def test_a_refused_woman_leaves_the_pool_and_the_last_one_never_does(roster, monkeypatch):  # noqa: F811
    monkeypatch.setattr(cj, "now", lambda: roster); monkeypatch.setattr(cj, "POOL_MIN", 3)
    cj.face_refused({"job": "x", "character": "น้องมุก", "events": []}, "card")
    assert "น้องมุก" not in cj.character_pool(roster)["pool"]
    with pytest.raises(cj.Refused, match="Flow refused lately"):
        cj.character_check("น้องมุก", roster)
    cj.face_refused({"job": "x", "character": "น้องคิม", "events": []}, "card")             # the only man on file
    assert cj.character_pool(roster, male=True)["pool"] == ["น้องคิม"]
    with pytest.raises(cj.Refused, match="no character"):
        cj.face_refused({"job": "x", "events": []}, "card")


# ---------------------------------------------------------------- a part the shot leaves out (corsair-cx750-white 12-23)
PSU = ["A white block with a black grille on top. The front face has a matching black grille, a black rocker switch and a socket."] * 2
SWITCH = {"part": "black rocker switch", "where": "front face, beside the socket"}


def eyes(missing, has="yes", tile=("full", "no")):
    """The three questions of `gone`; `tile` = one answer, or a list with one per round."""
    rounds = iter(tile if isinstance(tile, list) else [tile] * 9)

    def ask(img, text):
        if text.startswith("Two people"):
            return json.dumps({"missing": missing, "differs": []})
        if text.startswith("The picture shows ONE product. For every line: is"):
            return json.dumps({str(n): has for n in (1, 2)})
        if text.startswith("The tiles S1"):
            face, there = next(rounds)
            return json.dumps({str(n): {"tile": "S1", "face": face, "there": there} for n in (1, 2)})
        return "a white block with a socket"
    return ask


@pytest.mark.parametrize("ask,hit", [
    (eyes([SWITCH]), True), (eyes([]), False), (eyes([SWITCH], has="no"), False),
    (eyes([SWITCH], tile=("sliver", "no")), False),                                        # cx750-hands shot 2: the face is turned away
    (eyes([SWITCH], tile=[("full", "no"), ("full", "yes"), ("full", "no")]), False),       # one "there" of three settles it
    (eyes([{"part": "black USB cable", "where": "beside it"}]), False),                    # a loose piece may be off camera
    (eyes([{"part": "short nozzle", "where": "tube end"}]), False)])
def test_a_missing_part_is_flagged_only_when_its_face_is_seen(ask, hit):
    rows = sr.check_shot("ref", "sheet", PSU, ask)["rows"]
    assert [(r["part"], r["kind"]) for r in rows] == ([("black rocker switch", "missing")] if hit else [])


def test_a_failed_missing_part_question_keeps_the_older_check():
    base = eyes([SWITCH])

    def ask(img, text):
        if text.startswith("The tiles S1"):
            raise RuntimeError("429")
        return base(img, text)
    r = sr.check_shot("ref", "sheet", PSU, ask)
    assert r["rows"] == [] and "429" in r["gone_error"]


def test_a_lit_screen_is_no_other_product():
    assert not sr.contradicts(row("front screen", "colour", "black screen", "blue screen"))


def test_fix_reads_a_missing_part_in_thai():
    j = {"shots": [{"k": 1, "idcheck": {"shape": {"flags": ["black rocker switch: the picture = has it (front face); the shot = not there"]}}}]}
    assert "รูปจริง = มี (front face); ในคลิป = หายไป" in cj.shape_gate(j, 1)["note"]
