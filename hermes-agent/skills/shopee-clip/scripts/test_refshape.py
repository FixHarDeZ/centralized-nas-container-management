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


@pytest.fixture
def cj(tmp_path, monkeypatch):
    import clipjob
    for k in ("DIR", "WORK"):
        (tmp_path / k).mkdir()
        monkeypatch.setattr(clipjob, k, str(tmp_path / k))
    monkeypatch.setenv("CLIPJOB_LOOK_OK", "1")
    monkeypatch.setattr(clipjob, "PLATE_TRIAL", False)
    monkeypatch.delenv(clipjob.SQUAT_OVERRIDE, raising=False)
    return clipjob


def _squat_job(cj, tmp_path, mode="presenter", model=None, product=TITLE):
    ref = _ref(tmp_path)
    j = cj.new_job("sq-1", mode, product, "https://s.shopee.co.th/x", 1, [ref], character="น้องมิ้นท์", model=model)
    j["photo"] = {"verdict": "clean", "file": ref}
    return j


def test_a_squat_case_in_a_hand_gets_lite_buttons_only(cj, tmp_path):
    """Fix 2026-12-18: "แบบแคบลง Omni 360p บังคับ graphic ล้วน Lite ถือได้"."""
    q = cj.approval_question(_squat_job(cj, tmp_path))
    assert len(q["choices"]) == 2 and all("Lite" in c for c in q["choices"]) and "graphic ล้วน" in q["question"]
    for j in (_squat_job(cj, tmp_path, "product"), _squat_job(cj, tmp_path, product="หัวชาร์จ 90W")):
        q = cj.approval_question(j)
        assert len(q["choices"]) == 4 and "graphic ล้วน" not in q["question"]


def test_a_squat_board_for_omni_is_refused(cj, tmp_path, monkeypatch):
    j = _squat_job(cj, tmp_path)
    cj.squat_board_check(j)
    cj.squat_board_check(j, "lite")
    for m in cj.OMNI:
        with pytest.raises(cj.Refused, match="--mode product"):
            cj.squat_board_check(j, m)
    # over 8 s = no Lite button left; the same seconds the question prices (board line, else the order's length)
    for long in ({**j, "shots": [], "order": {"seconds": 10}}, {**j, "shots": [{**j["shots"][0], "seconds": 10}]}):
        assert not any("Lite" in c for c in cj.approval_question(long)["choices"])
        with pytest.raises(cj.Refused, match="Lite only"):
            cj.squat_board_check(long)
    cj.squat_board_check({**j, "mode": "product"}, "omni360")
    monkeypatch.setenv(cj.SQUAT_OVERRIDE, "1")
    cj.squat_board_check(j, "omni360")


def test_no_path_puts_a_hand_held_squat_case_on_omni(cj, tmp_path):
    j = _squat_job(cj, tmp_path, model="omni360")
    with pytest.raises(cj.Refused, match=r"clipjob\.py model sq-1 lite"):
        cj.squat_model_check(j, 1)
    with pytest.raises(cj.Refused, match="Lite only"):
        cj.set_model(j, "omni360")
    cj.set_production(j, "prompt")                                      # 📝 defaults to Omni 360p everywhere else
    assert cj.shot_model(j["shots"][0]) == "lite" and j["model"] == "lite"
    cj.squat_model_check(j, 1)
    p = _squat_job(cj, tmp_path, "product", model="omni360")
    cj.squat_model_check(p, 1)
    cj.set_production(p, "prompt")
    assert cj.shot_model(p["shots"][0]) == "omni360"


def test_new_opens_a_hand_held_squat_case_on_lite(cj, tmp_path, capsys):
    wd = tmp_path / "wd"
    wd.mkdir()
    ref = _ref(wd)
    assert cj.main(["intake", "sq-2", "--product", TITLE, "--workdir", str(wd)]) == 0
    old = cj.load("sq-2")
    old["photo"] = {"verdict": "clean", "file": ref}
    args = ["new", "sq-2", "--mode", "hands", "--product", TITLE, "--link", "https://s.shopee.co.th/x", "--shots", "1",
            "--ref", ref, "--workdir", str(wd)]
    gate, cj.board_gate = cj.board_gate, lambda old, mode: {"answer": "clarify: ผ่าน + ฟิกกดเอง 📝", "answer_at": cj.iso()}
    try:
        cj.save(old)
        assert cj.main([*args, "--model", "omni360"]) == 1
        assert cj.main(args) == 0, capsys.readouterr()
    finally:
        cj.board_gate = gate
    j = cj.load("sq-2")
    assert j["production"] == "prompt" and cj.shot_model(j["shots"][0]) == "lite"


MOFT = "ลองดู MOFT Snap MOVAS ™ เคส iPhone แบบโมดูลาร์สําหรับ iPhone Duo+Adaptive Glass Ar Hd+ ตัวป้องกันหน้าจอสําหรับ iPhone Duo"


