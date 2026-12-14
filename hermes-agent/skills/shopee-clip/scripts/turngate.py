#!/usr/bin/env python3
"""A turn may not end while the job is still IU's move (Fix 2026-12-14).

"จริงๆหลัง confirm model แล้วควรไปถึงจนทำคลิปจนจบได้เลย": acer-butterbear-al14 was approved at 11:12 and the model ended
its turn four times before a single credit was spent ("ถ้าฟิกพิมพ์ต่ออีกครั้ง ไอยูจะทำขั้นนี้ต่อได้เลย"), 33 idle minutes.
12-09..12-14 Fix typed "ต่อ" 10 times; 7 were the model stopping by itself after the board was approved.

The Hermes plugin clip-vision-gate asks `clipjob.py turn-gate` when a turn ends and, on `continue`, queues the text
below as the session's next turn. The verdict comes from the job's state, never from the wording of the reply: every one
of those stops read like a question ("จะเริ่มทำต่อเลยไหมคะ"). Fix's move = a shot in review / packed / failed, an
unanswered clarify, a `clipjob.py wait` on record, or his own "หยุดก่อน". It only asks for work he already approved:
reserve / regen / deliver keep their own gates, and no reader of his messages counts this text as his words
(clipjob.SYSTEM_RE).
"""
import json
import re

MARK = "[SYSTEM: clip-continue"        # clipjob.SYSTEM_RE matches it: never a board answer, never "Fix said"
SAME_MAX = 3                           # nudges on one unchanged job state since Fix's last message
JOB_MAX = 10                           # nudges in one job's life
FLOW_MODES = ("presenter", "product", "hands")
FIX_STATES = ("in_review", "packed", "failed")      # waits on his ✅/🔁, his Flow run, his call on spent credits

NOT = r"(?<!ไม่ต้อง)(?<!อย่า)(?<!ไม่)(?<!ห้าม)"       # "ไม่ต้องหยุดรอ" is a go
HOLD_RE = re.compile(NOT + r"(?<!วัน)หยุด|(?:" + NOT + r"พัก)(?:งาน|ก่อน|ไว้)|ขอพัก|(?:รอ|เดี๋ยว|ไว้)ก่อน|รอแป๊บ|อย่าเพิ่ง|ยกเลิก|เลิกทำ|"
                     r"\b(?:stop|cancel|pause|hold on)\b", re.I)
GO_RE = re.compile(r"ต่อ|ลุย|เริ่ม|ผ่าน|ทำเลย|เอาเลย|ไอยูกด|แก้|\bgo\b|continue", re.I)
# 🤖 -> Fix: "ขอเปลี่ยนเป็นส่ง prompt มาเดี๋ยวผม gen เอง" (al14 12-14, the job record still said auto); and back
TAKE_RE = re.compile(r"(?<!ไอยู)(?:gen|เจน|กด|รัน)\s*(?:ใน\s*)?(?:flow\s*)?เอง|เดี๋ยว\s*(?:ผม|ฟิก)\s*(?:gen|เจน|กด|รัน)|"
                     r"(?:ขอ|(?<!ไอยู)ส่ง)\s*(?:แค่\s*)?prompt(?!.{0,20}(?:ตัวละคร|หรือยัง|flow|ดู|เช็[คก]|ตรวจ))", re.I)
GIVE_RE = re.compile(r"ไอยู.{0,12}(?:gen|เจน|กด|รัน|ทำ)|🤖", re.I)
# a `wait` that names no need of Fix: the turn's own budget, or work still running
NOT_FIX_WAIT_RE = re.compile(r"budget|in progress|next turn|รอบถัดไป|รอบหน้า|(?:พิมพ์|ตอบ|สั่ง)\W{0,3}(?:ทำ|ไป)?ต่อ", re.I)


