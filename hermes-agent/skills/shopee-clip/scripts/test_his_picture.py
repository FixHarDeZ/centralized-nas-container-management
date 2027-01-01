"""The picture Fix attaches to an order is the product he sells (2027-01-01: «แนบรูปสินค้าไปชอบถูกปฏิเสธว่าไม่ตรงกับสินค้าบ่อยมาก»). 12-29..12-31 nine
orders stopped on "this is not your product", 0 of them right. The questions below are IU's, word for word."""
import json
import os
import sqlite3
import subprocess
import sys

import pytest

import askgate as ag
import clipjob as cj

HERE = os.path.dirname(os.path.abspath(__file__))
NI = "/opt/data/cache/documents/native-inputs"


def order(title, code, *pics, tail="ทำคลิป shopee 10 วิ ตัวละครผู้หญิง รีวิวถ่ายเอง"):
    return f"ลองดู {title} ในราคา ฿269 ที่ Shopee https://s.shopee.co.th/{code}\n{tail}" + "".join(f"\n@image:{p}" for p in pics)


TEETHER, TUMBLER, NSO = f"{NI}/cb/img_1cf4.jpg", f"{NI}/ff/img_2e21.jpg", f"{NI}/f6/img_3607.jpg"


@pytest.fixture
def chat(tmp_path, monkeypatch):
    """chat((seconds ago, text) …) -> state.db with Fix's messages."""
    db = str(tmp_path / "state.db")
    monkeypatch.setattr(cj, "HERMES_DB", db)
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "ASK_LOG", str(tmp_path / "ask.json"))

    def make(*rows):
        c = sqlite3.connect(db)
        c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, tool_calls TEXT, "
                  "tool_name TEXT, timestamp REAL)")
        for ago, text in rows:
            c.execute("INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s','user',?,?)", (text, cj.now() - ago))
        c.commit(); c.close()
        return db
    return make


