#!/usr/bin/env python3
"""Status heartbeat for a running clip job — a line to Fix when Hermes has gone quiet mid-run.

huawei-watchfit5 (2026-11-23): post ran 73 min without one message (house-rules -> Status lines asks for a
line per stage, but a 5-minute reasoning turn cannot send anything) and Fix had to ask "ค้างไหม". This runs
from Hermes' cron in no-agent mode (stdout is delivered to Fix as is, nothing printed = nothing sent):

  hermes cron create "every 5m" --name "clip heartbeat" --no-agent --script clip_heartbeat.py \
      --deliver telegram:<chat> --failure-deliver local

It prints ONE line when all hold:
  - a clip job is open (/opt/data/clips/jobs/*.json, status "open");
  - the agent is mid-turn: its newest message is a tool call or a tool result, not a final reply and not a
    `clarify` waiting for Fix (a turn that ended or waits on him is his move; no nagging);
  - nothing Fix could see went out for QUIET_MIN minutes: a final reply, a `clarify`, a call naming a sender
    (send_* / *status* scripts, clipjob ready|pack|deliver, the Bot API), the last-sent stamp send_status.py /
    send_photo.py write, or this heartbeat's own last line.
A turn with no new message for STUCK_MIN minutes gets a different line (maybe hung) once. A job still before its
board PREP_CAP_MIN after intake gets one line naming the photo gate, so Fix can answer it (his message interrupts
the turn) — cal-d-protein-1mo 2026-11-25: 191 min of hand pixel work on one ad photo, never asked. A 🎬 job past
GAMEPLAY_CAP_MIN gets one line offering "ship what you have" (ittw-gameplay 349 min, 2026-12-01). An AI upscale that ended
AI_IDLE_MIN ago with nobody back at work gets one line: the `ai-wait` that should have woken the agent was lost.
Always exits 0 (a failing cron job only notifies `local`).
"""
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import sys
import time

QUIET_MIN = 15                          # replayed on ps2-hdd-175: 10 min = 17 lines in 4 h, noise
STUCK_MIN = 20
GAMEPLAY_CAP_MIN = 150                  # 🎬 normal 70-120 min; ittw 349, rs3 351, gta6 498 never said so (12-02)
AI_IDLE_MIN = 10
FILE_IDLE_MIN = 20                      # his mp4 sent back and not ingested: 38 files, the slowest taken in after 10 min
NO_TILE_MIN = 22                        # 🤖 submit -> `edit-id` 1.3-10.9 min on 20 shots 12-09..12-17, but 5 shots that
#                                         never got one were ready after 10.4-20.3 min; classy-denim 12-16 never got a
#                                         tile and Fix heard nothing for ~30 min (16 credits logged)
PREP_CAP_MIN = 30                       # intake -> board; cal-d-protein-1mo 2026-11-25 spent 191 min on one photo
DB = os.environ.get("HERMES_STATE_DB", "/opt/data/state.db")
JOBS = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")
STAMP = os.environ.get("HEARTBEAT_STAMP", "/opt/data/clips/logs/heartbeat.json")
SKILL_SCRIPTS = os.environ.get("CLIP_SKILL_SCRIPTS", "/opt/data/skills/shopee-clip/scripts")
SENT = os.environ.get("CLIP_SENT_STAMP", "/opt/data/clips/logs/last-sent.json")   # send_status / send_photo
# a call naming a sender script put something on his phone — send_status.py, send_photo.py and a scratch
# sendphoto_x.py / status1_x.py alike — but `clipjob.py status` (run all the time) sends nothing
SENDER_RX = re.compile(r"\b\w*(?:send|status)\w*\.py\b|clipjob\.py (?:ready|pack|deliver)\b|api\.telegram\.org")
FRESH_H = 12                                    # an open job untouched this long is abandoned, not running
TOOL_TH = {"vision_analyze": "อ่านภาพ", "terminal": "รันสคริปต์", "execute_code": "รันสคริปต์",
           "browser_exec": "คุม Chrome", "write_file": "เขียนไฟล์", "read_file": "อ่านไฟล์", "patch": "แก้ไฟล์"}


