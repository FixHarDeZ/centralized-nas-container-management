"""Gates of the 2026-12-26 review: whose answer it is, who runs Flow, how big and what shape, subs, credits, headlines, a mode change in place."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time

import autogfx as ag
import graphics_layer as gl
import post_presenter as pp
import product_build as pb
import proportion
import pytest
import refshape
import shotbuild
import test_clipjob
import thainum
import turngate

cj = test_clipjob.cj
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SAMSUNG = "SAMSUNG Odyssey G3 27 inch monitor LS27HG300EEXXT (IPS, HDMI, DP, 200Hz)"
TIXX = "Tixx 17000PA wet-dry carpet cleaner (dual tank)"


def db(path, rows):
    """state.db: (timestamp, role, content, tool_name), one session."""
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, tool_name TEXT, tool_calls TEXT, "
              "tool_call_id TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (session_id, timestamp, role, content, tool_name) VALUES ('s',?,?,?,?)", rows)
    c.execute("INSERT INTO messages (session_id, timestamp, role, content, tool_calls) VALUES ('s', ?, 'assistant', '', ?)",
              (max([r[0] for r in rows], default=0) - 1, json.dumps([{"function": {"arguments": "clipjob.py status tixx-carpet-17000"}}])))
    c.execute("UPDATE messages SET id = -id")                                  # the order of time
    c.executemany("UPDATE messages SET id = ? WHERE id = ?", [(n, i) for n, (i,) in enumerate(c.execute("SELECT id FROM messages ORDER BY timestamp").fetchall(), 1)])
    c.commit()
    c.close()
    return str(path)


def tap(q, a):
    return json.dumps({"responses": [{"status": "answered", "question": q, "user_response": a}]}, ensure_ascii=False)


@pytest.fixture
def home(tmp_path, monkeypatch):
    for n in ("HAND_OVER_OK", "PROPORTION_OK", "GAME_CARD_OK", "CTA_OK", "BOARD_CREDITS_OK"):
        monkeypatch.delenv(n, raising=False)
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "state.db"))
    monkeypatch.setattr(cj, "notify", lambda *a, **k: None)
    os.makedirs(tmp_path / "jobs")
    return tmp_path


# ---------------------------------------------------------------- 3. an answer belongs to the job its question names
def two_jobs(home, question, answer, samsung="delivered"):
    t = time.time() - 3600
    s = {**cj.intake_job("samsung-odyssey-g3", SAMSUNG, mode="hands"), "status": samsung, "stage": None}
    x = cj.intake_job("tixx-carpet-17000", TIXX, mode="hands")
    x.update(queued_behind=["samsung-odyssey-g3"], board={"sent": cj.iso(t), "hook_id": "gadget-10"}, photo={"file": "ref1.jpg"})
    cj.save(s)
    cj.save(x)
    db(home / "state.db", [(t - 60, "user", "ทำคลิปนี้ต่อจากอันเดิม", None), (t + 3000, "tool", tap(question, answer), "clarify"), (t + 3400, "assistant", "ส่งแล้วค่ะ", None)])
    return x


@pytest.mark.parametrize("status", ["delivered", "open"])
def test_an_answer_about_samsung_is_no_go_for_tixx(home, status):
    j = two_jobs(home, "คลิป Samsung Odyssey G3 พร้อมแล้ว มีแทรก 3D จอ 5-6 วิ ทำไหมคะ", "ทำแทรก 3D ด้วย", status)
    res = cj.turn_gate("s")
    assert res["allow"] and res["why"] == "no open Flow job is IU's move"
    with pytest.raises(cj.Refused):
        cj.board_gate(j, "hands")


def test_the_tap_under_its_own_question_still_counts(home):
    j = two_jobs(home, "บอร์ด Tixx 17000PA wet-dry carpet cleaner (dual tank) · 2 ช็อต 10 วิ ผ่านไหมคะ", "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈10 เครดิต)")
    assert "new tixx-carpet-17000" in cj.turn_gate("s")["continue"]
    assert "🤖" in cj.board_gate(j, "hands")["answer"]


def test_a_short_name_is_two_words_the_other_title_does_not_have():
    fan, desk, sam = ({"job": n, "product": p} for n, p in (("tixx-fan", "Tixx Stand Fan 16 inch DC"), ("tixx-desk", "Tixx Desk Fan 35W"), ("sam", SAMSUNG)))
    assert cj.loosely_other("พัดลม Tixx Stand DC รุ่นนี้", desk, [fan])
    assert not cj.loosely_other("พัดลม Tixx ผ่านไหม", desk, [fan]) and not cj.loosely_other("ผ่านไหมคะ", desk, [fan, sam])
    assert not cj.loosely_other("Tixx Desk Fan ทำต่อจาก Samsung ไหม", desk, [sam])


def test_words_after_the_board_that_are_no_go_do_not_order_new():
    j = {"job": "t", "status": "open", "stage": "intake", "mode": "hands", "photo": {}, "board": {"sent": 10.0}}
    label, order = turngate.intake_step(j, [(20.0, "ทำแทรก 3D ด้วย")], float)
    assert "no go for it" in order and "`clipjob.py new" not in order
    assert "`clipjob.py new t" in turngate.intake_step(j, [(30.0, "สีดำ"), (20.0, "ผ่าน + ฟิกกดเอง 📝")], float)[1]     # a colour after his approval
    assert turngate.intake_step(j, [(30.0, "แก้ฉากหน่อย"), (20.0, "ผ่าน")], float) is None


# ---------------------------------------------------------------- 4. 🤖 -> 📝 needs his words or a failed step
def auto_job(home, rows=(), **kw):
    j = {**cj.intake_job("tixx-1", TIXX, mode="hands"), "stage": None, "refs": ["r.jpg"], "shots": cj.fresh_shots([6, 4], "omni360"), **kw}
    cj.set_production(j, "auto")
    cj.save(j)
    db(home / "state.db", [(time.time() + dt, *r) for dt, *r in rows])
    return j


def test_production_prompt_without_a_try_is_refused(home, capsys):
    auto_job(home, [(5, "tool", tap("บอร์ด Tixx ผ่านไหมคะ", "สีดำ"), "clarify")])
    assert cj.main(["production", "tixx-1", "prompt"]) == 1
    err = capsys.readouterr().err
    assert "no failed step" in err and "trouble tixx-1 --step attach" in err
    assert cj.main(["trouble", "tixx-1", "--step", "attach", "--reason", "picker shows no file input"]) == 0
    assert cj.main(["production", "tixx-1", "prompt"]) == 0 and cj.load("tixx-1")["production"] == "prompt"


@pytest.mark.parametrize("row", [("user", "ส่ง prompt มาเดี๋ยวผม gen เอง", None), ("user", "Credit ไม่พอ", None), ("tool", tap("Flow ค้าง เอาไงดีคะ", "ฟิกกดเอง 📝"), "clarify")])
def test_his_own_words_switch_it(home, row):
    auto_job(home, [(5, *row)])
    assert cj.main(["production", "tixx-1", "prompt"]) == 0


def test_two_jobs_wait_and_he_names_none(home):
    """A bare line could be for the other job: not read by itself, taken when IU quotes it."""
    auto_job(home, [(5, "user", "ส่ง prompt มาเดี๋ยวผม gen เอง", None)], queued_behind=["other"])
    o = {**cj.intake_job("other", "Samsung Odyssey", mode="hands"), "stage": None, "shots": cj.fresh_shots([6], "omni360")}
    o["shots"][0]["state"] = "in_review"
    cj.save(o)
    assert cj.main(["production", "tixx-1", "prompt"]) == 1
    assert cj.main(["production", "tixx-1", "prompt", "--fix", "เดี๋ยวผม gen เอง"]) == 0


def test_fix_words_in_another_form_and_an_unreadable_db(home, capsys):
    auto_job(home, [(5, "user", "เดี๋ยวจัดการช็อตนี้ให้", None)])
    assert cj.main(["production", "tixx-1", "prompt", "--fix", "ไม่เคยพูด"]) == 1 and "none of his messages" in capsys.readouterr().err
    assert cj.main(["production", "tixx-1", "prompt", "--fix", "เดี๋ยวจัดการช็อตนี้"]) == 0
    j = {**cj.load("tixx-1"), "production": "auto"}
    os.remove(home / "state.db")
    assert cj.hand_over_problem(j) is None


# ---------------------------------------------------------------- 1. the shape its real size makes; a boxed game is its case
SCREEN = {"text": "27 นิ้ว (68.6 ซม.) จอ", "max_cm": 59.8, "diagonal": True}
CARPET = {"text": "41.5 x 35.5 x 20 ซม.", "max_cm": 41.5}


def spec(product, size=""):
    return {"product": [product], "size": size}


def test_a_monitor_is_sixteen_by_nine():
    why = proportion.problems(spec("a flat wide black monitor panel on a slim stand", "as wide as a forearm"), SAMSUNG, SCREEN)
    assert len(why) == 1 and "`the screen is about half as tall as it is wide`" in why[0]
    assert proportion.problems(spec("a monitor, the screen is about half as tall as it is wide"), SAMSUNG, SCREEN) == []       # the words it asks for pass
    assert proportion.problems(spec("a panel three-quarters as tall as it is wide"), SAMSUNG, SCREEN)                          # 4:3
    assert "21:9" in proportion.problems(spec("a panel"), "LG UltraWide 34 นิ้ว", SCREEN)[0]
    for title in ("ASUS Vivobook notebook 15.6 นิ้ว", "iPad Pro 13 นิ้ว"):
        assert proportion.problems(spec("a slab"), title, SCREEN) == []


def test_a_long_low_machine_says_so():
    was = spec("one dark grey carpet cleaner with a yellow rim on top, a clear tank at the front, a grey ribbed hose to the floor head",
               "as big as a small suitcase, the body fits in one arm's hug")
    why = proportion.problems(was, TIXX, CARPET)
    assert len(why) == 1 and "`about half as tall as it is long`" in why[0]
    for ok in ("the body is about half as tall as it is long", "a low, long body on four wheels", "a tall, slim tower", "a flat pad"):
        assert proportion.problems(spec(ok), TIXX, CARPET) == [], ok
    assert proportion.problems(spec("a block on a flat black base"), TIXX, CARPET)                                          # the base is flat, not the machine
    for size in ({"text": "30 x 28 x 25 cm", "max_cm": 30}, {"text": "12 x 6 x 3 cm", "max_cm": 12}, {"unknown": "x", "max_cm": None}, None):
        assert proportion.problems(was, TIXX, size) == []                                                                   # a block, a small thing, no size
    assert proportion.problems(was, "ผ้าห่ม", CARPET, soft=True) == []


def test_the_fraction_reads_back():
    for ratio in (16 / 9, 21 / 9):
        (_, v), = shotbuild.outline_values(refshape.words(ratio))
        assert max(v, ratio) / min(v, ratio) <= proportion.TOL


@pytest.mark.parametrize("title", ["SWITCH-2 KIRBY AND THE WORLD BEYOND (GAME KEY CARD) (ENG, pre-order 04 Mar 2027)", "PS5 STRANGER THAN HEAVEN (R3/ASIA) (GAME) (ENG)"])
def test_a_game_is_a_case_not_a_card(title):
    assert proportion.game_problems(spec("one flat card with the cover art, never a game case", "card-sized, thinner than a credit card"), title)
    assert proportion.game_problems(spec("ONE single flat rectangular game box, a red top band"), title) == []
    assert proportion.game_problems(spec("one red game case, not a loose card"), title) == []


@pytest.mark.parametrize("title", ["Nintendo Switch 2 Pro Controller ENG", "ฟิล์มกันรอย Switch 2 pre-order", "MSI GEFORCE RTX 5070 graphics card", "microSD card 256GB for Switch 2",
                                   "light switch cover", "Keyboard mechanical red switch multi device"])
def test_a_thing_for_the_console_is_no_game(title):
    assert not proportion.is_game(title)


# ---------------------------------------------------------------- 2. 📝: what is different reaches Fix when his file comes in
def ready_prompt(home, monkeypatch, look):
    raw = home / "shot1_a1.mp4"
    raw.write_bytes(b"v")
    j = {**cj.intake_job("s-1", SAMSUNG, mode="hands", workdir=str(home)), "stage": None, "production": "prompt", "refs": ["r.jpg"],
         "shots": cj.fresh_shots([6], "omni360")}
    j["shots"][0].update(state="submitted", attempts=[{"via": "prompt", "tries": 1}])
    sent = []
    monkeypatch.setattr(cj, "notify", lambda text, kb=None, *a, **k: sent.append(text))
    monkeypatch.setattr(cj, "auto_gates", lambda j, k, raw: ({}, raw))
    monkeypatch.setattr(cj, "prod_check", lambda *a: {"verdict": "ok"})
    monkeypatch.setattr(cj, "hand_count", lambda *a: None)
    monkeypatch.setattr("hervoice.ask", lambda f: {})
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"dur": 6.0})
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (out, []))
    monkeypatch.setattr(cj, "opus_look", lambda sheet, n: look)
    res = cj.ready_reviewed(j, 1, str(raw), {"ok": True}, None, False)
    return j, res, sent


def test_a_wrong_product_in_his_own_file_is_told_and_does_not_stop(home, monkeypatch):
    d = ["จอในคลิปเกือบสี่เหลี่ยมจัตุรัส ของจริงกว้างกว่าสูงเกือบสองเท่า"]
    j, res, sent = ready_prompt(home, monkeypatch, {"verdict": "wrong", "differences": d})
    assert res["pass"] and j["shots"][0]["state"] == "approved" and len(sent) == 1 and d[0] in sent[0]
    why, = cj.identity_problems(j, "drift:ref-is-ad-card")
    assert "names no difference" in why and d[0] in why


@pytest.mark.parametrize("look", [{"verdict": "same", "differences": []}, {"error": "TimeoutExpired"}])
def test_a_right_product_sends_no_line(home, monkeypatch, look):
    _, res, sent = ready_prompt(home, monkeypatch, look)
    assert res["pass"] and "look" not in res["gates"] and sent == []


@pytest.mark.parametrize("said,ok", [("drift:ref-is-ad-card", False), ("drift:the reference is only an ad card with text", False), ("drift:รูปเป็นการ์ดโฆษณา", False),
                                     ("drift:thin card instead of a case", True), ("drift:screen squarer@0-4s", True), ("drift:สายเปลี่ยนสี@2s", True), ("match", True),
                                     ("drift:drill@2-4s", True)])
def test_a_drift_names_the_difference(said, ok):
    j = {"mode": "hands", "refs": ["r"], "production": "prompt", "shots": []}
    assert (cj.identity_problems(j, said) == []) is ok


# ---------------------------------------------------------------- 5. a shot the voice is too short for
BOARD = ('1. [H 6 วิ] เครื่องจ่อเต็มจอ — มือ: ซ้าย ถือ / ขวา จับ · สินค้า ในมือ — พากย์: "พรมกับเบาะผ้า ดูดคราบออกได้เลย"\n'
         '2. [H 4 วิ] ตัดฉับ โชว์ถังน้ำคู่ — มือ: ซ้าย ถือถังน้ำ / ขวา จับ · สินค้า ในมือ — พากย์: "ถังน้ำคู่ ทำความสะอาดลึกถึงเนื้อผ้า"\n')
VOICE = [{"say": "เบาะผ้ากับพรมมีคราบ ซักเองไม่ออกใช่ไหม", "sub": "เบาะผ้ามีคราบ ซักไม่ออก", "end": 3.1}, {"say": "เครื่องนี้ดูดคราบลึกถึงเนื้อผ้า", "end": 5.64}]


def test_a_shot_shown_for_a_third_of_its_length_is_flagged_with_the_lost_point():
    missing = pb.unsaid(BOARD, VOICE)
    assert missing == ["ถังน้ำคู่"]
    flag, = pb.shown_flags([6.0, 4.0], 0.04, 7.244, BOARD, missing)
    assert flag.startswith("shot 2 is on screen 1.3 s of its 4.0 s") and "«ถังน้ำคู่»" in flag


def test_the_boards_seconds_count_for_a_lite_file():
    """Two Lite files are 8 s each whatever the board gave them."""
    assert pb.shown_flags([8.0, 8.0], 0.25, 11.5, BOARD) == []                    # 3.75 of the board's 4 s
    assert pb.shown_flags([8.0, 8.0], 0.25, 11.5) and not pb.shown_flags([6.0, 4.0], 0.25, 9.0, BOARD)
    assert pb.shown_flags([6.0, 5.5, 4.0], 0.04, 12.0, BOARD, skip=(1,)) != [] and pb.shown_flags([6.0, 4.0, 5.5], 0.04, 10.5, BOARD, skip=(2,)) == []


def test_a_film_cut_is_not_a_paid_shot():
    """product_build also cuts 🎬 films (`marks`): the flag and the note are for shots of Flow."""
    src = open(os.path.join(HERE, "product_build.py"), encoding="utf-8").read()
    assert 'ins3.get("rest"))) if marks is None else []' in src and "unsaid(board, timeline) if marks is None else []" in src


# ---------------------------------------------------------------- 6. a count and a date stay whole
def subs(rows):
    phr = [{"text": t, "t0": a, "t1": b, "status": "matched"} for t, a, b in rows]
    return [" / ".join(e["lines"]) for e in pp.build_events(pp.glue_kept(pp.glue_connectors(pp.glue_numbers(phr))))]


def test_the_two_subs_of_that_day():
    out = subs([("ใครชอบเกมแอคชันสายฟันศัตรูเป็นร้อยๆ", 0.34, 2.86), ("ตัวต้องมาดูเกมนี้ค่ะ", 3.06, 4.74), ("ฉากใหญ่สะใจ", 4.74, 5.98)])
    assert "ร้อยๆ ตัว" in out[0].replace(" / ", " ") and out[1].startswith("ต้องมาดูเกมนี้ค่ะ"), out
    out = subs([("พรีออเดอร์", 5.08, 5.68), ("วางขายวันที่", 5.88, 6.48), ("4", 6.48, 6.7), ("มีนาคม", 6.82, 7.22), ("2027", 7.22, 8.02), ("รีบจองไว้เลยนะ", 8.46, 9.34)])
    assert any("4 มีนาคม 2027" in t for t in out) and "รีบจองไว้เลยนะ" in out, out


def test_what_is_no_count():
    assert thainum.many_unit("เป็นร้อยๆ", "ตัวต้องมาดู") == "ตัว" and thainum.keep_together("4", "มีนาคม 2027")
    for a, b in (("เล็กๆ", "ตัวนี้"), ("สวยๆ", "ชุดนี้"), ("หลายๆ", "ตัวนี้"), ("มีนาคม", "ลด 50"), ("ร้อยๆ", "เลยค่ะ")):
        assert not thainum.many_unit(a, b) and not thainum.keep_together(a, b), (a, b)


# ---------------------------------------------------------------- 7. the board: no basket line, the price it says is the price
def board(home, mode="presenter", secs=10, voice="ฉากใหญ่สะใจ ตะลุยได้เต็มที่เลยค่ะ", cost="≈ 10 เครดิต (Omni 360p)", more=""):
    (home / "board.txt").write_text(f'1. [P {secs} วิ] ถือกล่องเกม — พากย์: "{voice}"\n📊 สรุป: 1 ช็อต\n- ช็อต 1: {secs} วิ {cost}\n{more}'
                                    "💳 เครดิตที่เหลือจากบัญชี Flow: ≈404 เครดิต (Omni 360p)\n", encoding="utf-8")
    return {"job": "k", "mode": mode, "workdir": str(home)}


def test_the_basket_word_stops_the_board(home):
    with pytest.raises(cj.Refused, match="ตะกร้า"):
        cj.cta_board_check(board(home, voice="พรีออเดอร์ ปักตะกร้าไว้ได้เลย"))
    cj.cta_board_check(board(home))
    cj.cta_board_check(board(home, mode="gameplay", voice="ปักตะกร้าไว้"))


def test_thirty_credits_for_a_ten_credit_shot(home):
    with pytest.raises(cj.Refused, match="= 10 เครดิต, not 30"):
        cj.credits_board_check(board(home, cost="≈ 30 เครดิต (Omni 360p)"))
    for cost in ("≈ 10 เครดิต (Omni 360p)", "≈ 30 เครดิต (Omni 720p)", "≈ 10 เครดิต (Lite) หรือ ≈ 10 เครดิต (Omni 360p)", "≈ 30 เครดิต", "(ถ้าต้อง gen ใหม่ +20 เครดิต (Omni 360p))",
                 "≈ 24 เครดิต (Omni 1.2)"):
        cj.credits_board_check(board(home, cost=cost))
    with pytest.raises(cj.Refused):
        cj.credits_board_check(board(home, more="รวม 10 วิ (Omni 360p: 6+4 วิ ≈20 เครดิต)\n"))


@pytest.mark.parametrize("extra", [["--check"], ["--hook-id", "gadget-2"]])
def test_both_board_steps_run_them(home, monkeypatch, capsys, extra):
    monkeypatch.setenv("CLIPJOB_HOOK_OK", "1")
    monkeypatch.setattr(cj, "vo_board_check", lambda j: [])
    monkeypatch.setattr(cj, "board_hands_check", lambda j: None)
    j = {**cj.intake_job("k", "Kirby", mode="product", workdir=str(home)), "photo": {"file": "r.jpg"}}
    cj.save(j)
    monkeypatch.setattr(cj, "showcase_board_check", lambda j: None)
    board(home, cost="≈ 30 เครดิต (Omni 360p)")
    assert cj.main(["board", "k", *extra]) == 1 and "not 30" in capsys.readouterr().err


# ---------------------------------------------------------------- 8. a headline looks for a place before it is dropped
def rect_fn(text, size, y):
    w = len(text) * size * 0.5
    return (360 - w / 2, y, 360 + w / 2, y + size * 1.3 + 12)


def test_the_opening_card_and_a_sticker_are_taken():
    rows = ag.graphics_on({"stickers": [{"x": 500, "y": 400, "size": 70, "start": 3.0, "end": 5.0}]}, {"end": 1.8, "rect": [80, 192, 592, 832]})
    entry, _ = ag.place_headline("ภาพลื่น", 0.5, 2.0, [], [], [], rect_fn, rows)
    assert entry is None and rows[1][2] == (460, 360, 540, 440) and ag.graphics_on({}, None) == []


def find(blocked, t0=0.5, t1=2.0, end=10.0, measured=((0.1, 9.5),), allowed=lambda a, b: ""):
    place = lambda a, b, sizes, chin, xs: ag.place_headline("ภาพลื่น", a, b, blocked, [], [], rect_fn, sizes=sizes, chin=chin, xs=xs)      # noqa: E731
    return ag.find_headline("ภาพลื่น", t0, t1, end, measured, allowed, place)


FULL = [80, 192, 592, 832]


def test_the_next_free_moment_is_taken_and_said():
    entry, note = find([(0, 3.0, FULL)])
    assert (entry["start"], entry["end"]) == (3.0, 4.5) and "moved from 0.5-2.0 s" in note
    entry, note = find([])
    assert entry["start"] == 0.5 and "moved" not in note
    entry, note = find([(0, 10, FULL)])
    assert entry is None and "left out" in note


def test_an_unmeasured_moment_is_no_free_place_and_a_reason_moves_it():
    assert find([(0, 3.0, FULL)], measured=((0.1, 2.9), (6.0, 9.5)))[0]["start"] >= 5.7
    entry, note = find([], allowed=lambda a, b: "the 3D insert is on" if a < 4 else "")
    assert entry["start"] == 4.0 and "the 3D insert is on" in note


def test_a_smaller_letter_before_the_chin():
    band = [(0, 10, [80, 192, 592, 500]), (0, 10, [80, 578, 592, 832])]                                 # 78 px free: size 46 needs 71.8 + step
    assert find(band)[0]["size"] in (46, 42)


def test_nearly_the_same_words_are_an_echo():
    assert gl.near_same("ภาพลื่นทุกเฟรม", "ภาพลื่นมาก") and not gl.near_same("ภาพลื่นทุกเฟรม", "ฉากเร็วไม่เบลอ")
    assert not gl.near_same("Samsung Odyssey จอเกม", "Samsung Odyssey สีสวย")
    report = {"subs": [[0.3, 2.89, "ภาพลื่นมาก"]], "sub_rects": [[219, 312, 411, 372]]}
    assert list(gl.echo_problems({"headlines": [{"text": "ภาพลื่นทุกเฟรม", "start": 0.5, "end": 2.0}]}, report))


# ---------------------------------------------------------------- 9. another kind of clip, the same job
def nextool(home, rows, **kw):
    wd = home / "work" / "nextool"
    wd.mkdir(parents=True)
    for f in ("board.txt", "shots.json", "shot1.txt", "img1.jpg", "ref1.jpg"):
        (wd / f).write_text("old", encoding="utf-8")
    j = {**cj.intake_job("nextool", "NexTool Gemini S30E flashlight", mode="presenter"), "stage": None, "production": "prompt", "character": "น้องมุก",
         "photo": {"file": "ref1.jpg"}, "real_size": {"text": "13 cm", "max_cm": 13}, "board": {"sent": cj.iso(time.time() - 60), "hook_id": "g-1"},
         "queued_behind": ["a"], "shots": cj.fresh_shots([8], "omni360"), **kw}
    j["shots"][0]["state"] = "packed"
    cj.save(j)
    db(home / "state.db", [(time.time() + dt, *r) for dt, *r in rows])
    return wd


def test_remode_keeps_the_job_and_asks_once(home, capsys):
    wd = nextool(home, [(5, "user", "เปลี่ยนเป็นคลิปมือ", None)])
    assert cj.main(["remode", "nextool", "hands", "--fix", "เปลี่ยนเป็นคลิปมือ"]) == 0
    res = json.loads(capsys.readouterr().out)
    j = cj.load("nextool")
    assert (j["mode"], j["stage"], j["status"], j["shots"], j["production"], j["character"]) == ("hands", "intake", "open", [], None, None)
    assert not j.get("board") and j["photo"] and j["real_size"]["max_cm"] == 13 and j["queued_behind"] == ["a"] and j["order"]["mode"] == "hands"
    assert sorted(os.listdir(wd)) == ["before-hands", "img1.jpg", "ref1.jpg"] and "ONE clarify" in res["next"]
    q = cj.approval_question(j)["question"]
    assert "🧑" in q and "✋" in q and "ตามที่บอก" in q
    new = {**cj.new_job("nextool", "hands", "x", shots=1, refs=("r",)), "job": "nextool"}
    assert cj.promote_intake(j, new)["photo"] == j["photo"]                                              # `new` opens it: no other slug


def test_remode_is_his_word_and_never_throws_a_render_away(home, capsys):
    nextool(home, [(5, "user", "สวยดี", None)])
    assert cj.main(["remode", "nextool", "hands", "--fix", "เปลี่ยนเป็นคลิปมือ"]) == 1 and "not found in Fix" in capsys.readouterr().err
    j = cj.load("nextool")
    j["shots"][0]["attempts"] = [{"via": "prompt"}]
    with pytest.raises(cj.Refused, match="second clip"):
        cj.remode(j, "hands", "สวยดี")
    with pytest.raises(cj.Refused, match="twin"):
        cj.remode({**j, "mode": "gameplay", "twin": "x"}, "hands", "สวยดี")


@pytest.mark.parametrize("row", [("user", "เปลี่ยนเป็นคลิปมือ", None), ("tool", tap("บอร์ด NexTool ผ่านไหมคะ", "มือ"), "clarify"),
                                 ("tool", tap("บอร์ด NexTool ผ่านไหมคะ", "เอาแบบมือแทน"), "clarify")])
def test_another_kind_in_the_answer_is_no_go_and_names_the_command(home, row):
    nextool(home, [(5, *row)])
    with pytest.raises(cj.Refused, match="remode nextool hands"):
        cj.board_gate(cj.load("nextool"), "presenter")


NEW = ["new", "nextool", "--mode", "hands", "--product", "NexTool", "--shots", "1"]


@pytest.mark.parametrize("stage,said", [(None, "เปลี่ยนเป็นคลิปมือ"), (None, "โอเค"), ("intake", "เปลี่ยนเป็นคลิปมือ")])
def test_new_in_the_other_mode_names_remode_not_a_slug(home, capsys, stage, said):
    """What IU types after his words: `new … --mode hands`, and that was the way to `nextool-gemini-s30e-hands`."""
    wd = nextool(home, [(5, "user", said, None)], stage=stage)
    assert cj.main([*NEW, "--ref", str(wd / "ref1.jpg")]) == 1
    err = capsys.readouterr().err
    assert "remode nextool hands" in err and "another slug" not in err


def test_a_board_does_not_turn_a_running_job_into_another_kind(home, capsys):
    nextool(home, [(5, "user", "เปลี่ยนเป็นคลิปมือ", None)])
    for extra in (["--check"], ["--hook-id", "g-1"]):
        assert cj.main(["board", "nextool", "--mode", "hands", *extra]) == 1 and "remode nextool hands" in capsys.readouterr().err
    assert cj.load("nextool")["mode"] == "presenter"
    cj.save({**cj.load("nextool"), "mode": "hands"})                                                   # the record it left behind on 12-26
    assert cj.main(["remode", "nextool", "hands", "--fix", "เปลี่ยนเป็นคลิปมือ"]) == 0 and cj.load("nextool")["shots"] == []


@pytest.mark.parametrize("text", ["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈8 เครดิต)", "ผ่าน แต่มือขวาถือให้มั่นๆ", "ผ่าน มือสวยดี", "เปลี่ยนฉากเป็นห้องครัว"])
def test_a_hand_in_his_words_is_not_a_mode(text):
    assert cj.mode_said("clarify: " + text, "presenter") is None


def test_a_film_that_cannot_be_used_offers_hands_too(home):
    j = {**cj.intake_job("n", "NexTool", mode="presenter", workdir=str(home)), "switched": {"from": "gameplay", "why": "คลีนรวม 1.0 วิ"}}
    q = cj.approval_question(j)
    assert "✋" in q["question"] and "มือ" in q["question"] and len(q["choices"]) <= 4
    assert cj.mode_said("clarify: มือ", "presenter") == "hands"


# ---------------------------------------------------------------- a shot lost at a one-frame cut (tixx-stand-fan-16, 12-26 22:01)
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="no ffmpeg")
@pytest.mark.parametrize("frames", [97, 101])
def test_a_one_frame_cut_keeps_the_shot(tmp_path, frames):
    """fps=30 leaves the last frame of a 97-frame shot before the offset: xfade never starts and the next shot is lost."""
    a, b = str(tmp_path / "a.mp4"), str(tmp_path / "b.mp4")
    for path, n in ((a, frames), (b, 48)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=90x160:r=24", "-frames:v", str(n), "-c:v", "libx264", "-preset", "ultrafast", path], check=True)
    d = pb.ffdur(a)

    def seam(pad):
        out = str(tmp_path / "o.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-i", b, "-filter_complex", f"[0:v]fps=30,{pad}format=yuv420p,settb=AVTB[v0];[1:v]fps=30,format=yuv420p,settb=AVTB[v1];"
                        f"[v0][v1]xfade=transition=fade:duration=0.04:offset={d - 0.04:.3f}[o]", "-map", "[o]", "-c:v", "libx264", "-preset", "ultrafast", out], check=True)
        return pb.ffdur(out)
    assert seam("") < d + 0.5 and abs(seam(pb.SEAM_PAD) - (d + 2 - 0.04)) < 0.1
    assert pp.SEAM_PAD == pb.SEAM_PAD
    for f in ("product_build.py", "post_presenter.py"):
        assert "{SEAM_PAD if " in open(os.path.join(HERE, f), encoding="utf-8").read()