def job(code, name="teether", mode="presenter", ago=900, copied=True, **kw):
    w = os.path.join(cj.DIR, "w" if copied else "empty")
    os.makedirs(w, exist_ok=True)
    if copied:
        open(os.path.join(w, "img1.jpg"), "wb").close()                       # intake_images.py ran
    j = {"job": name, "mode": mode, "status": "open", "product": "IVORYBABY ยางกัดซิลิโคน", "link": f"https://s.shopee.co.th/{code}",
         "created": cj.iso(cj.now() - ago), "updated": cj.iso(), "events": [], "workdir": w, "stage": "intake", **kw}
    with open(os.path.join(cj.DIR, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(j, f)
    return j


CLAIMS = [
    ("รูปที่ส่งมาเป็นการ์ดโฆษณา และชื่อบนขวดเป็น \"Premium Parfum\" (ไม่ใช่ Sunrise Fresh ที่พิมพ์ในลิงค์) ต้องใช้อันไหนคะ? สินค้าตัวฝั่ง ราคาไม่ใส่ในคลิป",
     ["ใช้รูปนี้ (Premium Parfum ขวด 4 ลิตร)", "ส่งรูปขวด Sunrise Fresh มาใหม่"]),
    ("ฟิก — รูปที่ส่งมาเป็น COMTECH Pulse Oximeter / กล้องวงจรปิด ไม่ใช่ CUKTECH BF02 คะ จะทำยังไงคะ (คลิปมือ คนละตัว)",
     ["เดี๋ยวส่งรูปพัดลม CUKTECH BF02 มาใหม่", "ใช้รูปที่ได้จากลิสต์ร้าน (ไม่มีรูปให้ไอยูหาเอง)", "ยกเลิกคลิปนี้"]),
    ("รูปผ้ากันเปื้อนที่ส่งมา (ตัวแขวนไม้) ป้ายดำที่อกอ่านได้ประมาณ 'WG/NG' ไม่ใช่ 'WEBB' ตามชื่อในลิสต์ จะใช้รูปไหนเป็นภาพอ้างอิงดี?",
     ["ใช้รูปโฆษณา WEBB (รูปที่ 2)", "ใช้รูปผ้าแขวนไม้ (รูปที่ 1) ป้ายไม่ใช่ WEBB จริง"]),
    ("ออเดอร์ Fancino (fancino-diaper-bag-10s, presenter) รูปที่ส่งมาเป็นกระเป๋าสีเทายี่ห้อ eatkit 30x25x18 ไม่ใช่ของ Fancino ส่งรูป Fancino มาได้ไหมคะ",
     ["ใช้ eatkit สีเทาแทน (ผิดยี่ห้อสินค้า)", "จะส่งรูป Fancino มาให้"]),
    ("รูปที่ส่งมาเป็น Galaxy S25 Ultra แต่ลิสติ้งคือ S26 Ultra ให้ดึงภาพ S26 Ultra จากเว็บ Samsung ทำ sticker ไหม?",
     ["ได้ ดึงภาพ S26 Ultra จาก Samsung official", "ส่งรูปสินค้า S26 Ultra จากลิสติ้งมาให้ผม"]),
    ("ฟิกส่งรูปยางกัดลูกไก่สีฟ้าอีกรูป ป้ายไทยอ่านว่า \"พัคคิม\" ไม่มีชื่อ IVORYBABY ในรูป จะให้ไอยูทำยังไงกับออเดอร์ยางกัด IVORYBABY คะ",
     ["ทำต่อด้วยรูปพัคคิมนี้ (ไม่ใช่ IVORYBABY)", "จะส่งรูป IVORYBABY ที่ถูกต้องมาให้", "ข้ามออเดอร์นี้"]),
    ("รูปที่ได้มาเป็น ROG MAXIMUS Z270 ไม่ใช่รุ่น Z890 HERO ที่สั่ง ขอรูปสินค้า Z890 HERO ตัวจริง (กล่องหรือบอร์ดที่เห็นชื่อรุ่น) ส่งมาได้เลยค่ะ หรือจะให้ทำต่อด้วยรูปนี้?",
     ["ส่งรูป Z890 HERO ให้ (รอรูป)", "ใช้รูป Z270 นี้ต่อ"]),
    ("รูปที่ฟิกส่งมาเป็น Stokke YOYO (กระเป๋าเป้ไดเปอร์สีเบจ/เทา) แต่ลิงก์เป็น Stokke JetKids BackPack (Crew Backpack) ต้องการให้ใช้รูปไหนคะ?",
     ["ทำต่อด้วย JetKids Crew Backpack (ใช้วิดีโอ Stokke Taiwan)", "ส่งรูป JetKids BackPack ให้ก่อน", "ยกเลิกงานนี้"]),
    ("รูปที่ส่งมาเป็นกระเป๋า tote ผ้าสีครีม ลายปมดำ ตรงแบบกับลิงก์ดี แต่แท็กแบรนด์บนรูปอ่านได้ Fowelo/Forever ไม่ใช่ Pomelo ตามชื่อในลิงก์ — จะให้ใช้รูปนี้เป็น reference เลยไหมคะ?",
     ["✅ ใช้รูปนี้ (Recommended)", "🖼️ ส่งรูปอื่นมาให้", "🚫 ผิดสินค้า — ยกเลิกงาน"])]
WAITS = [
    "รูปที่ฟิกส่งเป็นยางกัดลูกไก่ 'ฟาร์มชิค' ไม่มีชื่อ IVORYBABY ไม่ตรงกับลิงก์ Shopee ฟิกเลือกได้: (1) ทำตัวนี้ต่อ (2) ส่งรูปของ IVORYBABY ยางกัดที่ถูกต้องมา (3) ข้ามตัวนี้",
    "ไฟล์รูปที่ฟิกส่งมาล่าสุดเป็นทัมเบอร์ ไม่ใช่กล่อง NSO ส่งรูปกล่อง NSO ที่ต้องการให้ทำคลิปมาอีกครั้ง",
    "ไม้จิ้มฟันรอคิวหลัง NSO ตอนนี้รูปที่ได้เป็นกล่องไม้จิ้มฟัน 100 ชิ้น 'Super Flexibility' ไม่มีชื่อ IVORYBABY และไม่ตรงกับ 2 ด้านก้างปลาในลิงก์"]
HIS = [                                              # his to answer, or about the drawn clip
    ("ช็อต 2 รันไม่ผ่าน = Flow ขึ้น “สร้างไม่สำเร็จ” หรือ error แบบอื่นคะ? ถ้าส่งรูปหน้า error มาให้ ไอยูดูให้เองว่าคืนเครดิตไหม",
     ["ส่งรูป/ข้อความ error จาก Flow มาให้ดูก่อน (0 เครดิต)", "สลับโมเดล"]),
    ("ใน Flow ช่องพรอมต์มีรูปแนวตั้ง (ไม่ใช่รูปสินค้า) ค้างอยู่ทุกครั้งที่รีโหลด ฟิกลบออกด้วยมือได้ไหมคะ", []),
    ("เคยทำคลิป footage ของเกม Romancing SaGa 3 Destinies United (Asia) ให้แล้วเมื่อ 2026-11-29 ออเดอร์นี้ทำซ้ำหรือทำใหม่?\n\nไอยูหมายเหตุ: รูปในแชทเขียนชื่อ "
     "\"Dawnless United\" แต่ลิสติ้ง/ออเดอร์เขียน \"3 Destinies United\"", ["ทำใหม่ (ออเดอร์ใหม่)", "ยกเลิก ไม่ทำซ้ำ"]),
    ("ชั้นใช้งานกี่ชั้น? อ่านรูปได้ 3 / 4 / 5 ไม่ตรงกัน", ["3 ชั้น + ฐานล่าง", "4 ชั้น"]),
    ("รูปในลิสต์เป็นอินโฟกราฟิกโปรโมชัน (ไม่ใช่ packshot สะอาด) และแบรนด์ DEWALIT เป็นชื่อเลียนแบบ DeWalt จะให้ทำต่อยังไงดี?",
     ["ทำต่อ: โชว์เฉพาะตัวเครื่อง", "หยุดงานนี้ ไม่ทำคลิป"]),
    ("ออร์เดอร์นี้ (trash-bin-10s, 🧑 presenter) รูปมีถัง 2 ขนาด ต้องเลือกรุ่นไหนให้ตรงลิงก์ Shopee ที่ส่งมา ใช้ 13L (สูง 31 ซม.) หรือ 11L (สูง 27 ซม.)",
     ["13L (สูง 31 ซม.)", "11L (สูง 27 ซม.)"]),
    ("ออเดอร์ผ้ากันเปื้อนลายแมว (apron-cat-10s, 🧑 presenter) รูปที่ส่งมามีสองแบบ คือผ้ากันเปื้อนผู้ใหญ่ (ในโฆษณา) กับผ้ากันเปื้อนเด็ก ฟิกเลือกแบบไหนคะ",
     ["ผู้ใหญ่ (ในโฆษณา ผู้หญิงใส่)", "เด็ก (ผ้ากันเปื้อนลายแมวสีแดงขาว)"]),
    ("ฟิก — บอร์ดผ่านแล้ว แต่รูปในลิงค์มีกล่อง 2 ใบ (ขาว = Switch ปกติ, แดง = Game Key Card Switch 2) แต่ลิสต์ชื่อ (GAME) แปลว่ารุ่นไหน คะ",
     ["ขาว — Switch ปกติ (ตามลิสต์)", "แดง — Game Key Card Switch 2"]),
    ("ช็อต 1 เสร็จแล้ว (Omni 360p 10 วิ, อัปเป็น 720p) แต่สินค้าในคลิปไม่ตรงรูป: พัดลมหน้า 2 ตัวแทน 3 ผ่านไหมคะ หรือให้ gen ใหม่ (เสีย 10 เครดิต)?",
     ["✅ ผ่าน ส่งคลิปนี้เลย", "🔁 gen ใหม่ ช็อต 1 (≈10 เครดิต)"]),
    ("เลขในลิสติ้งกับบนรูปไม่เท่ากัน ใช้เลขไหนดีคะ", ["ใช้ 800A ตาม listing", "ใช้ 300A ตามรูป", "ไม่พูดตัวเลข"]),
    ("บอร์ด IVORYBABY ไม้จิ้มฟันพลาสติก 2 ด้าน · 1 ช็อต 10 วิ ผ่านไหมคะ (รูปจริงเป็นกล่องไม้จิ้มฟัน 100 ชิ้น ไม่ใช่ซอง)\n💳 วันนี้ใช้ได้อีก ≈50 เครดิต",
     ["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈10 เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈10 เครดิต)"])]


def call(q, c=()):
    return {"questions": [{"question": q, "choices": list(c)}]}


@pytest.mark.parametrize("q,c", CLAIMS)
@pytest.mark.parametrize("mode", ["presenter", "gameplay"])
def test_his_picture_is_never_questioned(chat, q, c, mode):
    db = chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)))
    job("4VfXmS3KHk", mode=mode)
    for _ in range(4):                                # IU asked six times on 12-30: it does not get through by asking again
        msg = cj.ask_gate("s", call(q, c), db=db)
        assert msg and "came WITH his order" in msg and "photo teether --use" in msg and "--none" not in msg


