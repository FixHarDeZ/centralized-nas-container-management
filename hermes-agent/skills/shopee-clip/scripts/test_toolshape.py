"""toolshape.py: a tool's spec carries its outline, never the category's or the ad card's. Real specs of 2026-12-19."""
import json

import pytest
import toolshape as t

NAIL = "ปืนยิงตะปูแรงดันสูง Matikaili 10MM"
SHAPE = ("front to rear: a thin steel pin, a short black ribbed cylinder, a long straight teal barrel with a black ribbed ring round "
         "its middle, then a curved teal grip at an angle below the rear end, about a third as long as the barrel")
GUN = {"set": "a construction site", "size": "a compact nail gun that fits in one hand, about as long as her forearm",
       "product": ["Product structure (keep exact): a powder-actuated nail gun, teal and black body, a black nailer head at the front, a "
                   "trigger grip at the rear, the red 10MM figure printed on the body faces the camera"],
       "shots": [{"actions": ["(0-4 วิ) he holds the nail gun"], "hands": ["right = holding the nail gun"], "vo": "ปืนยิงตะปูตัวนี้"}]}
GOOD = {"set": "a construction site", "size": "about as long as his forearm", "shape": SHAPE,
        "product": ["Product structure (keep exact): the long teal barrel tool, teal and black"],
        "shots": [{"actions": ["(0-4 วิ) he holds the long teal barrel tool"], "hands": ["right = the tool"], "vo": "ปืนยิงตะปูตัวนี้"}]}


@pytest.mark.parametrize("title,tool", [
    (NAIL, True), ("Matikaili ประแจไฟฟ้าไร้สาย 3in1 4580N.m", True), ("Markura 21V เครื่องเป่าลมพกพา", True),
    ("Decker สว่านไร้สาย 2/3 ระบบ แบต 2 ก้อน", True), ("ไขควงไฟฟ้าไร้สาย ชุด 47 ชิ้น", True),
    ("Matikaili 21V cordless impact wrench set", True), ("HYUNDAI คีมปั๊มน้ำ อเนกประสงค์ 7-12 นิ้ว", True),
    ("Deli กล่องเครื่องมือ กล่องใส่เครื่องมือช่าง Toolbox", False), ("ที่จับกล่องสปริงสีดำ ใช้ได้กับกล่องเครื่องมือ", False),
    ("ชุดบล็อก 12 ชิ้น ประแจ 1/2 นิ้ว CR-V พร้อมกล่องเก็บ", False), ("Zentor กระเป๋าเครื่องมือ 16 นิ้ว Tool bag", False),
    ("แปรงขัดพื้นด้ามยืดหดได้", False), ("PUMPKIN ชุดกระเป๋าคาดเอวช่างและเข็มขัดพยุงหลัง", False), ("Baseus Power Bank", False), (None, False)])
def test_which_titles_are_a_tool(title, tool):
    assert t.is_tool(title) is tool


def test_the_nailgun_spec_is_refused_on_all_three_counts():
    p = t.problems(GUN, NAIL, card=True, env={})
    assert len(p) == 3 and "needs `shape`" in p[0] and "`nail gun` / `nailer`" in p[1] and "`10MM`" in p[2]
    assert t.SHAPE_Q in p[0]
    assert len(t.problems(GUN, NAIL, card=False, env={})) == 2          # a clean photo: a print may be real
    assert t.problems(GUN, NAIL, card=True, env={"SHAPE_OK": "1", "PRINT_OK": "1"}) == []


def test_a_shape_in_words_passes_and_the_thai_line_keeps_the_name():
    assert t.problems(GOOD, NAIL, card=True, env={}) == []
    assert t.problems(GUN, "Baseus Power Bank 10MM", card=True, env={}) == []             # not a tool
    real = {**GOOD, "shape": "front to rear: a blunt black nose, a straight nail magazine as long as the body under it, then a grip at an "
                             "angle below the rear"}
    real["product"] = ["a cordless nail gun"]
    assert t.problems(real, NAIL, card=True, env={}) == []                                # a magazine really there


@pytest.mark.parametrize("shape,miss", [
    ("", "missing"), (SHAPE.replace("a third", "1/3"), "digits"), ("a teal tool about twice as long as wide, at the front", "fewer than 3"),
    ("a black tip, a teal barrel twice as long, a rubber handle", "where a part sits"),
    ("front: a black tip, a teal barrel, a rubber handle at the rear", "measured against")])
def test_what_a_shape_line_must_have(shape, miss):
    assert any(miss in w for w in t.shape_why(shape))


def test_the_shape_goes_first_in_the_product_block():
    import shotbuild
    spec = {**GOOD, "pitch": "ป", "presenter": "The presenter is the attached character chip"}
    txt = shotbuild.build(spec, 1, 1, "presenter", card=True)
    assert t.SHAPE_HEAD + SHAPE + "." in txt and txt.index(t.SHAPE_HEAD) < txt.index("Product structure")
    assert shotbuild.style_word_hits(txt) == []
    assert t.SHAPE_HEAD not in shotbuild.build({k: v for k, v in json.loads(json.dumps(spec)).items() if k != "shape"}, 1, 1, "presenter")


# matikaili-wrench-graphic 2026-12-19: `shape` was right, `cordless impact wrench` in the product lines won
WRENCH = "Matikaili ประแจกระแทกไร้สาย"
WSHAPE = ("front to rear: a short silver square-drive pin, a stepped gunmetal collar with grooves, a longer glossy teal barrel, a black "
          "ribbed section with a thin teal trim band, then a glossy teal rear handle at an angle under the rear body, about two-thirds "
          "as long as the barrel, ending in a short rounded teal cap")
WSPEC = {"set": "a garage", "size": "about as long as a forearm", "shape": WSHAPE,
         "product": ["Product structure (keep exact): ONE single cordless impact wrench, one front square drive chuck, one rear battery end"],
         "shots": [{"actions": ["(0-4 วิ) the tool turns a wheel nut"], "hands": [], "vo": "ประแจไฟฟ้าไร้สาย"}]}


def test_impact_wrench_needs_a_battery_foot_in_the_shape():
    p = t.problems(WSPEC, WRENCH, env={})
    assert len(p) == 1 and "`cordless impact wrench`" in p[0] and "no battery pack or cord" in p[0]
    assert t.problems({**WSPEC, "product": ["ONE long teal barrel tool"]}, WRENCH, env={}) == []
    pistol = WSHAPE.replace("a short rounded teal cap", "a wide battery pack")
    assert t.problems({**WSPEC, "shape": pistol}, WRENCH, env={}) == []


@pytest.mark.parametrize("title,word", [
    ("HYUNDAI ประแจปากปรับได้ 6-12 นิ้ว", "adjustable wrench"), ("HYUNDAI ประแจลูกบิดสองทาง", "ratchet wrench"),
    ("ดอกสว่านเจาะเหล็ก", "drill bit"), ("ดอกสว่านเจาะเหล็ก", "drill")])
def test_hand_tools_and_bits_keep_their_name(title, word):
    assert t.problems({**WSPEC, "product": [f"one {word}"]}, title, env={}) == []
