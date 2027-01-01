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

import chipask

MARK = "[SYSTEM: clip-continue"        # clipjob.SYSTEM_RE matches it: never a board answer, never "Fix said"
SAME_MAX = 3                           # nudges on one unchanged job state since Fix's last message
JOB_MAX = 10                           # nudges in one job's life
FLOW_MODES = ("presenter", "product", "hands")
# 12-15: rx6500, ultra5-225 and yuedpao all stopped on "CDP down", the normal state after the last clip closed Chrome
CHROME = ("Chrome down on :9222 is normal (post closes it): start it yourself, "
          "`python3 /opt/data/skills/flow-driver/scripts/flow_chrome.py up` (flow-browser-env.md, run order step 1)")
FIX_STATES = ("in_review", "packed", "failed")      # waits on his ✅/🔁, his Flow run, his call on spent credits

NOT = r"(?<!ไม่ต้อง)(?<!อย่า)(?<!ไม่)(?<!ห้าม)"       # "ไม่ต้องหยุดรอ" is a go
HOLD_RE = re.compile(NOT + r"(?<!วัน)หยุด|(?:" + NOT + r"พัก)(?:งาน|ก่อน|ไว้)|ขอพัก|(?:รอ|เดี๋ยว|ไว้)ก่อน|รอแป๊บ|อย่าเพิ่ง|ยกเลิก|เลิกทำ|"
                     r"\b(?:stop|cancel|pause|hold on)\b", re.I)
GO_RE = re.compile(r"ต่อ|ลุย|เริ่ม|ผ่าน|ทำเลย|เอาเลย|ไอยูกด|แก้|\bgo\b|continue", re.I)
# 🤖 -> Fix: "ขอเปลี่ยนเป็นส่ง prompt มาเดี๋ยวผม gen เอง" (al14 12-14, the job record still said auto); and back
TAKE_RE = re.compile(r"(?<!ไอยู)(?:gen|เจน|กด|รัน)\s*(?:ใน\s*)?(?:flow\s*)?เอง|เดี๋ยว\s*(?:ผม|ฟิก)\s*(?:gen|เจน|กด|รัน)|"
                     r"(?:ขอ|(?<!ไอยู)ส่ง)\s*(?:แค่\s*)?prompt(?!.{0,20}(?:ตัวละคร|หรือยัง|flow|ดู|เช็[คก]|ตรวจ))", re.I)
GIVE_RE = re.compile(r"ไอยู.{0,12}(?:gen|เจน|กด|รัน|ทำ)|🤖", re.I)
# a `wait` that names no need of Fix: the turn's own budget, work still running, or "shall I go on?" about work he
# approved (cear-wipes 12-14 19:58: "ให้ทำซับ/กราฟิก/ปก/แคปชันต่อไหม หรือ deliver ตามนี้เลย" held the job as a wait on him)
NOT_FIX_WAIT_RE = re.compile(r"budget|in progress|next turn|รอบถัดไป|รอบหน้า|(?:พิมพ์|ตอบ|สั่ง)\W{0,3}(?:ทำ|ไป)?ต่อ|"
                             r"ต่อ(?:เลย|ได้)?\s*(?:ไหม|มั้ย|มั๊ย|หรือ)|"
                             r"deliver\s*(?:ตาม|เลย|ไหม|ได้)", re.I)