def test_nor_before_the_job_exists_nor_without_a_picture_of_his(chat):
    db = chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)))
    assert "came WITH his order" in cj.ask_gate("s", call(*CLAIMS[5]), db=db)
    assert not ag.gate(call(*CLAIMS[5]), {"job": "a"})[0]                     # he sent none: the question is still possible


@pytest.mark.parametrize("q,c", HIS)
def test_his_own_choices_and_the_drawn_clip_still_reach_him(chat, q, c):
    assert not ag.claims_other(q, c)
    db = chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)))
    job("4VfXmS3KHk")
    assert "came WITH his order" not in (cj.ask_gate("s", call(q, c), db=db) or "")


@pytest.mark.parametrize("text", WAITS)
def test_wait_cannot_say_it_either(chat, text):
    chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)))
    assert "came WITH his order" in cj.picture_wait_refusal(job("4VfXmS3KHk"), text)
    assert "came WITH his order" in cj.picture_wait_refusal(job("4VfXmS3KHk", mode="gameplay"), text)
    assert cj.picture_wait_refusal(job("4VfXmS3KHk"), "รอฟิกกด ✅ ช็อต 1") is None
    assert cj.picture_wait_refusal(job("zzzNoPicture"), text) is None


def test_a_cleaner_picture_is_not_asked_for_while_his_is_there(chat):
    chat((900, order("XREAL One", "2VuUTYwxLA", f"{NI}/2b/img_280f.jpg")))
    text = "ขอรูปแว่น XREAL One ที่เห็นทั้งตัวบนพื้นขาว เพื่อทำบอร์ด"                                # xbx-one 12-31, three times
    assert "came WITH his order" in cj.picture_wait_refusal(job("2VuUTYwxLA"), text)
    assert cj.picture_wait_refusal(job("2VuUTYwxLA", mode="gameplay"), text) is None            # a 🎬 sticker: not this rule


