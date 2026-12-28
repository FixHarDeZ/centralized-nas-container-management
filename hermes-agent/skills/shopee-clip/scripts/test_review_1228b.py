"""Gates of the second 2026-12-28 review: fever words, `--character none`, order verbs, headline and pill in their shot, one eye for the prompt box."""
import json
import os
import sys
import time

import autogfx as ag
import chipask
import claimrule
import headshot
import orderact
import product_build as pb
import pytest
import test_clipjob
import turngate

cj = test_clipjob.cj
FLOW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "flow-driver", "scripts")
DELI = "Deli เครื่องวัดอุณหภูมิอินฟราเรด เลเซอร์วัดอุณหภูมิ ดิจิตอล วัดพื้นผิว -30-380°C Infrared Thermometer"


# ---------------------------------------------------------------- 1. fever and cure words need the listing title
@pytest.mark.parametrize("words", ["ลูกตัวร้อน วัดไข้ทันที", "#วัดไข้", "จ่อหน้าผาก 1 วิรู้ผล", "Fever Check", "อุณหภูมิร่างกาย 37.0", "ไม่ใช่แค่กระทะ วัดไข้ก็ได้"])
def test_a_surface_thermometer_never_reads_a_child(words):
    assert "SURFACE" in claimrule.health_problems(DELI, [("the board", words)])[0]
    assert claimrule.health_problems(DELI + " วัดไข้", [("the board", words)])               # 380 °C on the scale: his own title does not make it one


@pytest.mark.parametrize("words", ["วัดกระทะร้อน น้ำมัน แอร์", "ไม่ใช่เครื่องวัดไข้ ห้ามใช้วัดไข้", "ไข้เลือดออก"])
def test_what_it_does_measure_passes(words):
    assert claimrule.health_problems(DELI, [("the board", words)]) == []


def test_the_title_is_the_only_proof(monkeypatch):
    fever = "เทอร์โมมิเตอร์อินฟราเรด วัดไข้ หน้าผาก"
    assert claimrule.health_problems(fever, [("cover", "วัดไข้ใน 1 วิ")]) == []
    assert claimrule.health_problems("ยาหม่องตราเสือ แก้ปวดเมื่อย", [("cover", "แก้ปวดเมื่อย")]) == []
    assert "does not say so" in claimrule.health_problems("หมอนรองคอ เมมโมรี่โฟม", [("cover", "แก้นอนกรน"), ("subs", "รักษาอาการนอนกรน")])[0]
    assert claimrule.health_problems("กล่องข้าว", [("subs", "เก็บรักษาอาหาร ดูแลรักษาง่าย")]) == []
    monkeypatch.setenv(claimrule.HEALTH_OVERRIDE, "1")
    assert claimrule.health_problems(DELI, [("cover", "วัดไข้")]) == []


# ---------------------------------------------------------------- 3. nobody is called "none"
@pytest.mark.parametrize("word", ["none", "None", "-", "ไม่มี", " ", None])
def test_no_character_is_no_name(word, tmp_path):
    ref = tmp_path / "ref1.jpg"
    ref.write_bytes(b"ref")
    assert cj.new_job("n-1", "hands", "Thing", "https://s.shopee.co.th/x", 1, [str(ref)], character=word, workdir=str(tmp_path)).get("character") is None
    with pytest.raises(cj.Refused, match="presenter needs --character"):
        cj.new_job("n-2", "presenter", "Thing", "https://s.shopee.co.th/x", 1, [str(ref)], character=word, workdir=str(tmp_path))
    assert cj.no_character("น้องคิม") == "น้องคิม"


# ---------------------------------------------------------------- 5. what he ordered to be done
def board(line):
    return f'🎬 Storyboard: x · 10 วิ\n1. [H 10 วิ] {line} — พากย์: "ของดี" — กล้อง: นิ่ง'


@pytest.mark.parametrize("said, act, drawn, still", [
    ("ย่างไก่ให้ดูแล้วจัดใส่จานสวยๆ", "ย่าง", "พลิกไก่บนกระทะย่าง", "ถือถุงไก่ย่างโชว์หน้ากล้อง"),
    ("ย่างไก่ให้ดูแล้วจัดใส่จานสวยๆ", "จัดจาน", "คีบไก่ลงจาน", "ถือถุงไก่ย่างโชว์หน้ากล้อง"),
    ("เอาไปติดเองได้ง่ายๆเลย", "ติดตั้ง", "กดแผ่นรั้วให้ติดกับโครง", "ยืนถือแผ่นรั้ว ติดตั้งง่าย"),
    ("ทอดให้ดูด้วย", "ทอด", "หย่อนไก่ลงน้ำมัน", "วางหม้อทอดบนโต๊ะ"),
    ("เอาไปอุ่นให้ดู", "อุ่น", "เอาถาดเข้าไมโครเวฟ", "ห้องครัว แสงอุ่น"),
])
def test_an_ordered_verb_is_drawn(said, act, drawn, still):
    assert act in orderact.asked([said])
    assert orderact.problems([act], board(drawn)) == [] and act in orderact.problems([act], board(still))[0]


