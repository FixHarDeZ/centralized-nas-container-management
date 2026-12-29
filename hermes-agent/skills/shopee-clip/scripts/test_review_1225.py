"""Gates of the 2026-12-25 review: what the big letters promise, a headline nobody can read, a spray can, the walk of the board, a closed lid."""
import json
import os
import subprocess
import sys
from types import SimpleNamespace

import claimrule
import pytest
import recipe
import shaperead
import sprayrule
import test_clipjob

cj = test_clipjob.cj
HERE = os.path.dirname(os.path.abspath(__file__))
MSI = "MSI VGA GEFORCE RTX 5070 TI VENTUS 3X OC - 16GB GDDR7"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for n in ("CLAIM_OK", "HEADLINE_TIME_OK", "WALK_OK", "SPRAY_OK"):
        monkeypatch.delenv(n, raising=False)


# ---------------------------------------------------------------- claims
@pytest.mark.parametrize("text,source,bad", [
    ("แรงเย็นเงียบ 3 พัดลม", MSI, ["เงียบ"]), ("แรงเย็น\\Nเงียบ", MSI, ["เงียบ"]), ("เงียบกริบ", "พัดลม Silent Mode", []),
    ("กันน้ำ 20 เมตร", "กล้อง X6", ["กันน้ำ"]), ("กันน้ำ", "ลำโพง IPX7", []), ("ทนสนิม", "ก๊อกสแตนเลส 304", []), ("ทนทาน", "ที่วาง", ["ทน"]),
    ("แทนชั้นวางจาน", "ตู้ UV", []), ("ทนไม่ไหวแล้ว", "จอ", []), ("แรงลื่น PCIe 4.0", "SSD", []), ("รับประกัน 2 ปี", "warranty 2 years", []),
    ("กันไฟฟ้าสถิต", "แผ่นรอง", [])])
def test_a_property_needs_a_source(text, source, bad):
    assert claimrule.unbacked(text, [source]) == bad


def claim(tmp_path, monkeypatch, headline="สายเกมเฟรมลื่น", title=("MSI RTX 5070 Ti",), mode="hands", subs=(), order=MSI, **env):
    (tmp_path / "board.txt").write_text('1. [H 6 วิ] สองมือถือการ์ดจอ — กราฟิก: headline "สายเกมเฟรมลื่นต้องใบนี้"\n', encoding="utf-8")
    spec = tmp_path / "cover_spec.json"
    spec.write_text(json.dumps({"title": list(title), "sub": "16GB", "chips": ["3X FANS"]}, ensure_ascii=False), encoding="utf-8")
    cover = tmp_path / "cover.jpg"
    cover.write_bytes(b"\xff\xd8\xff\xfe" + f"poster-cover v3 spec={spec}|hero=x".encode() + b"\x00")
    monkeypatch.setattr(cj, "order_title", lambda j: order)
    j = {"job": "msi", "mode": mode, "workdir": str(tmp_path), "product": "MSI RTX 5070 Ti"}
    return cj.claim_deliver_problems(j, SimpleNamespace(cover=str(cover), caption="", comment="", notes=""), {"subs": [[0, 1, s] for s in subs]}, {"headlines": [{"text": headline}]})


def test_the_cover_words_come_from_a_real_poster(tmp_path):
    """The mark named the folder, not the file: read as a file it gave no words and the gate would have slept."""
    from PIL import Image
    Image.new("RGB", (900, 1200), "white").save(tmp_path / "hero.jpg")
    spec, out = tmp_path / "cover_spec.json", tmp_path / "cover.jpg"
    spec.write_text(json.dumps({"hero": "hero.jpg", "title": ["MSI RTX 5070 Ti", "Quiet"], "sub": "16GB", "chips": ["3X FANS", "GDDR7"], "theme": "auto"}))
    r = subprocess.run([sys.executable, os.path.join(HERE, "make_poster_cover.py"), str(spec), "--out", str(out)], capture_output=True, text=True)
    if "raqm" in (r.stderr + r.stdout).lower():
        pytest.skip("no Raqm here")
    assert out.exists(), r.stderr[-400:]
    assert cj.cover_words(str(out)) == "MSI RTX 5070 Ti Quiet 16GB 3X FANS GDDR7"
    j = {"job": "x", "mode": "gameplay", "workdir": str(tmp_path)}
    assert cj.cover_problem(j, str(out)) is None
    out.write_bytes(b"\xff\xd8" + f"poster-cover v2 spec={tmp_path}|hero=x".encode() + b"\x00")           # a cover made before the change
    assert cj.cover_words(str(out)) == "MSI RTX 5070 Ti Quiet 16GB 3X FANS GDDR7" and cj.cover_words(str(tmp_path / "none.jpg")) == ""


