"""showrule.py: what Fix ordered to see and a lit screen are in the prompt. Wordings of the real jobs of 12-21..23."""
import orderread
import pytest
import shotbuild
import showrule as sr
from test_clipjob import cj

WATCH_REF = ["A thick block with rounded corners, rose-gold, with a flat black-bordered screen on its front.",
             "A thick block with rounded corners, rose-gold, with a flat black screen on its front face."]


def watch(**k):
    return {"product": ["rose-gold watch case, taupe straps"], "shots": [
        {"actions": ["She raises her wrist so the face is easy to see."]},
        {"actions": ["She taps the side button and the screen shows a white heart icon over two rows of bars."]}], **k}


def test_what_he_ordered_to_see_is_read_off_the_order():
    link = "ลองดู นาฬิกาโชว์ชีพจร ที่ Shopee https://s.shopee.co.th/abc "
    assert orderread.read(link + "ทำคลิป shopee 8 วิ ตัวละครผู้หญิง 15 วิ โชว์เรื่องใช้วัดความดันเลือดได้")["show"] == "โชว์เรื่องใช้วัดความดันเลือดได้"
    assert orderread.read(link + "ทำคลิป shopee 10 วิ ผู้หญิง ใส่สีดำ หมุนตัวให้เห็นหลัง ถือตัวสีขาวโชว์ด้วย")["show"] == "หมุนตัวให้เห็นหลัง ถือตัวสีขาวโชว์ด้วย"
    assert "show" not in orderread.read(link + "ทำคลิป shopee 10 วิ presenter + graphic")          # the title's own โชว์ is not his


def test_the_ordered_thing_needs_an_action():
    ask = "โชว์เรื่องใช้วัดความดันเลือดได้"
    assert sr.show_problems(watch(), "") == []
    assert ask in sr.show_problems(watch(), ask)[0]
    ok = [{"shot": 2, "words": "the screen shows a white heart icon"}]
    assert sr.show_problems(watch(must_show=ok), ask) == []
    assert "not in an action of shot 1" in sr.show_problems(watch(must_show=[{**ok[0], "shot": 1}]), ask)[0]
    assert "no shot 3" in sr.show_problems(watch(must_show=[{**ok[0], "shot": 3}]), ask)[0]
    assert sr.show_problems(watch(must_show=[{"shot": 2, "words": "the screen"}]), ask)                 # two words match anything


@pytest.mark.parametrize("title,outlines,has", [
    ("HUAWEI Watch D3 (Mocha)", WATCH_REF, True), ("MSI Notebook Crosshair A16 HX", (), True),
    ("HUAWEI Pura X Max มือถือ", ["a slab with a wide dark screen"] * 2, True), ("เคส iPhone Duo", ["a slab with a screen"] * 2, False),
    ("สายนาฬิกา Huawei Watch", (), False), ("CORSAIR CX750 PSU", ["a white block with a grille"] * 2, False),
    ("ไมค์ไร้สาย", ["a block with a small black display"] * 2, False), ("เครื่องแปลงไฟ", ["with a screen", "with a panel"], False)])
def test_which_products_have_a_screen(title, outlines, has):
    assert sr.has_screen(title, outlines) is has


def test_a_lit_screen_is_never_written_dark():
    title = "HUAWEI Watch D3"
    assert "say what is on it" in sr.screen_problems(watch(), title)[0]
    lit = "lit: a white heart icon over two rows of bars on a deep blue background"
    assert sr.screen_problems(watch(screen=lit), title) == []
    assert "digits" in sr.screen_problems(watch(screen="lit: 120/80"), title)[0]
    bad = watch(screen=lit, product=["case with flat black screen"])
    bad["shots"][0]["actions"] = ["tilting it so the sleek black screen is easy to see"]
    why = sr.screen_problems(bad, title)[0]
    assert "product: `black screen`" in why and "shot 1 actions: `black screen`" in why
    assert sr.screen_problems({**bad, "screen": "off: Fix wants it switched off"}, title) == []
    assert sr.screen_problems(watch(), "CORSAIR CX750 PSU") == []


def test_the_read_outline_loses_the_dark_word_and_nothing_else():
    assert sr.lit_words(WATCH_REF[1]).endswith("with a flat screen on its front face.") and sr.lit_words(WATCH_REF[0]) == WATCH_REF[0]
    assert sr.lit_words("a black slab with a wide dark glass screen") == "a black slab with a wide glass screen"


def test_the_prompt_says_the_screen_is_on():
    assert sr.screen_line(watch(screen="lit: a purple swirl wallpaper.")) == "SCREEN (switched on and bright in every beat): a purple swirl wallpaper."
    assert sr.screen_line(watch(screen="off: x")) == sr.screen_line(watch()) == ""
    spec = {"pitch": "x", "set": "a desk", "product": ["a phone"], "size": "palm-sized", "screen": "lit: a purple swirl wallpaper",
            "shots": [{"actions": ["a hand lifts it"], "hands": ["right: holds it"]}]}
    text = shotbuild.build(spec, 1, 1, "hands")
    assert "SCREEN (switched on" in text and not shotbuild.style_word_hits(text)


def test_vision_is_asked_for_it_on_the_returned_shot():
    j = {"order": {"show": "โชว์วัดความดัน"}, "must_show": [{"shot": 2, "words": "a white heart icon"}]}
    assert "a white heart icon" in sr.look_for(j) and sr.look_for({**j, "must_show": []}) == "" and sr.look_for({"must_show": j["must_show"]}) == ""


def test_an_unchecked_sub_position_reaches_fix():
    note = "shot 1: subtitles not checked against the product - no vision key"
    assert "ไม่ได้เช็กว่าซับทับสินค้า" in cj.report_info({"notes": [note]})[0] and cj.report_info({"notes": []}) == []


def test_shots_refuses_then_writes_a_lit_screen_and_the_ordered_thing(tmp_path, monkeypatch):
    import copy
    import json
    from test_clipjob import SPEC
    for name in (sr.SHOW_OVERRIDE, sr.SCREEN_OVERRIDE):
        monkeypatch.delenv(name, raising=False)
    j = cj.new_job("w-1", "presenter", "HUAWEI Watch D3 (Mocha)", "https://s.shopee.co.th/x", 2, ["/tmp/ref.jpg"], character="น้องมุก",
                   seconds="8,6", model="omni")
    j["workdir"], j["order"] = str(tmp_path), {"show": "โชว์เรื่องใช้วัดความดันเลือดได้"}
    cj.set_real_size(j, "15 x 6 x 5 cm")
    spec, f = copy.deepcopy(SPEC), tmp_path / "shots.json"
    f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(cj.Refused, match="(?s)โชว์เรื่องใช้วัดความดันเลือดได้.*the product has a screen"):
        cj.cmd_shots(j, str(f))
    spec["screen"] = "lit: a white heart icon over two rows of bars"
    spec["shots"][1]["actions"][-1] += " while the screen shows a white heart icon over two rows of bars"
    spec["must_show"] = [{"shot": 2, "words": "the screen shows a white heart icon"}]
    f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    r = cj.cmd_shots(j, str(f))
    assert r["gates"] == {1: "ok", 2: "ok"} and j["must_show"] == spec["must_show"]
    assert all("SCREEN (switched on" in (tmp_path / f"shot{k}.txt").read_text(encoding="utf-8") for k in (1, 2))