def test_photo_none_is_for_an_order_without_a_picture(chat):
    chat((1000, order("Yoole ไดร์", "NoPicture1")), (900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)))
    with pytest.raises(cj.Refused, match="came with 1 picture"):
        cj.photo_pick(job("4VfXmS3KHk"), none="picture prints another brand")
    assert cj.photo_pick(job("NoPicture1", "yoole", ago=1000), none="no picture sent")["verdict"] == "none"


def test_his_own_word_that_another_picture_comes_opens_it_again(chat):
    chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", TEETHER)), (300, "เดี๋ยวส่งรูปใหม่ให้"))
    j = job("4VfXmS3KHk")
    assert cj.photo_pick(j, none="he sends another")["verdict"] == "none" and cj.picture_wait_refusal(j, WAITS[0]) is None


def test_a_picture_that_is_gone_can_be_asked_for_again(chat, tmp_path):
    """The originals live about a day: no file and no copy = --use has nothing to take, so the other ways must open."""
    pic = tmp_path / "img_1.jpg"
    pic.write_bytes(b"x")
    db = chat((900, order("IVORYBABY ยางกัดซิลิโคน", "4VfXmS3KHk", str(pic))))
    j = job("4VfXmS3KHk", copied=False)
    assert cj.picture_settled(j) and "came WITH his order" in cj.ask_gate("s", call(*CLAIMS[5]), db=db)
    pic.unlink()
    assert not cj.picture_settled(j) and "came WITH his order" not in (cj.ask_gate("s", call(*CLAIMS[5]), db=db) or "")
    assert cj.picture_wait_refusal(j, "ไฟล์รูปหมดอายุแล้ว ขอรูปสินค้าอีกครั้งค่ะ") is None
    assert cj.photo_pick(j, none="the file is gone")["verdict"] == "none"