def test_the_headline_and_the_cover_of_msi(tmp_path, monkeypatch):
    assert claim(tmp_path, monkeypatch) == []
    got = claim(tmp_path, monkeypatch, "แรงเย็นเงียบ 3 พัดลม", ("MSI RTX 5070 Ti", "3 พัดลม เย็นเงียบ"))
    assert len(got) == 2 and "the cover «" in got[0] and "the headline «แรงเย็นเงียบ 3 พัดลม» promises เงียบ" in got[1]
    got = claim(tmp_path, monkeypatch, "เย็นเงียบ", subs=("พัดลมเงียบมาก",))                       # the voice backs the headline, but nobody approved that line (12-30)
    assert len(got) == 1 and "voice line that is not on the board «พัดลมเงียบมาก»" in got[0]
    assert claim(tmp_path, monkeypatch, "เย็นเงียบ", order=MSI + " พัดลมเงียบ") == []             # the listing says it
    assert claim(tmp_path, monkeypatch, "เย็นเงียบ", mode="gameplay") == []                      # no board to hold it against
    monkeypatch.setenv("CLAIM_OK", "1")
    assert claim(tmp_path, monkeypatch, "เย็นเงียบ") == []


# ---------------------------------------------------------------- a headline has to be readable
def test_a_headline_too_short_or_only_at_the_end(monkeypatch):
    assert "0.9 s" in claimrule.placed_why("แรงเย็นเงียบ 3 พัดลม", 15.6, 16.5, 16.6)               # msi
    assert "swiped by then" in claimrule.placed_why("x", 15.3, 16.6, 16.6)
    for t0, t1, dur in ((0.2, 1.4, 14.57), (2.95, 4.3, 10.3), (5.9, 7.8, 8.0), (0.8, 2.0, None)):   # adata, corsair-cx750, matikaili, ergolab
        assert not claimrule.placed_why("x", t0, t1, dur)
    monkeypatch.setenv("HEADLINE_TIME_OK", "1")
    assert not claimrule.placed_why("x", 15.6, 16.5, 16.6)


def test_graphics_check_refuses_it(tmp_path):
    plan, rep = tmp_path / "gfx.json", tmp_path / "report.json"
    rep.write_text(json.dumps({"v_dur": 16.6, "pills": [], "subs": []}))

    def check(t0, t1, report=True):
        plan.write_text(json.dumps({"headlines": [{"text": "สายเกมลื่น", "start": t0, "end": t1, "y": 400, "size": 52, "style": "pop"}]}))
        r = subprocess.run([sys.executable, os.path.join(HERE, "graphics_layer.py"), "x.mp4", str(plan), "o.mp4", "--check",
                            *(["--report", str(rep)] if report else [])], capture_output=True, text=True)
        return r.stdout + r.stderr
    if "layout OK" not in check(1.0, 3.0):
        pytest.skip("no font / pillow here")
    assert "a phone needs 1.2 s" in check(15.6, 16.5) and "layout OK" in check(15.6, 16.5, report=False)


# ---------------------------------------------------------------- spray can
SAKER = "SAKER 3in1 สเปรย์ปรับอากาศ กลิ่นยูคาลิปตัส 200ml"