# yuedpao-xmas-tee 12-15 12:51, before Start: "ทำต่อด้วยชิปที่ตรวจแล้วไหมคะ (ทำต่อ / ยกเลิกช็อตนี้)". A go-on question that
# carries a cost, another model, a refusal or a login is his to answer
GO_ON_RE = re.compile(r"(?:ทำ|ไป)ต่อ[^/|]{0,60}?(?:ไหม|มั้ย|มั๊ย)|\(\s*(?:ทำ|ไป)ต่อ\s*/", re.I)
HIS_RE = re.compile(r"ไม่พอ|(?:gen|เจน)\s*(?:ใหม่|ซ้ำ)|\+\s*\d+\s*เครดิต|นโยบาย|policy|ล็อกอิน|log\s*in|\blite\b|\bomni\b", re.I)
# his words mean the open job even when they do not name it ("ใช่ทำต่อให้จบเลย" 12-14 was read as another subject)
ABOUT_RE = re.compile(r"(?:ทำ|ไป|เดินหน้า|งาน)\s*ต่อ|^\s*(?:(?:ใช่|โอเค|ได้|ok|เอา|ครับ|เลย)\s*)*ต่อ|(?:ทำ|เอา)?ให้(?:จบ|เสร็จ)|ลุย", re.I)
# he asks whether the work stands still: ค้างป่าว (kirby 12-26, 74 min), ยังทำอยู่ไหม (atelier 12-21, 76 min)
STALL_RE = re.compile(r"ค้าง\s*(?:อยู่)?\s*(?:ป่าว|เปล่า|หรอ|เหรอ|รึ|หรือ|ไหม|มั้ย)|ยังทำ(?:งาน)?(?:อยู่|ต่อ)")
# a turn a clip command started: its background job ended, or a button of the clip before this one
CLIP_NOTICE_RE = re.compile(r"Background process.*?(?:clipjob\.py|clips/work/|(?:shopee-clip|gameplay-clips|flow-driver)/scripts/)", re.S)
CLIP_TAP_RE = re.compile(r"^\s*(?:🏁|💳|🆓)")
# 📝: Flow did not take the prompt. «ไม่ผ่าน» alone is a review of a shot, not this
FLOW_NO_RE = re.compile(r"(?:prompt|พร[อ้]?ม(?:ป์|พ์|พท์|ต์)?|สร้าง|(?<![A-Za-z])gen|เจน|flow)[^\n]{0,14}?(?:ไม่ผ่าน|ไม่สำเร็จ|ไม่ยอม|ไม่ได้|ล้มเหลว|error)|error[^\n]{0,6}เหมือนเดิม|"
                        r"ติด(?:นโยบาย|ลิขสิทธิ์)|violate", re.I)
# «ไม่ผ่านเหมือนเดิม» and nothing else (gigabyte-rx9070gre 12-29 19:03, 19:25): Flow refused, while he holds the prompt and has sent no file for it
BARE_NO_RE = re.compile(r"^\W*(?:ก็\s*)?(?:ยัง\s*)?ไม่ผ่าน(?:เหมือนเดิม|เหมือนกัน|อีก|แล้ว|แต่แรก|รอบ|เลย|ครับ|คับ|ค่ะ|คะ|นะ|ๆ|\W)*$")
SHOT_NAMED_RE = re.compile(r"(?:shot|ช็อต|ช๊อต)\s*(?:ที่\s*)?(\d+)", re.I)
# Flow's card, or IU's words for it: the refusal is about a child in the picture (yy-balance-bike 12-29). No rewording gets past that
MINORS_RE = re.compile(r"\bminors\b|under\s*-?\s*age|ผู้เยาว์|เยาวชน|(?:child(?:ren)?|เด็ก)[^\n]{0,40}(?:safety|harm|abus|polic|exploit|อันตราย|นโยบาย|ละเมิด|ปลอดภัย)|"
                       r"(?:safety|harm|abus|polic|exploit|อันตราย|นโยบาย|ละเมิด)[^\n]{0,40}(?:child|เด็ก)", re.I)
# a question that asks him what is wrong with a picture he never got (gigabyte 12-29: twice, 24 min)
WHAT_WRONG_RE = re.compile(r"จุดที่(?:ผิด|ไม่ผ่าน)|(?:ผิด|ไม่ผ่าน|พัง)\s*(?:ตรง|ที่)(?:ไหน|จุดไหน)|ระบุจุด|(?:พบ|เจอ|เห็น)อะไร|(?:ส่งคลิป|คลิป)[^\n]{0,16}ที่ไม่ผ่าน|ไม่ผ่านเพราะ(?:อะไร)?|"
                           r"(?:อะไร|ส่วนไหน)[^\n]{0,12}ไม่ผ่าน")
