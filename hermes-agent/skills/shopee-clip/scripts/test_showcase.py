"""showcase.py: a 📦 clip is a product show (Fix 2026-10-31, 12-19 «ขอแบบอลังกว่าเดิม»). The plain specs are the delivered ones."""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import literule  # noqa: E402
import shotbuild  # noqa: E402
import showcase as sc  # noqa: E402

DOC = os.path.join(HERE, "..", "references", "product-mode.md")
SHOW = {
    "pitch": "มือถือแบตหมดกลางทาง ตัวนี้มีสายในตัว",
    "set": "a glossy round plinth on a mirror-like dark floor, a vivid gradient backdrop from magenta to electric blue that contrasts "
           "with the product's black, a two-tone rim light (warm left, cool right), thin light streaks and fine sparkles behind the "
           "plinth, a soft reflection under the product",
    "product": ["Product structure (keep exact): ONE single black power bank with a small digital display on its front."],
    "size": "palm-sized, about a third as wide as the plinth",
    "shots": [{"actions": [
        "(0-2 วิ) wide view, a light sweep crosses the dark stage and reveals the product, the camera pushes in",
        "(2-4 วิ) the camera orbits about 45 degrees around the product, streaks race past behind it",
        "(4-6 วิ) macro close-up on the digital display, the light glides over it",
        "(6-8 วิ) the camera pulls back to a low-angle hero view, rim lights at their brightest, sparkles burst behind it"]}]}


def spec(stage, *acts, size="palm-sized", **kw):
    return {"pitch": "p", "set": stage, "product": ["ONE power bank"], "size": size, "shots": [{"actions": list(acts)}], **kw}


BASEUS = spec("a plain light-grey studio floor under soft studio light, empty backdrop, no props",
              "(0-8 วิ) the power bank rests upright on the grey floor, slowly rotating a full turn on a fixed spot, studio lighting "
              "sweeping across its black surface", size="palm-sized: the whole power bank fits in a closed palm, shorter than a finger's length")
REMAX = spec("a plain light studio backdrop, soft even light, a small tabletop surface",
             "(0-3 วิ) the power bank rests on the surface, slowly rotating on a turntable, front logo visible",
             "(3-6 วิ) camera slowly pushes in on the side panel, the USB-C port and button in sharp focus",
             "(6-8 วิ) the power bank settles to a stop front-facing, lanyard hanging neatly", size="palm-sized: small enough to sit in a closed hand")
AIRNUB = spec("a seamless light grey studio floor and backdrop, one soft key light with a rim light, no props, no people, no hands",
              "(2-4 วิ) the camera orbits slowly around the shaver", "(6-8 วิ) the camera settles on a clean hero angle")


def test_the_delivered_plain_specs_are_refused_and_the_recipe_passes():
    for s in (BASEUS, REMAX, AIRNUB):
        text = "; ".join(sc.spec_problems(s))
        assert "the `set` is plain" in text and "the camera does" in text, text
    assert sc.spec_problems(SHOW) == [] and shotbuild.spec_problems(SHOW, "product", 1) == []
    assert any("plain" in p for p in shotbuild.spec_problems(BASEUS, "product", 1))
    assert not any("plain" in p for p in shotbuild.spec_problems(BASEUS, "hands", 1))         # ✋ / 🧑 keep their own sets


def test_a_lifestyle_set_passes_when_its_light_is_the_show(monkeypatch):
    acts = SHOW["shots"][0]["actions"]
    assert sc.spec_problems(spec("a marble kitchen counter at golden hour, a sunbeam across the steam", *acts)) == []
    assert "no light effect" in sc.spec_problems(spec("a marble kitchen counter", *acts))[0]
    monkeypatch.setenv("SHOWCASE_OK", "1")
    assert sc.spec_problems(spec("a plain white backdrop", "(0-8 วิ) it stands there")) == []


def test_no_person_word_in_a_product_only_prompt(monkeypatch):
    stage, acts = SHOW["set"], SHOW["shots"][0]["actions"]
    for size in (BASEUS["size"], REMAX["size"], "palm-sized: fits inside her closed hand"):
        assert "size:" in sc.people_hits(spec(stage, *acts, size=size))[0]
    for act in ("she lifts it to the camera", "จบด้วยถือสินค้าโชว์เข้ากล้อง + ยิ้ม", "a hand presses the button", "a woman walks in"):
        assert sc.people_hits(spec(stage, act)), act
    for act in ("the phone (มือถือ) lights up", "the hand blender spins", "the second hand ticks", "no people, no hands in the frame",
                "the frame holds the product, without any hands or faces", "seen from the left-hand side",
                "macro on the finger loop", "Spider-Man lights up on the plinth", "the monitor arm rises", "the palm tree figure glows"):
        assert sc.people_hits(spec(stage, act)) == [], act
    assert sc.people_hits({**SHOW, "presenter": ""}) == [] and "`presenter` is set" in sc.spec_problems({**SHOW, "presenter": "x"})[0]
    monkeypatch.setenv("PEOPLE_OK", "1")
    assert sc.spec_problems(spec(stage, *acts, "the doll raises her hand")) == []