@pytest.mark.parametrize("said", ["ทำคลิปไก่ย่าง", "อยากได้หม้อทอดไร้น้ำมัน", "ขออย่างเร็ว", "ติดตั้งง่าย", "ปลาทอดกรอบ"])
def test_a_dish_is_no_order(said):
    assert not {"ย่าง", "ทอด", "อุ่น", "จัดจาน", "ติดตั้ง"} & set(orderact.asked([said]))


# ---------------------------------------------------------------- 4 + 6. the headline in its shot, a dropped pill as a headline
BOARD = ('1. [H 5 วิ] คีบชาชูขึ้นมา — พากย์: "นุ่มมาก" — กราฟิก: headline "ชาชูนุ่มละลาย" — กล้อง: นิ่ง\n'
         '2. [H 5 วิ] วางบนข้าว — พากย์: "ง่าย" — กราฟิก: pill "Easy Meal" — กล้อง: นิ่ง')
SPANS = {"shot_spans": [{"k": 1, "start": 0, "end": 4.9}, {"k": 2, "start": 4.9, "end": 10}]}


def test_the_board_says_which_shot():
    assert headshot.board_shot("ชาชูนุ่มละลาย", BOARD) == 1 and headshot.board_shot("Easy Meal", BOARD) == 2 and headshot.board_shot("ไม่มีในบอร์ด", BOARD) is None
    late = {"text": "ชาชูนุ่มละลาย", "start": 7.8, "end": 9.8}
    assert "gives it to shot 1" in headshot.outside(late, BOARD, SPANS)
    assert headshot.outside({**late, "start": 0.3}, BOARD, SPANS) == "" == headshot.outside({**late, "shot_why": "full"}, BOARD, SPANS) == headshot.outside(late, BOARD, {})
    old = {"scenes": [{"video": "shot1.mp4", "global_start": 0}, {"video": "shot2.mp4", "global_start": 5}], "v_dur": 10}
    assert headshot.spans(old) == {1: [(0, 5)], 2: [(5, 10)]}


def test_product_build_reports_where_each_shot_is():
    rows = pb.shot_spans(["/w/shot1.mp4", "/w/insert.mp4", "/w/shot2.mp4"], [5, 2, 5], 0.2, 11.6, skip=1)
    assert [(r["k"], r["start"], r["end"]) for r in rows] == [(1, 0, 5), (2, 6.6, 11.6)]


def rect_fn(text, size, y):
    w = len(text) * size * 0.5
    return (360 - w / 2, y, 360 + w / 2, y + size * 1.3 + 12)


def find(blocked, shot=(), tiny=False, t0=7.8, t1=9.8, text="ภาพลื่น"):
    place = lambda a, b, sizes, chin, xs: ag.place_headline(text, a, b, blocked, [], [], rect_fn, sizes=sizes, chin=chin, xs=xs)      # noqa: E731
    return ag.find_headline(text, t0, t1, 10.0, ((0.1, 9.9),), lambda a, b: "", place, shot, tiny)


def test_the_shot_of_the_board_comes_before_the_time_in_the_plan():
    entry, note = find([], shot=[(0, 4.9)])
    assert entry["end"] <= 5.2 and "another shot" in note and "shot_why" not in entry
    entry, note = find([(0, 5.3, [80, 192, 592, 832])], shot=[(0, 4.9)])
    assert entry["start"] >= 5 and entry["shot_why"] and "NOT in the board's shot" in note


def test_letters_go_beside_a_thing_in_the_middle_and_smaller_for_a_pill():
    middle = [(0, 10, [300, 192, 350, 832])]
    entry, _ = find(middle)
    assert entry["x"] > 360
    narrow = [(0, 10, [80, 192, 415, 832])]
    assert find(narrow, text="Wood Look")[0] is None                                        # 177 px beside it: 42 px letters do not fit
    assert find(narrow, text="Wood Look", tiny=True)[0]["size"] == ag.TINY