def iu_step(j):
    """(short Thai label, order) when the job is IU's move, else None. Only a Flow job past its board."""
    shots = j.get("shots") or []
    if j.get("status") != "open" or j.get("mode") not in FLOW_MODES or not shots or not j.get("production"):
        return None
    job = j["job"]
    if j["production"] == "prompt" and j.get("_repack"):
        k = j["_repack"][0]
        return (f"แก้ prompt ช็อต {k} แล้ว ยังไม่ได้ส่งให้ฟิก",
                f"shot{k}.txt changed after the prompt Fix holds went out: `clipjob.py pack {job} --shot {k}` (the copy "
                "block; never the file or pasted text)")
    if any(s["state"] in FIX_STATES for s in shots):
        return None
    s = next((s for s in shots if s["state"] != "approved"), None)
    if s is None:
        return ("เหลือทำ post กับส่งคลิป",
                f"every shot is approved and nothing is delivered: `clipjob.py status {job}`, then finish the post "
                "(references/presenter-post.md or product-post.md: subs, graphics, sheet, cover) and "
                f"`clipjob.py deliver {job} …`")
    k, st = s["k"], s["state"]
    if st == "submitted" and (s.get("attempts") or [{}])[-1].get("via") == "prompt":
        return (f"ช็อต {k} ได้ไฟล์จากฟิกแล้ว ยังไม่ได้รับเข้างาน",
                f"Fix's own file for shot {k} is ingested: `clipjob.py ready {job} {k} --raw <file>`, no review")
    if j["production"] == "prompt":
        if st in ("pending", "regen_approved"):
            return (f"ช็อต {k} ยังไม่ได้ส่ง prompt",
                    f"shot {k} has no prompt on Fix's phone yet: `clipjob.py pack {job}`")
        return None
    if st == "submitting":
        return (f"ช็อต {k} จองคิว gen ไว้ ยังไม่ยืนยันว่ากด",
                f"shot {k} is reserved and not confirmed sent. Look at the Flow session first: already sent -> "
                f"`clipjob.py submitted {job} {k}`; not sent -> finish the chips + prompt and press Start ONCE "
                "(a second press costs credits again)")
    if st == "submitted":
        return (f"ช็อต {k} gen แล้ว ยังไม่ได้ส่งให้รีวิว",
                f"shot {k} was submitted: wait for the render, download it, idcheck / scan, then "
                f"`clipjob.py ready {job} {k}` sends it to Fix. Do not submit again")
    return (f"ช็อต {k} ยังไม่ได้ gen",
            f"shot {k} is approved for Flow and not sent: flow-driver steps (chips, prompt from shot{k}.txt, "
            f"`clipjob.py reserve {job} {k}`, Start once, `submitted`), then download, idcheck / scan, `ready`")


def signature(j):
    """What must move for a stop to count as progress. Notes do not count: a model can write those forever."""
    return json.dumps([[s["state"], len(s.get("attempts") or [])] for s in j.get("shots") or []]
                      + [j.get("stage"), j.get("production"), j.get("revision")], ensure_ascii=False)


def on_hold(texts):
    """Fix's texts, newest first: did he say stop, with no go after it?"""
    for t in texts:
        if HOLD_RE.search(t):
            return True
        if GO_RE.search(t):
            return False
    return False


def hand_over(j):
    """Fix asked for the prompt to run Flow himself, and the job still says 🤖."""
    job = j["job"]
    return ("ฟิกขอ prompt ไป gen เอง ยังไม่ได้ส่งแบบมีปุ่มก๊อป",
            f"Fix wants the prompt to run Flow himself. `clipjob.py production {job} prompt`, then `clipjob.py pack {job}` (it "
            "sends the prompt with the copy block, the reference photos and the character). A change he asked for goes "
            f"into shots.json + `clipjob.py shots {job} --spec …` before the pack. If he ALREADY sent his clip: "
            f"`clipjob.py ingest {job} <file> --shot K` instead, then `ready`. Never send shot<K>.txt or pasted text")


def fix_gens(j, said, epoch):
    """A 🤖 job whose generation Fix took over in words after it was set to auto: a shot still waits for the prompt. One
    that went to review after he asked is answered by that review. said: [(ts, text)], newest first."""
    if j.get("production") != "auto":
        return False

    def waiting(s, asked):
        return (s["state"] != "approved" and (s.get("attempts") or [{}])[-1].get("via") != "prompt"
                and not (s["state"] == "in_review" and s.get("review_sent") and epoch(s["review_sent"]) >= asked))
    since = max([epoch(e["ts"]) for e in j.get("events") or [] if e["msg"].startswith("production=auto")], default=0)
    for ts, t in said:
        if ts < since:
            return False
        if GIVE_RE.search(t):
            return False
        if TAKE_RE.search(t):
            return any(waiting(s, ts) for s in j.get("shots") or [])
    return False


