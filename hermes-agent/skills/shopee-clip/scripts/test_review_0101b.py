"""Proposals 3-6 of the 2027-01-01 review: where a sub breaks, numbers as digits, «ลองใช้มาเองแล้ว» (late subs: gameplay-clips test_vo_split.py)."""
import types

import hookrule as hr
import linebreak
import post_presenter as pp
import pytest
import test_clipjob
import thainum as tn
from test_review_1226 import db, home  # noqa: F401

cj = test_clipjob.cj


# ---------------------------------------------------------------- where a sub breaks (the lines that went out 12-28 … 12-31)
def shown(texts, title=""):
    pytest.importorskip("pythainlp"); pytest.importorskip("PIL")
    pp.TITLE[0] = title
    try:
        phr = [{"text": t, "status": "matched", "t0": i * 2.0, "t1": i * 2.0 + 1.9} for i, t in enumerate(texts)]
        return [" / ".join(e["lines"]) for e in pp.build_events(pp.glue_kept(pp.glue_connectors(pp.glue_numbers(phr, tn.values(title)))))]
    finally:
        pp.TITLE[0] = ""


@pytest.mark.parametrize("text,want", [
    ("เขย่าแล้วมีเสียงกรุ๊งกริ๊งน่ารัก", "เขย่าแล้วมีเสียง / กรุ๊งกริ๊งน่ารัก"), ("มีปุ่มนูนที่ยอดหัวให้ลูกกัดได้", "มีปุ่มนูนที่ยอดหัว / ให้ลูกกัดได้"),
    ("ใส่กระเป๋าผ้าหนาซิปใบนี้เลย", "ใส่กระเป๋าผ้าหนา / ซิปใบนี้เลย"), ("แก้วหัดดื่มหลอดเอียงใบนี้มีหูจับสองข้างถนัดมือ", "แก้วหัดดื่มหลอดเอียงใบนี้ / มีหูจับสองข้างถนัดมือ"),
    ("ไม้จิ้มฟันแบบพกพามีกล่องใส่", "ไม้จิ้มฟันแบบพกพา / มีกล่องใส่"), ("ผ้ากันเปื้อนลายแมวตัวนี้กันน้ำ", "ผ้ากันเปื้อน / ลายแมวตัวนี้กันน้ำ"),
    ("มีที่ใส่ขวดนมกับผ้าอ้อมแยกกัน", "มีที่ใส่ขวดนม / กับผ้าอ้อมแยกกัน"), ("มี 2 ขนาด 900 กับ 1200 มล.", "มี 2 ขนาด / 900 กับ 1200 มล."),
    # these were right and stay
    ("ของสำคัญในบ้านเก็บไม่เป็นที่กลัวหาย", "ของสำคัญในบ้าน / เก็บไม่เป็นที่กลัวหาย"), ("สายชาร์จพันกันเต็มโต๊ะตลอดเลยค่ะ", "สายชาร์จพันกัน / เต็มโต๊ะตลอดเลยค่ะ"),
    ("พกติดกระเป๋าได้สะดวกค่ะ", "พกติดกระเป๋า / ได้สะดวกค่ะ"), ("ยังต้องปลุกลูกมาวัดไข้อยู่หรือเปล่า", "ยังต้องปลุกลูกมา / วัดไข้อยู่หรือเปล่า")])
def test_a_sub_breaks_where_a_reader_breathes(text, want):
    assert shown([text]) == [want]


def test_a_name_of_the_title_stays_in_one_piece():
    title = "Haier เครื่องโกนหนวดไฟฟ้า HD21"
    assert shown(["ผ้ากันเปื้อนลายแมวตัวนี้กันน้ำ"], "ผ้ากันเปื้อนลายแมวน่ารัก กันน้ำ") == ["ผ้ากันเปื้อนลายแมว / ตัวนี้กันน้ำ"]
    assert shown(["เดินทางพกเครื่องโกนหนวดไฮเออร์ตัวนี้เลยครับ"], title) == ["เดินทางพกเครื่องโกนหนวด / ไฮเออร์ตัวนี้เลยครับ"]