MEDIA_RE = re.compile(r"MEDIA:\s*(\S+\.mp4)", re.I)
REVISE_RE = re.compile(r"แก้|ยกเลิก|เลิกทำ|พักงาน|ไม่ผ่าน")            # clipjob.REVISE_RE: a board answer that is not a go
BOARD_GO_RE = re.compile(r"(?<!ไม่)ผ่าน|อนุมัติ|ลุย|เริ่ม|ทำเลย|เอาเลย|โอเค|(?<![a-z])ok(?![a-z])|ได้เลย|จัดไป|📝|🤖|^\W*ต่อ|"
                         r"(?:gen|เจน|กด)\s*เอง|ไอยู.{0,12}(?:gen|เจน|กด|รัน|ทำ)", re.I)

# yes to «ทำต่อไหม», said of any job: anitech-opa818, re-requiem-ps5 and touto-door-rack took it as the go for a board he had not judged.
# «ต่อเลย» stays a go (his word for it), and so does a tap on a button
BARE_ON_RE = re.compile(r"^\W*(?:clarify\s*:\s*)?\W*(?:ทำ|ไป)?ต่อ(?:\s*(?:ครับ|คับ|ค่ะ|คะ|นะ|จ้า|จ้ะ|ฮะ|ไป|ๆ))*\W*$", re.I)


def bare_go_on(text):
    """«ต่อ» and nothing else: it says that the work goes on, not that this board is right."""
    return bool(BARE_ON_RE.match(text or ""))


def intake_step(j, said, epoch, open_names=()):
    """(label, order) for a Flow order that has no shots yet, else None. amd-5500gt 2026-12-14 17:54: the turn ended
    before the board with "พิมพ์ว่า ต่อเลย", and the gate only knew jobs past it. Fix's move = the board is out and he
    has not answered it, or he asked for a change."""
    if (j.get("status") != "open" or j.get("stage") != "intake" or j.get("shots")
            or j.get("mode") not in (None, *FLOW_MODES)):
        return None
    if j["_held"] if "_held" in j else any(n in open_names for n in j.get("queued_behind") or []):
        return None
    job, sent = j["job"], (j.get("board") or {}).get("sent")
    if not sent:
        pic = "" if j.get("photo") else f"`clipjob.py photo {job} --use <the picture that shows it best>` (the picture he attached IS the product), "
        mode = "" if j.get("mode") else "the mode (his order names none: one `clarify` with the Q1 buttons), "
        return ("ยังไม่ได้ส่งบอร์ดให้ฟิก",
                f"the order is in and no board went out: {mode}{pic}board.txt (templates/storyboard.md), `clipjob.py board "
                f"{job} --check`, send it, `clipjob.py board {job} --hook-id <id>`, then ONE `clarify` with its "
                "`approval_question`")
    said = [t for ts, t in said if ts > epoch(sent)]
    if not said or REVISE_RE.search(said[0]):
        return None
    go = next((t for t in said if BOARD_GO_RE.search(t) and not REVISE_RE.search(t) and not bare_go_on(t)), None)
    if not go:
        return ("ฟิกเขียนมาหลังส่งบอร์ด ยังไม่ใช่คำอนุมัติ",
                f"Fix wrote {said[0][:60]!r} since the board of {job} went out, and that is no go for it. A change to this board = put it on, "
                f"`clipjob.py board {job} --hook-id <id>`, send it, ask again. About something else, or not clear = ask this board's "
                "question again as ONE `clarify` (its `approval_question`). No `new` before he says go")
    return ("ฟิกตอบบอร์ดแล้ว ยังไม่ได้เริ่มงาน",
            f"Fix answered the board ({go[:60]!r}): `clipjob.py new {job} …` now, then what its `next` says")


def board_answered(j, said, epoch):
    """Fix gave his go on this order's board and the job was never started. toothpick-ivorybaby-1 2026-12-30 23:35: the turn began with the ✅ of the clip
    before, the board question named the product and not the slug, his answer was a button: «not about a clip job», and the order stood still for 7 h."""
    sent = (j.get("board") or {}).get("sent")
    step = sent and intake_step(j, said, epoch)
    return bool(step) and any(ts > epoch(sent) and BOARD_GO_RE.search(t) and not REVISE_RE.search(t) and not bare_go_on(t) for ts, t in said)


