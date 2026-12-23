import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("clip_heartbeat", os.path.join(HERE, "clip_heartbeat.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)

JOB = {"job": "huawei-watchfit5", "status": "open", "shots": [{"k": 1, "state": "approved"}, {"k": 2, "state": "approved"}]}


def call(name, args="", ts=0):
    return {"role": "assistant", "content": "", "tool_name": None, "timestamp": ts,
            "tool_calls": json.dumps([{"function": {"name": name, "arguments": args}}])}


def result(name, ts):
    return {"role": "tool", "content": "{}", "tool_calls": None, "tool_name": name, "timestamp": ts}


def final(ts):
    return {"role": "assistant", "content": "ส่งแล้วค่ะ", "tool_calls": None, "tool_name": None, "timestamp": ts}


def test_quiet_mid_turn_sends_one_line_with_the_stage():
    msgs = [result("execute_code", 1000), call("execute_code", "x", 990),
            call("terminal", '{"command": "python3 send_status.py \\"เริ่ม post\\""}', 100)]
    line, st = hb.decide(1000 + 60, JOB, msgs, {})
    assert line and "post" in line and "เงียบมา 16 นาที" in line and st["sent"] == 1060
    assert hb.decide(1000 + 60, JOB, msgs, {}, sent=900)[0] is None    # send_photo stamped 2.7 min ago
    assert hb.decide(1200, JOB, msgs, st)[0] is None                  # its own line counts as seen


def test_recent_status_line_means_no_heartbeat():
    msgs = [result("terminal", 1000), call("terminal", "send_status.py ok", 900)]
    assert hb.decide(1100, JOB, msgs, {})[0] is None


def test_turn_ended_or_clarify_waits_on_fix():
    assert hb.decide(5000, JOB, [final(100)], {})[0] is None
    assert hb.decide(5000, JOB, [call("clarify", "{}", 100)], {})[0] is None


def test_no_open_job_no_line():
    import datetime as dt
    now = dt.datetime(2026, 11, 24, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    assert hb.open_job([{**JOB, "status": "delivered", "updated": "2026-11-24T11:00:00+07:00"}], now) is None
    assert hb.open_job([{**JOB, "updated": "2026-11-22T11:00:00+07:00"}], now) is None          # abandoned
    assert hb.open_job([{**JOB, "updated": "2026-11-24T11:00:00+07:00"}], now)["job"] == JOB["job"]
    assert hb.decide(5000, None, [result("terminal", 4990)], {})[0] is None


def test_stuck_turn_is_reported_once():
    msgs = [call("vision_analyze", "{}", 0)]
    line, st = hb.decide(25 * 60, JOB, msgs, {})
    assert line.startswith("⚠️") and "อ่านภาพ" in line
    assert hb.decide(30 * 60, JOB, msgs, st)[0] is None


def test_stage_names():
    assert hb.stage_of({"shots": [{"k": 1, "state": "submitted"}]}) == "gen ช็อต 1"
    assert hb.stage_of({"stage": "footage", "shots": []}) == "footage"
    assert hb.stage_of({"stage": "intake", "shots": []}) == "เตรียมงาน"


def test_no_cjk_in_lines():
    import send_status
    msgs = [result("browser_exec", 1000), call("browser_exec", "", 990)]
    line, _ = hb.decide(1000 + 16 * 60, JOB, msgs, {})
    assert line and send_status.cjk_hits(line) == []


def test_scratch_sender_counts_as_seen():
    msgs = [result("terminal", 1000), call("terminal", '{"command": "python3 sendphoto_ps2hdd.py ref.jpg"}', 950)]
    assert hb.decide(1000 + 10 * 60, JOB, msgs, {})[0] is None


def test_clipjob_status_is_not_a_message():
    msgs = [result("terminal", 1000), call("terminal", '{"command": "python3 scripts/clipjob.py status ps2"}', 990),
            call("terminal", '{"command": "python3 scripts/send_status.py hi"}', 0)]
    assert hb.decide(1000 + 16 * 60, JOB, msgs, {})[0] is not None
    assert hb.decide(1000 + 10 * 60, JOB, msgs, {})[0] is not None     # 'clipjob.py status' did not reset it
    msgs[2] = call("terminal", '{"command": "python3 status1_ps2hdd.py"}', 980)
    assert hb.decide(1000 + 10 * 60, JOB, msgs, {})[0] is None         # a scratch sender did


def test_photo_gate_past_the_cap_tells_fix_once():
    """cal-d-protein-1mo 2026-11-25: 191 min from intake to the board, all on one ad photo, Fix never asked.
    The ⏳ lines said "still working"; past the cap the line tells him the photo is the problem."""
    import datetime as dt
    t0 = dt.datetime(2026, 11, 25, 11, 43, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    job = {"job": "cal-d-protein-1mo", "status": "open", "stage": "intake", "shots": [],
           "started": t0.isoformat()}
    now = t0.timestamp() + 31 * 60
    msgs = [result("terminal", now - 30), call("terminal", "python3 /opt/data/cache/scratch/paint_cald.py", now - 40),
            call("terminal", "send_status.py x", now - 60)]          # a status line a minute ago
    line, st = hb.decide(now, job, msgs, {})
    assert line and "31" in line and "รูป" in line and st["prep_cap"] == "cal-d-protein-1mo"
    assert hb.decide(now + 600, job, msgs, st)[0] is None or "รูป" not in hb.decide(now + 600, job, msgs, st)[0]
    assert hb.decide(t0.timestamp() + 20 * 60, job, msgs, {})[0] is None          # under the cap: quiet rules
    boarded = {**job, "board": {"sent": t0.isoformat()}}
    assert hb.decide(now, boarded, msgs, {})[0] is None                          # board out: not the photo gate


def test_queued_order_is_not_the_running_job():
    """clipjob intake behind an open job stamps queued_behind; the heartbeat keeps naming the job ahead
    (and never sends the 30-min photo-gate line for an order that is only waiting its turn)."""
    import datetime as dt
    now = dt.datetime(2026, 11, 26, 14, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    hoodie = {"job": "yuedpao-hoodie", "status": "open", "updated": (now - dt.timedelta(minutes=40)).isoformat()}
    pants = {"job": "yuedpao-barrel-pants", "status": "open", "stage": "intake", "queued_behind": ["yuedpao-hoodie"],
             "updated": (now - dt.timedelta(minutes=5)).isoformat()}
    assert hb.open_job([hoodie, pants], now)["job"] == "yuedpao-hoodie"
    assert hb.open_job([{**hoodie, "status": "delivered"}, pants], now)["job"] == "yuedpao-barrel-pants"
    assert hb.open_job([pants], now)["job"] == "yuedpao-barrel-pants"       # the job ahead is gone: it runs now


def test_quiet_never_counts_from_before_the_job_started():
    """deli-trekking-pole 2026-11-30 09:08: 'เงียบมา 355 นาที' 3 min after intake (last reply was the night before)."""
    import datetime as dt
    start = dt.datetime(2026, 11, 30, 9, 5, 13).astimezone()
    job = {**JOB, "started": start.isoformat()}
    t0 = start.timestamp()
    msgs = [result("skill_view", t0 + 150), call("skill_view", "x", t0 + 140), final(t0 - 355 * 60)]
    assert hb.decide(t0 + 180, job, msgs, {})[0] is None               # 3 min into the job: nothing to say
    line, _ = hb.decide(t0 + 17 * 60, job, msgs, {})
    assert line and "เงียบมา 17 นาที" in line


def test_gameplay_past_the_time_box_tells_fix_once():
    """ittw-gameplay 2026-12-01 ran 349 min, rs3 351, gta6 498 (normal 🎬 = 70-120): no line ever told Fix the run
    was far past normal, so he never got the chance to say 'ship what you have'."""
    import datetime as dt
    t0 = dt.datetime(2026, 12, 1, 13, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    job = {"job": "ittw-gameplay", "status": "open", "mode": "gameplay", "stage": "footage", "shots": [],
           "started": t0.isoformat()}
    now = t0.timestamp() + 151 * 60
    msgs = [result("terminal", now - 30), call("terminal", "python3 windows.py tr.mp4", now - 40),
            call("terminal", "send_status.py x", now - 60)]
    line, st = hb.decide(now, job, msgs, {})
    assert line and "151" in line and "ส่งเท่าที่มี" in line and st["gameplay_cap"] == "ittw-gameplay"
    again = hb.decide(now + 600, job, msgs, st)[0]
    assert again is None or "ส่งเท่าที่มี" not in again                          # once per job
    assert hb.decide(t0.timestamp() + 140 * 60, job, msgs, {})[0] is None         # under the box: quiet rules
    assert hb.decide(now, {**job, "mode": "presenter"}, msgs, {})[0] is None      # 🧑 has its own pacing


def test_gameplay_time_box_skips_a_revision_and_counts_from_the_queue_gate():
    import datetime as dt
    t0 = dt.datetime(2026, 12, 1, 13, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    job = {"job": "g-1", "status": "open", "mode": "gameplay", "stage": "footage", "shots": [], "started": t0.isoformat()}
    now = t0.timestamp() + 200 * 60
    msgs = [result("terminal", now - 30), call("terminal", "python3 windows.py tr.mp4", now - 40),
            call("terminal", "send_status.py x", now - 60)]
    assert hb.decide(now, {**job, "revision": "ฟิก: แก้ซับ"}, msgs, {})[0] is None      # intake days ago
    assert hb.decide(now, job, msgs, {}, gate=t0.timestamp() + 100 * 60)[0] is None    # 100 min of own work
    line = hb.decide(now, job, msgs, {}, gate=t0.timestamp() + 40 * 60)[0]
    assert line and "160" in line


def test_a_lost_ai_wait_is_told_once(tmp_path):
    f = tmp_path / "shot1_a1.mp4"
    job = {"job": "a-1", "status": "open", "shots": [{"k": 1, "state": "approved", "attempts": [{"file_in": str(f)}]}]}
    side = tmp_path / "shot1_a1.mp4.ai.json"
    assert hb.ai_over(job, 5000) is None
    side.write_text(json.dumps({"state": "running", "beat": 4990}))
    assert hb.ai_over(job, 5000) is None
    side.write_text(json.dumps({"state": "done", "beat": 4000, "ended": 4000}))
    assert hb.ai_over(job, 5000) == 4000
    assert hb.decide(4300, job, [final(3000)], {}, ai=4000)[0] is None                # its own wake-up may still come
    line, st = hb.decide(5000, job, [final(3000)], {}, ai=4000)
    assert "ต่อ" in line and hb.decide(6000, job, [final(3000)], st, ai=4000)[0] is None
    assert hb.decide(5000, job, [final(4900)], {}, ai=4000)[0] is None                # IU just spoke
    side.write_text(json.dumps({"state": "done", "ended": 4000, "settled": True}))
    assert hb.ai_over(job, 5000) is None


def test_a_robot_shot_with_no_tile_after_twenty_two_minutes_is_told_once():
    """classy-denim 12-16: submitted, no tile in Flow for ~30 min, Fix heard nothing; 16 credits logged in the end."""
    import datetime as dt
    t0 = dt.datetime(2026, 12, 16, 14, 0, tzinfo=dt.timezone.utc)
    sub = {"via": "auto", "submitted_at": t0.isoformat()}
    job = {"job": "classy-denim", "status": "open", "shots": [{"k": 1, "state": "submitted", "attempts": [sub]}]}
    at = lambda m: t0.timestamp() + m * 60                               # noqa: E731
    msgs = [final(at(1))]                                                # her turn ended: the line goes out anyway
    assert hb.decide(at(21), job, msgs, {})[0] is None                   # acer-butterbear 12-14: ready at 20.3 min
    line, st = hb.decide(at(23), job, msgs, {})
    assert line and "ช็อต 1" in line and "23 นาที" in line and "ไม่กด gen ซ้ำ" in line and "ลองใหม่" not in line
    assert hb.decide(at(30), job, msgs, st)[0] is None                   # once per submit
    for done in ({"edit_id": "00f9"}, {"ready_at": "x"}, {"via": "prompt"}):
        j = {**job, "shots": [{"k": 1, "state": "submitted", "attempts": [{**sub, **done}]}]}
        assert hb.decide(at(23), j, msgs, {})[0] is None


def test_the_taps_are_swept_even_with_no_open_job(tmp_path, monkeypatch, capsys):
    import sys
    import types
    seen = []
    monkeypatch.setitem(sys.modules, "clipjob", types.SimpleNamespace(account_sweep=lambda: seen.append(1)))
    monkeypatch.setattr(hb, "JOBS", str(tmp_path))
    assert hb.main() == 0 and seen == [1] and capsys.readouterr().out == ""

    def no_token():
        raise SystemExit("TELEGRAM_BOT_TOKEN missing")
    monkeypatch.setitem(sys.modules, "clipjob", types.SimpleNamespace(account_sweep=no_token))
    assert hb.main() == 0 and capsys.readouterr().out == ""


def test_the_overlapping_order_is_the_running_one():
    import datetime as dt
    now = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    a = {**JOB, "updated": "2026-12-20T11:30:00+07:00"}
    b = {"job": "b", "status": "open", "queued_behind": [JOB["job"]], "updated": "2026-12-20T11:50:00+07:00"}
    assert hb.open_job([a, b], now)["job"] == JOB["job"]
    assert hb.open_job([a, {**b, "overlap_from": "2026-12-20T11:40:00+07:00"}], now)["job"] == "b"


def test_a_returned_clip_left_unread_is_told_to_fix_once():
    f = {"k": 1, "path": "/in/v.mp4", "at": 1000.0}
    assert hb.unread_line([("akam", f)], {}, 1000 + 19 * 60) == (None, {})
    line, stamp = hb.unread_line([("akam", f)], {"sent": 5}, 1000 + 21 * 60)
    assert line.startswith("📥 akam · ไฟล์ช็อต 1") and "ไม่ต้องส่งใหม่" in line and '"รับไฟล์ akam"' in line
    assert hb.unread_line([("akam", f)], stamp, 1000 + 90 * 60) == (None, stamp)
