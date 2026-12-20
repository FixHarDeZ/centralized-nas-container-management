"""A question that is already settled does not reach Fix (2026-12-14: "ด่านตรวจให้ confirm หลายรอบเกินไปงานไม่ flow"). Every question
below is one IU really asked between 12-08 and 12-14."""
import importlib.util
import json
import os
import sqlite3

import askgate as ag
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("clipjob_ask", os.path.join(HERE, "clipjob.py"))
cj = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(cj)

BOARD = ("บอร์ดนี้ผ่านไหมคะ? (1 ช็อต 8 วิ)", ["ผ่าน ลุยเลย", "แก้ storyboard", "ยกเลิก"])
DRIVER = ("ให้ใครกด Flow คะ?", ["📝 เตรียม prompt ทีละช็อตให้ (ฟิกกดใน Flow เอง)", "🤖 ให้ไอยูลองทำใน Flow ให้เลย (≈10 เครดิต)"])
MODEL = ("เลือกโมเดลสำหรับคลิปนี้ค่ะ", ["Veo 3.1 Lite ≈10 เครดิต (แนะนำ)", "Omni 1.2 ≈24 เครดิต"])
MODE = ("ออเดอร์ C-EAR ทิชชู่เปียก 120 แผ่น (8 วิ ตัวละครผู้หญิง) — เลือกโหมดไหนคะ",
        ["🧑 presenter + graphic", "🎬 footage จากวิดีโอทางการ (0 เครดิต)", "📦 graphic ล้วน (ภาพสินค้า ไม่มีคน)"])
PHOTO = ("รูปการ์ดโปรโมตทั้ง 3 ใบยังไม่สะอาดพอเป็นรูปอ้างอิงสินค้าค่ะ ฟิกจะให้ทำยังไงต่อดี?",
         ["ส่งรูปเคสกับคอมจริงที่ไม่มีโลโก้/ตัวหนังสือ/ราคา (แนะนำ)", "ใช้การ์ดโปรโมตเป็นแค่ storyboard"])
FLAG = ("ตอนทำซับเจอ ASR flag 1 จุดที่ช่วง 4.98-5.24 วิ ระบบได้ยินเสียงสั้นๆ ว่า 'ร์ท' — ให้ส่งคลิปนี้เลยไหมคะ?",
        ["ส่งคลิปนี้เลย (0 เครดิต)", "ยกเลิกงาน"])
GO = ("ตัดโฆษณาแล้ว 8 วิ ให้ทำซับ/กราฟิก/ปก/แคปชันต่อไหม หรือ deliver ตามนี้เลย", [])