def test_a_number_takes_the_word_before_it_along():
    assert shown(["ไม่ต้องสัมผัส", "ค่าขึ้นใน", "0.5 วินาที"])[-1] == "ค่าขึ้นใน 0.5 วินาที"
    assert tn.keep_together("ชุดบล็อกกระแทก 8", "22 มม. ใช้งานได้") and tn.keep_together("หลอดเอียงใบ", "นี้มีหูจับ")
    assert not tn.keep_together("ใส่ DDR5", "4 ช่อง") and not tn.keep_together("ลองดู", "ตัวนี้เลย")


def test_a_cut_inside_a_word_costs_most():
    known = {"มี", "เสีย", "เสียง", "น่ารัก"}
    assert linebreak.penalty(["มี", "เสีย", "งกรุ๊งกริ๊ง"], 2, known) == linebreak.WORST
    assert linebreak.penalty(["กล่อง", "มี", "เสียง"], 1, known | {"กล่อง"}) == linebreak.GOOD


# ---------------------------------------------------------------- numbers as digits
@pytest.mark.parametrize("text,known,want", [
    ("แรงดูดหมื่นสี่", (), "แรงดูด 14,000"), ("แรงดูดหมื่นสี่ ตีฝุ่น", (), "แรงดูด 14,000 ตีฝุ่น"), ("กรองเฮป้าสิบสาม", (), "กรอง HEPA 13"),
    ("กรองเฮป้าสิบสามปรับออโต้", (), "กรอง HEPA 13 ปรับออโต้"), ("ลอยตัวสามมิติ", (), "ลอยตัว 3 มิติ"), ("แรงดูดพันห้า", {1500}, "แรงดูด 1,500"),
    ("แรงดูดพันห้า", (), "แรงดูดพันห้า"), ("พันสองรอบ", (), "พันสองรอบ"), ("ราคาสองหมื่นห้า", (), "ราคาสองหมื่นห้า"), ("กรองเฮป้าแท้", (), "กรองเฮป้าแท้")])
def test_spoken_numbers_show_as_digits(text, known, want):
    pytest.importorskip("pythainlp")
    assert tn.display_numbers(text, known) == want


def test_the_number_gate_reads_the_short_form():
    """It read หมื่นสี่ as 10,004 and would have refused the right sub beside it."""
    assert tn.values("แรงดูดหมื่นสี่") == {14000} and tn.say_sub_mismatch("แรงดูดหมื่นสี่", "แรงดูด 14,000Pa") is None
    assert tn.say_sub_mismatch("แรงดูดหมื่นสี่", "แรงดูด 15,000Pa")


# ---------------------------------------------------------------- «ลองใช้มาเองแล้ว»
@pytest.mark.parametrize("text", ["เราลองใช้กระเป๋าเป้ตัวนี้มาเองแล้วค่ะ", "กระเป๋าเป้เด็ก รีวิวใช้เองจริง", "ผมใช้เองทุกวัน", "หนูใช้มาหลายเดือนแล้ว", "ลองแล้วเรื่องตัดเสียงนี่จัดจริงนะ"])
def test_a_claim_of_own_use_is_read(text):
    assert hr.own_use(text) and hr.own_use_problems([("caption", text)])


@pytest.mark.parametrize("text", ["ถุงมือใช้แล้วทิ้ง", "มือ+สินค้า ลองใช้ให้ดู (ไม่เห็นหน้า)", "ใครเคยลองใช้ตัวนี้มาแล้วบ้าง", "ใครเคยลองใช้ไม้แคะหูแบบนี้บ้างคะ", "รีวิวถ่ายเอง", "เด็กใช้เองได้",
                                  "เพื่อนๆ ลองแล้วมาบอกกันหน่อย", "ซื้อมาแล้วผิดหวังทุกที", "จอเกมที่ใช้อยู่ตอนนี้", "ใช้กับเครื่องของเราค่ะ", "วันนี้เลยลองรถขาไถคันนี้ดู", "แม่ใช้เองได้ง่าย"])