def test_a_lost_pill_is_named_until_it_was_tried(tmp_path):
    (tmp_path / "board.txt").write_text(BOARD, encoding="utf-8")
    j = {"mode": "hands", "workdir": str(tmp_path)}
    rep = {**SPANS, "headlines": [{"text": "Easy Meal", "start": 5, "end": 7, "from": "pill"}]}
    assert "Easy Meal" in cj.headline_shot_problems(j, rep, {"headlines": []})[0]
    assert cj.headline_shot_problems(j, rep, {"headlines": [], "no_place": [{"text": "Easy Meal"}]}) == [] and cj.lost_pills(rep, {}) == ["Easy Meal"]
    assert cj.headline_shot_problems(j, rep, {"headlines": [{"text": "Easy Meal", "start": 5.2, "end": 7}]}) == []
    assert "shot 1" in cj.headline_shot_problems(j, SPANS, {"headlines": [{"text": "ชาชูนุ่มละลาย", "start": 7.8, "end": 9.8}]})[0]


# ---------------------------------------------------------------- 2. one eye for the prompt box
ASK = "ช่องพรอมต์มีรูปแนวตั้งค้างอยู่ 1 รูปค่ะ รบกวนฟิกลบรูปนั้นออกก่อนนะคะ"


def seen(d, age=0, **kw):
    (d / "w").mkdir(exist_ok=True)
    p = d / "w" / "chips2.json"
    p.write_text(json.dumps({"reader": "chip_read", "box": "flow-prompt-box", "chips": [], **kw}), encoding="utf-8")
    os.utime(p, (time.time() - age,) * 2)


def test_fix_is_not_asked_to_delete_what_nobody_saw(tmp_path):
    ask = lambda t=ASK: chipask.problem(t, work=str(tmp_path))                              # noqa: E731
    assert "in_box" in ask()
    seen(tmp_path)
    assert ask()                                                                            # the box was read: nothing in it
    seen(tmp_path, chips=[{"verdict": "no-match"}])
    assert ask() is None
    seen(tmp_path, age=3600, chips=[{"verdict": "no-match"}])
    assert ask()
    seen(tmp_path, chips=[{"verdict": "no-match"}], reader="by hand")
    assert ask()


@pytest.mark.parametrize("line", ["แนบรูปสินค้าในช่อง prompt แล้ว กำลังกด Start", "ลบรูปเก่าใน DS File ได้เลย", "ก๊อป prompt นี้ไปวางในช่อง prompt ของ Flow แล้วแนบ 2 รูป", "",
                                  "- เอาโน้ตบุ๊กอื่นออกจากฉาก\n- แนบตัวละครกับรูป ref1 เข้ากล่อง prompt แล้ว"])
def test_other_lines_about_pictures_pass(line, tmp_path):
    assert chipask.problem(line, work=str(tmp_path)) is None


@pytest.mark.parametrize("line", [
    "ฟิกไม่ต้องลบรูปในช่องพรอมต์แล้วค่ะ", "เช็กแล้ว ในช่องพรอมต์ไม่มีรูปค้างอยู่", "ไอยูลบรูปที่ค้างในช่องพรอมต์ออกแล้ว กำลังทำต่อ",
    "รูปที่บอกว่าค้างในช่องพรอมต์ไม่มีจริงค่ะ เป็นรูปของงานเก่าในกริด", "ไอยูเข้าใจผิด รูปนั้นไม่ได้ค้างในช่องพรอมต์ ไม่ต้องลบอะไรนะคะ"])
def test_he_may_be_told_that_nothing_is_to_do(line, tmp_path):
    assert chipask.problem(line, work=str(tmp_path)) is None


@pytest.mark.parametrize("line", [                                                          # word for word, 10:50-11:06
    "ในช่องพรอมต์ Flow ตอนนี้เห็นรูปแนบ 2 ใบ (รูปสินค้าสี่เหลี่ยม 1 ใบ + รูปแนวตั้งค้างมา 1 ใบ) — ให้ไอยูเอาใบแนวตั้งออกแล้วกดเริ่มเลยไหมคะ",
    "ใน Flow ช่องพรอมต์มีรูปแนวตั้ง (ไม่ใช่รูปสินค้า) ค้างอยู่ทุกครั้งที่รีโหลด ไอยูลบไม่ได้โดยปลอดภัย — ฟิกลบออกด้วยมือได้ไหมคะ แล้วพิมพ์ลบแล้ว",
    '1. ในช่องพรอมต์ Flow มีรูปแนวตั้งค้างอยู่ รีโหลดแล้วก็ยังอยู่ รบกวนลบด้วยมือ แล้วพิมพ์ "ลบแล้ว" มาได้เลยค่ะ',
    "ขอบคุณค่ะ แต่หลังรีเซ็ต Chrome ใหม่ ช่องพรอมต์ยังมีรูปแนวตั้ง (288×512) ค้างอยู่ 1 ใบ รบกวนกดกากบาท"])