@pytest.mark.parametrize("q,kind", [
    (BOARD, "board"), (DRIVER, "driver"), (MODEL, "model"), (MODE, "mode"), (PHOTO, "photo"), (FLAG, "flag"), (GO, "go"),
    (("cear-wipes: บอร์ดอนุมัติไว้เป็น Lite — ตอนฟิก gen ใน Flow เลือกโมเดลไหนคะ", []), "model"),
    (("อยากได้คลิปยาวประมาณกี่วิคะ?", ["8 วิ (แนะนำ)", "16 วิ", "24 วิ"]), "length"),
    (("บอร์ดส่งแล้วค่ะ", list('["ผ่าน + ให้ไอยูกด 🤖"]')), "letters"),
    (("รูปสินค้าเป็นรูปเล็กประมาณ 142×553 px ทำ ref ได้ความละเอียดต่ำ ใช้ต่อได้ไหมคะ", ["1 ใช้ต่อได้", "2 ส่งรูปใหม่มาก่อน"]), "photo"),
    # his: the board in one tap, a render that went wrong, credits, short footage, facts of the product, a covered face
    (("บอร์ดส่งแล้วค่ะ", ["ผ่าน + ฟิกกดเอง 📝", "ผ่าน + ให้ไอยูกด 🤖", "แก้ storyboard", "ยกเลิก"]), "board"),
    (("บอร์ด cear ผ่านไหมคะ", [f"ผ่าน + {w} ({m})" for w in ("ฟิกกดเอง 📝", "ให้ไอยูกด 🤖") for m in ("Omni 360p ≈8 เครดิต", "Lite ≈10 เครดิต")]),
     "board"),
    (("ช็อต 1 เสร็จแล้วค่ะ แต่ตัวเครื่องไม่ตรงกับรูปอ้างอิง", ["🔁 gen ใหม่ช็อต 1 (≈10 เครดิต)", "✅ ผ่าน", "ยกเลิก"]), None),
    (("Flow แจ้ง Audio generation failed ซ้ำ 2 รอบ จะให้ทำต่อแบบไหนดีคะ?",
      ["gen ภาพเงียบบน Veo 3.1 Lite", "เปลี่ยนไปใช้ Omni 1.2 Flash ≈24 เครดิต", "ส่ง prompt ให้ฟิกไป gen เอง"]), None),
    (("เช็กคลิปทางการครบ 3 คลิปแล้ว เหลือช่วงสะอาดรวมแค่ 1.0 วิ (ไม่พอขั้นต่ำ 15 วิ) ให้ไปทางไหนต่อดีคะ?",
      ["🧑 สลับเป็น presenter", "📦 สลับเป็น graphic ล้วน", "📹 เดี๋ยวส่งฟุตเทจให้เอง"]), None),
    (("ช่วงคลีนรวม 7.4 วิ จาก 3 คลิปทางการ (ไม่ถึง 15 วิ) ให้ทำคลิปสั้น 7 วิไหม หรือเปลี่ยนเป็น presenter คะ?",
      ["ทำคลิปสั้น 7 วิ", "🧑 สลับเป็น presenter"]), "short"),
    (("ฟุตเทจคลีน 5.0 วิ ไม่พอขั้นต่ำ ให้ไปทางไหนต่อดีคะ?", ["🧑 สลับเป็น presenter", "📹 เดี๋ยวส่งฟุตเทจให้เอง"]), None),
    (("ชื่อสินค้าลง 65W แต่ในรูปโฆษณาเขียน 100W ให้ใช้เลขไหนคะ?", ["ไม่ใส่ตัวเลข", "ใช้ 65W", "ใช้ 100W"]), None),
    (("ระบบขึ้น FLAG 1 จุด: ซับช่วง 0.11 วิ อาจบังหน้าเด็ก ส่งคลิปเลยไหมคะ?", ["ส่งคลิปเลย", "ขยับซับใหม่"]), None),
    (("เสียงที่ Flow พูดจริงต่างจากบอร์ดค่ะ (ASR: สวัสดีค่ะ) ทำแบบไหนคะ?", ["ปรับซับตามเสียงจริง", "ส่งไฟล์ช็อต 1 ใหม่"]), None),
    (("ออเดอร์ระบุ \"ตัวละครผู้หญิง\" แต่โหมด ✋ มือ+สินค้า ไม่เห็นหน้าเลย — จะเอายังไงดี", []), None)])
def test_kinds(q, kind):
    assert ag.kind(*q) == kind


@pytest.mark.parametrize("model", [None, "omni360", "omni", "lite"])
@pytest.mark.parametrize("adv", [None, {"recommend": "omni"}])
@pytest.mark.parametrize("extra", ["", "squat", "switched", "long", "mix"])
def test_the_gate_never_refuses_clipjobs_own_board_question(tmp_path, monkeypatch, model, adv, extra):
    """6 of 6 boards that warned "Lite อาจวาดเพี้ยน" (hori, pliers, orsen, baseus, remax, matikaili 12-16..19) were refused twice."""
    j = cj.intake_job("cap", "เคสไฟล์ error regen ASR" if extra == "mix" else "พาวเวอร์แบงค์", workdir=str(tmp_path))
    if extra == "switched":
        j["switched"] = {"from": "gameplay", "why": "ช่วงคลีนรวม 3 วิ YouTube บล็อก"}
    monkeypatch.setattr(cj, "squat_hold", lambda _: 0.7 if extra == "squat" else None)
    if extra == "long":
        monkeypatch.setattr(cj, "plan_seconds", lambda *_: [10])
    q = cj.approval_question(j, model, adv)
    assert ag.kind(q["question"], q["choices"]) == "board"
    for ctx in ({"job": "cap"}, {"job": "cap", "footage": True, "production": "auto", "photo": {"verdict": "ok"}}):
        assert ag.gate({"questions": [q]}, ctx) == (None, [])


