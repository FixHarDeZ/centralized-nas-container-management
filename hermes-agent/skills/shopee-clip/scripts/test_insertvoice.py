"""The words over the 3D insert are on the board and in the prompt before a credit is spent (Fix 2026-12-30)."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boardread  # noqa: E402
import clipjob  # noqa: E402
import insert3d as i3  # noqa: E402
import insertvoice as iv  # noqa: E402
import repeatrule  # noqa: E402

WRENCH = "บล็อกไฟฟ้า บล็อกกระแทกไร้สาย ไร้แปรงถ่าน แรงบิด 950 N.M"
OLD_ICE = "🧊 แทรก 3D 5-6 วิ: เปิดฝาเครื่องดูข้างใน → ไฟเข้ามอเตอร์ → ส่งแรงผ่านชุดเฟือง แรงบิด 950 N.m ตามสเปกร้าน (ภาพจำลอง 0 เครดิต, ทับภาพช่วงที่พูดเรื่องข้างใน ความยาวคลิปเท่าเดิม)"
# dewalit-impact-wrench 2026-12-29, as Fix approved it
DEWALIT = ['น็อตล้อแน่นจนประแจธรรมดาไขไม่ออกอยู่ไหมครับ วันนี้มีตัวนี้ช่วยได้ ไขได้สบายไม่ต้องออกแรงเยอะเลยจริงๆ นะครับ',
           'แค่กดไกเดียว แรงบิด 950 N.M น็อตล้อหลุดเร็วทันใจ มีแบตสองก้อนมาให้ครบ ชุดบล็อกกระแทก 8 ถึง 22 มม. ใช้งานได้ทันที']
A, B = "ไฟวิ่งเข้ามอเตอร์ไร้แปรงถ่าน", "ร้านระบุแรงบิดเก้าร้อยห้าสิบนิวตันเมตร"


def board(lines, ice, head="P 10 วิ"):
    return "🎬 Storyboard: X\n" + "\n".join(f'{k}. [{head}] ถือสินค้า — พากย์: "{ln}" — กล้อง: ดันเข้า' if ln else f"{k}. [{head}] ถือสินค้า — พากย์: (ไม่มีเสียงพูด)"
                                            for k, ln in enumerate(lines, 1)) + "\n✂️ ตัดต่อ: ตัดฉับ\n" + ice + "\n"


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setattr(clipjob, "order_title", lambda j: j["product"])
    monkeypatch.setattr(clipjob, "job_words", lambda j, since, rows=None: list(job_said))
    job_said = []
    j = {"job": "x", "mode": "presenter", "workdir": str(tmp_path), "product": WRENCH, "created": clipjob.iso()}

    def put(text, **kw):
        (tmp_path / "board.txt").write_text(text, encoding="utf-8")
        return clipjob.insert_board_check({**j, **kw})
    put.j, put.said = j, job_said
    return put


def test_the_board_line_brings_its_own_words():
    o = i3.offer(WRENCH, "presenter")
    assert o["ready"] and iv.of_board(o["board_line"]) == [A, B] == iv.phrases("tool", o["facts"])


def test_the_dewalit_board_is_refused_before_a_gen(job):
    with pytest.raises(clipjob.Refused, match="nobody speaks about the inside") as e:
        job(board(DEWALIT, OLD_ICE))
    assert A in str(e.value) and "in the middle of what she says" in str(e.value)
    ice = i3.offer(WRENCH, "presenter")["board_line"]
    with pytest.raises(clipjob.Refused, match="she never says"):                       # the line pasted, her script as it was
        job(board(DEWALIT, ice))
    good = [DEWALIT[0], f"แค่กดไกเดียว น็อตล้อหลุดเร็ว {A} {B} มีแบตสองก้อนมาให้ครบ"]
    assert job(board(good, ice))["scene"] == "tool"
    job.said[:] = [(1.0, "ไม่เอา 3D")]                                                    # his word ends it
    assert job(board(DEWALIT, OLD_ICE))


@pytest.mark.parametrize("lines, ok", [
    ([f"{A} {B} มีแบตสองก้อนมาให้ครบ"], False),                                           # the clip opens on her face
    ([f"น็อตล้อแน่นจนไขไม่ออกใช่ไหม {A} {B}"], False),                                        # and closes on it
    ([f"น็อตล้อแน่นจนไขไม่ออกใช่ไหม {A} แล้วก็ {B} มีแบตสองก้อน"], True),
    ([f"น็อตล้อแน่นจนไขไม่ออกใช่ไหม {A.replace('ไร้', 'ไม่มี')} {B} มีแบตสองก้อน"], False),
    ([f"น็อตล้อแน่นจนไขไม่ออกใช่ไหม {A} ร้านระบุแรงบิด 950 นิวตันเมตร มีแบตสองก้อน"], True),      # the number written in digits
    ([f"น็อตล้อแน่นจนไขไม่ออกใช่ไหม {A}", f"{B} มีแบตสองก้อนมาให้ครบ"], False),                 # one insert lies over one shot
    (["น็อตล้อแน่นจนไขไม่ออกใช่ไหม", f"แค่กดไกเดียว {A} {B} มีแบตสองก้อน"], True)])
def test_where_she_says_them(lines, ok):
    assert (iv.her_line_problem(lines, [A, B]) == "") == ok


def test_hands_voice_stands_on_the_ice_line(job):
    ice = i3.offer(WRENCH, "hands")["board_line"]
    assert job(board(["น็อตแน่นไขไม่ออก", "ใช้งานได้ทันที"], ice, "✋ 6 วิ"), mode="hands")
    with pytest.raises(clipjob.Refused, match="shot 1 and a later shot"):
        job(board(["น็อตแน่นไขไม่ออก", ""], ice, "✋ 6 วิ"), mode="hands")
    with pytest.raises(clipjob.Refused, match="nobody speaks"):
        job(board(["น็อตแน่นไขไม่ออก", "ใช้งานได้ทันที"], OLD_ICE, "✋ 6 วิ"), mode="hands")
    assert job(board(["", ""], ice, "✋ 6 วิ"), mode="hands")                                 # a silent board: its own gate asks for Fix's word


def test_words_of_a_wrong_length_are_refused(job):
    ice = i3.offer(WRENCH, "hands")["board_line"].replace(A, "ข้างในเครื่องมีไฟวิ่งเข้ามอเตอร์แบบไร้แปรงถ่านทนทาน")
    with pytest.raises(clipjob.Refused, match="letters"):
        job(board(["น็อตแน่นไขไม่ออก", "ใช้งานได้ทันที"], ice, "✋ 6 วิ"), mode="hands")


def test_a_number_off_a_photo_quotes_no_wrong_number(job):
    two = "Power Bank 10000mAh / 20000mAh"
    line = i3.offer(two, "hands", given={"mah": 20000})["board_line"]
    assert "สองหมื่น" in line and job(board(["แบตหมดกลางทาง", "พกง่าย"], line, "✋ 6 วิ"), mode="hands", product=two)
    with pytest.raises(clipjob.Refused, match="same --fact"):
        job(board(["แบตหมดกลางทาง", "พกง่าย"], line.split(" — ")[0], "✋ 6 วิ"), mode="hands", product=two)


def test_the_prompt_says_what_the_board_says(job):
    ice = i3.offer(WRENCH, "presenter")["board_line"]
    good = [DEWALIT[0], f"แค่กดไกเดียว น็อตล้อหลุดเร็ว {A} {B} มีแบตสองก้อนมาให้ครบ"]
    job(board(good, ice))
    assert clipjob.insert_spec_problems(job.j, {"shots": [{"vo": v} for v in good]}) == []
    assert "she never says" in clipjob.insert_spec_problems(job.j, {"shots": [{"vo": v} for v in DEWALIT]})[0]
    with open(os.path.join(job.j["workdir"], "board.txt"), "w", encoding="utf-8") as f:
        f.write(board(DEWALIT, OLD_ICE))
    assert "correct the board first" in clipjob.insert_spec_problems(job.j, {"shots": [{"vo": v} for v in DEWALIT]})[0]
    assert clipjob.insert_spec_problems({**job.j, "mode": "hands"}, {}) == []
    job.said[:] = [(1.0, "ตัดท่อน 3D ออก")]
    assert clipjob.insert_spec_problems(job.j, {"shots": [{"vo": v} for v in DEWALIT]}) == []


SCENES = [("chip", {"model": m}) for m in i3.CPUS] + [
    ("psu", {"watts": 750}), ("psu", {"watts": 1000, "eff": "80 PLUS Gold"}), ("psu", {"watts": 850, "eff": "Cybenetics Platinum"}), ("powerbank", {"mah": 20000}),
    ("powerbank", {"mah": 10000, "ports": [["USB-C", 20]]}), ("ssd", {"gb": 1000, "pcie": "4.0"}), ("ssd", {"gb": 500}), ("monitor", {"hz": 200, "panel": "IPS"}),
    ("monitor", {"hz": 144}), ("charger", {"out_w": 67}), ("charger", {"out_w": 100, "gan": True, "usb_c": 4, "usb_a": 2}), ("gpu", {"vram_gb": 12}),
    ("hdd", {"gb": 2000}), ("hdd", {"gb": 8000, "internal": True, "sata": True}), ("flash", {"gb": 1000, "ssd": True}), ("flash", {"gb": 64, "body": "microsd"}),
    ("tool", {"nm": 4580, "brushless": True}), ("tool", {"volt": 3.6}), ("fan", {"inch": 16}), ("handfan", {}), ("handfan", {"ms": 11}), ("mainboard", {"ddr": 5}),
    ("pcset", {"cpu": "Core i5-14400F", "gpu": "RTX 5060 Ti"}), ("pcset", {"cpu": "Core i5-14400F"}), ("turbine", {"body": "dryer"}), ("turbine", {"body": "blower"}),
    ("turbine", {"body": "carpet"}), ("turbine", {"body": "stick"}), ("watch", {}), ("watch", {"days": 10}), ("handheld", {}), ("notebook", {}), ("notebook", {"ram_gb": 16})]


@pytest.mark.parametrize("scene, facts", SCENES)
def test_every_scene_has_words_that_fit(scene, facts):
    said = iv.phrases(scene, facts)
    n = sum(len(iv.letters(p)) for p in said)
    assert iv.TOTAL[0] <= n <= iv.TOTAL[1], (n, said)
    assert len(said) == min(2, len(i3.scene_steps(scene, facts))) or scene in ("tool", "flash")
    assert not any(c.isdigit() for p in said for c in p) and all(len(iv.letters(p)) <= 45 for p in said)


def test_all_scenes_are_covered():
    assert {s for s, _ in SCENES} == set(i3.SCENES)


def test_readers_of_the_board():
    text = board(["พัดลมเล็กลมไม่ถึง", "ลมแรงทุกมุม"], '🧊 แทรก 3D: เปิดฝา → ลม — พากย์: "มอเตอร์หมุน" / "ลมพุ่งออก"', "✋ 6 วิ")
    assert boardread.insert(text) == ["มอเตอร์หมุน", "ลมพุ่งออก"]
    assert boardread.voice(text) == ["พัดลมเล็กลมไม่ถึง", "ลมแรงทุกมุม", "มอเตอร์หมุน", "ลมพุ่งออก"] and boardread.drawn(text) == []
    own = text.replace(' — พากย์: "มอเตอร์หมุน" / "ลมพุ่งออก"', '\nพากย์ช่วง 3D: "มอเตอร์หมุน" / "ลมพุ่งออก"')              # asrock-b760m 12-27
    assert boardread.insert(own) == ["มอเตอร์หมุน", "ลมพุ่งออก"]
    assert boardread.insert("🧊❓ ใส่ท่อน 3D ได้") == [] and repeatrule.own_voice(text) == ["พัดลมเล็กลมไม่ถึง", "ลมแรงทุกมุม"]