def calls(msg):
    try:
        return [c.get("function") or {} for c in json.loads(msg.get("tool_calls") or "[]")]
    except (ValueError, TypeError):
        return []


def is_visible(msg):
    """Did this message put something on Fix's phone?"""
    if msg["role"] != "assistant":
        return False
    cs = calls(msg)
    if not cs:
        return bool((msg.get("content") or "").strip())
    return any(c.get("name") == "clarify" or SENDER_RX.search(c.get("arguments") or "") for c in cs)


def open_job(jobs, now=None):
    now = now or dt.datetime.now().astimezone()
    def fresh(j):
        try:
            return (now - dt.datetime.fromisoformat(j.get("updated") or "")).total_seconds() < FRESH_H * 3600
        except (TypeError, ValueError):
            return False
    live = [j for j in jobs if j.get("status") == "open" and fresh(j)]
    # a queued order (clipjob intake behind another open job) is not the one running: naming it, or its
    # 30-min photo-gate line, would be wrong while the job ahead is still open
    names = {j["job"] for j in live}
    # ... unless it started because that one waits on Fix or the AI upscale (overlap_from, clipjob.may_start)
    live = [j for j in live if j.get("overlap_from") or not names & set(j.get("queued_behind") or ())] or live
    return max(live, key=lambda j: j.get("updated") or "") if live else None


def stage_of(job):
    shots = job.get("shots") or []
    if job.get("stage") and job["stage"] != "intake":
        return job["stage"]
    if not shots:
        return "เตรียมงาน"
    gen = ("reserved", "submitting", "submitted")
    if any(s.get("state") in gen for s in shots):
        k = next(s["k"] for s in shots if s.get("state") in gen)
        return f"gen ช็อต {k}"
    if all(s.get("state") == "approved" for s in shots):
        return "post (ซับ/กราฟิก/ปก)"
    return "รีวิวช็อต"


def job_start(job):
    """Epoch of the job's intake (started / created), 0 when unreadable."""
    try:
        return dt.datetime.fromisoformat(job.get("started") or job.get("created") or "").timestamp()
    except (TypeError, ValueError):
        return 0


def prep_minutes(job, now):
    """Minutes since intake while the job is still before its board (photo gate / storyboard), else None."""
    if job.get("stage") != "intake" or job.get("board") or job.get("shots"):
        return None
    try:
        return (now - dt.datetime.fromisoformat(job.get("started") or job.get("created") or "").timestamp()) / 60
    except (TypeError, ValueError):
        return None


def ai_over(job, now):
    """Epoch the job's AI upscale ended, when the assembly has not picked the files up yet. None = none, or one still works."""
    ends = []
    for s in job.get("shots") or []:
        f = next((a["file_in"] for a in reversed(s.get("attempts") or []) if a.get("file_in")), None)
        try:
            with open(f"{f}.ai.json", encoding="utf-8") as h:
                st = json.load(h)
        except (OSError, ValueError):
            continue
        if s.get("state") != "approved" or (st.get("state") in ("queued", "running") and now - st.get("beat", 0) < 900):
            return None
        if not st.get("settled"):
            ends.append(st.get("ended") or st.get("beat") or 0)
    return max(ends, default=None)


def no_tile(job, now):
    """(k, minutes, key) of a 🤖 shot still `submitted` with no Flow edit id NO_TILE_MIN after its submit, else None."""
    for s in job.get("shots") or []:
        a = (s.get("attempts") or [{}])[-1]
        if s.get("state") != "submitted" or a.get("via") == "prompt" or a.get("edit_id") or a.get("ready_at"):
            continue
        try:
            m = (now - dt.datetime.fromisoformat(a.get("submitted_at") or "").timestamp()) / 60
        except (TypeError, ValueError):
            continue
        if m >= NO_TILE_MIN:
            return s["k"], m, f"{job['job']}:{s['k']}:{a['submitted_at']}"
    return None