def test_a_drifted_render_is_his_call_even_when_it_names_the_reference_picture():
    q = ("คลิป Baseus Qpow3 (8 วิ, 📦) gen เสร็จแล้ว — เฟรมตรงสินค้าเกือบหมด แต่ติด 2 จุด: สายในตัวโชว์แค่เส้นเดียว (รูปอ้างอิงมี 2) "
         "และโลโก้ \"45W\" หน้าตัวเครื่องหายไป จะให้ทำยังไงคะ", ["✅ ผ่าน ใช้ต่อได้เลย", "🔁 gen ใหม่ 1 รอบ (≈8 เครดิต)", "❌ ยกเลิก"])
    assert ag.kind(*q) is None
    clean = ("รูปที่ส่งมา 4 รูปเป็นภาพโฆษณามีข้อความทับ", ["ส่งรูปสินค้าล้วนไม่มีข้อความทับ (แนะนำ)", "ใช้รูปที่ครอปแล้ว (เสี่ยงให้ Flow วาดเพี้ยน)"])
    assert ag.kind(*clean) == "photo"                        # a drift warning is not a re-gen button


def call(*qs):
    return {"questions": [{"question": q, "choices": c} for q, c in qs]}


def test_board_model_and_driver_in_one_call_come_back_as_one_question():
    msg, kinds = ag.gate(call(BOARD, DRIVER, MODEL), {"job": "a"})
    assert kinds == ["driver", "model"] and "approval_question" in msg and "Q2" in msg and "Q1" not in msg
    assert ag.gate(call(BOARD), {"job": "a"}) == (None, [])


def test_the_board_question_keeps_its_credit_line():
    """Fix 2026-12-18: "อยากให้แสดง credit ที่ยังเหลือ หรือที่เกินมาแล้วในจังหวะนี้ให้ด้วย" — a question retyped without it goes back."""
    buttons = [f"ผ่าน + {w} ({m})" for w in ("ฟิกกดเอง 📝", "ให้ไอยูกด 🤖") for m in ("Omni 360p ≈8 เครดิต", "Lite ≈10 เครดิต")]
    for left in (18, 0, -12):
        line = cj.credit_head(left) + " · ให้ไอยูกดจะเกินงบวันนี้: Lite ≈2 · งบใหม่ 21:16 วันนี้"
        q = (f"บอร์ด cear · 1 ช็อต 8 วิ ผ่านไหมคะ\n{line}\nแก้ / ยกเลิก: กด ✏️ Other แล้วพิมพ์บอกได้เลยค่ะ", buttons)
        assert ag.kind(*q) == "board" and ag.gate(call(q), {"job": "a", "credit_line": line}) == (None, [])
    bare = ("บอร์ด cear · 1 ช็อต 8 วิ ผ่านไหมคะ", buttons)
    msg, kinds = ag.gate(call(bare), {"job": "a", "credit_line": "💳 x"})
    assert kinds == ["credit"] and "board question" in msg
    assert ag.gate(call(bare), {"job": "a", "credit_line": ""}) == (None, [])                        # no reading: nothing to show
    assert ag.gate(call(bare), {"job": "a", "credit_line": "💳 x"}, ["credit"] * 2) == (None, [])     # the third goes out


GARMIN = ("YouTube ติดบล็อก bot (Sign in to confirm you're not a bot) ทำให้โหลดวิดีโอทางการของ Garmin HRM 200 ไม่ได้ค่ะ ฟิกอยากให้ทำยังไงต่อคะ?",
          ["ส่งไฟล์วิดีโอทางการให้ไอยูทำต่อ", "เปลี่ยนเป็น 📦 graphic ล้วน", "เปลี่ยนเป็น 🧑 presenter + graphic", "ยกเลิกงานนี้"])
GARMIN_0 = ("สแกนทั้ง 2 คลิปทางการของ Garmin HRM 200 แล้วได้ช่วงคลีน 0.0 วิค่ะ ทำยังไงต่อดีคะ", ["เปลี่ยนเป็น 📦 graphic ล้วน", "เปลี่ยนเป็น 🧑 presenter"])


def test_footage_that_cannot_be_had_is_settled_on_a_footage_job_only():
    """Fix 2026-12-18 "1-6 ทำมาเลย": retry the download first, then a 🧑 board; two questions to him became none."""
    msg, kinds = ag.gate(call(GARMIN), {"job": "g", "footage": True, "yt": None})
    assert kinds == ["ytblock"] and "ytget.py get" in msg
    assert "to-presenter g" in ag.gate(call(GARMIN), {"job": "g", "footage": True, "yt": "blocked"})[0]
    msg, kinds = ag.gate(call(GARMIN_0), {"job": "g", "footage": True, "yt": "ok"})
    assert kinds == ["noclean"] and "to-presenter g" in msg
    for q in (GARMIN, GARMIN_0):
        assert ag.gate(call(q), {"job": "g"}) == (None, [])                                          # not a 🎬 job
        assert ag.gate(call(q), {"job": "g", "footage": True}, ["ytblock", "noclean"] * 2) == (None, [])    # the third goes out


