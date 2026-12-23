"""The turn gate (Fix 2026-12-14): turngate's verdicts, clipjob's reading of state.db, the plugin's thread."""
import importlib.util
import json
import os
import sqlite3
import sys
import types

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import turngate as tg  # noqa: E402


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cj = _load("clipjob_turn", os.path.join(HERE, "clipjob.py"))
PLUGIN = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")


def rec(*states, mode="presenter", production="auto", **kw):
    return {"job": "al14", "status": "open", "mode": mode, "production": production, "events": [],
            "shots": [{"k": i + 1, "state": s, "attempts": []} for i, s in enumerate(states)], **kw}


def turn(text="ต่อ", **kw):
    return {"ended": True, "calls": "", "nudged": False, "unanswered": False, "said": [(100.0, text)] if text else [],
            "fix_at": 100.0, **kw}


def words(s):
    return [t for _, t in s["said"]]


def ask(j, t=None, told=None):
    return tg.decide([j], t or turn(), told or {}, float)


# ---------------------------------------------------------------- whose move
@pytest.mark.parametrize("states,word", [(["pending"], "reserve al14 1"), (["submitting"], "submitted al14 1"),
                                         (["submitted"], "ready al14 1"), (["approved", "pending"], "reserve al14 2"),
                                         (["approved"], "deliver al14")])
def test_ius_move_continues_with_the_next_step(states, word):
    res = ask(rec(*states))
    assert word in res["continue"] and res["continue"].startswith(tg.MARK) and res["n"] == 1
    assert "ไม่ต้องพิมพ์" in res["tell"]


@pytest.mark.parametrize("j", [rec("in_review"), rec("approved", "in_review"), rec("packed"), rec("failed"),
                               rec("failed", "pending"), rec(), rec(mode="gameplay", _held=True),
                               rec("pending", production=None), rec("approved", status="delivered")])
def test_fixs_move_or_no_flow_job_ends_the_turn(j):
    assert ask(j)["allow"]


def test_a_prompt_job_without_its_pack_is_ius_move():
    assert "pack al14" in ask(rec("pending", production="prompt"))["continue"]


def test_a_prompt_job_after_its_pack():
    got = rec("submitted", production="prompt"); got["shots"][0]["attempts"] = [{"via": "prompt"}]
    assert "ready al14 1" in ask(got)["continue"]                           # his file is in, not reviewed
    got["shots"][0]["attempts"] = [{"via": "auto"}]
    assert ask(got)["allow"]                                                # 🤖 render left behind by the switch


@pytest.mark.parametrize("text,fixs", [("ขอเปลี่ยนเป็นส่ง prompt มาเดี๋ยวผม gen เอง", True),
                                       ("Credit ไม่พอเปลี่ยนใจส่ง prompt ให้ผม gen เองครับ", True),
                                       ("ฟิกกดใน Flow เอง", True), ("ขอ prompt หน่อย", True),
                                       ("ไอยูส่ง prompt เข้า Flow หรือยัง", False), ("ขอ prompt ตัวละครใหม่", False),
                                       ("ส่ง prompt มาดูหน่อย", False), ("ส่ง prompt มาผม gen เองแล้วจะเช็คให้", True), ("ผมเลือกให้ไอยูทำเองได้เลยนี่นา", False),
                                       ("ให้ไอยูกดเองเลย", False), ("🤖 ไอยูกด Flow แทน · al14", False), ("ต่อ", False)])
def test_fix_takes_the_gen_over_in_words(text, fixs):
    """al14 12-14 12:25: the job record still said auto / submitted when Fix asked for the prompt instead. The answer is
    the usual pack (copy block, photos, character), so it is IU's move until that went out."""
    j = rec("submitted", events=[{"ts": "50", "msg": "production=auto"}])
    res = ask(j, turn(text, calls="al14"))["continue"]
    assert ("production al14 prompt" in res and "pack al14" in res) is fixs and ("Do not submit again" in res) is not fixs


def test_a_takeover_ends_when_he_hands_it_back_or_the_shots_are_in():
    j = rec("submitted", events=[{"ts": "50", "msg": "production=auto"}])
    mine = (90.0, "เดี๋ยวผม gen เอง")
    def handed(j, *said, **kw):
        return "production al14 prompt" in ask(j, turn(said=list(said), **kw)).get("continue", "")
    assert handed(j, (100.0, "ต่อ"), mine)                                  # still his
    assert not handed(j, (100.0, "ไอยูกดต่อให้หน่อย"), mine, calls="al14")
    assert not handed(j, (100.0, "ต่อ"), (40.0, "ฟิกกดเอง"))                 # an older job's answer
    assert not handed(rec("approved"), (100.0, "ต่อ"), mine)                # post is IU's
    assert handed(rec("in_review"), mine, calls="al14")                     # a review on screen does not hide the ask
    later = rec("in_review"); later["shots"][0]["review_sent"] = "95"
    assert ask(later, turn(said=[mine], calls="al14"))["allow"]             # a review sent after the ask answers it
    sent = rec("submitted"); sent["shots"][0]["attempts"] = [{"via": "prompt"}]
    assert "ready al14 1" in ask(sent, turn(said=[mine], calls="al14"))["continue"]     # his clip already came