def his_line(text):
    """His words without the picture attached to them."""
    return re.sub(r"@image:\S+", " ", text or "").strip()


def holds_prompt(ev, ts, k):
    """At `ts` Fix has the prompt of shot k and sent no clip for it, and no other shot is in review: a bare «ไม่ผ่าน» can only be about Flow.
    ev: [(epoch, msg)]."""
    held, review = False, set()
    for at, m in sorted(ev, key=lambda e: e[0]):                 # stable: `ready` and `decide` of one second keep their order
        if at > ts:
            break
        if m.startswith("packed shots"):
            held = held or str(k) in re.findall(r"\d+", m)
        elif m.startswith(f"ingest shot {k}:"):
            held = False
        elif r := re.match(r"(ready|decide) shot (\d+)", m):
            (review.add if r[1] == "ready" else review.discard)(r[2])
    return held and not review


def refusals(said, ev, k):
    """[(epoch, text)] of the times Fix reported that Flow did not take the prompt of shot k, oldest first. state.db holds some messages twice
    (queued, then replayed), a moment apart."""
    out, seen = [], {}
    for ts, t in sorted(said):
        line = his_line(t)
        named = SHOT_NAMED_RE.findall(line)
        if named and str(k) not in named or not (FLOW_NO_RE.search(line) or BARE_NO_RE.match(line) and holds_prompt(ev, ts, k)):
            continue
        if ts - seen.get(line, -1e9) > 120:
            out.append((ts, t))
        seen[line] = ts
    return out


def refused_prompt(j, said, epoch):
    """A 📝 shot whose prompt Flow refused, in Fix's words after the pack, with no new pack since: {"k", "text", "n"} or None. gamesir-x3-deadpool
    2026-12-26 10:03 «Prompt ไม่ผ่าน»: `packed` read as his move, and he had to say it again at 11:35. A file for ANOTHER shot of the same pack
    does not answer it (12-29). said: newest first."""
    if j.get("status") != "open" or j.get("production") != "prompt":
        return None
    ev = [(epoch(e["ts"]), e["msg"]) for e in j.get("events") or []]
    for k in [s["k"] for s in j.get("shots") or [] if s["state"] == "packed"]:
        packs = [ts for ts, m in ev if m.startswith("packed shots") and str(k) in re.findall(r"\d+", m)]
        hits = refusals([(ts, t) for ts, t in said if ts > max(packs, default=0)], ev, k)
        if hits:
            return {"k": k, "text": hits[-1][1], "n": len(refusals([(ts, t) for ts, t in said if ts > min(packs, default=0)], ev, k)),
                    "last": k == len(j["shots"]) > 1 and all(s["state"] == "approved" for s in j["shots"][:-1])}
    return None


def names_minors(card):
    return bool(MINORS_RE.search(card or ""))


def minors_shot(j):
    """The shot Flow refused over a child in the picture and Fix has not settled yet, or None."""
    return next((s for s in j.get("shots") or [] if (s.get("card") or {}).get("minors") and s["state"] != "approved"), None)


def minors_order(j, k):
    only = k > 1 and k == len(j["shots"]) and all(s["state"] == "approved" for s in j["shots"][:-1])
    first = "«เอาแค่ช็อต 1»" if k == 2 else f"«เอาแค่ช็อต 1-{k - 1}»"
    return (f"Flow refused shot {k} over a child in the picture. No other wording, no second try: that rule is not ours to get around. ONE `clarify` that quotes the "
            f"card, with {f'{first}, ' if only else ''}«ช็อต {k} มีแต่สินค้า ไม่มีเด็ก», «ยกเลิกงาน». He answered = "
            + (f"`clipjob.py drop-shot {j['job']} {k} --why \"Flow: minors\"`, or " if only else "")
            + f"shots.json of shot {k} without the child (no start frame that shows them), then `{'pack' if j.get('production') == 'prompt' else 'reserve'}`; no answer = `clipjob.py wait`")