@pytest.mark.parametrize("q,ctx,blocked", [
    (MODE, {"mode": "presenter"}, True), (MODE, {"mode": None}, False),
    (PHOTO, {}, True), (PHOTO, {"photo": {"verdict": "card"}}, True), (PHOTO, {"photo": {"verdict": "none"}}, False),
    (FLAG, {"flags": []}, True), (FLAG, {"flags": ["scene1: she says a price"]}, False), (FLAG, {"flags": None}, False),
    (GO, {"flags": None}, True), (GO, {"flags": ["x"]}, False)])
def test_a_settled_question_only(q, ctx, blocked):
    assert bool(ag.gate(call(q), {"job": "a", **ctx})[0]) is blocked


def test_the_third_ask_goes_through():
    assert ag.gate(call(PHOTO), {}, ["photo"])[0] and not ag.gate(call(PHOTO), {}, ["photo", "photo"])[0]
    assert ag.gate(call(PHOTO), {}, ["model", "model"])[0]


def test_both_argument_shapes_are_read():
    assert ag.questions({"question": "a", "choices": ["b"]}) == [("a", ["b"])]
    assert ag.questions({"questions": ["a"]}) == [("a", [])] and ag.questions(None) == [] and ag.questions({}) == []


# ---------------------------------------------------------------- clipjob.py ask-gate
def chat(tmp_path, *rows):
    p = str(tmp_path / "state.db"); c = sqlite3.connect(p)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, tool_calls TEXT, "
              "tool_name TEXT, timestamp REAL)")
    for i, text in enumerate(rows):
        c.execute("INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s', 'user', ?, ?)", (text, 100.0 + i))
    c.commit(); c.close()
    return p


ORDER = "ลองดู ทิชชู่เปียก ในราคา ฿99 ที่ Shopee https://s.shopee.co.th/AbCdEf ทำคลิป shopee 8 วิ ตัวละครผู้หญิง"


@pytest.fixture
def desk(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "ASK_LOG", str(tmp_path / "ask.json"))
    return tmp_path


def test_the_mode_he_wrote_is_not_asked_even_before_a_job_exists(desk):
    db = chat(desk, ORDER)
    assert "presenter" in cj.ask_gate("s", call(MODE), db=db)
    assert cj.ask_gate("s", call(("เอาแบบไหนคะ", ["ก", "ข"])), db=db) is None
    other = desk / "x"; other.mkdir()
    assert cj.ask_gate("s", call(MODE), db=chat(other, "https://s.shopee.co.th/AbCdEf")) is None     # he named none
    talk = desk / "y"; talk.mkdir()
    assert cj.ask_gate("s", call(MODEL), db=chat(talk, "ช่วยเลือกโมเดลรถหน่อย")) is None                # not a clip at all


def test_the_refusal_hands_over_the_one_board_question_and_counts(desk):
    j = cj.intake_job("wipes", "ทิชชู่เปียก", workdir=str(desk / "w")); j["mode"] = "presenter"; os.makedirs(j["workdir"])
    cj.save(j); db = chat(desk, ORDER)
    msg = cj.ask_gate("s", call(BOARD, DRIVER, MODEL), db=db)
    assert "ฟิกกดเอง 📝 (Omni 360p ≈8 เครดิต)" in msg
    assert cj.ask_gate("s", call(DRIVER), db=db) and cj.ask_gate("s", call(DRIVER), db=db) is None
    assert json.load(open(cj.ASK_LOG))["wipes"].count("driver") == 2


def test_flags_come_from_the_newest_report(desk):
    w = desk / "w" / "post"; w.mkdir(parents=True)
    assert cj.newest_flags(str(desk / "w")) is None
    (w / "report_old.json").write_text('{"flags": ["scene1: she says a price"]}'); os.utime(w / "report_old.json", (1, 1))
    (w / "report.json").write_text('{"flags": []}')
    assert cj.newest_flags(str(desk / "w")) == []


def test_the_cli_fails_open(desk, capsys):
    assert cj.main(["ask-gate", "--session", "s", "--args", "not json"]) == 0
    assert json.loads(capsys.readouterr().out)["allow"] is True