def test_other_words_about_use_pass(text):
    assert not hr.own_use(text)


JET = "Stokke JetKids BackPack กระเป๋าเป้สำหรับเด็ก"
LINK = "https://s.shopee.co.th/5LEgHMOLmH"


def jetkids(home, *typed):
    t = cj.now() - 3600
    j = {**cj.intake_job("jet-1", JET, mode="presenter"), "link": LINK, "created": cj.iso(t), "started": cj.iso(t)}
    cj.save(j)
    db(home / "state.db", [(t - 30, "user", f"ลองดู {JET} รีวิวใช้เองจริง ในราคา ฿4,490 ที่ Shopee {LINK}\n{typed[0] if typed else 'ทำคลิป shopee'}", None),
                           *((t + 60 + i, "user", x, None) for i, x in enumerate(typed[1:]))])
    return j


def caption(text):
    return types.SimpleNamespace(caption=text, post_hook="", comment="", cover="")


def test_deliver_refuses_it_in_the_caption(home):
    j = jetkids(home)                                                            # the seller's own share text is not Fix's word
    assert "รีวิวใช้เอง" in cj.own_use_deliver_problems(j, caption("เป้เด็ก รีวิวใช้เองจริง"), {})[0]
    assert cj.own_use_deliver_problems(j, caption("เป้เด็กใบเบา"), {"pills": [{"text": "รีวิวใช้เองจริง"}]})
    assert cj.own_use_deliver_problems(j, caption("เป้เด็กใบเบา"), {}) == []


@pytest.mark.parametrize("typed,ok", [(("ทำคลิป บอกว่าเราใช้เองทุกวัน",), True), (("ทำคลิป", "ใส่ว่ารีวิวใช้เองจริง"), True), (("ทำคลิป รีวิวถ่ายเอง",), False),
                                      (("ทำคลิป", "อย่าพูดว่ารีวิวใช้เองจริง"), False)])
def test_only_his_own_words_open_it(home, typed, ok):
    assert (cj.own_use_deliver_problems(jetkids(home, *typed), caption("รีวิวใช้เองจริง"), {}) == []) is ok


def test_a_line_flow_spoke_is_not_refused_at_deliver(home):
    """It is paid: the board and the shot prompt catch it."""
    import json
    import os
    j = jetkids(home)
    os.makedirs(j["workdir"], exist_ok=True)
    with open(os.path.join(j["workdir"], "vo_plan.json"), "w", encoding="utf-8") as f:
        json.dump({"phrases": [{"say": "เราลองใช้เป้ตัวนี้มาเองแล้ว", "sub": "x"}]}, f, ensure_ascii=False)
    assert cj.own_use_deliver_problems(j, caption("x"), {}) == [] and cj.own_use_deliver_problems({**j, "mode": "hands"}, caption("x"), {})


def test_the_board_is_refused(home):
    import os
    j = jetkids(home)
    os.makedirs(j["workdir"], exist_ok=True)
    line = '1. [🧑 10 วิ] ถือเป้ — พากย์: "{}" — กราฟิก: headline "เป้เบา" — กล้อง: นิ่ง'
    for head, vo, bad in (("🧑 JetKids · 10 วิ รีวิวใช้เอง", "ให้ลูกสะพายเองไหม เป้ใบนี้เบา", True), ("🧑 JetKids · 10 วิ", "เราลองใช้เป้ตัวนี้มาเองแล้วค่ะ", True),
                          ("🧑 JetKids · 10 วิ รีวิวถ่ายเอง", "ให้ลูกสะพายเองไหม เป้ใบนี้เบา", False)):
        with open(os.path.join(j["workdir"], "board.txt"), "w", encoding="utf-8") as f:
            f.write(head + "\n" + line.format(vo) + "\n")
        try:
            cj.words_board_check(j)
            said = ""
        except cj.Refused as e:
            said = str(e)
        assert ("used the product" in said) is bad, (head, said)
