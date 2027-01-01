"""Gates of the 2027-01-01 (7) build: no person in a ✋ prompt or file, no gen longer than the board, a microwave-sized machine is big."""
import importlib.util
import json
import os

import facelessrule as fr
import hervoice
import pytest
import recipe
import shotbuild
import test_clipjob

cj = test_clipjob.cj
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("opusread", os.path.join(HERE, "..", "..", "gameplay-clips", "scripts", "opusread.py"))
opusread = importlib.util.module_from_spec(_s)
_s.loader.exec_module(opusread)
UV = "ตู้ฆ่าเชื้อ UV 32 ลิตร"
BOARD = '1. [P 6 วิ] จ่อ: ตู้วางบนโต๊ะ — พากย์: "ล้างขวดนมทีไร ไม่แห้งทุกที"\n2. [P 4 วิ] ตัดฉับ — พากย์: "เก็บได้ยี่สิบสี่ชั่วโมง"\n📊 สรุป: 2 ช็อต · รวม 10 วิ\n'


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "state.db"))
    monkeypatch.setattr(cj, "notify", lambda *a, **k: None)
    os.makedirs(tmp_path / "jobs")
    return tmp_path


# ---------------------------------------------------------------- 1. a person in a ✋ prompt
@pytest.mark.parametrize("text", [
    "she looks at the camera and speaks the opening line", "She presses the button and smiles warmly at the camera", "the woman turns to the camera",
    "Her face is lit by the window", "the presenter holds the box", "she looks straight into the lens", "He says the hook", "มือถือกล่องแล้วยิ้มให้กล้อง", "เธอมองกล้อง",
    "speaking to the camera while the lid closes"])
def test_words_that_draw_a_person(text):
    assert fr.hits(text)


@pytest.mark.parametrize("text", [
    "she turns it slightly toward the camera", "the cabinet turns toward the camera", "both hands turn the front to the camera", "No face, no head, no body in frame",
    "her face never appears", "a close view of her hands, her face and hair out of frame", "the label says UV-C", "her right index finger presses the button",
    "her hair dryer stands on the shelf", "the product looks solid on the table", "a Thai woman's hands lift the lid", "the speaker sits on the desk",
    "ไม่เห็นใบหน้า", "without showing her face or head", "the front facing the camera"])
def test_hands_and_products_pass(text):
    assert fr.hits(text) == []


def spec(*acts, **kw):
    return {"pitch": "p", "set": "a kitchen counter with bottles, plates and a plant", "size": "palm-sized", "product": ["a box"],
            "shots": [{"actions": list(acts), "hands": ["left = none; right = none; products = the box on the counter"] * len(acts)}], **kw}


def test_the_spec_is_refused_in_hands_mode_only():
    bad = spec("(0-3s) Her hand closes the lid; she looks at the camera and speaks the opening line")
    why = [p for p in shotbuild.spec_problems(bad, "hands", 1) if "never a person" in p]
    assert len(why) == 1 and "shot 1 action 1" in why[0] and "looks at the camera" in why[0]
    assert not [p for p in shotbuild.spec_problems({**bad, "presenter": "a woman"}, "presenter", 1) if "never a person" in p]
    assert not [p for p in shotbuild.spec_problems(spec("Her hand closes the lid"), "hands", 1) if "never a person" in p]
    assert "`presenter` is filled in" in fr.spec_problems(spec("Her hand closes the lid", presenter="young Thai woman"))[0]