def test_an_edited_prompt_goes_out_again_as_a_pack():
    j = rec("packed", production="prompt")
    assert ask(j)["allow"]
    j["_repack"] = [1]
    assert "pack al14 --shot 1" in ask(j)["continue"]


def test_an_unanswered_question_or_a_running_turn_is_left_alone():
    assert "clarify" in ask(rec("pending"), turn(unanswered=True))["why"]
    assert "already running" in ask(rec("pending"), turn(ended=False))["why"]


def test_a_turn_about_something_else_is_left_alone():
    assert "not about a clip job" in ask(rec("pending"), turn("วันนี้อากาศเป็นไง"))["why"]
    assert ask(rec("pending"), turn("ดูให้หน่อย", calls="clipjob.py status al14")).get("continue")
    assert ask(rec("pending"), turn("ดูให้หน่อย", nudged=True)).get("continue")


@pytest.mark.parametrize("text,hold", [("หยุดก่อน", True), ("พักงานนี้ไว้ก่อน", True), ("อย่าเพิ่งกด gen", True),
                                       ("ยกเลิกงานนี้", True), ("stop", True), ("รอก่อน", True),
                                       ("ไม่ต้องหยุดรอ ทำให้จบเลย", False), ("ห้ามหยุดกลางทาง", False),
                                       ("วันหยุดยาวนี้ขายดี ต่อเลย", False), ("ต่อ", False)])
def test_fixs_stop_words(text, hold):
    assert tg.on_hold([text]) is hold


def test_a_go_after_a_stop_lifts_it():
    assert tg.on_hold(["ต่อ", "หยุดก่อน"]) is False and tg.on_hold(["โอเค", "หยุดก่อน"]) is True


def test_a_wait_on_fix_holds_until_he_writes_again():
    j = rec("pending", events=[{"ts": "150", "msg": "wait: ขอรูปด้านหลังเครื่องจากฟิก"}])
    assert "wait on Fix" in ask(j)["why"]
    assert ask(j, turn(fix_at=200.0)).get("continue")                       # he answered


@pytest.mark.parametrize("what", ["iteration budget used up", "footage sourcing in progress", "ทำต่อรอบถัดไป",
                                  'พิมพ์ "ต่อ" เพื่อให้ไอยูทำต่อ'])
def test_a_wait_that_needs_nothing_from_fix_is_no_wait(what):
    assert ask(rec("pending", events=[{"ts": "150", "msg": f"wait: {what}"}])).get("continue")


def test_shall_i_go_on_is_no_wait_on_fix():
    """cear-wipes 12-14 19:58, word for word; a real choice (sleep-lace 14:30) still holds."""
    asks = "wait: ส่งคลิปตัดโฆษณาแล้ว (trimmed_8s.mp4, 8 วิ) — ให้ทำซับ/กราฟิก/ปก/แคปชันต่อไหม หรือ deliver ตามนี้เลย"
    assert ask(rec("approved", events=[{"ts": "150", "msg": asks}])).get("continue")
    real = "wait: ไม่มี render ขึ้นในโปรเจกต์: รอต่อ / ถือว่าไม่ผ่านแล้ว gen ใหม่ (+10 เครดิต) / ฟิกเช็คใน Flow เอง"
    assert ask(rec("pending", events=[{"ts": "150", "msg": real}]))["allow"]


YUEDPAO = ("Flow: ช็อต 1 ยังไม่ได้กด Start (0 เครดิต). แนบน้องพลอยได้แล้ว แต่ยืนยันชิปในช่องพรอมป์ไม่ได้ชัด และยังไม่ได้แนบ ref1 "
           "(ภาพเสื้อ) ทำต่อด้วยชิปที่ตรวจแล้วไหมคะ (ทำต่อ / ยกเลิกช็อตนี้)")


def test_shall_i_go_on_before_start_is_no_wait_on_fix():
    """yuedpao-xmas-tee 12-15 12:51, word for word: nothing was sent yet and the go was already his."""
    res = ask(rec("submitting", events=[{"ts": "150", "msg": "wait: " + YUEDPAO}]))
    assert "chipcheck.py" in res["continue"]


@pytest.mark.parametrize("real", [
    "คลิปเสร็จแล้วแต่ไม่มีที่วาง pill/headline บนช็อต 1: จะให้ใส่ pill ทับบริเวณขอบบน, ให้ไอยู gen ใหม่ 1 ช็อต (~8 เครดิต), หรือยกเลิกงานนี้?",
    "เปลี่ยนเป็นน้องมุกยังทำในงานนี้ไม่ได้ — ส่ง prompt ของน้องมิ้นท์ให้ใช้ต่อ (ส่งซ้ำแล้ว) หรือให้ไอยูเปิดงานใหม่ sleep-lace-2 ให้น้องมุกพร้อมขออนุมัติบอร์ดใหม่?",
    "ไม่มี render ขึ้นในโปรเจกต์: รอต่อ / ถือว่าไม่ผ่านแล้ว gen ใหม่ (+10 เครดิต) / ฟิกเช็คใน Flow เอง",
    "เครดิตเหลือ 4 ไม่พอ ทำต่อด้วย Lite พรุ่งนี้ไหมคะ", "Flow ปฏิเสธเพราะนโยบาย ทำต่อด้วย Lite ไหมคะ (ทำต่อ / ยกเลิก)",
    "Flow ให้ล็อกอิน Google ใหม่ ต้องใช้รหัสจากมือถือฟิก"])