def test_the_plugin_refuses_a_settled_clarify(monkeypatch):
    path = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")
    if not os.path.exists(path):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    spec = importlib.util.spec_from_file_location("cvg_ask", path)
    shim = importlib.util.module_from_spec(spec); spec.loader.exec_module(shim)
    calls = []

    class R:
        stdout, returncode, stderr = json.dumps({"block": "no"}) + "\n", 0, ""
    monkeypatch.setattr(shim.subprocess, "run", lambda cmd, **k: calls.append(cmd) or R())
    assert shim._pre_tool_call("clarify", call(MODEL), session_id="s") == {"action": "block", "message": "no"}
    assert calls[0][2:5] == ["ask-gate", "--session", "s"] and json.loads(calls[0][-1]) == call(MODEL)
    R.stdout = '{"allow": true}\n'
    assert shim._pre_tool_call("clarify", call(MODEL)) is None


def test_over_five_clean_seconds_is_not_asked_unless_he_named_a_length():
    q = ("เช็กครบ 3 คลิปแล้ว ช่วงสะอาดรวม 9.5 วิ ไม่ถึง 15 วิ ทำสั้นตามนี้ไหมคะ", ["ทำ 9 วิ", "ยกเลิก"])
    assert "Fix 2026-12-18" in ag.gate(call(q), {"job": "a"})[0]
    assert ag.gate(call(q), {"job": "a", "secs": 20})[0] is None          # his order named 20 s: still his


# matikaili-wrench-graphic 12-19 22:33, word for word
OTHER = ("ลิงก์ที่ฟิกส่งเป็นปืนยิงตะปู แต่รูปที่ส่งมาเป็น Matikaili ประแจกระแทก (ไม่ใช่ปืนยิงตะปู) และลิงก์ Shopee เปิดดึงข้อมูลไม่ได้ "
         "จะให้ทำคลิปเรื่องตัวไหนดีคะ?", ["ประแจกระแทก Matikaili (ตามรูปที่ส่ง)", "ปืนยิงตะปู (ตามลิงก์) — ฟิกจะส่งรูปปืนมาให้"])


def vision(db, question, cid="v1", ts=150.0, result="a teal barrel"):
    c = sqlite3.connect(db)
    c.execute("INSERT INTO messages (session_id, role, tool_calls, timestamp) VALUES ('s','assistant',?,?)", (json.dumps(
        [{"id": cid, "function": {"name": "vision_analyze", "arguments": json.dumps({"image_url": PIC, "question": question})}}]), ts))
    c.commit(); c.close()


PIC = "/opt/data/cache/documents/native-inputs/ab/img_5be9.jpg"


def test_picture_is_another_tool_needs_an_outline_read_first(desk):
    db = chat(desk, ORDER.replace("ทิชชู่เปียก", "ปืนยิงตะปู"))
    assert "outline" in cj.ask_gate("s", call(OTHER), db=db)                        # no job yet: it still holds
    vision(db, ag.SHAPE_Q)
    assert cj.ask_gate("s", call(OTHER), db=db) is None
    assert not ag.says_other_product("รูปประแจนี้ไม่ใช่สีดำใช่ไหม") and not ag.says_other_product("ราคาไม่ตรง")


def test_a_vision_question_that_names_a_tool_is_refused_before_the_job_exists(desk):
    db = chat(desk, ORDER); t = 200.0
    vision(db, "Identify the exact product: is it an impact wrench (ประแจกระแทก) or a nail gun?", "lead")
    vision(db, ag.SHAPE_Q, "plain"); vision(db, "Read every word printed on the product itself", "words")
    msg = cj.vision_gate("s", "lead", PIC, t, db)
    assert cj.GATE_MARK in msg and "wrench" in msg and ag.SHAPE_Q in msg
    assert cj.vision_gate("s", "plain", PIC, t, db) is None and cj.vision_gate("s", "words", PIC, t, db) is None
    assert cj.vision_gate("s", "lead", "/opt/data/clips/work/a/ref1.jpg", t, db) is None           # a ref check names its tool freely
    assert cj.vision_gate("s", "gone", PIC, t, db) is None                                         # unreadable = open
    talk = desk / "y"; talk.mkdir(); other = chat(talk, "สว่านตัวนี้ดีไหม")
    vision(other, "Which drill is this?", "lead")
    assert cj.vision_gate("s", "lead", PIC, t, other) is None                                      # not a clip order