def test_a_picture_belongs_to_the_message_it_came_in(chat):
    """12-30 21:55-21:58: three orders in three minutes."""
    chat((900, order("ยางกัด", "4VfXmS3KHk", TEETHER)), (840, order("ทัมเบอร์", "6q3SYpnYEl", TUMBLER)),
         (780, order("Nintendo Switch Online", "1qembhvLVU", NSO)), (770, f"@image:{NI}/aa/img_back.jpg"),
         (700, f"Flow ไม่ผ่าน\n@image:{NI}/bb/img_card.jpg"))
    link = "https://s.shopee.co.th/"
    assert cj.order_pictures(link + "6q3SYpnYEl") == [TUMBLER]
    assert cj.order_pictures(link + "1qembhvLVU") == [NSO, f"{NI}/aa/img_back.jpg"]      # the bare one right after it is its second photo
    assert cj.order_pictures(path=NSO)[0] == NSO
    assert cj.order_pictures(link + "gone") is None and cj.order_pictures() is None


def run_intake(tmp_path, anchor, name):
    env = {**os.environ, "CLIPJOB_DIR": str(tmp_path / "jobs"), "CLIPJOB_STATE_DB": str(tmp_path / "state.db")}
    code = (f"import sys, intake_images as i; i.ROOT = {str(tmp_path / 'ni')!r}; "
            f"sys.argv = ['x', {anchor!r}, {str(tmp_path / name)!r}, '--wait', '0']; i.main()")
    return subprocess.run([sys.executable, "-c", code], cwd=HERE, env=env, capture_output=True, text=True)


def test_intake_takes_this_orders_pictures_only(chat, tmp_path):
    from PIL import Image
    pics = {}
    for n in ("teether", "tumbler", "nso", "nso2"):
        d = tmp_path / "ni" / n; d.mkdir(parents=True)
        pics[n] = str(d / f"img_{n}.jpg"); Image.new("RGB", (40, 40), "white").save(pics[n])
    alias = str(tmp_path / "wise-scale-tea.jpg"); os.link(pics["nso"], alias)            # the name the turn shows him by
    chat((900, order("ยางกัด", "4VfXmS3KHk", pics["teether"])), (840, order("ทัมเบอร์", "6q3SYpnYEl", pics["tumbler"])),
         (780, order("Nintendo Switch Online", "1qembhvLVU", pics["nso"], pics["nso2"])), (700, order("ไม่มีรูป", "NoPicture1")))
    job("1qembhvLVU", "nso"); job("NoPicture1", "bare")
    res = json.loads(run_intake(tmp_path, alias, "nso").stdout.splitlines()[-1])
    assert [os.path.basename(x["src"]) for x in res["images"]] == ["img_nso.jpg", "img_nso2.jpg"] and res["images"][0]["anchor"]
    assert "came with THIS order" in res["rule"]
    wrong = json.loads(run_intake(tmp_path, pics["tumbler"], "nso").stdout.splitlines()[-1])      # the neighbour's file named by mistake
    assert [os.path.basename(x["src"]) for x in wrong["images"]] == ["img_nso.jpg", "img_nso2.jpg"]
    bare = run_intake(tmp_path, pics["tumbler"], "bare")
    assert bare.returncode and "another order" in bare.stderr
    os.remove(tmp_path / "state.db")
    res = json.loads(run_intake(tmp_path, alias, "nso").stdout.splitlines()[-1])                  # no chat to read: the sweep, his file first
    assert res["count"] == 4 and res["images"][0]["anchor"] and "another order" in res["rule"]