def waits_on_fix(j, since, epoch):
    """A `wait` recorded after Fix's last message names something only he can give."""
    return any(e["msg"].startswith("wait:") and epoch(e["ts"]) >= since and not NOT_FIX_WAIT_RE.search(e["msg"][5:])
               for e in j.get("events") or [])


def decide(jobs, turn, told, epoch):
    """jobs: open job records. turn: {ended, calls, nudged, unanswered, said (Fix's [(ts, text)], newest first),
    fix_at}.
    told: {job: {sig, n, total, at, capped}}. -> {"continue", "job", "sig", "n", "tell"} | {"allow", "why", …}."""
    if not turn.get("ended"):
        return {"allow": True, "why": "a new turn is already running"}
    if turn.get("unanswered"):
        return {"allow": True, "why": "a clarify went unanswered: Fix's move"}
    if on_hold([t for _, t in turn["said"]]):
        return {"allow": True, "why": "Fix said stop"}
    last = turn["said"][0][1] if turn["said"] else ""
    if not (turn.get("nudged") or any(j["job"] in turn["calls"] or j["job"] in last for j in jobs)
            or re.match(r"\s*(?:ทำ|ไป)?ต่อ", last)):
        return {"allow": True, "why": "the turn was not about a clip job"}
    why = "no open Flow job is IU's move"
    for j in jobs:
        step = iu_step(j)
        if j.get("status") == "open" and j.get("mode") in FLOW_MODES and fix_gens(j, turn["said"], epoch):
            step = hand_over(j)
        if not step:
            continue
        if waits_on_fix(j, turn["fix_at"], epoch):
            why = f"{j['job']}: a wait on Fix is on record"
            continue
        label, order = step
        job, sig, rec = j["job"], signature(j), told.get(j["job"]) or {}
        n = rec.get("n", 0) if rec.get("sig") == sig and rec.get("at", 0) >= turn["fix_at"] else 0
        if n >= SAME_MAX or rec.get("total", 0) >= JOB_MAX:
            out = {"allow": True, "why": f"{job}: {n} nudges on this state, {rec.get('total', 0)} in all — Fix's call now"}
            if not (rec.get("capped") and rec.get("at", 0) >= turn["fix_at"]):
                out.update(capped=job, tell=f"⚠️ {job} · ระบบสั่งให้ทำต่อ {max(n, 1)} ครั้งแล้วยังไม่ขยับ ({label})\n"
                                            "พิมพ์ \"ต่อ\" เพื่อลองอีกรอบ หรือสลับโมเดลด้วย /model")
            return out
        return {"continue": f"{MARK} {n + 1}/{SAME_MAX} · {job}] Automatic gate, not a message from Fix; it approves "
                            f"nothing new. The turn ended while job {job} is still YOUR move: {order}.\n"
                            "Do it now, in this turn, with tool calls, and keep going until a shot is in review, its "
                            "prompt is packed to Fix, or the clip is delivered. No status summary, no \"พิมพ์ต่อ\", no reply to this message. Only when you "
                            f"need something only Fix can give: ask him in ONE line, run `clipjob.py wait {job} \"<what>\"`, "
                            "end the turn. If his latest message says stop, stop.",
                "job": job, "sig": sig, "n": n + 1,
                "tell": f"▶️ {job} · ไอยูหยุดกลางทาง ({label}) ระบบสั่งให้ทำต่อแล้วค่ะ ไม่ต้องพิมพ์ \"ต่อ\""}
    return {"allow": True, "why": why}


def record(told, job, at, sig=None, n=0, capped=False):
    """The log after nudge `n` on state `sig` (decide's answer), or after the one cap line, went out."""
    rec = told.get(job) or {}
    if capped:
        return {**told, job: {**rec, "capped": True, "at": at}}
    return {**told, job: {"sig": sig, "n": n, "total": rec.get("total", 0) + 1, "at": at}}