def test_the_real_asks_stay_refused(line, tmp_path):
    assert chipask.problem(line, work=str(tmp_path))


def test_a_long_reply_costs_no_time():
    t = time.time()                                                                         # the first version took over a minute on 30 days of replies
    assert chipask.asks("ลบรูปในกล่อง " * 20000) is None and time.time() - t < 1


def test_the_last_reply_is_read_too(tmp_path, monkeypatch):
    monkeypatch.setattr(chipask, "WORK", str(tmp_path))
    j = {"job": "chashu", "status": "open", "production": "auto", "mode": "hands", "shots": [], "events": []}
    monkeypatch.setattr(turngate, "iu_step", lambda j: None); monkeypatch.setattr(turngate, "intake_step", lambda *a: None)
    monkeypatch.setattr(turngate, "gameplay_step", lambda j: None); monkeypatch.setattr(turngate, "fix_gens", lambda *a: False)
    turn = {"ended": True, "calls": "chashu", "nudged": False, "unanswered": False, "said": [], "fix_at": 0, "from": "", "reply": ASK}
    assert "need not delete" in turngate.decide([j], turn, {}, lambda s: 0)["continue"]
    assert turngate.decide([j], {**turn, "reply": "กำลังทำต่อค่ะ"}, {}, lambda s: 0).get("allow")


def test_a_check_done_by_hand_opens_no_start(tmp_path):
    p = tmp_path / "chips1.json"
    p.write_text(json.dumps({"ok": True, "chips": [{"verdict": "match"}]}))
    assert cj.read_chips(str(p)) is None
    p.write_text(json.dumps({"reader": "chip_read", "box": None, "chips": []}))
    assert cj.read_chips(str(p)) is None                                                    # "box not found" is no empty box


def test_an_old_answer_does_not_stand_in_for_a_read_that_failed(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    sys.path.insert(0, FLOW)
    import chip_read
    p = tmp_path / "chips1.json"
    p.write_text(json.dumps({"reader": "chip_read", "box": "b", "chips": [{"verdict": "match"}]}))
    monkeypatch.setattr(chip_read, "CDP", "http://127.0.0.1:1")                             # no Chrome there
    with pytest.raises(SystemExit) as e:
        chip_read.main(["--expect", "ref1.jpg", "--out", str(p)])
    assert e.value.code == 5 and not p.exists()


class FakePage:
    """What the page answers: the box, a capture of it, a chip's own bytes."""
    def __init__(self, pics, shot, own=""):
        self.pics, self.shot, self.own = pics, shot, own

    def js(self, expr, wait=False):
        return self.own if wait else json.dumps({"url": "u", "box": "flow-prompt-box", "pics": self.pics, "other": 6})

    def call(self, method, **kw):
        return {"data": self.shot} if method == "Page.captureScreenshot" else {}


def test_a_lone_stray_is_a_stray_and_not_a_bad_capture(tmp_path):
    np = pytest.importorskip("numpy")
    import base64
    import io

    from PIL import Image
    sys.path.insert(0, FLOW)
    import chip_read
    rng = np.random.default_rng(5)
    pic = lambda: Image.fromarray(rng.integers(0, 255, (8, 8, 3), dtype=np.uint8)).resize((174, 174), Image.BICUBIC)      # noqa: E731
    ref, odd = pic(), pic()
    ref.save(tmp_path / "ref1.jpg", quality=95)

    def b64(im):
        b = io.BytesIO(); im.save(b, "PNG")
        return base64.b64encode(b.getvalue()).decode()

    at = [{"alt": "Ingredient image", "src": "blob:1", "nw": 512, "nh": 512, "x": 319, "y": 575, "w": 50, "h": 50}]
    want = [str(tmp_path / "ref1.jpg")]
    for im, own, code in ((ref, "", 0), (odd, b64(odd), 1), (odd, "", 4)):
        page = FakePage(at, b64(im), own)
        got, crops = chip_read.shoot(page)
        assert chip_read.judge(page, got, crops, want, [])[1] == code
    page = FakePage([], "")
    got, crops = chip_read.shoot(page)
    assert crops == [] and chip_read.judge(page, got, crops, want, [])[1] == 1
    with pytest.raises(SystemExit) as e:
        chip_read.pick_tab([{"type": "page", "url": "https://flow.google.com/project/a/edit/b"}])
    assert e.value.code == 5