def decide(now, job, msgs, stamp, sent=0, gate=None, ai=None):
    """now: epoch s, msgs: newest first [{role, content, tool_calls, tool_name, timestamp}], stamp: dict,
    sent: epoch of the last send_status / send_photo, gate: clipjob.queue_gate (a queued job's own clock starts
    there), ai: ai_over. -> (line or None, new stamp)."""
    if not job or not msgs:
        return None, stamp
    nt = no_tile(job, now)
    if nt and stamp.get("no_tile") != nt[2]:
        # informational only: a render that is just slow must not be submitted twice (credits twice)
        return (f"⚠️ {job['job']} · ช็อต {nt[0]} ส่งเข้า Flow ไป {int(nt[1])} นาทีแล้ว ยังไม่มีไฟล์ (ปกติไม่เกิน 20 นาที) — "
                "ไอยูจะไม่กด gen ซ้ำเอง ฟิกเปิดดูใน Flow ได้ว่ามีคลิปนี้ไหม แล้วบอกไอยูค่ะ",
                {**stamp, "sent": now, "no_tile": nt[2], "job": job["job"]})
    last = msgs[0]
    if (ai and last["role"] == "assistant" and not calls(last) and now - max(ai, last["timestamp"]) > AI_IDLE_MIN * 60
            and stamp.get("ai_idle") != ai):
        return (f"🔍 {job['job']} · ขยายภาพเสร็จแล้ว แต่ไอยูยังไม่ได้ทำต่อ พิมพ์ว่า \"ต่อ\" ได้เลยค่ะ",
                {**stamp, "sent": now, "ai_idle": ai, "job": job["job"]})
    if last["role"] == "assistant" and (not calls(last) or any(c.get("name") == "clarify" for c in calls(last))):
        return None, stamp                                     # turn ended, or waiting on Fix
    if last["role"] not in ("assistant", "tool"):
        return None, stamp
    prep = prep_minutes(job, now)
    if prep is not None and prep >= PREP_CAP_MIN and stamp.get("prep_cap") != job["job"]:
        line = (f"⚠️ {job['job']} · เตรียมรูปสินค้ามา {int(prep)} นาทีแล้ว ยังไม่ถึงบอร์ด — ถ้ารูปมีปัญหา "
                "ตอบไอยูได้เลย: ใช้รูปที่ดีที่สุดไปก่อน / จะส่งรูปสินค้าใหม่")
        return line, {**stamp, "sent": now, "prep_cap": job["job"], "job": job["job"]}
    if job.get("mode") == "gameplay" and not job.get("revision") and stamp.get("gameplay_cap") != job["job"]:
        t0 = max(job_start(job), gate or 0)            # a revision / the queue wait is not this run's time
        gp = (now - t0) / 60 if t0 else 0
        if gp >= GAMEPLAY_CAP_MIN:
            line = (f"⏰ {job['job']} · 🎬 ทำมา {int(gp)} นาทีแล้ว ({stage_of(job)}) ปกติ 70-120 นาที — "
                    "ตอบไอยูได้เลย: ส่งเท่าที่มี (สั้นลงได้) / ทำต่อ")
            return line, {**stamp, "sent": now, "gameplay_cap": job["job"], "job": job["job"]}
    # never older than the job itself: deli-trekking-pole 2026-11-30 09:08, 3 min after intake, read "เงียบมา 355
    # นาที" off the last reply of the night before
    seen = max([m["timestamp"] for m in msgs if is_visible(m)] + [stamp.get("sent", 0), sent, job_start(job)])
    quiet, idle = (now - seen) / 60, (now - last["timestamp"]) / 60
    tool = last.get("tool_name") or next((c.get("name") for c in calls(last)), "") or ""
    doing = TOOL_TH.get(tool, tool or "คิด")
    if last["role"] == "tool":
        doing = "คิดต่อจาก" + TOOL_TH.get(tool, tool or "ผลล่าสุด")
    if idle >= STUCK_MIN:
        if stamp.get("stuck_at") == last["timestamp"]:
            return None, stamp
        what = f"{doing} ยังไม่จบ" if last["role"] == "assistant" else doing
        line = f"⚠️ {job['job']} · {what} นาน {int(idle)} นาทีแล้ว — ถ้าไม่ขยับต่อ พิมพ์ถามไอยูได้เลยค่ะ"
        return line, {**stamp, "sent": now, "stuck_at": last["timestamp"], "job": job["job"]}
    if quiet < QUIET_MIN:
        return None, stamp
    line = f"⏳ ยังทำอยู่ค่ะ · {job['job']} · {stage_of(job)} · เงียบมา {int(quiet)} นาที (ตอนนี้: {doing})"
    return line, {**stamp, "sent": now, "job": job["job"]}