def test_the_real_waits_of_the_past_still_hold(real):
    assert ask(rec("pending", events=[{"ts": "150", "msg": "wait: " + real}]))["allow"]
    assert tg.wait_refusal(rec("pending"), real) is None


def test_wait_refuses_shall_i_go_on_at_once(live, capsys):
    live.put(rec("submitting", shots=[{"k": 1, "state": "submitting", "attempts": [], "seconds": 8}], workdir="/nonexistent"))
    assert cj.main(["wait", "al14", YUEDPAO]) != 0
    assert "submitted al14 1" in capsys.readouterr().err
    assert not [e for e in cj.load("al14")["events"] if e["msg"].startswith("wait:")]
    assert tg.wait_refusal(rec("in_review"), YUEDPAO) is None               # his move already: nothing to order


@pytest.mark.parametrize("text,about", [("ใช่ทำต่อให้จบเลย", True), ("โอเค ต่อ", True), ("ลุยเลย", True), ("ทำให้เสร็จ", True),
                                        ("ต่อ", True), ("ต่อเน็ตบ้านยังไง", True), ("วันนี้อากาศเป็นไง", False),
                                        ("ขอรูปแมวหน่อย", False)])
def test_his_go_names_the_open_job(text, about):
    assert bool(ask(rec("pending"), turn(text)).get("continue")) is about


# ---------------------------------------------------------------- before the board
def intake(**kw):
    return {"job": "amd", "status": "open", "stage": "intake", "mode": "presenter", "production": None, "events": [],
            "shots": [], **kw}


def test_a_stop_before_the_board_is_ius_move():
    res = ask(intake(), turn("", calls="clipjob.py photo amd", said=[(100.0, "ลองดู … ทำคลิป shopee")]))
    assert "board amd --check" in res["continue"] and "photo amd" in res["continue"] and "บอร์ด" in res["tell"]
    assert "photo amd" not in ask(intake(photo={"verdict": "card"}))["continue"]
    assert "Q1" in ask(intake(mode=None))["continue"]
    assert "gameplay-clips" in ask(intake(mode="gameplay"))["continue"]      # 12-22: a 🎬 job is her move too
    assert ask(intake(status="cancelled"))["allow"]


def test_the_board_is_his_until_he_answers_it():
    j = intake(board={"sent": "150"})
    assert ask(j)["allow"]                                                  # his last word is older than the board
    res = ask(j, turn(said=[(160.0, "ผ่าน + ฟิกกดเอง 📝")], fix_at=160.0, calls="amd"))
    assert "new amd" in res["continue"]
    assert ask(j, turn(said=[(160.0, "แก้ storyboard")], fix_at=160.0, calls="amd"))["allow"]


def test_a_queued_order_waits_for_the_one_ahead():
    ahead, mine = rec("in_review"), intake(queued_behind=["al14"])
    assert tg.decide([ahead, mine], turn(), {}, float)["allow"]
    assert tg.decide([mine], turn(), {}, float).get("continue")


# ---------------------------------------------------------------- the cap
def test_three_nudges_on_one_state_then_one_line_to_fix():
    j, told, at = rec("pending"), {}, 101.0
    for n in (1, 2, 3):
        res = ask(j, turn(nudged=n > 1), told)
        assert res["n"] == n
        told = tg.record(told, res["job"], at + n, res["sig"], res["n"])
    res = ask(j, turn(nudged=True), told)
    assert res["capped"] == "al14" and "/model" in res["tell"] and "continue" not in res
    told = tg.record(told, "al14", at + 4, capped=True)
    assert "tell" not in ask(j, turn(nudged=True), told)                    # said once
    res = ask(j, turn(fix_at=300.0), told)                                  # he typed "ต่อ": a fresh three
    assert res["n"] == 1


def test_progress_restarts_the_count_but_a_note_does_not():
    j = rec("pending")
    told = {"al14": {"sig": tg.signature(j), "n": 2, "total": 2, "at": 101.0}}
    j["events"].append({"ts": "102", "msg": "note: ทำอยู่"})
    assert ask(j, told=told)["n"] == 3
    j["shots"][0]["state"] = "submitted"
    assert ask(j, told=told)["n"] == 1


def test_one_job_gets_ten_nudges_in_its_life():
    j = rec("pending")
    assert "in all" in ask(j, told={"al14": {"sig": "old", "n": 1, "total": tg.JOB_MAX, "at": 1.0}})["why"]


# ---------------------------------------------------------------- clipjob: state.db, the log, the CLI
NUDGE = tg.MARK + " 1/3 · al14] Automatic gate … พิมพ์ต่อ ผ่าน ช็อต 1 …"


