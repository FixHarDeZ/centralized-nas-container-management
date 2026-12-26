"""Story recipes + camera moves on 🧑 / ✋ boards (recipe.py, Fix 2026-12-21)."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clipjob as cj  # noqa: E402
import recipe  # noqa: E402
import shotbuild  # noqa: E402

HEAD = "😣 ปัญหาลูกค้า: แบตหมดกลางทาง\n🎨 สูตร: เดินคุยแบบวล็อก (rc-2)\n✂️ ตัดต่อ: ซูมกระแทกตอนหยุดเดิน @5\n"


def line(cam="เดินตาม → นิ่ง", act="เดินเข้าหากล้องในห้างถือพาวเวอร์แบงค์คุย แล้วหยุดยกจุดเด่นเข้ากล้อง"):
    return (f'1. [P 8 วิ] {act} — พากย์: "…" — มือ: ซ้าย ถือพาวเวอร์แบงค์ / ขวา แกว่งตามจังหวะเดิน · สินค้า มือซ้ายจนจบ'
            + (f" — กล้อง: {cam}" if cam is not None else "") + "\n")


def test_a_recipe_board_passes():
    assert recipe.board_problems(HEAD + line(), "rc-2", "presenter") == []


def test_what_a_recipe_board_needs():
    assert "pick-recipe" in recipe.board_problems(HEAD + line(), None, "presenter")[0]
    assert any("no `🎨 สูตร" in p for p in recipe.board_problems(HEAD.replace("(rc-2)", "(rc-3)") + line(), "rc-2", "presenter"))
    assert any("✂️ ตัดต่อ" in p for p in recipe.board_problems(HEAD.replace("✂️ ตัดต่อ: ซูมกระแทกตอนหยุดเดิน @5\n", "") + line(),
                                                                 "rc-2", "presenter"))
    assert any("no `กล้อง:" in p for p in recipe.board_problems(HEAD + line(cam=None), "rc-2", "presenter"))
    assert any("circles the product" in p for p in recipe.board_problems(HEAD + line(cam="โคจรรอบสินค้า"), "rc-2", "presenter"))
    assert any("'ซูมไปมา'" in p for p in recipe.board_problems(HEAD + line(cam="ซูมไปมา"), "rc-2", "presenter"))
    assert any("every shot is" in p for p in recipe.board_problems(HEAD + line(cam="นิ่ง"), "rc-2", "presenter"))
    seated = line(act="นั่งที่โต๊ะถือจอยโชว์ปุ่ม แล้วยกเข้ากล้อง")                 # review 12-22 (nacon)
    assert any("no shot where she walks" in p for p in recipe.board_problems(HEAD + seated, "rc-2", "presenter"))
    assert any("not a hands recipe" in p for p in recipe.board_problems(HEAD + line(), "rc-2", "hands"))
    assert any("last 3 boards" in p for p in recipe.board_problems(HEAD + line(), "rc-2", "presenter", recent=("rc-2",)))


def test_the_classic_shape_is_only_the_classic_recipe():
    cliche = line(act="ถือพาวเวอร์แบงค์ไว้ในมือตั้งแต่ต้นคลิป ทำหน้าลังเลถามคนดู → หันจุดเด่นเข้ากล้อง → ยิ้ม")
    assert any("classic" in p for p in recipe.board_problems(HEAD + cliche, "rc-2", "presenter"))
    classic = HEAD.replace("เดินคุยแบบวล็อก (rc-2)", "ลังเล → โชว์ → ยิ้ม (คลาสสิก) (rc-0)")
    assert recipe.board_problems(classic + cliche, "rc-0", "presenter") == []


def test_a_hands_board_has_no_face_moves():
    h = HEAD.replace("เดินคุยแบบวล็อก (rc-2)", "POV มือ ใช้งานจริง (rc-7)")
    assert recipe.board_problems(h + line(cam="มุมสูง → ดันเข้า"), "rc-7", "hands") == []
    assert any("no face" in p for p in recipe.board_problems(h + line(cam="เดินตาม → ดันเข้า"), "rc-7", "hands"))


def test_the_picker_rotates_least_recently_used_and_skips_the_last_three():
    pres = [r for r in recipe.RECIPES if recipe.pickable(r, "presenter")]
    assert recipe.pick("presenter", [])[0] == "rc-1"                       # never used: lowest id first, never rc-0
    assert "rc-0" not in pres
    uses = [(f"2026-12-21T0{i}:00", r) for i, r in enumerate(["rc-0", "rc-1", "rc-2", "rc-3"])]
    got, recent = recipe.pick("presenter", uses)
    assert recent == ["rc-3", "rc-2", "rc-1"] and got == "rc-4"
    every = [(f"2026-12-2{i}T00:00", r) for i, r in enumerate(pres)]
    assert recipe.pick("presenter", every)[0] == pres[0]                    # all used: the oldest


def test_hands_always_gets_the_standing_recipe():
    uses = [(f"2026-12-23T0{i}:00", "rc-8") for i in range(4)]
    assert recipe.pick("hands", uses) == ("rc-8", []) and recipe.pick("presenter", uses)[0] == "rc-1"
    h = HEAD.replace("เดินคุยแบบวล็อก (rc-2)", "จ่อ ถอย ดัน แล้วตัดฉับ (rc-8)")
    one = line(cam="ถอยเร็ว → ดันเร็ว")
    assert recipe.board_problems(h + one + line(cam="ดันเร็ว").replace("1. [", "2. ["), "rc-8", "hands") == []
    assert any("needs 2 shots" in p for p in recipe.board_problems(h + one, "rc-8", "hands"))
    slow = line(cam="ดันเข้า") + line(cam="ดันเร็ว").replace("1. [", "2. [")
    assert any("shot 1 is" in p for p in recipe.board_problems(h + slow, "rc-8", "hands"))


def test_a_hands_prompt_has_no_person_and_no_spoken_pitch():
    for k in recipe.NO_FACE_OK:
        assert " her" not in recipe.prompt_line(k, "hands"), k
    spec = {"pitch": "คอมขาวที่พาวเวอร์ยังดำ", "set": "s", "size": "palm-sized", "product": ["p"],
            "shots": [{"actions": ["a"], "hands": ["left = x; right = y; products = z in left hand"], "camera": "ดันเข้า"}] * 2}
    for k in (1, 2):
        txt = shotbuild.build(spec, k, 2, "hands")
        assert spec["pitch"] not in txt and "ยิ้ม" not in txt and "ผู้บรรยาย" not in txt and "no speech" in txt
    assert spec["pitch"] not in shotbuild.build({**spec, "shots": [{"actions": ["a"]}]}, 1, 1, "product")


def test_camera_words_go_into_the_prompt():
    assert recipe.prompt_line("มุมสูง → ดันเข้าช้าๆ").startswith("Camera: a high-angle shot looking down at her and the product, "
                                                             "then the camera slowly pushes in")
    assert recipe.prompt_line("ซูมไปมา") is None
    spec = {"pitch": "p", "set": "s", "size": "palm-sized", "presenter": "x",
            "shots": [{"actions": ["a"], "hands": ["left = x; right = y; products = z in left hand"], "vo": "v",
                       "camera": "เดินตาม → นิ่ง"}]}
    txt = shotbuild.build(spec, 1, 1, "presenter")
    assert "Camera: a handheld tracking shot" in txt and txt.index("Sequence of actions") < txt.index("Camera:")
    spec["shots"][0]["camera"] = "หมุน 360"
    assert any("camera" in p for p in shotbuild.spec_problems(spec, "presenter", 1))


def test_pick_recipe_command_and_the_stamp(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setenv("VO_SHORT_OK", "1")
    wd = tmp_path / "w"; wd.mkdir()
    assert cj.main(["intake", "pb-1", "--product", "Powerbank", "--mode", "presenter", "--workdir", str(wd)]) == 0
    capsys.readouterr()
    assert cj.main(["pick-recipe", "pb-1"]) == 0
    got = json.loads(capsys.readouterr().out)
    assert got["id"] == "rc-1" and got["board_line"] == "🎨 สูตร: ก่อน/หลัง ในช็อตเดียว (rc-1)" and "Never ask Fix" in got["next"]
    import insert3d                                          # a power bank with no mAh in its title: the board asks Fix for it
    (wd / "board.txt").write_text(HEAD + line() + "\n" + insert3d.offer("Powerbank", "presenter")["ask_line"] + "\n", encoding="utf-8")
    assert cj.main(["board", "pb-1", "--hook-id", "gadget-3", "--recipe", "rc-2"]) == 0
    b = cj.load("pb-1")["board"]
    assert b["recipe"] == "rc-2" and [r["id"] for r in b["recipes"]] == ["rc-2"]
    assert ("2" in cj.recipe_uses()[0][1]) and cj.recipe_uses(exclude="pb-1") == []
    assert cj.main(["intake", "pb-2", "--product", "Powerbank 2", "--mode", "presenter", "--workdir", str(tmp_path / "w2")]) == 0
    os.makedirs(tmp_path / "w2", exist_ok=True)
    (tmp_path / "w2" / "board.txt").write_text(HEAD + line() + "\n" + insert3d.offer("Powerbank", "presenter")["ask_line"] + "\n", encoding="utf-8")
    capsys.readouterr()
    assert cj.main(["board", "pb-2", "--check", "--recipe", "rc-2"]) == 1 and "last 3 boards" in capsys.readouterr().err
    monkeypatch.setenv(recipe.OVERRIDE, "1")
    assert cj.main(["board", "pb-2", "--check", "--recipe", "rc-2"]) == 0


def test_a_recipe_question_to_fix_is_refused():
    import askgate
    q = {"question": "คลิปนี้อยากได้แนวเรื่องแบบไหนคะ", "choices": ["เดินคุยแบบวล็อก", "ก่อน/หลัง", "3 เหตุผล"]}
    msg, kinds = askgate.gate(q, {"job": "pb-1"})
    assert kinds == ["recipe"] and "pick-recipe pb-1" in msg
    mode = {"question": "ทำคลิปแบบไหนดีคะ", "choices": ["🎬 footage", "🧑 presenter + graphic"]}
    assert askgate.kind(mode["question"], mode["choices"]) == "mode"
    board = ["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈8 เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Lite ≈10 เครดิต)"]
    assert askgate.kind("บอร์ดสูตรเดินคุย ผ่านไหมคะ", board) == "board"


def test_a_family_board_never_gets_the_solo_pov_recipe():
    uses = [(f"2026-12-21T0{i}:00", r) for i, r in enumerate(["rc-1", "rc-2", "rc-3", "rc-4", "rc-5"])]
    assert recipe.pick("presenter", uses)[0] == "rc-6"
    assert recipe.pick("presenter", uses, "family")[0] != "rc-6"
    assert recipe.cast_problem("rc-6", "family") and recipe.cast_problem("rc-6", None) is None


WD = "Set: โต๊ะคอมพิวเตอร์ไม้สีเข้มแสงวอร์มไลท์สะอาดตา มีคีย์บอร์ดและจอคอมเบลออยู่ด้านหลัง เห็นเฉพาะมือและแขน ไม่มีหน้าคนในเฟรม\n"
PURA = "Set: โต๊ะไม้สีเข้มแสงวอร์มไลท์สะอาดตา ฉากหลังเบลออบอุ่น เห็นเฉพาะมือและแขน ไม่มีหน้าคนในเฟรม\n"
CX = ("Set: โต๊ะประกอบคอมของแต่งเต็มโต๊ะ เคสขาวไฟ RGB ชมพูฟ้า คีย์บอร์ดขาว แผ่นรองสีเทา ไขควงวางเรียง ฉากเดียวกันทั้งสองช็อต "
      "เห็นแค่มือถึงแขนท่อนล่าง\n— กราฟิก: headline \"คอมขาวต้องตัวนี้\" — กล้อง: ถอยเร็ว → ดันเร็ว\n")


def test_the_standing_hands_board_names_its_headline_and_dresses_a_new_set():
    """The real boards of 12-23: the one Fix liked passes, the three after it do not."""
    assert recipe.standing_board_problems(CX, [("wd-hdd", WD), ("pura", PURA)]) == []
    p = recipe.standing_board_problems(WD + "— กราฟิก: ข้อความไทยตัวใหญ่ + pill \"WD\"", [("cx", CX)])
    assert len(p) == 2 and "headline" in p[0] and "สะอาดตา" in p[1]
    assert any("set is the one of wd-hdd again (100%" in x for x in recipe.standing_board_problems(WD, [("wd-hdd", WD)]))
    assert any("headline" in x for x in recipe.standing_board_problems(CX.replace("คอมขาวต้องตัวนี้", "MUST HAVE")))
    kitchen = "Set: เคาน์เตอร์ครัวหินอ่อนแสงเช้า หม้อทองแดง ผักสด ขวดเครื่องเทศเรียงแถว (เห็นเฉพาะข้อมือลงมา ไม่มีหน้า ลำตัว)\n"
    bath = "Set: ขอบอ่างล้างหน้าแสงเย็น ผ้าขนหนูพับ แจกันยูคาลิปตัส ขวดสบู่แก้ว (เห็นเฉพาะข้อมือลงมา ไม่มีหน้า ลำตัว)\n"
    assert recipe.alike(recipe.board_set(kitchen), recipe.board_set(bath)) < 0.3            # the shared hands-only words do not count


def test_the_standing_hands_spec_opens_shot_two_in_both_hands():
    good = {"set": "A richly dressed PC-building desk seen from above: a white PC case, a neat row of plain screwdrivers on the mat",
            "shots": [{"actions": ["a"]}, {"actions": ["(0-2 s) A new close framing: both hands already hold the white power supply"]}]}
    assert recipe.standing_spec_problems(good) == []
    bad = {"set": "Clean dark-wood computer desk with warm soft key lighting",
           "shots": [{"actions": ["a"]}, {"actions": ["Hard cut on the same desk: both hands lift the SSD up from the desk"]}]}
    p = recipe.standing_spec_problems(bad)
    assert len(p) == 2 and "Clean dark-wood computer desk" in p[0] and "already hold" in p[1]


def test_the_standing_gates_run_in_the_board_command_and_at_delivery(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.delenv(recipe.OVERRIDE, raising=False); os.makedirs(tmp_path / "jobs"); os.makedirs(tmp_path / "old")
    (tmp_path / "old" / "board.txt").write_text(WD, encoding="utf-8")
    json.dump({"job": "wd-hdd", "mode": "hands", "workdir": str(tmp_path / "old"), "board": {"sent": "2026-12-23T16:00:00+07:00"}},
              open(tmp_path / "jobs" / "wd-hdd.json", "w"))
    j = {"job": "ssd", "mode": "hands", "workdir": str(tmp_path / "w")}; os.makedirs(tmp_path / "w")
    assert [n for n, _ in cj.recent_hand_boards(j)] == ["wd-hdd"]
    shots = line(cam="ถอยเร็ว → ดันเร็ว") + line(cam="ดันเร็ว").replace("1. [", "2. [")
    (tmp_path / "w" / "board.txt").write_text(HEAD.replace("เดินคุยแบบวล็อก (rc-2)", "จ่อ ถอย ดัน แล้วตัดฉับ (rc-8)") + WD + shots, encoding="utf-8")
    with pytest.raises(cj.Refused) as e:
        cj.recipe_board_check(j, "rc-8")
    assert "headline" in str(e.value) and "one of wd-hdd again" in str(e.value)
    job = {"job": "ssd", "mode": "hands", "status": "open", "shots": [], "board": {"recipe": "rc-8"}, "link": "https://x"}
    rep = {"flags": [], "xfade": 0.25, "subs": [[0.1, 2.0, "คอมขาว"]]}
    got = " ".join(cj.deliver_problems(job, rep, {"stickers": [1]}, ""))
    assert "big Thai headline" in got and "hard cut" in got
    ok = " ".join(cj.deliver_problems(job, {**rep, "xfade": 0.04}, {"headlines": [{"text": "คอมขาวต้องตัวนี้"}]}, ""))
    assert "rc-8" not in ok
    assert "rc-8" not in " ".join(cj.deliver_problems({**job, "board": {"recipe": "rc-7"}}, rep, {"stickers": [1]}, ""))


def test_a_fast_camera_is_not_a_size_jump(tmp_path, monkeypatch):
    """12-23: all four rc-8 clips were warned (x1.50, 1.73, 2.65, 1.55) for the pull-back the board ordered."""
    monkeypatch.delenv("CLIPJOB_NO_SCALE", raising=False)
    (tmp_path / "shots.json").write_text(json.dumps({"shots": [{"camera": "ถอยเร็ว → ดันเร็ว"}, {"camera": "ดันเข้า"}]}), encoding="utf-8")
    seen = []
    monkeypatch.setattr(cj.subprocess, "run", lambda cmd, **k: seen.append(cmd) or cj.subprocess.CompletedProcess(
        cmd, 0, '{"ok": false, "note": "ขนาดสินค้าเปลี่ยนในช็อต ×1.50", "jump": 1.5}', ""))
    j = {"job": "x", "mode": "hands", "refs": ["/r.jpg"], "workdir": str(tmp_path), "product": "SSD"}
    assert cj.scale_gate(j, "/x.mp4", k=1) is None and seen == []
    assert cj.scale_gate(j, "/x.mp4", k=2)["warn"] and "--no-jump" not in seen[-1]
    cj.scale_gate({**j, "mode": "presenter"}, "/x.mp4", k=1); assert "--no-jump" in seen[-1]
    import scalecheck as sc
    rows = [{"t": t, "side": s, "face": None} for t, s in enumerate((300, 310, 320, 430, 440, 445, 450))]
    assert sc.verdict(rows)["ok"] is False and sc.verdict(rows, no_jump=True)["ok"] is True


CART_END = "left = holds the left top handle steady; right = pats and taps the rim of the tray; products = cart on the floor"
CART = {"set": "A warm, richly dressed living room corner", "size": "a waist-high four-tier rolling cart standing on the wood floor", "shots": [
    {"actions": ["a"], "hands": ["left = x", CART_END]},
    {"actions": ["(0-2 s) A new closer angle: both hands already hold the four-tier cart by its two top handles", "(2-4 s) Both hands tilt the cart"],
     "hands": ["left = grips the left handle; right = grips the right handle; products = cart on the floor"]}]}


def shot2(row, *acts, spec=CART):
    return {**spec, "shots": [spec["shots"][0], {"actions": list(acts), "hands": [row]}]}


def test_a_big_product_keeps_the_hands_where_shot_one_left_them():
    """rolling-cart-4tier 2026-12-25: a new hand on the far handle, the old one still on the rim = three hands for 2.8 s."""
    p = recipe.standing_spec_problems(CART)
    assert len(p) == 3 and "pats and taps the rim" in p[0] and "left and right differ" in p[0] and "first action" in p[1] and "stays standing" in p[2]
    p = recipe.standing_spec_problems(shot2(CART_END, CART["shots"][1]["actions"][0]))         # the row copied, the old words kept: Flow follows them
    assert len(p) == 1 and "first action" in p[0]
    ok = "The left hand is still on the handle, the right hand is still on the rim."
    assert recipe.standing_spec_problems(shot2(CART_END.upper(), ok, "The right hand tilts the handle.")) == []


def test_a_hand_that_is_not_in_the_last_frame_is_left_out():
    """hanze-uv35's shot 1 ended with no hand in the frame although its row had two."""
    row = "left = none; right = none; products = cabinet on the counter"
    assert recipe.standing_spec_problems(shot2(row, "The cabinet stands on the counter, no hands, the glow is on.")) == []
    p = recipe.standing_spec_problems(shot2("left = none; right = grips the far handle; products = cart on the floor", "x"))
    assert len(p) == 1 and "right differ" in p[0]


def test_a_swaddle_is_long_but_not_big():
    soft = {**CART, "size": "", "shots": [CART["shots"][0], {"actions": ["both hands already hold the swaddle up"], "hands": ["left = holds it"]}]}
    assert recipe.standing_spec_problems(soft, {"max_cm": 85}, True) == [] and recipe.standing_spec_problems(soft, {"max_cm": 85})


def test_what_counts_as_big():
    """The size words / cm of real ✋ jobs."""
    big = ["countertop-sized: about as wide as two hands held side by side", "a low folding camp table as wide as two outstretched forearms",
           "a large four-wheeled wagon, standing firmly on all four black wheels on the gravel"]
    small = ["compact tabletop cleaner", "a long heavy slab about as long as an adult forearm", "hand-sized: the sharpener rests steadily on the counter"]
    assert all(recipe.is_big({"size": s}) for s in big) and not any(recipe.is_big({"size": s}, {"max_cm": 33.2}) for s in small)
    assert recipe.is_big({}, {"max_cm": 103.0}) and not recipe.is_big({}, {"max_cm": None}) and not recipe.is_big({}, None)