def raw_final(j, reply):
    """The turn's answer hands over the finished clip by MEDIA while the job is open: no copy buttons, no log row, no gate."""
    if j.get("status") != "open":
        return None
    for f in MEDIA_RE.findall(reply or ""):
        name = f.rsplit("/", 1)[-1]
        if (f"/{j['job']}/" in f or name.startswith(j["job"])) and not re.match(r"shot\d|trailer|insert", name):
            return f
    return None


def missing_line(j):
    names = j.get("_todo") or []
    return f" It still lacks: {', '.join(names)} (`clipjob.py todo {j['job']}` says how)." if names else ""


def iu_step(j):
    """(short Thai label, order) when the job is IU's move, else None. Only a Flow job past its board."""
    shots = j.get("shots") or []
    if j.get("status") != "open" or j.get("mode") not in FLOW_MODES or not shots or not j.get("production"):
        return None
    job = j["job"]
    if f := j.get("_file"):
        return (f"ฟิกส่งไฟล์ช็อต {f['k']} มาแล้ว ยังไม่ได้รับเข้างาน",
                f"Fix ALREADY sent his clip for shot {f['k']} and it was never taken in: `clipjob.py ingest {job} {f['path']} "
                f"--shot {f['k']}`, then what its `next` says. Never tell him you are waiting for it, never ask him to send it again")
    if t := j.get("_tap"):
        return (f"ฟิกกด ✅ ช็อต {t['k']} แล้ว ยังไม่ได้บันทึก",
                f"Fix ALREADY tapped ✅ for shot {t['k']} and the tap was lost (another message came in on top of it): `clipjob.py decide "
                f"{job} {t['k']} approve`, then what its `next` says. It records his own tap; never ask him to tap again")
    if s := minors_shot(j):
        return (f"Flow ไม่รับช็อต {s['k']} เพราะมีเด็กในภาพ รอฟิกเลือก", minors_order(j, s["k"]))
    if j["production"] == "prompt" and j.get("_repack"):
        k = j["_repack"][0]
        return (f"แก้ prompt ช็อต {k} แล้ว ยังไม่ได้ส่งให้ฟิก",
                f"shot{k}.txt changed after the prompt Fix holds went out: `clipjob.py pack {job} --shot {k}` (the copy "
                "block; never the file or pasted text)")
    if r := j.get("_refused"):
        k = r["k"]
        cut = (f" Refused {r['n']} times and every other shot is approved: `clipjob.py drop-shot {job} {k} --why \"<Flow's reason>\"` finishes the "
               "clip without it, no question." if r["last"] and r["n"] >= 2 else "")
        return (f"ฟิกบอกว่า prompt ช็อต {k} ไม่ผ่าน ยังไม่ได้แก้",
                f"Fix told you Flow refused the prompt of shot {k} ({r['text'][:60]!r}) and no new one went out. No clip came back, so there is no picture to judge: "
                "never ask him what is wrong with it. He sent a screenshot = read Flow's card on it and record its words, "
                f"`clipjob.py refused {job} {k} --card \"<the card's text>\"`, it says what to do. No card text: take the brand / character "
                "names out of shots.json and leave out the picture that carries the artwork (flow-driver references/pitfalls.md → prominent people), `clipjob.py "
                f"shots {job} --spec …`, `clipjob.py pack {job} --shot {k}`.{cut}")
    if any(s["state"] in FIX_STATES for s in shots):
        return None
    s = next((s for s in shots if s["state"] != "approved"), None)
    if s is None and j.get("_ai"):
        if j["_ai"]["waiter"]:
            return None
        return ("กำลังขยายภาพด้วย AI ยังไม่ได้ตั้งตัวรอ",
                f"the AI upscale runs ~{j['_ai']['left']} more min and nothing will wake you: start `clipjob.py ai-wait {job}` "
                "with terminal(background=true, notify_on_complete=true), then you MAY end the turn")
    if s is None:
        return ("เหลือทำ post กับส่งคลิป",
                f"every shot is approved and nothing is delivered: `clipjob.py status {job}`, then finish the post "
                "(references/presenter-post.md or product-post.md: subs, graphics, sheet, cover) and "
                f"`clipjob.py deliver {job} …`.{missing_line(j)}")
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
                "(a second press costs credits again). A chip you are not sure of: flow-driver scripts/chip_read.py names it; "
                "wrong or missing -> clear the box and attach again, nothing is spent before Start")
    if st == "submitted":
        return (f"ช็อต {k} gen แล้ว ยังไม่ได้ส่งให้รีวิว",
                f"shot {k} was submitted: wait for the render, download it, idcheck / scan, then "
                f"`clipjob.py ready {job} {k}` sends it to Fix. Do not submit again")
    return (f"ช็อต {k} ยังไม่ได้ gen",
            f"shot {k} is approved for Flow and not sent. {CHROME}; then the flow-driver steps (chips, prompt from shot{k}.txt, "
            f"chip_read.py --out chips{k}.json, `clipjob.py reserve {job} {k} --wait --chips` that file, Start once, `submitted`), then download, idcheck / scan, `ready`")