@pytest.mark.parametrize("title,hit", [
    (MOFT, True), (TITLE, True), ("[BUY 1 GET 1 GIFT][NEW] เคส Galaxy ZFold8 Slimcase Duo - บาง 1.0 มม.", True), ("เคส Samsung Galaxy Z Flip7 ใส", True),
    ("Case for Pixel 10 Pro Fold", True), ("เคส OPPO Find N5", True), ("เคสมือถือจอพับ Huawei Mate X6", True), ("Honor Magic V5 case", True), ("vivo X Fold5 เคสหนัง", True),
    ("เคสฝาพับ iPhone 17 Pro Max", False), ("Flip cover case Samsung Galaxy A56", False), ("Samsung Galaxy Flip Cover S26", False), ("เคส iPhone 17 Slimcase Duo", False),
    ("เคส iPhone 18 / 17 / 16 Series SLIMCASE", False), ("เคส iPad ขาตั้งพับได้", False), ("เคส Retroid Pocket Duo", False), ("Samsung Galaxy Z Fold8 512GB", False),
    ("ฟิล์มกระจก iPhone Duo", False), ("iPhone Fold case stand", False), ("เคสคอม RAZER", False)])
def test_a_foldable_is_read_off_the_title_of_its_case(cj, title, hit):
    assert bool(cj.foldable_case({"product": title})) == hit


def test_a_foldable_case_without_a_clean_picture_is_lite_by_its_title(cj, tmp_path, monkeypatch):
    """moft-movas 2026-12-27: the only picture was an ad card, never measured; the buttons sold Omni, 16 credits, cancelled."""
    j = _squat_job(cj, tmp_path, product=MOFT)
    j["photo"] = {"verdict": "card", "file": j["photo"]["file"]}
    j["order"] = {"mode": "presenter", "seconds": 10}
    assert cj.squat_hold(j) == "iPhone Duo"
    q = cj.approval_question(j)
    assert len(q["choices"]) == 2 and all("Lite" in c for c in q["choices"])
    for m in cj.OMNI:
        with pytest.raises(cj.Refused, match="its title says iPhone Duo"):
            cj.squat_board_check(j, m)
        with pytest.raises(cj.Refused, match="Lite only"):
            cj.set_model(j, m)
    wd = tmp_path / "moft"
    wd.mkdir()
    k = {**j, "shots": [], "workdir": str(wd)}
    (wd / "board.txt").write_text("[🧑 10 วิ] x\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="8 s shots"):
        cj.squat_board_check(k)                                         # the 10 s he ordered is an Omni length
    monkeypatch.setattr(cj, "board_seconds", lambda _: [8])
    cj.squat_board_check(k)
    cj.length_board_check(k)
    cj.set_production(j, "prompt")
    assert cj.shot_model(j["shots"][0]) == "lite"
    p = _squat_job(cj, tmp_path, "product", model="omni360", product=MOFT)
    p["photo"] = j["photo"]
    cj.squat_model_check(p, 1)
    monkeypatch.setenv(cj.SQUAT_OVERRIDE, "1")
    cj.squat_board_check(j, "omni360")


def test_a_measured_outline_wins_over_the_title_and_ius_short_name_is_no_way_round(cj, tmp_path, monkeypatch):
    j = _squat_job(cj, tmp_path, product="เคส Galaxy Z Flip7")
    monkeypatch.setattr(cj, "ref_shape", lambda *_: {"aspect": 0.48})
    assert cj.squat_hold(j) is None                                     # open and tall: Omni draws it right
    monkeypatch.setattr(cj, "ref_shape", lambda *_: None)
    monkeypatch.setattr(cj, "order_title", lambda _: MOFT)
    assert cj.squat_hold({**j, "product": "MOFT Snap MOVAS"}) == "iPhone Duo"
    assert cj.squat_hold({"mode": "presenter", "product": "MOFT Snap MOVAS"}) == "iPhone Duo"


def test_a_fixed_ring_or_grip_on_a_tool_is_no_moving_part_and_a_refusal_names_the_word(monkeypatch):
    """matikaili-wrench-graphic 2026-12-19: three refusals in a row on this outline, none said which word."""
    monkeypatch.delenv(shotbuild.PART_OVERRIDE, raising=False)
    tool = {"shape": "front to rear: a short silver pin, a stepped gunmetal collar with rings, a longer glossy teal barrel, a black "
                     "ribbed section with a thin teal trim ring, then a glossy teal finger grip at an angle under the rear body",
            "product": ["Product structure: ONE teal tool standing on the plinth, a black ring round its middle"],
            "size": "palm-sized", "shots": [{"actions": ["the camera pushes in"]}]}
    assert shotbuild.part_problems(tool, "Matikaili ประแจกระแทกไร้สาย") == []
    real = {**tool, "product": ["ONE tape with a black lanyard"]}
    assert "`lanyard` in product line 1" in shotbuild.part_problems(real, "HYUNDAI ประแจ")[-1]
    phone = {**tool, "shape": "", "product": ["ONE phone case with a finger grip on the back"]}
    assert "`finger grip` in product line 1" in shotbuild.part_problems(phone, "เคส iPhone Duo")[-1]
    # a case's ring holder is often called a metal ring: still a moving part
    metal = {**tool, "shape": "", "product": ["ONE phone case, a metal ring standing open"]}
    assert shotbuild.part_problems(metal, "เคส iPhone Duo")
    trim = {**tool, "shape": "", "product": ["ONE power bank standing upright with a thin trim ring round the lens"]}
    assert shotbuild.part_problems(trim, "พาวเวอร์แบงค์") == []