def test_a_spray_can_is_held_or_sprayed_away_from_her():
    assert sprayrule.is_can(SAKER) and sprayrule.is_can("สเปรย์ไล่มดปลวก 70ml") and sprayrule.is_can("Nivea Sun Spray")
    for t in ("หัวฉีดชำระแรงดันสูง", "Deli ถังฉีดโฟมล้างรถ", "เครื่องพ่นยาแบตเตอรี่", "ปืนพ่นสี spray gun", "จอ Acer", None):
        assert not sprayrule.is_can(t)
    spec = {"shots": [{"actions": ["She holds the aerosol spray can beside her cheek"]}, {"actions": ["She sprays the can"], "extra": ["Pace: slow"]},
                      {"actions": ["She presses the nozzle once, away from her face, onto the bed"]}]}
    probs = sprayrule.spec_problems(spec, SAKER)
    assert len(probs) == 1 and probs[0].startswith("shot 2 action 1 sprays")
    assert sprayrule.hold(spec, SAKER) == [1] and spec["shots"][0]["extra"] == [sprayrule.HOLD] and spec["shots"][1]["extra"] == ["Pace: slow"]
    assert sprayrule.spec_problems(spec, "จอ Acer") == [] and sprayrule.hold({"shots": [{"actions": ["x"]}]}, "จอ Acer") == []


def test_the_hold_line_passes_the_prompt_gates(tmp_path):
    import shotbuild
    spec = {**test_clipjob.SPEC, "shots": [dict(s) for s in test_clipjob.SPEC["shots"]]}
    assert sprayrule.hold(spec, SAKER)
    text = shotbuild.build(spec, 1, 2, "presenter", blocks=shotbuild.fixed_blocks())
    assert sprayrule.HOLD in text and not shotbuild.style_word_hits(text) and not shotbuild.letter_wall(text)


# ---------------------------------------------------------------- the walk of the board
WALK = "1. [R 10 วิ] น้องมิลค์เดินเข้าหากล้องในห้องนอน แล้วหยุดเดินข้างเตียง — พากย์: \"x\" — กล้อง: เดินตาม → นิ่ง\n"


def test_the_walk_fix_passed_is_in_an_action(monkeypatch):
    stand = {"shots": [{"camera": "เดินตาม → นิ่ง", "actions": ["(0-5s) The presenter stands beside the cream bed"]}]}
    assert "เดินเข้าหากล้อง" in recipe.walk_problems(WALK, stand)[0]
    assert not recipe.walk_problems(WALK, {"shots": [{"actions": ["(0-3s) She walks slowly toward the camera", "She stops"]}]})
    for line in ("1. [P 8 วิ] ยืนที่ทางเดินหน้าบ้าน ถือสินค้า — กล้อง: เดินตาม", "1. [P 8 วิ] กล้อง: เดินตาม → นิ่ง · ยืนถือกล่อง — พากย์: \"เดินทางบ่อย\"",
                 "1. [P 8 วิ] เตรียมเดินทาง ถือกระเป๋า — x", "1. [P 8 วิ] ไม่ต้องเดินสายไฟ — x"):
        assert not recipe.walk_problems(line, stand), line
    assert not recipe.walk_problems(WALK + WALK, stand) and not recipe.walk_problems("", stand)      # another shot count: not ours to match
    monkeypatch.setenv("WALK_OK", "1")
    assert not recipe.walk_problems(WALK, stand)


# ---------------------------------------------------------------- the shape reader says the state it sees
def test_a_closed_lid_is_not_hinged_and_the_ordered_read_goes_first():
    assert shaperead.as_seen("A clear oval case with a hinged lid, shown closed.") == "A clear oval case with a lid, shown closed."
    keep = "A black case with a hinged lid standing open, the clasp closed."
    assert shaperead.as_seen(keep) == keep and shaperead.as_seen("A case with a hinged lid.") == "A case with a hinged lid."
    plain = "A black case holds six slim tools with round caps: green, white, blue, yellow, red, orange."
    rows = "A black flat case, six round caps. Upper row, left to right: green, white, blue. Lower row: yellow, red, orange."
    answers = iter([json.dumps({"en": plain, "th": "ก"}), json.dumps({"en": rows, "th": "ข"})])
    assert shaperead.read_ref(None, lambda *a: next(answers))["en"] == [rows, plain]
    assert "STATE:" in shaperead.ASK_REF and "STATE:" not in shaperead.ASK_SHOT and "at most 60 words" in shaperead.ASK_SHOT