def test_a_hand_edited_shot_file_is_read_too_and_the_fixed_blocks_are_not(home):
    j = {"job": "x", "mode": "hands", "workdir": str(home)}
    f = home / "shot1.txt"
    f.write_text("1. Her hand closes the lid\n\nNobody speaks the line. Her face: none\n- จบด้วยยิ้ม\n", encoding="utf-8")
    cj.faceless_check(j, 1)
    f.write_text("1. (0-3s) Her hand closes the lid and she smiles at the camera\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="never a person"):
        cj.faceless_check(j, 1)
    cj.faceless_check({**j, "mode": "presenter"}, 1)


# ---------------------------------------------------------------- 2. no longer than the board
def opened(home, monkeypatch, *extra, board=BOARD, answer="ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈10 เครดิต)", shots=2):
    wd = home / "w"
    wd.mkdir(exist_ok=True)
    assert cj.main(["intake", "uv", "--product", UV, "--workdir", str(wd)]) == 0
    (wd / "board.txt").write_text(board, encoding="utf-8")
    monkeypatch.setattr(cj, "board_gate", lambda old, mode: {"sent": "x", "hook_id": "h", "answer_at": "2027-01-01T17:00:00+07:00", "answer": answer})
    ref = home / "ref1.jpg"
    ref.write_bytes(b"r")
    return cj.main(["new", "uv", "--mode", "hands", "--product", UV, "--shots", str(shots), "--ref", str(ref), "--workdir", str(wd), *extra])


def test_new_takes_the_length_from_the_board(home, monkeypatch, capsys):
    assert opened(home, monkeypatch) == 0
    assert [s["seconds"] for s in cj.load("uv")["shots"]] == [6, 4]


def test_ten_seconds_each_is_refused(home, monkeypatch, capsys):
    """hanse-uv-10: `new --shots 2 --seconds 10` on a 6+4 board."""
    assert opened(home, monkeypatch, "--seconds", "10") == 1
    out = capsys.readouterr()
    assert "10+10 = 20 s" in out.out + out.err and "6+4 s" in out.out + out.err
    assert cj.load("uv")["stage"] == "intake"


@pytest.mark.parametrize("board,secs,shots", [(BOARD, "6,4", 2), ("1. [H 8–10 วิ] ถือโชว์\n", "10", 1), ("1. [H 8–10 วิ] ถือโชว์\n", "8", 1)])
def test_the_boards_own_length_passes(home, monkeypatch, board, secs, shots, capsys):
    assert opened(home, monkeypatch, "--seconds", secs, board=board, shots=shots) == 0
    j = cj.load("uv")
    assert [s["seconds"] for s in j["shots"]] == [int(x) for x in secs.split(",")] and cj.shot_model(j["shots"][0]) == "omni360"


def test_a_board_without_lengths_says_nothing(home, monkeypatch, capsys):
    assert opened(home, monkeypatch, "--seconds", "10", "--model", "omni360", board="no shot lines\n", shots=1) == 0


def test_a_lite_answer_keeps_its_eight_seconds(home, monkeypatch, capsys):
    assert opened(home, monkeypatch, "--seconds", "8", answer="clarify: ✏️ ผ่าน 🤖 ใช้ Lite") == 0
    assert [s["seconds"] for s in cj.load("uv")["shots"]] == [8, 8]


def job(home, secs, model="omni360", board=BOARD, **kw):
    (home / "board.txt").write_text(board, encoding="utf-8")
    return {**cj.intake_job("uv", UV, mode="hands", workdir=str(home)), "stage": None, "production": "prompt", "refs": ["r.jpg"],
            "shots": cj.fresh_shots(secs, model), **kw}


def test_pack_and_reserve_refuse_a_shot_over_its_board_line(home, monkeypatch):
    j = job(home, [10, 10])
    with pytest.raises(cj.Refused, match="shot 1 is set to 10 s, its line on the board says 6 s.*reshape uv --shots 2 --seconds 6,4"):
        cj.shot_length_check(j, 1)
    for s in job(home, [6, 4])["shots"]:
        cj.shot_length_check(job(home, [6, 4]), s["k"])
    cj.shot_length_check(job(home, [8, 8], "lite"), 2)                       # Lite has one length
    for name in ("cta_order_check", "name_check", "look_check", "cast_check", "spec_check", "shade_check", "vo_rate_check", "hands_check", "lite_action_check",
                 "plate_check", "squat_model_check", "letter_wall_check", "minors_check"):
        monkeypatch.setattr(cj, name, lambda *a: None)
    for k in (1, 2):
        (home / f"shot{k}.txt").write_text("1. Her hand closes the lid\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="on the board says 6 s"):
        cj.cmd_pack(j, None, True)
    with pytest.raises(cj.Refused, match="on the board says 6 s"):
        cj.reserve({**j, "production": "auto"}, 1, None, 1000)


def test_a_long_file_of_shot_one_does_not_hold_shot_two(home):
    j = job(home, [10, 4])
    j["shots"][0].update(state="approved", attempts=[{"via": "prompt"}])
    cj.shot_length_check(j, 2)


def test_his_own_words_open_a_longer_shot(home, monkeypatch):
    j = job(home, [10, 10])
    j["board"] = {"sent": "2027-01-01T17:00:00+07:00"}
    said = ["ผ่านค่ะ"]
    monkeypatch.setattr(cj, "job_words", lambda j, since, rows=None: [(since + 9, t) for t in said])
    with pytest.raises(cj.Refused):
        cj.shot_length_check(j, 1)
    said.append("เอาเป็น 20 วินาทีเลย")
    cj.shot_length_check(j, 1)


def test_a_board_edited_after_his_tap_opens_nothing(home, monkeypatch, capsys):
    """The stamp keeps the lengths: 6+4 passed, then board.txt says 10+10."""
    longer = BOARD.replace("6 วิ]", "10 วิ]").replace("4 วิ]", "10 วิ]")
    j = job(home, [10, 10])
    j["board"] = {"sent": "2027-01-01T17:00:00+07:00", "ranges": [[6, 6], [4, 4]]}
    (home / "board.txt").write_text(longer, encoding="utf-8")
    assert cj.board_seconds(j) == [10, 10]
    for k in (1, 2):
        with pytest.raises(cj.Refused, match="An edit of board.txt"):
            cj.shot_length_check(j, k)
    with pytest.raises(cj.Refused, match=r"6\+4 s"):
        cj.new_length_check(j, "10", 2, "omni360")
    monkeypatch.setattr(cj, "typed_seconds", lambda j: {20})
    cj.new_length_check(j, "10", 2, "omni360")
    cj.shot_length_check(j, 1)


def test_the_stamp_keeps_the_lengths_and_new_opens_on_them(home, monkeypatch, capsys):
    wd = home / "w"
    wd.mkdir()
    assert cj.main(["intake", "uv", "--product", UV, "--workdir", str(wd)]) == 0
    (wd / "board.txt").write_text(BOARD, encoding="utf-8")
    for name in [n for n in dir(cj) if n.endswith("_board_check") or n in ("board_hands_check", "board_numbers_check")]:
        monkeypatch.setattr(cj, name, lambda *a, **k: None)
    monkeypatch.setattr(cj, "model_advice", lambda j: {})
    assert cj.main(["board", "uv", "--mode", "product", "--hook-id", "gadget-2"]) == 0
    assert cj.load("uv")["board"]["ranges"] == [[6, 6], [4, 4]]
    (wd / "board.txt").write_text(BOARD.replace("6 วิ]", "10 วิ]"), encoding="utf-8")
    monkeypatch.setattr(cj, "board_gate", lambda old, mode: {**old["board"], "answer": "ผ่าน", "answer_at": cj.iso()})
    ref = home / "ref1.jpg"
    ref.write_bytes(b"r")
    assert cj.main(["new", "uv", "--mode", "product", "--product", UV, "--shots", "2", "--ref", str(ref), "--workdir", str(wd)]) == 0
    j = cj.load("uv")
    assert [s["seconds"] for s in j["shots"]] == [6, 4] and j["board"]["ranges"] == [[6, 6], [4, 4]]


def test_an_eight_second_board_keeps_the_default_model(home, monkeypatch, capsys):
    board = "1. [P 8 วิ] ถือโชว์\n"
    assert opened(home, monkeypatch, board=board, answer="ผ่าน", shots=1) == 0
    want = cj.load("uv")["shots"][0]
    os.remove(os.path.join(cj.DIR, "uv.json"))
    assert opened(home, monkeypatch, "--seconds", "8", board=board, answer="ผ่าน", shots=1) == 0
    assert cj.load("uv")["shots"][0] == want


def test_a_reshaped_or_dropped_plan(home):
    cj.shot_length_check(job(home, [10]), 1)                                 # 6+4 as one scene
    with pytest.raises(cj.Refused, match="3 shots are 18 s, the board says 10 s"):
        cj.shot_length_check(job(home, [6, 6, 6]), 3)
    j = job(home, [6])
    cj.shot_length_check({**j, "dropped": [{"k": 2, "seconds": 4, "attempts": []}]}, 1)


# ---------------------------------------------------------------- 3. a face in the returned file
def returned(home, monkeypatch, count, mode="hands", production="prompt"):
    raw = home / "shot1_a1.mp4"
    raw.write_bytes(b"v")
    j = job(home, [6, 4], mode=mode, production=production)
    j["shots"][0].update(state="submitted", attempts=[{"via": "prompt", "tries": 1}])
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append((m, p)) or {"message_id": 1})
    monkeypatch.setattr(cj, "run", lambda cmd: pytest.fail("his own file is not sent back to him"))
    monkeypatch.setattr(cj, "auto_gates", lambda j, k, raw: ({"probe": {"ok": True}}, raw))
    monkeypatch.setattr(cj, "prod_check", lambda *a: {"verdict": "ok"})
    monkeypatch.setattr(cj, "look_at", lambda *a: None)
    monkeypatch.setattr(cj, "hand_count", lambda *a: count)
    monkeypatch.setattr(hervoice, "ask", lambda f: {})
    monkeypatch.setattr(cj, "ad_card_gate", lambda *a: None)
    cj.save(j)
    return j, str(raw), sent


FACE = {"tiles": 12, "over": [], "faces": [3.0, 3.5, 5.0]}


def test_a_face_in_his_file_waits_for_his_tap(home, monkeypatch):
    j, raw, sent = returned(home, monkeypatch, FACE)
    res = cj.cmd_ready(j, 1, raw, None, False)
    s = j["shots"][0]
    assert not res["pass"] and "auto_approved" not in res and s["state"] == "in_review" and s["review_sent"]
    (method, msg), = sent
    assert method == "sendMessage" and "เห็นหน้าคน วินาทีที่ 3-4, 5-5.5" in msg["text"] and "ผ่านทุกข้อ" not in msg["text"]
    assert [b["text"] for b in msg["reply_markup"]["keyboard"][0]] == ["✅ ผ่าน ช็อต 1 · uv", "🔁 gen ใหม่ ช็อต 1 · uv"]
    assert cj.load("uv")["shots"][0]["state"] == "in_review"                 # kept even if the send had failed


def test_his_tap_settles_it_either_way(home, monkeypatch, capsys):
    j, raw, _ = returned(home, monkeypatch, FACE)
    cj.cmd_ready(j, 1, raw, None, False)
    cj.save(j)
    assert cj.main(["decide", "--text", "✅ ผ่าน ช็อต 1 · uv"]) == 0 and cj.load("uv")["shots"][0]["state"] == "approved"
    cj.save(j)
    assert cj.main(["decide", "--text", "🔁 gen ใหม่ ช็อต 1 · uv"]) == 0 and cj.load("uv")["shots"][0]["state"] == "regen_approved"
    assert "pack uv --shot 1" in capsys.readouterr().out


def test_a_new_file_instead_of_a_tap_replaces_it(home, monkeypatch):
    j, raw, _ = returned(home, monkeypatch, FACE)
    cj.cmd_ready(j, 1, raw, None, False)
    monkeypatch.setattr(cj, "take_file", lambda src, dst: (None, 0))
    monkeypatch.setattr(cj, "rendered_model", lambda *a: None)
    new = home / "new.mp4"
    new.write_bytes(b"n")
    cj.ingest(j, 1, str(new))
    assert j["shots"][0]["state"] == "submitted" and len(j["shots"][0]["attempts"]) == 2
    j["shots"][0].update(state="in_review", attempts=[{"via": "auto"}])      # IU's own render still waits for the tap
    with pytest.raises(cj.Refused, match="in review"):
        cj.ingest(j, 1, str(new))


@pytest.mark.parametrize("count,mode", [({"tiles": 12, "over": [], "faces": []}, "hands"), ({"tiles": 12, "over": []}, "hands"), ({"error": "off"}, "hands"), (None, "hands"),
                                        (FACE, "presenter")])
def test_no_face_or_no_answer_is_approved_at_once(home, monkeypatch, count, mode):
    j, raw, sent = returned(home, monkeypatch, count, mode)
    res = cj.cmd_ready(j, 1, raw, None, False)
    assert res["auto_approved"] and j["shots"][0]["state"] == "approved" and "person" not in res["gates"] and sent == []


def test_a_robot_shot_with_a_face_fails_its_gate(home, monkeypatch):
    j, raw, sent = returned(home, monkeypatch, None, production="auto")
    monkeypatch.setattr(cj, "run", lambda cmd: (0, "", ""))
    j["shots"][0]["attempts"] = [{"via": "auto"}]
    j["shots"][0].update(scan={"sig": cj.file_sig(raw)}, idcheck={"sig": cj.file_sig(raw), "hands": FACE})
    res = cj.cmd_ready(j, 1, raw, "pass", False, identity_arg="match")
    assert not res["pass"] and res["gates"]["person"]["ok"] is False and "❌ person" in sent[0][1]["text"]


def test_opus_names_the_tiles_with_a_face():
    ans = {"a": [{"n": 1, "hands": ["x"], "count": 1, "face": False}, {"n": 2, "count": 3, "extra": "ขวา", "face": True}], "b": [{"n": 1, "count": 2, "face": True},
                                                                                                                             {"n": 2, "count": 2, "face": "no"}]}
    assert opusread.hands(["a", "b"], lambda s, q: {"tiles": ans[s]}) == {"tiles": 4, "over": [{"s": 0.5, "hands": 3, "where": "ขวา"}], "faces": [0.5, 5.0]}


# ---------------------------------------------------------------- 4. as big as a microwave
@pytest.mark.parametrize("size,big", [
    ("about as wide as a microwave oven, sitting low on the counter", True), ("microwave-sized", True), ("slightly wider than a toaster oven", True), ("as big as a microwave", True),
    ("half as wide as a microwave", False), ("smaller than a microwave oven", False), ("a bowl that fits in a microwave", False), ("palm-sized", False)])
def test_a_machine_as_big_as_a_microwave_is_not_tilted(size, big):
    assert recipe.is_big({"size": size}) is big


def test_the_big_rule_reaches_the_spec():
    shots = [{"actions": ["a", "b"], "hands": ["left = holds the lid; right = holds a bottle", "left = holds the lid; right = rests on the counter"]},
             {"actions": ["both hands already hold the base steady"], "hands": ["left = holds the side; right = points at the button"]}]
    probs = recipe.standing_spec_problems({"set": "a kitchen counter with bottles and plates", "size": "about as wide as a microwave oven", "shots": shots})
    assert any("a big product" in p for p in probs)