def call(cmd):
    return json.dumps([{"id": "c", "function": {"name": "terminal", "arguments": json.dumps({"command": cmd})}}])


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "TURN_LOG", str(tmp_path / "turn.json"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "state.db"))
    t0 = cj.now()

    def put(j):
        j = {"updated": cj.iso(t0), "created": cj.iso(t0), **j}
        with open(os.path.join(cj.DIR, j["job"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(j, f)

    def rows(*msgs):
        """(role, content, tool_calls, tool_name), one second apart."""
        c = sqlite3.connect(cj.HERMES_DB)
        c.execute("DROP TABLE IF EXISTS messages")
        c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, "
                  "tool_calls TEXT, tool_name TEXT, tool_call_id TEXT, timestamp REAL)")
        c.executemany("INSERT INTO messages (session_id, role, content, tool_calls, tool_name, timestamp) VALUES "
                      "('s',?,?,?,?,?)", [(*m, t0 + i) for i, m in enumerate(msgs)])
        c.commit(); c.close()
    return types.SimpleNamespace(put=put, rows=rows, t0=t0)


def test_turn_state_reads_fixs_words_and_this_turns_calls(live):
    live.rows(("user", "หยุดก่อน", None, None), ("assistant", "ค่ะ", None, None),
              ("user", "ต่อ", None, None), ("assistant", "", call("clipjob.py status al14"), None),
              ("tool", "{}", None, "terminal"), ("assistant", "ถ้าฟิกพิมพ์ต่ออีกครั้ง …", None, None))
    s = cj.turn_state("s")
    assert s["ended"] and words(s) == ["ต่อ", "หยุดก่อน"] and "status al14" in s["calls"] and not s["nudged"]
    assert s["fix_at"] == pytest.approx(live.t0 + 2)
    assert cj.turn_state("other") is None and cj.turn_state("s", "/nonexistent") is None


def test_turn_state_a_nudge_is_not_fix(live):
    live.rows(("user", "ต่อ", None, None), ("assistant", "…", None, None), ("user", NUDGE, None, None),
              ("assistant", "…", None, None))
    s = cj.turn_state("s")
    assert s["nudged"] and words(s) == ["ต่อ"] and s["fix_at"] == pytest.approx(live.t0)


def test_turn_state_reads_past_the_out_of_tool_calls_row(live):
    live.rows(("user", "ต่อ", None, None), ("assistant", "", call("clipjob.py status al14"), None),
              ("tool", "{}", None, "terminal"), ("user", "You've reached the maximum number of tool-calling …", None, None),
              ("assistant", "สรุป … บอก ต่อ ได้เลยค่ะ", None, None))
    s = cj.turn_state("s")
    assert "status al14" in s["calls"] and words(s) == ["ต่อ"]


def test_turn_state_clarify_answers_and_silence(live):
    def clarify(status, said=""):
        return ("tool", json.dumps({"responses": [{"status": status, "user_response": said}]}), None, "clarify")
    live.rows(("user", "ทำคลิป", None, None), clarify("unanswered"), ("assistant", "…", None, None))
    assert cj.turn_state("s")["unanswered"]
    live.rows(("user", "ทำคลิป", None, None), clarify("unanswered"), clarify("answered", "ผ่าน"),
              ("assistant", "…", None, None))
    s = cj.turn_state("s")
    assert not s["unanswered"] and words(s) == ["ผ่าน", "ทำคลิป"]


def test_turn_state_a_new_message_means_the_turn_is_not_over(live):
    live.rows(("assistant", "…", None, None), ("user", "ต่อ", None, None))
    assert not cj.turn_state("s")["ended"]
    live.rows(("user", "ต่อ", None, None), ("assistant", "", call("ls"), None))
    assert not cj.turn_state("s")["ended"]


def test_turn_state_reads_past_the_session_meta_row(live):
    """Hermes writes a `session_meta` row right after the answer that ends a session's FIRST turn. The board tap always
    sits in that turn: 2026-12-15 rx6500 / ultra5-225 / yuedpao all stopped there, the gate read "a new turn is already
    running" and Fix typed "ต่อ" each time."""
    tap = json.dumps({"responses": [{"status": "answered", "user_response": "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈8 เครดิต)"}]})
    first = (("user", "ทำคลิป shopee 8 วิ", None, None), ("tool", tap, None, "clarify"),
             ("assistant", "", call("clipjob.py shots al14"), None), ("tool", "{}", None, "terminal"),
             ("assistant", "ยังไม่ได้ gen … ถ้าฟิกโอเค ไอยูจะเปิด Chrome", None, None), ("session_meta", "", None, None))
    live.put(rec("pending"))
    live.rows(*first)
    assert cj.turn_state("s")["ended"] and "reserve al14 1" in cj.turn_gate("s")["continue"]
    live.rows(*first, ("user", "ok", None, None))                           # he typed inside the pause: his turn runs
    assert cj.turn_gate("s") == {"allow": True, "why": "a new turn is already running"}


def test_the_order_to_gen_says_chrome_down_is_hers_to_start():
    assert "start it yourself" in ask(rec("pending"))["continue"]


def test_turn_gate_end_to_end_counts_before_it_is_sent(live, capsys):
    assert cj.turn_gate("s") == {"allow": True, "why": "no open job"}
    live.put(rec("pending"))
    assert "unreadable" in cj.turn_gate("s")["why"]                         # no state.db: never a nudge
    live.rows(("user", "ต่อ", None, None), ("assistant", "ถ้าฟิกพิมพ์ต่ออีกครั้ง …", None, None))
    assert cj.main(["turn-gate", "--session", "s"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res.pop("continue").startswith(tg.MARK)
    assert cj.main(["turn-count", "--verdict", json.dumps(res)]) == 0
    assert json.loads(capsys.readouterr().out)["counted"] == "al14"
    assert cj.turn_log()["al14"]["n"] == 1
    assert cj.load("al14")["events"][-1]["msg"] == "auto-continue 1/3"
    assert cj.turn_gate("s")["n"] == 2


def test_turn_commands_fail_open(live, monkeypatch, capsys):
    def boom(*a, **k):
        raise OSError("disk full")
    for cmd, fn, args in (("turn-gate", "turn_gate", ["--session", "s"]), ("turn-count", "turn_count", ["--verdict", "{}"]),
                          ("turn-tell", "tg", ["--verdict", '{"tell": "x"}'])):
        monkeypatch.setattr(cj, fn, boom)
        assert cj.main([cmd, *args]) == 0
        res = json.loads(capsys.readouterr().out)
        assert res["allow"] and "disk full" in res["error"] and "counted" not in res


def test_turn_tell_sends_no_keyboard(live, monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p, **k: sent.append((m, p)) or {"message_id": 7})
    cj.main(["turn-tell", "--verdict", '{"tell": "▶️ x"}'])
    assert sent == [("sendMessage", {"chat_id": cj.CHAT, "text": "▶️ x"})]
    assert json.loads(capsys.readouterr().out) == {"sent": 7}


@pytest.mark.parametrize("wrap", ["", "[INTERNAL NOTIFICATION — generated by the gateway]\n\n", "Plugin message:\n"])
def test_no_reader_takes_a_nudge_for_fix(live, wrap):
    live.rows(("user", "ต่อ", None, None), ("assistant", "…", None, None), ("user", wrap + NUDGE, None, None),
              ("assistant", "…", None, None))
    assert cj.turn_state("s")["nudged"] and words(cj.turn_state("s")) == ["ต่อ"]
    assert [t for _, t in cj.board_replies(live.t0 - 1)] == ["ต่อ"]
    assert cj.fix_said("ผ่าน ช็อต 1", live.t0 - 1) is False and cj.fix_said("ต่อ", live.t0 - 1) is True
    assert cj.session_reads("s")[1] == pytest.approx(live.t0)               # the vision count does not restart


# ---------------------------------------------------------------- the plugin
class Ctx:
    def __init__(self, accepts=True):
        self.sent, self.accepts = [], accepts

    def in_delegated_child(self):
        return False

    def fork_origin(self):
        return None

    def inject_message(self, text, session_key=None):
        self.sent.append((text, session_key))
        return self.accepts


@pytest.fixture
def shim(tmp_path, monkeypatch):
    if not os.path.exists(PLUGIN):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    m = _load("cvg_turn", PLUGIN)
    monkeypatch.setattr(m, "JOBS", str(tmp_path)); monkeypatch.setattr(m, "TURN_DELAY_S", 0)
    monkeypatch.setattr(m, "_session_key", lambda: "telegram:1")
    monkeypatch.setattr(m, "_waited_on", lambda key: None)
    (tmp_path / "al14.json").write_text(json.dumps({"status": "open", "mode": "presenter"}))

    class Now:                                                             # the thread, run in place
        def __init__(self, target, args, **k):
            self.run = lambda: target(*args)

        def start(self):
            self.run()
    monkeypatch.setattr(m.threading, "Thread", Now)
    m.asked = []

    def clipjob(cmd, *a):
        m.asked.append(cmd)
        return dict(m.answers[cmd])
    m.answers = {"turn-gate": {"continue": NUDGE, "job": "al14", "sig": "x", "n": 1, "tell": "▶️"},
                 "turn-count": {"counted": "al14", "n": 1}, "turn-tell": {"sent": 1}}
    monkeypatch.setattr(m, "_clipjob", clipjob)
    return m


END = {"session_id": "s", "completed": True, "failed": False, "interrupted": False, "platform": "telegram",
       "turn_exit_reason": "text", "model": "m"}


def test_plugin_registers_its_hooks_and_sweeps_the_taps_after_every_telegram_turn(shim, monkeypatch):
    hooks = []
    shim.register(types.SimpleNamespace(register_hook=lambda name, fn: hooks.append(name)))
    assert hooks == ["pre_tool_call", "on_session_end", "pre_gateway_dispatch"]
    regs, ran = {}, []
    shim.register(types.SimpleNamespace(register_hook=regs.__setitem__))
    monkeypatch.setattr(shim, "SWEEP_DELAY_S", 0); monkeypatch.setattr(shim, "_clipjob", lambda *cmd: ran.append(cmd) or {"swept": []})
    monkeypatch.setattr(shim, "_job_open", lambda: False)                      # his account tap is for a finished job
    regs["on_session_end"](session_id="s", platform="cli"); regs["on_session_end"](session_id="s", platform="telegram")
    assert ran == [("account-sweep",)]
    with open(os.path.join(os.path.dirname(PLUGIN), "plugin.yaml"), encoding="utf-8") as f:
        manifest = f.read()
    assert all(h in manifest for h in hooks)


def test_plugin_counts_then_sends_then_tells(shim):
    ctx = Ctx()
    shim._on_turn_end(ctx, **END)
    assert shim.asked == ["turn-gate", "turn-count", "turn-tell"] and ctx.sent == [(NUDGE, "telegram:1")]


def test_plugin_a_turn_out_of_tool_calls_is_a_stop_too(shim):
    ctx = Ctx()
    shim._on_turn_end(ctx, **{**END, "completed": False, "turn_exit_reason": "max_iterations_reached(250/250)"})
    assert ctx.sent


@pytest.mark.parametrize("kw", [{"platform": "cli"}, {"platform": "cron"}, {"completed": False}, {"failed": True},
                                {"interrupted": True}])
def test_plugin_leaves_other_turn_ends_alone(shim, kw):
    ctx = Ctx()
    shim._on_turn_end(ctx, **{**END, **kw})
    assert not shim.asked and not ctx.sent


def test_plugin_asks_nothing_without_an_open_job(shim, tmp_path):
    (tmp_path / "al14.json").write_text(json.dumps({"status": "delivered", "mode": "presenter"}))
    shim._cache["mtime"] = None
    shim._on_turn_end(Ctx(), **END)
    assert not shim.asked


def test_plugin_does_not_send_what_it_could_not_count(shim):
    ctx = Ctx()
    shim.answers["turn-count"] = {"allow": True, "error": "OSError: disk full"}
    shim._on_turn_end(ctx, **END)
    assert not ctx.sent and "turn-tell" not in shim.asked


def test_plugin_does_not_announce_a_refused_injection(shim):
    ctx = Ctx(accepts=False)
    shim._on_turn_end(ctx, **END)
    assert ctx.sent and "turn-tell" not in shim.asked


def test_plugin_the_cap_line_goes_out_without_a_nudge(shim):
    ctx = Ctx()
    shim.answers["turn-gate"] = {"allow": True, "why": "3 nudges", "capped": "al14", "tell": "⚠️"}
    shim._on_turn_end(ctx, **END)
    assert not ctx.sent and shim.asked == ["turn-gate", "turn-count", "turn-tell"]


def test_plugin_waits_for_a_background_command(shim, monkeypatch):
    monkeypatch.setattr(shim, "_waited_on", lambda key: "python3 post_presenter.py")
    shim._on_turn_end(Ctx(), **END)
    assert not shim.asked


def test_plugin_flows_chrome_is_not_a_background_wait(tmp_path, monkeypatch):
    if not os.path.exists(PLUGIN):
        pytest.skip("plugin source lives in the repo")
    m = _load("cvg_turn2", PLUGIN)
    procs = {"1": ("chromium --remote-debugging-port=9222", True, "running"), "2": ("ffmpeg old", True, "exited"),
             "3": ("sleep 999", False, "running")}
    reg = types.SimpleNamespace(
        list_sessions=lambda session_key=None: [{"session_id": i, "status": s, "command": c}
                                                for i, (c, _, s) in procs.items()],
        get=lambda i: types.SimpleNamespace(command=procs[i][0], notify_on_complete=procs[i][1]))
    mod = types.ModuleType("terminal_backends.process_registry"); mod.process_registry = reg
    monkeypatch.setitem(sys.modules, "terminal_backends", types.ModuleType("terminal_backends"))
    monkeypatch.setitem(sys.modules, "terminal_backends.process_registry", mod)
    assert m._waited_on("k") is None
    procs["4"] = ("python3 post_presenter.py", True, "running")
    assert m._waited_on("k") == "python3 post_presenter.py"


BLOCKED = ('{"error": "pre_tool_call plugin \'clip-vision-gate\' timed out or is still running (disable or fix plugin '
           '\'clip-vision-gate\' if tools remain blocked)"}')


def test_a_turn_that_ended_on_the_plugin_timeout_block_is_waited_out_not_nudged(live):
    """screw-extractor 12-16 09:02: every tool refused ~1 min after a hook timeout; 3 nudges in 54 s, then Fix's "ต่อ"."""
    live.put({"job": "screw", "status": "open", "mode": "presenter", "shots": [], "board": None})
    live.rows(("user", "ทำคลิป screw", None, None), ("assistant", "", call("clipjob.py status screw"), None),
              ("tool", BLOCKED, None, "execute_code"), ("assistant", "ฟิกช่วยแก้ plugin ให้หน่อยค่ะ", None, None))
    assert cj.turn_state("s")["blocked"] is True
    res = cj.turn_gate("s")
    assert res["allow"] and res["retry"] == cj.PLUGIN_BLOCK_S and "continue" not in res
    assert "retry" not in cj.turn_gate("s", retry=False)
    live.rows(("user", "ทำคลิป screw", None, None), ("assistant", "", call("clipjob.py status screw"), None),
              ("tool", "{}", None, "terminal"), ("assistant", "…", None, None))
    assert cj.turn_state("s")["blocked"] is False and "retry" not in cj.turn_gate("s")


def test_the_plugin_asks_once_more_after_the_block(shim):
    shim.answers["turn-gate"] = {"allow": True, "why": "block", "retry": 0.01}
    seen = []
    first = shim._clipjob

    def clipjob(cmd, *a):
        seen.append((cmd, a))
        if a[-1:] == ("--no-retry",):
            return {"continue": NUDGE, "job": "al14", "sig": "x", "n": 1, "tell": "▶️"}
        return first(cmd, *a)
    shim._clipjob = clipjob
    ctx = types.SimpleNamespace(in_delegated_child=lambda: False, fork_origin=lambda: None, sent=[],
                                inject_message=lambda text, session_key=None: ctx.sent.append(text) or True)
    shim._on_turn_end(ctx, **END)
    assert [c for c, _ in seen][:2] == ["turn-gate", "turn-gate"] and seen[1][1][-1] == "--no-retry"
    assert ctx.sent == [NUDGE]


def test_a_gate_past_its_wall_clock_lets_the_call_run(monkeypatch, tmp_path):
    """The hook must return before Hermes' 30 s cap whatever the subprocess does (a stalled spawn under load)."""
    if not os.path.exists(PLUGIN):
        pytest.skip("plugin source lives in the repo")
    import time as _t
    m = _load("cvg_wall", PLUGIN)
    monkeypatch.setattr(m, "WALL_S", 0.3); monkeypatch.setattr(m, "JOBS", str(tmp_path))
    (tmp_path / "a.json").write_text(json.dumps({"status": "open", "mode": "presenter"}))
    monkeypatch.setattr(m.subprocess, "run", lambda cmd, **k: _t.sleep(2) or None)
    t0 = _t.monotonic()
    assert m._pre_tool_call("terminal", {"command": "ls"}) is None
    assert _t.monotonic() - t0 < 1.0


# ---------------------------------------------------------------- two clips overlapping (Fix 2026-12-20)
@pytest.mark.parametrize("j,yes", [
    (rec("packed", production="prompt"), True), (rec("packed", "approved", production="prompt"), True),
    (rec("pending", production="prompt"), False), (rec("approved", production="prompt"), False),
    (rec("packed", production="prompt", _repack=[1]), False),                              # an edited prompt is hers to send again
    (rec("approved", _ai={"left": 20, "waiter": True}), True), (rec("approved", _ai={"left": 20, "waiter": False}), False),
    (rec("in_review"), False), (rec("submitted"), False),                                  # 🤖 holds the one Chrome
    (rec(mode="gameplay"), False), (intake(), False), (intake(board={"sent": "150"}), False),
    (rec(mode="gameplay", events=[{"ts": "1", "msg": "wait: ขอลิงก์เทรลเลอร์"}, {"ts": "2", "msg": "note: x"}]), True),
    (rec("pending", events=[{"ts": "1", "msg": "wait: next turn"}]), False),
    ({**rec("packed", production="prompt"), "status": "delivered"}, False)])
def test_parked_is_said_positively(j, yes):
    assert tg.parked(j) is yes


def test_the_older_clip_first_then_the_overlapping_one():
    a, b = rec("packed", production="prompt"), intake(queued_behind=["al14"], _held=False)
    assert "job amd" in tg.decide([a, b], turn(calls="pack al14"), {}, float)["continue"]
    a["shots"][0].update(state="approved")                                                # his file came in: A's post first
    assert "job al14" in tg.decide([a, {**b, "_held": True}], turn(calls="amd"), {}, float)["continue"]
    mine = intake(board={"sent": "150"}, _held=False, _said=[])
    assert tg.decide([mine], turn(said=[(160.0, "ผ่าน · al14")], calls="amd"), {}, float)["allow"]      # not B's board answer


# ---------------------------------------------------------------- 🎬 jobs (review 12-22: hooray 6 h, atelier, nacon-ft)
def gp(*events, **kw):
    return rec(mode="gameplay", production=None, events=[{"ts": "2026-12-22T07:00:00+07:00", "msg": m} for m in events],
               **{"job": "hooray", **kw})


def test_open_gameplay_job_is_ius_move():
    res = ask(gp("intake", "note: 🎬 opened; brand sources found, source_check not run yet"))
    assert res["continue"] and "gameplay-clips" in res["continue"] and "source_check not run yet" in res["continue"]
    assert "status hooray" in res["continue"] and res["job"] == "hooray"


def test_twin_never_started_says_so():
    res = ask(gp("intake (🎬 twin of nacon, queued behind it)", "twin line msg 1", "created (from intake)",
                 job="nacon-ft", twin="nacon"))
    assert "คู่ของ nacon ยังไม่ได้เริ่ม" in res["tell"] and "first step" in res["continue"]


@pytest.mark.parametrize("kw", [{"_held": True}, {"status": "delivered"}, {"status": "cancelled"}])
def test_held_or_closed_gameplay_job_ends_the_turn(kw):
    assert ask(gp("intake", **kw))["allow"]


def test_gameplay_wait_on_fix_ends_the_turn():
    j = gp("intake", "wait: ฟุตเทจมีตัวหนังสือตลอด เลือก: เปลี่ยนเป็น 🧑 / ยกเลิก")
    for e in j["events"]:
        e["ts"] = "200"                     # after Fix's last message (fix_at 100); ask() reads ts with float()
    assert ask(j)["allow"]


def test_gameplay_progress_changes_the_signature():
    a, b = gp("intake"), gp("intake", "windows: 3 windows")
    assert tg.signature(a) != tg.signature(b)
    assert tg.signature(gp("intake")) == tg.signature(gp("intake", "note: still thinking"))


# ---------------------------------------------------------------- a file Fix sent back and nobody took in
def _reply(path, job="akam", k=1):
    return (f'[Replying to: "[ช็อต {k} · {job}] ช็อต {k}/1 · 9:16 · Omni 1.2 Flash 360p · 10 วิ\nprompt …"]\n\n'
            f"[Video attached at: {path} | 10.0s]\n[Video frames from {path} …]")


def _inbox(path, rows):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, tool_calls TEXT, "
              "tool_name TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s', ?, ?, ?)", rows)
    c.commit(); c.close()
    return str(path)


def test_a_returned_clip_nobody_ingested_is_found(tmp_path):
    """akam-4g-solar-cam 12-23 17:12: his mp4 arrived, a background notice took the turn, the job stayed `packed`."""
    mp4 = tmp_path / "video_d7.mp4"; mp4.write_bytes(b"v"); t = cj._epoch("2026-12-23T17:12:11+07:00")
    db = _inbox(tmp_path / "s.db", [("user", _reply(mp4), t), ("user", "[IMPORTANT: Background process proc_1 completed", t + 4)])
    j = {"job": "akam", "mode": "presenter", "production": "prompt", "status": "open",
         "shots": [{"k": 1, "state": "packed", "attempts": []}],
         "events": [{"ts": "2026-12-23T17:09:34+07:00", "msg": "packed shots [1]"}]}
    assert cj.unread_file(j, db) == {"k": 1, "path": str(mp4), "at": t}
    taken = {**j, "shots": [{"k": 1, "state": "regen_approved", "attempts": [{"source": str(mp4)}]}]}
    assert cj.unread_file(taken, db) is None                                       # in, and he asked for a new one
    assert cj.unread_file({**j, "job": "other"}, db) is None and cj.unread_file({**j, "production": "auto"}, db) is None
    assert cj.unread_file({**j, "shots": [{"k": 1, "state": "in_review", "attempts": []}]}, db) is None
    again = {**j, "events": [*j["events"], {"ts": "2026-12-23T18:00:00+07:00", "msg": "packed shots [1]"}]}
    assert cj.unread_file(again, db) is None                                       # a newer prompt went out after that file
    mp4.unlink(); assert cj.unread_file(j, db) is None
    assert cj.unread_file(j, str(tmp_path / "none.db")) is None


def test_a_returned_clip_is_ius_move_even_after_another_jobs_turn():
    got = {**rec("packed", production="prompt"), "_file": {"k": 1, "path": "/in/v.mp4", "at": 1.0}}
    res = ask(got, turn("ขอบคุณครับ", calls="wd-hdd"))
    assert "ingest al14 /in/v.mp4 --shot 1" in res["continue"] and "never ask him to send it again" in res["continue"].lower().replace("never tell him you are waiting for it, ", "")
    assert not tg.parked(got) and tg.parked({**got, "_file": None})
    assert ask({**got, "_file": None}, turn("ขอบคุณครับ", calls="wd-hdd"))["allow"]


def test_the_turn_gate_reads_the_inbox_and_takes_the_file_first(tmp_path, monkeypatch):
    mp4 = tmp_path / "v.mp4"; mp4.write_bytes(b"v"); t = cj.now()
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(tmp_path / "jobs")
    monkeypatch.setattr(cj, "TURN_LOG", str(tmp_path / "turn.json"))
    for name, state in (("akam", "packed"), ("wd-hdd", "pending")):
        json.dump({"job": name, "mode": "presenter", "production": "prompt", "status": "open", "product": name, "updated": cj.iso(t),
                   "created": cj.iso(t - 900), "workdir": str(tmp_path), "events": [], "shots": [{"k": 1, "state": state, "attempts": []}]},
                  open(tmp_path / "jobs" / f"{name}.json", "w"))
    db = _inbox(tmp_path / "s.db", [("user", _reply(mp4), t - 60), ("assistant", "wd-hdd เสร็จแล้วค่ะ รอคลิปจากฟิกได้เลย", t - 5)])
    assert "ingest akam" in cj.turn_gate("s", db=db)["continue"]