def load_msgs(n=200):          # a busy turn writes ~80 rows in 35 min; 60 lost the last status line
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=5)
    try:
        cur = c.execute("select role, content, tool_calls, tool_name, timestamp from messages "
                        "order by id desc limit ?", (n,))
        return [dict(zip(("role", "content", "tool_calls", "tool_name", "timestamp"), r)) for r in cur]
    finally:
        c.close()


def unread_line(files, stamp, now):
    """files: [(job, clipjob.unread_file)] -> (line or None, new stamp). His clip came back and nobody took it in: the turn gate
    orders IU to, this tells Fix when even that did not work. Once per file (akam-4g-solar-cam 12-23: 3 h unseen)."""
    for job, f in files:
        if now - f["at"] >= FILE_IDLE_MIN * 60 and f["path"] not in (stamp.get("unread") or []):
            at = dt.datetime.fromtimestamp(f["at"]).strftime("%H:%M")
            return (f"📥 {job} · ไฟล์ช็อต {f['k']} ที่ฟิกส่งมา {at} ยังไม่ได้รับเข้างาน ไฟล์ยังอยู่ ไม่ต้องส่งใหม่ — พิมพ์ว่า "
                    f"\"รับไฟล์ {job}\" ได้เลยค่ะ",
                    {**stamp, "sent": now, "unread": [*(stamp.get("unread") or [])[-20:], f["path"]], "job": job})
    return None, stamp


def unread_files(jobs):
    """Fail quiet: a heartbeat never fails the cron run."""
    try:
        sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), SKILL_SCRIPTS]
        import clipjob
        return [(j["job"], f) for j in jobs if j.get("status") == "open" and (f := clipjob.unread_file(j, DB))]
    except (Exception, SystemExit) as e:
        print(f"clip_heartbeat unread: {e}", file=sys.stderr)
        return []


def sweep_taps():
    """His 💳 / 🆓 taps nothing stored (sent while a turn ran): clipjob answers them itself, this cron prints nothing."""
    try:
        sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), SKILL_SCRIPTS]
        import clipjob
        clipjob.account_sweep()
    except (Exception, SystemExit) as e:                        # read_token exits without a token
        print(f"clip_heartbeat taps: {e}", file=sys.stderr)


def main():
    sweep_taps()                                                # before the open-job check: a tap is for a finished job
    try:
        jobs = []
        for p in glob.glob(os.path.join(JOBS, "*.json")):
            try:
                with open(p, encoding="utf-8") as f:
                    j = json.load(f)
                if isinstance(j, dict) and "job" in j:
                    jobs.append(j)
            except (OSError, ValueError):
                continue
        job = open_job(jobs)
        if not job:
            return 0
        try:
            with open(STAMP, encoding="utf-8") as f:
                stamp = json.load(f)
        except (OSError, ValueError):
            stamp = {}
        try:
            with open(SENT, encoding="utf-8") as f:
                sent = float(json.load(f).get("ts") or 0)
        except (OSError, ValueError, AttributeError):
            sent = 0
        gate = None
        if job.get("mode") == "gameplay":
            try:
                # cron runs the copy in /opt/data/scripts; clipjob lives with the skill
                sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), SKILL_SCRIPTS]
                import clipjob
                gate = clipjob.queue_gate(job, time.time())
            except Exception:                                   # no gate = count from intake, as before
                gate = None
        line, new = unread_line(unread_files(jobs), stamp, time.time())
        if not line:
            line, new = decide(time.time(), job, load_msgs(), stamp, sent, gate, ai_over(job, time.time()))
        if line:
            os.makedirs(os.path.dirname(STAMP), exist_ok=True)
            with open(STAMP + ".tmp", "w", encoding="utf-8") as f:
                json.dump({**new, "at": dt.datetime.now().isoformat(timespec="seconds")}, f)
            os.replace(STAMP + ".tmp", STAMP)
            print(line)
    except Exception as e:                                      # never fail the cron run
        print(f"clip_heartbeat: {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
