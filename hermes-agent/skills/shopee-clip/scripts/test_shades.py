"""shades.py: the set trigger, sampling, names and the prompt lock (synthetic images, no OCR model)."""
import importlib.util
import json
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("shades", os.path.join(HERE, "shades.py"))
sh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sh)

# moleculogy-lipmask-2's measured caps (ref1.jpg, band 0.75-0.95)
MOLECULOGY = [(172, 55, 79), (105, 55, 62), (190, 76, 112), (191, 78, 103), (163, 49, 89), (151, 49, 48), (115, 41, 72)]


def test_the_trigger_wants_a_set_not_a_colour_choice():
    assert sh.count("Moleculogy [Set 7 สี] Lip Mask") == 7
    assert sh.count("ลิปมาส์ก เซต 7 สี (ลิปมาส์กกันแดด)") == 7
    assert sh.count("รูป 3 (สวอช 7 เฉด)") == 7
    assert sh.count("SEVEN soft lip-mask tubes numbered 01 to 07") == 7
    assert sh.count("a palette of twelve shades") == 12
    # past titles that are a colour CHOICE of one item (clip-log 2026-12-04) — none may trigger
    for t in ["YUEDPAO Ribbed Cami Bra เสื้อสายเดี่ยวมีบราในตัว (6 สี)",
              "Yuedpao Sweat Pants Quiet Classic Collection กางเกงวอร์มขายาว (5 สี)",
              "ชุดนอนเซ็กซี่ ชุดนอนลูกไม้ รุ่น 2235 (ฟรีไซส์, 2 สี)",
              "ชุดนอนเซ็กซี่ 327 (ชุดนอนลูกไม้สีฟ้าอ่อน ดีเทลหลังผูกโบว์)", "เซต 2 สี"]:
        assert sh.count(t) is None, t


def test_the_moleculogy_set_gets_seven_distinct_names_and_its_extremes():
    names = sh.name_set(MOLECULOGY)
    assert len(set(names)) == 7
    assert "darkest" in names[1] and "wine" in names[1]          # 02 = the darkest (Fix's corrected list)
    assert "plum" in names[6] and "red" in names[5]


def test_sample_reads_the_lower_part_of_each_item():
    im = Image.new("RGB", (300, 200), "white")
    d = ImageDraw.Draw(im)
    for x, cap in ((50, (200, 40, 60)), (150, (110, 50, 60)), (250, (150, 50, 50))):
        d.rectangle((x - 20, 40, x + 20, 140), fill=(20, 20, 20))      # black top of the tube
        d.rectangle((x - 20, 140, x + 20, 180), fill=cap)              # its shade cap
    t = sh.table(im, {1: 50, 2: 150, 3: 250})
    assert [s["rgb"] for s in t] == [[200, 40, 60], [110, 50, 60], [150, 50, 50]]
    assert [s["num"] for s in t] == ["01", "02", "03"] and t[0]["hex"] == "#c8283c"
    assert sh.sample(Image.new("RGB", (50, 50), "white"), 25) is None


def test_the_lock_block_satisfies_its_own_check_and_a_corrected_name_must_follow():
    shades = [{"num": f"{i + 1:02d}", "name": n} for i, n in enumerate(sh.name_set(MOLECULOGY))]
    block = sh.lock_block(shades)
    assert sh.lock_problems("intro\n" + block, shades) == []
    assert sh.lock_problems("no lock here", shades) == ["no 'SHADE COLOUR LOCK' block"]
    shades[2]["name"] = "bright rosy pink"                          # Fix corrected 03 on the board
    assert sh.lock_problems(block, shades) == ["missing 03 = bright rosy pink"]
    assert "03=bright rosy pink" in sh.board_line(shades)


def test_set_records_fix_s_correction(tmp_path):
    p = tmp_path / "shades.json"
    p.write_text(json.dumps({"n": 2, "shades": [{"num": "01", "name": "red"}, {"num": "02", "name": "plum"}]}))
    assert sh.main(["set", str(p), '02="deep plum"']) == 0
    assert json.loads(p.read_text())["shades"][1] == {"num": "02", "name": "deep plum", "fixed_by": "Fix"}


def test_the_clip_prompt_template_names_the_lock_and_the_script():
    with open(os.path.join(HERE, "..", "templates", "clip-prompt.md"), encoding="utf-8") as f:
        tpl = f.read()
    assert sh.LOCK_HEAD in tpl and "shades.py scan" in tpl and "shades.py lock" in tpl