def gameplay_step(j):
    """(label, order) for an open 🎬 job that no job ahead of it holds (`_held`, clipjob.held), else None. Review 12-22: the
    gate knew Flow jobs only, and three 🎬 jobs sat idle until Fix asked or cancelled — hooray-protein-shake 6 h (01:30 ->
    07:22), atelier-gameplay-3in1 76 min after its 🧑 delivered («ยังทำอยู่ไหม»), nacon-revolution-x-ft never started after
    IU wrote «ระหว่างนี้จะดำเนินการงาน 🎬 footage ต่อ» («แล้วงานฟุตเทจละ» 85 min after the 🧑 delivery)."""
    if j.get("status") != "open" or j.get("mode") != "gameplay" or j.get("_held"):
        return None
    job = j["job"]
    note = next((e["msg"][5:].strip() for e in reversed(j.get("events") or []) if e["msg"].startswith("note:")), "")
    begun = note or any(not e["msg"].startswith(("intake", "twin", "created", "queued")) for e in j.get("events") or [])
    where = f"from where the last note left off ({note[:120]!r})" if note else "from its first step (source search)"
    label = (f"🎬 คู่ของ {j['twin']} ยังไม่ได้เริ่ม" if j.get("twin") and not begun
             else "งาน 🎬 ยังไม่เสร็จ ไม่มีใครทำต่อ")
    return (label,
            f"🎬 job {job} is open and nothing is delivered: `clipjob.py status {job}`, then skill gameplay-clips {where} "
            f"through to `clipjob.py deliver {job} …`, with `clipjob.py note {job} \"<done; next>\"` at each stage. No usable "
            f"footage = the gameplay-clips fallback (`to-presenter`, or `cancel` + one line), never an idle turn.{missing_line(j)}")


def parked(j):
    """Nothing on this job is IU's to do until Fix or the AI upscale is done, so the next order may start (Fix 2026-12-20:
    two clips overlapping, 📝 first). Said positively: `iu_step` is also None for a 🎬 job or one before its board, which
    ARE her move. `_repack` / `_ai` as for iu_step. A 🤖 job counts only for its AI upscale or a `wait`: its render and its
    review sit in the one Chrome."""
    if j.get("status") != "open":
        return False
    last = next((e["msg"] for e in reversed(j.get("events") or []) if not e["msg"].startswith("note:")), "")
    if last.startswith("wait:") and not asks_nothing(last[5:]):
        return True
    shots = j.get("shots") or []
    if j.get("mode") not in FLOW_MODES or not shots or not j.get("production") or iu_step(j):
        return False
    if all(s["state"] == "approved" for s in shots):
        return bool(j.get("_ai"))
    return j["production"] == "prompt" and any(s["state"] in FIX_STATES for s in shots)


def wait_refusal(j, text):
    """`clipjob.py wait` that asks Fix for nothing while the job is IU's move: the order to do instead, else None."""
    step = iu_step(j)
    if not step or not asks_nothing(text):
        return None
    return ("this asks Fix nothing only he can give: his board tap already covers going on. Do it now, in this turn: "
            f"{step[1]}. A real `wait` names the photo, fact or choice between costs you need from him")