def test_the_prompt_carries_the_show_card_and_no_presenter_words():
    b = shotbuild.fixed_blocks()
    txt = shotbuild.build(SHOW, 1, 1, "product", blocks=b)
    assert b["show"] in txt and b["card"] not in txt and "Bright, fun social media" not in txt and shotbuild.STAGE in txt
    for word in ("ยิ้ม", "ถือสินค้า", "แสงนุ่ม", "ผู้บรรยาย", "her "):
        assert word not in txt, word
    assert b["onscreen"] in txt and shotbuild.NO_SPEECH in txt and "no price" in txt
    assert shotbuild.style_word_hits(txt, b) == [] and literule.shot_hits(txt) == [] and shotbuild.negation_warnings(SHOW) == {}
    for mode in ("presenter", "hands"):
        s = {**SHOW, "shots": [{**SHOW["shots"][0], "hands": ["left = none; right = none"] * 4, "vo": "x"}]}
        other = shotbuild.build(s, 1, 1, mode, blocks=b)
        card = b["card"] if mode == "presenter" else b["card"].splitlines()[1]     # ✋: no smile / narrator lines (12-23)
        assert card in other and b["show"] not in other and shotbuild.LOCATION in other


def test_the_recipe_in_the_doc_is_one_the_gate_takes():
    doc = " ".join(open(DOC, encoding="utf-8").read().split())
    for part in [SHOW["set"].split("from magenta")[0]] + [a.replace("the digital display", "<the selling point>")
                                                         for a in SHOW["shots"][0]["actions"]]:
        assert part.strip() in doc, part


@pytest.mark.parametrize("line,ok", [
    ("1. [📦 8 วิ] ตัวเครื่องพาวเวอร์แบงค์สีดำวางบนพื้นสตูดิโอสีเทาอ่อน ไฟไล่แสงชัด หมุนช้ารอบตัวเครื่อง — พากย์: \"โคจร มาโคร เต็มเฟรม\"", False),
    ("1. [R 8 วิ] สินค้าวางกลางเฟรม หมุนช้าๆ เห็นสีฟ้าและสาย USB-C ในตัว — พากย์: \"x\"", False),
    ("1. [📦 8 วิ] สินค้าบนแท่นกลมเงา ฉากหลังไล่สีม่วง-ฟ้าสด แสงขอบสองสี ประกายลอย · กล้องพุ่งเข้า → โคจร 45° → มาโครที่จอ → "
     "จบเต็มเฟรม — พากย์: \"x\"", True)])
def test_the_board_names_the_stage_and_the_camera(line, ok, tmp_path, monkeypatch):
    text = "🎬 Storyboard: X · 8 วิ\n" + line + "\n⚠️ ช็อตเสี่ยง: 1 (โคจร มาโคร แสง)\n"
    assert (sc.board_problems(text) == []) is ok
    import clipjob
    (tmp_path / "board.txt").write_text(text, encoding="utf-8")
    j = {"mode": "product", "workdir": str(tmp_path)}
    if ok:
        clipjob.showcase_board_check(j)
    else:
        with pytest.raises(clipjob.Refused, match="product show"):
            clipjob.showcase_board_check(j)
        clipjob.showcase_board_check({**j, "mode": "hands"})
        monkeypatch.setenv("SHOWCASE_OK", "1"); clipjob.showcase_board_check(j)


@pytest.mark.parametrize("model", ["lite", "omni360"])
def test_a_product_job_goes_through_every_prompt_gate(tmp_path, monkeypatch, model):
    """shots -> pack and shots -> reserve, as a real 📦 job: no gate may look for the 🧑 lines its prompt no longer has."""
    import test_clipjob                                        # its module setup keeps every path off the live box
    cj = test_clipjob.cj
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"x")
    j = cj.new_job("show-1", "product", "Baseus Qpow3 Power Bank", "https://s.shopee.co.th/x", 1, [str(ref)], seconds="8", model=model,
                   workdir=str(tmp_path))
    cj.set_real_size(j, "10 x 6 x 2.5 cm")
    j["photo"] = {"verdict": "card"}
    f = tmp_path / "shots.json"; f.write_text(json.dumps(SHOW, ensure_ascii=False), encoding="utf-8")
    r = cj.cmd_shots(j, str(f))
    assert r["gates"] == {1: "ok"}, r["gates"]
    for production in ("prompt", "auto"):
        jj = json.loads(json.dumps(j))
        cj.set_production(jj, production); cj.save(jj)
        assert cj.main(["pack", "show-1", "--shot", "1"] if production == "prompt" else ["reserve", "show-1", "1"]) == 0, production
