"""refshape + the outline / moving-part gates (caspace-duo 2026-12-18)."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refshape  # noqa: E402
import shotbuild  # noqa: E402

PIL = pytest.importorskip("PIL")
TITLE = "CAS:PACE รุ่น Space Capsule Collection เคสสำหรับ iPhone Duo รองรับ MagSafe"


def _ref(tmp_path, name="ref.jpg", ring=True, bg="white", two=False):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (950, 950), (255, 255, 255))
    d = ImageDraw.Draw(im)
    if bg == "gradient":
        for y in range(950):
            d.line([(0, y), (949, y)], fill=(100 + y // 10, 95 + y // 10, 100 + y // 10))
    d.rectangle((320, 250, 639, 695), fill=(200, 200, 205), outline=(120, 120, 125), width=4)   # 320 x 446 = 0.72
    if ring:
        d.ellipse((240, 290, 420, 470), outline=(150, 150, 150), width=10)                        # sticks out left
    if two:
        d.rectangle((40, 250, 280, 695), fill=(60, 60, 60))
    d.line([(0, 0), (0, 949)], fill=(128, 128, 128))                                             # 1 px frame line
    d.line([(0, 949), (949, 949)], fill=(128, 128, 128))
    p = tmp_path / name
    im.save(p)
    return str(p)


def test_the_body_is_measured_without_the_part_that_sticks_out(tmp_path):
    r = refshape.measure(_ref(tmp_path))
    assert 0.68 <= r["aspect"] <= 0.76 and r["side"] == "left" and r["protrude"] > 0.15
    plain = refshape.measure(_ref(tmp_path, "plain.jpg", ring=False))
    assert 0.68 <= plain["aspect"] <= 0.76 and plain["protrude"] < 0.05
    assert refshape.words(r["aspect"]) == "about three-quarters as wide as it is tall"
    assert refshape.words(0.5) == "about half as wide as it is tall"
    assert refshape.words(1.9) == "about half as tall as it is wide"


def test_a_ref_it_cannot_read_abstains(tmp_path):
    assert refshape.measure(_ref(tmp_path, "g.jpg", bg="gradient"))["aspect"] is None
    assert refshape.measure(_ref(tmp_path, "two.jpg", ring=False, two=True))["aspect"] is None
    assert "measure failed" in refshape.measure(str(tmp_path / "missing.jpg"))["why"]


SHAPE = {"aspect": 0.73, "protrude": 0.23, "side": "left"}
PRESENTER = ("The presenter is a WOMAN, the attached character chip. She is reviewing the tall, slim rectangular "
             "brushed silver-white iPhone case with a white MagSafe ring attached firmly on the back")
REAL = {   # caspace-duo 12-18 as IU wrote it
    "presenter": PRESENTER,
    "product": ["Product structure (keep exact): ONE tall, slim vertical rectangular brushed silver-white iPhone case "
                "with standard iPhone proportions — about twice as tall as it is wide, NOT wide or squat — featuring a "
                "white MagSafe ring firmly attached to the back of the case (never floating or detached), nothing else"],
    "size": "standard tall slim iPhone case size, about twice as tall as it is wide, fits naturally in one palm",
    "shots": [{"actions": ["(2.5-5.5 วิ) tilts the tall slim iPhone case while her left index finger points at the "
                           "porthole without pulling or moving the ring"],
               "hands": ["right = holds the case; left = points; products = the case in right hand"],
               "vo": "เคสแคปซูลอวกาศ มีห่วง MagSafe เปิดตั้งได้"}]}
FIXED = {
    "product": ["Product structure (keep exact): ONE compact brushed silver-white foldable iPhone Duo case, about "
                "three-quarters as wide as it is tall, a clear hinge spine along its right long side; a white MagSafe "
                "ring hinged at the porthole's rim stands open at the upper-left, rigid, at the same angle in every frame"],
    "size": "a compact case about three-quarters as wide as it is tall, as tall as her palm",
    "shots": [{"actions": ["(2.5-5.5 วิ) tilts the compact case a little while her left index finger points at the "
                           "porthole"], "hands": ["right = holds the case; left = points; products = the case in right"],
               "vo": "เคสแคปซูลอวกาศ มีห่วง MagSafe เปิดตั้งได้"}]}


def test_a_written_outline_must_match_the_measured_ref(monkeypatch):
    monkeypatch.delenv(shotbuild.OUTLINE_OVERRIDE, raising=False)
    probs = shotbuild.outline_problems(REAL, TITLE, SHAPE)
    assert "0.73" in probs[0] and "three-quarters" in probs[0] and "twice as tall" in probs[0]
    assert "`tall slim`" in probs[1] and "`standard iphone proportions`" in probs[1]
    assert shotbuild.outline_problems(FIXED, TITLE, SHAPE) == []
    two_thirds = {**FIXED, "size": "about two-thirds as wide as it is tall"}
    assert shotbuild.outline_problems(two_thirds, TITLE, SHAPE) == []
    vague = {**FIXED, "product": ["Product structure: a compact case, a little taller than it is wide"], "size": "compact"}
    assert "a comparison alone" in shotbuild.outline_problems(vague, TITLE, SHAPE)[0]
    assert shotbuild.outline_problems(REAL, TITLE, None)[0:1] == []           # no measure = the 12-17 rule only
    assert shotbuild.outline_problems(REAL, "หัวชาร์จ 90W", SHAPE) == []
    monkeypatch.setenv(shotbuild.OUTLINE_OVERRIDE, "1")
    assert shotbuild.outline_problems(REAL, TITLE, SHAPE) == []


def test_a_moving_part_gets_a_positive_pose_that_matches_the_ref(monkeypatch):
    monkeypatch.delenv(shotbuild.PART_OVERRIDE, raising=False)
    probs = " | ".join(shotbuild.part_problems(REAL, TITLE, SHAPE))
    assert "never floating" in probs and "without pulling" in probs
    assert "no product line that says where it joins" in probs and "≈23% past the left edge" in probs
    assert shotbuild.part_problems(FIXED, TITLE, SHAPE) == []
    flat = {**FIXED, "product": ["Product structure: a compact case; a white ring hinged at the porthole lies folded "
                                 "flat into the back"]}
    assert "does not describe it open" in shotbuild.part_problems(flat, TITLE, SHAPE)[0]
    assert shotbuild.part_problems(flat, TITLE, {**SHAPE, "protrude": 0.01}) == []
    monkeypatch.setenv(shotbuild.PART_OVERRIDE, "1")
    assert shotbuild.part_problems(REAL, TITLE, SHAPE) == []


def test_a_beat_that_moves_the_part_needs_a_direction_lock(monkeypatch):
    monkeypatch.delenv(shotbuild.PART_OVERRIDE, raising=False)
    moving = {**FIXED, "shots": [{"actions": ["(2-5 วิ) her left hand unfolds the ring out from the back"],
                                  "hands": ["left = unfolds the ring; products = the case in right"]}]}
    assert "DIRECTION (critical" in shotbuild.part_problems(moving, TITLE, SHAPE)[-1]
    locked = {**moving, "product": moving["product"] + [
        "DIRECTION (critical — this is how the real product moves): the ring swings out from flat on the back to "
        "standing open, pivoting on its hinge at the porthole's rim"]}
    assert shotbuild.part_problems(locked, TITLE, SHAPE) == []


def test_a_flat_magnet_ring_or_ring_fans_are_not_moving_parts():
    magnet = {"product": ["Product structure: a clear case with ONE white circular magnetic ring on the back"],
              "size": "a phone case", "shots": [{"actions": ["holds it"], "hands": ["right = holds it"]}]}
    assert shotbuild.part_problems(magnet, "เคส Slimcase HyBrid iPhone Duo") == []
    fans = {**magnet, "product": ["Product structure: a glass PC case with five glowing RGB ring case fans"]}
    assert shotbuild.part_problems(fans, "Advice Computer Set Intel i5") == []
    stand = {**magnet, "product": ["Product structure: a grey case with a black kickstand ring"]}
    assert shotbuild.part_problems(stand, "Casing iPhone Duo STANDOUT เคสขาตั้งหมุน 360°")


def test_shots_measures_only_a_device_case_with_a_clean_photo(tmp_path):
    import clipjob
    ref = _ref(tmp_path)
    j = {"product": TITLE, "photo": {"verdict": "clean", "file": ref}}
    assert 0.68 <= clipjob.ref_shape(j, shotbuild)["aspect"] <= 0.76
    assert clipjob.ref_shape({**j, "product": "หัวชาร์จ 90W"}, shotbuild) is None
    assert clipjob.ref_shape({**j, "photo": {"verdict": "card", "file": ref}}, shotbuild) is None
    assert clipjob.ref_shape({**j, "photo": {"verdict": "clean", "file": str(tmp_path / "gone.jpg")}}, shotbuild) is None


def test_the_opening_presenter_line_is_read_too(monkeypatch):
    """caspace-duo: `She is reviewing the tall, slim rectangular … case … ring attached firmly on the back` sat in
    the `presenter` key, the prompt's opening line; fixing product / size / beats alone left it there."""
    monkeypatch.delenv(shotbuild.OUTLINE_OVERRIDE, raising=False)
    monkeypatch.delenv(shotbuild.PART_OVERRIDE, raising=False)
    half = {**FIXED, "presenter": PRESENTER}
    assert "`tall, slim`" in " ".join(shotbuild.outline_problems(half, TITLE, SHAPE))
    assert "opening line says the part sits flat" in " ".join(shotbuild.part_problems(half, TITLE, SHAPE))
    her = {**FIXED, "presenter": "Thai woman, tall, slim build, holding the compact case with its ring standing open"}
    assert shotbuild.outline_problems(her, TITLE, SHAPE) == []
    assert shotbuild.part_problems(her, TITLE, SHAPE) == []


def test_worry_is_not_a_ring():
    calm = {"pitch": "คุณแม่เป็นห่วงลูกน้อย ห่วงใยผิวเด็ก", "product": ["Product structure: a soft baby blanket"],
            "size": "a blanket", "shots": [{"actions": ["holds it"], "hands": ["right = holds it"]}]}
    assert shotbuild.part_problems(calm, "ผ้าห่มเด็ก นุ่ม") == []