def signature(j):
    """What must move for a stop to count as progress. Notes do not count: a model can write those forever."""
    return json.dumps([[s["state"], len(s.get("attempts") or [])] for s in j.get("shots") or []]
                      + [j.get("stage"), j.get("production"), j.get("revision")]
                      + ([sum(not e["msg"].startswith("note:") for e in j.get("events") or [])]
                         if j.get("mode") == "gameplay" else [])
                      + ([bool(j.get("photo")), (j.get("board") or {}).get("sent")] if not j.get("shots") else []),
                      ensure_ascii=False)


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


def asks_nothing(text):
    """A `wait` text that needs nothing only Fix can give."""
    return bool(NOT_FIX_WAIT_RE.search(text) or (GO_ON_RE.search(text) and not HIS_RE.search(text)))


def waits_on_fix(j, since, epoch):
    """A `wait` recorded after Fix's last message names something only he can give."""
    return any(e["msg"].startswith("wait:") and epoch(e["ts"]) >= since and not asks_nothing(e["msg"][5:])
               for e in j.get("events") or [])


def decide(jobs, turn, told, epoch):
    """jobs: open job records, the one to finish first in front (`_said` = the part of `said` about that job). turn: {ended, calls, nudged, unanswered, said (Fix's [(ts, text)], newest first),
    fix_at}.
    told: {job: {sig, n, total, at, capped}}. -> {"continue", "job", "sig", "n", "tell"} | {"allow", "why", …}."""
    if not turn.get("ended"):
        return {"allow": True, "why": "a new turn is already running"}
    if turn.get("unanswered"):
        return {"allow": True, "why": "a clarify went unanswered: Fix's move"}
    if on_hold([t for _, t in turn["said"]]):
        return {"allow": True, "why": "Fix said stop"}
    last, start = turn["said"][0][1] if turn["said"] else "", turn.get("from") or ""
    # `start`: the row that began the turn. kirby-switch2 12-26 11:57: "Background process … ytget.py … completed" and an answer without a tool
    # call read as another subject, and the clip stood still for 74 min
    if not (turn.get("nudged") or any(j["job"] in turn["calls"] or j["job"] in last or j["job"] in start for j in jobs)
            or CLIP_NOTICE_RE.search(start) or CLIP_TAP_RE.search(last) or STALL_RE.search(last)
            or ABOUT_RE.search(last) or any(j.get("_file") or j.get("_tap") or j.get("_refused")
                                                  or board_answered(j, j.get("_said", turn["said"]), epoch) for j in jobs)):
        return {"allow": True, "why": "the turn was not about a clip job"}
    why = "no open Flow job is IU's move"
    for j in jobs:
        said = j.get("_said", turn["said"])
        step = (iu_step(j) or intake_step(j, said, epoch, {x["job"] for x in jobs if x.get("status") == "open"})
                or gameplay_step(j))
        if j.get("status") == "open" and j.get("mode") in FLOW_MODES and fix_gens(j, said, epoch):
            step = hand_over(j)
        raw = raw_final(j, turn.get("reply"))
        if raw:
            step = ("ส่งคลิปโดยไม่ผ่าน deliver ฟิกยังไม่ได้ปุ่มก๊อป",
                    f"you handed over {raw} by MEDIA: Fix has no copy buttons, and nothing checked or logged the clip. `clipjob.py deliver {j['job']} "
                    f"--final {raw} …` now. A shot Flow refuses and you left out: `clipjob.py drop-shot {j['job']} K --why …` first.{missing_line(j)}")
        box = chipask.problem(turn.get("reply")) if j.get("status") == "open" and j.get("production") == "auto" else None
        if box:
            step = ("ขอให้ฟิกลบรูปในช่อง prompt ทั้งที่ยังไม่ได้เช็กว่ามีจริง", f"your last reply is no good: {box}. Then tell him in one line that he need not delete anything")
        if not step:
            continue
        if not (j.get("_tap") or raw or box) and waits_on_fix(j, turn["fix_at"], epoch):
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
                            "Do it now, in this turn, with tool calls, and keep going until the board is with Fix, a shot "
                            "is in review, its prompt is packed to him, or the clip is delivered. No status summary, no "
                            "\"พิมพ์ต่อ\", no reply to this message. Only when you "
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
