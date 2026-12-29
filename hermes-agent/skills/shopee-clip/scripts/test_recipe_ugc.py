"""rc-9 «รีวิวบ้านๆ แบบถ่ายเอง»: the home-review look, only on Fix's word (Fix 2026-12-30, on another maker's UGC prompt)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clipjob as cj  # noqa: E402
import footrule  # noqa: E402
import orderread  # noqa: E402
import recipe  # noqa: E402
import shotbuild  # noqa: E402

HEAD = ("Set: ครัวบ้านจริง แสงจากหน้าต่าง\n😣 ปัญหาลูกค้า: หั่นผักช้า\n🎨 สูตร: รีวิวบ้านๆ แบบถ่ายเอง (rc-9)\n"
        "✂️ ตัดต่อ: โพสต์เบาๆ ซับ + pill จุดขาย 1 อัน @4\n")
LINE = '1. [P 10 วิ] ถือมีดหั่นแครอทอยู่แล้ว คุยกับกล้องไปด้วย — พากย์: "…" — มือ: ขวา ถือมีด / ซ้าย จับแครอท — กล้อง: มือถือ → ดันเข้า\n'
LINK = "ลองดู ขาตั้งมือถือ รีวิวดีมาก https://s.shopee.co.th/abc ทำคลิป shopee 10 วิ "


@pytest.mark.parametrize("words,look,folk", [
    ("ตัวละครผู้หญิง รีวิวบ้านๆ", True, None), ("ตัวละครผู้หญิง แนว UGC", True, None), ("รีวิวแนวบ้าน ๆ", True, None),
    ("ผู้หญิง ถ่ายแบบบ้านๆ", True, None), ("presenter แบบมือถือถ่าย", True, None), ("พรีเซนเตอร์ เหมือนถ่ายด้วยมือถือ", True, None),
    ("ตัวละครบ้านๆผู้หญิง รีวิวบ้านๆ", True, "female"), ("ตัวละครบ้านๆ แนว ugc", True, "any"),
    ("ตัวละครบ้านๆผู้หญิง ย่างไก่ให้ดู", False, "female"), ("ตัวละครผู้หญิง ฉากบ้านๆ", False, None),
    ("ตัวละครผู้หญิง ถือมือถือ", False, None), ("presenter โชว์ถ่ายด้วยมือถือ", False, None), ("ตัวละครผู้หญิง ไม่เอาแนว UGC", False, None)])
def test_his_words_name_the_look_or_the_cast(words, look, folk):
    got = orderread.read(LINK + words)
    assert (got.get("recipe") == "rc-9", got.get("folk"), got["mode"]) == (look, folk, "presenter")


def test_the_look_is_a_presenter_look():
    assert orderread.read(LINK + "รีวิวบ้านๆ")["mode"] == "presenter"
    assert "recipe" not in orderread.read(LINK + "คลิปมือ รีวิวบ้านๆ")
    assert orderread.look_word("สีไม่ลอก ขอรีวิวบ้านๆ") == "rc-9"
    assert orderread.look_word("เปลี่ยนสูตรเป็นวล็อก", "rc-9") == "rc-9" and orderread.look_word("ไม่เอารีวิวบ้านๆ แล้ว", "rc-9") is None


def test_iu_never_rolls_it_and_it_never_counts_as_recent():
    assert not recipe.pickable("rc-9", "presenter") and recipe.look("rc-9") == "ugc" and recipe.look("rc-2") is None
    assert recipe.pick("presenter", [("2026-12-30T10:00", "rc-9")]) == ("rc-1", [])


def test_the_board():
    ok = lambda t: recipe.board_problems(t, "rc-9", "presenter")  # noqa: E731
    assert ok(HEAD + LINE) == []
    assert any("starts with `มือถือ`" in p for p in ok(HEAD + LINE.replace("มือถือ → ดันเข้า", "ดันเข้า")))
    assert any("a home review" in p for p in ok(HEAD.replace("ครัวบ้านจริง", "สตูดิโอขาว") + LINE))
    assert any("--no-punch" in p for p in ok(HEAD.replace("โพสต์เบาๆ", "ซูมกระแทกตอนหั่น") + LINE))
    assert ok(HEAD.replace("โพสต์เบาๆ", "ไม่ซูมกระแทก ไม่มีสติกเกอร์") + LINE) == []


def test_a_tiled_wall_is_a_kitchen():
    assert recipe.ugc_set_problem("a lived-in Thai home kitchen, a tiled wall and ordinary kitchenware") is None       # kai-yang-1kg's set
    assert "studio" in recipe.ugc_set_problem("a bright minimalist studio")


def _job(tmp_path, monkeypatch, said, order=None):
    (tmp_path / "board.txt").write_text(HEAD + LINE, encoding="utf-8")
    monkeypatch.setattr(cj, "job_words", lambda j, since, rows=None: [(1, t) for t in said])
    monkeypatch.setattr(cj, "recipe_uses", lambda exclude=None: [])
    monkeypatch.delenv(recipe.OVERRIDE, raising=False)
    return {"job": "t", "mode": "presenter", "workdir": str(tmp_path), "created": "2026-12-30T10:00:00+07:00", "order": order or {}}


def test_only_his_word_opens_it_and_his_word_holds(tmp_path, monkeypatch):
    with pytest.raises(cj.Refused, match="only when Fix asks"):
        cj.recipe_board_check(_job(tmp_path, monkeypatch, []), "rc-9")
    cj.recipe_board_check(_job(tmp_path, monkeypatch, ["clarify: ✏️ ขอรีวิวบ้านๆ"]), "rc-9")
    j = _job(tmp_path, monkeypatch, [], {"recipe": "rc-9"})
    cj.recipe_board_check(j, "rc-9")
    with pytest.raises(cj.Refused, match="gives rc-9"):
        cj.recipe_board_check(j, "rc-2")
    assert cj.recipe_said(_job(tmp_path, monkeypatch, ["ไม่เอาแนว UGC แล้ว"], {"recipe": "rc-9"})) is None


def _spec(**kw):
    return {"pitch": "หั่นผักช้า", "presenter": "she", "set": "a home kitchen", "size": "palm-sized", "product": ["p"],
            "shots": [{"actions": ["a"], "hands": ["right = holds the knife; products = knife in right"], "vo": "คม",
                       "camera": "มือถือ → ดันเข้า"}], **kw}


def test_the_prompt_takes_the_home_card_and_keeps_every_rule():
    was, new = (shotbuild.build(_spec(**kw), 1, 1, "presenter") for kw in ({}, {"look": "ugc"}))
    assert "Bright, fun" in was and "สว่างสดใส" in was and "Bright, fun" not in new and "สว่างสดใส" not in new
    assert "hand-held sway" in new and "Everyday home-video" in new and new.count("Visual style:") == 1
    b = shotbuild.fixed_blocks()
    assert set(b["card"].splitlines()[3:]) <= set(new.splitlines())                 # no text, no price, the narrator: word for word
    assert b["onscreen"] in new and b["tail"][1] in new and shotbuild.LOCATION in new and shotbuild.HANDS_HEADER in new
    assert not shotbuild.style_word_hits(new) and "phone" not in b["ugc"][0] + b["ugc"][1]
    shoe = shotbuild.build(_spec(look="ugc", footwear=True), 1, 1, "presenter")
    assert footrule.CARD_END_SHOE in shoe and footrule.CARD_END not in shoe
