"""Product hooks open on the buyer's problem (hookrule.py, Fix 2026-12-12)."""
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hookrule as hr
import test_clipjob as tc
cj = tc.cj

PROBLEM = "😣 ปัญหาลูกค้า: พกเครื่องมือช่างลำบาก หาของไม่เจอ\n"


def board(vo, problem=PROBLEM):
    return (problem + "🎨 สูตร: ก่อน/หลัง ในช็อตเดียว (rc-1)\n✂️ ตัดต่อ: ซูมกระแทก @5\n"
            + f'1. [P 8 วิ] ยกกระเป๋าโชว์ — พากย์: "{vo}" — มือ: ซ้าย ถือ / ขวา ชี้ · สินค้า มือซ้ายจนจบ — กล้อง: ดันเข้า\n')


def test_fixs_two_quotes_are_refused():
    """12-12 waistpouch (gadget-6) and 12-11 mkmk (gadget-2) — the lines Fix called repetitive."""
    six = hr.problems(board("ของที่ใช้ทุกวันจริงๆ มีไม่กี่ชิ้น กระเป๋าช่างคาดเอวใบนี้ ช่องเยอะ"), "gadget-6", "Zentor กระเป๋าช่าง")
    assert any("personal-use" in p for p in six) and any("stock template" in p for p in six)
    two = hr.problems(board("ใช้มาสักพักแล้ว ขอยอมรับตรงๆ ว่าติด ประแจตัวทีคอยาว"), "gadget-2", "MKMK ประแจตัว T")
    assert any("ขอยอมรับ" in p for p in two)


def test_problem_first_openers_pass():
    """Fix's own examples and the custom openers already shipped that open on a problem."""
    for vo in ("พกอุปกรณ์ช่างลำบาก หาของไม่เจออยู่ไหม กระเป๋าคาดเอวใบนี้ช่องเยอะ",
               "ตื่นมาปวดหลังกันไหม อาจเป็นเพราะเตียงที่นอนอยู่",
               "ในรถมีฝุ่นซ่อนทุกซอก เครื่องดูดฝุ่นไร้สาย ดูดทั้งร่องเบาะ",
               "ใครนั่งทำงานในออฟฟิศแล้วหนาวบ้าง ยกมือ! ตัวนี้คือผ้าห่ม",
               "พาลูกออกไปข้างนอกทีไร ลูกงอแงทุกที จักรยานขาไถคันนี้",
               "เหงื่อออกทั้งวันจนเสื้อมีกลิ่น โปโลตัวนี้ยับยั้งกลิ่นเหงื่อ"):
        assert hr.problems(board(vo), "custom-x-1", "Thing") == [], vo


def test_a_product_board_needs_the_problem_line():
    probs = hr.problems(board("พกเครื่องมือลำบากไหม", problem=""), "gadget-7", "Zentor")
    assert len(probs) == 1 and "😣 ปัญหาลูกค้า" in probs[0]
    assert hr.problems(board("พกเครื่องมือลำบากไหม", problem="😣 ปัญหาลูกค้า: -\n"), "gadget-7", "Zentor")


def test_a_stock_phrase_later_in_the_line_is_a_selling_point():
    """The opener = the first two phrases; past them a stock phrase is just a selling point."""
    assert hr.problems(board("ไม่รู้จะแต่งตัวยังไงให้ดูดีไหม ฮู้ดโอเวอร์ไซซ์ตัวนี้ ผ้านุ่ม แมตช์ได้หลายลุค"), "fashion-8", "Hoodie") == []
    assert hr.problems(board("แมตช์ได้หลายลุค ฮู้ดตัวนี้"), "fashion-8", "Hoodie")


def test_games_and_footage_are_not_product_hooks():
    b = board("แฟน Metroid ภาคนี้ต้องมี", problem="")
    assert hr.problems(b, "game-1", "Metroid Prime 4") == []
    assert hr.problems(b, "gph-3", "x") == [] and hr.problems(b, "pft-2", "x") == []
    assert hr.problems(b, "custom-dmc5-1", "Devil May Cry 5 Devil Hunter Edition (Switch 2)") == []
    assert hr.problems(b, "custom-x-1", "PS5 MURAMASA REVENANT BLADES (GAME)") == []
    assert hr.problems(b, "", "x", mode="gameplay") == []
    assert hr.problems(b, "custom-tomb-raider-atlantis2-1", "Tomb Raider: Legacy of Atlantis (SW-2, JP-EN, pre-order)") == []
    assert hr.problems(b, "custom-chair-1", "เก้าอี้เกมมิ่ง ปรับเอนได้")              # gaming chair = a product


def test_prompt_voiceover_personal_claim():
    assert "ใช้มาสัก" in hr.prompt_problem("ใช้มาสักพักแล้ว ประแจตัวนี้")
    assert hr.prompt_problem("พกเครื่องมือลำบากไหม กระเป๋าใบนี้ช่วยได้") == ""


def test_board_stamp_refuses_a_retired_opener(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("VO_SHORT_OK", "1")
    assert cj.main(["intake", "h-1", "--product", "Zentor กระเป๋าช่างคาดเอว", "--mode", "presenter"]) == 0
    wd = pathlib.Path(cj.load("h-1")["workdir"]); wd.mkdir(parents=True, exist_ok=True)
    (wd / "board.txt").write_text(board("ของที่ใช้ทุกวันจริงๆ มีไม่กี่ชิ้น กระเป๋าใบนี้"), encoding="utf-8")
    assert cj.main(["board", "h-1", "--check", "--recipe", "rc-1"]) == 1 and "personal-use" in capsys.readouterr().err
    assert cj.main(["board", "h-1", "--hook-id", "gadget-6", "--recipe", "rc-1"]) == 1
    assert not cj.load("h-1").get("board")
    (wd / "board.txt").write_text(board("พกเครื่องมือช่างลำบาก หาของไม่เจออยู่ไหม กระเป๋าใบนี้"), encoding="utf-8")
    assert cj.main(["board", "h-1", "--check", "--recipe", "rc-1"]) == 0
    monkeypatch.setenv("CLIPJOB_HOOK_OK", "1")
    (wd / "board.txt").write_text(board("ของที่ใช้ทุกวันจริงๆ มีไม่กี่ชิ้น"), encoding="utf-8")
    assert cj.main(["board", "h-1", "--check", "--recipe", "rc-1"]) == 0
