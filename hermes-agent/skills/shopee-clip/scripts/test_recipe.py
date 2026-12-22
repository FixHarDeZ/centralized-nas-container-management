"""Story recipes + camera moves on 🧑 / ✋ boards (recipe.py, Fix 2026-12-21)."""
import json
import os
import sys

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
    assert recipe.pick("hands", [])[0] == "rc-1"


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
    (wd / "board.txt").write_text(HEAD + line(), encoding="utf-8")
    assert cj.main(["board", "pb-1", "--hook-id", "gadget-3", "--recipe", "rc-2"]) == 0
    b = cj.load("pb-1")["board"]
    assert b["recipe"] == "rc-2" and [r["id"] for r in b["recipes"]] == ["rc-2"]
    assert ("2" in cj.recipe_uses()[0][1]) and cj.recipe_uses(exclude="pb-1") == []
    assert cj.main(["intake", "pb-2", "--product", "Powerbank 2", "--mode", "presenter", "--workdir", str(tmp_path / "w2")]) == 0
    os.makedirs(tmp_path / "w2", exist_ok=True)
    (tmp_path / "w2" / "board.txt").write_text(HEAD + line(), encoding="utf-8")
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
