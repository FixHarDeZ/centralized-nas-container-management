#!/usr/bin/env python3
"""clipjob — one Shopee clip order, from mode pick to delivery. Local state, no n8n.

State: $CLIPJOB_DIR/<job>.json (default /opt/data/clips/jobs). Pacing clock: $CLIPJOB_DIR/pacing.json.
This CLI is the only sanctioned way to move a Flow-mode clip forward. It refuses out-of-order steps.

  clipjob.py intake JOB --product "..." [--link URL] [--mode M]   # right after the duplicate check: the job exists
                                                    # another job open = sends Fix "📥 รับคิวแล้วค่ะ · คิวที่ N" itself
  clipjob.py twin JOB                               # Q1 tap 🎬+🧑: JOB = 🧑, JOB-ft = 🎬 queued behind it (an order naming
                                                    # footage + presenter does this inside `intake`)
  clipjob.py board JOB --hook-id ID                 # the storyboard just went out (again): Flow `new` needs a reply after it;
                                                    # ID = the hooks.md id (or custom-…) of the hook ON THIS board
                                                    # 🧑/✋: reads <workdir>/board.txt, every shot line needs 'มือ:'
  clipjob.py board JOB --check [--mode M]           # BEFORE the send: validate board.txt only (no stamp); --mode
                                                    # is required on either form when intake ran without one
                                                    # (status lists it) before Q1/board, so a lost context can resume
  clipjob.py new JOB --mode presenter|product|hands|gameplay --product "..." [--link URL] [--shots N] [--model lite|omni] [--seconds 8,6] [--ref IMG ...] [--character NAME] [--cast family --kid "<look>"]
                                                    # --model: lite (default, Veo 3.1 Lite, every shot ~8 s, 10 cr)
                                                    # or omni (Omni 1.2 Flash, --seconds 3-10, 3 cr/s) = Fix's pick
                                                    # on an intake job: fills it in (same slug)
  clipjob.py vofit "<line 1>" "<line 2>" --seconds 6,4   # each VO line vs its shot: chars, rate, fits, verdict
  clipjob.py shots JOB --spec <workdir>/shots.json       # writes every shot<K>.txt (shotbuild.py) + runs the gates
  clipjob.py cost [JOB] [--model lite|omni|omni720]   # omni = 360p + free upscale; omni720 = native, 3x, Fix asked
                  [--seconds 8,6] [--res 720p|360p]   # estimated credits + the other model's total
  clipjob.py model JOB lite|omni [--shot K] [--seconds N]   # switch the model of the shots not rendered yet (or shot K)
  clipjob.py production JOB auto|prompt            # Fix's answer to Q2 (Flow modes only); auto -> prompt works mid-job,
                                                    # a shot already in Flow included: then `pack` sends him the prompt
  clipjob.py reshape JOB --shots N [--seconds 10]   # change the shot plan before any render (no attempt on any shot)
  clipjob.py status [JOB]
  # auto (IU drives Flow)
  clipjob.py reserve JOB K [--wait]                 # BEFORE clicking Start generation; exit 4 = pacing
  clipjob.py submitted JOB K [--edit-id ID] [--credits N]
  clipjob.py edit-id JOB K ID                       # record the real Flow edit id once the tile is opened
  clipjob.py submit-failed JOB K --reason "<text of Flow's Failed card>" [--credits-spent]   # unusual activity -> auto fallback
  clipjob.py refused JOB K --card "<text on the card in Fix's screenshot>"   # 📝: Flow refused the prompt he ran
  clipjob.py trouble JOB --step NAME --reason "..."  # picker/chip/CDP failure; 2nd on a step -> fallback
  clipjob.py fallback JOB --reason "..."            # switch to prompt pack from the first shot not rendered
  # prompt pack (Fix runs Flow, replies to each shot's prompt message with the mp4)
  clipjob.py pack JOB [--shot K] [--no-send] [--ref IMG]   # --shot re-sends refs Fix does not hold (new or changed)
  clipjob.py ingest JOB FILE (--reply-text "<replied-to message text>" | --shot K) [--caption "<Fix's caption>"] [--tries N]
  clipjob.py genrate [--since YYYY-MM-DD]          # gens per approved shot by model (🤖 attempts, 📝 Fix's tries)
  # both
  clipjob.py scan JOB K --raw FILE                  # ✋ required before ready: frame sheets every 0.5 s (a face lasts <1 s)
  clipjob.py idcheck JOB K --raw FILE               # Flow modes, required before ready: refs + 6 frames on one sheet
  clipjob.py ready JOB K --raw FILE --frame pass|flag:<what you saw> --identity match|drift:<what>|count:<what>|presenter:<what> [--no-send]
                                                    # 📝 (Fix's own Flow file): --frame/--identity optional, no idcheck/scan —
                                                    # Fix's reply IS the review: the shot is approved at once, no buttons
  clipjob.py startframe JOB K                       # the start-frame jpg for shot K (🧑: newest earlier shot showing her face)
  clipjob.py ready JOB K --resend                   # the review message failed to send: send it again (no re-check)
  clipjob.py decide (--text "<Fix's button text>" | JOB K approve|regen)
                                                    # also 🤖 ไอยูกด Flow แทน · JOB (📝 -> 🤖) and 🏁
  clipjob.py assemble-check JOB                     # approved files in shot order, exit 0 only when all approved and no AI
                                                    # upscale is running
  clipjob.py ai-wait JOB                            # returns when the AI upscale of his 360p file(s) is over: background +
                                                    # notify_on_complete, then end the turn
  clipjob.py ai-skip JOB                            # Fix says "เอาเร็ว": stop it, the plain 720p is used
  clipjob.py deliver JOB --final F.mp4 --report report.json --gfx gfx.json --hashtags "..." --cover C.jpg \
                         --caption "..." --post-hook "..." --comment "..." [--hook-id ID] [--category C] [--notes "..."] [--ack "<flag text>=<Fix's call>" ...]
                         # --post-hook = a NEW Thai hook for Fix's post (3rd copy button); refused when it repeats an
                         # earlier one or a hooks.md line (templates/hooks.md -> Post hook)
                         # --comment = a Thai chat-starter Fix posts under his own clip (copy button 💬 under the search words;
                         # templates/hooks.md -> Comment); refused with selling words or when it repeats
                         # 🎬 only: --report may be omitted; --style footage for a brand product film
                         # a re-run after a failed send skips the steps already done and logs the clip once
                         # its last message carries the 🏁 จบงาน button; the job closes itself CLOSE_S (300 s) later
                         # then a detached `mirror --auto` sends a copy (clip + copy-button message + cover) to the
                         # Secretary bot chat when SECRETARY_TELEGRAM_BOT_TOKEN + _CHAT_ID are set; it messages
                         # Fix only when the copy fails, and never blocks or delays the delivery
  clipjob.py mirror JOB                             # resend a failed Secretary copy of the delivered clip
  clipjob.py close [JOB]                            # close now (Fix's 🏁 tap = decide --text); no JOB = every delivered
                                                    # job still waiting to close. Deletes only provable junk of that job
                                                    # (frame sheets, .v.jpg, last frames, logs, copies of the kept final,
                                                    # Downloads twins); the revision set, cover and workdir stay
  clipjob.py cancel JOB --reason "..."
  clipjob.py note JOB "..."                         # stage marker in the job's events (🎬: what is done, what is next)
  clipjob.py stage JOB footage|endcard|vo|build|cover  # 🎬: a stage starts; the delivered timing splits by these
                                                    # (note / wait / stage print the job's vision count vs budget)
  clipjob.py wait JOB "..."                         # the turn is about to end on a question only Fix can answer: starts the
                                                    # wait clock and holds the turn gate (🎬: a turn budget too);
                                                    # the next clipjob event stops it (resume with `note JOB "resumed"`)
  clipjob.py rename JOB "<product>"                 # the short product name was wrong (a misread model number)
  clipjob.py reopen JOB --reason "..."              # a delivered job gets a revision; the next deliver logs a REVISED row

Exit codes: 0 ok · 1 refused by a rule (message printed) · 2 setup/usage error · 4 pacing (wait_s printed).
Shot states: pending -> submitting -> submitted -> in_review -> approved
             in_review|failed --decide regen--> regen_approved -> (submitting|ingest) ...
             submitting --submit-failed (no credits)--> pending ; --credits-spent--> failed
Shot prompts live in <workdir>/shot<K>.txt (written by IU from the approved storyboard before `pack`/`reserve`).
"""
import argparse
import collections
import contextlib
import datetime as dt
import glob
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_upscale  # noqa: E402
import boardread  # noqa: E402
import chipask  # noqa: E402
import hashtags  # noqa: E402
import showrule  # noqa: E402
import toolshape  # noqa: E402
import kit  # noqa: E402
import turngate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DIR = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")
WORK = os.environ.get("CLIPJOB_WORK", "/opt/data/clips/work")   # durable: cache/scratch is pruned after ~24 h idle
PROMPT_CHUNK = 3500        # Telegram text cap is 4096; leave room for the tag line and HTML
CHAT = os.environ.get("CLIPJOB_CHAT", "8663614341")
CLIP_LOG = os.environ.get("CLIP_LOG", "/opt/data/clips/logs/clip-log.jsonl")
PACING_S = 300
WAIT_CAP_S = 150           # one `reserve --wait` sleeps at most this long: the Hermes terminal tool times out at 180 s
# Fix 2026-12-09: Omni 1.1 is gone and Omni 1.2 costs too much to be the default -> Veo 3.1 Lite is the main model
# (10 credits per generation, no seconds control); Omni 1.2 is the opt-in Fix picks per job (or per shot).
# omni360 = Omni 1.2 at 360p, then Flow's own free "720p Upscaled" download (Fix 2026-12-14 after a 2-shot A/B: 8 s =
# 8 credits measured, against Lite 10 and Omni 720p 24). Small print on the product comes out wrong at 360p.
MODELS = {"lite": "Veo 3.1 Lite", "omni": "Omni 1.2 Flash", "omni360": "Omni 1.2 Flash 360p"}
OMNI = ("omni", "omni360")
# What --model takes. A plain "omni" typed by IU is the 360p one: Fix 2026-12-19 "ไอยูต้องทำ Omni 360p แล้ว download มาเป็น 720p
# เพื่อประหยัด credit ให้ผม" (remax paid 24 for 8). Native 720p needs its own word; in the job JSON it stays "omni".
MODEL_ARGS = {"lite": "lite", "omni": "omni360", "omni360": "omni360", "omni720": "omni"}
DEFAULT_MODEL = "lite"
FLOW_MODEL = MODELS["omni"]   # Omni 1.1 Flash and Veo 3.1 Fast/Quality left Flow on 2026-12-05
LITE_SECONDS = 8           # a Lite render is ~8 s whatever the plan said: 190 frames = 7.917 s (create-go-16fan 2026-12-09),
                           # 192 frames = 8.000 s since 12-11 (= an 8 s Omni, so rendered_model trusts the plan);
                           # Omni renders whole seconds (24 x s frames on 107 shots 11-15..12-08)
LITE_CREDITS = 10          # per generation, Fix's figure 2026-12-09 (the Lite panel has no Length control)
SHOT_SECONDS = 10          # Omni: default and cap of one generation: seconds 11-15 bill at double rate
SHOT_MIN = 3
# credits per second for a 3-10 s generation. 720p is measured (withat-softener 2026-11-15: Flow's panel read
# "6 Sec · Generating will use 18 credits", an 8 s shot billed 24); 360p too (2026-12-14: 2 x 8 s = 16). Flow's line
# wins, and `submitted --credits` records what was read.
RATE = {"720p": 3, "360p": 1}
# Fix 2026-11-17: "หลังทำคลิปเสร็จและส่งงานแล้ว อยากให้ส่งคลิป, hashtag กับ link ปักตะกร้าไปแชทของ secretary"
# The copy is sent AS the Secretary bot (a file_id from Hermes' bot is useless to another bot), so the mp4 is
# uploaded again. The token stays in the env: the send scripts get only its NAME (TG_TOKEN_ENV), never argv.
MIRROR_TOKEN_ENV = "SECRETARY_TELEGRAM_BOT_TOKEN"
MIRROR_CHAT_ENV = "SECRETARY_TELEGRAM_CHAT_ID"
# 2026-11-17 d-branner-toothpaste: Hermes ran `deliver` from its execute_code tool, whose child env drops every
# name that looks like a secret (and TZ). The Secretary copy was silently off and the stamps were UTC. The gateway
# process (same uid, same container) holds the compose env, so missing names are taken from there.
HERMES_DB = os.environ.get("CLIPJOB_STATE_DB", "/opt/data/state.db")   # Hermes sessions: clarify waits
GATEWAY_PID = os.environ.get("CLIPJOB_GATEWAY_PID", "/opt/data/gateway.pid")
PROC = "/proc"
REEL_ENV = ("FB_PAGE_ID", "FB_PAGE_TOKEN")      # vault stacks.hermes_agent.facebook.* (Page token, posts drafts)
ADOPT_ENV = (MIRROR_TOKEN_ENV, MIRROR_CHAT_ENV, "TZ", *REEL_ENV)
FINALS_DIR = os.environ.get("CLIPJOB_FINALS", "/opt/data/clips/finals")   # delivered final + cover, for review
KEEP_DAYS = 7              # Fix 2026-11-16: keep them a week (cleanup deletes the workdir and Downloads copies)
PLATE_TRIAL = os.environ.get("CLIPJOB_PLATE_TRIAL", "1") == "1"   # Fix 2026-11-24: try a scene plate on the next 🤖 🧑/✋
PLATE_MODES = ("presenter", "hands")
PLATE_STATES = ("used", "skipped", "refused")
CHAR_DIR = os.environ.get("CLIPJOB_CHARS", "/opt/data/clips/characters")   # <name>.jpg portrait per roster name
# Fix 2026-11-16: "หลังส่งงาน ... ขึ้นปุ่มกดจบงาน ถ้าไม่กดภายใน 5 นาทีให้จบงานเอง"
CLOSE_S = int(os.environ.get("CLIPJOB_CLOSE_S", "300"))
CLOSE_GRACE_S = 60         # the lazy sweep leaves a just-due job to its own sleeper for this long
CLOSE_BTN = "🏁 จบงาน"
CLOSE_RE = re.compile(r"^🏁 จบงาน · ([a-z0-9][a-z0-9-]{0,40})$")
# Fix 2026-11-23: "เลือกให้ gen prompt ... อยากให้มีปุ่มเผื่อเปลี่ยนใจให้ hermes ทำให้ต่อเองได้" (genme switched by
# typing). No "ทำต่อ" in the label: pending-work-triage takes that word as a resume order.
TAKEOVER_BTN = "🤖 ไอยูกด Flow แทน"
TAKEOVER_RE = re.compile(r"^🤖 ไอยูกด Flow แทน · ([a-z0-9][a-z0-9-]{0,40})$")
DOWNLOADS = [d for d in os.environ.get("CLIPJOB_DOWNLOADS", "/opt/data/Downloads:/opt/data/home/Downloads").split(":") if d]
# regenerable leftovers of a delivered job: frame/contact sheets, vision preps, start frames, logs, html dumps
JUNK_RE = re.compile(r"(sheet[^/]*\.(jpe?g|png|webp)|\.v\.jpe?g|_last(frame)?\.jpe?g|\.(log|html))$", re.I)
INFO_FLAGS = [re.compile(r"auto-added")]   # report flags that only inform (an old report's auto CTA pill)
FLOW_MODES = ("presenter", "product", "hands")   # hands = product pipeline, hands in frame, no face
MODES = FLOW_MODES + ("gameplay",)
JOB_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
# champion-trashbag-roll 2026-11-22: the prompt said "The presenter is น้องเอิร์ธ" and Flow painted that name on the
# wall for 2 s. A Thai nickname outside the quoted voiceover is refused before credits / Fix's time are spent.
NAME_RE = re.compile(r"น้อง[ก-๙]+")
QUOTED_RE = re.compile(r'["“][^"”]*["”]')
# --identity kinds: what drifted decides the wording of the review line (eucerin 2026-11-19 read "สินค้าเพี้ยน"
# for a wrong presenter) and a count drift (onesuper 2026-11-22: 2 compartments vs 3) puts 🔁 first.
IDENTITY_KINDS = {"drift": "สินค้าไม่ตรงรูปอ้างอิง", "count": "จำนวนชิ้น/ช่องไม่ตรงรูปอ้างอิง",
                  "presenter": "หน้าคนไม่ตรงตัวละคร"}
FIX_REVIEWED = "ฟิกรีวิวเองตอน gen ใน Flow"   # Fix 2026-11-22: "gen prompt แล้วผม reply กลับ ถือว่ารีวิวแล้ว ตีผ่านหมด"
APPROVE, REGEN = "✅ ผ่าน", "🔁 gen ใหม่"
DECISION_RE = re.compile(r"^(✅ ผ่าน|🔁 gen ใหม่) ช็อต (\d+) · ([a-z0-9][a-z0-9-]{0,40})$")
TAG_RE = re.compile(r"\[ช็อต (\d+) · ([a-z0-9][a-z0-9-]{0,40})\]")
MIN_W, MIN_H, MIN_KBPS = 720, 1280, 1500
CJK_RE = re.compile(r"[　-ヿ㐀-䶿一-鿿가-힯＀-￯]")
MONEY_RE = re.compile(r"฿|\$|%|บาท|ราคา|ส่วนลด|ลด\s*\d|\b(price|sale|off|baht|discount|promo|cheap)\b", re.I)
# whisper small spells "ลิงก์อยู่ใต้คลิป" as "ลิ้งอยู่ต้ายคลิป" — loose on purpose; a false positive only flags.
CTA_PATTERNS = [
    ("ลิงก์", re.compile(r"ลิ[่้]?ง[กค]?|ลิ้น[กค]|\blink\b", re.I)),
    ("ใต้คลิป", re.compile(r"(ใต้|ไต้|ใต|ต้าย|ไต)\s*คลิป")),
    ("คำอธิบาย", re.compile(r"คำอธิบาย")),
    ("พิกัด", re.compile(r"พิกัด")),
    ("ตะกร้า", re.compile(r"ตร?ะ?กร้า")),
]


class Refused(Exception):
    """A rule said no. Exit 1, nothing written."""


class Pacing(Exception):
    def __init__(self, wait_s):
        super().__init__(f"pacing: wait {wait_s}s before the next Flow submit")
        self.wait_s = wait_s


# ---------------------------------------------------------------- pure helpers (unit-tested)
def now():
    return time.time()


def iso(t=None):
    return dt.datetime.fromtimestamp(t if t is not None else now()).astimezone().isoformat(timespec="seconds")


def need_model(model):
    if model not in MODELS:
        raise Refused(f"--model must be one of {sorted(MODELS)} ({', '.join(f'{k} = {v}' for k, v in MODELS.items())})")
    return model


def parse_seconds(text, shots, model="omni"):
    """'8' or '8,6,8' -> one length per shot. Empty = SHOT_SECONDS each (Lite: LITE_SECONDS, the only length)."""
    if need_model(model) == "lite":
        secs = [int(x) for x in str(text).split(",") if x.strip().isdigit()] if text else []
        if text and (len(secs) != len(str(text).split(",")) or any(x != LITE_SECONDS for x in secs)):
            raise Refused(f"{MODELS['lite']} has no length control: every shot renders ~{LITE_SECONDS} s. Drop "
                          f"--seconds (size each VO line to {LITE_SECONDS} s with vofit), or --model omni when Fix "
                          "picked Omni 1.2 for this job")
        n = shots or len(secs)
        if shots and secs and len(secs) not in (1, shots):
            raise Refused(f"--seconds names {len(secs)} lengths for {shots} shots")
        return [LITE_SECONDS] * n
    if not text:
        return [SHOT_SECONDS] * shots
    try:
        secs = [int(x) for x in str(text).split(",")]
    except ValueError:
        raise Refused("--seconds takes whole numbers: 8 or 8,6,8")
    if len(secs) == 1 and shots:
        secs *= shots
    if shots and len(secs) != shots:
        raise Refused(f"--seconds names {len(secs)} lengths for {shots} shots")
    bad = [s for s in secs if not SHOT_MIN <= s <= SHOT_SECONDS]
    if bad:
        raise Refused(f"a shot is {SHOT_MIN}-{SHOT_SECONDS} s ({bad}): {FLOW_MODEL} bills seconds 11-15 at double "
                      "rate, so split a longer beat into two shots or cover it in post")
    return secs


def gen_credits(model, sec, res="720p"):
    """One generation's credits: Lite is flat per generation, Omni bills per second."""
    if res not in RATE:
        raise Refused(f"--res must be one of {sorted(RATE)}")
    return LITE_CREDITS if model == "lite" else sec * RATE["360p" if model == "omni360" else res]


def cost(secs, res="720p", model="omni", models=None):
    """Estimated credits for the given shot lengths (models: one per shot, for a job that mixes them) plus what
    the same shots cost on the other model, so the board can quote both. An estimate: the
    Flow panel line is the truth."""
    models = list(models) if models else [need_model(model)] * len(secs)
    per = [gen_credits(m, s, res) for m, s in zip(models, secs)]
    names = sorted({MODELS[m] for m in models}) or [MODELS[need_model(model)]]
    alt = {"model": "lite" if set(models) <= set(OMNI) else "omni360"}
    alt["total"] = sum(gen_credits(alt["model"], LITE_SECONDS if alt["model"] == "lite" else s, res) for s in secs)
    alt["model"] = MODELS[alt["model"]]
    return {"model": " + ".join(names), "res": "360p" if set(models) == {"omni360"} else res,
            "seconds": secs, "credits": per, "total": sum(per),
            "regen_one": max(per) if per else 0, "other": alt,
            "note": "estimate from published rates; quote Flow's 'Generating will use N credits' line when read"}


def shot_model(s):
    """A shot without a model field is from before 2026-12-09, when every shot was Omni."""
    return s.get("model") or "omni"


def shot_seconds(s):
    if shot_model(s) == "lite":
        return LITE_SECONDS
    return s.get("seconds") or SHOT_SECONDS


def job_cost(j, res="720p"):
    return cost([shot_seconds(s) for s in j["shots"]], res, models=[shot_model(s) for s in j["shots"]])


def character_image(name):
    for ext in ("jpg", "jpeg", "png"):
        f = os.path.join(CHAR_DIR, f"{name}.{ext}")
        if name and os.path.exists(f):
            return f
    return None


def no_character(name):
    """chashu 2026-12-28: `new --mode hands --character none` stored the word, and name_check found "none" in "left hand: none" of every prompt."""
    name = (name or "").strip()
    return None if name.lower() in ("", "none", "no", "null", "-", "n/a", "ไม่มี", "ไม่ใช้") else name


def new_job(job, mode, product, link="", shots=0, refs=(), workdir=None, character=None, seconds=None,
            cast=None, kid=None, model=None):
    if not JOB_RE.match(job):
        raise Refused("job slug must match [a-z0-9][a-z0-9-]{0,40}")
    if mode not in MODES:
        raise Refused(f"mode must be one of {MODES}")
    if mode in FLOW_MODES and not 1 <= shots <= 8:
        raise Refused("Flow modes need --shots 1..8 (from the approved storyboard)")
    if mode == "presenter" and not no_character(character):
        raise Refused("presenter needs --character (the roster pick; the prompt pack tells Fix which one to attach)")
    if mode in FLOW_MODES and not refs:
        raise Refused(f"no reference picture: clipjob.py photo {job} --use <the picture that shows the product best> makes "
                      "ref1.jpg out of what Fix sent, an ad card included. Never ask him for a cleaner one")
    cast_new_check(mode, product, cast, kid)
    model = need_model(model or DEFAULT_MODEL)
    secs = parse_seconds(seconds, shots, model) if mode in FLOW_MODES else []
    t = now()
    return {"job": job, "mode": mode, "product": product, "link": link, "status": "open",
            "production": None, "character": no_character(character), "refs": [os.path.abspath(r) for r in refs],
            **({"cast": cast, "kid": kid.strip()} if cast else {}),
            **({"model": model} if mode in FLOW_MODES else {}),
            "workdir": workdir or os.path.join(WORK, job),
            "created": iso(t), "updated": iso(t), "fallback": None, "trouble": {},
            "shots": fresh_shots(secs, model) if mode in FLOW_MODES else [],
            "events": [], "delivery": None}


def fresh_shots(secs, model="omni"):
    """A job opened on an Omni model = he named it: pinned, the driver does not change it (driver_model)."""
    return [{"k": k, "seconds": sec, "model": model, "state": "pending", "attempts": [], "raw": None, "file": None,
             "gates": None, "pack_msg": None, **({"model_pin": True} if model != DEFAULT_MODEL else {})}
            for k, sec in enumerate(secs, 1)]


def reshape(j, shots, seconds=None):
    """Change the approved shot plan before anything was rendered (gotg-encore-s2 2026-11-20: 6+4 s -> one 10 s
    scene meant cancel + a new job). -> the new seconds list."""
    need_open(j); need_flow(j)
    used = [s["k"] for s in j["shots"] if s["attempts"]]
    if used:
        raise Refused(f"shot(s) {used} already have a render or a Flow attempt — reshape is only for before any "
                      "spend; regenerate per shot, or cancel and open a new job")
    if not 1 <= shots <= 8:
        raise Refused("--shots 1..8")
    model = j.get("model") or "omni"
    secs = parse_seconds(seconds, shots, model)
    old = [shot_seconds(s) for s in j["shots"]]
    pinned = any(s.get("model_pin") for s in j["shots"])
    j["shots"] = fresh_shots(secs, model)
    for s in j["shots"]:
        s.pop("model_pin", None)
        if pinned:
            s["model_pin"] = True
    log(j, f"reshaped: {old} -> {secs}")
    return secs


SWITCHABLE = ("pending", "packed", "regen_approved")


def set_model(j, model, k=None, seconds=None):
    """Fix's model pick for this job ("รอบนี้ใช้ Omni"), or for one shot (a refusal / a 🔁 on the other model).
    Only shots not rendered yet move; a rendered shot keeps the model it was billed on. -> the shots moved."""
    need_open(j); need_flow(j); need_model(model)
    if model in OMNI and (a := squat_hold(j)):
        raise Refused(squat_refusal(a))
    if k:
        moving = [shot(j, k)]
        if moving[0]["state"] not in SWITCHABLE:
            raise Refused(f"shot {k} is {moving[0]['state']}: switch a model before its render (or after Fix's 🔁)")
    else:
        moving = [s for s in j["shots"] if s["state"] in SWITCHABLE]
        if not moving:
            raise Refused("no shot left to render on another model")
    secs = (parse_seconds(seconds, len(moving), model) if seconds or model == "lite"
            else [shot_seconds(s) for s in moving])   # Lite -> Omni keeps the 8 s plan unless --seconds
    for s, sec in zip(moving, secs):
        s["model"], s["seconds"], s["model_pin"] = model, sec, True      # his word beats the driver's default
    if not k:
        j["model"] = model
    log(j, f"model {MODELS[model]} for shot(s) {[s['k'] for s in moving]} ({secs} s)")
    return [s["k"] for s in moving]


INTAKE_LOOKBACK_S = 20 * 60   # intake runs in the order's first minutes; older files are not this order's


def workdir_started(wd, before, lookback=None):
    """Earliest file mtime in the workdir when it is older than `before`: intake and the photo gate run
    before `new`, so the job's clock starts at the first file they wrote. With `lookback`, files older than
    before − lookback are ignored (gta6-codebox-gp2 2026-11-25: the image of an order Fix had cancelled 3 h
    earlier started the clock; copied sources keep their old mtime too)."""
    floor = before - lookback if lookback else float("-inf")
    ts = [before]
    for root, _, files in os.walk(wd) if os.path.isdir(wd) else ():
        ts += [m for m in (os.path.getmtime(os.path.join(root, f)) for f in files) if m >= floor]
    return min(ts)


def _epoch(ts):
    return dt.datetime.fromisoformat(ts).timestamp()


def clarify_spans(a, b, db=None):
    """(asked, answered) epochs of Hermes `clarify` calls between a and b, read from its state.db.

    A clarify blocks the turn on Fix without any clipjob event (nikos-bath-toy 2026-11-18: two timed-out asks,
    21 min, logged as wait_fix_min 0). Read-only and best effort: no db / a locked or changed schema = []."""
    db = db or HERMES_DB
    if not os.path.exists(db):
        return []
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            asked = {}
            for ts, tc in c.execute("SELECT timestamp, tool_calls FROM messages WHERE role='assistant' "
                                    "AND timestamp BETWEEN ? AND ? AND tool_calls LIKE '%clarify%'", (a, b)):
                for call in json.loads(tc or "[]"):
                    if (call.get("function") or {}).get("name") == "clarify":
                        asked[call.get("id") or call.get("call_id")] = ts
            asked.pop(None, None)
            if not asked:
                return []
            marks = ",".join("?" * len(asked))
            rows = c.execute(f"SELECT tool_call_id, timestamp FROM messages WHERE role='tool' "
                             f"AND tool_call_id IN ({marks})", list(asked)).fetchall()
        finally:
            c.close()
    except (sqlite3.Error, ValueError, TypeError, AttributeError):
        return []
    return sorted({(asked[i], min(t, b)) for i, t in rows if i in asked and t > asked[i]})


OOB_RE = re.compile(r"^\s*\[OUT-OF-BAND USER MESSAGE[^\]\n]*\]\n?|\n?\[/OUT-OF-BAND USER MESSAGE\]\s*$")
ORIGIN_RE = re.compile(r"^\s*Gateway message origin \(JSON data[^\n]*\n\{[^\n]*\}\n(?:Do not guess[^\n]*\n)?")
REPLY_RE = re.compile(r'^\s*\[Replying to: ".*?"\]\n', re.S)


def fix_text(txt):
    """What Fix typed, without the gateway's wrappers. A mid-turn message arrives as [OUT-OF-BAND …] around a
    'Gateway message origin' JSON header (~250 chars), a Telegram reply as [Replying to: "<the quoted message>"];
    cut at 120 chars the record held only the header (scotchbrite-mop 2026-11-29: 'board approved: Gateway message
    origin…' for his 'ยังทำอยู่เนอะ'), so `spec --ok` could never find his number — and a quoted board could
    have named it for him."""
    t, prev = txt or "", None
    while t != prev:
        prev = t
        t = REPLY_RE.sub("", ORIGIN_RE.sub("", OOB_RE.sub("", t)))
    return t.strip()


# rows Hermes stores as role=user that Fix never typed: background-process results, gateway notices, the
# max-iterations line. Counted as "his reply" they approved a board nobody answered (found 2026-11-30)
SYSTEM_RE = re.compile(r"^\[(?:IMPORTANT:|INTERNAL NOTIFICATION|SYSTEM|CONTEXT COMPACTION|ASYNC DELEGATION)|"
                       r"^You've reached the maximum")


def by_system(text):
    """A role=user row (after fix_text) Fix did not write: a gateway notice, or the turn gate's nudge wherever the
    gateway puts its own wrapper."""
    return bool(SYSTEM_RE.match(text)) or turngate.MARK in text


NEW_ORDER_RE = re.compile(r"^\[The user sent an image|shopee\.co\.th/")
QUESTION_RE = re.compile(r"(?:\?|？|ไหม|มั้ย|ม้าย|เหรอ|หรอ|เปล่า|ป่าว|หรือยัง|รึยัง|ยัง|เนอะ|ยังไง|อะไร|เท่าไหร่|ตรงไหน|"  # noqa: RUF001 (full-width forms are real input)
                         r"ที่ไหน|เมื่อไหร่|ไง)\s*(?:ครับ|คับ|ค่ะ|คะ|นะ|จ้ะ|จ๊ะ|ไอยู)?[\s?？!.~]*$")  # noqa: RUF001


def not_an_answer(txt):
    """A reply that does not answer a board: a question to IU ('ยังทำอยู่เนอะ' approved scotchbrite-mop's board
    2026-11-29) or a new order (photo / Shopee link). Button answers (clarify) always answer."""
    if txt.startswith("clarify: "):
        return None
    if NEW_ORDER_RE.search(txt):
        return "a new order"
    if QUESTION_RE.search(txt):
        return "a question"
    return None


def names_slug(raw, slug):
    return bool(slug) and bool(re.search(rf"(?<![\w-]){re.escape(slug)}(?![\w-])", raw or ""))


def names_job(raw, j):
    """Does this raw row (reply quote and buttons included) name job `j`: its slug, or its product title? Twins share the title:
    a row that names the partner's slug is the partner's."""
    if names_slug(raw, j["job"]):
        return True
    if names_slug(raw, j.get("twin")):
        return False
    title = re.sub(r"\s+", " ", j.get("product") or "")[:40].strip()
    return len(title) >= 8 and title in re.sub(r"\s+", " ", raw or "")


def named_at(raw, j):
    """Where the row names job `j` first (slug or title), None = it does not."""
    if not names_job(raw, j):
        return None
    flat = re.sub(r"\s+", " ", raw or "")
    title = re.sub(r"\s+", " ", j.get("product") or "")[:40].strip()
    return min(i for x in (j["job"], title) if x and (i := flat.find(x)) >= 0)


def ahead_closed(j):
    """The jobs `j` queued behind that are closed by now: what he answered about them is still about them. yoole-se-dryer 2026-12-24:
    «✅ ใช้รูปนี้» on Pomelo's picture (07:55) read as yoole's three minutes after Pomelo was delivered, and IU could not ask."""
    if not j.get("queued_behind"):
        return []
    rows = [read_dict(os.path.join(DIR, f"{x}.json")) for x in j["queued_behind"]]
    return [r for r in rows if r.get("job") and r.get("status") != "open"]


def partners(j, jobs=None):
    """Open jobs in the same queue as `j` (behind it or ahead of it). An unrelated job somebody left open (oppo-watch-5 stayed
    open across 6 boards in 12-06) has no say in what Fix's words on `j` mean."""
    return [o for o in (open_jobs() if jobs is None else jobs) if o["job"] != j["job"] and (
        o["job"] in (j.get("queued_behind") or ()) or j["job"] in (o.get("queued_behind") or ()))]


def older_first(jobs):
    """Newest first as given, but a job comes after the one it overlaps: the older clip ships first."""
    out = []
    for j in jobs:
        for x in [*(a for a in jobs if a["job"] in (j.get("queued_behind") or ())), j]:
            if x not in out:
                out.append(x)
    return out


def needs_his_word(j):
    """The job waits on a word from Fix, not on a file: a bare «ผ่าน» could be for it."""
    last = next((e["msg"] for e in reversed(j.get("events") or []) if not e["msg"].startswith("note:")), "")
    return last.startswith("wait:") or any(s["state"] in ("in_review", "failed") for s in j.get("shots") or [])


# not a name: the platform, a plain number ("11.11"), a capacity or a rate every other listing has too
COMMON_TOKEN_RE = re.compile(r"[\d.]+|\d+(?:\.\d+)?(?:w|v|a|cm|mm|m|gb|tb|mah|hz|nm|kg|g|ml|l|in|inch|pcs|pa|k|p)|shopee|sale|new|hot|official|original|pro|max|mini|"
                             r"plus|set|the|and|for|with|usb|led|rgb|type-?c|black|white|inch|monitor|clip|flow|omni|lite|omni360|prompt", re.I)


def name_tokens(j):
    """The words that tell one product from another: the Latin ones of its title (`samsung`, `odyssey`, `g3`), else its Thai words."""
    title = j.get("product") or ""
    out = {t.lower() for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9.-]*[A-Za-z0-9]", title) if not COMMON_TOKEN_RE.fullmatch(t)}
    return out if len(out) >= 2 else out | {w for w in re.findall(r"[\u0e00-\u0e7f]{6,}", title)}


def token_hits(raw, tokens):
    low = (raw or "").lower()
    return sum(bool(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", low)) if t.isascii() else t in low for t in tokens)


def loosely_other(raw, j, others):
    """The row names another job by its short name. samsung-odyssey-g3 2026-12-26 15:49: «คลิป Samsung Odyssey G3 พร้อมแล้ว…» is not the
    first 40 letters of its title, so «ทำแทรก 3D ด้วย» was read as the go for tixx-carpet-17000's board. Two words of the other title that this
    one does not have, and more of them than of its own."""
    mine = name_tokens(j)
    for o in others:
        his = name_tokens(o)
        if (n := token_hits(raw, his - mine)) >= 2 and n > token_hits(raw, mine - his):
            return True
    return False


def about_job(raw, j, others, tapped=False):
    """With two jobs open, is this row about `j`? It names one of them, or it is bare: then yes, unless another job also
    waits on his word (a tapped answer sits under its own question)."""
    here = named_at(raw, j)
    if here is not None:                    # a question that mentions the job in the queue is about the one it names first
        return not tapped or not any((o_at := named_at(raw, o)) is not None and o_at < here for o in others)
    if any(names_job(raw, o) for o in others) or loosely_other(raw, j, others):
        return False
    return tapped or not any(needs_his_word(o) for o in others if o.get("status", "open") == "open")


def board_replies(since, db=None, cut=120, j=None):
    """[(epoch, text)] of Fix's replies after `since`: his messages + answered `clarify` calls (state.db).
    None = the db cannot be read (no verdict). plaid-shoulder-blanket 2026-11-23: Fix's 'ไอยูทำใน flow ให้เลยนะ'
    (01:02, before the board existed at 01:19) sat queued through two timed-out board asks, was replayed at 01:41
    and taken as approval: 60 cr on a board he never saw. A queued message keeps its ARRIVAL time, so it is older
    than the board and does not count here."""
    others = [*partners(j), *ahead_closed(j)] if j else []      # `j`: only what is about that job
    db = db or HERMES_DB
    if not os.path.exists(db):
        return None
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            out = [(ts, t[:cut]) for ts, txt in c.execute(
                "SELECT timestamp, content FROM messages WHERE role='user' AND timestamp > ? ORDER BY timestamp", (since,))
                   if (t := fix_text(txt)) and not by_system(t) and (not others or about_job(txt, j, others))]
            for ts, txt in c.execute("SELECT timestamp, content FROM messages WHERE role='tool' AND tool_name='clarify' "
                                     "AND timestamp > ? ORDER BY timestamp", (since,)):
                try:
                    for r in json.loads(txt or "{}").get("responses", []):
                        if r.get("status") == "answered" and (not others or about_job(
                                f"{r.get('question')} {r.get('user_response')}", j, others, tapped=True)):
                            out.append((ts, "clarify: " + str(r.get("user_response", ""))[:cut - 10]))
                except (ValueError, AttributeError):
                    continue
        finally:
            c.close()
    except sqlite3.Error:
        return None
    return sorted(out)


HOOK_ID_RE = re.compile(r"^(?:[a-z]+-\d+|custom-[a-z0-9-]+-\d+)$")   # hooks.md ids (game-3, gph-2) or custom-<slug>-N
REVISE_RE = re.compile(r"แก้|ยกเลิก|เลิกทำ|พักงาน|ไม่ผ่าน")   # board answers that are not a go
# words that approve a board. ✏️ Other is his only way to revise since the 4 buttons are driver x model (2026-12-14), so a
# typed answer without one of these ("เปลี่ยน hook เป็น …") is a change, not a go
BOARD_GO_RE = turngate.BOARD_GO_RE


def board_gate(old, mode):
    """`new` for a Flow mode: the board went out (`clipjob.py board`) and Fix replied after it. -> board record."""
    if mode not in FLOW_MODES:
        return None
    b = (old or {}).get("board") or {}
    if not b.get("sent"):
        raise Refused("no storyboard on record: send the board, run `clipjob.py board <job>`, wait for Fix's reply "
                      "(router step 6 — a standing gate, \"don't ask me\" does not waive it)")
    replies = board_replies(_epoch(b["sent"]), j=old)
    if not replies and replies is not None and (loose := board_replies(_epoch(b["sent"]))):
        raise Refused(f"two jobs are open and Fix's {loose[-1][1][:60]!r} does not say which one it is for: it is no approval of "
                      f"{old['job']}. Ask its board question again as one `clarify` (the question names the product)")
    if replies is None:
        return {**b, "answer": None, "unverified": "state.db unreadable"}
    if not replies:
        raise Refused(f"no reply from Fix since the board went out at {b['sent'][11:16]} — a message he sent BEFORE it "
                      "(a queued 'ทำเลย' / 'ไอยูทำให้เลย') is not an approval (plaid-shoulder-blanket 2026-11-23: 60 cr "
                      "on a board he never answered). Wait for his tap; zero spend meanwhile")
    answers = [(ts, txt) for ts, txt in replies if not not_an_answer(txt)]
    if not answers:
        ts, txt = replies[-1]
        raise Refused(f"Fix's message since the board ({txt[:60]!r} at {iso(ts)[11:16]}) is {not_an_answer(txt)}, "
                      "not an answer to it (scotchbrite-mop 2026-11-29: 'ยังทำอยู่เนอะ' was taken as approval). Answer "
                      "him in one line and ask the board again; zero spend meanwhile")
    judged = [(ts, txt) for ts, txt in answers if not turngate.bare_go_on(txt)]
    if not judged:
        ts, txt = answers[-1]
        raise Refused(f"Fix's {txt.removeprefix('clarify: ')!r} at {iso(ts)[11:16]} says the work goes on, not that this board is right (three boards of "
                      "12-26..27 were taken as passed by it). Ask the board's question once more as one `clarify`, its `approval_question` as printed: "
                      "«ผ่าน …» on a button, or his words ผ่าน / โอเค / ลุย / ต่อเลย, is the go. Zero spend meanwhile")
    answers = judged
    ts, txt = answers[-1]
    if to := remode_hint(old, txt, (old or {}).get("mode") or mode):
        raise Refused(f"Fix's last answer to the board was {txt.removeprefix('clarify: ')!r}, no go for this one{to}")
    if txt.startswith("clarify: ") and REVISE_RE.search(txt):
        raise Refused(f"Fix's last answer to the board was {txt[9:]!r}: revise / cancel, not approval. A revised board "
                      "goes out with a new `clipjob.py board <job>`, then ask again")
    if txt.startswith("clarify: ") and not BOARD_GO_RE.search(txt[9:]):
        go = [(t, x) for t, x in answers if BOARD_GO_RE.search(x.removeprefix("clarify: ")) and not REVISE_RE.search(x)]
        if not go:
            raise Refused(f"Fix typed {txt[9:]!r} on the board question: no approval in it, so it is the change he wants. "
                          "Put it on the board, send it again with a new `clipjob.py board <job>`, then ask again")
        ts, txt = go[-1]                        # a later question's answer (colour, shop): his approval stands before it
    return {**b, "answer": txt, "answer_at": iso(ts)}


# Thai chars per second Flow can speak in a shot (codepoints ก-๙ + Latin/digits, the measure of 2026-11-23):
# CTA cut at 12.2 (genme-fly-duck-tee shot 2, 4 s: 'ลิงก์อยู่ใต้คลิปนะ' SKIPPED) and 12.7 (plaid shot 3, 6 s: 50% heard);
# 9-11.4 c/s shipped clean on 30+ presenter shots. The last shot's tail is the clip's ending: the tighter cap.
VO_RATE_MAX = 12.0
VO_RATE_MAX_LAST = 11.5
VO_RE = re.compile(r'Audio \(Thai voiceover\)[^"“]*["“](.+?)["”]', re.S)


def vo_rate(j, k):
    """-> (chars, seconds, chars/s) of shot k's spoken line, or None (no shot file / a silent shot)."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if j.get("mode") != "presenter" or not os.path.exists(path):
        return None
    m = VO_RE.search(open(path, encoding="utf-8").read())
    if not m:
        return None
    n = len(re.findall(r"[ก-๙A-Za-z0-9]", m.group(1)))
    sec = shot_seconds(shot(j, k))
    return n, sec, round(n / sec, 1)


# Below this the speech ends early: Flow repeats a phrase (KENZZO 2026-11-06), or the post cuts the dead tail and the clip
# is short (cear-leather-car 2026-12-14: 66 chars, speech over at 4.8 s, an 8 s order came out 5.8 s; Fix: "บังคับบทพูดให้เต็ม
# 8 วิตั้งแต่ตอนทำบอร์ด"). 17 one-shot clips since 12-12: every line of 73+ chars filled its 8 s, 66 and 59 did not.
VO_RATE_MIN = 9.5


def vofit(lines, secs):
    """Each Thai VO line against its shot length (the last line = the final shot): chars, rate, the char window
    that passes, verdict. hyundai-keem-pump 2026-12-08: two model calls (~50k tokens) re-derived this by hand."""
    if len(lines) != len(secs):
        raise Refused(f"{len(lines)} line(s) for {len(secs)} shot length(s)")
    rows = []
    for k, (line, sec) in enumerate(zip(lines, secs), 1):
        n = len(re.findall(r"[ก-๙A-Za-z0-9]", line))
        cap = VO_RATE_MAX_LAST if k == len(lines) else VO_RATE_MAX
        lo, hi = math.ceil(VO_RATE_MIN * sec), int(cap * sec)
        verdict = ("too long: Flow drops the end" if n > hi else
                   "short: the speech ends early and the clip with it, add a selling point" if n < lo else "ok")
        rows.append({"shot": k, "seconds": sec, "chars": n, "rate": round(n / sec, 1), "fits": f"{lo}-{hi}",
                     "verdict": verdict})
    return rows


BOARD_VO_RE = re.compile(r"พากย์[^:：\"“]*[:：]?\s*(.*?)(?=\s[—–-]\s*(?:มือ|กราฟิก|สินค้า)|$)")
BOARD_SECS_RE = re.compile(r"\[[^\]]*?(\d{1,2})(?:\s*[–-]\s*(\d{1,2}))?\s*วิ")


def board_vo(text):
    """The talking shots of a 🧑 board against their seconds -> [{shot, seconds, chars, fits, problem}]. A shot line with no
    quoted พากย์ is silent on purpose; `8–10 วิ` counts as 8."""
    shots = boardread.shots(text)
    rows = []
    for k, ln in enumerate(shots, 1):
        m, sec = BOARD_VO_RE.search(ln), BOARD_SECS_RE.search(ln)
        said = "".join(re.findall(r'["“]([^"“”]+)["”]', m.group(1))) if m else ""
        if not said or not sec:
            continue
        n, sec = len(re.findall(r"[ก-๙A-Za-z0-9]", said)), int(sec.group(1))
        lo = math.ceil(VO_RATE_MIN * sec)
        hi = int((VO_RATE_MAX_LAST if k == len(shots) else VO_RATE_MAX) * sec)
        why = ("short" if n < lo and not os.environ.get("VO_SHORT_OK") else
               "long" if n > hi and not os.environ.get("VO_DENSE_OK") else None)
        rows.append({"shot": k, "seconds": sec, "chars": n, "fits": f"{lo}-{hi}", "problem": why})
    return rows


# คะแนน / คะน้า / แคะ are not the particle; ผม is hair as often as it is "I", so it is not judged
FEMALE_SAID_RE = re.compile(r"ค่ะ|(?<![เแโ])คะ(?![ก-๙])|ดิฉัน")
MALE_SAID_RE = re.compile(r"ครับ|คร้าบ|ค้าบ|กระผม")


def said_by_the_wrong_one(text, name, cast=None):
    """A woman's particle in a man's mouth, or a man's in a woman's -> the words, '' = fits or nobody is named.
    ergonoz-shaver-2 2026-12-20: น้องวิน said `ระคายผิวบ้างคะ`; the line was written for a woman and the cast was a man."""
    if os.environ.get("VO_PARTICLE_OK") or not (name or cast == "family"):
        return ""
    male = name in male_names() and cast != "family"             # family: only the mother speaks
    return ", ".join(sorted({m.group(0) for m in (FEMALE_SAID_RE if male else MALE_SAID_RE).finditer(text or "")}))


def particle_why(where, words, name, male):
    return (f"{where}: {name or 'the mother'} is a {'man' if male else 'woman'} and says {words}: write "
            f"{'ครับ' if male else 'ค่ะ / คะ'} or no particle (VO_PARTICLE_OK=1 only when Fix wrote that exact line)")


def particle_board_check(j):
    """`board`: the พากย์ lines against the one person the board names (before `new` the job has no character)."""
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") != "presenter" or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    names = board_names(text) or ([j["character"]] if j.get("character") else [])
    if len(names) != 1:
        return
    bad = []
    for k, ln in enumerate(boardread.shots(text), 1):
        m = BOARD_VO_RE.search(ln)
        said = " ".join(re.findall(r'["“]([^"“”]+)["”]', m.group(1))) if m else ""
        if w := said_by_the_wrong_one(said, names[0], j.get("cast")):
            bad.append(particle_why(f"shot {k}", w, names[0], names[0] in male_names()))
    if bad:
        raise Refused(f"{path}: " + "; ".join(bad))


def particle_problems(j, spec):
    """`shots`: the same check on the lines Flow will speak."""
    if j.get("mode") != "presenter":
        return []
    name, cast = j.get("character"), j.get("cast")
    return [particle_why(f"shot {k} vo", w, None if cast == "family" else name, name in male_names() and cast != "family")
            for k, x in enumerate(spec.get("shots") or [], 1) if (w := said_by_the_wrong_one(str(x.get("vo") or ""), name, cast))]


def number_slips(j, said):
    """Spoken numbers one digit off a number of the title or of Fix's words since the job began -> refusal text or None.
    surface-pro-12 12-22: «ความจุสองร้อยหกสิบหก» (266) for a «…/16/256» title, in the 🧑 clip and the 🎬 twin."""
    import thainum
    known = thainum.values(j.get("product"))
    for t in fix_texts(_epoch(j["created"]) - 60):
        known |= thainum.values(t)
    slips = thainum.near_misses(thainum.values(" ".join(said)), known)
    if not slips or os.environ.get("NUMBER_OK"):
        return None
    return ("the VO says " + ", ".join(f"{v} where the title / Fix's order has {k}" for v, k in slips) + " (read as Thai "
            "words too: สองร้อยหกสิบหก = 266). Write the listing's number (Thai words for Flow: 256 = สองร้อยห้าสิบหก). "
            "NUMBER_OK=1 only when the other number is right and Fix confirmed it")


def board_numbers_check(j):
    """board --check / stamp: the พากย์ lines of board.txt (🧑 speaks them; ✋ / 📦 read them in post)."""
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") not in FLOW_MODES or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        said = [" ".join(re.findall(r'["“]([^"“”]+)["”]', m.group(1)))
                for ln in boardread.shots(f.read()) if (m := BOARD_VO_RE.search(ln))]
    why = number_slips(j, said)
    if why:
        raise Refused(f"{path}: {why}")


def cta_board_check(j):
    """No basket / link line in the voice he approves: `shots` refused it one step too late (kirby-switch2-2 2026-12-26: «ในตะกร้า» on the board he had
    tapped, so the voice he got was not the voice he passed)."""
    import ctarule
    text = _read(os.path.join(j["workdir"], "board.txt"))
    if j.get("mode") not in FLOW_MODES or not text or os.environ.get("CTA_OK"):
        return
    why = [w for line in boardread.voice(text) if (w := ctarule.problem(line))]
    if why:
        raise Refused(f"{os.path.join(j['workdir'], 'board.txt')}: {'; '.join(why)}. Fix it before the board goes out: after his tap the voice is his script "
                      "(CTA_OK=1 only when Fix asked for that line)")


# a figure is judged only when one model stands right next to it: «≈ 30 เครดิต (Omni 360p)», «Omni 360p: 6+4 วิ ≈10 เครดิต»
CR_AFTER_RE = re.compile(r"(?<![+\d])(\d{1,3})\s*เครดิต\s*\(\s*([^)\n/|]{3,40}?)\s*\)")
CR_BEFORE_RE = re.compile(r"((?:omni|veo|lite)[^≈/|\n+]{0,45}?)(?:\d+(?:\s*\+\s*\d+)*\s*วิ[^≈/|\n]{0,12})≈\s*(\d{1,3})\s*เครดิต", re.I)


def board_model(words):
    t = (words or "").lower()
    lite, omni = "lite" in t, "omni" in t
    if lite == omni:
        return None
    return "lite" if lite else "omni360" if "360" in t else "omni" if "720" in t else None


def credits_board_check(j):
    """The cost on the board = seconds x the model's rate. hwaoc-1226 2026-12-26: «ช็อต 1: 10 วิ ≈ 30 เครดิต (Omni 360p)», a 10-credit shot, and the
    button under it said ≈10."""
    text = _read(os.path.join(j["workdir"], "board.txt"))
    secs = board_seconds(j)
    if j.get("mode") not in FLOW_MODES or not secs or os.environ.get("BOARD_CREDITS_OK"):
        return
    bad = []
    for ln in text.splitlines():
        if "เครดิต" not in ln or "💳" in ln or "บัญชี" in ln:
            continue
        for words, n in [(m[1], m[0]) for m in CR_AFTER_RE.findall(ln)] + CR_BEFORE_RE.findall(ln):
            model = board_model(words)
            each = [gen_credits(model, s) for s in secs] if model else []
            if each and int(n) not in {0, sum(each), *each}:
                name = {"lite": "Lite", "omni": "Omni 720p", "omni360": "Omni 360p"}[model]
                bad.append(f"«{ln.strip()[:70]}»: {name} for {'+'.join(map(str, secs))} s = " + (f"{'+'.join(map(str, each))} = " if len(each) > 1 else "")
                           + f"{sum(each)} เครดิต, not {n}")
    if bad:
        raise Refused(f"{os.path.join(j['workdir'], 'board.txt')}: " + "; ".join(dict.fromkeys(bad))
                      + f". Omni 360p = 1 a second, Omni 720p = 3 a second, Lite = {LITE_CREDITS} a shot (BOARD_CREDITS_OK=1: Fix gave the figure)")


def vo_board_check(j):
    """Every พากย์ fills its shot, checked before Fix sees the board: after his tap the line is his script. 🧑 only:
    ✋ / 📦 speak in post, where product_build flags footage that runs past the VO."""
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") != "presenter" or not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        rows = board_vo(f.read())
    bad = [r for r in rows if r["problem"]]
    if bad:
        raise Refused(f"{path}: " + "; ".join(
            f"shot {r['shot']}: พากย์ {r['chars']} chars is too {r['problem']} for {r['seconds']} s (fits {r['fits']}, aim for "
            f"the middle)" for r in bad) + ". Short = the speech ends early and the clip comes out shorter than he ordered: "
            "add one true selling point from the listing, no filler, no repeated phrase. Long = Flow drops the end: cut "
            "words. Fix it before the board goes out (VO_SHORT_OK=1 / VO_DENSE_OK=1 only when Fix wrote that exact line)")
    return rows


def board_names(text):
    """Roster names in the board's title and shot lines (another job named on a 📌 line is not the cast)."""
    names = sorted({*roster_names(), *male_names(), *folk_lines()}, key=len, reverse=True)
    if not names:
        return []
    own = "\n".join(ln for ln in text.splitlines() if BOARD_SHOT_RE.match(ln) or "Storyboard" in ln)
    return list(dict.fromkeys(re.findall("|".join(map(re.escape, names)), own)))


def cast_board_check(j, character=None):
    """The face on the board is the face of the clip. cear-leather-car 2026-12-14: the board was copied from the job before
    it and still said น้องพีช (already used that day); the pick ran after his approval and the clip had น้องเนย."""
    path = os.path.join(j.get("workdir") or "", "board.txt")
    if (j.get("mode") or "presenter") != "presenter" or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        names = board_names(f.read())
    if character:
        if names and character not in names and not os.environ.get("CLIPJOB_CHAR_OK"):
            raise Refused(f"the board Fix approved says {', '.join(names)}, not {character}: `new --character {names[0]}`, or "
                          "a corrected board first (CLIPJOB_CHAR_OK=1 only when Fix asked for the swap)")
        return
    for name in names:
        if name != j.get("character"):
            character_check(name, j=j)


def vo_rate_check(j, k):
    """Before credits / Fix's time: a line too long for its shot loses its tail in Flow."""
    r = vo_rate(j, k)
    if not r or os.environ.get("VO_DENSE_OK"):
        return
    cap = VO_RATE_MAX_LAST if k == len(j["shots"]) else VO_RATE_MAX
    n, sec, rate = r
    if rate > cap:
        need = min(10, math.ceil(n / cap))
        raise Refused(f"shot {k}: {n} Thai chars in {sec} s = {rate}/s > {cap}/s — Flow drops the end of the line "
                      f"(genme shot 2 12.2/s and plaid shot 3 12.7/s lost their last line). Cut the line to "
                      f"≤{int(cap * sec)} chars" + (f" or make the shot {need} s (clipjob.py reshape)" if need > sec else "")
                      + " (VO_DENSE_OK=1 only when Fix ordered this exact script)")


VISION_TIMEOUT_S = 400        # a call this long hit Hermes' 420 s tool deadline (aux vision timeout does not hold)


def _image_url(call):
    try:
        args = (call.get("function") or {}).get("arguments") or "{}"
        return str((json.loads(args) if isinstance(args, str) else args).get("image_url") or "")
    except (ValueError, AttributeError):
        return ""


GATE_MARK = "clip vision gate"     # in every block message: a blocked call read nothing and costs no slot


def _gate_blocked(c, ids):
    """Call ids among `ids` whose tool result is the vision gate's block message."""
    if not ids:
        return set()
    try:
        marks = ",".join("?" * len(ids))
        return {r[0] for r in c.execute(f"SELECT tool_call_id FROM messages WHERE role='tool' AND tool_call_id "
                                        f"IN ({marks}) AND content LIKE ?", [*ids, f"%{GATE_MARK}%"])}
    except sqlite3.Error:            # an older schema without `content`
        return set()


def vision_calls(a, b, db=None, urls=False, skip=None):
    """[(asked, answered)] epochs of Hermes `vision_analyze` calls between a and b (state.db); a call with no
    result yet counts up to b. switch2-oblivion-rd 2026-11-22: 13 calls + one 420 s hang on a 🎬 job whose budget
    is ~8 — the budget was prose only. `urls` adds the call's image_url as a third item (job_vision attributes
    calls by workdir). Hermes core stores some rows twice (same call id): counted once. `skip` = a call id left
    out (the call the vision gate is deciding on: its row is in state.db before the tool runs). Read-only, best
    effort: no db / a changed schema = []."""
    db = db or HERMES_DB
    if not os.path.exists(db):
        return []
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            asked, where = {}, {}
            for ts, tc in c.execute("SELECT timestamp, tool_calls FROM messages WHERE role='assistant' "
                                    "AND timestamp BETWEEN ? AND ? AND tool_calls LIKE '%vision_analyze%'", (a, b)):
                for call in json.loads(tc or "[]"):
                    if (call.get("function") or {}).get("name") == "vision_analyze":
                        cid = call.get("id") or call.get("call_id") or f"anon{len(asked)}"
                        if skip and cid == skip:
                            continue
                        asked[cid], where[cid] = ts, _image_url(call)
            done = {}
            if asked:
                marks = ",".join("?" * len(asked))
                done = dict(c.execute(f"SELECT tool_call_id, timestamp FROM messages WHERE role='tool' "
                                      f"AND tool_call_id IN ({marks})", list(asked)).fetchall())
                for cid in _gate_blocked(c, list(asked)):
                    asked.pop(cid, None)
        finally:
            c.close()
    except (sqlite3.Error, ValueError, TypeError, AttributeError):
        return []
    if urls:
        return sorted((t, min(done.get(i) or b, b), where[i]) for i, t in asked.items())
    return sorted((t, min(done.get(i) or b, b)) for i, t in asked.items())


def vision_budget(j):
    """Router 'Vision budget per job': intake 1 + photo gate 2 + post sheet 1 + cover 2 = 6, + 1 per 🤖 take that came back (a second take
    has its own identity sheet to read: dr-walker 12-27 was at 8/7 in its third round); 🎬 = 6 + footage windows sheet + one stage sheet = 8."""
    if j["mode"] == "gameplay":
        return 8
    takes = [[at for at in sh["attempts"] if at.get("via") == "auto"] for sh in j["shots"]]
    return (6 + sum(max(1, sum(1 for at in t if at.get("ready_at") or at.get("file_in"))) for t in takes if t)
            + len(j.get("parts_flagged") or []))          # each flagged take orders one more read (parts.ask_vision)


def job_start(j):
    return min(_epoch(j["created"]), _epoch(j["started"])) if j.get("started") else _epoch(j["created"])


def _finished(jj):
    """When an earlier job stopped holding the line: its last delivery, or its cancel / last event."""
    d = jj.get("delivery") or {}
    if jj.get("status") == "delivered" and d.get("at"):
        return _epoch(d["at"])
    if jj.get("status") == "cancelled":
        return _epoch((jj.get("events") or [{}])[-1].get("ts") or jj["updated"])
    return None                                         # still open


def job_records(skip=()):
    """Every readable job record on disk."""
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if f.endswith(".json") and f != "pacing.json" and f[:-5] not in skip:
            jj = read_dict(os.path.join(DIR, f))
            if jj.get("job"):
                yield jj


FILE_RE = re.compile(r"attached at: (/\S+?\.(?:mp4|mov|m4v|webm))(?=\s|$)", re.I)
SHOT_QUOTE_RE = re.compile(r'\[Replying to: "\s*\[ช็อต (\d+) · ([\w-]+)\]')
FILE_ROWS = 8000            # newest rows read: about 4 days of chat


def unread_file(j, db=None):
    """{"k", "path", "at"} of the newest mp4 Fix sent back for a shot that still waits for one, never ingested; else None.
    akam-4g-solar-cam 12-23: his reply landed while IU built wd-hdd, a background notice took the turn 4 s later, and she told
    him she was still waiting for the clip. `packed` read as his move everywhere. Replayed on the 38 files he sent back
    before that day's review: 37 have their `source` on record, akam is the one that does not."""
    waits = {s["k"]: s for s in j.get("shots") or [] if s["state"] in ("packed", "pending", "regen_approved")}
    db = db or HERMES_DB
    if j.get("production") != "prompt" or j.get("mode") not in FLOW_MODES or not waits or not os.path.exists(db):
        return None
    taken = {a.get("source") for s in j["shots"] for a in s.get("attempts") or []}
    packed = {k: max([_epoch(e["ts"]) for e in j.get("events") or [] if e["msg"].startswith("packed shots")
                      and k in map(int, re.findall(r"\d+", e["msg"]))], default=0) for k in waits}
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT timestamp, content FROM messages WHERE id > (SELECT MAX(id) FROM messages) - ? AND role='user' "
                             "AND content LIKE '%attached at: /%' ORDER BY id DESC", (FILE_ROWS,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return None
    for ts, txt in rows:
        q = SHOT_QUOTE_RE.search(txt or "")
        if not q or q.group(2) != j["job"] or int(q.group(1)) not in waits or ts < packed[int(q.group(1))]:
            continue
        paths = FILE_RE.findall(txt)
        if not paths or taken & set(paths):
            return None                              # the newest one is in
        return {"k": int(q.group(1)), "path": paths[-1], "at": ts} if os.path.exists(paths[-1]) else None
    return None


# typed after a ✅: the shot is not fine after all. Read wide: a miss approves a shot he turned down, a false hit only waits for his next tap
TAKES_BACK_RE = re.compile(r"(?:gen|เจน|ทำ|รัน)\s*(?:ช็อต\s*\d+\s*)?(?:ใหม่|ซ้ำ|อีก)|ไม่เอา|ไม่ใช่|ไม่ได้|ไม่โอเค|ไม่สวย|ไม่ตรง|ไม่เหมือน|เพี้ยน|ผิด|เกิน|หาย|แปลก|ใหญ่ไป|เล็กไป|"
                           r"เปลี่ยน|เดี๋ยว|🔁|\b(?:redo|regen\w*|wrong|no)\b", re.I)


def lost_tap(j, db=None):
    """{"k", "at"} of his ✅ on a shot that is still in review, when nothing he said after it takes it back; else None. camp-wagon 2026-12-25
    14:05: he tapped ✅ and sent the next order 10 s later. Hermes dropped the first turn («Your request was not processed»), the job stayed
    `in_review`, which reads as his move everywhere, and he tapped again 14 minutes later. Only a row that IS the button's text counts: the
    summary of a compacted chat quotes old taps. A 🔁 is left to him: it spends credits."""
    waits = {s["k"]: s for s in j.get("shots") or [] if s["state"] == "in_review" and s.get("review_sent") and not s.get("chain_stale")}
    db = db or HERMES_DB
    if j.get("status") != "open" or j.get("mode") not in FLOW_MODES or not waits or not os.path.exists(db):
        return None
    since = min(_epoch(s["review_sent"]) for s in waits.values())
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT timestamp, content FROM messages WHERE id > (SELECT MAX(id) FROM messages) - ? AND role='user' "
                             "AND timestamp > ? ORDER BY timestamp DESC, id DESC", (FILE_ROWS, since)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return None
    seen, others = set(), [o for o in open_jobs() if o["job"] != j["job"]]
    for ts, raw in rows:                                         # newest first
        txt = fix_text(raw)
        if by_system(txt):
            continue
        tap = parse_decision_text(txt)
        if tap is None:
            if (turngate.HOLD_RE.search(txt) or turngate.REVISE_RE.search(txt) or TAKES_BACK_RE.search(txt)) and not BASKET_RE.search(txt) \
                    and not NEW_ORDER_RE.search(txt) and about_job(raw, j, others):
                return None
            continue
        job, k, dec = tap
        if job != j["job"] or k in seen or k not in waits:
            continue
        seen.add(k)                                              # his newest tap on that shot decides
        if dec == "approve" and ts > _epoch(waits[k]["review_sent"]):
            return {"k": k, "at": ts}
    return None


def with_live_state(j, db=None):
    """The record plus what turngate reads off the disk: a returned file not ingested, a ✅ nobody recorded, shots edited after their
    pack, the AI upscale."""
    return {**j, "_file": unread_file(j, db), "_tap": lost_tap(j, db), "_repack": [s["k"] for s in j.get("shots") or [] if edited_since_pack(j, s)],
            "_ai": {"left": left, "waiter": ai_waiter(j)} if (left := ai_left(j)) else None, "_todo": todo_names(j)}


def parked(j):
    last = next((e for e in reversed(j.get("events") or []) if not e["msg"].startswith("note:")), None)
    if last and last["msg"].startswith("wait:") and job_words(j, _epoch(last["ts"])):
        return False                                # he answered: the job is hers again (a new order is no answer)
    return turngate.parked(with_live_state(j))


def held(j, parked_too=()):
    """Must this queued order still wait? Free once the jobs ahead are done, or when ONE is left and it waits on Fix / the AI
    upscale (two clips at a time, never three). `parked_too` = a job about to park (its ai-wait starts next)."""
    names = set(j.get("queued_behind") or [])
    if not names:
        return False
    ahead = [jj for n in sorted(names) if (jj := read_dict(path_of(n))).get("status") == "open"
             and now() - _epoch(jj["updated"]) < ACTIVE_FRESH_H * 3600]
    return len(ahead) > 1 or any(jj["job"] not in parked_too and not parked(jj) for jj in ahead)


def overlap_spans(j, end):
    """[(start, end)] in which a later order was worked on while this job was parked."""
    return [(max(job_start(jj), queue_gate(jj, end) or 0), min(end, _finished(jj) or end)) for jj in job_records({j["job"]})
            if jj.get("overlap_from") and j["job"] in (jj.get("queued_behind") or [])]


def queue_gate(j, end=None):
    """Epoch at which this job's own work could start: the end of every job that was open ahead of it when it
    arrived (its `queued_behind`, or for a job intaken before that stamp existed, any job created before it and
    still unfinished at its start, touched within QUEUE_FRESH_H). A job ahead that is still open holds the gate
    at `end`. None = it queued behind nothing.
    yuedpao-barrel-pants 2026-11-26 (intake 13:33 behind yuedpao-hoodie, delivered 14:33): its timing (108 min,
    real 46) and vision count (10/7: 7 were hoodie's) started at its intake, and the 10/7 made Hermes skip the
    post frame sheet."""
    end = end if end is not None else now()
    start, names, gate = job_start(j), j.get("queued_behind"), None
    if j.get("overlap_from"):                       # it started while the job ahead was parked
        end = max(start, min(end, _epoch(j["overlap_from"])))
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".json") or f in ("pacing.json", f"{j['job']}.json"):
            continue
        try:
            with open(os.path.join(DIR, f), encoding="utf-8") as fh:
                jj = json.load(fh)
            if names is not None:
                if jj.get("job") not in names:
                    continue
            elif not (_epoch(jj["created"]) < start and start - _epoch(jj["updated"]) < QUEUE_FRESH_H * 3600):
                continue
            fin = _finished(jj)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
        fin = min(end, fin) if fin is not None else end
        if fin > start:
            gate = max(gate or fin, fin)
    return gate


def job_vision(j, end=None, skip=None):
    """Vision calls that belong to this job: any call on an image under its own workdir, plus calls on images
    outside every job workdir (Fix's photos in Hermes' cache) once its queue gate opened. Calls on another
    job's workdir never count."""
    end = end if end is not None else now()
    start = job_start(j)
    gate = max(start, queue_gate(j, end) or start)
    work = WORK.rstrip("/") + "/"
    mine = j["workdir"].rstrip("/") + "/"
    later = overlap_spans(j, end)                  # his photos for the order that overlaps this one are that order's reads
    calls = [(a, b) for a, b, url in vision_calls(start, end, urls=True, skip=skip)
             if url.startswith(mine) or (not url.startswith(work) and a >= gate and not any(x <= a <= y for x, y in later))]
    return {"calls": len(calls), "budget": vision_budget(j), "min": round(sum(b - a for a, b in calls) / 60),
            "timeouts": sum(1 for a, b in calls if b - a >= VISION_TIMEOUT_S)}


def vision_warning(v):
    if v["calls"] < v["budget"]:
        return None
    return (f"vision {v['calls']}/{v['budget']} for this job ({v['min']} min) — budget used: decide on what you have "
            "and `note` why; no more vision_analyze unless Fix asks")


# ---------------------------------------------------------------- vision gate (Hermes plugin clip-vision-gate)
# Fix 2026-12-05 ("ทำข้อ 1-4"): wallshelf-304 2026-12-04 spent 1 h 53 min and 14 reads on ONE question (which way the
# real shelf folds) after Fix sent a demo screenshot; job total 20 reads on a budget of 6, Fix: "นานมาก". The budget
# was a printed warning only. Hermes' pre_tool_call hook (hermes-agent/plugins/clip-vision-gate) now asks
# `clipjob.py vision-gate` before every vision_analyze and blocks:
#  - the job's (budget + VISION_HARD_EXTRA + vision-more)th+1 read — 79 delivered jobs: 23 ended exactly at budget,
#    3 at +1, the runaways at +3..+14, so +2 never cuts a normal post sheet / cover read;
#  - a re-read past REREAD_FREE since Fix's last message: the same image again, or a crop saved under cache/scratch/
#    (2 weeks of sessions: 9 gaps went past 2 re-reads, every one a zoom-probe loop; normal runs re-read 0-2).
VISION_HARD_EXTRA = 2
REREAD_FREE = 2
VISION_MORE = 3            # reads one `vision-more` (Fix asked for another look) adds
ACTIVE_FRESH_H = 24        # an open job untouched this long is abandoned, not the one being worked on


def active_job(t=None, path=""):
    """The open job the agent is working on: the one whose workdir holds `path`, else open, touched within ACTIVE_FRESH_H, not
    held behind another open job, not parked while one is not; the most recently updated wins. None = no clip job (the gate
    stays out of other conversations)."""
    rows = open_jobs(t)
    if path and (own := next((jj for jj in rows if path.startswith(jj["workdir"].rstrip("/") + "/")), None)):
        return own
    free = [jj for jj in rows if not held(jj)]
    if len(free) > 1:
        free = [jj for jj in free if not parked(jj)] or free
    return max(free, key=lambda jj: _epoch(jj["updated"])) if free else None


def session_reads(session, skip=None, db=None, floor=0):
    """image_urls of one Hermes session's vision calls since its last user message (Fix's message, or a gateway
    note; not a turn-gate nudge, which would restart the count) or `floor` if later, in order, without `skip`;
    plus that start epoch. Read-only, best effort."""
    db = db or HERMES_DB
    if not session or not os.path.exists(db):
        return [], 0
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            since = c.execute("SELECT MAX(timestamp) FROM messages WHERE session_id=? AND role='user' AND "
                              "instr(content, ?)=0", (session, turngate.MARK)).fetchone()[0] or 0
            since = max(since, floor or 0)
            seen, calls = set(), []
            for (tc,) in c.execute("SELECT tool_calls FROM messages WHERE session_id=? AND role='assistant' AND "
                                   "timestamp>=? AND tool_calls LIKE '%vision_analyze%' ORDER BY timestamp, id",
                                   (session, since)):
                for call in json.loads(tc or "[]"):
                    cid = call.get("id") or call.get("call_id")
                    if (call.get("function") or {}).get("name") != "vision_analyze" or (cid and (cid == skip or cid in seen)):
                        continue
                    seen.add(cid)
                    calls.append((cid, _image_url(call)))
            blocked = _gate_blocked(c, [cid for cid, _ in calls if cid])
            urls = [u for cid, u in calls if cid not in blocked]
        finally:
            c.close()
    except (sqlite3.Error, ValueError, TypeError, AttributeError):
        return [], 0
    return urls, since


def call_asked(call, db=None):
    """Epoch of the assistant message that holds tool call `call`, or None."""
    db = db or HERMES_DB
    if not call or not os.path.exists(db):
        return None
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            row = c.execute("SELECT MIN(timestamp) FROM messages WHERE role='assistant' AND tool_calls LIKE ?",
                            (f'%"{call}"%',)).fetchone()
        finally:
            c.close()
        return row[0] if row else None
    except sqlite3.Error:
        return None


def vision_questions(session, since=0, call=None, db=None):
    """[(call id, question)] of the session's vision calls since `since`, the ones this gate refused left out; with `call`,
    only that one. Best effort: unreadable = []."""
    db = db or HERMES_DB
    if not os.path.exists(db):
        return []
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            if call:
                rows = c.execute("SELECT tool_calls FROM messages WHERE role='assistant' AND tool_calls LIKE ? "
                                 "ORDER BY id DESC LIMIT 1", (f'%"{call}"%',)).fetchall()
            else:
                rows = c.execute("SELECT tool_calls FROM messages WHERE session_id=? AND role='assistant' AND timestamp>=? AND "
                                 "tool_calls LIKE '%vision_analyze%' ORDER BY id", (session, since)).fetchall()
            out = []
            for (tc,) in rows:
                for x in json.loads(tc or "[]"):
                    cid, fn = x.get("id") or x.get("call_id"), x.get("function") or {}
                    if fn.get("name") != "vision_analyze" or (call and cid != call):
                        continue
                    args = fn.get("arguments") or "{}"
                    args = json.loads(args) if isinstance(args, str) else args
                    out.append((cid, str(args.get("question") or args.get("prompt") or "")))
            bad = set() if call else _gate_blocked(c, [cid for cid, _ in out if cid])
        finally:
            c.close()
    except (sqlite3.Error, ValueError, TypeError, AttributeError):
        return []
    return [(cid, q) for cid, q in out if cid not in bad]


ORDER_PIC_RE = re.compile(r"^/opt/data/cache/(?!scratch/)")      # the photo Fix sent, before it is a job's ref
ORDER_FRESH_S = 6 * 3600


def last_order(session, t, db=None):
    """(epoch, text) of Fix's newest message with a Shopee link in this session, within ORDER_FRESH_S, else None."""
    said = (turn_state(session, db) or {}).get("said") or []
    return next(((ts, x) for ts, x in said if BASKET_RE.search(x) and t - ts < ORDER_FRESH_S), None)


def leading_question(session, call, url, t, db=None):
    """A question on Fix's own photo that names a kind of tool gets that kind back. matikaili-wrench-graphic 12-19, before
    the intake: "is it an impact wrench or a nail gun?" -> "impact wrench", IU told Fix his photo was not his listing, and
    the clip was made as the wrong product. nailgun-1 the same day: 3 such questions. -> block message or None."""
    if not call or not ORDER_PIC_RE.search(url or ""):
        return None
    q = next((q for _, q in vision_questions(session, call=call, db=db)), "")
    named = sorted({m.group(0).lower() for m in toolshape.TOOL_RE.finditer(q)})
    if not named or not (open_jobs(t) or last_order(session, t, db)):
        return None
    return (f"BLOCKED ({GATE_MARK}): the question names {' / '.join(named)} — vision answers with the name it is offered "
            "(matikaili-wrench-graphic 12-19: wrong product, wrong clip). Ask again on the same picture without any tool name: "
            f"\"{toolshape.SHAPE_Q}\" Brand / model text is its own question: `Read every word printed on the product itself`. "
            "The product's name comes from Fix's order and the listing title, never from vision")


def rereads(urls):
    """How many reads in `urls` re-read: the same image again, or a crop/zoom saved under cache/scratch/."""
    seen, n = set(), 0
    for u in urls:
        n += u in seen or "/cache/scratch/" in u
        seen.add(u)
    return n


def vision_gate(session, call=None, url="", t=None, db=None):
    """-> a block message for this vision_analyze, or None to let it run."""
    t = now() if t is None else t
    if (msg := leading_question(session, call, url, t, db)):
        return msg
    j = active_job(t, url)
    if not j:
        return None
    more = j.get("vision_more") or []
    asked = call_asked(call, db)       # parallel calls in one message do not count against each other
    v = job_vision(j, min(t, asked - 0.001) if asked else t, skip=call)
    hard = v["budget"] + VISION_HARD_EXTRA + VISION_MORE * len(more)
    unlock = (f"Only after Fix asks for another look: clipjob.py vision-more {j['job']} --fix \"<his words>\" "
              f"(+{VISION_MORE}).")
    if v["calls"] >= hard:
        return (f"BLOCKED (clip vision gate): job {j['job']} has used {v['calls']} vision reads (budget "
                f"{v['budget']}, hard stop {hard}). Decide from what you already have — pixels, OCR, the reads that "
                f"answered — and `clipjob.py note` what you decided. A fact you still cannot settle: ASK Fix in one "
                f"line (send_status.py) and end the turn. {unlock}")
    floor = _epoch(more[-1]["at"]) if more and more[-1].get("at") else 0   # a vision-more restarts the count
    urls, _ = session_reads(session, call, db, floor)
    n = rereads(urls)
    if url and (url in urls or "/cache/scratch/" in url) and n >= REREAD_FREE:
        return (f"BLOCKED (clip vision gate): {n} re-reads of the same picture or its crops since Fix's last "
                "message — another zoom will not settle it (wallshelf-304 2026-12-04: 14 reads, 1 h 53 min on one "
                "fold question; Fix: นานมาก). Send Fix ONE line asking the exact fact you need (e.g. "
                "'ของจริงพับลงใช่ไหมคะ') with send_status.py and end the turn; his reply resets this count. "
                + unlock)
    return None


def fix_texts(since, db=None):
    """Fix's own messages in state.db at/after `since` (never a gateway row: the turn gate's text, process results)."""
    db = db or HERMES_DB
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT content FROM messages WHERE role='user' AND timestamp>=?", (since,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return []
    return [t for t in (fix_text(r[0]) for r in rows) if not by_system(t)]


def fix_said(words, since, db=None):
    """True when `words` (whitespace ignored, ≥2 chars) is in a user message of state.db at/after `since`."""
    key = re.sub(r"\s+", "", words or "")
    if len(key) < 2:
        return False
    return any(key in re.sub(r"\s+", "", t) for t in fix_texts(since, db))


# A Shopee share carries the product title («ลองดู <title> ในราคา … ที่ Shopee <link>»): "Noise Cancelling", "ใช้แล้วทิ้ง",
# "5 ไมครอน" are the seller's words, never Fix's. A word gate reads what is left.
SHARE_RE = re.compile(r"ลองดู.*?ที่\s*Shopee", re.S | re.I)


def own_words(t):
    return re.sub(r"https?://\S+", " ", SHARE_RE.sub(" ", t or ""))


# Review 12-22 (atelier-rorona-3in1, 12-21 08:02): Fix sent the same product again with «ทำคลิป shopee gameplay + graphic»;
# IU cancelled the 🧑 with its shot already ingested, then Fix: «จะทำทั้งคู่ไม่ได้ทำแค่ gameplay». A second order is a second
# clip. A job with a paid shot is cancelled only on his own words.
CANCEL_SAID_RE = re.compile(
    r"เลิก|ไม่เอา|ไม่ต้องทำ|พอแค่นี้|พอแล้ว|หยุดทำ|จบงาน(?!\s*·)|"     # «จบงานดีกว่า» (uneed 11-18); not the 🏁 จบงาน · <job> tap
    r"เปลี่ยน\s*(?:เป็น|ไป)?\s*(?:ทำ)?\s*(?:โหมด|แบบ|คลิป)?\s*"
    r"(?:🎬|🧑|📦|✋|gameplay|presenter|footage|ฟุตเทจ|มือ|hands|product|โปรดักต์|ตัวละคร|คน|หน้า|สินค้า|ลิง[ก์ค์])", re.I)


def cancel_gate(j, db=None, t=None):
    """`cancel` on a job with a paid / ingested shot -> a refusal text unless Fix's words since it started call it off."""
    spent = spent_shots(j)
    if any(str(e.get("msg") or "").startswith("face refused by Flow") for e in j.get("events") or []):
        return None                                   # face-refused: cancel + a new job is the order (no question to Fix)
    if not spent:
        return None
    said = board_replies(_epoch(j["created"]) - 1, db=db, cut=4000)     # his messages + clarify taps (answer only)
    if said is None or any(CANCEL_SAID_RE.search(own_words(x)) for ts, x in said if t is None or ts <= t):
        return None                                   # unreadable db: fail open like every gate
    return (f"job {j['job']} has paid shot(s) {spent} and Fix never wrote ยกเลิก / เปลี่ยน / ไม่เอา for it. A new order for the "
            "same product in another mode is a SECOND clip, not a change: `intake` it as its own job (it queues behind this "
            f"one and starts when this one waits on Fix), or `clipjob.py twin {j['job']}` for 🎬 next to a 🧑 at intake. "
            "Go on with this job. If his words are unclear, ask ONE clarify «ทำคลิปใหม่เพิ่ม หรือเลิกอันเดิมคะ».")


# ---------------------------------------------------------------- 🎬 footage that cannot be had -> 🧑 without asking
# Fix 2026-12-18 ("1-6 ทำมาเลย"): official footage with 5 s clean or less, or that cannot be fetched, becomes a 🧑 board with no
# question first; the board tap is the one question. garmin-hrm200-1: 5 h 20 min on "YouTube is blocked, what now?", then
# 0.0 s clean, asked again, then presenter.
YT_LOG = os.environ.get("CLIP_YT_LOG", "/opt/data/clips/logs/yt-tries.jsonl")
FOOTAGE_MIN_S = 5.0          # = windows.py SHORT_S / askgate.SHORT_S


def yt_rows(j):
    """ytget's finished calls for this job."""
    start = _epoch(j["created"])
    out = []
    for r in read_jsonl(YT_LOG):
        try:
            if r.get("job") == j["job"] and dt.datetime.strptime(r["at"], "%Y-%m-%dT%H:%M:%S%z").timestamp() >= start - 60:
                out.append(r)
        except (KeyError, TypeError, ValueError):
            continue
    return out


def yt_state(j):
    """None = ytget never finished a fetch for this job, "blocked" = a fetch failed after its retries and none worked, else "ok"."""
    rows = [r for r in yt_rows(j) if r.get("kind") in ("get", "meta", "search")]
    if not rows:
        return None
    got = [r for r in rows if r.get("kind") == "get"]
    return "ok" if any(r.get("result") == "ok" for r in got or rows) else "blocked"


def clean_seconds(j):
    """What windows.py measured in the workdir -> (sum of the moving clean seconds, files read). Re-cut films count twice here."""
    total, files = 0.0, []
    for f in sorted(glob.glob(os.path.join(j["workdir"], "**", "*_windows.json"), recursive=True)):
        r = read_dict(f)
        if isinstance(r.get("moving_s"), (int, float)):
            total += r["moving_s"]; files.append(os.path.basename(f))
    return round(total, 1), files


def footage_wait_refusal(j, text):
    """`wait` on a 🎬 job about a download or the clean seconds: what to do instead, else None."""
    import askgate
    if j.get("mode") != "gameplay":
        return None
    k = askgate.footage_kind(text, asks=False)
    return askgate.verdict(k, {"job": j["job"], "yt": yt_state(j), "secs": (j.get("order") or {}).get("seconds"),
                               "twin": j.get("twin")}) if k else None


# «ใช้รูปนี้แหละ», «ใช้รูปนี้ได้เลย», a button "ใช้รูป Makita นี้"; never a question or a refusal of one
PICKED_RE = re.compile(r"(?<!ไม่)(?<!อย่า)(?<!ต้อง)ใช้\s*(?:รูป|ภาพ)[^\n]{0,20}?(?:นี้|เดิม)(?!\S{0,12}(?:ไหม|มั้ย|เปล่า))|(?:รูป|ภาพ)นี้แหละ")
UNPICK_RE = re.compile(r"(?:เปลี่ยน|ส่ง|หา)\s*(?:รูป|ภาพ)|(?:ไม่|อย่า|ไม่ต้อง)ใช้\s*(?:รูป|ภาพ)")


def job_words(j, since, rows=None):
    """[(epoch, text)] Fix wrote or tapped about THIS job after `since`: up to his next order (a Shopee link). Read without
    that end, nailgun-1 got «ใช้รูปนี้ได้เลย เครื่องเป่าลม», his answer on the job after it. `rows` = board_replies already read."""
    out = []
    for ts, txt in (board_replies(since, cut=4000, j=j) if rows is None else [r for r in rows if r[0] > since]) or []:
        if BASKET_RE.search(txt) and not txt.startswith("clarify: ") and not (
                link_key(j.get("link")) and link_key(j["link"]) in txt):              # its own order / its new link
            break
        out.append((ts, txt))
    return out


def link_key(url):
    """The part of a Shopee product link that names the product (short code, or …i.<shop>.<item>), else None."""
    m = re.search(r"https?://(s\.)?shopee\.[a-z.]+/([^\s?#]+)", url or "", re.I)
    if not m:
        return None
    path = m.group(2).rstrip("/.,;)»\"'")
    if not m.group(1) and not re.search(r"i\.\d+\.\d+|product/\d+/\d+", path):
        return None                                          # a shop / category page is not a basket link
    return path if not m.group(1) else path.split("/")[-1]


def fix_links(j):
    """[(epoch, url)] of every Shopee product link Fix sent since this job started."""
    import orderread
    return [(ts, u) for ts, txt in board_replies(job_start(j), cut=4000) or [] for u in orderread.LINK_RE.findall(txt)
            if link_key(u)]


def loose_link(j):
    """Fix's newest link since this job started that no job holds: a replacement for this job's basket link, or an order
    nobody took in. matikaili-wrench-graphic 12-19: «เปลี่ยนไปโพสสินค้านี้แทนเลย» + a new link, delivered with the old one; no
    command could change it. The only such link in 25 days of chat."""
    held = {link_key(u) for u in (j.get("link"), *(j.get("links_not_mine") or []))}
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        if f.endswith(".json") and f != "pacing.json":
            jj = read_dict(os.path.join(DIR, f))
            held |= {link_key(u) for u in (jj.get("link"), *(jj.get("old_links") or []))}
    return next(((ts, u) for ts, u in reversed(fix_links(j)) if link_key(u) not in held), None)


def link_problems(j):
    got = loose_link(j)
    if not got:
        return []
    ts, u = got
    return [f"Fix sent {u} at {iso(ts)[11:16]} and no job holds it (this one still has {j.get('link') or 'none'}). He wants this "
            f"clip on that product -> `clipjob.py link {j['job']} {u} --product \"<its title>\"`, then check the name in pills, "
            "caption and comment; it is another order -> `clipjob.py intake` it now; neither (he only showed it) -> "
            f"`clipjob.py link {j['job']} {u} --not-mine \"<his words>\"`"]


def set_link(j, url, product=None, not_mine=None):
    """Change the basket link to one Fix sent since the job started; the old one stays on record."""
    need_open(j)
    key = link_key(url)
    if not key:
        raise Refused(f"{url!r} is not a Shopee product link")
    if key not in {link_key(u) for _, u in fix_links(j)}:
        raise Refused(f"{url} is not in Fix's messages since this job started: the link is his to give, copy it from his message")
    if not_mine:
        j.setdefault("links_not_mine", []).append(url)
        log(j, f"link {url} is not for this clip: {not_mine.strip()[:120]}")
        return
    if key == link_key(j.get("link")):
        raise Refused(f"the job already has {url}")
    if j.get("link"):
        j.setdefault("old_links", []).append(j["link"])
    log(j, f"link {j.get('link') or '-'} -> {url}" + (f", product {j['product']!r} -> {product!r}" if product else ""))
    j["link"] = url
    if product:
        j["product"] = product


def picture_say(j):
    """Fix's latest word on the job's picture, typed or tapped: (True = use it / False = another one is coming, his words), or None."""
    p = j.get("photo") or {}
    since = _epoch(p["at"]) if p.get("verdict") == "none" and p.get("at") else _epoch(j["created"])
    for _, txt in reversed(job_words(j, since)):
        t = txt.removeprefix("clarify: ")
        if PICKED_RE.search(t):
            return True, t[:80]
        if UNPICK_RE.search(t):                              # another picture is coming: the older word is over
            return False, t[:80]
    return None


def picture_words(j):
    """Fix's own latest words that settle the job's picture ('ใช้รูปนี้แหละ'), typed or tapped, else None. Words older than `photo
    --none` settle nothing: there was no picture to use after them."""
    say = picture_say(j)
    return say[1] if say and say[0] else None


ORDER_PIC_LINE_RE = re.compile(r"@image:\s*(\S+)")          # how the gateway writes a picture into his message
PIC_TAIL_S = 120                                            # a bare picture this soon after the order belongs to it


def fix_rows(since, db=None):
    """[(epoch, text)] of Fix's own messages, oldest first, or None when state.db cannot be read."""
    db = db or HERMES_DB
    if not os.path.exists(db):
        return None
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT timestamp, content FROM messages WHERE role='user' AND timestamp>=? ORDER BY timestamp, id",
                             (since,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return None
    return [(ts, t) for ts, raw in rows if (t := fix_text(raw)) and not by_system(t)]


def message_with(path, db=None):
    """Fix's newest message that carries this picture file, or ""."""
    name = os.path.basename(path)
    return next((t for _, t in reversed(fix_rows(now() - 2 * 86400, db) or []) if name in t), "")


def order_pictures(link=None, path=None, db=None, since=None):
    """The pictures Fix sent WITH one order: the files named in his own message (by its Shopee link, else by a file it names), plus bare
    picture messages right after it, up to his next order. None = no such message. By message, never by time: orders come a minute
    apart, and on 12-30 a ±90 s sweep made the tumbler's picture img1.jpg of the Nintendo order (Fix was asked for that box for an hour)."""
    key, name = link_key(link), os.path.basename(path or "")
    rows = fix_rows(now() - 2 * 86400 if since is None else since, db) if key or name else None
    at = [i for i, (_, t) in enumerate(rows) if (key in t if key else name in t)] if rows else []
    if not at:
        return None
    first = at[-1]
    out = ORDER_PIC_LINE_RE.findall(rows[first][1])
    for ts, t in rows[first + 1:]:
        if ts - rows[first][0] > PIC_TAIL_S or BASKET_RE.search(t) or ORDER_PIC_LINE_RE.sub("", t).strip():
            break
        out += ORDER_PIC_LINE_RE.findall(t)
    return list(dict.fromkeys(out))


def his_pictures(j, db=None):
    """Every picture Fix attached to this job's order, or sent for it later before a shot was made (then a picture is Flow's refusal card)."""
    p = j.get("photo") or {}
    none_at = _epoch(p["at"]) if p.get("verdict") == "none" and p.get("at") else 0           # `photo --none` stands until he sends a new one
    out = [] if none_at else order_pictures(j.get("link"), db=db, since=job_start(j) - 86400) or []
    if not j.get("shots"):
        out += [x for _, t in job_words(j, none_at or _epoch(j["created"])) for x in ORDER_PIC_LINE_RE.findall(t)]
    return list(dict.fromkeys(out))


def picture_settled(j, db=None):
    """He attached a picture that can still be opened, and has not said since that another one is coming. The originals go after
    about a day: with no copy in the workdir either, asking him to send it again is the only way on."""
    say = picture_say(j)
    his = his_pictures(j, db)
    return bool(his) and not (say and not say[0]) and (bool(order_images(j)) or any(os.path.exists(x) for x in his))


def picture_wait_refusal(j, text):
    import askgate
    claim = askgate.claims_other(text)
    if not claim and (j.get("mode") not in (*FLOW_MODES, None) or not askgate.doubts_picture(text, [])):
        return None
    if claim and picture_settled(j):
        return askgate.verdict("hispic", {"job": j["job"]})
    if j.get("mode") not in (*FLOW_MODES, None):
        return None
    said = picture_words(j)
    if not said and (j.get("shots") or not askgate.wants_another(text) or not picture_settled(j)):
        return None
    return askgate.verdict("picture", {"job": j["job"], "picked": said, "attached": True})


def to_presenter(j, why, unique=None, fix=None):
    """A 🎬 job with no usable footage goes back to intake as 🧑 (same slug, link, photo): board next, nothing spent."""
    need_open(j)
    if j.get("mode") != "gameplay":
        raise Refused(f"job {j['job']} is {j.get('mode')}, not 🎬")
    if j.get("twin"):
        raise Refused(f"{j['job']} is the 🎬 twin of 🧑 {j['twin']}: that presenter clip is already his, a second one is not. "
                      f"`clipjob.py cancel {j['job']} --reason \"<ไทยสั้นๆ: ฟุตเทจทางการคลีนรวม N วิ / โหลดไม่ได้>\"`, one line to Fix "
                      f"why there is no 🎬 clip, then go on with {j['twin']}")
    s, files = clean_seconds(j)
    said = bool(fix) and fix_said(fix, _epoch(j["created"]))
    if fix and not said:
        raise Refused(f"--fix {fix!r}: not found in Fix's messages since this job started")
    if not said:
        if not files and yt_state(j) != "blocked":
            raise Refused("nothing shows the footage is out: no windows.py table in the workdir and no source that ytget.py gave up on. "
                          "Fetch the official sources with gameplay-clips/scripts/ytget.py (it retries), run windows.py on each, then decide")
        clean = s if unique is None else float(unique)
        if files and clean > FOOTAGE_MIN_S:
            raise Refused(f"{clean} s clean in {', '.join(files)}: over {FOOTAGE_MIN_S:.0f} s = build the clip at that length (Fix "
                          "2026-12-18). The same film counted twice? give the unique seconds: --unique N")
        if unique is not None and not 0 <= clean <= s:
            raise Refused(f"--unique {unique}: the tables hold {s} s in all")
    j.update(mode="presenter", stage="intake", board=None, switched={"at": iso(), "from": "gameplay", "why": why.strip()[:200],
                                                                     "clean_s": s if files else None})
    j["order"] = {**(j.get("order") or {}), "mode": "presenter"}
    log(j, f"🎬 -> 🧑: {why.strip()[:200]}")
    return j["switched"]


# «เปลี่ยนเป็นคลิปมือ» / «มือ» on the board question
MODE_SAID = (("hands", re.compile(r"✋|(?<!ถือใน)(?:คลิป|แบบ|เป็น|เอา|โหมด|^)\s*มือ(?!ถือ|ซ้าย|ขวา)|เห็นแต่มือ|ไม่(?:เห็น|เอา)หน้า|\bhands?\b", re.I)),
             ("product", re.compile(r"📦|graphic\s*ล้วน|(?:คลิป|แบบ|เป็น|เอา|โหมด)\s*(?:graphic|กราฟิก|product|โปรดัก)|ไม่มีคน", re.I)),
             ("presenter", re.compile(r"🧑|presenter|พรีเซ|(?:คลิป|แบบ|เป็น|เอา|โหมด)\s*(?:คน|ตัวละคร)", re.I)))
SWITCH_RE = re.compile(r"เปลี่ยน|แทน|ขอเป็น|เอาเป็น|เอาแบบ", re.I)


def mode_said(text, now_mode):
    """The other Flow mode his answer to a board asks for, or None. Not a go for this board that happens to name a mode."""
    t = (text or "").removeprefix("clarify: ").strip()
    if not SWITCH_RE.search(t) and (len(t) > 25 or BOARD_GO_RE.search(t)):
        return None
    return next((m for m, rx in MODE_SAID if m != now_mode and rx.search(t)), None)


def remode_hint(j, text, mode):
    to = mode_said(text, mode)
    return (f". He wants another kind of clip: `clipjob.py remode {j['job']} {to} --fix \"<his words>\"` (same job, photo and size stay), then ITS board"
            if to else "")


def remode(j, mode, fix):
    """The same order as another kind of clip: back to intake in place, so his next tap on the board is the one approval. nextool-gemini-s30e
    2026-12-26: «เปลี่ยนเป็นคลิปมือ» a minute after the 🧑 board cost a new slug, a second photo and size, two more approvals, and the old job stayed
    open, `packed`, in front of three orders."""
    need_open(j)
    was = j.get("mode")
    if mode == was and not j.get("shots"):                 # with shots: a record `board --mode` flipped before 12-26 (3), its prompts are the other kind
        raise Refused(f"job {j['job']} is {mode} already")
    if mode not in FLOW_MODES:
        raise Refused(f"remode goes to {' / '.join(FLOW_MODES)}; a 🎬 clip needs its footage first: `intake` it as its own job")
    if was == "gameplay" and j.get("twin"):
        raise Refused(f"{j['job']} is the 🎬 twin of {j['twin']}: `remode {j['twin']} {mode}` when he means that clip, `cancel {j['job']}` when there is no footage")
    if spent_shots(j) or any(s.get("attempts") for s in j.get("shots") or []):
        raise Refused(f"job {j['job']} has a shot that is rendered or sent to Flow: the other kind is a second clip. `intake` it as its own job; "
                      f"`cancel {j['job']}` only when he calls this one off")
    said = board_replies(_epoch(j["created"]) - 1, cut=4000)
    key = re.sub(r"\s+", "", fix or "")
    if said is not None and (len(key) < 2 or not any(key in re.sub(r"\s+", "", x.removeprefix("clarify: ")) for _, x in said)):
        raise Refused(f"--fix {fix!r}: not found in Fix's messages since this job started. The kind of clip is his choice")
    new = intake_job(j["job"], j.get("product"), j.get("link") or "", mode, j.get("workdir"))
    new.update({k: j[k] for k in ("created", "started", "events", *INTAKE_KEEPS) if j.get(k) is not None})
    new["order"] = {**(j.get("order") or {}), "mode": mode}
    new["switched"] = {"at": iso(), "from": was, "to": mode, "why": fix.strip()[:200]}
    aside = os.path.join(j["workdir"], f"before-{mode}")          # the old board and prompts: `pack` must not find them
    for f in sorted(os.listdir(j["workdir"])) if os.path.isdir(j["workdir"]) else []:
        if re.fullmatch(r"board\.txt|shots\.json|shot\d+\.txt|vo_plan\.json|plan\.json", f):
            os.makedirs(aside, exist_ok=True)
            os.replace(os.path.join(j["workdir"], f), os.path.join(aside, f))
    log(new, f"{MODE_TH.get(was, was)} -> {MODE_TH[mode]}: Fix {fix.strip()[:120]!r}")
    return new


# "ขนาดสินค้าเปลี่ยนในช็อต ×2.46: รับได้ หรือให้ regen" — never a question what the real size is
SIZE_DOUBT_RE = re.compile(r"ขนาด[^\n]{0,30}(?:เปลี่ยน|ไม่คงที่|ไม่เท่า|โตขึ้น|เล็กลง|ใหญ่ขึ้น|เกินจริง)|(?:ใหญ่|เล็ก)กว่า(?:ของ)?จริง")
OTHER_DEFECT_RE = re.compile(r"เพี้ยน|หาย|ผิด|ไม่ตรง|หลุด|งอก|กลายเป็น|เปลี่ยนรูป|บัง")


def size_refusal(j, text):
    """Asking Fix about the scale warning on a file he rendered, watched and sent himself: what to do instead, else None.
    markura-blower 12-19: ×2.46 was two boxes that held part of the product; he was asked after the upscale, 66 min went by."""
    shots = j.get("shots") or []
    if not shots or any(s["state"] != "approved" or not fix_reviewed(j, s["k"]) for s in shots):
        return None
    if not SIZE_DOUBT_RE.search(text) or OTHER_DEFECT_RE.search(text):
        return None
    return ("the size warning on his own 📝 file is a note, not a question: he watched the clip before sending it, and the number "
            "can be a box that held only part of the product. Look at the frames yourself, go on with the post, and put one "
            "line on deliver --notes when the size really moves")


def vision_more(j, words, t=None, db=None):
    """Fix asked for another look: +VISION_MORE reads and a fresh re-read count. Refused unless his words are in
    one of his messages since the job started (the agent cannot unlock itself)."""
    need_open(j)
    if not fix_said(words, job_start(j), db):
        raise Refused("vision-more needs Fix's own words: --fix \"<a phrase from his message>\" was not found in his "
                      "messages since this job started. Without his ask, decide from what you have or ask him")
    j.setdefault("vision_more", []).append({"at": iso(t), "fix": words.strip()[:200]})
    log(j, f"vision-more +{VISION_MORE} (Fix: {words.strip()[:60]!r})")
    return {"job": j["job"], "extra_reads": VISION_MORE * len(j["vision_more"])}


# ---------------------------------------------------------------- Flow credit balance (one file, not a grep hunt)
# Every 🧑 board of 12-04 grepped job JSONs / clip-log / board.txt for the last balance (3-15 greps a job) and still
# quoted 144 read 26 พ.ย. with the 29 พ.ย. reset long past.
CREDITS_FILE = os.environ.get("CLIPJOB_CREDITS", "/opt/data/clips/flow-credits.json")
TH_MON = ("ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.")


def _th_date(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {TH_MON[d.month - 1]}"


def credits_load():
    try:
        with open(CREDITS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


# Fix 2026-12-18: the main account is Google AI Pro, +1000 credits on the 6th of each month ~21:15 (Flow's menu, live
# 12-18: `721 Google Flow credits` / `Resets Jan 6 at 9:16 PM`; a live read's date and time win over the plan), and Flow
# gives 50 free credits a day that go first: 12-14 16:22 -> 12-18 10:17 the menu fell 761 -> 721 = 40 while 🤖 billed
# 194; per day only what passes 50 counts = 38 with days starting 07:00 Bangkok (UTC midnight), 46 at 00:00. The same
# window shows 📝 files mostly come from his free accounts (counting them = 270), so an unanswered 📝 job is NOT counted. 🤖 = always the
# main account; 📝 = Fix says main / free with the delivery buttons (free = not counted, unanswered = counted as main).
# The budget spreads what is left over the days to the reset, and every 🤖 delivery re-reads the balance live.
BKK = dt.timezone(dt.timedelta(hours=7))
# Fix 2026-12-18 (later): the 6th puts the pool BACK to 1000 (set, not add); the daily 50 arrive ~21:00-22:00, so the
# credit day starts with the monthly reset's 21:16 (the 12-14..12-18 drop fits 21:xx and 07:00 alike: 52 vs 54).
CREDIT_PLAN = {"reset_day": 6, "reset_time": "21:16", "refill": 1000, "refill_mode": "set", "daily_free": 50,
               "day_start": "21:16"}
ACCOUNT_BTN = {"main": "💳 บัญชีหลัก", "free": "🆓 บัญชีฟรี"}
ACCOUNT_RE = re.compile(r"^(💳 บัญชีหลัก|🆓 บัญชีฟรี) · ([a-z0-9][a-z0-9-]{0,40})$")
FLOW_CREDITS_PY = os.environ.get("CLIPJOB_FLOW_CREDITS", "/opt/data/skills/flow-driver/scripts/flow_credits.py")


def credits_plan(c=None):
    c = c if c is not None else (credits_load() or {})
    plan = {**CREDIT_PLAN, **(c.get("plan") or {})}
    if c.get("reset"):
        plan["reset_day"] = int(c["reset"][8:10])
    return plan


def _reset_at(year, month, plan):
    import calendar
    h, m = map(int, plan["reset_time"].split(":"))
    day = min(int(plan["reset_day"]), calendar.monthrange(year, month)[1])
    return dt.datetime(year, month, day, h, m, tzinfo=BKK).timestamp()


def resets_between(a, b, plan):
    """Reset instants r with a < r <= b."""
    d = dt.datetime.fromtimestamp(a, BKK)
    y, mo, out = d.year, d.month, []
    while (r := _reset_at(y, mo, plan)) <= b:
        if r > a:
            out.append(r)
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return out


def next_reset(t, plan):
    d = dt.datetime.fromtimestamp(t, BKK)
    y, mo = d.year, d.month
    while (r := _reset_at(y, mo, plan)) <= t:
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return r


def attempt_account(j, at):
    """main / free / unknown. A 🤖 render is the main account; a 📝 file is what Fix tapped (none yet = unknown, not
    counted)."""
    if at.get("via") == "auto" or j.get("production") == "auto":
        return "main"
    return j.get("account") or "unknown"


def credit_rows(t_from, t_to=None):
    """Every billed attempt submitted in [t_from, t_to): 🤖 submits and 📝 ingests; a refunded Failed card is not."""
    rows = []
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".json") or f == "pacing.json":
            continue
        try:
            with open(os.path.join(DIR, f), encoding="utf-8") as fh:
                jj = json.load(fh)
            for sh in all_shots(jj):
                for at in sh.get("attempts") or []:
                    if not at.get("submitted_at") or (at.get("failed") and not at.get("credits_spent")):
                        continue
                    e = _epoch(at["submitted_at"])
                    if e >= t_from and (t_to is None or e < t_to):
                        rows.append({"t": e, "credits": int(at.get("credits") or 0), "job": jj.get("job"),
                                     "account": attempt_account(jj, at)})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return rows


def _main_spend(rows):
    return sum(r["credits"] for r in rows if r["account"] == "main")


def day_start(t, plan):
    """Start of the credit day holding t (the daily free credits and the budget both count by it)."""
    h, m = map(int, plan["day_start"].split(":"))
    d = dt.datetime.fromtimestamp(t, BKK)
    s = d.replace(hour=h, minute=m, second=0, microsecond=0)
    return (s if s.timestamp() <= t else s - dt.timedelta(days=1)).timestamp()


def pool_used(rows, a, b, plan):
    """What the main account's pool lost to the rows billed in [a, b): per credit day only the spend past the daily free
    allowance; spend of the same day before `a` used its share of the allowance first."""
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r["account"] == "main" and r["t"] < b:
            by[day_start(r["t"], plan)][r["t"] >= a] += r["credits"]
    free = plan["daily_free"]
    return sum(max(0, pre + inw - free) - max(0, pre - free) for pre, inw in by.values())


def _read_floor(c):
    """A reading of another day counts from that day's start; one saved the same day already holds the jobs before
    it (2026-12-14: 761 read at 15:28 was shown as 691, the morning's 70 subtracted twice)."""
    floor = dt.datetime.combine(dt.date.fromisoformat(c["read"]), dt.time()).timestamp()
    if c.get("at") and c["at"][:10] == c["read"]:
        floor = max(floor, _epoch(c["at"]))
    return floor


def credits_spent_since(read, t=None, at=None):
    """Main-account credits billed after a reading (free-account and unanswered 📝 jobs left out)."""
    return _main_spend(credit_rows(_read_floor({"read": read, "at": at}), t))


def credits_estimate(c=None, t=None):
    """The main account's pool now: the last reading - what passed the daily free credits since, + the refill at every
    reset in between."""
    c = c if c is not None else credits_load()
    if not c or c.get("balance") is None:
        return None
    t = now() if t is None else t
    plan = credits_plan(c)
    floor = _read_floor(c)
    rows = credit_rows(day_start(floor, plan), t)
    bal, cur, refills = c["balance"], floor, []
    for r in resets_between(floor, t, plan):
        bal = max(0, bal - pool_used(rows, cur, r, plan))
        bal = bal + plan["refill"] if plan["refill_mode"] == "add" else plan["refill"]
        cur = r
        refills.append(dt.datetime.fromtimestamp(r, BKK).date().isoformat())
    after = [r for r in rows if r["t"] >= floor]
    unknown = [r for r in after if r["account"] == "unknown"]
    return {"balance": max(0, bal - pool_used(rows, cur, t, plan)), "pool_spent": pool_used(rows, floor, t, plan),
            "spent": _main_spend(after), "refills": refills, "unknown": sorted({r["job"] for r in unknown}),
            "unknown_credits": sum(r["credits"] for r in unknown)}


def credits_budget(c=None, t=None):
    """Today's share (Fix's formula): the pool at the start of the credit day / the credit days that start before the
    reset + the daily free credits. -> None with no reading."""
    c = c if c is not None else credits_load()
    t = now() if t is None else t
    est = credits_estimate(c, t)
    if not est:
        return None
    plan = credits_plan(c)
    nr = next_reset(t, plan)
    day0 = day_start(t, plan)
    start = max([day0, *resets_between(day0, t, plan)])
    rows = credit_rows(day0, t)
    today = _main_spend([r for r in rows if r["t"] >= start])
    days = max(1, math.ceil((nr - day0) / 86400))        # credit days that start before the reset
    share = (est["balance"] + pool_used(rows, start, t, plan)) // days
    per_day = share + plan["daily_free"]
    return {**est, "next_reset": dt.datetime.fromtimestamp(nr, BKK).isoformat(timespec="minutes"), "days": days,
            "share": share, "per_day": per_day, "today": today, "left_today": per_day - today,
            "daily_free": plan["daily_free"], "day_start": plan["day_start"]}


def budget_text(b):
    """One line: what a day may use and where today stands."""
    nr = dt.datetime.fromisoformat(b["next_reset"])
    over = b["left_today"] < 0
    return (f"💳 ใช้ได้วันละ ≈{b['per_day']} (ฟรี {b['daily_free']} + บัญชีหลัก {b['share']}) ถึงรีเซ็ต "
            f"{_th_date(nr.date().isoformat())} {nr:%H:%M} (อีก {b['days']} วัน) · รอบนี้ (ตั้งแต่ {b['day_start']}) "
            f"ใช้ {b['today']} → "
            + (f"⚠️ เกินแล้ว {-b['left_today']}" if over else f"เหลือ {b['left_today']}")
            + (f" · 📝 ยังไม่ระบุบัญชี {len(b['unknown'])} งาน ≈{b['unknown_credits']} (ยังไม่นับ)" if b["unknown"] else ""))


def credit_head(left):
    """The one number he reads first: left today, used up, or over."""
    return (f"💳 วันนี้ใช้ได้อีก ≈{left} เครดิต" if left > 0 else "💳 วันนี้ใช้ครบแล้ว เหลือ 0 เครดิต" if left == 0
            else f"⚠️ วันนี้ใช้เกินไปแล้ว ≈{-left} เครดิต")


def credit_day_end(b, t):
    """'21:16 วันนี้' / '21:16 พรุ่งนี้': when the credit day (or the month) turns."""
    end = dt.datetime.fromtimestamp(min(day_start(t, credits_plan(credits_load())) + 86400, _epoch(b["next_reset"])), BKK)
    return f"{end:%H:%M} " + ("วันนี้" if end.date() == dt.datetime.fromtimestamp(t, BKK).date() else "พรุ่งนี้")


def credit_question_line(iu_costs, t=None):
    """Fix 2026-12-18, on the board question: "อยากให้แสดง credit ที่ยังเหลือ หรือที่เกินมาแล้วในจังหวะนี้ให้ด้วย". iu_costs =
    [(model name, credits)] of the 🤖 buttons: 🤖 always spends the main account, 📝 may be a free one, so only 🤖 gets
    the "would go over" half. -> (line, goes over?) ; ("", False) with no reading. Never raises. It goes into the
    question, never into a choice (model_of / driver_of / askgate read the choices)."""
    try:
        t = now() if t is None else t
        b = credits_budget(t=t)
        if not b:
            return "", False
        left = b["left_today"]
        over = [(n, c - left) for n, c in iu_costs if c > left]
        line = credit_head(left)
        if over and left >= 0:
            line += " · ให้ไอยูกดจะเกินงบวันนี้: " + ", ".join(f"{n} ≈{x}" for n, x in over)
        return line + (f" · งบใหม่ {credit_day_end(b, t)}" if over else ""), bool(over)
    except Exception:
        return "", False


def credit_left_text(t=None):
    """Fix 2026-12-18: "อยากให้ส่งข้อความแยกจากอันเดิมบอกสรุปให้เลยว่าวันนี้ … ยังเหลือ credit ให้ใช้อีกเท่าไร เพื่อให้ผมอ่านง่ายๆ" — the one
    number first, after every delivery. "" with no reading; never raises (a credit line never blocks a delivery)."""
    try:
        t = now() if t is None else t
        b = credits_budget(t=t)
        if not b:
            return ""
        return (f"{credit_head(b['left_today'])}\nใช้ไป {b['today']} จาก {b['per_day']} · เริ่มนับใหม่ {credit_day_end(b, t)}"
                + (f"\n📝 ยังไม่ได้หัก ≈{b['unknown_credits']} ของงานที่ยังไม่บอกบัญชี" if b["unknown"] else ""))
    except Exception:
        return ""


def credits_set(balance, read=None, reset=None, src="", t=None):
    if balance is None or balance < 0:
        raise Refused("--set takes the balance Flow shows (0 or more)")
    for d in (read, reset):
        if d:
            try:
                dt.date.fromisoformat(d)
            except ValueError:
                raise Refused(f"dates are YYYY-MM-DD ({d!r})")
    if not src.strip():
        raise Refused("--src says where the number came from: 'live read' (Flow panel) or 'Fix' (his message)")
    old = credits_load() or {}
    t = now() if t is None else t
    est = credits_estimate(old, t) if old.get("balance") is not None else None
    cur = {"balance": balance, "read": read or dt.date.fromtimestamp(t).isoformat(),
           "reset": reset if reset is not None else old.get("reset"), "src": src.strip(), "at": iso(t)}
    if est:                       # Fix 2026-12-18 "กลัวแต้ม credit คาดเคลื่อน": what the books said vs what Flow shows
        cur["drift"] = balance - est["balance"]
    if old.get("plan"):
        cur["plan"] = old["plan"]
    hist = (old.get("history") or []) + ([{k: old[k] for k in ("balance", "read", "reset", "src", "at", "drift")
                                           if k in old}] if old.get("balance") is not None else [])
    cur["history"] = hist[-20:]
    os.makedirs(os.path.dirname(CREDITS_FILE) or ".", exist_ok=True)
    tmp = CREDITS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CREDITS_FILE)
    return cur


def refill_word(plan):
    return f"+{plan['refill']}" if plan["refill_mode"] == "add" else f"เป็น {plan['refill']}"


def credits_line(c=None, t=None):
    """The board's 💳 line, verbatim: the estimate, the last reading, then today's budget."""
    c = c if c is not None else credits_load()
    if not c or c.get("balance") is None:
        return ("เครดิตที่เหลือจากบัญชี Flow: ยังไม่มีตัวเลข (อ่านสดตอนเปิด Flow ครั้งถัดไป)")
    b = credits_budget(c, t)
    return (f"เครดิตที่เหลือจากบัญชี Flow: ≈{b['balance']} (อ่าน {c['balance']} เมื่อ {_th_date(c['read'])}"
            + (f" · หลังอ่านหักไป ≈{b['pool_spent']}" if b["pool_spent"] else "")
            + "".join(f" · รีเซ็ต {_th_date(r)} {refill_word(credits_plan(c))} ยังไม่ได้อ่านสด" for r in b["refills"])
            + ")\n" + budget_text(b))


def credits_plan_set(pairs):
    """`credits --plan refill_mode=set daily_free=0 ...`: kept in the credits file, survives every --set."""
    c = credits_load()
    if not c:
        raise Refused("no reading yet: credits --set N --src ... first")
    plan = dict(c.get("plan") or {})
    for kv in pairs:
        k, _, v = kv.partition("=")
        if k not in CREDIT_PLAN or not v:
            raise Refused(f"--plan takes KEY=VALUE with KEY in {', '.join(CREDIT_PLAN)}")
        if k == "refill_mode" and v not in ("add", "set"):
            raise Refused("refill_mode is add (the refill lands on top of what is left) or set (back to the refill)")
        if k in ("reset_time", "day_start") and not re.fullmatch(r"\d{1,2}:\d{2}", v):
            raise Refused(f"{k} is HH:MM")
        plan[k] = v if k in ("refill_mode", "reset_time", "day_start") else int(v)
    c["plan"] = plan
    tmp = CREDITS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CREDITS_FILE)
    return credits_plan(c)


OVER_TOLD_KEY = "over_told"


def over_budget_note(j, k, t=None):
    """Before a 🤖 render that passes today's budget: one line to Fix, never a stop (he tapped it). "" when it fits, when the
    board question of this credit day already said so, or with no reading. A re-render is a new spend: told again."""
    try:
        t = now() if t is None else t
        b = credits_budget(t=t)
        if not b:
            return ""
        s = shot(j, k)
        need = est_credits(s)
        over = need - b["left_today"]
        # the attempt `reserve` just opened is not submitted yet, so it never counts itself
        tries = sum(1 for at in s["attempts"] if at.get("submitted_at"))
        key = f"{int(day_start(t, credits_plan(credits_load())))}"
        if over <= 0 or (not tries and j.get(OVER_TOLD_KEY) == key):
            return ""
        j[OVER_TOLD_KEY] = key
        return (f"⚠️ {j['job']} ช็อต {k}{' (gen ใหม่)' if tries else ''} ใช้ ≈{need} เครดิต → วันนี้จะเกินงบ ≈{over}\n"
                f"ทำต่อตามที่กดไว้ ไม่หยุดรอ · งบใหม่ {credit_day_end(b, t)}")
    except Exception:
        return ""


PROJECT_DAYS = 7


def credits_projection(c=None, t=None):
    """Where the pool lands at the next reset if the coming days spend like the last ones. Averages the finished credit days
    that have data (7 at most, 3 at least: fewer says nothing). -> {days, per_day, at_reset | empty_on} or None."""
    c = c if c is not None else credits_load()
    t = now() if t is None else t
    b = credits_budget(c, t)
    if not b:
        return None
    plan = credits_plan(c)
    day0 = day_start(t, plan)
    rows = [r for r in credit_rows(day0 - PROJECT_DAYS * 86400, day0) if r["account"] == "main"]
    if not rows:
        return None
    n = min(PROJECT_DAYS, round((day0 - day_start(min(r["t"] for r in rows), plan)) / 86400))
    if n < 3:
        return None
    a = day0 - n * 86400
    drain = pool_used(rows, a, day0, plan) / n
    res = {"days": n, "per_day": round(_main_spend(rows) / n)}
    left = b["balance"] - drain * b["days"]
    if left >= 0:
        return {**res, "at_reset": round(left)}
    return {**res, "empty_on": dt.datetime.fromtimestamp(t + b["balance"] / drain * 86400, BKK).date().isoformat()}


def unnamed_accounts(t=None):
    """Delivered 📝 jobs since the last reading whose account Fix has not named (older ones sit inside the reading)."""
    est = credits_estimate(t=t)
    out = []
    for name in (est or {}).get("unknown") or []:
        try:
            j = load(name)
        except (Refused, OSError, ValueError):
            continue
        if needs_account(j) and j["status"] != "open":
            out.append(name)
    return out


REMIND_MAX = 6              # a phone shows about six button rows


def account_reminder(t=None):
    """(text, keyboard) asking for the missing accounts in one message, or None. Only while nothing else may have buttons
    up (an open job, a 🏁 still pending): a reply keyboard replaces the one on his screen."""
    names = unnamed_accounts(t)
    if not names or open_jobs(t) or due_closes(now() + CLOSE_S + CLOSE_GRACE_S):
        return None
    est = credits_estimate(t=t)
    show = names[:REMIND_MAX]
    return (f"📝 {len(names)} งานนี้ gen จากบัญชีไหนคะ? (≈{est['unknown_credits']} เครดิต ยังไม่ได้นับ)\n"
            + "\n".join(f"• {n}" for n in show)
            + "\nกดทีละงาน · ไม่กดก็ได้ = ไม่นับ",
            {"keyboard": [account_row(n) for n in show], "one_time_keyboard": False, "resize_keyboard": True})


def daily_credit_text(t=None):
    """The cron message right after the credit day turns (21:20): the day that ended against its share, the new day's
    share, how old the last live read is. '' = no reading."""
    c = credits_load()
    t = now() if t is None else t
    b = credits_budget(c, t)
    if not b:
        return ""
    y = credits_budget(c, day_start(t, credits_plan(c)) - 1)
    lines = [f"💳 เครดิต Flow บัญชีหลัก ≈{b['balance']} (วันเครดิตนับ {b['day_start']} ถึง {b['day_start']})", budget_text(b)]
    if y:
        lines.append(f"รอบที่แล้วใช้ {y['today']} จากงบ {y['per_day']} → "
                     + (f"เกิน {-y['left_today']}" if y["left_today"] < 0 else f"เหลือ {y['left_today']}"))
    p = credits_projection(c, t)
    if p:
        lines.append(f"📈 เฉลี่ย {p['days']} วันล่าสุดใช้วันละ ≈{p['per_day']} → "
                     + (f"ถึงวันรีเซ็ตน่าจะเหลือ ≈{p['at_reset']}" if "at_reset" in p else
                        f"⚠️ ถ้าใช้เท่านี้จะหมดราว {_th_date(p['empty_on'])} ก่อนรีเซ็ต"))
    age = (dt.datetime.fromtimestamp(t, BKK).date() - dt.date.fromisoformat(c["read"])).days
    if age >= 3:
        lines.append(f"อ่านสดล่าสุด {_th_date(c['read'])} ({age} วันก่อน) — ตัวเลขเป็นยอดประมาณ")
    return "\n".join(lines)


def needs_account(j):
    """A 📝 job whose files Fix generated (billed attempts not rendered by 🤖) and that has no account answer yet."""
    return not j.get("account") and any(at.get("submitted_at") and attempt_account(j, at) == "unknown"
                                        for sh in all_shots(j) for at in sh.get("attempts") or [])


def account_row(job):
    return [{"text": f"{ACCOUNT_BTN['main']} · {job}"}, {"text": f"{ACCOUNT_BTN['free']} · {job}"}]


def parse_account_text(text):
    m = ACCOUNT_RE.match((text or "").strip())
    return (m.group(2), "main" if m.group(1) == ACCOUNT_BTN["main"] else "free") if m else None


def set_account(j, account, t=None):
    """Fix's answer for a 📝 job, any time after delivery (a closed job too): free = its credits leave the books."""
    if account not in ACCOUNT_BTN:
        raise Refused("account is main or free")
    j["account"] = account
    j["account_at"] = iso(t)
    j.pop("account_told", None)
    log(j, f"account {account} (Fix)")
    return account


def tap_keyboard(j):
    """What stays on his screen after a 💳 / 🆓 tap: a line with no keyboard would take another job's buttons away."""
    if j["status"] == "delivered" and (j.get("close") or {}).get("state") == "pending":
        return close_keyboard(j["job"])
    other = [x for x in due_closes(now() + CLOSE_S + CLOSE_GRACE_S) if x != j["job"]]
    if other:
        return close_keyboard(other[-1], needs_account(load(other[-1])))
    for jj in open_jobs():
        kb = open_keyboard(jj) if jj.get("shots") else None
        if kb:
            return kb
    return (account_reminder() or (None, None))[1]


def account_tap(job, account, via):
    """Store his 💳 / 🆓 tap and answer it in one line. -> {job, account, told}. Saved before the line goes out, so a
    failed send never loses the tap; `told` false = the next caller (IU's `decide`) sends the line."""
    j = load(job)
    if j.get("account") != account or via == "tap":
        set_account(j, account)
        j["events"][-1]["msg"] += f" via {via}"
        save(j)
    left = credit_left_text()
    told = notify(f"รับทราบค่ะ {job} = {ACCOUNT_BTN[account]}" + (" (ไม่นับเครดิต)" if account == "free" else "")
                  + (f"\n{left}" if left else ""), tap_keyboard(j))
    if told:
        j = load(job)                            # the 🏁 timer may have saved while the line went out
        j["account_told"] = True
        save(j)
    return {"job": job, "account": account, "told": bool(told)}


TAP_LOOK_S = 24 * 3600


def account_sweep(db=None, t=None):
    """Taps no code handled: one sent while a turn runs goes straight into that turn and never passes the gateway hook
    (dahua-lm24-b221ys 12-18 22:29: the turn ended without `decide`, he tapped again 2 h 25 min later). Reads them back
    from state.db; the newest tap per job counts, and only when the job has no later answer. -> [account_tap results]."""
    t = now() if t is None else t
    db = db or HERMES_DB
    if not os.path.exists(db):
        return []
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT timestamp, content FROM messages WHERE role='user' AND timestamp > ? "
                             "AND content LIKE '%บัญชี% · %' ORDER BY timestamp", (t - TAP_LOOK_S,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return []
    last = {}
    for ts, txt in rows:
        got = parse_account_text(fix_text(txt))
        if got:
            last[got[0]] = (ts, got[1])
    done = []
    for job, (ts, acc) in last.items():
        try:
            j = load(job)
        except (Refused, OSError, ValueError):
            continue
        if j.get("account_at") and (_epoch(j["account_at"]) >= ts or (j.get("account") == acc and j.get("account_told"))):
            continue
        done.append(account_tap(job, acc, "sweep"))
    return done


def live_credit_read(timeout=120):
    """flow_credits.py on a Chrome still up at a 🤖 delivery (no reading since the job's last render) -> {balance, reset,
    text} or {error}.
    Never raises: a failed read leaves the books as they are and says so."""
    if os.environ.get("CLIPJOB_NO_CREDIT_READ"):
        return {"error": "off (CLIPJOB_NO_CREDIT_READ)"}
    try:
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "websocket-client", "python", "-I",
                            FLOW_CREDITS_PY], capture_output=True, text=True, timeout=timeout)
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return {"error": f"{type(e).__name__}: {e}"[:200]}
    if res.get("balance") is None:
        return {"error": res.get("error") or "no balance in the menu", "text": res.get("text")}
    try:
        c = credits_set(int(res["balance"]), reset=res.get("reset"), src="live read (after a 🤖 delivery)")
        if res.get("reset_time"):
            credits_plan_set([f"reset_time={res['reset_time']}"])
    except Refused as e:
        return {"error": str(e)}
    return {"balance": c["balance"], "reset": c.get("reset"), "drift": c.get("drift"), "text": res.get("text")}


# ---------------------------------------------------------------- presenter pick (🧑)
# Every 🧑 job of 12-04 picked the face with its own python (4-8 probes a job); the flow-state note even calls
# น้องบีม "MALE" while her portrait is a woman. The male list is a file, the pick is a command, `new` checks it.
FLOW_STATE = os.environ.get("CLIPJOB_FLOW_STATE", "/opt/data/clips/flow-state")
POOL_MIN = 5


def roster_names():
    out = []
    for f in sorted(glob.glob(os.path.join(FLOW_STATE, "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                names = json.load(fh).get("character_roster") or []
        except (OSError, ValueError, AttributeError):
            continue
        out += [n for n in names if isinstance(n, str) and n not in out]
    return out


def look_lines(fname):
    """characters/<fname>: one person per line, `name` or `name | recorded look` (face / hair / build, copied
    word-for-word into every shot; the outfit and setting are written per clip)."""
    try:
        with open(os.path.join(CHAR_DIR, fname), encoding="utf-8") as f:
            rows = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    except OSError:
        return {}
    out = {}
    for ln in rows:
        name, _, look = ln.partition("|")
        out[name.strip()] = look.strip()
    return out


def male_lines():
    """characters/male.txt: the men (this file IS the male list) and their recorded looks."""
    return look_lines("male.txt")


def character_look(name):
    """The recorded look of a roster face: male.txt for a man, female.txt for a woman ('' = none on file).
    aiiz-jacket 2026-12-12: a generic 'long dark straight hair' line for น้องพลอย (wavy shoulder-length) drew a
    stranger; the women had their looks only in flow-steps.md prose nobody copied."""
    folk = folk_lines()
    if name in folk:
        return folk[name]
    return (male_lines() if name in male_names() else look_lines("female.txt")).get(name) or ""


def folk_lines():
    """characters/folk.txt: the บ้านๆ faces (Fix 2026-12-28: «ไม่เอาเข้า random ปกติ จะใช้กรณีบอกว่าใช้ตัวละครบ้านๆ») and their looks.
    Their own file, so no normal roll sees them; a look that opens with "Thai man" = a man."""
    return look_lines("folk.txt")


def folk_men():
    return {n for n, look in folk_lines().items() if re.match(r"Thai man\b", look)}


def male_names():
    return set(male_lines()) | folk_men()


MALE_POOL_MIN = 2          # 4 men on file: POOL_MIN would always fall back and keep today's face (เอิร์ธ ×2 12-06)
MALE_PICK_H = 6            # a `pick-character --male` pool lets `new` take one of its men for this long
MALE_PICK = os.environ.get("CLIPJOB_MALE_PICK", os.path.join(CHAR_DIR, "male-pick.json"))


FACE_REFUSED_DAYS = 14     # then the face is tried again: the classifier judges one request, not the person


def refused_faces(t=None):
    """name -> row of the faces Flow refused within FACE_REFUSED_DAYS (`face-refused`)."""
    t = now() if t is None else t
    try:
        with open(os.path.join(CHAR_DIR, "refused.json"), encoding="utf-8") as f:
            rows = json.load(f)
        return {n: r for n, r in rows.items() if 0 <= t - _epoch(r["at"]) < FACE_REFUSED_DAYS * 86400}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def face_refused(j, why):
    """ergonoz-shaver 2026-12-20: Flow refused น้องเอิร์ธ, the rotation named him again at once, and Fix was asked which
    man to use. The face rests FACE_REFUSED_DAYS; the caller picks the next one."""
    name = j.get("character")
    if not name:
        raise Refused(f"job {j['job']} has no character: the refusal is about a product or plate picture (flow-driver "
                      "references/pitfalls.md), not a face")
    rows = refused_faces()
    rows[name] = {"at": iso(), "job": j["job"], "why": why}
    os.makedirs(CHAR_DIR, exist_ok=True)
    tmp = os.path.join(CHAR_DIR, "refused.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(CHAR_DIR, "refused.json"))
    log(j, f"face refused by Flow: {name} ({why})")
    return name


def character_pool(t=None, male=False, folk=False):
    """Roster names with a portrait (female, or `male` = characters/male.txt), minus every face used today and the
    newest clip's face (only the newest when that leaves fewer than POOL_MIN / MALE_POOL_MIN), and minus the faces Flow
    refused lately (kept only when nobody else is left). `folk` = only characters/folk.txt (male: True / False / None =
    either): one man and one woman, so a face used today stays in. Every other pool leaves the folk faces out."""
    today = dt.date.fromtimestamp(now() if t is None else t).isoformat()
    rows = [r for r in read_jsonl(CLIP_LOG) if r.get("character")]
    newest = rows[-1]["character"] if rows else None
    used = {r["character"] for r in rows if r.get("date") == today}
    used |= {jj["character"] for jj in open_jobs() if jj.get("character") and parked(jj)}      # the clip this one overlaps
    males = male_names()
    if folk:
        names = [n for n in folk_lines() if character_image(n) and (male is None or (n in males) == male)]
        resting = sorted(set(refused_faces(t)) & set(names))
        return {"pool": [n for n in names if n not in resting], "newest": newest, "today": sorted(used), "males": sorted(males),
                "fallback": False, **({"refused": resting} if resting else {})}
    if male:
        names = [n for n in roster_names() + sorted(males) if n in males and character_image(n)]
        names = list(dict.fromkeys(names))
    else:
        names = [n for n in roster_names() if n not in males and character_image(n)]
    names = [n for n in names if n not in folk_lines()]
    refused = sorted(set(refused_faces(t)) & set(names))
    names = [n for n in names if n not in refused] or names
    pool, fallback = [n for n in names if n not in used and n != newest], False
    if len(pool) < (MALE_POOL_MIN if male else POOL_MIN):
        pool, fallback = [n for n in names if n != newest] or (names if refused else []), True
    return {"pool": pool, "newest": newest, "today": sorted(used), "males": sorted(males), "fallback": fallback,
            **({"refused": refused} if refused else {})}


def male_pick(t=None):
    """The man named by the last `pick-character --male` within MALE_PICK_H, else None. A pick stamped after `t`
    (a clock behind the file) is no pick."""
    try:
        with open(MALE_PICK, encoding="utf-8") as f:
            m = json.load(f)
        age = (now() if t is None else t) - _epoch(m["at"])
        if 0 <= age < MALE_PICK_H * 3600:
            return m.get("pick")
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def male_last_use(names):
    """name -> index of his newest clip-log row (-1 = never shipped): the rotation picks the smallest."""
    last = {n: -1 for n in names}
    for i, r in enumerate(read_jsonl(CLIP_LOG)):
        if r.get("character") in last:
            last[r["character"]] = i
    return last


def jobs_with_character(name, day):
    """Job names that ran `name` on `day` (YYYY-MM-DD), oldest first."""
    out = []
    for f in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                j = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get("character") == name and str(j.get("created", ""))[:10] == day:
            out.append((j.get("created", ""), j.get("job")))
    return [n for _, n in sorted(out)]


def cast_said(j):
    """The cast Fix's own words ask for on this job: {"folk": male / female / any / None, "man": bool, "named": the บ้านๆ face he named or None}.
    His order first, then what he wrote or tapped, from the first job of this link on: `<job>-2` starts after the words that made it."""
    import orderread
    order, faces = (j or {}).get("order") or {}, folk_lines()
    said = {"folk": order.get("folk"), "man": bool(order.get("man")), "named": None}
    if not j or not j.get("created"):
        return said
    since, key = _epoch(j["created"]), link_key(j.get("link"))
    for f in glob.glob(os.path.join(DIR, "*.json")) if key else []:
        o = read_dict(f)
        if o.get("created") and link_key(o.get("link")) == key and 0 < _epoch(j["created"]) - _epoch(o["created"]) < 86400:
            since = min(since, _epoch(o["created"]))
    for _, txt in job_words(j, since):
        said["folk"], said["man"] = orderread.folk_word(txt, said["folk"]), orderread.man_word(txt, said["man"])
        for m in re.finditer("|".join(map(re.escape, faces)), txt) if faces else []:
            said["named"] = None if NOT_THIS_FACE_RE.search(txt[:m.start()]) else m.group(0)
    return said


NOT_THIS_FACE_RE = re.compile(r"(?:ไม่|อย่า|เลิก|แทน|จาก|เปลี่ยน)(?:(?!เป็น|ด้วย)[^\n]){0,12}$")     # «เปลี่ยนเป็นน้องศรี» names her


def folk_gate(j):
    """A บ้านๆ face needs Fix's word for the cast on THIS job. toybox-kids + apron-webb-01 2026-12-30: «รีวิวบ้านๆ», the look of the clip,
    was run as `pick-character --folk`, and he changed the face by hand both times. -> cast_said(j)."""
    said = cast_said(j)
    if not said["folk"] and not said["named"]:
        raise Refused("Fix did not ask for the บ้านๆ cast on " + (j["job"] if j else "a named job") + ": only «ตัวละครบ้านๆ» or the face's name in his "
                      "words opens characters/folk.txt. «รีวิวถ่ายเอง» / «รีวิวบ้านๆ» / UGC is the look of the clip (recipe rc-9), its presenter "
                      f"comes from the normal roll: `clipjob.py pick-character {j['job'] if j else '<job>'}`")
    return said


def character_check(name, t=None, j=None):
    """`board` and `new --mode presenter --character`: a male name or a face the pool excludes is refused unless
    CLIPJOB_CHAR_OK=1 (Fix named this person). A name outside the roster (created for this job) passes. A บ้านๆ face
    is judged on the words of job `j` alone (folk_gate): the last pick may be another job's."""
    if name in folk_lines():
        if folk_gate(j)["named"] == name or name == male_pick(t):
            return
        raise Refused(f"{name} is not the บ้านๆ face picked for this job: `clipjob.py pick-character {j['job']}` and use the one it prints")
    if os.environ.get("CLIPJOB_CHAR_OK"):
        return
    if name in male_names():
        pick = male_pick(t)
        if name == pick:
            return
        raise Refused(f"{name} is in characters/male.txt — an order for a man (ตัวละครผู้ชาย): `clipjob.py "
                      "pick-character --male` and use the man it picks"
                      + (f" ({pick})" if pick else "") + "; Fix named him: CLIPJOB_CHAR_OK=1; "
                      "otherwise `clipjob.py pick-character`")
    info = character_pool(t)
    if name in roster_names() and name not in info["pool"]:
        why = ("a face Flow refused lately" if name in info.get("refused", ()) else
               "the newest clip's face" if name == info["newest"] else "already used today")
        raise Refused(f"{name} is {why} — `clipjob.py pick-character` picks from {', '.join(info['pool'])} "
                      "(CLIPJOB_CHAR_OK=1 only when Fix named her)")


def pick_character(male=False, seed=None, folk=False):
    """`pick-character` -> its JSON: the face for the next job, its recorded look, what to do with both."""
    import random
    info = character_pool(male=male, folk=folk)
    if folk and not info["pool"]:
        raise Refused("no บ้านๆ face is free (characters/folk.txt"
                      + (f"; Flow refused {', '.join(info['refused'])} lately" if info.get("refused") else "")
                      + "): tell Fix in one line, never swap in a normal roster face by yourself")
    if not info["pool"]:
        raise Refused(f"no {'male' if male else 'female'} roster name with a portrait is left — create a "
                      "character (flow-driver templates/character-prompt.md) or ask Fix")
    rng = random.Random(seed)
    if male or folk:  # rotation, not a roll: the man whose last clip is oldest (never shipped first)
        last = male_last_use(info["pool"])
        low = min(last.values())
        pick = rng.choice([n for n in info["pool"] if last[n] == low])
    else:
        pick = rng.choice(info["pool"])
    if folk:
        male = pick in info["males"]
    nxt = f"name {pick} on the board; new ... --character {pick}"
    extra = {}
    if not male:      # aiiz 12-12: her look stayed in prose nobody copied -> a stranger
        look = character_look(pick)
        extra["look"] = look or None
        nxt += ("; shots.json `presenter` = 'The presenter is the attached character chip — <look>' with "
                "`look` word-for-word (pack/reserve refuse a prompt without it)" if look else
                f"; no recorded look: describe characters/{pick}.jpg face + hair in one line and append "
                f"`{pick} | <look>` to characters/female.txt")
    if male or folk:  # the order said "a man" / «ตัวละครบ้านๆ»: `new` takes this face only (no clarify, no CHAR_OK)
        os.makedirs(os.path.dirname(MALE_PICK) or ".", exist_ok=True)
        with open(MALE_PICK, "w", encoding="utf-8") as f:
            json.dump({"at": iso(), "pool": info["pool"], "pick": pick}, f, ensure_ascii=False)
    if folk:
        nxt += "; บ้านๆ cast: plain everyday clothes and a lived-in home / shop / yard set, no studio, no glamour words"
    if male:
        look = character_look(pick) if folk else male_lines().get(pick) or ""
        extra["look"] = look or None
        nxt += (f" ({MALE_PICK_H} h). Attach HIS Characters chip (🤖 and the 📝 pack alike: the 11-27 "
                "clip-log note 'ไม่แนบ chip (บทเรียนงานคีม)' is retired 12-12 - airnub ran ภูมิ prompt-only and "
                "Flow drew a stranger; a refusal follows flow-driver pitfalls.md) and copy `look` word-for-word "
                "into every shot (face / hair / build), then write the outfit + setting for THIS product"
                if look else
                f" ({MALE_PICK_H} h). He has no recorded look: describe his portrait's face / hair / build in "
                "one line, use it, and append it to characters/male.txt as `name | look`")
    if male or folk:
        rep = jobs_with_character(pick, dt.date.fromtimestamp(now()).isoformat())
        if rep:         # 4 men, 6 tool orders on 12-07: a repeat is allowed, a lookalike clip is not
            extra["repeat_of"] = rep
            nxt += (f". {'He' if male else 'She'} already ran today in {', '.join(rep)}: a DIFFERENT outfit colour/type AND a "
                    "different setting than those shot*.txt, said on the board")
    return {"pick": pick, **info, **extra, "next": nxt}


TIMEBOX_MIN = 150     # 🎬 work minutes (waits on Fix excluded): 41 delivered 🎬 jobs ran 36-166 normally, the long
                      # ones 175-545 (rs3 351, ittw 349, gta6 498) all in footage exploration


POST_BOX_MIN = 60     # 🧑/📦/✋ post work minutes after the last shot approval (waits on Fix excluded): 107 delivered
                      # Flow jobs' post stage ran median 23, p75 40, p90 59 min. hyundai-keem-pump 2026-12-08: final,
                      # sheet, cover and texts were ready at 54 min, then 107 min of self-made pixel probes on a
                      # question no doc asks ("does the punch cut his head?" - a hands-only insert, nothing to fix)


def post_work(j, t=None):
    """Flow-mode post work minutes (every shot approved, counted from the last approval, minus Fix's waits)."""
    if j.get("mode") not in FLOW_MODES or j.get("revision") or not j.get("shots"):
        return None
    if any(s["state"] != "approved" for s in j["shots"]):
        return None
    decides = [_epoch(e["ts"]) for e in j["events"] if e["msg"].startswith("decide shot")]
    if not decides:
        return None
    t = now() if t is None else t
    start = max(decides)
    ev = [(_epoch(e["ts"]), e["msg"]) for e in j["events"]]
    spans = [(a, b) for a, b in job_asks(j, t)]
    spans += ai_spans(j, t)                      # the machine's minutes
    for (et, m), nxt in zip(ev, [x for x, _ in ev[1:]] + [t]):
        if m.startswith("wait:"):
            spans.append((et, max(et, nxt)))
    wait, upto = 0.0, start
    for a, b in sorted(spans):
        a, b = max(a, start), min(b, t)
        if b > a:
            wait += max(0.0, b - max(a, upto))
            upto = max(upto, b)
    return max(0, round((t - start - wait) / 60))


def timebox_work(j, t=None):
    """(work minutes, kind) when past the box, else None: 🎬 the whole job past TIMEBOX_MIN; 🧑/📦/✋ the post
    stage past POST_BOX_MIN. Revisions are never boxed."""
    if j.get("revision"):
        return None
    if j.get("mode") == "gameplay":
        t = now() if t is None else t
        tl = timeline(j, t, job_asks(j, t), queue_gate(j, t))
        work = tl["total_min"] - tl["wait_fix_min"]
        return (work, "gameplay") if work >= TIMEBOX_MIN else None
    work = post_work(j, t)
    return (work, "post") if work is not None and work >= POST_BOX_MIN else None


def timebox(j, t=None):
    """Past the box -> the wrap-up order (first key of every clipjob output), else None."""
    got = timebox_work(j, t)
    if got is None:
        return None
    work, kind = got
    if kind == "post":
        return (f"🧑 post {work} min after the last approved shot, past the {POST_BOX_MIN}-min post box: no new "
                "probes, scripts or checks the references do not ask for. Finish the documented steps "
                "(report, sheet, cover, deliver); a doubt left open goes into deliver --notes with its frame time, "
                "or ONE line to Fix (he answers ส่งเลย / แก้).")
    return (f"🎬 {work} min of work, past the {TIMEBOX_MIN}-min time box: no new sources, downloads or experiments. "
            "Build from the best footage already counted (DUR down to that count; over 5 s clean = build it, no question to Fix), name what was cut "
            "in deliver --notes, and send Fix one status line now (he can answer ส่งเท่าที่มี / ทำต่อ).")


# immziv-xbox-pad 2026-12-06: 401 min, ~250 past the box. The box rode only note/stage output; the agent called
# neither for 5 h of execute_code probes, and its own print(out[:800]) cut the JSON before the key. The plugin
# (hermes-agent/plugins/clip-vision-gate) now asks `clipjob.py tool-gate` before a working tool call: past the box
# it blocks ONE call with the wrap-up order, again every TIMEBOX_AGAIN_MIN work minutes. Fail open.
TIMEBOX_TOLD = os.environ.get("CLIPJOB_TIMEBOX_TOLD", "/opt/data/clips/timebox-told.json")   # outside DIR
TIMEBOX_AGAIN_MIN = 60
TIMEBOX_TOOLS = ("terminal", "execute_code", "write_file", "patch")


# ---------------------------------------------------------------- the clip system's own cron jobs
# Review 12-22: Fix wrote «ยกเลิกงานเดิม» (cancel the open clip jobs) and IU also removed `clip heartbeat` and
# `clip delivery watchdog` with cronjob_manage, 07:22. Cancelling or finishing a clip never touches cron: changing one of
# these takes Fix's own words naming it (or "cron") in the last CRON_SAID_S.
CRON_JOBS = os.environ.get("CLIPJOB_CRON_JOBS", "/opt/data/cron/jobs.json")
CRON_SCRIPTS = ("clip_heartbeat.py", "credit_daily.py", "check_delivery.py")       # = sync.sh's cron scripts
CRON_NAMES = ("clip heartbeat", "flow credit daily", "clip delivery watchdog")
CRON_GUARDED = ("update", "pause", "remove", "cancel", "delete", "disable", "edit")   # cronjob_manage's actions that stop one
CRON_SAID_S = 1800
CRON_SAID_RE = re.compile(r"(?<![a-z])cron|(?<!ไม)ครอน|heartbeat|ฮาร์ทบีท|watchdog|credit\s*daily", re.I)


def cron_gate(args, t=None, db=None, path=None):
    """The plugin, before a cronjob_manage call -> a refusal text, else None."""
    args = args if isinstance(args, dict) else {}
    action = str(args.get("action") or "").strip().lower()
    if action not in CRON_GUARDED:              # create, list, resume, run: nothing is lost
        return None
    keys = {str(args.get(k) or "").strip() for k in ("job_id", "id", "name", "job")} - {""}
    jobs = (read_dict(path or CRON_JOBS).get("jobs") or [])
    hit = [jj for jj in jobs if ({str(jj.get("id") or ""), str(jj.get("name") or "")} & keys)
           and (jj.get("script") in CRON_SCRIPTS or jj.get("name") in CRON_NAMES)]
    named = [n for n in CRON_NAMES if any(n.lower() == k.lower() for k in keys)]
    if not (hit or named):
        return None
    name = (hit[0].get("name") if hit else named[0]) or "?"
    said = board_replies((t if t is not None else now()) - CRON_SAID_S, db=db, cut=4000)
    if said is None or any(CRON_SAID_RE.search(own_words(x)) for _, x in said):
        return None                                   # unreadable db: fail open like every gate
    return (f"REFUSED: cron '{name}' belongs to the clip system (stall lines to Fix, account sweep, credits, delivery "
            "check), not to any clip job. Cancelling, finishing or cleaning up a job never touches cron. Only Fix's own "
            f"message naming it ('{name}' or 'cron') lets you {action} it. Leave it and go on.")


def timebox_gate(tool, t=None):
    """-> a one-time block message for this tool call, or None."""
    if tool not in TIMEBOX_TOOLS:
        return None
    t = now() if t is None else t
    j = active_job(t)
    if not j:
        return None
    got = timebox_work(j, t)
    if got is None:
        return None
    work, kind = got
    try:
        with open(TIMEBOX_TOLD, encoding="utf-8") as f:
            told = json.load(f)
    except (OSError, ValueError):
        told = {}
    last = told.get(j["job"])
    if isinstance(last, (int, float)) and work < last + TIMEBOX_AGAIN_MIN:
        return None
    told[j["job"]] = work
    os.makedirs(os.path.dirname(TIMEBOX_TOLD) or ".", exist_ok=True)
    tmp = TIMEBOX_TOLD + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(told, f)
    os.replace(tmp, TIMEBOX_TOLD)
    return (f"BLOCKED ONCE (clip time box, job {j['job']}): {timebox(j, t)} This {tool} call did not run. Run it "
            f"again only if it {'is a documented post step' if kind == 'post' else 'builds from footage already counted'}; "
            f"the next reminder comes after "
            f"{TIMEBOX_AGAIN_MIN} more work minutes.")


# ---------------------------------------------------------------- turn gate (Hermes plugin clip-vision-gate)
MAX_CALLS = "You've reached the maximum"
TURN_LOG = os.environ.get("CLIPJOB_TURN_LOG", "/opt/data/clips/turn-continue.json")      # outside DIR


def turn_state(session, db=None):
    """What turngate.decide needs about the turn that just ended in `session` (state.db). None = no verdict."""
    db = db or HERMES_DB
    if not session or not os.path.exists(db):
        return None
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            # Hermes appends a `session_meta` row after the answer that ends a session's first turn, the one the board
            # tap sits in: read as the newest row it looked like "a new turn is already running" (12-15, 3 jobs)
            rows = c.execute("SELECT role, content, tool_calls, tool_name, timestamp FROM messages WHERE session_id=? "
                             "AND role IN ('user', 'assistant', 'tool') ORDER BY id DESC LIMIT 600", (session,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return None
    if not rows:
        return None
    turn = {"ended": rows[0][0] == "assistant" and not json.loads(rows[0][2] or "[]"), "calls": "", "nudged": False,
            "unanswered": False, "said": [], "src": [], "fix_at": 0, "from": "", "reply": rows[0][1] or "" if rows[0][0] == "assistant" else ""}
    inside, asked, tool_seen = True, False, False
    for role, content, calls, tool, ts in rows:                 # newest first
        text, src = None, content
        if role == "tool" and inside and not tool_seen:         # the turn's last tool result
            tool_seen, turn["blocked"] = True, PLUGIN_BLOCK in (content or "") and "pre_tool_call" in (content or "")
        if role == "assistant" and inside:
            turn["calls"] += calls or ""
        elif role == "tool" and tool == "clarify":
            try:
                last = json.loads(content or "{}").get("responses") or [{}]
            except (ValueError, AttributeError):
                last = [{}]
            if inside and not asked:                            # the turn's last clarify decides
                asked, turn["unanswered"] = True, any(r.get("status") == "unanswered" for r in last)
            text = " ".join(str(r.get("user_response") or "") for r in last if r.get("status") == "answered")
        elif role == "user":
            text = fix_text(content)
            if text.startswith(MAX_CALLS):                      # Hermes' own row, in the middle of a turn
                continue
            if inside:
                inside, turn["nudged"], turn["from"] = False, turngate.MARK in text, text
            if by_system(text):
                text = None
        if text and text.strip():
            turn["said"].append((ts, text.strip()))
            turn["src"].append((src or "", role == "tool"))           # the raw row: its quote / question names the job
            turn["fix_at"] = max(turn["fix_at"], ts)
    return turn


def open_jobs(t=None):
    """Open job records touched within ACTIVE_FRESH_H, newest first."""
    t = now() if t is None else t
    rows = []
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".json") or f == "pacing.json":
            continue
        try:
            with open(os.path.join(DIR, f), encoding="utf-8") as fh:
                jj = json.load(fh)
            if jj.get("status") == "open" and t - _epoch(jj["updated"]) < ACTIVE_FRESH_H * 3600:
                rows.append(jj)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(rows, key=lambda jj: _epoch(jj["updated"]), reverse=True)


def turn_log():
    return read_dict(TURN_LOG)


PLUGIN_BLOCK = "timed out or is still running"     # Hermes' pre_tool_call timeout refusal (hermes_cli/plugins_dispatch)
PLUGIN_BLOCK_S = 65                                  # it refuses every tool for 60 s after the timeout


def said_about(turn, j, others):
    """Fix's rows of turn_state that are about j."""
    return [x for x, (raw, tapped) in zip(turn["said"], turn["src"]) if not others or about_job(raw, j, others, tapped)]


def turn_gate(session, t=None, db=None, retry=True):
    """The plugin's question at a turn end: may IU stop here? Read-only."""
    jobs = open_jobs(t)
    if not jobs:
        return {"allow": True, "why": "no open job"}
    turn = turn_state(session, db)
    if turn is None:
        return {"allow": True, "why": "session rows unreadable"}
    if retry and turn.get("blocked"):
        # screw-extractor 12-16: 3 nudges in 54 s into a refused-tool window, then "ต่อ" from Fix
        return {"allow": True, "why": "the turn ended on Hermes' plugin-timeout block", "retry": PLUGIN_BLOCK_S}
    jobs = [with_live_state(j, db) for j in older_first(jobs)]
    jobs.sort(key=lambda j: not (j["_file"] or j["_tap"]))      # his file / his ✅ first: taking it in is a minute, and he thinks it arrived
    for j in jobs:
        others = [*partners(j, jobs), *ahead_closed(j)]         # delivered a minute ago: his answer about it is still about it
        j["_held"] = held(j)
        j["_said"] = said_about(turn, j, others)
        rest = [o for o in jobs if o is not j]                  # two packed jobs and a bare «ไม่ผ่าน»: nobody guesses which one
        j["_refused"] = turngate.refused_prompt(j, said_about(turn, j, rest), _epoch)
    return turngate.decide(jobs, turn, turn_log(), _epoch)


ASK_LOG = os.environ.get("CLIPJOB_ASK_LOG", "/opt/data/clips/ask-gate.json")             # outside DIR
BASKET_RE = re.compile(r"https?://\S*shopee", re.I)


def ask_gate(session, args, db=None, t=None):
    """The plugin's question before a `clarify`: is this already settled (askgate.py)? -> the refusal text or None. Works with
    no job yet (the mode question comes first): his last order in the chat is read, not the model's memory of it."""
    import askgate
    import orderread
    if not askgate.questions(args):
        return None
    jobs = open_jobs(t)
    text = json.dumps(args, ensure_ascii=False)
    if why := chipask.problem(" ".join(q + " " + " ".join(c) for q, c in askgate.questions(args))):
        return why
    named = [x for x in jobs if names_job(text, x)]
    j = (next((x for x in named if names_slug(text, x["job"])), None) or (named[0] if len(named) == 1 else None)
         or active_job(t) or (named or jobs or [None])[0])     # twins share a title: the slug, else the job being worked on
    turn = turn_state(session, db) or {}
    said = turn.get("said") or []
    if j and said and turngate.WHAT_WRONG_RE.search(text) and (r := turngate.refused_prompt(j, said_about(turn, j, [o for o in jobs if o is not j]), _epoch)):
        return (f"Fix said {turngate.his_line(r['text'])[:40]!r} while he holds the prompt of shot {r['k']} and sent no clip: FLOW refused the prompt, there is no "
                f"picture he could judge. Do not ask what is wrong with it. {turngate.iu_step({**j, '_refused': r})[1]}")
    last = next((x for _, x in said if BASKET_RE.search(x)), None)
    if j and len(jobs) > 1:                                      # his newest order may be the other clip's
        key = link_key(j.get("link"))
        last = next((x for _, x in said if key and key in x), None)
    if not j and not last:
        return None                                              # not about a clip: every other skill asks freely
    named = orderread.read(last) if last else (j.get("order") or {})
    ctx = {"job": j["job"] if j else None, "mode": named.get("mode"), "secs": named.get("seconds"),
           "attached": bool(last and ORDER_PIC_LINE_RE.search(last)) if not j else None}
    if j and j.get("twin"):
        ctx["mode"] = j["mode"]                     # one order, two jobs: the shared order message names both
    if any(askgate.says_other_product(q) for q, _ in askgate.questions(args)):
        since = next((ts for ts, x in said if BASKET_RE.search(x)), _epoch(j["created"]) if j else 0)
        ctx["outline"] = any(re.search(r"outline|part by part", q, re.I) for _, q in vision_questions(session, since, db=db))
    if j:
        if j.get("mode") == "gameplay":
            ctx.update(footage=True, yt=yt_state(j), twin=j.get("twin"))
        ctx.update(picked=picture_words(j) if askgate.about_picture(args) else None, size=lambda q: size_refusal(j, q))
        if askgate.about_picture(args) and not j.get("shots") or any(askgate.claims_other(*q) for q in askgate.questions(args)):
            ctx["attached"] = picture_settled(j, db)
        ctx.update(photo=j.get("photo"), production=j.get("production"), flags=newest_flags(j["workdir"]))
    key = j["job"] if j else session or "-"
    log_ = read_dict(ASK_LOG)
    if j and j.get("mode") in FLOW_MODES and not j.get("shots") and (j.get("board") or {}).get("sent"):
        ctx["credit_line"] = credit_question_line([])[0]
    msg, kinds = askgate.gate(args, ctx, log_.get(key) or ())
    if msg:
        log_[key] = (log_.get(key) or []) + kinds
        write_json(ASK_LOG, dict(list(log_.items())[-40:]))
        if j and "board question" in msg:
            q = approval_question(j, (j.get("order") or {}).get("model"), model_advice(j))
            msg += " — " + json.dumps(q, ensure_ascii=False)
    return msg


def report_info(report):
    """ℹ️ lines for Fix's delivery message from the build report's notes. Review 12-22: subs left on the held product
    (surface 4/4, mali 3/3, dodo 2/4) and a speech check that never ran sat only in report notes, never in front of him."""
    notes = [str(n) for n in (report or {}).get("notes") or []]
    out = []
    stuck = sum(1 for n in notes if "overlaps the product" in n and "left in" in n)
    if stuck:
        out.append(f"ℹ️ ซับทับสินค้า {stuck} ท่อน (ข้างและเหนือสินค้าไม่มีที่ว่าง) ดูก่อนโพสต์")
    blind = sum(1 for n in notes if "subtitles not checked against the product" in n)
    if blind:
        out.append("ℹ️ หาตำแหน่งสินค้าในคลิปไม่เจอ เลยไม่ได้เช็กว่าซับทับสินค้าไหม ดูก่อนโพสต์")
    if any(n.startswith("Flow audio not checked for speech") for n in notes):
        out.append("ℹ️ เช็กเสียงพูดจาก Flow ไม่ได้ เลยปิดเสียงบรรยากาศไว้ เหลือแต่เสียงพากย์" if any("bed muted" in n for n in notes)
                   else "ℹ️ ยังไม่ได้เช็กว่ามีเสียงพูดจาก Flow ปนในคลิปไหม ฟังก่อนโพสต์")
    return out


def newest_flags(wd):
    """Open flags of the newest report.json under the workdir, [] = checked and clean, None = no report."""
    found = [os.path.join(d, f) for d, _, fs in os.walk(wd or "") for f in fs if re.match(r"report.*\.json$", f)]
    if not found:
        return None
    try:
        with open(max(found, key=os.path.getmtime), encoding="utf-8") as f:
            return open_flags(json.load(f).get("flags") or [], ())
    except (OSError, ValueError, AttributeError):
        return None


def read_dict(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def write_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def edited_since_pack(j, s):
    """A packed shot whose shot<K>.txt is no longer the prompt Fix holds."""
    if s["state"] != "packed" or not s.get("pack_sig"):
        return False
    try:
        with open(os.path.join(j["workdir"], f"shot{s['k']}.txt"), encoding="utf-8") as f:
            return hashlib.sha256(f.read().strip().encode()).hexdigest()[:16] != s["pack_sig"]
    except OSError:
        return False


def turn_count(verdict, t=None):
    """Count a nudge (or the cap line) BEFORE it goes out: a nudge that cannot be counted must not be sent, or the
    cap would never be reached."""
    t = now() if t is None else t
    capped = verdict.get("capped")
    job = capped or verdict["job"]
    told = turngate.record(turn_log(), job, t, verdict.get("sig"), verdict.get("n", 0), capped=bool(capped))
    write_json(TURN_LOG, told)
    if not capped:
        j = load(job)
        log(j, f"auto-continue {verdict['n']}/{turngate.SAME_MAX}"); save(j)
    return {"counted": job, **told[job]}


def job_asks(j, end):
    """clarify waits inside this job's clock (see timeline): from its queue gate, not the job ahead's asks."""
    start = job_start(j)
    return clarify_spans(max(start, queue_gate(j, end) or start), end)


def timeline(j, end=None, asks=(), gate=None):
    """Where the time went, in minutes, from the job's own events. A revision counts from its reopen.
    `asks` = extra (start, end) waits on Fix that left no event (Hermes clarify calls, job_asks).
    `gate` = queue_gate: the minutes before it are `queue_min` (waiting behind another job), not this job's."""
    ev = [(_epoch(e["ts"]), e["msg"]) for e in j["events"]]
    end = end if end is not None else (ev[-1][0] if ev else now())
    created = _epoch(j["created"])
    mins = lambda a, b: max(0, round((b - a) / 60))
    reopened = [t for t, m in ev if m.startswith("reopened for a revision")]
    if reopened:
        return {"total_min": mins(reopened[-1], end), "stages": [["แก้งาน", mins(reopened[-1], end)]], "wait_fix_min": 0}
    start = min(created, _epoch(j["started"])) if j.get("started") else created
    queued = 0
    if gate and gate > start:
        queued = mins(start, min(gate, end))
        start, created = min(gate, end), max(created, min(gate, end))
        ev = [(max(t, start), m) for t, m in ev]
    stages = [["เตรียม", mins(start, created)]]
    decides = [t for t, m in ev if m.startswith("decide shot")]
    spans, ready_at = list(asks), {}
    for (t, m), nxt in zip(ev, [t for t, _ in ev[1:]] + [end]):
        if m.startswith("wait:"):                       # the turn ended on Fix; the next event is the resume
            spans.append((t, max(t, nxt)))
    for t, m in ev:
        mm = re.match(r"(ready|decide) shot (\d+)", m)
        if mm and mm.group(1) == "ready":
            ready_at[mm.group(2)] = t
        elif mm and mm.group(2) in ready_at:
            spans.append((ready_at.pop(mm.group(2)), t))
    wait, upto = 0.0, 0.0                               # union: three shots in review at once are one wait, not three
    for a, b in sorted(spans):
        wait += max(0.0, b - max(a, upto))
        upto = max(upto, b)
    marks = [(t, m[len("stage: "):]) for t, m in ev if m.startswith("stage: ")]
    if decides:
        ai = round(sum(max(0, min(b, end) - max(a, decides[-1])) for a, b in ai_spans(j, end)) / 60)
        stages += [["gen+รีวิว", mins(created, decides[-1])], *([["ขยายภาพ AI", ai]] if ai else []),
                   ["post", max(0, mins(decides[-1], end) - ai)]]
    elif marks:                                         # 🎬: `clipjob.py stage JOB footage|endcard|vo|build|cover`
        if marks[0][0] > created + 60:
            stages.append(["ทำคลิป", mins(created, marks[0][0])])
        for (t, name), nxt in zip(marks, [t for t, _ in marks[1:]] + [end]):
            stages.append([name, mins(t, nxt)])
    else:
        stages.append(["ทำคลิป", mins(created, end)])
    return {"total_min": mins(start, end), "stages": stages, "wait_fix_min": round(wait / 60),
            **({"queue_min": queued} if queued else {})}


def timeline_text(tl):
    h, m = divmod(tl["total_min"], 60)
    parts = [f"{k} {v} น." + (f" (รอฟิกตอบ {tl['wait_fix_min']} น.)" if k in ("gen+รีวิว", "ทำคลิป") and tl["wait_fix_min"] else "")
             for k, v in tl["stages"]]
    if tl["wait_fix_min"] and not any(k in ("gen+รีวิว", "ทำคลิป") for k, _ in tl["stages"]):
        parts.append(f"รอฟิกตอบ {tl['wait_fix_min']} น.")      # 🎬 split by `stage`: the wait has no host stage
    q = f" (+รอคิว {tl['queue_min']} น.)" if tl.get("queue_min") else ""
    return f"⏱ รวม {f'{h} ชม. ' if h else ''}{m} น.{q} · " + " · ".join(parts)


def shot(j, k):
    if not 1 <= k <= len(j["shots"]):
        raise Refused(f"shot {k} out of range 1..{len(j['shots'])}")
    return j["shots"][k - 1]


def log(j, msg):
    j["events"].append({"ts": iso(), "msg": msg})
    j["updated"] = iso()
    if j.get("queued_behind") and not j.get("overlap_from") and not held(j) and any(
            jj["job"] in j["queued_behind"] and jj.get("status") == "open" for jj in job_records({j["job"]})):
        j["overlap_from"] = iso()                   # first work on it while the job ahead is parked: its clock starts here


def need_open(j):
    if j["status"] != "open":
        raise Refused(f"job {j['job']} is {j['status']}")


def need_flow(j):
    if j["mode"] not in FLOW_MODES:
        raise Refused(f"mode {j['mode']} has no Flow shots")


INTAKE_CMDS = ("note", "wait", "cancel", "status", "board", "spec", "size", "photo", "twin", "pick-recipe", "remode", "rename")


def intake_job(job, product, link="", mode=None, workdir=None):
    """A job record from the first minute (Fix 2026-11-19 tune): before this a 🧑 job existed only after the
    board was approved, so when a mimo `content_filter` refusal wiped Hermes' history (nual-loop-240w, 46 min
    rebuilding context) `clipjob.py status` showed nothing. `new` fills it in later."""
    if not JOB_RE.match(job):
        raise Refused("job slug must match [a-z0-9][a-z0-9-]{0,40}")
    if mode is not None and mode not in MODES:
        raise Refused(f"mode must be one of {MODES}")
    t = now()
    return {"job": job, "mode": mode, "product": product, "link": link, "status": "open", "stage": "intake",
            "production": None, "character": None, "refs": [], "workdir": workdir or os.path.join(WORK, job),
            "created": iso(t), "updated": iso(t), "fallback": None, "trouble": {}, "shots": [],
            "events": [], "delivery": None}


ORDER_LOOKBACK_S = 24 * 3600


def order_text(link, t=None, db=None):
    """Fix's own message that ordered this link (state.db, newest first), or "". Read, not retyped: the mode he wrote
    was lost whenever the model summarised the order."""
    db = db or HERMES_DB
    m = re.search(r"shopee\.[a-z.]+/(?:\S*/)?([A-Za-z0-9._-]{6,})", link or "")
    if not m or not os.path.exists(db):
        return ""
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            rows = c.execute("SELECT content FROM messages WHERE role='user' AND timestamp>=? AND instr(content, ?)>0 "
                             "ORDER BY id DESC LIMIT 20", ((now() if t is None else t) - ORDER_LOOKBACK_S, m.group(1)[:10])).fetchall()
        finally:
            c.close()
    except sqlite3.Error:
        return ""
    return next((x for x in (fix_text(r[0]) for r in rows) if not by_system(x)), "")


MODE_TH = {"gameplay": "🎬 footage", "presenter": "🧑 presenter", "product": "📦 graphic ล้วน", "hands": "✋ มือ+สินค้า"}


def read_order(j, text=None):
    """What his order already names goes on the job (orderread.py): nobody asks it again. -> the `next` line."""
    import orderread
    got = orderread.read(text or order_text(j.get("link")))
    j["order"] = got
    if got.get("mode") and not j.get("mode"):
        j["mode"] = got["mode"]
    if got.get("twin") and j.get("mode") in (None, "presenter"):
        j["mode"] = "presenter"
        length = f"{got['seconds']} s" if got.get("seconds") else "8 s (his default)"
        return (f"his order names 🎬 footage + 🧑 presenter = TWO clips (Fix 2026-12-21): this job is the 🧑 one, {length}, its "
                f"board goes first; {twin_slug(j['job'])} is the 🎬 twin, made now and queued behind it — do NOT ask mode or length")
    if not got.get("mode"):
        return ("his order names no mode" if not got.get("conflict") else
                f"his order names two modes ({' + '.join(MODE_TH[m] for m in got['conflict'])})") + ": ask Q1 once"
    say = MODE_TH[got["mode"]] + (" แม่+ลูก (--cast family, references/kids-mode.md)" if got.get("cast") else "")
    length = "" if got["mode"] == "gameplay" else f", {got['seconds']} s" if got.get("seconds") else ", 8 s (his default)"
    return (f"his order settles the mode{' and length' if length else ''}: {say}{length} — do NOT ask mode or length"
            + (f"; he asked for the บ้านๆ cast: `clipjob.py pick-character {j['job']}` gives that face, never the normal roll" if got.get("folk") else "")
            + (f"; he asked for the home-review look: `clipjob.py pick-recipe {j['job']}` gives {got['recipe']}, never another recipe"
               + ("" if got.get("folk") else f". That is the look of the clip, not its cast: the presenter is the normal `clipjob.py pick-character {j['job']}`")
               if got.get("recipe") else ""))


# ---------------------------------------------------------------- 🎬 + 🧑 from one order (two jobs, one queue)
# Fix 2026-12-21: «อยากทำคลิปแบบ footage กับ presenter พร้อมกันจากที่สั่งงานทีเดียวเลย ทำ choice นี้ให้เลือกด้วย» — the 🧑 board goes
# first while he is at the phone; the 🎬 cut runs while he renders 📝 / the AI upscale (two clips at once, 12-20), else after.
TWIN_SUFFIX = "-ft"
# his Q1 tap «🎬+🧑 …» or typed words for both kinds (✏️ Other)
# + review 12-22: «ทำทั้งคู่» and «ทำฟุตเทจพร้อมกันไปเลยอีกคลิปด้วย» were missed (IU made the twin anyway)
TWIN_TAP_RE = re.compile(r"🎬\s*\+\s*🧑|ทั้ง\s*(?:สอง|2)\s*แบบ|footage\s*(?:\+|&|และ|กับ)\s*(?:presenter|พรีเซ[็]?นเตอร์)"
                         r"|ทำ\s*ทั้ง\s*คู่|(?:ฟุตเทจ|footage|🎬).{0,30}อีก\s*(?:คลิป|อัน)|อีก\s*(?:คลิป|อัน).{0,20}(?:ฟุตเทจ|footage|🎬)",
                         re.I)


def twin_slug(job):
    return job[:41 - len(TWIN_SUFFIX)].rstrip("-") + TWIN_SUFFIX


def twin_said(j):
    """Fix's own words since the job started that ask for both clips (his Q1 tap or typed), else None."""
    if (j.get("order") or {}).get("twin"):
        return "his order"
    for _, txt in job_words(j, _epoch(j["created"])):
        if TWIN_TAP_RE.search(txt):
            return txt.removeprefix("clarify: ")[:80]
    return None


def make_twin(j):
    """The 🧑 intake job `j` gets its 🎬 twin `<job>-ft`: same product and link, queued behind `j` (and whatever `j` waits behind),
    so it starts by itself once `j` waits on Fix or the AI upscale (`held`), or after `j` closes. -> the twin record (saved)."""
    need_open(j)
    if j.get("twin"):
        raise Refused(f"job {j['job']} already has its twin {j['twin']}")
    if j.get("stage") != "intake" or j.get("mode") not in (None, "presenter"):
        raise Refused(f"job {j['job']} is {j.get('mode')} at stage {j.get('stage')}: a twin is made at intake, from a 🧑 or "
                      "mode-less job (a running job: `intake` the 🎬 as its own order)")
    said = twin_said(j)
    if not said:
        raise Refused("Fix did not ask for both clips: no «🎬+🧑» tap and no footage + presenter in his words since this job "
                      "started. Two clips are his call (Q1)")
    slug = twin_slug(j["job"])
    if os.path.exists(path_of(slug)):
        raise Refused(f"job {slug} exists")
    j["mode"] = "presenter"
    j["order"] = {**(j.get("order") or {}), "mode": "presenter", "twin": "gameplay"}
    j["twin"] = slug
    log(j, f"twin: 🎬 {slug} (Fix: {said})")
    t = intake_job(slug, j["product"], j.get("link") or "", "gameplay")
    t.update(twin=j["job"], queued_behind=[*(j.get("queued_behind") or []), j["job"]], started=iso(),
             order={**(j.get("order") or {}), "mode": "gameplay"})
    log(t, f"intake (🎬 twin of {j['job']}, queued behind it)")
    os.makedirs(t["workdir"], exist_ok=True)
    save(j); save(t)
    name = j["job"] if CJK_RE.search(j.get("product") or "") else j["product"]
    try:
        sent = tg("sendMessage", {"chat_id": CHAT, "text": f"📥 รับงาน 2 คลิปค่ะ · {name}\n🧑 presenter ก่อน บอร์ดตามมาเลยค่ะ · "
                                                          "🎬 footage ไอยูตัดระหว่างรอไฟล์/ขยายภาพ หรือต่อจาก 🧑 ค่ะ"})
        log(t, f"twin line msg {sent.get('message_id')}")
    except (Refused, OSError, ValueError, SystemExit) as e:
        log(t, f"twin line not sent: {str(e)[:120]}")
    save(t)
    return t


def twin_next(j, t):
    return (f"two clips: {j['job']} = 🧑 (photo, board, his tap first), {t['job']} = 🎬, queued behind it. Do NOT start "
            f"{t['job']} now: a `next` saying `START the 🎬 twin now: {t['job']}` (when {j['job']} waits on Fix's 📝 file or "
            f"the AI upscale, or after its delivery) starts it with `clipjob.py new {t['job']} --mode gameplay --product … --link …` "
            f"+ skill gameplay-clips. Both carry the same product title: every `clarify` names its slug ({j['job']} / {t['job']}). "
            "The 📥 line to Fix went out, send no other")


QUEUE_FRESH_H = 12   # = clip_heartbeat FRESH_H: an open job untouched this long is abandoned, not ahead in the queue


def jobs_ahead(job, t=None):
    """Open jobs other than `job` touched in the last QUEUE_FRESH_H h, oldest first: what a new intake waits behind."""
    t = now() if t is None else t
    rows = []
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".json") or f in ("pacing.json", f"{job}.json"):
            continue
        try:
            with open(os.path.join(DIR, f), encoding="utf-8") as fh:
                jj = json.load(fh)
            fresh = t - _epoch(jj["updated"]) < QUEUE_FRESH_H * 3600
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if jj.get("status") == "open" and fresh:
            rows.append(jj)
    return sorted(rows, key=lambda r: r.get("created") or "")


def queue_next(job, parking=()):
    """The order waiting behind `job`, as a `next` instruction, or None. wo-long-2-sw 2026-11-26: queued at
    10:07 behind village-shade-sw; after that delivery `next` said "end the turn", Hermes wrote "ไปต่อ Wo Long 2
    เมื่อฟิกสั่งนะคะ" and the order sat 38 min until Fix typed "ต่อ" (barrel-pants the same day: "ต่อได้เลย").
    Fix already ordered it when he sent it: start it in this turn, never ask."""
    q = [jj for jj in jobs_ahead(job) if not held(jj, parking) and not parked(jj)]
    if not q:
        return None
    n = q[0]
    more = f" ({len(q) - 1} more after it)" if len(q) > 1 else ""
    if n.get("twin") and n.get("mode") == "gameplay" and n.get("stage") == "intake":
        return (f"START the 🎬 twin now: {n['job']} (Fix ordered it with 🧑 {n['twin']}){more} — `clipjob.py new {n['job']} --mode "
                f"gameplay --product \"{n['product']}\" --link {n.get('link') or '<url>'}`, then skill gameplay-clips, in this same "
                f"turn. No duplicate check (the 🧑 row is its twin), no Q1, no question whether to start; every `clarify` about it "
                f"names {n['job']}. A {CLOSE_BTN} tap that arrives mid-turn: `clipjob.py decide --text` it, then carry on")
    return (f"START the next order now: {n['job']} (Fix sent it at {n['created'][11:16]}, stage "
            f"{n.get('stage') or 'open'}){more} — `clipjob.py status {n['job']}`, continue from its last note in "
            f"this same turn. Do NOT ask Fix whether to start it; he ordered it. A {CLOSE_BTN} tap that arrives "
            "mid-turn: `clipjob.py decide --text` it, then carry on")


def queue_text(j, ahead):
    """Fix 2026-11-26 "ตอบ รับคิวแล้ว": yuedpao-barrel-pants (13:32) was intaken behind yuedpao-hoodie and he heard
    nothing for 7 min apart from the gateway's English "Interrupting current task". The product name comes from
    Hermes (gateway image pre-analysis slips Chinese in): CJK -> the job slug, like send_status' gate."""
    name = j["job"] if CJK_RE.search(j.get("product") or "") else j["product"]
    if not held(j):
        a = ahead[0]
        why = "กำลังขยายภาพ" if a.get("shots") and all(s["state"] == "approved" for s in a["shots"]) else "รอฟิกอยู่"
        return f"📥 รับงานแล้วค่ะ · {name}\n{a['job']} {why} ไอยูเริ่มงานนี้คู่กันไปเลยค่ะ"
    return (f"📥 รับคิวแล้วค่ะ · {name}\nคิวที่ {len(ahead) + 1} ต่อจาก {', '.join(a['job'] for a in ahead)}"
            " — ไอยูทำงานก่อนหน้าให้เสร็จก่อน แล้วเริ่มงานนี้ต่อเลยค่ะ")


def promote_intake(old, new):
    """`new` on an intake job: the new record keeps the intake's clock and history."""
    if old.get("stage") != "intake" or old["status"] != "open":
        other = old["status"] == "open" and old.get("mode") != new.get("mode") and new.get("mode") in FLOW_MODES
        raise Refused(f"job {old['job']} exists" + (f" as {MODE_TH.get(old.get('mode'), old.get('mode'))}: another kind of clip for the same order = `clipjob.py remode "
                                                    f"{old['job']} {new['mode']} --fix \"<his words>\"`, no new slug" if other else " (pick another slug)"))
    new.update({"created": old["created"], "events": old["events"]})
    if old.get("started"):
        new["started"] = old["started"]
    # what intake / board recorded before `new`: the spec scan (with Fix's `spec --ok` pick) and the queue line.
    # Dropped until 2026-11-30: every 🧑 job (board -> new) lost its spec record, so pack/reserve saw no conflict
    # and deliver rescanned without his --ok (matikaili-21v, deli-100w-cable: spec stamped at deliver time)
    for key in INTAKE_KEEPS:
        if old.get(key) is not None:
            new[key] = old[key]
    return new


INTAKE_KEEPS = ("spec", "queued_behind", "overlap_from", "plate", "real_size", "order", "photo", OVER_TOLD_KEY, "switched",
                "twin")


def driver_model(s, prod):
    """The model a shot renders on when `prod` drives Flow. Fix 2026-12-14: "ถ้าเจนเองผมจะเซ็ตเป็น Omni 360p" — 📝 is
    always Omni 360p, 🤖 is Lite; a model he named for this job (`model`, `new --model omni…`) stays."""
    m = shot_model(s)
    if s.get("model_pin") or s["state"] not in SWITCHABLE:
        return m
    if prod == "auto" and m == "omni360" and shot_seconds(s) > LITE_SECONDS:
        return m        # Lite renders ~8 s: a longer shot he approved stays Omni 360p (pliers 12-17: 10 s became 8 s)
    return "omni360" if prod == "prompt" and m == "lite" else "lite" if prod == "auto" and m == "omni360" else m


def follow_driver(j, prod):
    squat = squat_hold(j)
    for s in j["shots"]:
        m = driver_model(s, prod)
        if squat and m in OMNI and s["state"] in SWITCHABLE:
            m = "lite"          # 📝 defaults to Omni 360p; a squat case in a hand stays on Lite
        if m != shot_model(s):
            log(j, f"shot {s['k']}: {MODELS[m]} ({'Fix runs Flow' if prod == 'prompt' else 'IU runs Flow'})")
            s["model"], s["seconds"] = m, LITE_SECONDS if m == "lite" else shot_seconds(s)
    left = {shot_model(s) for s in j["shots"]}
    if len(left) == 1:
        j["model"] = left.pop()


def set_production(j, prod):
    need_open(j); need_flow(j)
    if prod not in ("auto", "prompt"):
        raise Refused("production must be auto or prompt")
    if j["production"] == "prompt" and prod == "auto" and j["fallback"]:
        raise Refused("this job already fell back to prompt pack; start a new job to retry auto")
    if prod == "auto":
        # a pack sent in prompt mode leaves shots at 'packed', which reserve() refuses;
        # Fix switching to auto mid-run must un-pack them (nothing was rendered or ingested)
        for s in j["shots"]:
            if s["state"] == "packed":
                s["state"] = "pending"
                s.pop("pack_msg", None)
                log(j, f"shot {s['k']}: packed -> pending (production switched to auto)")
    elif j["production"] == "auto":
        hand_to_fix(j)
    j["production"] = prod
    follow_driver(j, prod)
    log(j, f"production={prod}")


NO_CREDIT_RE = re.compile(r"(?:เครดิต|credit)[^\n]{0,12}(?:ไม่พอ|หมด|ไม่เหลือ|เกิน)", re.I)


def hand_over_problem(j, fix=None, db=None):
    """`production <job> prompt` on a job he gave to 🤖: his words, or a step of Flow that failed on record. tixx-carpet-17000 2026-12-26: `reserve`
    refused for the missing chip check, 7 s later the job was 📝, and Fix read «ขั้นแนบรูปใน Flow ทำงานไม่ได้» about a picture nobody had tried to
    attach. He ran both shots himself. -> why not, or None."""
    if j.get("production") != "auto" or j.get("trouble") or j.get("fallback") or os.environ.get("HAND_OVER_OK"):
        return None
    if any(a.get("failed") for s in j.get("shots") or [] for a in s.get("attempts") or []):
        return None
    since = max([_epoch(e["ts"]) for e in j.get("events") or [] if e["msg"].startswith("production=auto")], default=_epoch(j["created"]))
    said, every = board_replies(since - 1, db=db, cut=4000, j=j), board_replies(since - 1, db=db, cut=4000)
    if said is None or every is None:
        return None                                       # unreadable db: fail open like every gate
    said, every = ([own_words(x.removeprefix("clarify: ")) for _, x in rows] for rows in (said, every))
    flat = lambda x: re.sub(r"\s+", "", x or "")                                                    # noqa: E731
    if any("📝" in x or turngate.TAKE_RE.search(x) or NO_CREDIT_RE.search(x) for x in said):
        return None
    if len(flat(fix)) >= 2 and any(flat(fix) in flat(x) for x in every):        # she names the words: two open jobs are no riddle here
        return None
    return (f"Fix gave {j['job']} to 🤖 and nothing on record says otherwise" + (f" (--fix {fix!r} is in none of his messages since)" if fix else "") +
            ": no word from him, no failed step. A refusal of `reserve` is a list of what is still to do (project, model, ref and character chips: "
            "flow-driver, run order), not a broken Flow. Do those steps now. A step that really fails after a second try: `clipjob.py trouble "
            f"{j['job']} --step attach --reason \"<what Flow showed>\"`, then this again, and tell him what failed. His own words in another form: "
            f"`clipjob.py production {j['job']} prompt --fix \"<a phrase from his message>\"`")


def hand_to_fix(j):
    """🤖 -> 📝 in the middle of a job: every shot without a file Fix can judge goes back to pending, so `pack` sends its
    prompt and `ingest` takes his file. acer-butterbear-al14 2026-12-14: shot 1 was 'submitted' when Fix wrote "ส่ง prompt มา
    เดี๋ยวผม gen เอง"; `shots`, `pack` and `ingest` all refused, so he got two bare .txt files and his clip bounced. A
    submitted attempt keeps its credits on record. A shot in review is reopened only when nothing else is left (asking
    for its prompt is his 🔁)."""
    for s in j["shots"]:
        if s["state"] in ("submitting", "submitted", "failed") and not own_file(s):
            s["state"] = "pending"
            if s.get("attempts"):
                s["attempts"][-1]["abandoned"] = "Fix runs the gen himself"
    if not any(s["state"] in ("pending", "packed", "regen_approved") or own_file(s) for s in j["shots"]):
        for s in j["shots"]:
            if s["state"] == "in_review":
                s["state"] = "regen_approved"


def own_file(s):
    """The shot's newest attempt is a file Fix sent."""
    return (s.get("attempts") or [{}])[-1].get("via") == "prompt"


def plate_trial_done(exclude=None):
    """The job that already delivered with a used plate, if any: the trial has run and Fix's verdict decides
    the rest, so the gate stops asking."""
    for p in glob.glob(os.path.join(DIR, "*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                o = json.load(f)
        except (OSError, ValueError):
            continue
        if (isinstance(o, dict) and o.get("job") != exclude and o.get("status") == "delivered"
                and (o.get("plate") or {}).get("state") == "used"):
            return o["job"]
    return None


def plate_check(j, k):
    """Fix 2026-11-24: the scene-plate TRIAL runs on the next 🤖 🧑/✋ order. cal-d-protein-1mo 2026-11-25 was
    that order; the pointer was read and the plate silently skipped. Shot 1 waits for a recorded verdict."""
    if not PLATE_TRIAL or k != 1 or j["mode"] not in PLATE_MODES or j.get("plate") or plate_trial_done(j["job"]):
        return
    raise Refused("scene-plate TRIAL first (Fix 2026-11-24): follow /opt/data/skills/shopee-clip/references/"
                  f"scene-plate.md, then `clipjob.py plate {j['job']} used` (needs <workdir>/plate.jpg), or "
                  f"`clipjob.py plate {j['job']} skipped|refused --why \"<Image tab credits / face gate / refusal>\"`")


def set_plate(j, state, why=None, file=None):
    if state not in PLATE_STATES:
        raise Refused(f"plate state must be one of {PLATE_STATES}")
    if state == "used":
        file = file or os.path.join(j["workdir"], "plate.jpg")
        if not os.path.exists(file):
            raise Refused(f"no plate image at {file} (download it from Flow first, scene-plate.md step 3)")
    elif not (why or "").strip():
        raise Refused(f"plate {state} needs --why (one line: what you read or what failed)")
    j["plate"] = {"state": state, "at": iso(), **({"file": os.path.abspath(file)} if state == "used" else {}),
                  **({"why": why.strip()} if why else {})}
    log(j, f"plate: {state}" + (f" ({why.strip()})" if why else ""))
    return j["plate"]


START_FRAME_RX = re.compile(r"last[- ]frame image|start[- ]frame", re.I)


def start_source(j, k):
    """The shot whose last frame starts shot k, as a signature: another file there = another start frame."""
    src = shot_file(shot(j, k))
    return file_sig(src) if src and os.path.exists(src) else None


def note_start_frame(j, k, sf):
    """`startframe` leaves a record `reserve` reads. matikaili-wrench 2026-12-19: shot 2's prompt asked for the attached
    start frame, `startframe` was never run, the chips were product + character: another man in another light."""
    m = sf["from"] or k - 1
    shot(j, k)["start_frame"] = {**{n: sf[n] for n in ("file", "from", "faceless")}, "at": iso(), "src": m,
                                 "src_sig": start_source(j, m), "sig": ref_sig(sf["file"]) if sf["file"] else None}


def big_hands_job(j):
    """✋ rc-8 with a product too big to tilt (recipe.big_problems)."""
    if j.get("mode") != "hands" or (j.get("board") or {}).get("recipe") != "rc-8" or toolshape.is_soft(j.get("product")):
        return False
    import recipe
    return recipe.is_big(read_dict(os.path.join(j.get("workdir") or "", "shots.json")) or {}, j.get("real_size"))


def start_frame_next(j, k, sf):
    if not sf["file"]:
        return ("no start frame: character chip + refs only" if sf["faceless"] else
                f"shot {k - 1} has no file yet: run this again once it is in")
    face = ((shot(j, sf["from"]).get("gates") or {}).get("face") or {}).get("sim") or {}
    who = ""
    if j["mode"] == "presenter":
        who = (f"; leave the character chip OUT: Fix approved shot {sf['from']} with a face that is not {j.get('character')}'s, and the "
               "frame already shows it" if (face.get("portrait") or {}).get("ok") is False else
               "; the character chip may stay out, the frame shows the same face")
    look = ("LOOK AT `file` FIRST: a big product, so shot 2's first hands row and first action hold only the hands that are in this frame, where "
            "they are (a hand that is not in it = `none`); other than that = correct shots.json and run `shots` again. Then " if big_hands_job(j) else "")
    return (f"{look}attach `file` (a plain copy under another name is fine) + the product ref{who}. Then run: {chips_command(j, k, sf['file'])} "
            "(one more --expect with the portrait when the character chip is attached; reserve refuses without the frame among the chips, and with a picture nobody listed)")


CHIP_READ = os.path.join(os.path.dirname(os.path.dirname(HERE)), "flow-driver", "scripts", "chip_read.py")


def read_chips(path):
    """chip_read.py's output -> its chip rows; None = not one. It alone finds the live box by itself: a list of rects read by hand took the media
    grid for the box (chashu 2026-12-28)."""
    try:
        with open(path, encoding="utf-8") as f:
            t = f.read()
        d = json.loads(t[t.index("{"):t.rindex("}") + 1])
        return d["chips"] if d.get("reader") == "chip_read" and d.get("box") else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def chips_command(j, k, frame=None):
    """The whole chip check, ready to run as it is. frame = the start frame: the character chip may stay out then."""
    face = character_image(j.get("character")) if j.get("mode") == "presenter" else None
    want = " ".join(f"--expect {shlex.quote(f)}" for f in [*j["refs"], *([frame] if frame else [face] if face else [])])
    pool = f" --pool-dir {shlex.quote(CHAR_DIR)}" if face else ""
    out = f"{j['workdir']}/chips{k}.json"
    return (f"uv run -q --no-project --with websocket-client,pillow,numpy python -I {CHIP_READ} {want}{pool} --out {out}; "
            f"clipjob.py reserve {j['job']} {k} --wait --chips {out}")


def stray_check(rows, tail):
    """A picture in the box that nobody listed goes into the paid gen too. Until 12-28 only a chip named after another file (WRONG) was refused."""
    odd = [f"{r.get('chip')} at {r.get('at') or '?'}" for r in rows if r.get("verdict") in ("WRONG", "no-match")]
    if odd:
        raise Refused(f"a picture that does not belong is in the prompt box ({', '.join(odd)}): remove it with its cancel icon, or list it with --expect if you "
                      f"attached it; {tail}")


def chips_gate(j, k, chips=None):
    """🤖 shot that starts from no frame: the product picture, and in 🧑 the character, must BE in the prompt box by chip_read.py's own
    answer. yoole-se-dryer 2026-12-24: chipcheck was run on the whole row as one chip, answered "the capture is off", and shot 1 was
    paid for unchecked. CHIPS_OK="<what you saw>" = the box was checked another way (chip_read exit 4 on a good box)."""
    ok = (os.environ.get("CHIPS_OK") or "").strip()
    if ok:
        log(j, f"chips of shot {k} not checked by chip_read.py: {ok[:120]}")
        return
    if (j.get("plate") or {}).get("state") == "used":                        # the plate holds the product and the face (scene-plate.md)
        return
    tail = ("list only the refs you attached. Run: " + chips_command(j, k) + " (it cannot read a good box, exit 4: look at the chip's own "
            'bytes, flow-picker-dom.md, then CHIPS_OK="<what you saw>")')
    if not chips:
        raise Refused(f"shot {k}: reserve needs the chip check of the box as it is now, zero spend until then; {tail}")
    rows = read_chips(chips)
    if rows is None:
        raise Refused(f"--chips {chips}: not an output of chip_read.py; {tail}")
    last = max((_epoch(a["reserved_at"]) for s in all_shots(j) for a in s.get("attempts") or [] if a.get("reserved_at")), default=0)
    if os.path.getmtime(chips) + 1 < last:
        raise Refused(f"--chips {chips} is older than the last submit: check the box as it is now; {tail}")
    seen = ", ".join(f"{r.get('best')} ({r.get('verdict')})" for r in rows) or "nothing"
    if any(r.get("verdict") == "WRONG" for r in rows):
        raise Refused(f"a wrong picture is in the prompt box (chips: {seen}): remove it with its cancel icon, attach the right one; {tail}")

    def there(files):
        sigs, names = {ref_sig(f) for f in files}, {os.path.basename(f) for f in files}
        return any(r.get("verdict") in ("match", "unsure") and (r.get("sig") in sigs or r.get("best") in names) for r in rows)
    face = character_image(j.get("character")) if j.get("mode") == "presenter" else None
    gone = [w for w, files in (("the product picture", j["refs"]), (f"the character {j.get('character')}", [face] if face else []))
            if files and not there(files)]
    if gone:
        raise Refused(f"{' and '.join(gone)} not in the prompt box (chips: {seen}): attach, check again; {tail}")
    stray_check(rows, tail)


def start_frame_gate(j, k, chips=None):
    """🤖 shot ≥2 whose prompt starts from the attached frame: the frame must BE in the prompt box (chip_read.py's own
    answer), taken from the file shot k-1 has now. START_FRAME_OK=1 = seen attached another way. -> False: this shot starts from no
    frame (chips_gate looks at its product and character)."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if k < 2 or not os.path.exists(path):
        return False
    if os.environ.get("START_FRAME_OK"):
        return True
    with open(path, encoding="utf-8") as f:
        if not START_FRAME_RX.search(f.read()):
            return False
    s, cmd = shot(j, k), f"clipjob.py startframe {j['job']} {k}"
    rec = s.get("start_frame")
    if not rec:
        raise Refused(f"shot {k}'s prompt starts from the attached last frame of shot {k - 1} and no start frame was made: run `{cmd}` and "
                      "do its `next` (matikaili-wrench 12-19: sent without it, shot 2 was another man). Zero spend until then")
    if rec["src_sig"] != start_source(j, rec["src"]) or not (rec["file"] or rec["faceless"]):
        raise Refused(f"the start frame of shot {k} is out of date (shot {rec['src']} has another file now): run `{cmd}` again and attach "
                      "the new one")
    if not rec["file"]:
        return False                                         # no earlier face to start from: character chip + refs
    tail = (f"with {rec['file']} attached, run: {chips_command(j, k, rec['file'])} (the character chip is attached too = one more --expect with its portrait). chip_read cannot read the box (exit 4) and you saw the frame in it another way: START_FRAME_OK=1")
    if not chips:
        raise Refused(f"shot {k} starts from a frame: reserve needs the chip check that shows it in the prompt box: {tail}")
    rows = read_chips(chips)
    if rows is None:
        raise Refused(f"--chips {chips}: not an output of chip_read.py; {tail}")
    last = (s["attempts"] or [{}])[-1].get("reserved_at")
    if os.path.getmtime(chips) + 1 < max(_epoch(rec["at"]), _epoch(last) if last else 0):
        raise Refused(f"--chips {chips} is older than this start frame (or than the last submit): check the box as it is now; {tail}")
    if not any(r.get("verdict") in ("match", "unsure") and
               (r.get("sig") == rec["sig"] or r.get("best") == os.path.basename(rec["file"])) for r in rows):
        seen = ", ".join(f"{r.get('best')} ({r.get('verdict')})" for r in rows) or "nothing"
        raise Refused(f"the start frame is not in the prompt box (chips: {seen}): {tail}")
    stray_check(rows, tail)
    return True


# his words (or a gate) that say the PRODUCT was wrong; a line about the person is not one
PRODUCT_WRONG_RE = re.compile(r"ทรง|ไม่ตรง|เพี้ยน|ไม่เหมือน|ผิดรุ่น|คนละ(?:รุ่น|ตัว|แบบ|สินค้า)")
PERSON_RE = re.compile(r"ตัวละคร|หน้า|คนเดียว|คนละคน|พรีเซน|เสียง|ปาก")


def same_prompt_gate(j, k):
    """A regen because the product came out wrong needs another prompt: nailgun-1 2026-12-19 sent gen 2 with a new picture and
    word for word the prompt of gen 1 ("Nailgun gen เพี้ยนตลอดเลย"). SAME_PROMPT_OK=1 = Fix asked for the same one again."""
    s = shot(j, k)
    last = (s["attempts"] or [{}])[-1]
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if os.environ.get("SAME_PROMPT_OK") or not last.get("prompt_sig") or not last.get("ready_at"):
        return                                               # nothing was rendered from it, or an older job
    if ref_sig(path) != last["prompt_sig"]:
        return
    why = []
    if (last.get("ref_sigs") or {}) != ref_sigs(j):
        why.append("the reference picture is another one now")
    gates = s.get("gates") or {}
    if (gates.get("identity") or {}).get("kind") in ("drift", "count") or (gates.get("parts") or {}).get("ok") is False:
        why.append("the product check failed on the last gen")
    for _, txt in job_words(j, _epoch(last["ready_at"])):
        if PRODUCT_WRONG_RE.search(txt) and ("สินค้า" in txt or not PERSON_RE.search(txt)):
            why.append(f"Fix said «{txt[:60]}»")
            break
    if why:
        raise Refused(f"shot {k}: {'; '.join(why)}, and shot{k}.txt is word for word the prompt of the last gen: the same words draw the same "
                      "wrong product. Look at the ref again (one vision_analyze: the outline part by part, without naming the product), "
                      f"rewrite `shape` / `product` in shots.json and run `clipjob.py shots {j['job']} --spec {j['workdir']}/shots.json` "
                      "(SAME_PROMPT_OK=1 only when Fix asks for the same prompt again)")


def ref_sigs(j):
    return {r: ref_sig(r) for r in j["refs"]}


def reserve(j, k, last_reserve, t=None, chips=None):
    """-> new last_reserve. Raises Pacing / Refused. chips = the file chip_read.py wrote."""
    t = now() if t is None else t
    need_open(j); need_flow(j)
    if j["production"] != "auto":
        raise Refused("reserve is for auto production only (prompt pack: Fix submits in his own Flow)")
    s = shot(j, k)
    if s["state"] not in ("pending", "regen_approved"):
        raise Refused(f"shot {k} is {s['state']}; a rendered or failed shot needs Fix's 🔁 first")
    minors_check(j, k)
    cta_order_check(j, k)
    name_check(j, k)
    look_check(j, k)
    cast_check(j, k)
    spec_check(j, k)
    shade_check(j, k)
    vo_rate_check(j, k)
    hands_check(j, k)
    lite_action_check(j, k)
    plate_check(j, k)
    squat_model_check(j, k)
    letter_wall_check(j, k)
    faceless_check(j, k)
    shot_length_check(j, k)
    shots_gate_check(j, k)
    if k > 1:
        prev = shot(j, k - 1)
        if prev["state"] not in ("in_review", "approved"):
            raise Refused(f"shot {k - 1} has not rendered yet (its last frame is shot {k}'s start frame)")
        if prev["state"] == "in_review" and not gates_passed(prev.get("gates") or {}):
            raise Refused(f"shot {k - 1} is in review with a failed gate — its last frame may be thrown away. "
                          f"Wait for Fix's ✅/🔁 on shot {k - 1} before spending credits on shot {k}")
    if not start_frame_gate(j, k, chips):
        chips_gate(j, k, chips)
    same_prompt_gate(j, k)
    if last_reserve and t - last_reserve < PACING_S:
        raise Pacing(int(PACING_S - (t - last_reserve)) + 1)
    s["state"] = "submitting"
    card_settled(s)
    s["attempts"].append({"via": "auto", "reserved_at": iso(t), "prompt_sig": ref_sig(os.path.join(j["workdir"], f"shot{k}.txt")),
                          "ref_sigs": ref_sigs(j)})
    log(j, f"reserve shot {k}")
    return t


def real_edit_id(edit_id):
    """A placeholder ('pending-…', empty) is not an id."""
    e = (edit_id or "").strip()
    return e if e and not e.lower().startswith("pending") else None


def set_edit_id(j, k, edit_id):
    s = shot(j, k)
    if not s["attempts"]:
        raise Refused(f"shot {k} has no attempt to attach an edit id to")
    if not real_edit_id(edit_id):
        raise Refused("that is a placeholder, not a Flow edit id")
    s["attempts"][-1]["edit_id"] = edit_id.strip()
    log(j, f"edit id shot {k} = {edit_id.strip()}")


def est_credits(s):
    return gen_credits(shot_model(s), shot_seconds(s))


def is_360(path):
    """A raw Omni 360p file (360x640): Fix downloaded "Original size", not "720p Upscaled"."""
    info = ffprobe(path) if path and os.path.exists(path) else None
    return bool(info and 0 < min(info["w"], info["h"]) <= 400)


def upscale_360(path):
    """A raw 360x640 file -> 720x1280 in place (plain lanczos + light sharpening: softer than Flow's own upscale, but
    Fix has nothing extra to tap). -> True when the file was replaced."""
    if not is_360(path):
        return False
    tmp = os.path.splitext(path)[0] + ".up.mp4"
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-vf",
                        f"scale={MIN_W}:{MIN_H}:flags=lanczos,unsharp=5:5:0.6", "-c:v", "libx264", "-crf", "14",
                        "-preset", "medium", "-threads", "4", "-pix_fmt", "yuv420p", "-c:a", "copy", tmp],
                       capture_output=True, text=True)
    if p.returncode:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise Refused(f"360p file {path} could not be scaled up: {p.stderr.strip()[-200:]}")
    os.replace(tmp, path)
    return True


# ---------------------------------------------------------------- AI upscale of a raw 360p file from Fix (ai_upscale.py)
# Fix 2026-12-15: "ใส่เลย ติดตั้งตัวขยาย AI บน NAS ให้ด้วย". ~28 min per 8 s in the background; the plain 720p is in place from the
# first second, so a failure or his "เอาเร็ว" costs nothing.
FAST_RE = re.compile(r"เอาเร็ว|(?<!ไม่)(?<!ไม่ต้อง)(?:ด่วน|รีบ)")


def ai_files(j):
    """[(shot, file)] of the newest file of every shot whose AI upscale was started."""
    files = [(s["k"], next((a["file_in"] for a in reversed(s.get("attempts") or []) if a.get("file_in")), None))
             for s in j.get("shots") or []]
    return [(k, f) for k, f in files if f and os.path.exists(ai_upscale.sidecar(f))]


def ai_states(j):
    return {k: ai_upscale.state(f) or {} for k, f in ai_files(j)}


def ai_left(j):
    """Minutes of AI work left on the job; they run one after another. 0 = nothing is running."""
    return sum(st["left_min"] for st in ai_states(j).values() if st.get("state") in ai_upscale.OPEN)


def ai_spans(j, t):
    """[(start, end)] of the AI work, overlaps merged (shots wait for each other, all asked at about the same time)."""
    out = []
    for a, b in sorted((st["asked"], st.get("ended") or t) for st in ai_states(j).values() if st.get("asked")):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(b, out[-1][1]))
        else:
            out.append((a, b))
    return out


def ai_start(j, k, dst, caption=""):
    """The file `ingest` just took, still 360x640: plain 720p now, the AI one in the background. -> its state, or None (not
    started: he is in a hurry, or the switch is off)."""
    if FAST_RE.search(caption or ""):
        j["ai_off"] = True
    raw = os.path.splitext(dst)[0] + "_360.mp4"
    shutil.copy2(dst, raw)
    upscale_360(dst)
    log(j, f"shot {k}: 360p file scaled up to {MIN_W}x{MIN_H}")
    if j.get("ai_off") or os.environ.get("CLIPJOB_NO_AI"):
        return None
    st = ai_upscale.spawn(raw, dst)
    if st["state"] not in ai_upscale.OPEN:
        log(j, f"shot {k}: AI upscale did not start ({st.get('why')}), the plain 720p is used")
        return st
    log(j, f"shot {k}: AI upscale started, ~{ai_left(j)} min")
    notify(f"🔍 ช็อต {k} · {j['product']}\nกำลังขยายไฟล์ 360p ให้ชัดขึ้นด้วย AI ประมาณ {ai_left(j)} นาที เสร็จแล้วไอยูทำคลิปต่อเองค่ะ\n"
           "ถ้ารีบ พิมพ์ว่า \"เอาเร็ว\" จะใช้แบบขยายธรรมดาแล้วทำต่อทันที", takeover_keyboard(j))
    return st


def ai_stop(j, why, keep_newest=False):
    """Stop the AI work of this job (keep_newest: only the files a newer one replaced). -> shots that were running."""
    newest, hit = dict(ai_files(j)), []
    for s in j.get("shots") or []:
        for f in {a["file_in"] for a in s.get("attempts") or [] if a.get("file_in")}:
            if not (keep_newest and f == newest.get(s["k"])) and ai_upscale.skip(f, why):
                hit.append(s["k"])
    return sorted(set(hit))


def ai_marker(j):
    return os.path.join(j["workdir"], ".ai-wait")


def ai_waiter(j):
    """Is an `ai-wait` of this job running? It wakes IU when the work is over, so her turn may end."""
    try:
        return time.time() - os.path.getmtime(ai_marker(j)) < 60
    except OSError:
        return False


def ai_wait(j):
    while ai_left(j):
        with open(ai_marker(j), "w"):
            pass
        time.sleep(5)
    if os.path.exists(ai_marker(j)):
        os.remove(ai_marker(j))


def ai_settle(j):
    """assemble-check: refuse while the AI still works; afterwards an approved file that `ready` cut a repeated line out of is
    cut again from the sharper copy (the cut was made from the plain one)."""
    left = ai_left(j)
    if left:
        raise Refused(f"the AI upscale still runs, ~{left} min. Run `clipjob.py ai-wait {j['job']}` in the background with "
                      "notify_on_complete and end the turn: it wakes you. Fix is in a hurry (\"เอาเร็ว\") = "
                      f"`clipjob.py ai-skip {j['job']}`, then this again")
    for k, f in ai_files(j):
        s, st = shot(j, k), ai_upscale.read(f) or {}
        if st.get("settled"):
            continue
        if st.get("state") == "done":
            if s.get("file") and os.path.abspath(s["file"]) != os.path.abspath(f):
                gate, cut, _ = repeats_gate(f, os.path.join(j["workdir"], f"shot{k}.txt"))
                if gate["ok"]:
                    s["file"] = os.path.abspath(cut)
                else:
                    log(j, f"shot {k}: the repeat cut could not be redone on the AI file, the plain cut stays ({gate['note']})")
            log(j, f"shot {k}: AI upscale done in {st.get('took_min')} min")
        else:
            log(j, f"shot {k}: plain 720p used, AI upscale {st.get('state')} ({st.get('why')})")
            print(f"NOTE: shot {k} is the plain 720p, the AI upscale {st.get('state')}: {st.get('why')}. Go on with it.",
                  file=sys.stderr)
        ai_upscale.write(f, settled=True)


def rendered_model(path, planned=None):
    """-> (model, seconds) read off a render, or None (no file / not a Flow length). Omni renders whole seconds
    (24 fps x s frames, 107 shots 11-15..12-08); Veo 3.1 Lite rendered 190 frames = 7.917 s (create-go-16fan) and
    since 12-11 renders 192 frames = 8.000 s — the same as an 8 s Omni, so an ~8 s file on a shot PLANNED Lite is
    Lite (12-11/12 all five 📝 Lite files were logged Omni, 24 credits instead of 10; Fix: "กด Lite"). A 360x640 file
    is Omni 360p whatever the plan; after Flow's upscale it is 720x1280 like the others, so there the plan decides."""
    if not path or not os.path.exists(path):
        return None
    v, _ = av_durations(path)
    if not v:
        return None
    if SHOT_MIN <= round(v) <= 15 and is_360(path):
        return "omni360", int(round(v))
    if planned == "lite" and LITE_SECONDS - 0.5 <= v < LITE_SECONDS + 0.5:
        return "lite", LITE_SECONDS
    if abs(v - round(v)) <= 0.02 and SHOT_MIN <= round(v) <= 15:
        return "omni360" if planned == "omni360" else "omni", int(round(v))
    if LITE_SECONDS - 0.5 <= v < LITE_SECONDS + 0.5:
        return "lite", LITE_SECONDS
    return None


def submitted(j, k, edit_id=None, credits=None):
    s = shot(j, k)
    if s["state"] != "submitting":
        raise Refused(f"shot {k} is {s['state']}, not submitting (reserve first)")
    s["state"] = "submitted"
    s["attempts"][-1].update({"submitted_at": iso(), "edit_id": real_edit_id(edit_id), "model": shot_model(s),
                              "credits": credits if credits is not None else est_credits(s),
                              **({} if credits is not None else {"credits_est": True})})
    log(j, f"submitted shot {k} edit_id={edit_id}")


def billed_credits(j):
    """Credits per submitted attempt; a failed card that Flow refunded (no --credits-spent) is not billed."""
    return [at.get("credits") for s in all_shots(j) for at in s["attempts"]
            if at.get("submitted_at") and not (at.get("failed") and not at.get("credits_spent"))]


TILE_WAIT_S = 12 * 60         # tiles showed up 1.7-8.9 min after the submit (12-18/19)
CARD_RE = re.compile(r"^\W*failed\b|(?<!no )(?<!without )(?<!ไม่มี )(?<!ไม่เห็น )failed\s+card|generation failed|unusual activity|polic|violat|"
                     r"ละเมิด|ไม่สำเร็จ", re.I)


NO_CARD_RE = re.compile(r"no failed (?:card|tile)|ไม่(?:มี|เห็น|เจอ)\s*(?:การ์ด\s*)?failed", re.I)


def early_fail_check(j, s, reason):
    """"No tile yet" is not a failure. crv-toolset 12-18: called failed 5.5 min after the submit with the 8 credits
    already taken, then rendered again = 8 credits + 20 min. Dropping --credits-spent would re-arm the shot the same
    way, so both forms wait. Flow's own card text (Failed / policy / unusual activity) passes at once."""
    sent = (s["attempts"][-1] if s["attempts"] else {}).get("submitted_at")
    if not sent or CARD_RE.search(reason or "") or os.environ.get("FAILED_OK"):
        return
    age = now() - dt.datetime.fromisoformat(sent).timestamp()
    if age >= TILE_WAIT_S and not NO_CARD_RE.search(reason or ""):
        raise Refused(f"shot {s['k']}: a prompt Flow refuses leaves a tile marked Failed, with the reason on its card. yy-balance-bike 12-29 was reported as «no tile» "
                      "twice while the card said why, and Fix was told a wrong reason. Open the project, look through ALL its tiles, open the Failed one and "
                      "give its exact text as --reason. Looked and there is none = say «no failed card» in the reason")
    if age < TILE_WAIT_S:
        raise Refused(f"shot {s['k']} was submitted {age / 60:.1f} min ago: a tile can take 9 min to show, and the credits are gone "
                      f"either way. Keep looking until {iso(now() + TILE_WAIT_S - age)[11:16]}: reload the project, open the NEWEST "
                      "tile and check its /edit/<id> and the shot's own phrase (not the first tile, not body text). A Failed card "
                      "= give its exact text as --reason. FAILED_OK=1 only when Fix says the shot is dead")


def submit_failed(j, k, reason, credits_spent=False):
    """-> True when this failure triggers the fallback to prompt pack."""
    s = shot(j, k)
    if s["state"] not in ("submitting", "submitted"):
        raise Refused(f"shot {k} is {s['state']}")
    early_fail_check(j, s, reason)
    s["attempts"][-1].update({"failed": reason, "credits_spent": bool(credits_spent), "failed_at": iso()})
    s["state"] = "failed" if credits_spent else "pending"
    log(j, f"submit failed shot {k}: {reason} (credits_spent={bool(credits_spent)})")
    if turngate.names_minors(reason):
        s["card"] = {"text": reason, "at": iso(), "minors": True}
        return False                            # a prompt pack would be the same prompt once more, by Fix's hand
    fails = sum(1 for x in j["shots"] for a in x["attempts"] if a.get("failed"))
    return "unusual activity" in reason.lower() or fails >= 2


def card_refused(j, k, card):
    """📝: what Flow's own card said, off Fix's screenshot. -> the next step."""
    need_open(j); need_flow(j)
    s = shot(j, k)
    if s["state"] != "packed":
        raise Refused(f"shot {k} is {s['state']}: `refused` records the card of a prompt Fix ran himself (packed). A 🤖 shot = submit-failed --reason \"<card text>\"")
    if len(re.sub(r"\W", "", card or "")) < 12:
        raise Refused("--card = the words on Flow's card, as his screenshot shows them")
    s["card"] = {"text": card, "at": iso(), "minors": turngate.names_minors(card)}
    log(j, f"Flow refused shot {k}: {card[:300]}")
    if s["card"]["minors"]:
        return turngate.minors_order(j, k)
    return (f"tell Fix the card's own reason, take what it names out of shots.json (flow-driver references/pitfalls.md → prominent people), `clipjob.py shots {j['job']} "
            f"--spec …`, `clipjob.py pack {j['job']} --shot {k}`")


CHILD_RE = re.compile(r"\b(?:child(?:ren)?|kids?|toddlers?|bab(?:y|ies)|infants?|son|daughter|little (?:one|boy|girl)|(?:small|young) (?:boy|girl|person|rider)|\d+\s*-?\s*years?\s*-?\s*old)\b|"
                      r"เด็ก|(?<![ก-๙])ลูก(?:สาว|ชาย|น้อย)?(?![ก-๙])", re.I)
NO_CHILD_SAID_RE = re.compile(r"\b(?:no|without(?: any| a)?|never a)\s+(?:child(?:ren)?|kids?|people or children)\b|ไม่มี(?:คนหรือ)?เด็ก", re.I)


def minors_check(j, k):
    """Flow refused this shot over a child: it goes out again only when Fix has answered and nobody small is left in the prompt."""
    card = shot(j, k).get("card") or {}
    if not card.get("minors"):
        return
    with open(os.path.join(j["workdir"], f"shot{k}.txt"), encoding="utf-8") as f:
        left = CHILD_RE.search(NO_CHILD_SAID_RE.sub(" ", f.read()))
    if left:
        raise Refused(f"shot{k}.txt still has {left.group(0)!r}: {turngate.minors_order(j, k)}")
    if not any(not turngate.bare_go_on(t) for _, t in job_words(j, _epoch(card["at"]))):
        raise Refused(f"Fix has not chosen yet: {turngate.minors_order(j, k)}")


def card_settled(s):
    """The shot goes out again. `no_child`: Flow refused the child in it, so it is the product alone from here on (cast_check)."""
    if (s.pop("card", None) or {}).get("minors"):
        s["no_child"] = True


def trouble(j, step, reason):
    """Count a Flow-driving failure on a named step. -> True on the 2nd hit (fallback)."""
    need_open(j); need_flow(j)
    j["trouble"][step] = j["trouble"].get(step, 0) + 1
    log(j, f"trouble {step}#{j['trouble'][step]}: {reason}")
    return j["trouble"][step] >= 2


def fallback(j, reason):
    """Switch to prompt pack. -> shots that still need generating (pending / regen_approved / failed)."""
    need_open(j); need_flow(j)
    for s in j["shots"]:
        if s["state"] == "submitting":          # reserved, never confirmed sent: treat as not sent
            s["state"] = "pending"
            s["attempts"][-1]["abandoned"] = "fallback"
    j["production"] = "prompt"
    todo = [s["k"] for s in j["shots"] if s["state"] in ("pending", "regen_approved")]
    j["fallback"] = {"at": iso(), "reason": reason, "pack_shots": todo,
                     "credits_spent_shots": spent_shots(j),
                     "in_flight": [s["k"] for s in j["shots"] if s["state"] == "submitted"]}
    follow_driver(j, "prompt")
    log(j, f"fallback to prompt pack: {reason}")
    return todo


def spent_shots(j):
    out = []
    for s in j["shots"]:
        if any(a.get("submitted_at") or a.get("credits_spent") for a in s["attempts"]):
            out.append(s["k"])
    return out


def model_line(model, seconds):
    """What Fix sets in Flow for one shot."""
    if model == "lite":
        return f"{MODELS['lite']} · ~{LITE_SECONDS} วิ (ตั้งวินาทีไม่ได้) · {LITE_CREDITS} เครดิต"
    return f"{MODELS[model]} · {seconds} วิ · {gen_credits(model, seconds)} เครดิต"


def prompt_messages(job, k, total, prompt, seconds, chain="", model="omni"):
    """Telegram texts for one shot. Every part carries the tag, so a reply to any part maps back."""
    parts = [prompt[i:i + PROMPT_CHUNK] for i in range(0, len(prompt), PROMPT_CHUNK)] or [""]
    out = []
    for i, part in enumerate(parts, 1):
        head = f"{shot_tag(job, k)} ช็อต {k}/{total} · 9:16 · {model_line(model, seconds)}"
        if len(parts) > 1:
            head += f" · ส่วน {i}/{len(parts)} (ก๊อปทุกส่วนต่อกัน)"
        if i == 1:
            head += f"{chain}\nreply ข้อความนี้พร้อมแนบ mp4 ของช็อตนี้"
        text = f"{head}\n\n<pre>{html_escape(part)}</pre>"
        if len(text) > 4096:
            raise Refused(f"shot {k} prompt part {i} is {len(text)} chars after HTML escaping (> 4096)")
        out.append(text)
    return out


# CapCut left the flow (Fix 2026-12-14: "capcut เลิกใช้ใน flow เราไปเลย"): its export blurs and repeats frames (adtail.py)
UPSCALE_TIP = ("ตอนโหลดจาก Flow เลือก 720p Upscaled (ฟรี ชัดสุด มีเฉพาะบัญชีที่มี Gemini AI Pro) ถ้าไม่มีให้เลือก "
               "ส่งไฟล์ 360p มาได้เลย "
               "ไอยูขยายให้เองค่ะ")


def pack_model_text(j, targets):
    models = {shot_model(shot(j, k)) for k in targets}
    if models == {"lite"}:
        return (f"โมเดล: {MODELS['lite']} · 720p · x1 · {LITE_CREDITS} เครดิต/ช็อต (ไม่มีช่องตั้งวินาที "
                f"ออกมา ~{LITE_SECONDS} วิ)\n")
    if models == {"omni"}:
        return f"โมเดล: {MODELS['omni']} · 720p · x1 (ห้ามเกิน 10 วิ/ช็อต วินาทีที่ 11-15 คิดเครดิต 2 เท่า)\n"
    if models == {"omni360"}:
        return f"โมเดล: {MODELS['omni']} · กด 360p · x1 (ห้ามเกิน 10 วิ/ช็อต)\n{UPSCALE_TIP}\n"
    if "omni360" in models:
        return ("โมเดล: ต่างกันรายช็อต ดูหัวข้อความของแต่ละช็อต · 720p (ช็อตที่เขียน 360p ให้กด 360p) · x1\n"
                f"{UPSCALE_TIP}\n")
    return "โมเดล: ต่างกันรายช็อต ดูหัวข้อความของแต่ละช็อต · 720p · x1\n"


def pack_targets(j, only=None):
    need_open(j); need_flow(j)
    if j["production"] != "prompt":
        raise Refused("pack needs production=prompt (Fix's choice or a fallback)")
    if only:
        s = shot(j, only)
        if s["state"] not in ("pending", "regen_approved", "packed"):
            raise Refused(f"shot {only} is {s['state']}; it needs Fix's 🔁 before it is packed again")
        return [only]
    return [s["k"] for s in j["shots"] if s["state"] in ("pending", "regen_approved")]


def shot_tag(job, k):
    return f"[ช็อต {k} · {job}]"


def parse_tag(text):
    m = TAG_RE.search(text or "")
    return (m.group(2), int(m.group(1))) if m else None


def file_owner_check(j, path, sure=None, db=None):
    """With two 📝 jobs out, a file goes to the job whose prompt Fix replied to (141 of 142 files 11-25..12-20 are such
    replies; the quoted prompt carries the tag), never to the one IU happens to be on."""
    others = [o for o in partners(j) if any(s["state"] == "packed" for s in o.get("shots") or [])]
    db = db or HERMES_DB
    if not others or not os.path.exists(db):
        return
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            row = c.execute("SELECT content FROM messages WHERE role='user' AND instr(content, ?)>0 ORDER BY id DESC LIMIT 1",
                            (os.path.basename(path),)).fetchone()
        finally:
            c.close()
    except sqlite3.Error:
        return
    tag = parse_tag(row[0]) if row else None
    if tag and tag[0] in {o["job"] for o in others}:
        raise Refused(f"Fix sent this file as a reply to {tag[0]} shot {tag[1]}, not {j['job']}: `clipjob.py ingest {tag[0]} {path} "
                      f"--shot {tag[1]}`")
    if row and not tag and not (sure and fix_said(sure, job_start(j), db)):
        raise Refused(f"{' and '.join([j['job'], *(o['job'] for o in others)])} both wait for a file and this one replies to no "
                      "prompt: ask Fix which clip it is for (one `clarify`, one button per product), then --sure \"<his words>\"")


TRIES_RE = re.compile(r"(?:รอบ(?:ที่)?|gen|ครั้ง(?:ที่)?)\s*(\d{1,2})\b|\b(\d{1,2})\s*(?:รอบ|ครั้ง|tries|gens?)", re.I)


def parse_tries(text):
    """'รอบ 3' / '3 รอบ' / 'gen 2' in Fix's caption -> 3 / 2; nothing -> None (unknown, never assumed 1)."""
    m = TRIES_RE.search(text or "")
    n = int(m.group(1) or m.group(2)) if m else None
    return n if n and 1 <= n <= 20 else None


TRIES_TAP_RE = re.compile(r"^🔢\s*(\d+)\+?\s*รอบ\s*·\s*ช็อต\s*(\d+)\s*·\s*(\S+)\s*$")


def tries_keyboard(j, k):
    """📝: one row 1 / 2 / 3 / 4+ under the 'รับแล้ว' note (Fix 2026-12-11: he never wrote 'รอบ N' in a caption,
    0 of 5 files), above the takeover row (Telegram keeps only the newest reply keyboard)."""
    row = [{"text": f"🔢 {n} รอบ · ช็อต {k} · {j['job']}"} for n in ("1", "2", "3", "4+")]
    rest = (takeover_keyboard(j) or {}).get("keyboard") or []
    return {"keyboard": [row, *rest], "one_time_keyboard": True, "resize_keyboard": True}


def parse_tries_tap(text):
    """'🔢 2 รอบ · ช็อต 1 · <job>' -> (job, k, 2); anything else -> None."""
    m = TRIES_TAP_RE.match((text or "").strip())
    return (m.group(3), int(m.group(2)), int(m.group(1))) if m else None


def set_tries(j, k, n):
    """Fix's tap: his Flow gens for shot k's newest file -> attempt tries + the credit estimate (est × n)."""
    if not 1 <= n <= 20:
        raise Refused("tries is 1-20")
    s = shot(j, k)
    at = next((a for a in reversed(s.get("attempts") or []) if a.get("via") == "prompt"), None)
    if not at:
        raise Refused(f"shot {k} has no file from Fix (tries count his own Flow gens for a 📝 file)")
    at["tries"] = n
    if at.get("credits_est", True):
        at["credits"], at["credits_est"] = est_credits(s) * n, True
    log(j, f"shot {k}: Fix's tries = {n}")
    return {"shot": k, "tries": n, "credits": at.get("credits"),
            **({"note": "already delivered: the clip-log row keeps its old credits"} if j["status"] != "open" else
               {"note": f"a count only, no 🔁: shot {k} stays {s['state']} and nothing is generated again", "next": tries_next(j)})}


def tries_next(j):
    """What the job waits for after a 🔢 tap. wd-passport-2tb 2026-12-25: both shots approved, IU read `1 รอบ · ช็อต 2` as a 🔁, told
    Fix to gen shot 2 again and the job stood still."""
    left = [s["k"] for s in j["shots"] if s["state"] != "approved"]
    if not left:
        return f"every shot is approved: clipjob.py assemble-check {j['job']}, then {post_line(j)}, now"
    return "still open: " + ", ".join(f"shot {k} {shot(j, k)['state']}" for k in left) + ". The tap changes nothing there"


SIZE_UNITS = {"mm": 0.1, "มม": 0.1, "มิลลิเมตร": 0.1, "cm": 1.0, "ซม": 1.0, "เซนติเมตร": 1.0, "เซน": 1.0,
              "inch": 2.54, "inches": 2.54, "in": 2.54, "นิ้ว": 2.54, '"': 2.54, "″": 2.54, "m": 100.0, "เมตร": 100.0}
SIZE_RE = re.compile(r"(\d+(?:\.\d+)?(?:\s*[x×*X]\s*\d+(?:\.\d+)?){0,2})\s*"
                     r"(มิลลิเมตร|เซนติเมตร|inches|inch|mm|cm|มม\.?|ซม\.?|เซน|นิ้ว|in\b|\"|″|เมตร|m\b)", re.I)


# a thickness is not the product's size (3 phone cases 12-12/13: "บาง 1.0 มม." became real_size 0.1 cm, so the scale
# gate compared a 15 cm case with 1 mm). "บางเฉียบ 14 นิ้ว" / "slim 14 inch" is a screen size: not matched.
THICK_BEFORE = re.compile(r"(?:บาง|หนา|\bthin|\bthick(?:ness)?)(?:ๆ|\s|แค่|เพียง|ราว|ประมาณ|only|just|about|[:=~≈])*$", re.I)
THICK_AFTER = re.compile(r"\s*(?:thick|thin)\b", re.I)


def parse_size(text):
    """'4x3x2.5 นิ้ว' -> 10.2 (the longest side, cm); several sizes -> the longest; none, or only a thickness -> None."""
    best = None
    for m in SIZE_RE.finditer(text or ""):
        if THICK_BEFORE.search(text[:m.start()]) or THICK_AFTER.match(text[m.end():]):
            continue
        unit = SIZE_UNITS[m.group(2).lower().rstrip(".")]
        for n in re.findall(r"\d+(?:\.\d+)?", m.group(1)):
            v = float(n) * unit
            if best is None or v > best:
                best = v
    return round(best, 1) if best else None


# a tape measure, cable, rope or hose: its metres are what it reaches, not how big it is. "ตลับ 5.3 x 6 x 3.5 ซม. เทป 5 เมตร" was
# 500 cm (hyundai-tape-e10168 12-19). "3M" is the brand.
LONG_RE = re.compile(r"ตลับเมตร|เทป|(?<!ไร้)สาย|เชือก|ท่อ|โซ่|ม้วน|ปลั๊กพ่วง|ปลั๊กราง|รางปลั๊ก|ไฟเส้น|\b(?:tape|cable|cord|rope|hose|chain|wire|strip|roll|reel)\b", re.I)
METRE_RE = re.compile(r"(?:\d+(?:\.\d+)?\s*(?:mm|cm|มม\.?|ซม\.?)\s*[x×*/]\s*)?\d+(?:\.\d+)?(?:\s*(?:[x×*/,]|-|–|ถึง)\s*\d+(?:\.\d+)?)*\s*(?:เมตร|ม\.(?!ม)|m\b)", re.I)        # "19 mm x 5 m" = the strip itself


def body_text(text, product=""):
    """The size text without the working length of a long thing, and without the brand 3M."""
    t = re.sub(r"\b3M\b(?=\s*[A-Za-zก-๙])", " ", text or "")
    return METRE_RE.sub(" ", t) if LONG_RE.search(f"{product} {text}") else t


# 12-17 review: asus "27 นิ้ว" became max_cm 68.6 (the diagonal) and was flagged 1.9x small; a 27" 16:9 panel is
# 59.8 cm wide (the gate's box side is the longest side). A screen product's lone inch size is its diagonal.
SCREEN_RE = re.compile(r"จอ|มอนิเตอร์|monitor|display|ทีวี|\btv\b|television|notebook|laptop|โน้ตบุ๊[กค]|โน๊ตบุ๊[กค]|"
                       r"แท็บเล็ต|แทปเล็ต|tablet|ipad|"
                       # the live monitor titles name no screen word: "ASUS TUF GAMING VG27AQ5F 27 นิ้ว 2K 220Hz",
                       # "LENOVO LOQ 27Q-10 27 นิ้ว IPS 180Hz" (a 50/60Hz appliance spec is not a panel)
                       r"\b(?:75|90|100|120|144|155|165|170|180|200|220|240|280|300|360|480|500)\s*hz\b|"
                       r"\b(?:ips|oled|qled|w?qhd|uhd|fhd|[245]k)\b", re.I)
INCH_RE = re.compile(r"(?<![\dx×*.])(\d{1,3}(?:\.\d)?)\s*(?:นิ้ว|inches|inch|in\b|\"|″)", re.I)
WIDE_RE = re.compile(r"21\s*:\s*9|ultra\s*-?wide|อัลตร้าไวด์|3440|2560\s*[x×]\s*1080", re.I)
# pee-pad 12-17: "S ... XL 60x90 cm" became max_cm 90 and the clip of the S pad was "2.1x small"
LABEL_RE = re.compile(r"(?<![A-Za-z])(?:XXS|XS|S|M|L|XL|XXL|[2-6]XL)(?![A-Za-z])|ไซ[สซ]์", re.I)
RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:-|–|~|ถึง)\s*(\d+(?:\.\d+)?)\s*"
                      r"(มิลลิเมตร|เซนติเมตร|inches|inch|mm|cm|มม\.?|ซม\.?|เซน|นิ้ว|in\b|\"|″|เมตร|m\b)", re.I)


# deli-toolbox 12-17 "12/13/14/15 นิ้ว", zentor-sickle 12-18 "45 / 78.5 / 99 ซม.": one size per option. "ประแจ 1/4 นิ้ว" is a fraction:
# a list climbs and starts at 5 or more
SLASH_RE = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)+)\s*"
                      r"(มิลลิเมตร|เซนติเมตร|inches|inch|mm|cm|มม\.?|ซม\.?|เซน|นิ้ว|in\b|\"|″|เมตร|m\b)", re.I)


def slash_sizes(text):
    """[smallest, largest] in cm of a '12/13/14/15 นิ้ว' option list, else None."""
    for m in SLASH_RE.finditer(text or ""):
        v = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m.group(1))]
        if v[0] >= 5 and all(a < b for a, b in zip(v, v[1:])):
            unit = SIZE_UNITS[m.group(2).lower().rstrip(".")]
            return [round(v[0] * unit, 1), round(v[-1] * unit, 1)]
    return None


def screen_width_cm(text, product=""):
    """A screen product sized by one inch figure (7-100) -> the panel's width in cm (16:9, or 21:9 for an ultrawide),
    else None. A charger's 2.8" display is not the product's size."""
    both = f"{product} {text}"
    inches = [float(m.group(1)) for m in INCH_RE.finditer(text or "")]
    if not (SCREEN_RE.search(both) or WIDE_RE.search(both)) or len(set(inches)) != 1 or not 7 <= inches[0] <= 100:
        return None
    rest = INCH_RE.sub("", text or "")
    diag = inches[0] * 2.54                      # "23.8 นิ้ว (60.5 cm diagonal)" is one figure twice (dahua 12-18: 60.5 for 52.7)
    rest = SIZE_RE.sub(lambda m: " " if abs((parse_size(m.group(0)) or 0) - diag) <= 0.03 * diag
                       and not re.search(r"[x×*]", m.group(1), re.I) else m.group(0), rest)
    if SIZE_RE.search(rest):                     # the listing's own width x height: those, not the diagonal
        return parse_size(rest)
    w, h = (21, 9) if WIDE_RE.search(both) else (16, 9)
    return round(inches[0] * 2.54 * w / (w * w + h * h) ** 0.5, 1)


def size_range_cm(text, top=None):
    """The smallest of a size range (S..XL rows, or '60-90 cm') in cm, or None for one size. With `top` (the longest
    side) only a range that reaches it counts: balance bike 12-17 "ยาว 80cm, สูงเบาะ 32-40cm" is one bike whose
    seat moves, not a bike that comes 32 cm long."""
    reach = lambda hi: top is None or hi >= 0.95 * top                                    # noqa: E731
    for m in RANGE_RE.finditer(text or ""):
        unit = SIZE_UNITS[m.group(3).lower().rstrip(".")]
        if reach(float(m.group(2)) * unit):
            return round(float(m.group(1)) * unit, 1)
    if RANGE_RE.search(text or ""):
        return None
    opts = slash_sizes(text)
    if opts and reach(opts[1]):
        return opts[0]
    units = {SIZE_UNITS[x.group(2).lower().rstrip(".")] for x in SIZE_RE.finditer(text or "")}
    if not LABEL_RE.search(text or "") or len(units) != 1:
        return None
    unit = units.pop()                           # "S 33x45, M 45x60 … XL 60x90 cm": one unit at the end
    sides = [max(float(n) for n in re.findall(r"\d+(?:\.\d+)?", g)) * unit
             for g in re.findall(r"\d+(?:\.\d+)?(?:\s*[x×*]\s*\d+(?:\.\d+)?)+", text)]
    return round(min(sides), 1) if len(sides) >= 2 and min(sides) < max(sides) and reach(max(sides)) else None


TITLE_SIZE_MIN = 5.0


def set_real_size(j, text, unknown=None):
    """Fix 2026-12-11: Lite drew small rigid products ~1.4-2x too big — no prompt carried the size, and the photo
    gate dropped the listing's dimensions with the size-number rule (that rule is for the CLIP, not the prompt).
    -> j["real_size"] = {text, max_cm} (scalecheck compares against it) or {unknown: why}."""
    if unknown:
        title = j.get("product") or ""
        cm = parse_size(body_text(title))
        # 12-18 review, 50 unknowns replayed: 5 titles named the size (21.5 / 27 นิ้ว, 12/13/14/15 นิ้ว, 6-12 นิ้ว, 16 นิ้ว); the two
        # mats' "2CM" is their thickness, hence the 5 cm floor
        if cm and cm >= TITLE_SIZE_MIN and not os.environ.get("SIZE_OK"):
            raise Refused(f"the title itself names a size (≈{cm} cm): {title[:90]!r}. Record it: clipjob.py size {j['job']} \"<the size "
                          "words from the title>\" — a screen's diagonal, a range (6-12 นิ้ว) and an option list (12/13/14/15 นิ้ว) are "
                          "all read right. SIZE_OK=1 only when that figure is not the product's own size (a charger's display, "
                          "a cable's length, a capacity)")
        import typicalsize
        usual = typicalsize.of(f"{title} {order_title(j)}")
        j["real_size"] = {"unknown": unknown.strip(), "max_cm": None, **({"typical": usual} if usual else {})}
        log(j, f"real size unknown: {unknown.strip()}" + (f" (typical {usual['kind']}: {usual['text']})" if usual else ""))
        return j["real_size"]
    said, text = text, body_text(text, j.get("product") or "")
    cm = parse_size(text)
    if not cm and parse_size(said):
        raise Refused(f"{said!r} is the length of the tape / cable, not the product's size: give the body's own size (ตัวตลับ 6 x 6 x 3 ซม., "
                      "หัวปลั๊ก 4 ซม.; a size in metres that IS the body: write it in ซม.) or --unknown '<why: the listing gives the length only>'")
    if not cm and SIZE_RE.search(text or ""):
        raise Refused(f"{text!r} is only a thickness: the size gate needs the height or width. Take it from the listing "
                      "images / spec table, or the maker's page for the device it fits (a phone case = the phone's "
                      "height), e.g. '14.6 x 7.2 cm, บาง 1.0 มม.' — or --unknown '<why>'")
    if not cm:
        raise Refused(f"no size with a unit in {text!r} — give the listing's size like '4x3x2.5 นิ้ว' / '12 x 8 x 5 cm', "
                      "or --unknown '<why: no size in the title or the images>'")
    wide = screen_width_cm(text, j.get("product") or "")
    if wide:
        j["real_size"] = {"text": said.strip(), "max_cm": wide, "diagonal": True}
        log(j, f"real size: {said.strip()} (a screen's diagonal: {wide} cm wide)")
        return j["real_size"]
    low = size_range_cm(text, cm)
    j["real_size"] = {"text": said.strip(), "max_cm": cm, **({"min_cm": low} if low and low < cm else {})}
    log(j, f"real size: {said.strip()} (longest {cm} cm" + (f", range from {low} cm)" if low and low < cm else ")"))
    return j["real_size"]


def take_file(path, dst):
    """Fix's file -> the job's own copy, without the ad card his phone editor appended and the frames it showed twice
    (adtail.py). His file is never touched. -> ([start, end] of the cut | None, frames dropped). A card that cannot be measured never blocks his clip: `deliver`
    still refuses a final that ends on black."""
    import adtail
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    if not (os.path.exists(dst) and os.path.samefile(path, dst)):      # a file already in the workdir (12-20: SameFileError)
        shutil.copy2(path, dst)
    try:
        return adtail.clean(dst)
    except (OSError, ValueError, RuntimeError) as e:
        print(f"ad card check failed on {dst}: {e}", file=sys.stderr)
        return None, 0


def long_file_line(j, k, s, got):
    """Review 12-22: two 6+4 boards came back as 10 s files (nacon both shots, arcade-dirty shot 1): his Flow length stayed at
    10 s and nobody told him. -> one line for Fix, or None.
    Omni only (Lite's length is not set); the board's current seconds (his ✏️ length change reshapes the shots first).
    nacon's extra seconds spoke shot 2's line, which shot1.txt carried in its pitch: 🧑 only, the end may run off-script."""
    if not got or got[0] not in OMNI or shot_model(s) not in OMNI or got[1] <= shot_seconds(s):
        return None
    plan, m = shot_seconds(s), got[0]
    left = [x["k"] for x in j["shots"] if x["k"] != k and x["state"] in ("pending", "packed", "regen_approved")]
    return (f"ℹ️ ช็อต {k} · {j['job']}: ไฟล์ยาว {got[1]} วิ แต่บอร์ดตั้ง {plan} วิ ({MODELS[m]} {got[1]} วิ = "
            f"{gen_credits(m, got[1])} เครดิต แทน {gen_credits(m, plan)})"
            + (" · ช่วงท้ายอาจไม่ตรงบท" if j.get("mode") == "presenter" else "")
            + (f"\nช็อต {', '.join(map(str, left))} ตั้งความยาวใน Flow ตามบอร์ดก่อนกด gen นะคะ" if left else ""))


def ingest(j, k, path, credits=None, tries=None):
    """Record Fix's file for shot k. -> the durable copy's path inside the job workdir (inbound media
    caches are pruned by age; a 📝 job can wait a day for Fix). credits: the real figure when Fix says it.
    The copy is made here and loses the editor's ad card before its length is read (cear-wipes 2026-12-14: 10 s with
    the card = logged as a 30-credit Omni render).
    Fix picks the model in his own Flow, so the file decides: its length tells Lite (7.917 s) from Omni (whole
    seconds), and the shot + its estimate follow the render (create-go-16fan 2026-12-09: planned Omni 6 + 4 s,
    rendered on Lite, logged 30 credits for a 20-credit spend)."""
    need_open(j); need_flow(j)
    s = shot(j, k)
    if s["state"] == "approved" and j["production"] == "prompt":
        log(j, f"shot {k}: Fix sent a new file for an approved shot — it replaces the old one")
    elif s["state"] in ("submitting", "submitted", "failed") and not own_file(s):
        # his own render of a shot IU had in Flow: his file wins, IU's attempt stays on record with its credits
        if s.get("attempts"):
            s["attempts"][-1]["abandoned"] = "Fix sent his own file"
        log(j, f"shot {k}: Fix sent his own file while it was {s['state']} in IU's Flow — his file is used")
    elif s["state"] not in ("pending", "packed", "regen_approved", "in_review"):
        raise Refused(f"shot {k} is {s['state']}; cannot take a file for it" + (f": his file is in already. He turned it down = `clipjob.py decide {j['job']} {k} regen` "
                      "first, then this one" if own_file(s) else ""))
    if s["state"] == "in_review" and own_file(s) and j["production"] == "prompt":
        log(j, f"shot {k}: Fix sent a new file instead of a tap — it replaces the one in review")
    elif s["state"] == "in_review":
        raise Refused(f"shot {k} already has a file in review — Fix taps 🔁 first, then sends the new one")
    n = len(s["attempts"]) + 1
    dst = os.path.join(j["workdir"], f"shot{k}_a{n}{os.path.splitext(path)[1] or '.mp4'}")
    tail, copies = take_file(path, dst) if os.path.exists(path) else (None, 0)
    if tail:
        log(j, f"shot {k}: ad card cut from Fix's file, {tail[0]:.2f}-{tail[1]:.2f} s")
    if copies:
        log(j, f"shot {k}: {copies} repeated frames dropped from Fix's file, back to 24 fps")
    got = rendered_model(dst, shot_model(s))
    line = long_file_line(j, k, s, got)
    if line:
        notify(line)
        log(j, f"shot {k}: told Fix the file is {got[1]} s, the board {shot_seconds(s)} s")
    if got and got != (shot_model(s), shot_seconds(s)):
        log(j, f"shot {k} rendered on {MODELS[got[0]]} ({got[1]} s); the plan said {MODELS[shot_model(s)]} "
               f"({shot_seconds(s)} s)")
        s["model"], s["seconds"] = got
    s["state"] = "submitted"
    # 📝: Fix renders in his own Flow, so the spend is the published rate for the shot's length (clip-log had
    # credits: null on six 📝 jobs of 11-19..22 — the board's quota line then under-counted the day)
    # tries: how many gens Fix ran in his own Flow for this file (12-10: 📝 hid every retry, so Lite vs Omni could
    # only be compared on 🤖 jobs); None = he did not say
    s["attempts"].append({"via": "prompt", "submitted_at": iso(), "file_in": dst, "source": os.path.abspath(path),
                          "model": shot_model(s), "tries": tries, **({"ad_cut": tail} if tail else {}),
                          **({"copies_cut": copies} if copies else {}), **({"credits": credits} if credits is not None
                             else {"credits": est_credits(s) * (tries or 1), "credits_est": True})})
    log(j, f"ingest shot {k}: {os.path.basename(path)} -> {os.path.basename(dst)}")
    return dst


def has_face(img):
    """Haar face in a still (facecheck.py). -> True / False / None when the check itself failed."""
    p = subprocess.run(["uv", "run", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
                        os.path.join(HERE, "facecheck.py"), img], capture_output=True, text=True)
    try:
        return bool(json.loads(p.stdout.strip().splitlines()[-1])["face"]) if p.returncode == 0 else None
    except (ValueError, IndexError, KeyError):
        return None


def shot_file(s):
    """The newest file of a shot: the reviewed one, else the last ingested attempt."""
    return s.get("file") or next((a.get("file_in") for a in reversed(s["attempts"]) if a.get("file_in")), None)


def start_frame_for(j, k, files=None):
    """Start frame for shot k = the last frame of shot k-1 (same room, light, outfit). 🧑: a last frame with no
    face is skipped for the newest earlier one that shows her (uneed-pb-1 2026-11-18: hands-only shot 2 -> a new
    woman in shot 3, three gens). No earlier face = no start frame; character chip + refs carry her.
    -> {"file": jpg|None, "from": shot|None, "faceless": [shots skipped], "unchecked": bool}"""
    files = files or {}
    res = {"file": None, "from": None, "faceless": [], "unchecked": False}
    for m in range(k - 1, 0, -1):
        src = files.get(m) or shot_file(shot(j, m))
        if not src:
            break
        lf = last_frame(src, os.path.join(j["workdir"], f"shot{m}_last.jpg"))
        if not lf:
            break
        face = has_face(lf) if j["mode"] == "presenter" else True
        if face is None:                     # the check failed: old behaviour, say so
            res["unchecked"] = True
        if face is not False:
            res.update({"file": lf, "from": m})
            return res
        res["faceless"].append(m)
    return res


def start_frame_text(j, k, sf):
    """The line that goes with shot k's start frame (or with its absence)."""
    if sf["file"]:
        note = (f" · ช็อต {', '.join(map(str, sf['faceless']))} ไม่เห็นหน้า เลยใช้ท้ายช็อต {sf['from']}"
                if sf["faceless"] else "")
        return f"เฟรมเริ่มของช็อต {k} (= เฟรมท้ายช็อต {sf['from']}{note}) · {j['job']}\nแนบเป็น start frame ตอน gen ช็อต {k}"
    who = f"ตัวละคร {j['character']} + " if j.get("character") else ""
    return (f"ช็อต {k} · {j['job']}: ไม่ต้องแนบ start frame — ช็อตก่อนหน้าไม่เห็นหน้า "
            f"(Flow จะวาดคนใหม่) แนบแค่{who}รูปสินค้า เหมือนช็อต 1")


def next_start_frame(j, k, file):
    """📝 mode: shot k's file just arrived and shot k+1 is not generated yet. -> start_frame_for(k+1) or None."""
    nxt = next((s for s in j["shots"] if s["k"] == k + 1), None)
    if not nxt or nxt["state"] not in ("pending", "packed", "regen_approved"):
        return None
    return start_frame_for(j, k + 1, {k: file})


def keep_final(label, final, cover, t=None):
    """Copy the delivered final + cover to FINALS_DIR and drop copies older than KEEP_DAYS. -> kept paths."""
    os.makedirs(FINALS_DIR, exist_ok=True)
    t = t if t is not None else now()
    for f in glob.glob(os.path.join(FINALS_DIR, "*")):
        if os.path.isfile(f) and t - os.path.getmtime(f) > KEEP_DAYS * 86400:
            os.remove(f)
    kept = []
    for src, name in ((final, label + ".mp4"), (cover, f"{label}_cover{os.path.splitext(cover)[1] or '.jpg'}")):
        kept.append(shutil.copyfile(src, os.path.join(FINALS_DIR, name)))
    return kept


def keep_ref(j):
    """The listing picture next to the kept final: the close empties the workdir 5 minutes later, and a review had nothing left to
    compare the clip with (12-26: look.py skipped all 10 jobs)."""
    ref = next((r for r in j.get("refs") or [] if os.path.exists(r)), None)
    if ref:
        shutil.copyfile(ref, os.path.join(FINALS_DIR, f"{j['job']}_ref{os.path.splitext(ref)[1] or '.jpg'}"))


# ---------------------------------------------------------------- close (🏁 tap or 5 min after deliver)
def close_keyboard(job, account=False):
    """🏁 (+ the 💳 / 🆓 row while a 📝 job's account is unanswered)."""
    return {"keyboard": [[{"text": f"{CLOSE_BTN} · {job}"}]] + ([account_row(job)] if account else []),
            "one_time_keyboard": True, "resize_keyboard": True}


def account_keyboard(job):
    return {"keyboard": [account_row(job)], "one_time_keyboard": True, "resize_keyboard": True}


def arm_close(j, t=None):
    """Called by deliver: the job closes itself CLOSE_S later unless Fix taps 🏁 first.
    The token ties the timer to THIS delivery: a reopen or a re-deliver makes an older timer a no-op."""
    t = t if t is not None else now()
    j["close"] = {"state": "pending", "due": iso(t + CLOSE_S), "due_ts": t + CLOSE_S,
                  "token": f"{(j.get('delivery') or {}).get('sha256', '')[:12]}-{int(t)}"}
    return j["close"]


def parse_close_text(text):
    m = CLOSE_RE.match((text or "").strip())
    return m.group(1) if m else None


# ---------------------------------------------------------------- 🤖 takeover (📝 job, Fix changes his mind)
def takeover_todo(j):
    """Shots Hermes would render if Fix hands Flow back. [] = no 🤖 button (not 📝, a fallback job, nothing left)."""
    if (j.get("status") != "open" or j.get("mode") not in FLOW_MODES or j.get("production") != "prompt"
            or j.get("fallback")):
        return []
    return [s["k"] for s in j["shots"] if s["state"] in ("pending", "packed", "regen_approved")]


def takeover_keyboard(j):
    if not takeover_todo(j):
        return None
    return {"keyboard": [[{"text": f"{TAKEOVER_BTN} · {j['job']}"}]], "one_time_keyboard": True,
            "resize_keyboard": True}


def takeover_cost(j, todo):
    """What 🤖 spends on these shots: his 360p plan goes back to IU's Lite on the tap (driver_model)."""
    rows = [(driver_model(shot(j, k), "auto"), shot_seconds(shot(j, k))) for k in todo]
    return sum(gen_credits(m, LITE_SECONDS if m == "lite" else sec) for m, sec in rows)


def takeover_offer_text(j):
    todo = takeover_todo(j)
    return (f"เปลี่ยนใจให้ไอยูกด Flow เองก็ได้ค่ะ: กดปุ่ม {TAKEOVER_BTN} ด้านล่าง\n"
            f"ไอยูเริ่มที่ช็อต {todo[0]} · ช็อต {', '.join(map(str, todo))} ≈{takeover_cost(j, todo)} เครดิต\n"
            "ถ้ากำลัง gen ช็อตไหนใน Flow อยู่ ส่งไฟล์ช็อตนั้นกลับมาก่อนแล้วค่อยกด (ไม่งั้นเสียเครดิตซ้ำ)")


def parse_takeover_text(text):
    m = TAKEOVER_RE.match((text or "").strip())
    return m.group(1) if m else None


def takeover(j):
    """Fix's 🤖 tap: this 📝 job becomes 🤖 for the shots left. -> {"todo": [...], "credits": N} or {"why": ...}
    (a reason Fix reads; nothing changed)."""
    if j.get("status") != "open":
        return {"why": f"งาน {j['job']} ปิดไปแล้วค่ะ"}
    if j.get("production") == "auto":
        return {"why": f"ไอยูกด Flow ให้งาน {j['job']} อยู่แล้วค่ะ"}
    if j.get("fallback"):
        return {"why": f"งาน {j['job']} สลับมาโหมด prompt เพราะ Flow ติด ({j['fallback'].get('reason', '')}) "
                       "ไอยูเลยกดต่อไม่ได้ค่ะ ฟิกส่งไฟล์มาตามเดิมนะคะ"}
    todo = takeover_todo(j)
    if not todo:
        return {"why": f"งาน {j['job']} ไม่มีช็อตเหลือให้ gen แล้วค่ะ"}
    set_production(j, "auto")
    log(j, f"🤖 takeover tap: shots {todo}")
    return {"todo": todo, "credits": takeover_cost(j, todo)}


def _under(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path.startswith(root.rstrip("/") + "/")


def _rm(path, removed):
    """-> bytes freed; 0 when the file vanished meanwhile (a tap racing the timer, the agent's own cleanup)."""
    try:
        size = os.path.getsize(path)
        os.remove(path)
    except OSError:
        return 0
    removed.append(path)
    return size


def close_cleanup(j):
    """Delete only what is provably this job's and regenerable. -> {"removed": [...], "freed": bytes}.
    Never removes a directory (a deleted cwd breaks every later terminal call, 2026-11-15) and keeps the
    revision set: shot files, scenes, plan/subs/gfx/fx, fonts, refs, board, report, the cover (a re-deliver
    needs --cover, and the cover is picked by hand, not rebuilt by a script)."""
    d = j.get("delivery") or {}
    kept = [k for k in (d.get("kept") if isinstance(d.get("kept"), list) else [])
            if k.lower().endswith(".mp4") and os.path.isfile(k)]           # the final only
    kept_sha = {}
    for k in kept:
        kept_sha.setdefault(os.path.getsize(k), set()).add(sha256(k))
    removed, freed, twins = [], 0, {}
    wd = j.get("workdir")
    if wd and os.path.isdir(wd) and _under(wd, WORK):
        for root, dirs, files in os.walk(wd):
            dirs[:] = [x for x in dirs if x != "fonts"]
            for f in files:
                p = os.path.join(root, f)
                try:
                    if os.path.islink(p) or not os.path.isfile(p):
                        continue
                    size = os.path.getsize(p)
                    if JUNK_RE.search(f) or (size in kept_sha and sha256(p) in kept_sha[size]):
                        freed += _rm(p, removed)  # the final lives on in FINALS_DIR
                    elif f.lower().endswith(".mp4"):
                        twins.setdefault(size, []).append(p)
                except OSError:
                    continue
    for dl in DOWNLOADS:
        if not os.path.isdir(dl):
            continue
        for f in os.listdir(dl):
            p = os.path.join(dl, f)
            try:
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                size = os.path.getsize(p)
                if size not in kept_sha and size not in twins:
                    continue
                h = sha256(p)
                if h in kept_sha.get(size, ()):
                    freed += _rm(p, removed)
                    continue
                twin = next((w for w in twins.get(size, []) if os.path.isfile(w) and sha256(w) == h), None)
            except OSError:
                continue
            if twin:                              # a shot download the workdir holds byte-for-byte
                for s in j.get("shots") or []:
                    if s.get("file") and os.path.abspath(s["file"]) == os.path.abspath(p):
                        s["file"] = twin          # repointed before the delete, saved with the close
                freed += _rm(p, removed)
    return {"removed": removed, "freed": freed}


def close_job(j, by):
    """-> result dict. Idempotent: a second close (tap after the timer, or the other way round) changes nothing."""
    c = j.get("close") or {}
    if c.get("state") == "closed":
        return {"job": j["job"], "already_closed": c}
    if j["status"] != "delivered":
        raise Refused(f"job {j['job']} is {j['status']}; only a delivered job is closed")
    res = close_cleanup(j)
    mb = round(res["freed"] / 1e6, 1)
    j["close"] = {"state": "closed", "at": iso(), "by": by, "freed_mb": mb,
                  "removed": [os.path.basename(p) for p in res["removed"]]}
    log(j, f"closed by {by}: {len(res['removed'])} file(s), {mb} MB")
    return {"job": j["job"], "closed": j["close"]}


def close_text(j):
    c = j["close"]
    how = "อัตโนมัติ (ไม่ได้กดใน 5 นาที)" if c["by"].startswith("auto") else "ตามที่กด"
    kept = (j.get("delivery") or {}).get("kept")
    return (f"🏁 ปิดงาน {j['job']} แล้วค่ะ · {how}\nลบไฟล์ชั่วคราว {len(c['removed'])} ไฟล์ ({c['freed_mb']} MB)"
            + (f"\nคลิป + ปกเก็บไว้ที่ clips/finals {KEEP_DAYS} วัน" if isinstance(kept, list) else "") + scene_advice(j))


def scene_advice(j):
    """The last word of every clip: is a 3D scene worth it for this product (scenefit.py). Whatever goes wrong here, the job closes."""
    try:
        import scenefit
        line = scenefit.close_advice(j)
        return f"\n\n{line}" if line else ""
    except Exception as e:  # noqa: BLE001
        print(f"(3D advice skipped: {e})", file=sys.stderr)
        return ""


def spawn_closer(j):
    """Detached sleeper: its own session, no inherited pipes, so the terminal tool returns at once and
    Hermes does not track it as a background process. A gateway restart kills it; the sweep covers that."""
    if os.environ.get("CLIPJOB_NO_TIMER"):
        return None
    os.makedirs(os.path.dirname(CLIP_LOG), exist_ok=True)
    out = open(os.path.join(os.path.dirname(CLIP_LOG), "close-timer.log"), "a")
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "close", j["job"], "--auto",
                          "--token", j["close"]["token"], "--after", str(CLOSE_S)],
                         stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                         start_new_session=True, close_fds=True, cwd="/")
    out.close()
    return p.pid


def due_closes(t=None):
    """Delivered jobs whose close is overdue (their sleeper died with a gateway restart)."""
    t = t if t is not None else now()
    out = []
    for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        if not f.endswith(".json") or f == "pacing.json":
            continue
        try:
            jj = json.load(open(os.path.join(DIR, f), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        c = jj.get("close") or {}
        if jj.get("status") == "delivered" and c.get("state") == "pending" and c.get("due_ts", 0) + CLOSE_GRACE_S < t:
            out.append(jj["job"])
    return out


def sweep_closes():
    """Runs before every clipjob command; never lets a close problem break the command itself."""
    try:
        for job in due_closes():
            j = load(job)
            close_job(j, "auto (late)"); save(j)
            notify(close_text(j))
    except Exception as e:                     # best effort by design
        print(f"close sweep skipped: {e}", file=sys.stderr)


def probe_verdict(info, telegram=True):
    """ffprobe dict -> gate. info: {w,h,dur,kbps,vcodec,has_audio}. telegram=False: IU's own download from Flow, which
    Telegram never compressed, so a low bitrate is a note, not a stop (samsung-g31h 12-17: a 🤖 Lite file at 1169 kbps
    held Fix 21 min, and IU edited MIN_KBPS live to get past it)."""
    if not info:
        return {"ok": False, "note": "ffprobe failed"}
    probs = []
    low = info.get("kbps") and info["kbps"] < MIN_KBPS and info["w"] >= MIN_W and info["h"] >= MIN_H
    if low and not telegram:
        info = {**info, "kbps": None}
    if info["dur"] <= 1.0:
        probs.append(f"สั้น {info['dur']:.1f} วิ")
    if info["w"] < MIN_W or info["h"] < MIN_H:
        probs.append(f"ความละเอียด {info['w']}x{info['h']} ต่ำกว่า 720x1280 (Telegram บีบไฟล์? ส่งแบบไฟล์แทน)")
    elif info.get("kbps") and info["kbps"] < MIN_KBPS:
        probs.append(f"bitrate {info['kbps']} kbps ต่ำ (Telegram บีบไฟล์? ส่งแบบไฟล์แทน)")
    if info["h"] and info["w"] and abs(info["w"] / info["h"] - 9 / 16) > 0.02:
        probs.append(f"สัดส่วน {info['w']}x{info['h']} ไม่ใช่ 9:16")
    res = {"ok": not probs, "dur": round(info["dur"], 2), "note": "; ".join(probs)}
    if low and not telegram:
        res["info"] = "bitrate ต่ำแต่เป็นไฟล์ที่โหลดตรงจาก Flow (ไม่ผ่าน Telegram) ไม่ใช่ปัญหา"
    return res


def cta_order_check(j, k):
    """No link line in any shot (ctarule.py, Fix 2026-12-04). Before credits / Fix's time are spent."""
    if j.get("mode") not in FLOW_MODES or os.environ.get("CTA_OK"):
        return
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    import ctarule
    text = open(path, encoding="utf-8").read()
    why = ctarule.problem(ctarule.voiceover(text)) or ctarule.gesture_problem(text)
    if not why and not os.environ.get("CLIPJOB_HOOK_OK"):
        import hookrule
        if hookrule.applies("", j.get("product") or "", j.get("mode") or ""):
            why = hookrule.prompt_problem(ctarule.voiceover(text))
    why = why or "; ".join(own_use_check(j, [("the voice line", ctarule.voiceover(text))]))
    if why:
        raise Refused(f"shot {k} ({path}): {why}. แก้ prompt แล้วสั่งใหม่ (CTA_OK=1 เฉพาะเมื่อฟิกสั่งให้มีประโยคลิงก์เอง "
                      "หรือคำที่โดนไม่ใช่การบอกลิงก์ เช่น สินค้าเป็นตะกร้า / บลิ้งค์ — บอกฟิกใน delivery)")


def _read(path):
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def shade_set(j, extra=""):
    """-> (count, shades.json data or None) for a multi-shade set (shades.py count over the title, board.txt and
    `extra`), or (None, None) when the job is not one. SHADES_OK=1 = not a set (say why in the delivery)."""
    if j.get("mode") not in FLOW_MODES or os.environ.get("SHADES_OK"):
        return None, None
    import shades
    wd = j.get("workdir") or ""
    n = shades.count(" ".join([j.get("product") or "", _read(os.path.join(wd, "board.txt")), extra]))
    if not n:
        return None, None
    path = os.path.join(wd, "shades.json")
    return n, (shades.load(path) if os.path.exists(path) else None)


def shade_why(j, n):
    return (f"{j['job']} is a {n}-shade set (moleculogy-lipmask-2: shades from memory -> Fix's render had 02 pink, "
            f"03 beige, tube 07 missing). Measure the table first: uv run --with rapidocr-onnxruntime --with numpy "
            f"--with pillow python {os.path.join(HERE, 'shades.py')} scan {j.get('workdir')}/<the set photo> --n {n} "
            f"-> shades.json + shades.jpg. SHADES_OK=1 only when it is not a set (a colour CHOICE of one item)")


def shade_board_check(j):
    """board: the 🎨 shade line (every number = its name) is on the board Fix approves, next to shades.jpg."""
    n, data = shade_set(j)
    if not n:
        return None
    if not data:
        raise Refused(shade_why(j, n))
    if len(data["shades"]) != n:
        raise Refused(f"shades.json holds {len(data['shades'])} shades, the set has {n} — re-scan with --n {n}")
    import shades
    board = _read(os.path.join(j["workdir"], "board.txt"))
    miss = [f"{s['num']}={s['name']}" for s in data["shades"] if f"{s['num']}={s['name']}" not in board]
    if miss:
        raise Refused(f"board.txt lacks the shade line ({', '.join(miss[:3])}…) — add `{shades.board_line(data['shades'])}` "
                      f"and send {j['workdir']}/shades.jpg WITH the board so Fix matches colour to number")
    return f"send {j['workdir']}/shades.jpg with the board (Fix corrects a shade: shades.py set … NN=\"name\")"


def shade_check(j, k):
    """pack / reserve: a set's shot prompt carries the SHADE COLOUR LOCK = shades.json (Fix's corrections in)."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    text = _read(path)
    if not text:
        return
    n, data = shade_set(j, text)
    if not n:
        return
    if not data:
        raise Refused(f"shot {k}: " + shade_why(j, n))
    import shades
    probs = shades.lock_problems(text, data["shades"])
    if probs:
        raise Refused(f"shot {k} ({path}): {'; '.join(probs)} — paste `python3 {os.path.join(HERE, 'shades.py')} lock "
                      f"{j['workdir']}/shades.json` into the prompt (templates/clip-prompt.md → Shade sets)")


HANDS_MODES = ("presenter", "hands")
BOARD_SHOT_RE = re.compile(r"^\s*\d+\.\s*\[", re.M)


def hands_check(j, k):
    """🧑 / ✋ shot: the per-beat hand ledger is physically possible (handsrule.py). yuedpao-cardigan-2026: one
    garment per hand, then a point at the buttons (= a third arm), and the end point left the garments floating."""
    if j.get("mode") not in HANDS_MODES:
        return
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    import handsrule
    with open(path, encoding="utf-8") as f:
        why = handsrule.problems(f.read())
    if why:
        raise Refused(f"shot {k} ({path}) hand ledger: " + " | ".join(why) + ". Fix the beats themselves first "
                      "(templates/clip-prompt.md → Hands ledger), then the ledger rows; S/handsrule.py <file> re-checks")


def gen_rate(jobs, since=None):
    """Gens per approved Flow shot by model: 🤖 = its attempts, 📝 = the tries Fix reported (unknown counted apart).
    -> {model: {"shots", "gens", "per_shot", "unknown"}}."""
    res = {}
    for j in jobs:
        if j.get("mode") not in FLOW_MODES or (since and (j.get("created") or "") < since):
            continue
        for s in j.get("shots") or []:
            at = [a for a in s.get("attempts") or [] if a.get("submitted_at")]
            if s.get("state") != "approved" or not at:
                continue
            r = res.setdefault(shot_model(s), {"shots": 0, "gens": 0, "unknown": 0})
            if all(a.get("via") == "auto" for a in at):
                r["shots"] += 1; r["gens"] += len(at)
            elif all(a.get("tries") for a in at):
                r["shots"] += 1; r["gens"] += sum(a["tries"] for a in at)
            else:
                r["unknown"] += 1
    for r in res.values():
        r["per_shot"] = round(r["gens"] / r["shots"], 2) if r["shots"] else None
    return res


def lite_action_check(j, k):
    """Veo 3.1 Lite shot: no beat where the product meets another object exactly (literule.py). 12-09/10: the
    plug-in + cable (cuktech-ad653u) and screw-in (escrewdriver-47pcs) beats failed 4 of 4 Lite takes; the
    hold-and-show retakes passed."""
    import literule
    if shot_model(shot(j, k)) != "lite" or os.environ.get(literule.OVERRIDE):
        return
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        h = literule.shot_hits(f.read())
    if h:
        raise Refused(f"shot {k} is Veo 3.1 Lite and beat(s) " + "; ".join(f"{n}: {', '.join(w)}" for n, w in h)
                      + " make the product meet another object (connect / insert / fasten / assemble) — Lite drew "
                      "that wrong on 4 of 4 takes (12-09/10). Write the beat as hold-and-show (the board's Lite line), "
                      f"or move the shot to Omni once Fix picks it (clipjob.py model {j['job']} omni --shot {k}); "
                      f"Fix asked for this beat on Lite anyway: {literule.OVERRIDE}=1")


def lite_board_check(j, model=None):
    """Board for a Lite job: its shot lines show what Lite can render (hold / show / gesture), the use beat goes on
    the ⚠️ line as the Omni option — so the clip Fix gets matches the board he approved (12-10 review)."""
    import literule
    if j.get("mode") not in FLOW_MODES or model in OMNI or os.environ.get(literule.OVERRIDE):
        return
    path = os.path.join(j["workdir"], "board.txt")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        h = literule.board_hits(f.read())
    if h:
        raise Refused(f"{path}: shot line(s) " + "; ".join(f"{n}: {', '.join(w)}" for n, w in h)
                      + " — a contact move (เสียบ / ต่อสาย / ขันสกรู / ติดตั้ง / ประกอบ …) that Veo 3.1 Lite (the "
                      "default) draws wrong. Write each shot line as the hold-and-show beat Lite renders, and put the "
                      "use beat on the ⚠️ line as the Omni option (`ถ้าเลือก Omni: <ท่าใช้งาน>`; his tap on an Omni button "
                      "takes it); the order named Omni = board --model omni (templates/storyboard.md → Lite)")


def model_advice(j):
    import literule
    wd = j.get("workdir") or ""
    refs = sorted(os.path.join(wd, f) for f in (os.listdir(wd) if os.path.isdir(wd) else [])
                  if re.match(r"ref\d+\.(?:jpe?g|png)$", f, re.I))
    return literule.advice(j.get("product") or "", refs or j.get("refs") or [])


def board_ranges(j):
    """(least, most) seconds of each shot line of board.txt: `[P 8 วิ]` = (8, 8), `[P 8–10 วิ]` = (8, 10). [] = no board, or a shot line
    without a length."""
    try:
        with open(os.path.join(j["workdir"], "board.txt"), encoding="utf-8") as f:
            found = [BOARD_SECS_RE.search(ln) for ln in f.read().splitlines() if BOARD_SHOT_RE.match(ln)]
    except (OSError, KeyError, TypeError):
        return []
    return [(int(m.group(1)), int(m.group(2) or m.group(1))) for m in found] if found and all(found) else []


def board_seconds(j):
    """The seconds each shot line of board.txt promises (`1. [P 8 วิ]`; `8–10 วิ` = 8)."""
    return [a for a, _ in board_ranges(j)]


def passed_ranges(j):
    """The lengths of the board Fix was sent: kept at the stamp, so a later edit of board.txt moves nothing. Older jobs have only the file."""
    return [tuple(r) for r in (j.get("board") or {}).get("ranges") or []] or board_ranges(j)


def typed_seconds(j):
    """Every length Fix typed since the board went to him."""
    import orderread
    at = (j.get("board") or {}).get("sent")
    return {int(n) for _, t in (job_words(j, _epoch(at)) if at else []) for n in orderread.SECS_RE.findall(t)}


LONGER = "Another length is his call: he types it himself, or a new board goes to him (`clipjob.py board`). An edit of board.txt changes nothing here"


def new_length_check(j, seconds, shots, model):
    """`new --seconds` is the board he passed, or nothing. hanse-uv-10 and bimosonic-10 2027-01-01: board 6+4 วิ ≈10 เครดิต, IU typed
    `--seconds 10 --shots 2` = 10 s EACH, and he rendered 20 s for 20 credits."""
    board = passed_ranges(j)
    if not seconds or not board or model == "lite":
        return
    secs, lines = parse_seconds(seconds, shots, model or "omni"), "+".join(str(a) if a == b else f"{a}-{b}" for a, b in board)
    if len(secs) == len(board) and all(a <= s <= b for s, (a, b) in zip(secs, board)):
        return
    if (said := typed_seconds(j)) and (sum(secs) in said or len(secs) == len(board) and all(a <= s <= b or s in said for s, (a, b) in zip(secs, board))):
        return
    raise Refused(f"--seconds {seconds} --shots {shots} opens {'+'.join(map(str, secs))} = {sum(secs)} s, and the board Fix passed says {lines} s. --seconds is the "
                  "length of EACH shot, not of the clip. Leave it out: `new` takes the lengths from that board. " + LONGER)


def shot_length_check(j, k):
    """pack / reserve: nothing is rendered longer than the board he passed, unless he typed that length after it. Lite has one length only."""
    board, s = passed_ranges(j), shot(j, k)
    if not board or shot_model(s) not in OMNI:
        return
    sec, n = shot_seconds(s), len(board)
    if len(all_shots(j)) == n:
        if sec <= board[k - 1][1]:
            return
        over = f"shot {k} is set to {sec} s, its line on the board says {board[k - 1][1]} s"
    else:                                                    # reshaped: another number of shots, so the clip as a whole
        total = sum(shot_seconds(x) for x in j["shots"] if not x["attempts"] or x is s)        # a file he sent has its own length
        if total <= sum(b for _, b in board):
            return
        over = f"the {len(j['shots'])} shots are {total} s, the board says {sum(b for _, b in board)} s"
    if typed_seconds(j) & {sec, sum(shot_seconds(x) for x in j["shots"])}:
        return
    cost = gen_credits(shot_model(s), sec)
    raise Refused(f"{over}: Fix passed that length and its price, this one costs {cost} credits a gen (hanse-uv-10 01-01: 6+4 s came out as 20 s). "
                  + ("Set it back: " + (f"`clipjob.py reshape {j['job']} --shots {n} --seconds {','.join(str(a) for a, _ in board)}`"
                                        if not any(x["attempts"] for x in j["shots"]) else
                                        f"`clipjob.py model {j['job']} {shot_model(s)} --shot {k} --seconds {board[min(k, n) - 1][0]}`"))
                  + ", then `shots` again. " + LONGER)


def named_seconds(j):
    """Every clip length Fix wrote for this job: the order's, then any he typed later («เปลี่ยนเป็นแบบคลิปมือ 15 วินาทีให้หน่อย»)."""
    import orderread
    first = (j.get("order") or {}).get("seconds")
    said = [t for _, t in job_words(j, _epoch(j["created"]))] if j.get("created") else []
    said.append(orderread.tail(order_text(j.get("link"))))
    return [*([int(first)] if first else []), *(int(n) for t in said for n in orderread.SECS_RE.findall(t))]


def length_gap(j, total):
    """The ordered seconds when a clip of `total` s is a length he never named, else None. An odd order may land 1 s off (Flow's
    buttons are even)."""
    first = (j.get("order") or {}).get("seconds")
    if not first or any(total == n or (n % 2 and abs(total - n) == 1) for n in named_seconds(j)):
        return None
    return int(first)


def length_board_check(j):
    """The shot lines add up to the length he ordered. tiger-balm-plaster and moft-movas 2026-12-27: `intake` printed «10 s — do NOT ask»,
    both boards said 8 วิ and both passed (Fix: «บอกทำคลิป 10 วิ ทำไม storyboard ออกมา 8 วิ»). Lite renders 8 s a shot, so an order that
    names Lite, or a squat case in a hand, gets the nearest multiple of 8."""
    secs = board_seconds(j)
    if j.get("mode") not in FLOW_MODES or not secs or os.environ.get("ORDER_LEN_OK"):
        return
    total = sum(secs)
    want = length_gap(j, total)
    if want is None:
        return
    if total % LITE_SECONDS == 0 and abs(total - want) < LITE_SECONDS and (
            (j.get("order") or {}).get("model") == "lite" or squat_hold(j)):
        return
    raise Refused(f"{os.path.join(j['workdir'], 'board.txt')}: the shot lines add up to {total} s, Fix ordered {want} s. Write the board for {want} s "
                  "(10 s = one 10 s Omni shot, or 6+4 for ✋), refit the พากย์ with `vofit --seconds`, and put the same total on the title and 📊 lines. "
                  "A shorter clip is his call, never yours (ORDER_LEN_OK=1 only when he asked for this length in words the job cannot see)")


def plan_seconds(j, n):
    """Per-shot seconds the board question prices: the job's shots, else board.txt's shot lines, else the order's
    length on every shot, else 8 each."""
    if j.get("shots") and len(j["shots"]) == n:
        return [s.get("seconds") or LITE_SECONDS for s in j["shots"]]
    secs = board_seconds(j)
    if len(secs) == n:
        return secs
    named = (j.get("order") or {}).get("seconds")
    return [int(named) if named and SHOT_MIN <= int(named) <= SHOT_SECONDS else LITE_SECONDS] * n


def board_shots(j):
    """How many shots the board sells: the job's, else the count on its 📊 line."""
    if j.get("shots"):
        return len(j["shots"])
    try:
        with open(os.path.join(j["workdir"], "board.txt"), encoding="utf-8") as f:
            m = re.search(r"📊[^\n]*?(\d+)\s*ช็อต", f.read())
        return int(m.group(1)) if m else 1
    except OSError:
        return 1


DRIVER_FIX, DRIVER_IU = "ฟิกกดเอง 📝", "ให้ไอยูกด 🤖"


def approval_question(j, model=None, adv=None):
    """THE question of a Flow job (Fix 2026-12-14: "ด่านตรวจให้ confirm หลายรอบเกินไป งานไม่ flow"): approve + who runs
    Flow + the model, in one tap ("ขอเพิ่ม choice ผ่าน กดเอง กับให้ไอยูกด มีทั้ง 2 model"). Hermes shows 4 choices at most,
    so a change / cancel is typed behind ✏️ Other. `model` = one he named in the order: it stands first."""
    n = board_shots(j)
    secs = plan_seconds(j, n)
    both = ["omni" if model == "omni" else "omni360", "lite"]
    if model == "lite":
        both.reverse()
    # 12-17 review: the buttons priced n x 8 s whatever the board said (4 orders of 9-10 s); Omni prices the board's
    # real seconds. Fix 12-17: "a เอาออกเลย" = a board with a shot over 8 s has no Lite button (Lite renders 8 s).
    # Every other board keeps Lite (the policy-refusal fallback, Fix 12-15); typed "Lite" behind ✏️ still opens 8 s
    longer = any(x > LITE_SECONDS for x in secs)
    if longer:
        both = [m for m in both if m != "lite"]
    squat = squat_hold(j) if not longer else None
    if squat:
        both = ["lite"]
    name = {"lite": "Lite", "omni": "Omni 720p", "omni360": "Omni 360p"}
    cr = lambda m: sum(gen_credits(m, x) for x in secs)                                    # noqa: E731
    warn = ""
    if (adv or {}).get("recommend") == "omni" and not longer:
        warn = " (ของทรงแข็ง/ชิ้นเล็ก Lite อาจวาดเพี้ยน)"
    if squat:
        warn = " (เคสทรงป้อม ถือในมือได้เฉพาะ Lite · อยากได้ Omni = แบบ graphic ล้วน ไม่มีคนถือ)"
    if ordered := length_gap(j, sum(secs)):
        warn += f" (สั่ง {ordered} วิ · บอร์ดนี้ {sum(secs)} วิ)"
    sw = j.get("switched") or {}
    if sw.get("to"):
        warn += f"\n(เปลี่ยนจาก {MODE_TH.get(sw['from'], sw['from'])} เป็น {MODE_TH[sw['to']]} ตามที่บอกค่ะ)"
    elif sw.get("from") == "gameplay":
        warn += (f"\n(เดิมสั่ง 🎬 · ใช้ฟุตเทจทางการไม่ได้: {sw['why'][:90]} เลยเปลี่ยนเป็นพรีเซนเตอร์ · "
                 "อยากได้แบบมือ+สินค้า ✋ แทน: กด ✏️ Other แล้วพิมพ์ \"มือ\")")
    title = j["job"] if CJK_RE.search(j.get("product") or "") else (j.get("product") or j["job"])[:60]
    line = credit_question_line([(name[m], cr(m)) for m in both])[0]
    return {"question": f"บอร์ด {title} · {n} ช็อต {sum(secs)} วิ ผ่านไหมคะ{warn}\n" + (line + "\n" if line else "") +
                        "แก้ / ยกเลิก: กด ✏️ Other แล้วพิมพ์บอกได้เลยค่ะ",
            "choices": [f"ผ่าน + {who} ({name[m]} ≈{cr(m)} เครดิต)" for who in (DRIVER_FIX, DRIVER_IU) for m in both]}


def model_of(answer, named=None):
    """The model his board answer names, or None (none, or both). A bare "omni" = the Omni on the buttons."""
    t = (answer or "").lower()
    lite, omni = re.search(r"(?<![a-z])lite(?![a-z])", t), "omni" in t or re.search(r"360\s*p", t)
    if bool(lite) == bool(omni):
        return None
    return "lite" if lite else "omni" if "720" in t or (named == "omni" and "360" not in t) else "omni360"


def driver_of(answer):
    """Who runs Flow, read from his answer to the board. -> "prompt" / "auto" / None (he did not say)."""
    t = (answer or "").removeprefix("clarify: ")
    his = "📝" in t or bool(turngate.TAKE_RE.search(t))
    ius = "🤖" in t or (not his and bool(turngate.GIVE_RE.search(t)))
    return "prompt" if his and not ius else "auto" if ius and not his else None


def showcase_board_check(j):
    """📦 board: the stage and the camera moves stand on it (showcase.py), so the show is what he approves. Fix 12-19."""
    import showcase
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") != "product" or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        probs = showcase.board_problems(f.read())
    if probs:
        raise Refused(f"{path}: a 📦 board is a product show (Fix 2026-12-19 «ขอแบบอลังกว่าเดิม»): " + "; ".join(probs)
                      + ". Write the shot line as stage + light + camera, e.g. `สินค้าบนแท่นกลมเงา ฉากหลังไล่สีม่วง-ฟ้าสด แสงขอบสองสี "
                      "ประกายลอย · กล้องพุ่งเข้า → โคจร 45° → มาโครที่ <จุดขาย> → จบเต็มเฟรม` (references/product-mode.md → The show; "
                      f"{showcase.OVERRIDE}=1 only when his order asks for a plain / calm look)")


def insert_says(j):
    """What this clip calls the product itself: the job's product name, then the board's own words."""
    board = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    return j.get("product"), "\n".join([*boardread.drawn(board), *boardread.voice(board)])


def insert_offer(j):
    import insert3d
    return insert3d.offer(order_title(j), j.get("mode"), j.get("product") or "", says=insert_says(j))


def insert_word(j):
    """Fix's last word on the 3D insert of this clip ("no" / "yes" / None), read off his messages and taps. The words of a share are the
    seller's. job_words ends at his next order, so it is read from the last steps of the job too (as drop_shot does)."""
    import insert3d
    since = [job_start(j), *(_epoch(e["ts"]) for e in j.get("events") or [] if re.match(r"board sent|packed shots|ready shot|delivered|reopened", e["msg"]))]
    his = board_replies(min(since), cut=4000, j=j) or []                          # one read of state.db, not one per step
    rows = {(ts, own_words(t)) for a in since for ts, t in job_words(j, a, his)}
    return insert3d.his_word([t for _, t in sorted(rows)])


INSERT_NO_HOW = ("Fix wants the clip without it = his own words or tap say so («ตัดท่อน 3D ออก»), they are read by themselves; INSERT_OK no longer opens this. "
                 "`make` refuses or fails twice = ONE `clarify` before deliver: why it fails, «ตัดท่อน 3D ออก ส่งเลย» / «รอท่อน 3D»")


def insert_board_check(j):
    """A CPU / power supply / power bank / M.2 SSD / monitor / USB charger / graphics card / hard drive / electric drill / electric fan / hair dryer or vacuum / smartwatch / game console / notebook clip carries the 5-6 s 3D insert (Fix 2026-12-24 «ทำเป็นท่อนแทรก 5-6 วิในคลิปรีวิวได้เลย»), and
    the board says so (🧊 line) before he approves the length. -> the offer for the check's output, or None."""
    import insert3d
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") not in FLOW_MODES or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        text = f.read()
    said, asks = insert3d.BOARD_RE.findall(text), insert3d.ASK_RE.search(text)
    o = insert_offer(j)
    if insert_word(j) == "no":
        return o
    if (said or asks) and not o:
        raise Refused(f"{path} speaks of a 3D insert (🧊), and no scene fits this product ({insert3d.FITS}): take the line out")
    if o and o["ready"] and not said:
        raise Refused(f"{path}: this product gets the 5-6 s 3D insert, add this line under ✂️ ตัดต่อ, its two spoken phrases included "
                      f"({'she says them in the middle of one shot: same words in its พากย์' if j.get('mode') == 'presenter' else 'they are the voice over the insert'}, "
                      f"references/insert3d.md): {o['board_line']}. {INSERT_NO_HOW}")
    if said and asks:
        raise Refused(f"{path} has both the 🧊 line and the 🧊❓ question: keep the one that is true")
    if o and not o["ready"] and not said and not asks:
        n = o["missing"][0]
        raise Refused(f"{path}: this product can have the 3D insert and its {n} is not in the title. Look for it on the listing photos: found = "
                      f"`insert3d.py offer {j.get('job')} --fact {n}=<number>` gives the 🧊 line (references/insert3d.md). Not there = Fix decides, "
                      f"add this line under ✂️ ตัดต่อ and go on, the board does not wait for it: {o['ask_line']}")
    if said and not (j.get("mode") != "presenter" and boardread.silent(text)):           # a silent ✋ board has its own gate (words_board_check)
        import insertvoice
        if probs := insertvoice.board_problems(text, o["scene"], o["facts"] if o["ready"] else None, j["mode"]):
            raise Refused(f"{path}: {'; '.join(probs)}. {INSERT_NO_HOW}")
    return o


def insert_spec_problems(j, spec):
    """`shots`: 🧑 says her lines in the Flow clip, so the words over the 3D insert are in the prompt or the insert is lost (dewalit 2026-12-30)."""
    import insert3d
    text = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    if j.get("mode") != "presenter" or not insert3d.BOARD_RE.search(text) or insert_word(j) == "no":
        return []
    import insertvoice
    return insertvoice.spec_problems(text, spec)


def insert_problems(j, report):
    """deliver: he approved a board with the 🧊 line, or said yes to its 🧊❓, so the clip has the insert. asus-x870e-dark-hero 2026-12-29: he tapped
    «ใส่พากย์ไทย + ซับ + แทรก 3D», `make` refused, and the clip went out without it six minutes later on INSERT_OK=1: he found out by watching it."""
    import insert3d
    if report.get("insert3d"):
        return []
    text = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    said, asked = insert3d.BOARD_RE.search(text), insert3d.ASK_RE.search(text)
    word = insert_word(j) if said or asked else None
    if word == "no" or not (said or asked and word == "yes"):
        return []
    return [f"the board Fix approved has the 3D insert (🧊) and this build has none: insert3d.py make, then build plan_3d.json (references/insert3d.md). {INSERT_NO_HOW}"]


def board_hands_check(j):
    """🧑 / ✋ board: every shot line carries its hand plan (มือ: ซ้าย … / ขวา … · สินค้า …) so Fix sees it before
    he approves. Read from <workdir>/board.txt — the file the board was sent from (house-rules)."""
    if j.get("mode") not in HANDS_MODES:
        return
    path = os.path.join(j["workdir"], "board.txt")
    if not os.path.exists(path):
        raise Refused(f"save the board you sent as {path} first (house-rules: a board goes out from its file)")
    with open(path, encoding="utf-8") as f:
        lines = [ln for ln in f.read().splitlines() if BOARD_SHOT_RE.match(ln)]
    bad = [ln.split("]")[0].strip() + "]" for ln in lines if "มือ:" not in ln]
    if not lines or bad:
        raise Refused(f"{path}: {', '.join(bad) or 'no shot line'} without 'มือ: ซ้าย <…> / ขวา <…> · สินค้า <อยู่ไหน>' — "
                      "every 🧑/✋ shot line shows each hand per beat and where the product is at the end, never a "
                      "hand that holds AND points, never a product with no hand or surface under it "
                      "(templates/storyboard.md → Hand plan). Fix the board, re-send it, then run board again")


def lift_board_check(j):
    """🧑 / ✋ board: no shot line picks the product up in a set full of its kind (liftrule.py). Checked on the board,
    not only in shots.json, so the clip still matches the line Fix approved."""
    import liftrule
    if j.get("mode") not in FLOW_MODES:
        return
    path = os.path.join(j["workdir"], "board.txt")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    why = [w for w in (liftrule.board_why(text) if j["mode"] in HANDS_MODES and not os.environ.get(liftrule.OVERRIDE) else "",
                       "" if os.environ.get(liftrule.LID_OVERRIDE) else liftrule.lid_board_why(text, j.get("product") or ""),
                       liftrule.flip_board_why(text) if j["mode"] in HANDS_MODES and not os.environ.get(
                           liftrule.FLIP_OVERRIDE) else "")
           if w]
    if why:
        raise Refused(f"{path}: " + "; ".join(why))


SQUAT_CASE = 0.65            # w/h on the ref; a plain slab phone case measures ~0.5
SQUAT_OVERRIDE = "SQUAT_OK"
SQUAT_WHY = ("in a hand Omni draws a tall phone whatever the prompt says (caspace-duo 12-18: 5 hand-held gens ≈0.5 on a 0.73 "
             "case; the product-only gen passed)")


# models that fold. A «เคสฝาพับ» / flip cover is a wallet case for an ordinary phone, "Slimcase Duo" a brand's line, Pocket Duo a console
FOLDABLE_RE = re.compile(r"iphone\s*duo(?![a-z])|iphone\s*fold(?![a-z]|\s*(?:case|cover|stand|wallet))|(?<![a-z])z\s*-?\s*(?:tri\s*-?\s*)?(?:fold|flip)|galaxy\s*(?:tri\s*-?\s*)?(?:fold|flip)(?![a-z]|\s*(?:case|cover))|"
                         r"pixel\s*\d*\s*(?:pro\s*)?fold|(?<![a-z])find\s*n\s*\d|magic\s*v\s*(?:flip|\d)|mate\s*xt?\s*\d|pura\s*x(?![a-z])|(?<![a-z])razr|"
                         r"(?<![a-z])x\s*(?:fold|flip)\s*\d|mix\s*(?:fold|flip)|จอพับ", re.I)


def foldable_case(j):
    """The foldable a case is made for, read off the listing title or the product name; None = another product."""
    import shotbuild
    for t in (j.get("product") or "", order_title(j)):          # the second one reads the chat: only when the first says nothing
        if shotbuild.DEVICE_CASE_RE.search(t) and (m := FOLDABLE_RE.search(t)):
            return m.group()
    return None


def squat_hold(j):
    """The ref's w/h when this is a squat phone / tablet case (iPhone Duo, Fold) on a hand-held board (🧑 / ✋), else
    None. Fix 2026-12-18: "แบบแคบลง Omni 360p บังคับ graphic ล้วน Lite ถือได้" — Omni = 📦 product only, a hand-held
    shot = Veo Lite (hybrid, standout, zfold8 shipped that way). A ref that cannot be measured (an ad card: moft 12-27, 16
    credits of Omni for nothing) = the model name, when the title says foldable (Fix 2026-12-28 «เคสจอพับใช้ Lite ได้เลย»)."""
    if j.get("mode") not in HANDS_MODES or os.environ.get(SQUAT_OVERRIDE):
        return None
    sys.path.insert(0, HERE)
    import shotbuild
    a = (ref_shape(j, shotbuild) or {}).get("aspect")
    return (a if a >= SQUAT_CASE else None) if a else foldable_case(j)


def squat_refusal(a):
    how = f"its title says {a}, no picture shows its outline" if isinstance(a, str) else f"ref w/h ≈ {a:.2f}"
    return (f"a squat phone / tablet case ({how}) is hand-held on Veo Lite only: {SQUAT_WHY}. Omni = a 📦 "
            "board, product only, no hands and no presenter in any Flow shot (`board --mode product`); hand-held = Lite, "
            f"8 s shots. {SQUAT_OVERRIDE}=1 only when Fix asks for hand-held Omni after hearing this")


def squat_board_check(j, model=None):
    """A hand-held board of a squat case cannot be an Omni one: the order / --model names Omni, or a shot is longer
    than Lite renders (its only buttons would be Omni)."""
    a = squat_hold(j)
    if a and (model in OMNI or any(x > LITE_SECONDS for x in plan_seconds(j, board_shots(j)))):
        raise Refused(squat_refusal(a))


def squat_model_check(j, k):
    """The last stop before a render (`pack` / `reserve`), whatever set the model."""
    if shot_model(shot(j, k)) in OMNI and (a := squat_hold(j)):
        raise Refused(f"shot {k} is on {MODELS[shot_model(shot(j, k))]}: {squat_refusal(a)}. To keep the board: "
                      f"clipjob.py model {j['job']} lite")


def recipe_uses(exclude=None):
    """[(iso time, recipe id)] of every board stamped with --recipe (another job's only when `exclude` names this one)."""
    out = []
    for p in glob.glob(os.path.join(DIR, "*.json")):
        o = read_dict(p)
        if o.get("job") and o["job"] != exclude:
            out += [(r["at"], r["id"]) for r in (o.get("board") or {}).get("recipes") or [] if r.get("at") and r.get("id")]
    return out


def recent_hand_boards(j, n=3):
    """[(job, board text)] of the last n other ✋ jobs with a stamped board, newest first."""
    rows = sorted((o for o in job_records({j["job"]}) if o.get("mode") == "hands" and (o.get("board") or {}).get("sent")
                   and o["job"] != j.get("twin")), key=lambda o: o["board"]["sent"], reverse=True)
    out = []
    for o in rows:
        try:
            with open(os.path.join(o.get("workdir") or "", "board.txt"), encoding="utf-8") as f:
                out.append((o["job"], f.read()))
        except OSError:
            continue
        if len(out) == n:
            break
    return out


def recipe_said(j):
    """The recipe Fix's own words ask for (orderread.look_word: his order, then what he wrote or tapped since), else None."""
    if j.get("mode") not in (None, "presenter"):
        return None
    import orderread
    was = (j.get("order") or {}).get("recipe")
    for _, txt in job_words(j, _epoch(j["created"])):
        was = orderread.look_word(txt, was)
    return was


def recipe_board_check(j, rid):
    """🧑 / ✋ board: a story recipe, a camera move on every shot line, a post-trick line (recipe.py, Fix 2026-12-21:
    «อยากให้ storyboard มีความสร้างสรรค์ขึ้น ไม่ใช่แค่ถือสินค้าพูดเฉยๆ», IU picks, no question)."""
    if j.get("mode") not in HANDS_MODES:
        return
    path = os.path.join(j["workdir"], "board.txt")
    if not os.path.exists(path):
        return
    import recipe
    with open(path, encoding="utf-8") as f:
        text = f.read()
    _, recent = recipe.pick(j["mode"], recipe_uses(exclude=j["job"]), j.get("cast"))
    probs = recipe.board_problems(text, rid, j["mode"], () if os.environ.get(recipe.OVERRIDE) else recent)
    if cp := recipe.cast_problem(rid, j.get("cast")):
        probs.append(cp)
    if recipe.UGC in (rid, said := recipe_said(j)) and rid != said and not os.environ.get(recipe.OVERRIDE):
        probs.append(f"Fix asked for the home-review look: `clipjob.py pick-recipe {j['job']}` gives {said}" if said else
                     f"{rid} ({recipe.RECIPES[rid]['th']}) runs only when Fix asks for it («รีวิวถ่ายเอง» / UGC): take the one `pick-recipe` prints")
        if said:
            probs[-1] += f" (he picked {rid} himself after that: {recipe.OVERRIDE}=1)"
    if rid == "rc-8" and not os.environ.get(recipe.OVERRIDE):
        probs += recipe.standing_board_problems(text, recent_hand_boards(j))
    if os.environ.get(recipe.OVERRIDE):
        probs = [p for p in probs if "every shot is" not in p and "is a home review" not in p]
    if probs:
        raise Refused(f"{path}: " + "; ".join(probs) + ". Fix the board (templates/storyboard.md → Recipe), then run board again")


def recent_boards(j, n):
    """[(job, board text)] of the last n clips whose board went out before this job's first one, newest first: not cancelled, not its twin,
    not the same product (a rerun keeps its own words)."""
    def product(o):
        return link_key(o.get("link")) or "n:" + (o.get("product") or o["job"]).lower()
    first = next((h["at"] for h in (j.get("board") or {}).get("hooks") or [] if h.get("at")), None)
    rows = sorted((o for o in job_records({j["job"]}) if o.get("mode") in FLOW_MODES and o.get("status") != "cancelled"
                   and (sent := (o.get("board") or {}).get("sent")) and (not first or _epoch(sent) < _epoch(first))
                   and o["job"] != j.get("twin") and o.get("twin") != j["job"] and product(o) != product(j)),
                  key=lambda o: _epoch(o["board"]["sent"]), reverse=True)
    return [(o["job"], text) for o in rows[:n] if (text := _read(os.path.join(o.get("workdir") or "", "board.txt")))]


def words_board_check(j):
    """Review 12-25: a voice line no gate can read (boardread), shoes held by her face (footrule), a headline or a close the last clips had
    (repeatrule)."""
    path = os.path.join(j["workdir"], "board.txt")
    if j.get("mode") not in FLOW_MODES or not os.path.exists(path):
        return
    import footrule
    import repeatrule
    text = _read(path)
    probs = boardread.unread(text, j["mode"])
    if j["mode"] == "hands" and boardread.silent(text) and not kit.said_silent([own_words(t) for _, t in job_words(j, job_start(j))]):
        probs.append("no shot has a voice line, and Fix ordered no silent clip: a ✋ clip is spoken over in post, so he approves its words here. Write "
                     "`— พากย์: \"<the exact Thai line>\"` on the shot lines (3 boards on 12-29 went out silent; one shot without speech among others is fine)")
    if j["mode"] == "presenter" and not os.environ.get(footrule.OVERRIDE):
        probs += footrule.board_problems(text, j.get("product"))
    import claimrule
    import heldrule
    import orderact
    if j["mode"] == "presenter" and not os.environ.get(heldrule.OVERRIDE):
        probs += heldrule.board_problems(text)
    if not os.environ.get(orderact.OVERRIDE):
        probs += orderact.problems((j.get("order") or {}).get("acts"), text)
    if not os.environ.get(claimrule.OVERRIDE):
        probs += claimrule.inbuilt_problems(f"{order_title(j)} {j.get('product') or ''}", [*boardread.voice(text), *boardread.drawn(text)])
    probs += claimrule.health_problems(order_title(j), [("the board", text)])
    probs += own_use_check(j, [("the board's first line", text.strip().split("\n")[0]), *(("the voice line", x) for x in boardread.voice(text)),
                               *(("graphics", x) for x in boardread.drawn(text))])
    if not os.environ.get(repeatrule.OVERRIDE):
        probs += repeatrule.problems(text, recent_boards(j, repeatrule.WINDOW))
    if probs:
        raise Refused(f"{path}: " + "; ".join(probs))


def his_typed(j):
    """What Fix typed for this clip: the message with its link, then his words up to his next order. Never a button or the seller's share text."""
    key, start = link_key(j.get("link")), job_start(j)
    rows = board_replies(start - 2 * 86400, cut=4000, j=j) or []
    return [own_words(t) for ts, t in [*(r for r in rows if r[0] <= start and key and key in r[1]), *job_words(j, start, rows)] if not t.startswith("clarify: ")]


def own_use_check(j, texts):
    """hookrule.own_use_problems; state.db is read only when something says so."""
    import hookrule
    return hookrule.own_use_problems(texts, his_typed(j)) if any(hookrule.own_use(t) for _, t in texts) else []


def own_use_deliver_problems(j, a, gfx):
    """Everything that can still be changed: the words of the post, the cover, the graphics, a voice made in post. A line Flow spoke is paid: the board
    and the shot prompt are where it is caught."""
    texts = [("caption", a.caption), ("post hook", a.post_hook), ("comment", a.comment), ("cover", cover_words(a.cover)), *(("graphics", x) for x in _texts(gfx))]
    if j.get("mode") != "presenter":
        texts += [("voice", x.get("say")) for x in read_dict(os.path.join(j.get("workdir") or "", "vo_plan.json")).get("phrases") or [] if isinstance(x, dict)]
    return own_use_check(j, [(w, x) for w, x in texts if x])


def hook_board_check(j, hook_id=""):
    """Product hooks open on the buyer's problem (hookrule.py, Fix 2026-12-12): a `😣 ปัญหาลูกค้า:` line on the board,
    no personal-use claim in any พากย์, no retired stock opener. Game / 🎬 footage boards are skipped."""
    if j.get("mode") not in FLOW_MODES or os.environ.get("CLIPJOB_HOOK_OK"):
        return
    path = os.path.join(j["workdir"], "board.txt")
    if not os.path.exists(path):
        return
    import hookrule
    with open(path, encoding="utf-8") as f:
        probs = hookrule.problems(f.read(), hook_id or "", j.get("product") or "", j.get("mode") or "")
    if probs:
        raise Refused(f"{path}: " + "; ".join(probs) + ". Fix 2026-12-12: \"อยากให้ hook พูดถึงปัญหาของลูกค้าที่จะต้องการ"
                      "สินค้าเรามากกว่า\". Fix the board, re-send it, then run "
                      "board again (CLIPJOB_HOOK_OK=1 only when Fix wrote that line himself — say so in the job note)")


# ---------------------------------------------------------------- mother + child cast (references/kids-mode.md)
# Fix 2026-12-08: a kids' product used WITH a child (stroller, car seat, high chair, toys, kids' clothes) needs a
# mother and her child in the clip. The mother is the roster chip (pick-character, she speaks every line); the
# child has no chip and no photo (a real child's picture is never a reference): one recorded look line, copied
# word-for-word into every shot so chained shots keep one child. Unproven on a real order.
CASTS = ("family",)
KID_AGE_RE = re.compile(r"\d+\s*(?:[-–]\s*\d+\s*)?-?\s*(?:years?|yrs?|months?)\b", re.I)
THAI_RE = re.compile(r"[\u0E00-\u0E7F]")   # a Thai line outside the quoted VO = text Flow paints (presenter-rules 11-05)
# skin / medicine / toilet products: no child in frame (bare skin, body care, medical claims) -> a solo presenter
NO_CHILD_RE = re.compile(r"\b(?:bath|baths|bathing|wash|shampoo|soap|lotion|cream|oil|powder|diapers?|nappy|nappies|"
                         r"wipes?|swaddles?|swim\w*|potty|underwear|nasal|medicine|syrup|vitamins?)\b|"
                         r"อาบน้ำ|สบู่|แชมพู|ยาสระ|โลชั่น|ครีม|น้ำมัน|แป้ง|ผ้าอ้อม|แพมเพิส|ทิชชู่เปียก|ห่อตัว|"
                         r"ว่ายน้ำ|กระโถน|ชุดชั้นใน|กางเกงใน|พ่นจมูก|ยาน้ำ|ยาแก้|ยาลด|วิตามิน|อาหารเสริม", re.I)
KID_SILENT_RE = re.compile(r"\bchild (?:does not|doesn't|never) speaks?\b|เด็กไม่พูด", re.I)


def cast_new_check(mode, product, cast, kid):
    if not cast:
        if kid:
            raise Refused("--kid goes with --cast family")
        return
    if cast not in CASTS:
        raise Refused(f"--cast must be one of {CASTS}")
    if mode != "presenter":
        raise Refused("--cast family is a 🧑 presenter clip (the mother is the roster chip): --mode presenter")
    if kid and THAI_RE.search(kid):
        raise Refused("--kid in English only: it sits outside the quoted voiceover, and Flow paints a Thai prompt line "
                      "on screen, garbled (presenter-rules 2026-11-05) — e.g. 'a 3-year-old Thai boy, short black hair, "
                      "dinosaur t-shirt'")
    if not kid or not KID_AGE_RE.search(kid) or len(kid) > 220:
        raise Refused("--cast family needs --kid \"<one look line: age as N-year-old / N-month-old, hair, "
                      "everyday outfit>\" (≤220 chars) — Flow draws a generic 'a child' as a different child every shot")
    if NO_CHILD_RE.search(product or "") and not os.environ.get("CLIPJOB_CAST_OK"):
        raise Refused(f"no child in frame for this product ({NO_CHILD_RE.search(product).group(0)!r}: bath / skin / "
                      "diaper / medicine): run a solo presenter (no --cast). Fix asked for the child anyway: "
                      "CLIPJOB_CAST_OK=1 and keep the child fully clothed (references/kids-mode.md)")


def cast_check(j, k):
    """Family cast shot: the child's recorded look verbatim (one child across chained shots) and a silent child."""
    if j.get("cast") != "family" or (shot(j, k).get("card") or {}).get("minors") or shot(j, k).get("no_child"):
        return                                  # Flow refused the child in this shot: minors_check wants it out
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    txt = open(path, encoding="utf-8").read()
    probs = []
    if j.get("kid") and j["kid"] not in txt:
        probs.append(f"the child's look line is not in it word-for-word ({j['kid'][:60]}…)")
    if not KID_SILENT_RE.search(txt):
        probs.append("no 'The child does not speak' line (Flow pads a short script by making someone talk)")
    if probs:
        raise Refused(f"shot {k} ({path}) family cast: " + "; ".join(probs) + " — references/kids-mode.md → Prompt")


def name_check(j, k):
    """No Thai nickname (or the roster name) in the prompt outside the quoted voiceover: Flow draws it as text."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    bare = QUOTED_RE.sub("", open(path, encoding="utf-8").read())
    hits = set(NAME_RE.findall(bare))
    if (name := no_character(j.get("character"))) and name in bare:
        hits.add(name)
    if hits:
        raise Refused(f"shot {k} ({path}) names {', '.join(sorted(hits))} — Flow paints a name it reads in the prompt "
                      "(champion-trashbag-roll: 'น้องเอิร์ธ' on the wall). Refer to her as 'the presenter (the attached "
                      "character chip)' and describe the look from the portrait; a name may appear only inside the "
                      "quoted voiceover line")


def _squash(t):
    return re.sub(r"\s+", " ", t).strip().lower()


def look_check(j, k):
    """🧑: the prompt carries the character's recorded look word-for-word (characters/female.txt / male.txt), so a
    dropped / ignored chip still draws HER (aiiz-jacket + airnub-screwdriver 2026-12-12, Fix: "ตัวละครไม่ตรง
    เป็นใครก็ไม่รู้"). Family cast is cast_check's. CLIPJOB_LOOK_OK=1 = Fix accepted another face."""
    if os.environ.get("CLIPJOB_LOOK_OK") or j.get("mode") != "presenter" or not j.get("character") \
            or j.get("cast") == "family":
        return
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    name = j["character"]
    file = "folk.txt" if name in folk_lines() else "male.txt" if name in male_names() else "female.txt"
    look = character_look(name)
    if not look:
        raise Refused(f"{name} has no recorded look in characters/{file} — describe the portrait "
                      f"({character_image(name) or f'characters/{name}.jpg'}) face + hair in one line (no outfit, no "
                      f"name), append `{name} | <look>` to characters/{file}, then put it word-for-word in shots.json "
                      "`presenter` and run `clipjob.py shots` again")
    if _squash(look) not in _squash(open(path, encoding="utf-8").read()):
        raise Refused(f"shot {k} ({path}) lacks {name}'s recorded look word-for-word: \"{look}\" — a generic line "
                      "draws a stranger (aiiz 12-12: 'long dark straight hair' for a wavy shoulder-length bob). Put it "
                      "in shots.json `presenter` right after 'the attached character chip' and run `clipjob.py shots` "
                      "again (the outfit / setting stay per clip)")


# ---------------------------------------------------------------- spec numbers (speccheck.py)
SPECCHECK = os.path.join(HERE, "speccheck.py")
ORDER_IMG_RE = re.compile(r"^img(\d+)\.(jpe?g|png|webp)$", re.I)
SPEC_CMD = ["uv", "run", "-q", "--with", "rapidocr-onnxruntime", "--with", "numpy", "--with", "pillow", "python", SPECCHECK]


def order_images(j):
    """Fix's order photos as intake_images.py copied them (img1.jpg …), in order."""
    d = j.get("workdir") or ""
    if not os.path.isdir(d):
        return []
    got = [(int(m.group(1)), f) for f in os.listdir(d) if (m := ORDER_IMG_RE.match(f))]
    return [os.path.join(d, f) for _, f in sorted(got)]


PHOTO_CMD = ["uv", "run", "-q", "--no-project", "--with", "rapidocr-onnxruntime", "--with", "opencv-python-headless<5",
             "--with", "numpy", "python", os.path.join(HERE, "photopick.py")]
PHOTO_SMALL = 600          # long side under this: said on the board


def photo_pick(j, use=None, none=None):
    """`clipjob.py photo`: the picture IU chose becomes <workdir>/ref1.jpg, whatever it is (photopick.py), and the job
    says what it is. Fix 2026-12-14: the photo gate stopped orders over pictures that were all he could find."""
    need_open(j)
    if none and (pics := his_pictures(j)) and picture_settled(j):
        import askgate
        raise Refused(f"his order came with {len(pics)} picture(s): " + askgate.verdict("hispic", {"job": j["job"]}))
    if none:
        j["photo"] = {"at": iso(), "verdict": "none", "why": none}
        log(j, f"photo: none of the pictures shows the product ({none})")
        return j["photo"]
    imgs = order_images(j)
    if not use:
        if len(imgs) != 1:
            raise Refused(f"{len(imgs)} pictures in {j['workdir']}: name the one that shows the WHOLE product best, off the "
                          "intake sheet you already read: --use img1.jpg (a crop you made works too). An ad card is fine. "
                          "Only an order that came with no picture at all: --none \"<why>\"")
        use = imgs[0]
    src = use if os.path.isabs(use) else os.path.join(j["workdir"], use)
    if not os.path.exists(src):
        raise Refused(f"no picture {src}")
    out = os.path.join(j["workdir"], "ref1.jpg")
    rc, o, err = run([*PHOTO_CMD, src, "--out", out])
    try:
        res = json.loads(o.strip().splitlines()[-1])
    except (ValueError, IndexError):
        res = {"error": f"rc {rc}: {(o + err)[-160:]}"}
    if res.get("error"):                        # the check broke, the picture did not: use it as it is
        if os.path.realpath(src) != os.path.realpath(out):
            shutil.copy2(src, out)
        res = {"verdict": "card", "px": [], "painted": [], "unchecked": res["error"]}
    row = {"at": iso(), "file": out, "src": os.path.basename(src), **{k: res[k] for k in ("verdict", "px", "painted", "left", "unchecked")
                                                                     if res.get(k)}}
    small = bool(row.get("px")) and max(row["px"]) < PHOTO_SMALL
    what = {"card": "ใช้การ์ดโฆษณาเป็นรูปอ้างอิง", "painted": "ใช้การ์ดโฆษณา ลบราคา/โปรออกแล้ว"}.get(row["verdict"])
    if what or small:
        bits = [b for b in (what, f"รูปเล็ก {row['px'][0]}×{row['px'][1]}" if small else "") if b]
        row["line"] = f"📎 {' · '.join(bits)} (ทรงอาจเพี้ยนนิดหน่อย มีรูปโล่งๆ ส่งมาแทนได้)"
    j["photo"] = row
    log(j, f"photo: {row['src']} -> ref1.jpg ({row['verdict']})")
    return row


SHAPEREAD_CMD = ["uv", "run", "-q", "--no-project", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
                 os.path.join(HERE, "shaperead.py")]
SHAPE_MARK = "🔎 ทรงจากรูปจริง"
PACK_NEXT = ("the picture shows several pieces, so its outline is not the one in the shot. Write the outline of ONE piece off the picture (words, no "
             "digits): clipjob.py photo {job} --shape \"<outline>\"")


def shaperead(what, ref, *args, data=None, timeout=90):
    """shaperead.py -> its JSON; {"error"} when it could not read (never blocks). CLIPJOB_NO_SHAPE=1 skips it (tests)."""
    if os.environ.get("CLIPJOB_NO_SHAPE"):
        return {"error": "skipped"}
    try:
        p = subprocess.run([*SHAPEREAD_CMD, what, ref, *args], input=json.dumps(data or {}), capture_output=True, text=True,
                           timeout=timeout)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        return {"error": f"{type(e).__name__}"}


def photo_shape(j):
    """The product's outline read blind off its picture -> {"en": [...], "th", "ref_sig", "by"?} on the job, or None (no picture, cloth,
    not readable). cm-atmos2-pro-gold 2026-12-20: the words came from IU's memory (`a round pump block`), the shop sells an
    octagonal one, and Flow drew the words. One read per picture, at `photo`, else at the next step that needs it."""
    pic = (j.get("photo") or {}).get("file")
    if not pic or not os.path.exists(pic) or toolshape.is_soft(j.get("product")):
        return None
    have, sig = j["photo"].get("shape") or {}, ref_sig(pic)
    if have.get("ref_sig") == sig:
        return have
    r = shaperead("ref", pic)
    if not r.get("en"):
        return None
    j["photo"]["shape"] = {"en": r["en"], "th": r.get("th") or "", "ref_sig": sig}
    log(j, f"shape read off {os.path.basename(pic)}: {r['en'][0][:200]}")
    return j["photo"]["shape"]


def shape_is_pack(sh):
    return bool(sh) and sh.get("by") != "hand" and toolshape.is_pack(sh["en"][0])


def shape_line(sh):
    return f"{SHAPE_MARK}: {sh['th']}" if sh and sh.get("th") and not shape_is_pack(sh) else ""


def set_shape(j, text):
    """`photo <job> --shape`: the picture shows another colour / a pack of two / an option he did not order."""
    pic = (j.get("photo") or {}).get("file")
    if not pic:
        raise Refused("no picture on the job yet: clipjob.py photo <job> --use <img> first")
    if toolshape.DIGIT_RE.search(text) or len(text.split()) < 6:
        raise Refused("--shape is the outline in words, part by part, no digits (Flow paints numerals)")
    if re.search(r"[\u0e00-\u0e7f]", text):
        raise Refused("--shape goes into the English prompt and is what idcheck compares the shot with: write it in English "
                      "(pomelo-minicarry 12-24 had it in Thai, so nothing checked the bag in the clip)")
    j["photo"]["shape"] = {"en": [" ".join(text.split())], "th": "", "ref_sig": ref_sig(pic), "by": "hand"}
    log(j, f"shape set by hand: {text[:200]}")
    return j["photo"]["shape"]


def spec_shape(j, spec):
    """`shots`: the outline read off the picture becomes the SHAPE line, and the spec's own words must not contradict it.
    -> (problems, note). A tool keeps its own `shape` (toolshape.py wants its grip and ratios) and gets the read when it has none."""
    sh = photo_shape(j)
    if not sh:
        return [], ""
    own, tool = str(spec.get("shape") or "").strip(), toolshape.is_tool(j.get("product"))
    pack = shape_is_pack(sh)            # `keep exact` on a pyramid of rolls would put the pyramid in every shot
    if not pack and not (tool and own):
        spec["shape"] = toolshape.prompt_words(sh["en"][0])
    note = (f"no outline in the prompt: {PACK_NEXT.format(job=j['job'])}" if pack else
            f"SHAPE in the prompt = the outline read off the picture: {spec['shape']}" if not (tool and own) else "")
    if sh.get("by") == "hand" or os.environ.get(toolshape.SHAPE_OVERRIDE):
        return [], note
    said = " ".join([own, *[str(x) for x in spec.get("product") or [] if "prohibition" not in str(x)]]).strip()
    if not said:
        return [], note
    sig = hashlib.sha256((sh["ref_sig"] + said).encode()).hexdigest()[:16]
    last = j.get("shape_check") or {}
    if last.get("sig") != sig:
        r = shaperead("spec", j["photo"]["file"], data={"a": sh["en"], "b": said})
        if "rows" not in r:
            return [], note
        last = j["shape_check"] = {"sig": sig, "rows": r["rows"]}
    found = [r for r in last["rows"] if not (pack and r.get("kind") == "number")]       # two in the picture, one in her hand: right
    if not found:
        return [], note
    rows = "; ".join(f"{r['part']}: the picture = {r['a']}, your words = {r['b']}" for r in found)
    return [f"`product` / `shape` contradict the product's picture (it was asked twice, without being told what the product is): {rows}. "
            "Flow draws the words (cm-atmos2-pro-gold 12-20: `a round pump block` for an octagonal one = another product in the clip). "
            f"Reword those parts as the picture shows them: \"{sh['en'][0]}\". Only when the picture shows another colour, a pack, or an "
            f"option he did not order: clipjob.py photo {j['job']} --shape \"<the outline of the ordered one>\""], note


def photo_board_check(j, res):
    """`board --check`: the 📎 line of an ad-card / small reference and the 🔎 outline read off the picture go on the board; notes,
    not questions: a wrong outline is seen by Fix before anything is spent."""
    try:
        with open(os.path.join(j["workdir"], "board.txt"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return
    for key, mark, line in (("photo_line", "📎", (j.get("photo") or {}).get("line")),
                            ("shape_line", SHAPE_MARK, shape_line(photo_shape(j)))):
        if line and mark not in text:
            res[key] = line
            res["warning"] = "; ".join(x for x in (res.get("warning"), f"add `{key}` to board.txt before you send it") if x)


def two_parts(j, conf):
    """`conf` without the units where Fix's listing title itself names a value the photos print: IU's short name kept the graphics card's 16GB, the
    photo prints the 32GB of memory, and the listing names both (comset-mkt-0388 12-28: 16GB was banned and with it the 3D insert)."""
    import speccheck
    named = speccheck.spec_tokens(order_title(j)) if conf else {}
    return {u: c for u, c in conf.items() if not set(c["photos"]) & (named.get(u) or set())}


def spec_scan(j):
    """Spec numbers of the listing title vs what the order photos print -> j["spec"] (None = the title names no
    number + unit, or there is no photo). Reuses <workdir>/spec.json when intake_images.py already scanned the
    same photos; a recorded --ok survives a rescan."""
    import speccheck
    if not speccheck.spec_tokens(j.get("product")):
        return None
    imgs = order_images(j)
    if not imgs:
        return None
    cache = os.path.join(j["workdir"], "spec.json")
    res = None
    if os.environ.get("CLIPJOB_SPEC_JSON"):                   # tests: the OCR result, no uv
        res = json.loads(os.environ["CLIPJOB_SPEC_JSON"])
    elif os.path.exists(cache):
        try:
            with open(cache, encoding="utf-8") as f:
                c = json.load(f)
            if sorted(os.path.basename(x) for x in c.get("images") or {}) == sorted(os.path.basename(x) for x in imgs) \
                    and c.get("title_text") == j["product"]:
                res = c
        except (OSError, ValueError):
            res = None
    if res is None:
        rc, out, err = run([*SPEC_CMD, "scan", "--title", j["product"], *imgs])
        try:
            res = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            log(j, f"spec scan failed (rc {rc}): {(out + err)[-160:]}")
            return None
    res["conflicts"] = two_parts(j, res.get("conflicts") or {})
    prev = j.get("spec") or {}
    j["spec"] = {"at": prev.get("at") if prev.get("conflicts") == (res.get("conflicts") or {}) and prev.get("at") else iso(),
                 "title": res.get("title") or {}, "conflicts": res.get("conflicts") or {},
                 "images": [os.path.basename(x) for x in imgs], "ok": prev.get("ok") or [],
                 **({"answer": prev["answer"]} if prev.get("answer") else {})}
    if j["spec"]["conflicts"] and not prev.get("conflicts"):
        log(j, "spec conflict: " + speccheck.describe(j["spec"]["conflicts"]))
    return j["spec"]


def spec_banned(j):
    import speccheck
    s = j.get("spec") or {}
    return speccheck.banned(s.get("conflicts") or {}, s.get("ok") or [])


def spec_why(j):
    import speccheck
    return (f"{speccheck.describe(j['spec']['conflicts'])} (keem-herm-loud-800a 2026-11-27: VO, pill and cover said "
            f"800A while the photo prints 300A). Say the product without that number, or ask Fix ONE line and record "
            f"his pick: clipjob.py spec {j['job']} --ok <token>")


def spec_next(j):
    """The line `board` / `spec` hand back while a conflict is open."""
    ban = spec_banned(j)
    if not ban:
        return None
    return (f"SPEC CONFLICT — {spec_why(j)}. Banned in VO / pills / subs / caption / post hook / cover until then: "
            f"{', '.join(ban)}. Put the question in the approval clarify (e.g. a button per number), not a separate ask")


def spec_check(j, k):
    """pack / reserve: shot k's prompt may not carry a number the listing and Fix's photos disagree on."""
    ban = spec_banned(j)
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not ban or not os.path.exists(path):
        return
    import speccheck
    with open(path, encoding="utf-8") as f:
        hit = speccheck.hits(f.read(), ban)
    if hit:
        raise Refused(f"shot {k} ({path}) says {', '.join(hit)} — {spec_why(j)}")


def _texts(obj):
    """Every string under a "text" key of a graphics plan."""
    if isinstance(obj, dict):
        return [v for k, v in obj.items() if k == "text" and isinstance(v, str)] + \
            [x for k, v in obj.items() if k != "text" for x in _texts(v)]
    if isinstance(obj, list):
        return [x for v in obj for x in _texts(v)]
    return []


def spec_deliver_problems(j, a, report, gfx):
    """deliver: caption, post hook, hashtags, pills, subs, graphics and the cover's own text."""
    import speccheck
    if "spec" not in j:
        spec_scan(j)                       # a job that never ran `board` (🎬 / 📦) still gets the check
    ban = spec_banned(j)
    if not ban:
        return []
    texts = [("caption", a.caption), ("post hook", a.post_hook), ("comment", a.comment), ("hashtags", a.hashtags)]
    texts += [("graphics", x) for x in _texts(gfx)]
    texts += [("3D insert", x) for x in (report.get("insert3d") or {}).get("texts") or []]
    texts += [(kind, r[2]) for kind in ("pills", "subs") for r in report.get(kind) or []
              if isinstance(r, (list, tuple)) and len(r) > 2]
    if os.path.exists(a.cover) and not os.environ.get("CLIPJOB_SPEC_JSON"):
        _, out, _ = run([*SPEC_CMD, "ocr", a.cover])
        with contextlib.suppress(ValueError, IndexError):        # an unread cover is not a refusal
            texts.append(("cover", json.loads(out.strip().splitlines()[-1]).get("text", "")))
    found = [f"{where} says {', '.join(h)}" for where, x in texts if (h := speccheck.hits(x, ban))]
    return [f"spec number: {'; '.join(found)} — {spec_why(j)}"] if found else []


# what the buyer has to know from the listing title: it ships later, or the box holds a download key, not the game
LISTING_FACTS = ((re.compile(r"pre[- ]?order(?:\s+(\d{1,2})\s+([a-z]{3})[a-z]*\s+(\d{4}|\d{2}))?", re.I),
                  re.compile(r"พรี\s*-?\s*ออ|พรีฯ|pre[- ]?order|สั่งจอง|เปิดจอง|จองล่วงหน้า", re.I), "PRE-ORDER", "พรีออเดอร์ได้แล้ว"),
                 (re.compile(r"(?:game[- ]?)?key[- ]?card|คีย์\s*การ์ด", re.I), re.compile(r"key[- ]?card|คีย์\s*การ์ด", re.I),
                  "GAME KEY CARD", "เวอร์ชันนี้เป็น Game Key Card (โหลดตัวเกม)"))


def order_title(j):
    """The listing title as Fix sent it (the text of his message with this job's link, up to the price), else the product name on the
    job: IU shortens that one, and PRE-ORDER / GAME KEY CARD is what goes first."""
    key = link_key(j.get("link"))
    if key:
        for _, txt in reversed(board_replies(job_start(j) - 2 * 86400, cut=4000) or []):
            if key in txt and not txt.startswith("clarify: "):
                return title_in(txt, key) or j.get("product") or ""
    return j.get("product") or ""


def search_words(j, given=None):
    """What Fix types into Shopee to find more shops / similar things for the basket (searchword.py) -> str, "" = no message."""
    import searchword
    return " ".join((given or "").split())[:100] or searchword.keyword(j.get("product")) or searchword.keyword(order_title(j))


def copy_steps(py, tags, link, chat, product, hook="", comment="", word=""):
    """-> (command of the copy-button message, command of the search-word message or None), for Fix's chat and the Secretary copy.
    The comment sits under the search words (Fix 2026-12-28); with no search words it stays in the first message, never lost."""
    send = [*py, os.path.join(HERE, "send_copy_buttons.py")]
    return ([*send, tags, link, chat, product, hook or "", "" if word else comment or ""],
            [*send, "--keyword", word, chat, product, comment or ""] if word else None)


def title_in(txt, key):
    """The title in his message `txt`, which holds the link with `key`."""
    # Hermes' description of his picture goes first, a price in it cut the title off (inverter-76000: its "26000 mAh" was read as the listing's)
    own = re.sub(r"\[The user sent an image.*?~\]", "", txt[:txt.index(key)], flags=re.S)
    lines = re.split(r"ในราคา|฿|https?://", own)[0].strip().splitlines()
    return lines[-1] if lines else ""          # above it: Hermes' description of his picture


def model_problems(j, texts):
    """modelno.py on (where, words) pairs: a model number of the listing's own family that the listing does not print (comset-mkt-02g2, 12-28)."""
    import modelno
    if os.environ.get("MODEL_OK"):
        return []
    title = order_title(j)
    seen = {}
    for where, text in texts:
        for ours, theirs in modelno.wrong(title, text):
            seen.setdefault((ours.strip(), theirs), []).append(where)
    return [f"model number {ours!r} ({', '.join(dict.fromkeys(where))}): the listing Fix sent says {theirs!r}. Copy it from his message, letters on a picture are "
            "misread (0/G, 6/G, 8/B). MODEL_OK=1 only when the other number is meant (a comparison)" for (ours, theirs), where in seen.items()]


def model_board_check(j):
    txt = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    if probs := model_problems(j, [("the board", txt), ("the job's product name", j.get("product"))]):
        raise Refused("board refused:\n- " + "\n- ".join(probs) + f"\nThe job's own name: `clipjob.py rename {j['job']} \"<product>\"`")


def rename(j, product):
    """The short product name on the job: search words, log row, cover check and Fix's messages all read it."""
    need_open(j)
    product = " ".join((product or "").split())
    if not product:
        raise Refused("rename needs the new product name")
    if probs := model_problems(j, [("the new name", product)]):
        raise Refused(probs[0])
    log(j, f"product {j['product']!r} -> {product!r}")
    j["product"] = product


def model_deliver_problems(j, a, report, gfx):
    texts = [("caption", a.caption), ("post hook", a.post_hook), ("comment", a.comment), ("hashtags", a.hashtags), ("cover", cover_words(a.cover)),
             ("search words", search_words(j, a.keyword)), ("the job's product name: `clipjob.py rename`", j.get("product"))]
    texts += [("graphics", x) for x in _texts(gfx)]
    texts += [("3D insert", x) for x in (report.get("insert3d") or {}).get("texts") or []]
    texts += [(kind, r[2]) for kind in ("pills", "subs") for r in report.get(kind) or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    return model_problems(j, [(w, x) for w, x in texts if x])


def listing_problems(j, a):
    """re-requiem-anniv-sw2 / -ps5 and the-duskbloods 2026-12-23: pre-orders for March (one a key card), and not a word of it in what Fix
    posts. A pre-order whose date is past is on sale."""
    if j.get("mode") != "gameplay" or os.environ.get("LISTING_OK"):
        return []
    title, said = order_title(j), " ".join(str(x or "") for x in (a.caption, a.post_hook, a.comment))
    out = []
    for in_title, in_text, what, how in LISTING_FACTS:
        m = in_title.search(title)
        if not m or in_text.search(said):
            continue
        if m.lastindex and m.group(1):
            with contextlib.suppress(ValueError):
                d = dt.datetime.strptime(f"{m.group(1)} {m.group(2)} 20{m.group(3)[-2:]}", "%d %b %Y").date()
                if d <= dt.date.today():
                    continue
        out.append(f"the listing Fix sent says {what} and neither the caption, the post hook nor the comment does: add it to --caption, e.g. "
                   f"\"… {how}\" (no date, no countdown). LISTING_OK=1 only when it is on sale now or Fix dropped it")
    return out


def cover_words(path):
    """The poster's own words, read from the spec its mark names -> str, "" when there is none (cover_problem says that). A mark of
    before 2026-12-25 names the folder: then its newest cover spec."""
    try:
        with open(path, "rb") as f:
            head = f.read(8192)
    except OSError:
        return ""
    made = re.search(rb"poster-cover v\d+ spec=([^\x00\xff|]*)", head)
    src = made.group(1).decode("utf-8", "replace") if made else ""
    if os.path.isdir(src):
        src = max(glob.glob(os.path.join(src, "cover*.json")), key=os.path.getmtime, default="")
    spec = read_dict(src)
    rows = [spec.get("title"), spec.get("sub"), spec.get("chips")]
    return " ".join(str(x) for r in rows for x in (r if isinstance(r, list) else [r]) if x)


def health_deliver_problems(j, a, report, gfx):
    """claimrule.health_problems on every word that leaves with the clip; a 📦 or a revision has no board check behind it."""
    import claimrule
    texts = [("caption", a.caption), ("post hook", a.post_hook), ("comment", a.comment), ("hashtags", a.hashtags), ("cover", cover_words(a.cover))]
    texts += [("graphics", x) for x in _texts(gfx)]
    texts += [("subs", r[2]) for r in report.get("subs") or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    return claimrule.health_problems(order_title(j), [(w, x) for w, x in texts if x]) if j.get("mode") != "gameplay" or a.style == "footage" else []


def new_voice(j, report, board):
    """Lines of the clip's voice that the board Fix passed does not have: [text]."""
    def key(t):
        return re.sub(r"[\W_]+", "", str(t or ""))
    subs = [r[2] for r in report.get("subs") or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    # vo_plan.json is not always the voice on the clip: cuktech's was tuned as vo_plan2.json, dark-hero's as _b and _c. The one whose subs are burned in
    wd = j.get("workdir") or ""
    plans = [[x for x in read_dict(p).get("phrases") or [] if isinstance(x, dict)] for p in
             sorted(glob.glob(os.path.join(wd, "vo_plan*.json")) + glob.glob(os.path.join(wd, "post", "vo_plan*.json")), key=os.path.getmtime, reverse=True)]
    burned = key(" ".join(subs))
    plan = next((p for p in plans if p and all(key(x.get("sub") or x.get("say")) in burned for x in p)), None) if subs else next(filter(None, plans), None)
    said = [x.get("say") or x.get("sub") for x in plan or []] or subs
    known = key(" ".join(boardread.voice(board)))
    return [t for t in said if t and key(t) not in known]


def listing_words(j, texts):
    """The listing title, plus the print on its picture when the title alone does not back `texts` (OCR reads Latin and numbers, not Thai)."""
    import claimrule
    title = order_title(j)
    if not any(claimrule.unbacked(t, [title]) for _, t in texts):
        return title
    import insert3d
    read, wd = insert3d.ocr_cached(j.get("workdir") or ""), j.get("workdir") or ""
    return " ".join([title, *(read(p) for n in ("ref1.jpg", "img1.jpg") if os.path.exists(p := os.path.join(wd, n)))])


def claim_deliver_problems(j, a, report, gfx):
    """claimrule: what the cover and a new voice line promise is on the listing; what a headline promises is in the title, on the board Fix passed or
    in the voice."""
    import claimrule
    board = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    if j.get("mode") not in FLOW_MODES or not board:
        return []
    strict = [(w, t) for w, t in [("cover", cover_words(a.cover)), *(("voice line that is not on the board", t) for t in new_voice(j, report, board))] if t]
    out = claimrule.magnet_problems(order_title(j), strict + [("caption", a.caption), ("comment", a.comment)])
    ok = os.environ.get(claimrule.OVERRIDE)
    if not (ok and claimrule.WHERE_RE.search(a.notes or "")):
        out += claimrule.listing_problems(strict, listing_words(j, strict))
    if ok:
        return out
    texts = [("headline", h.get("text")) for h in gfx.get("headlines") or [] if isinstance(h, dict)]
    if not any(claimrule.unbacked(t, [board]) for _, t in texts):
        return out
    said = [r[2] for r in report.get("subs") or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    said += [x.get("vo") for x in (read_dict(os.path.join(j["workdir"], "shots.json")).get("shots") or []) if isinstance(x, dict)]
    said += [_read(os.path.join(j["workdir"], "vo_plan.json"))]
    return out + claimrule.claim_problems(texts, [board, order_title(j), j.get("product"), *said])


def cta_hits(text):
    import ctarule
    return [label for label, rx in CTA_PATTERNS if rx.search(ctarule.mask_brands(text))]


def parse_frame(arg):
    if arg == "pass":
        return {"ok": True, "note": ""}
    if arg.startswith("flag:") and arg[5:].strip():
        return {"ok": False, "note": arg[5:].strip()}
    raise Refused("--frame must be 'pass' or 'flag:<what you saw>' (vision-check the shot first)")


def gates_passed(gates):
    return all(g.get("ok") is True for g in gates.values())


def mark_ready(j, k, file, gates):
    s = shot(j, k)
    if s["state"] != "submitted":
        raise Refused(f"shot {k} is {s['state']}, not submitted")
    s.update({"state": "in_review", "file": os.path.abspath(file), "gates": gates})
    if s.get("chain_stale"):
        s["chain_stale"] = "review"          # rendered from a start frame that was regenerated since
    s["attempts"][-1]["ready_at"] = iso()
    log(j, f"ready shot {k} pass={gates_passed(gates)}")


def parse_decision_text(text):
    m = DECISION_RE.match((text or "").strip())
    if not m:
        return None
    return m.group(3), int(m.group(2)), "approve" if m.group(1) == APPROVE else "regen"


def decide(j, k, decision):
    need_open(j)
    s = shot(j, k)
    stale = bool(s.get("chain_stale"))
    if decision == "approve":
        if s["state"] != "in_review" and not (stale and s["state"] == "approved"):
            raise Refused(f"shot {k} is {s['state']}; only a shot in review can be approved")
        s["state"] = "approved"
        s.pop("chain_stale", None)           # Fix keeps it despite the regenerated start frame
    elif decision == "regen":
        # Fix's own file (📝) is in no review: `ready` passes it by itself. shio-uncle-boss 12-28 «ช็อต 1 มือเกินตอนแรก» came with the shot `submitted`,
        # 🔁, `pack` and a second `ingest` all refused, and the way round it approved the shot he had just turned down
        his = own_file(s) and s["state"] in ("submitted", "approved")
        if s["state"] not in ("in_review", "failed") and not his and not (stale and s["state"] == "approved"):
            raise Refused(f"shot {k} is {s['state']}; nothing to regenerate")
        s["state"] = "regen_approved"
        s.pop("chain_stale", None)
    else:
        raise Refused("decision must be approve or regen")
    log(j, f"decide shot {k}: {decision}")
    return mark_chain_stale(j, k) if decision == "regen" else None


def mark_chain_stale(j, k):
    """Shot k is being regenerated, so shot k+1 (which starts on k's last frame) no longer chains.
    -> None, or {"shot", "state", "ask"}; ask=True when Fix must choose keep/regen for k+1 now."""
    if k >= len(j["shots"]):
        return None
    n = j["shots"][k]
    if n["state"] == "submitting":           # reserved, not sent: just take the reservation back
        n["state"] = "pending"
        n["attempts"][-1]["abandoned"] = f"shot {k} regenerated"
        log(j, f"shot {k + 1} reservation dropped (shot {k} regenerated)")
        return {"shot": k + 1, "state": "pending", "ask": False}
    if n["state"] in ("submitted", "in_review", "approved"):
        n["chain_stale"] = "review" if n["state"] != "submitted" else "rendering"
        log(j, f"shot {k + 1} chain is stale (shot {k} regenerated)")
        return {"shot": k + 1, "state": n["state"], "ask": n["state"] != "submitted"}
    return None


def all_shots(j):
    """The shots of the clip and the ones `drop-shot` took out: for what was spent and submitted."""
    return [*(j.get("shots") or []), *(j.get("dropped") or [])]


def flow_refusals(j, k):
    """How often Flow refused shot k: failed cards of a 🤖 run, and Fix's «prompt ไม่ผ่าน» / «สร้างไม่ผ่าน» on a 📝 one."""
    s = shot(j, k)
    n = sum(1 for at in s.get("attempts") or [] if at.get("failed") and CARD_RE.search(at["failed"]))       # "no tile after 18 min" is no refusal
    ev = [(_epoch(e["ts"]), e["msg"]) for e in j["events"]]
    first = min([ts for ts, m in ev if m.startswith("packed shots") and str(k) in re.findall(r"\d+", m)], default=None)
    return n + (len(turngate.refusals(job_words(j, first), ev, k)) if first is not None else 0)


def drop_shot(j, k, why):
    """gamesir-x3-deadpool 2026-12-26: Flow refused shot 2 three times, no command could finish with shot 1 alone, so the clip went out by
    hand: no copy buttons, no log row, no gate («ลืมทำปุ่มหลังส่งคลิปให้ผมป่าว»). Only the last shot: an earlier one is the start frame
    of the next. The record keeps it under `dropped`, with what it spent."""
    need_open(j); need_flow(j)
    s, n = shot(j, k), len(j["shots"])
    if k != n:
        raise Refused(f"shot {k} is not the last one (1..{n}): shot {k + 1} starts on its last frame. Drop from the end, or change its prompt")
    if n < 2 or any(x["state"] != "approved" for x in j["shots"][:-1]):
        raise Refused("drop-shot finishes a clip with the shots Fix already has: every shot before this one must be approved")
    if s["state"] in ("submitting", "submitted", "in_review", "approved"):
        raise Refused(f"shot {k} is {s['state']}: a render in flight, in his review or passed is not dropped")
    since = [job_start(j), *(_epoch(e["ts"]) for e in j["events"] if e["msg"].startswith("packed shots"))]
    # from the last pack too: job_words ends at his next order, and he sends the next one while this shot is out
    cut, refused = kit.cut_words([t for a in (since[0], since[-1]) for _, t in job_words(j, a)]), flow_refusals(j, k)
    if not cut and refused < 2 and turngate.minors_shot(j) is s:
        raise Refused(turngate.minors_order(j, k))
    if not cut and refused < 2:
        raise Refused(f"Flow refused shot {k} {refused} time(s) and Fix did not cut it: rewrite its prompt first (brand and character names out, the "
                      "picture with the artwork out; flow-driver references/pitfalls.md → prominent people) and send it again. Dropped after 2 "
                      "refusals, or on his own words («เอาแค่ช็อต 1»)")
    ai_stop({**j, "shots": [s]}, "shot dropped")
    j["shots"].pop()
    s.update(state="dropped", dropped={"at": iso(), "why": why, "fix": cut, "refusals": refused})
    j.setdefault("dropped", []).append(s)
    spec_file = os.path.join(j["workdir"], "shots.json")
    spec = read_dict(spec_file)
    if len(spec.get("shots") or []) == n:                     # deliver reads the voice of the shots off it
        shutil.copyfile(spec_file, os.path.join(j["workdir"], "shots.full.json"))
        write_json(spec_file, {**spec, "shots": spec["shots"][:-1]})
    log(j, f"dropped shot {k}: {why}")
    if not cut:
        notify(f"✂️ {j['product']}: Flow ไม่ยอม gen ช็อต {k} ({refused} รอบ) ไอยูตัดต่อจากช็อตที่ผ่านแล้วให้จบเลยนะคะ\n"
               f"อยากได้ช็อต {k} ด้วย บอกได้เลยค่ะ")
    return {"job": j["job"], "dropped": k, "shots": n - 1,
            "next": f"clipjob.py assemble-check {j['job']}, then {post_line(j)} with these shots only (a voice line or headline of shot {k} goes with it), "
                    "then `clipjob.py deliver`: never the file by MEDIA, only deliver sends the copy buttons"}


def assemble_files(j):
    need_flow(j)
    bad = [f"{s['k']}:{s['state']}" for s in j["shots"] if s["state"] != "approved"]
    if bad:
        raise Refused("not every shot is approved: " + ", ".join(bad))
    stale = [str(s["k"]) for s in j["shots"] if s.get("chain_stale")]
    if stale:
        raise Refused("Fix has not chosen keep/regen for shot(s) " + ", ".join(stale) + " (start frame regenerated)")
    return [s["file"] for s in j["shots"]]


def hashtag_problems(tags):
    """The tags as IU typed them. Length and the fixed tags: hashtags.py (Fix 2026-12-20)."""
    out = hashtags.problems(tags)
    if CJK_RE.search(tags):
        out.append("CJK/full-width characters")
    if MONEY_RE.search(tags):
        out.append("price/discount wording")
    return out


# The 🪝 copy button (Fix 2026-11-26: "อยากได้ปุ่ม copy คำ hook … เป็นคำ hook ใหม่ที่ไม่ใช้คำซ้ำเดิมๆ").
HOOKS_MD = os.path.join(os.path.dirname(HERE), "templates", "hooks.md")
POST_HOOK_MAX = 120
POST_HOOK_DUP = 0.6          # char-bigram Dice after product words are removed; template + other genre = 0.84
BANNED_HOOK_RE = re.compile(r"เบื่อ.{0,15}(เดิม|จำเจ|ซ้ำ)|จำเจ")
THAI_RE = re.compile(r"[ก-๙]")


def _hook_norm(text, product=""):
    t = re.sub(r"<[^>]*>", "", (text or "").lower())
    for w in sorted(re.findall(r"[a-z0-9ก-๙]{3,}", (product or "").lower()), key=len, reverse=True):
        t = t.replace(w, "")
    return "".join(re.findall(r"[a-z0-9ก-๙]", t)).replace("ๆ", "")


def _dice(a, b):
    x = collections.Counter(a[i:i + 2] for i in range(len(a) - 1))
    y = collections.Counter(b[i:i + 2] for i in range(len(b) - 1))
    n = sum(x.values()) + sum(y.values())
    return 2 * sum((x & y).values()) / n if n else 0.0


def stock_hook_lines():
    """Every quoted Thai line in hooks.md: templates, table examples, retired wording, banned stock phrases."""
    try:
        with open(HOOKS_MD, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return []
    # every retired block (games 2026-11-26, products 2026-12-12): from the marker to the next list item
    retired = "\n".join(text[m.start():text.find("\n- ", m.start())] for m in re.finditer("ถ้อยคำที่เลิกใช้แล้ว", text))
    hook_rows = "\n".join(ln for ln in text.splitlines() if ln.startswith(("- `", "| `"))) + "\n" + retired
    return [q for q in re.findall(r'"([^"\n]{4,160})"', hook_rows) if THAI_RE.search(q)]


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return [r for r in out if isinstance(r, dict)]


def earlier_post_hooks(j, digest=None):
    """[(date, line, product)] from clip-log rows of OTHER jobs (a rerun or a revision of this job is not a repeat)."""
    out = []
    for r in read_jsonl(CLIP_LOG):
        if not r.get("post_hook") or (digest and r.get("sha256") == digest):
            continue
        if f"job {j['job']} production=" in (r.get("notes") or ""):
            continue
        out.append((r.get("date") or "?", r["post_hook"], r.get("product") or ""))
    return out


def post_hook_problems(text, j, digest=None):
    text = (text or "").strip()
    if not text:
        return ["missing --post-hook: write a NEW Thai hook line for Fix's post (templates/hooks.md -> Post hook); "
                "it becomes the 🪝 copy button next to hashtags and the basket link"]
    probs = []
    if len(text) > POST_HOOK_MAX:
        probs.append(f"{len(text)} chars > {POST_HOOK_MAX}")
    if not THAI_RE.search(text):
        probs.append("no Thai in it")
    if CJK_RE.search(text):
        probs.append("CJK/full-width characters")
    if MONEY_RE.search(text):
        probs.append("price/discount wording")
    if BANNED_HOOK_RE.search(text):
        probs.append("เบื่อ…เดิม / จำเจ wording is retired (Fix 2026-11-26: hooks that all sound the same)")
    mine = _hook_norm(text, j.get("product"))
    for when, line, prod in [("hooks.md", q, "") for q in stock_hook_lines()] + earlier_post_hooks(j, digest):
        old = _hook_norm(line, prod)
        short, long_ = sorted((mine, old), key=len)
        if (len(short) >= 8 and short in long_) or _dice(mine, old) >= POST_HOOK_DUP:
            probs.append(f"repeats {'a hooks.md line' if when == 'hooks.md' else 'the post hook of ' + when}: "
                         f"{line!r} — write a new line from something only this product has")
            break
    return probs


# The 💬 copy button (Fix 2026-11-30: "ปุ่ม copy … เอาไว้ไป comment ในคลิปผมเอง เป็นคำชวนคุยกับคนที่มาสนใจโพส";
# his examples: ไม้เดินเขาเบามาก -> "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ", a game -> "เล่นจบกันมั่งไหมเพื่อนๆ").
COMMENT_MAX = 120
TALK_RE = re.compile(r"\?|ไหม|มั้ย|มั๊ย|ป่ะ|ใคร|บ้าง|มั่ง|เพื่อน|ยัง|เปล่า|หรือ|(?<!ช)นะ"     # ชนะ is not a call
                     r"|กัน(?!น้ำ|ฝุ่น|กระแทก|รอย|ลื่น|แดด|ยูวี|ขโมย|ยุง|ชน|ซึม|สนิม|ไฟ|ร้อน|หนาว)")  # กันน้ำ = a spec
SELL_RE = re.compile(r"ลิงก์|ลิ้ง|ตะกร้า|พิกัด|สั่งซื้อ|กดสั่ง|กดซื้อ|โค้ด|https?://|shopee", re.I)


def earlier_comments(j, digest=None):
    out = []
    for r in read_jsonl(CLIP_LOG):
        if not r.get("comment") or (digest and r.get("sha256") == digest):
            continue
        if f"job {j['job']} production=" in (r.get("notes") or ""):
            continue
        out.append((r.get("date") or "?", r["comment"], r.get("product") or ""))
    return out


def comment_problems(text, j, post_hook="", digest=None):
    text = (text or "").strip()
    if not text:
        return ["missing --comment: write a Thai line that starts a chat under Fix's own post "
                "(templates/hooks.md -> Comment); it becomes the 💬 copy button"]
    probs = []
    if len(text) > COMMENT_MAX:
        probs.append(f"{len(text)} chars > {COMMENT_MAX}")
    if not THAI_RE.search(text):
        probs.append("no Thai in it")
    if CJK_RE.search(text):
        probs.append("CJK/full-width characters")
    if MONEY_RE.search(text) or SELL_RE.search(text):
        probs.append("selling words (price / link / basket / code): the comment chats, the post sells")
    if not TALK_RE.search(text):
        probs.append("it does not talk to the viewers: ask them something or call them in "
                     "(ไหม / ใคร / บ้าง / กัน / เพื่อนๆ / นะ / ?)")
    mine = _hook_norm(text, j.get("product"))
    for when, line, prod in [("post hook", post_hook, j.get("product") or "")] + earlier_comments(j, digest):
        old = _hook_norm(line, prod)
        short, long_ = sorted((mine, old), key=len)
        if old and ((len(short) >= 8 and short in long_) or _dice(mine, old) >= POST_HOOK_DUP):
            probs.append(f"repeats {'this clip' + chr(39) + 's post hook' if when == 'post hook' else 'the comment of ' + when}: "
                         f"{line!r} — write a new line from another angle")
            break
    return probs


def gfx_elements(plan):
    keys = ("headlines", "stickers", "callouts", "badges", "endcard", "image_stickers")
    return sum(len(plan[k]) if isinstance(plan.get(k), list) else (1 if plan.get(k) else 0) for k in keys)


def parse_acks(acks):
    out = []
    for a in acks or []:
        if "=" not in a or not a.split("=", 1)[1].strip():
            raise Refused(f"--ack must be '<flag text>=<what Fix decided>': {a!r}")
        k, v = a.split("=", 1)
        out.append((k.strip(), v.strip()))
    return out


NO_ANSWER_RE = re.compile(r"timed?\s?-?out|zero-spend|no answer|ไม่ตอบ|หมดเวลา", re.I)
ACK_FIX_RE = re.compile(r"\bfix\b|ฟิก|เขาเลือก", re.I)
GO_AHEAD_RE = re.compile(r"ส่ง|ผ่าน|รับได้|ใช้|เลย|โอเค|\bok|ไม่เป็นไร|ปกติ", re.I)       # words that settle a flag, not any words of his


def ack_source(j, value, since=None):
    """Who settled a flag: his own words since the job started, nobody (the question timed out), or IU on evidence. Every
    `--ack` went into the log as "accepted by Fix", also hoco-pm150's (12-20), which IU had cleared by measuring."""
    def flat(s):
        return re.sub(r"[\s\"'“”«»]+", "", s).lower()

    if NO_ANSWER_RE.search(value):
        return "no answer, default"
    if re.match(r"\s*IU\b", value):
        return "cleared by IU"
    v = flat(value)
    for _, txt in job_words(j, job_start(j) if since is None else since):
        if any(len(p) >= 4 and p in v and GO_AHEAD_RE.search(p) for p in map(flat, re.split(r"[()·|,;\n]", txt.removeprefix("clarify: ")))):
            return "accepted by Fix"
    return "accepted by Fix, says IU (his words not found)" if ACK_FIX_RE.search(value) else "cleared by IU"


FROZEN_RE = re.compile(r"last frame frozen")


def still_end_flags(j, flags, acks):
    """The flag of a still end that Fix himself has not let through. gigabyte-x870e 2026-12-31: IU closed it with «frames still move at 11-14 s (checked), no
    freeze» and told Fix the same; the picture stood still from 10.4 s to the end."""
    rows = [str(f) for f in flags if FROZEN_RE.search(str(f))]
    if not rows:
        return []
    seen = max([_epoch(e["ts"]) for e in j.get("events") or [] if re.match(r"(?:decide|ready|ingest) shot", e["msg"])], default=None)
    return open_flags(rows, [a for a in acks if ack_source(j, a[1], seen) == "accepted by Fix"])


def ack_notes(j, acks):
    """[(flag, call)] -> the clip-log note, one group per who settled it."""
    by = {}
    for k, v in acks:
        by.setdefault(ack_source(j, v), []).append(f"{k} -> {v}")
    return "".join(f" | flags {who}: " + "; ".join(rows) for who, rows in by.items())


def open_flags(flags, acks):
    """Flags that are neither informational nor acknowledged by Fix's decision."""
    left = []
    for fl in flags:
        fl = str(fl)
        if any(rx.search(fl) for rx in INFO_FLAGS):
            continue
        if any(k and k in fl for k, _ in acks):
            continue
        left.append(fl)
    return left


HEADLINE_SKIP_RE = re.compile(r"skip|left out|\blost\b|drop|not placed|ไม่ได้วาง|ไม่ติด|ไม่ได้ใส่|ตัดออก|ข้าม", re.I)


def headline_note_problems(notes, gfx):
    """hyundai-hammer 12-16 / -adjwrench 12-17: the notes (and the line to Fix) said "headline skipped" while gfx.json
    drew it, on the tool in his hand. autogfx's "under the chin" note means PLACED there, not left out."""
    drawn = {re.sub(r"\s+", " ", h.get("text") or "").replace("\\N", " ").strip().lower(): h.get("text")
             for h in gfx.get("headlines") or []}
    if not drawn:
        return []
    out = []
    for seg in re.split(r"[|;\n·]", notes or ""):
        low = seg.lower()
        if "headline" not in low or "pill" in low or not HEADLINE_SKIP_RE.search(seg):
            continue
        named = [t for k, t in drawn.items() if k and k in re.sub(r"\s+", " ", low)]
        quoted = re.search(r"['\"“‘]([^'\"”’]{2,})['\"”’]", seg)
        if named or not quoted:
            out.append(f"--notes say {seg.strip()[:80]!r}, but gfx.json draws headline(s) "
                       f"{', '.join(map(repr, named or drawn.values()))}: it ships in the clip. Fix the notes and the line "
                       "to Fix, or take it out of gfx.json and re-render (`under the chin` = placed, not skipped)")
    return out


def board_headlines(j):
    import recipe
    return [h.strip() for h in recipe.HEADLINE_RE.findall(_read(os.path.join(j.get("workdir") or "", "board.txt")))]


def undrawn_headlines(j, report, gfx):
    """The headlines of a 🧑 / ✋ board that are nowhere on the clip (a pill with the same words counts)."""
    import recipe
    seen = [h.get("text") for h in gfx.get("headlines") or [] if isinstance(h, dict)]
    seen += [r[2] for r in report.get("pills") or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    seen = [str(t or "").replace("\\N", " ") for t in seen]
    return [h for h in board_headlines(j) if not any(recipe.alike(h, t) >= 0.8 for t in seen)] if j.get("mode") in HANDS_MODES else []


def lost_pills(report, gfx):
    """The pills of the board that ended up nowhere: post could not draw them, autogfx found no place."""
    drawn = {h.get("text") for h in gfx.get("headlines") or [] if isinstance(h, dict)}
    return [h["text"] for h in report.get("headlines") or [] if h.get("text") not in drawn]


def pill_board_problems(j, report, gfx):
    """The builders refuse this before the work; here for a report made by hand. A pill post found no room for (report `headlines`, gfx `no_place`) was tried:
    Fix hears of that one in the delivery message."""
    if j.get("mode") not in HANDS_MODES or not report or os.environ.get("PILL_OK"):
        return []
    seen = [r[2] for r in report.get("pills") or [] if isinstance(r, (list, tuple)) and len(r) > 2]
    seen += [h.get("text") for h in [*(gfx.get("headlines") or []), *(report.get("headlines") or []), *(gfx.get("no_place") or [])] if isinstance(h, dict)]
    lost = boardread.pills_lost(_read(os.path.join(j.get("workdir") or "", "board.txt")), seen)
    where = "the scene's `pills` in the post_presenter plan" if j["mode"] == "presenter" else "`pills` in the product_build plan"
    return [boardread.pills_why(lost, where) + ", then build again"] if lost else []


def headline_shot_problems(j, report, gfx):
    """headshot.py: big letters in the shot whose board line has them, and a dropped pill handed on to autogfx."""
    import claimrule
    import headshot
    if j.get("mode") not in HANDS_MODES or os.environ.get("HEADLINE_OK"):
        return []
    tried = {x.get("text") for x in gfx.get("no_place") or [] if isinstance(x, dict)}
    probs = [f"pill «{t}» had no room beside her head and is nowhere on the clip: `autogfx.py gfx` with this report.json draws it as a headline by itself"
             for t in lost_pills(report, gfx) if t not in tried]
    if os.environ.get(claimrule.TIME_OVERRIDE):
        return probs
    board = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    return probs + [w for h in gfx.get("headlines") or [] if isinstance(h, dict) and h.get("text") and (w := headshot.outside(h, board, report))]


def headline_board_problems(j, report, gfx):
    """🧑 / ✋: the big letters are the ones Fix passed (✋ since his «คุมหัวข้อคลิป ✋ ให้ตรงบอร์ดด้วย», 12-25: msi-rtx5070ti-ventus-hands
    had «แรงเย็นเงียบ 3 พัดลม» for «สายเกมเฟรมลื่นต้องใบนี้»). Review 12-25: air-mattress-pvc's «นุ่มสบายพกง่าย» was on the board and never drawn,
    moon-camp-chair got «สายแคมป์ต้องมี», which its board does not have. An English word (`Easy Grip`) is a pill that found no room and moved up: not judged.
    That an rc-8 clip has a headline at all is checked in deliver_problems."""
    board = _read(os.path.join(j.get("workdir") or "", "board.txt"))
    if j.get("mode") not in HANDS_MODES or not board or os.environ.get("HEADLINE_OK"):
        return []
    import recipe
    have = [*boardread.drawn(board), *boardread.voice(board), j.get("product") or "", order_title(j)]
    flat = lambda t: re.sub(r"[\W_]+", "", str(t or "").replace("\\N", " ").lower())                 # noqa: E731
    probs = [f"the board's headline «{h}» is not on the clip: `autogfx.py gfx … --headline \"{h}@T0-T1\"`, it searches the board's shot, then the "
             "rest, by itself. None at all: HEADLINE_OK=1, Fix is told in the delivery message" for h in undrawn_headlines(j, report, gfx)]
    for h in gfx.get("headlines") or []:
        t = flat(h.get("text")) if isinstance(h, dict) else ""
        if t and THAI_RE.search(t) and not any(t in flat(x) or recipe.alike(h["text"], x) >= 0.8 for x in have):
            probs.append(f"headline «{h['text']}» is not on the board Fix passed: draw the board's own words, or take it out of gfx.json and "
                         "render again (HEADLINE_OK=1 only when Fix gave these words)")
    return probs


def sticker_problems(j, gfx, footage=False):
    if j.get("mode") != "gameplay" or not (p := kit.sticker_problem(gfx, footage)):
        return []
    if j.get("revision") and not gfx and ((j.get("delivery") or {}).get("kit") or {}).get("image_stickers"):
        return []                                            # a fix on the finished file, which carries it already
    return [] if kit.said_no_sticker([t for _, t in job_words(j, job_start(j))]) else [p]


BUILD_VOICE = ("write vo_plan.json from the board's พากย์ (none there = its 😣 line, the selling points, the close), gameplay-clips/scripts/gen_vo_natural.py, then "
               "product_build.py (references/product-mode.md → Voiceover). post_presenter.py is 🧑 only: it times subs on a voice Flow spoke, and here Flow is silent")


def post_line(j):
    """The builder by name: tixx-water-dispenser-10b read «then the post», opened presenter-post.md and built a ✋ clip with it."""
    import hervoice
    if why := hervoice.problem(j):
        return f"the post with her own voice ({why})"
    return {"presenter": "the post (post_presenter.py, references/presenter-post.md)",
            "gameplay": "the post"}.get(j.get("mode"), "the voice + the post (gen_vo_natural.py, then product_build.py: references/product-mode.md → Voiceover)")


def flow_voice_problems(j, report):
    """tixx-water-dispenser-10b + tixx-desk-fan-35w 12-26: two ✋ clips built by post_presenter.py with every scene `silent`, delivered with no voice and no subs
    («ทำไม 2 คลิปล่าสุดไม่ใส่เสียงพากให้ผม»). Every report lists the subs it burned; the gate was for 🎬 only. A revision hands in a report too."""
    if report and j["mode"] == "presenter" and not report.get("scenes") and not os.environ.get("VOICE_OVER_OK"):
        # adda-butterbear-slipper 12-28: product_build.py muted her own voice and a Gemini one went over her lips («เสียงกับปากเลยไม่ตรง»)
        return ["this report is not from post_presenter.py: a 🧑 clip keeps the voice Flow gave her, the other builder lays a voice over her lips. "
                "Build it again with post_presenter.py (references/presenter-single-scene-post.md). VOICE_OVER_OK=1 only when Fix asked for a voice-over on top of her"]
    if not report.get("scenes"):
        import hervoice
        if why := hervoice.problem(j):           # no report yet = `todo`: named before a TTS request is spent
            return [why if report else "no post report yet: " + why]
    if report.get("subs") or kit.said_no_voice([t for _, t in job_words(j, job_start(j))]):
        return []
    how = BUILD_VOICE if j["mode"] != "presenter" else ("a scene marked `silent` has none: give it its `prompt` / `script` in the post_presenter plan and run it again")
    return [("no post report yet: " if not report else "the report has no spoken line (`subs` is empty), so the clip has no Thai voice-over and no Thai subtitles: ") + how
            + ". Only Fix's own words («ไม่ต้องพากย์») leave it out"]


def voice_problems(j, report=None):
    """hyrule-aoc-dx 12-26: a 7 s clip built by hand went out as trailer music under one plain text box. IU had written «ขั้นต่อไป … ทำเสียงพากย์»; the voice
    gates sit in build_v5, which a short clip never runs."""
    if j.get("mode") in FLOW_MODES:
        return flow_voice_problems(j, report or {})
    wd = j.get("workdir") or ""
    if j.get("mode") != "gameplay" or j.get("revision") or not os.path.isdir(wd) or not (lacks := kit.voice_lacks(wd)):
        return []
    if kit.said_no_voice([t for _, t in job_words(j, job_start(j))]):
        return []
    return [f"no {' and no '.join(lacks)} in {wd}: every 🎬 clip speaks and shows it, a short one too (vo.wav / vo_N.mp3 + subs.ass: "
            "gameplay-clips/references/short-clip-ffmpeg.md steps 3-5 with templates/short_clip_build.py, or build_v5.py). A trailer that is all music "
            "means the voice has room, not that it is left out. Only Fix's own words («ไม่ต้องพากย์») leave it out"]


def case_cover_problem(j):
    """Fix 2026-11-08 «gameplay ก็แปะรูปปกเกมให้ด้วย»: every game cover had its case until 12-11, 0 of 8 from 12-16 on."""
    wd = j.get("workdir") or ""
    if j.get("mode") != "gameplay" or not kit.GAME_RE.search(j.get("product") or "") or not os.path.exists(os.path.join(wd, "cover_spec.json")):
        return None
    if not any(st.get("cut") == "rect" for st in newest_json(wd, "gfx").get("image_stickers") or [] if isinstance(st, dict)):
        return None                                          # no case picture: a controller, a console
    if kit.case_on_cover(read_dict(os.path.join(wd, "cover_spec.json"))) or kit.said_no_sticker([t for _, t in job_words(j, job_start(j))]):
        return None
    return ('the poster of a game shows its case: add "circles": [{"image": "cover_crop.jpg", "shape": "card", "label": "<2-4 words>"}] to cover_spec.json '
            "(references/poster-cover.md) and run make_poster_cover.py again")


PICTURE_RE = re.compile(r"\.(?:jpe?g|png|webp)$", re.I)
BORROW_DAYS = 45


def other_pictures(j):
    """(job, product, print) of the pictures other clips use: stickers of delivered clips, then what lies in the workdirs still on disk."""
    others = {}
    for f in os.listdir(DIR) if os.path.isdir(DIR) else []:
        p = os.path.join(DIR, f)
        if f.endswith(".json") and f != f"{j['job']}.json" and time.time() - os.path.getmtime(p) < BORROW_DAYS * 86400:
            o = read_dict(p)
            if o.get("job") and o.get("link") != j.get("link") and not kit.same_title(o.get("product"), j.get("product")):
                others[o["job"]] = o
    for name, o in others.items():
        for h in (o.get("delivery") or {}).get("sticker_prints") or []:
            yield name, o.get("product"), h
    for name, o in others.items():
        wd = o.get("workdir") or ""
        for f in os.listdir(wd) if os.path.isdir(wd) else []:
            if PICTURE_RE.search(f):
                yield name, o.get("product"), kit.picture_print(os.path.join(wd, f))


def borrowed_problems(j, gfx):
    """hyrule-aoc-dx 12-26: `cp work/kirby-switch2/boxart.jpg cover_crop.jpg`, and the Zelda clip went out with Kirby's case («เอาปกเกม kerby มาใส่คลิปเกม hyrule เฉยเลยไอยู»)."""
    wd = j.get("workdir") or ""
    files = kit.sticker_files(gfx, wd) + [os.path.join(wd, p) for p in kit.spec_pictures(read_dict(os.path.join(wd, "cover_spec.json")))]
    mine = [(os.path.basename(f), h) for f in dict.fromkeys(files) if (h := kit.picture_print(f))]
    if not mine or j.get("mode") != "gameplay":
        return []
    for name, product, h in other_pictures(j):
        for f, m in mine:
            if kit.same_picture(m, h) and os.environ.get("SAME_PRODUCT") != name:
                return [f"{f} is the picture of job {name} ({product}), this clip sells {j.get('product')}: take the cover from THIS job's order "
                        "picture or the game's own box art, read its title with OCR, rerun graphics_layer / make_poster_cover and look at one frame. "
                        f"SAME_PRODUCT={name} only when both jobs sell the very same thing"]
    return []


def kit_items(j, report, gfx, footage=False):
    """[(short name, what is missing and how)] of what every clip of this mode carries. `deliver` and `todo` read the same list."""
    out = []
    if j["mode"] in FLOW_MODES and gfx_elements(gfx) == 0:
        out.append(("graphics", "graphics plan is empty — graphics are mandatory on Flow-mode clips: rerun `autogfx.py gfx` "
                                "(it forces one sticker over the frame when no wall is free) — no free spot is NOT a "
                                "question for Fix: overlap is fine there (Fix 2026-12-15)"))
    if (j.get("board") or {}).get("recipe") == "rc-8" and not os.environ.get("RECIPE_OK"):
        if not any(re.search(r"[\u0e01-\u0e59]", h.get("text") or "") for h in gfx.get("headlines") or []):
            out.append(("headline", "recipe rc-8 without its big Thai headline (0 of the first 3 clips had it): `autogfx.py gfx … --headline "
                                    "\"<the board's words>@T0-T1\"` in the board's own shot (it searches that shot by itself); no free spot = a shorter text, else add "
                                    "it to gfx.json by hand and run graphics_layer --check. RECIPE_OK=1 only when Fix said to leave it out"))
        if (report.get("xfade") or 0) > 0.05:
            out.append(("hard cut", f"recipe rc-8 is a hard cut, the build dissolves over {report['xfade']} s: rebuild with xfade 0.04"))
    if (j.get("board") or {}).get("recipe") == "rc-9" and not os.environ.get("RECIPE_OK"):
        if gfx.get("image_stickers") or (gfx.get("stickers") and (gfx.get("headlines") or len(gfx["stickers"]) > 1)):
            out.append(("stickers", "recipe rc-9 (home review) with stickers: they bring the ad look back. `autogfx.py gfx` leaves them out by itself when "
                                    "board.txt is beside the report; the graphic of this recipe is the board's headline"))
        if newest_json(j.get("workdir"), "fx").get("punch"):
            out.append(("punch zoom", "recipe rc-9 (home review) with a punch zoom in fx.json: rerun `autogfx.py fx` (it leaves it out by itself) and post"))
    if j.get("cast") == "family" and report.get("cast") != "family":
        out.append(("family cast", "family cast but the post report is a solo one: put \"cast\": \"family\" in the post_presenter "
                                   "plan and rerun post (pills and subs must stay off the child's face too)"))
    out += [("3D insert", p) for p in insert_problems(j, report)]
    out += [("board headline", p) for p in [*headline_board_problems(j, report, gfx), *headline_shot_problems(j, report, gfx)]]
    out += [("board pills", p) for p in pill_board_problems(j, report, gfx)]
    out += [("product sticker", p) for p in sticker_problems(j, gfx, footage)]
    out += [("own picture", p) for p in borrowed_problems(j, gfx)]
    out += [("voice + subs", p) for p in voice_problems(j, report)]
    if p := case_cover_problem(j):
        out.append(("game case on the poster", p))
    return out


def newest_json(wd, pat):
    """The newest <pat>*.json under the workdir as a dict, {} when there is none or it cannot be read."""
    found = [os.path.join(d, f) for d, _, fs in os.walk(wd or "") for f in fs if re.match(rf"{pat}.*\.json$", f)]
    return read_dict(max(found, key=os.path.getmtime)) if found else {}


def in_post(j):
    """Is the clip itself what is left to make? 🎬 from its start, a Flow job once every shot is approved."""
    if j.get("status") != "open":
        return False
    if j.get("mode") == "gameplay":
        return True
    return j.get("mode") in FLOW_MODES and bool(j.get("shots")) and all(s["state"] == "approved" for s in j["shots"])


def todo_items(j):
    """What the clip on disk still lacks for `deliver`, [(short name, how)]. [] when the job is not at that stage."""
    if not in_post(j):
        return []
    wd = j.get("workdir") or ""
    out = kit_items(j, newest_json(wd, "report"), newest_json(wd, "gfx"), kit_footage(j))
    cover = os.path.join(wd, "cover.jpg")
    why = cover_problem(j, cover) if os.path.exists(cover) else ("no cover.jpg yet: cover_spec.json, then make_poster_cover.py "
                                                                 "(references/poster-cover.md); a frame of the clip is refused")
    return out + ([("poster cover", why)] if why else [])


def kit_footage(j):
    """A 🎬 job about a product, not a game: its sticker is the product cutout."""
    return bool(j.get("twin") or (j.get("order") or {}).get("footage"))


def todo_names(j):
    """The short names only (status, note, the turn gate's order). Never raises: it rides on commands that must not fail for it."""
    try:
        return [k for k, _ in todo_items(j)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, Refused):
        return []


DELIVER_WRITES = ("--post-hook (a new line, templates/hooks.md → Post hook)", "--comment (talks to the viewers: ไหม / ใคร / บ้าง / ?; hooks.md → Comment)",
                  "--hashtags", "--caption (PRE-ORDER / GAME KEY CARD said when the listing says it)", "--hook-id", "--category")


def cmd_todo(j):
    items = todo_items(j)
    if not in_post(j):
        left = [f"shot {s['k']} {s['state']}" for s in j.get("shots") or [] if s["state"] != "approved"]
        return {"job": j["job"], "status": j["status"], "note": "not at the post yet: " + (", ".join(left) or j.get("stage") or j["status"])}
    flags = [f for f in DELIVER_WRITES] + (["--report report.json", "--gfx gfx.json"] if j["mode"] != "gameplay" else ["--gfx gfx.json"])
    if identity_problems(j, None):
        flags.append("--identity match | drift:<what>@<s>")
    return {"job": j["job"], "missing": [{"what": k, "how": how} for k, how in items], "deliver_needs": flags,
            "next": "make what is missing, then `clipjob.py deliver`: it checks this same list" if items else "nothing is missing: `clipjob.py deliver` now"}


LOST_MIN = 6             # letters: «หนึ่ง», «และ» go missing in a reading, not in her voice


def lost_lines(j, report):
    """lespecs-duskfall 2026-12-27: Flow dropped «สามของแท้ประกันครบ», the third reason of a clip that promises three; both readings of the voice missed
    it, the sub was left out in silence and a note in report.json was all. -> flags (Fix decides, --ack)."""
    if j.get("mode") not in FLOW_MODES:
        return []
    out = []
    for k, sc in enumerate(report.get("scenes") or [], 1):
        for p in sc.get("phrases") or [] if isinstance(sc, dict) else []:
            text = str(p.get("text") or "").strip()
            if p.get("status") == "SKIPPED" and p.get("free") == "SKIPPED" and len(re.findall(r"[^\W\d_]", text)) >= LOST_MIN:
                out.append(f"scene{k}: «{text}» is on the board and nobody hears it in the clip (both readings of the voice miss it): the sentence is lost. "
                           "Listen to that second; really gone: tell Fix which line is missing and ask, ส่งแบบนี้ or a new gen")
    return out


def deliver_problems(j, report, gfx, tags, acks=(), footage=False):
    probs = []
    if j["status"] != "open":
        probs.append(f"job is {j['status']}")
    if j["mode"] in FLOW_MODES:
        bad = [f"{s['k']}:{s['state']}" for s in j["shots"] if s["state"] != "approved"]
        if bad:
            probs.append("shots not approved: " + ", ".join(bad))
        stale = [str(s["k"]) for s in j["shots"] if s.get("chain_stale")]
        if stale:
            probs.append("shot(s) " + ", ".join(stale) + " start on a frame that was regenerated — Fix has not "
                         "chosen keep/regen for them yet")
    probs += [p for _, p in kit_items(j, report, gfx, footage)]
    still = still_end_flags(j, report.get("flags") or [], acks)
    if still:
        probs.append(f"{still[0]}. Your own look does not close this one. 3D insert in the clip: `insert3d.py make` again, it lays the rest of the shot at the end "
                     "(0 credits). Else fewer words in the voice or another shot. Only when Fix, told that the picture stands still, says send it: --ack with his words")
    flags = open_flags([*(f for f in report.get("flags") or [] if not FROZEN_RE.search(str(f))), *lost_lines(j, report)], acks)
    if flags:
        probs.append(f"report has {len(flags)} FLAG(s) Fix has not decided on (tell him, then --ack '<flag>=<his call>'): "
                     + " | ".join(flags)[:600])
    if report.get("v_dur") and report.get("a_dur") and abs(report["v_dur"] - report["a_dur"]) > 0.1:
        probs.append(f"audio {report['a_dur']} s != video {report['v_dur']} s")
    probs += [f"hashtags: {p}" for p in hashtag_problems(tags)]
    if not (j.get("link") or "").startswith("https://"):
        probs.append("no https basket link on the job (clipjob.py new --link)")
    return probs


# deli-cs36 2026-12-06: the pen screwdriver became a pistol-grip drill at 2-4 s and 6-7 s of a 📝 clip. Fix's file is
# his review (no idcheck on 📝), and the post sheet - pill and sub moments - never compared it with the photo. One
# answer from the post sheet read (postsheet.py --ref --every) is required; a drift goes to Fix as a note, his call.
IDENTITY_RE = re.compile(r"^(match|drift:\S.*)$")
# samsung-odyssey-g3 / tixx-carpet-17000 12-26 shipped with `drift:ref-is-ad-card`: what is left after these words is the difference
DRIFT_FILLER_RE = re.compile(r"(?:\b(?:the|a|an|is|are|was|only|just|with|has|have|on|in|of|no|not|clean|text|ref\d*|reference|picture|photo|image|pic|ad|ads|advert|card|poster|"
                             r"listing|shop|packshot|infographic|banner|so|cannot|can't|compare|unclear)\b|รูป|ภาพ|อ้างอิง|เป็น|การ์ด|โฆษณา|ร้าน|มี|ข้อความ|[\W_\d])+", re.I)


def identity_problems(j, identity):
    if not (j["mode"] in FLOW_MODES and j.get("refs") and j.get("production") == "prompt"):
        return []
    if not identity:
        return ["--identity match | drift:<what>@<s>: 📝 shots skip idcheck, so the post sheet read answers it — "
                "postsheet.py <final> --ref <refN.jpg> --every 1.5 (frame-check.md → Product identity)"]
    if not IDENTITY_RE.match(identity.strip()):
        return [f"--identity {identity!r}: match, or drift:<what>@<s> (e.g. 'drift:pen driver turns into a drill@2-4s')"]
    if identity.strip() != "match" and not DRIFT_FILLER_RE.sub("", identity.strip()[6:].partition("@")[0]):
        seen = [d for s in j.get("shots") or [] for d in ((s.get("gates") or {}).get("look") or {}).get("seen") or []]
        return [f"--identity {identity!r} names no difference: it says what kind of picture the reference is. Fix reads this line, so write what is different on "
                "the product (`drift:screen squarer than the photo@0-4s`)" + (f". The look at his files saw: {' / '.join(seen[:3])}" if seen else
                ". Open the post sheet next to the reference once more; nothing different = match")]
    return []


def drift_text(j, identity):
    return (f"ℹ️ {j['product']}: ในคลิปที่ส่ง สินค้าไม่ตรงรูป — {identity[6:].strip()[:300]}\n"
            "post แก้ไม่ได้ ถ้าจะ gen ช็อตนั้นใหม่บอกไอยูได้ (เครดิตบัญชีฟิก) · ปล่อยไว้ก็ได้")


# ---------------------------------------------------------------- I/O
def path_of(job):
    return os.path.join(DIR, f"{job}.json")


def load(job):
    p = path_of(job)
    if not os.path.exists(p):
        raise Refused(f"no job {job} (clipjob.py status lists open jobs)")
    return json.load(open(p, encoding="utf-8"))


def save(j):
    os.makedirs(DIR, exist_ok=True)
    tmp = path_of(j["job"]) + ".tmp"
    json.dump(j, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path_of(j["job"]))


def pacing_get():
    p = os.path.join(DIR, "pacing.json")
    return json.load(open(p)).get("last_reserve") if os.path.exists(p) else None


def pacing_set(t):
    os.makedirs(DIR, exist_ok=True)
    json.dump({"last_reserve": t, "at": iso(t)}, open(os.path.join(DIR, "pacing.json"), "w"))


def ffprobe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,codec_name,width,height:format=duration,bit_rate", "-of", "json", path],
                       capture_output=True, text=True)
    if p.returncode:
        return None
    js = json.loads(p.stdout)
    v = next((s for s in js.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        return None
    fmt = js.get("format", {})
    return {"w": int(v.get("width") or 0), "h": int(v.get("height") or 0), "vcodec": v.get("codec_name"),
            "dur": float(fmt.get("duration") or 0), "kbps": int(int(fmt.get("bit_rate") or 0) / 1000),
            "has_audio": any(s.get("codec_type") == "audio" for s in js.get("streams", []))}


def av_durations(path):
    """-> (video_s, audio_s) from the streams, None for a missing stream."""
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", path],
                       capture_output=True, text=True)
    if p.returncode:
        return None, None
    d = {}
    for st in json.loads(p.stdout).get("streams", []):
        try:
            d.setdefault(st.get("codec_type"), float(st.get("duration")))
        except (TypeError, ValueError):
            pass
    return d.get("video"), d.get("audio")


def repeats_gate(raw, script):
    """detect_repeats on a presenter shot -> (gate, file_to_use, asr_text)."""
    cut = os.path.splitext(raw)[0] + "_cut.mp4"
    p = subprocess.run(["uv", "run", "--with", "faster-whisper", "--with", "numpy", "python",
                        os.path.join(HERE, "detect_repeats.py"), raw, "--script", script, "--cut", cut],
                       capture_output=True, text=True)
    if p.returncode == 75:               # heavylock: another heavy job is running
        raise Refused(f"detect_repeats could not start: {p.stderr.strip()[-300:]}")
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False, "note": f"detect_repeats exit {p.returncode}: {p.stderr[-200:]}"}, raw, ""
    if p.returncode == 0:
        return {"ok": True, "note": ""}, raw, out.get("asr", "")
    if p.returncode == 3 and out.get("cut_file"):
        cut_s = "; ".join(f"{r['text']} @{r['t0']}s" for r in out["repeats"])
        return {"ok": True, "note": f"ตัดคำซ้ำแล้ว: {cut_s}"}, out["cut_file"], out.get("asr", "")
    return {"ok": False, "note": f"detect_repeats exit {p.returncode}"}, raw, out.get("asr", "")


def tg(method, payload=None, files=None):
    if os.environ.get("CLIPJOB_NO_TG"):
        return {"message_id": 0}
    sys.path.insert(0, HERE)
    from send_clip import read_token
    tok = read_token()
    url = f"https://api.telegram.org/bot{tok}/{method}"
    if files:
        args = ["curl", "-s", "-m", "120"]
        for k, v in (payload or {}).items():
            args += ["-F", f"{k}={v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}"]
        for k, v in files.items():
            args += ["-F", f"{k}=@{v}"]
        r = subprocess.run(args + [url], capture_output=True, text=True)
        js = json.loads(r.stdout or "{}")
    else:
        req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                                     headers={"content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            js = json.loads(r.read())
    if not js.get("ok") or not js.get("result", {}).get("message_id"):
        raise Refused(f"Telegram {method} failed: {str(js)[:300]}")
    return js["result"]


def html_escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def review_keyboard(job, k, approve=True, regen_first=False):
    row = ([{"text": f"{APPROVE} ช็อต {k} · {job}"}] if approve else []) + [{"text": f"{REGEN} ช็อต {k} · {job}"}]
    if regen_first:
        row.reverse()
    return {"keyboard": [row], "one_time_keyboard": True, "resize_keyboard": True}


def open_keyboard(j, first=None):
    """ONE reply keyboard with a ✅/🔁 row for every shot still in review (`first` on top), or None. Telegram shows
    only the newest reply keyboard: scotchbrite-mop 2026-11-29 sent shot 2's review, then shot 1's regen review
    (its keyboard replaced shot 2's), then 'รับทราบ ช็อต 1' removed the keyboard — Fix: "ไม่เห็นมีปุ่มมาให้ผมกด"."""
    ks = [s["k"] for s in j["shots"] if s["state"] == "in_review" or s["k"] == first]
    ks.sort(key=lambda k: (k != first, k))
    rows = [review_keyboard(j["job"], k, regen_first=((shot(j, k).get("gates") or {}).get("identity") or {}).get("kind")
                                          == "count")["keyboard"][0] for k in ks]
    return {"keyboard": rows, "one_time_keyboard": True, "resize_keyboard": True} if rows else None


def notify(text, keyboard=None):
    """Best-effort message to Fix. -> True when sent."""
    try:
        tg("sendMessage", {"chat_id": CHAT, "text": text,
                           "reply_markup": keyboard or {"remove_keyboard": True}})
        return True
    except (Refused, OSError, ValueError):
        return False


def stale_text(j, k):
    return (f"⚠️ ช็อต {k} · {j['product']}\nช็อตนี้เริ่มจากเฟรมท้ายของช็อต {k - 1} ชุดเดิม ซึ่งกำลัง gen ใหม่ "
            f"ภาพตรงรอยต่ออาจไม่ต่อเนื่อง\nผ่าน = เก็บช็อต {k} ไว้ · gen ใหม่ = ทำช็อต {k} ใหม่ต่อจากช็อต {k - 1} ชุดใหม่"
            + (" (เสียเครดิต)" if j["production"] == "auto" else ""))


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def last_frame(video, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.1", "-i", video, "-frames:v", "1", "-update", "1",
                    out], check=False)
    return out if os.path.exists(out) else None


SCAN_Q = ("In ANY tile: a face, head, hair, shoulder, torso or a second person (check the tile EDGES); an arm shown "
          "above the forearm; text or a brand name drawn on a prop; a room or product load state that differs from the "
          "previous shot; a third hand, extra or fused fingers, a hand passing through the product; a product in "
          "mid-air with no hand or surface under it. Answer per tile number; one hit = --frame flag:<what, which tile>.")


def file_sig(path):
    st = os.stat(path)
    return [os.path.abspath(path), st.st_size, int(st.st_mtime)]


def scan_sheets(video, prefix):
    """Tile one frame every 0.5 s, 10 tiles per sheet (5x2, 320 px wide each): a 3-frame check misses what lasts <1 s."""
    for old in glob.glob(prefix + "*.jpg"):
        os.remove(old)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vf", "fps=2,scale=320:-1,tile=5x2",
                    "-q:v", "3", prefix + "%d.jpg"], check=False)
    return sorted(glob.glob(prefix + "*.jpg"))


ID_FRACS = (0.05, 0.25, 0.45, 0.65, 0.85)   # + the last frame: aukey-pby92 morphed between 2 s and 5 s


BODY_Q = (" ALSO, in every shot tile: count the arms and hands of the person (more than TWO arms or TWO hands, an "
          "arm or hand with no shoulder behind it, a hand growing from the product = LIMBS) and say whether every "
          "product item is worn, held in a hand or resting on a surface (an item hanging in the air with nothing "
          "under it = FLOAT). Either one = --frame flag:limbs:<tiles> / flag:float:<tiles>. When the product is picked "
          "up during the shot, compare the spot it was standing on before and after: another one like it, or a part of "
          "it, still there afterwards = LEFTOVER; held without having been visible in any earlier tile = POP-IN "
          "(--frame flag:leftover:<tiles> / flag:pop-in:<tiles>).")


def id_question(n_refs, times, body=False):
    tiles = [f"tile {i} = REFERENCE photo {i}" for i in range(1, n_refs + 1)]
    tiles += [f"tile {n_refs + i} = shot at {t:.1f} s" for i, t in enumerate(times, 1)]
    return ("Tiles left to right: " + "; ".join(tiles) + ". FIRST, without naming the product: the outline of the product in tile 1 "
            "part by part from front end to rear end (form, colour, how long each part is against the others, where the "
            "grip sits), then the same for the product in the shot tiles, on its own. A part the other list does not "
            "have, or another proportion, is DRIFT even when both are the same kind of product. THEN compare EVERY shot tile with the reference: body shape and "
            "thickness, colour/finish, screen/display size and position, ports, built-in cables, straps, printed "
            "logo. Name each part that differs and in which tiles; a product that changes BETWEEN tiles is drift too. "
            "Answer MATCH, DRIFT: <part, tiles>, COUNT: <part count that differs> (compartments, buttons, pieces) or "
            "PRESENTER: <face/hair differs>. Then ready … --identity match|drift:<what>|count:<what>|presenter:<what>"
            + (BODY_Q if body else ""))


def id_sheet(raw, refs, out, dur):
    """refs + 6 frames of the shot, one row, 360 px tall."""
    wd = os.path.dirname(out)
    times = [round(dur * f, 2) for f in ID_FRACS] + [max(0.0, round(dur - 0.1, 2))]
    parts = []
    for i, r in enumerate(refs[:2]):
        parts.append(r)
    for i, t in enumerate(times):
        f = os.path.join(wd, f"_id_{i}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", raw, "-frames:v", "1", "-update", "1",
                        f], check=False)
        if os.path.exists(f):
            parts.append(f)
    n = len(parts)
    graph = ";".join(f"[{i}:v]scale=-2:360,setsar=1[v{i}]" for i in range(n))
    graph += ";" + "".join(f"[v{i}]" for i in range(n)) + f"hstack=inputs={n}[o]"
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f in parts:
        cmd += ["-i", f]
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[o]", "-frames:v", "1", "-q:v", "3", out], check=False)
    for f in parts:
        if os.path.basename(f).startswith("_id_"):
            os.remove(f)
    return (out if os.path.exists(out) else None), times


BAND_TH = {"top": "บนสุด", "upper": "บน", "upper-middle": "กลางบน", "lower-middle": "กลางล่าง", "lower": "ล่าง",
           "bottom": "ล่างสุด"}


def prod_check(raw, refs, out):
    """prodcheck.py: does the product change colour inside the shot (pixels, 0 vision)."""
    args = [a for r in refs if os.path.exists(r) for a in ("--ref", r)]
    if not args:
        return {"verdict": "no-ref"}
    try:
        p = subprocess.run(["uv", "run", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
                            os.path.join(HERE, "prodcheck.py"), raw, *args, "--sheet", out],
                           capture_output=True, text=True, timeout=600)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError) as e:
        return {"verdict": "error", "why": str(e)[:200]}


def pixel_flags(px, thai=False):
    out = []
    for name, r in ((px or {}).get("refs") or {}).items():
        for f in r.get("flags") or []:
            out.append(f"สีส่วน{BAND_TH.get(f['band'], f['band'])}ของสินค้าเปลี่ยน {f['from']:.1f}–{f['to']:.1f} วิ "
                       f"(ΔE {f['de']}, {name})" if thai else
                       f"{f['band']} band of the product changed colour {f['from']:.1f}-{f['to']:.1f} s "
                       f"(ΔE {f['de']} vs its first matched frame, {name})")
    return out


def parts_check(raw, refs, out):
    """partcheck.py: is the product built like the reference (blind quiz; never blocks when it cannot read)."""
    if os.environ.get("CLIPJOB_NO_PARTS"):
        return {"verdict": "skipped", "flags": []}
    args = [a for r in refs[:2] if os.path.exists(r) for a in ("--ref", r)]
    if not args:
        return {"verdict": "no-ref", "flags": []}
    try:
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "opencv-python-headless<5", "--with", "numpy",
                            "python", os.path.join(HERE, "partcheck.py"), raw, *args, "--sheet", out],
                           capture_output=True, text=True, timeout=120)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        return {"verdict": r.get("verdict", "unread"), "flags": r.get("flags") or [],
                **{n: r[n] for n in ("why", "sheet", "ask_vision") if r.get(n)}}
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        return {"verdict": "unread", "why": str(e)[:200], "flags": []}


def shape_check(j, raw):
    """shaperead.py shot: the rendered product outlined alone, against the outline of the picture. A ⚠ line for Fix and the facts for
    IU's identity read; never a stop (2 known wrong products of 28 replayed were both caught). An outline IU wrote by hand counts
    too: a row only stays when the picture itself shows A's side, so an option the picture does not show raises nothing."""
    sh = (j.get("photo") or {}).get("shape")
    if not sh or toolshape.is_soft(j.get("product")) or not os.path.exists(j["photo"].get("file") or ""):
        return None
    if sh.get("by") == "hand" and not sh["en"][0].isascii():       # a Thai one from before set_shape refused it: nothing to compare by
        return {"verdict": "unread", "why": "the outline set by hand is not in English", "flags": []}
    r = shaperead("shot", j["photo"]["file"], "--raw", raw, data={"a": sh["en"]}, timeout=150)
    if "rows" not in r:
        return {"verdict": "unread", "why": r.get("error") or "", "flags": []}
    return {"verdict": "change" if r["rows"] else "ok", "flags": [f"{x['part']}: the picture = {x['a']}; the shot = {x['b']}" for x in r["rows"]],
            "sold": sh["en"][0], "drawn": r.get("seen") or ""}


OPUSREAD = os.path.join(HERE, "..", "..", "gameplay-clips", "scripts", "opusread.py")


def opus_look(sheet, refs):
    """Opus 5.6 on the identity sheet: what a buyer would notice -> {"verdict", "differences"} | {"error"} (never blocks).
    Replay 2026-12-24 over 77 sheets: 20 `wrong`, about 18 of them true by eye (nailgun-1 another tool, nobuckle-belt-h three prongs for
    two), and most had gone to Fix with every gate green. He had taken many of them as they were: a note, never a stop."""
    try:
        p = subprocess.run([sys.executable, OPUSREAD, "product", sheet, "--refs", str(refs)], capture_output=True, text=True, timeout=90)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        return {"error": type(e).__name__}


def hand_count(j, k, raw):
    """Opus 5.6 counts the hands in one frame per 0.5 s -> {"tiles", "over"} | {"error"} | None (a child is in it too, or no person). A note,
    never a stop. IU's own frame read has BODY_Q's question and passed rolling-cart-4tier's three hands (12-25)."""
    if j.get("mode") not in HANDS_MODES or j.get("cast"):
        return None
    try:
        sheets = scan_sheets(raw, os.path.join(j["workdir"], f"shot{k}_hands"))
        if not sheets:
            return {"error": "no sheet"}
        p = subprocess.run([sys.executable, OPUSREAD, "hands", *sheets], capture_output=True, text=True, timeout=100)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        return {"error": type(e).__name__}


def spans(times, step=0.5):
    """[0.0, 0.5, 2.0] -> "0-1, 2-2.5" (each time stands for the half second after it)."""
    out = []
    for t in sorted(times):
        if out and t - out[-1][1] < 0.01:
            out[-1][1] = t + step
        else:
            out.append([t, t + step])
    return ", ".join(f"{a:g}-{b:g}" for a, b in out)


def hands_gate(hc):
    over = (hc or {}).get("over") or []
    if not over:
        return None
    where = next((o["where"] for o in sorted(over, key=lambda o: -o["hands"]) if o.get("where")), "")
    return {"ok": True, "warn": True, "note": f"เห็นมือเกิน 2 ข้าง วินาทีที่ {spans([o['s'] for o in over])}" + (f" ({where})" if where else "")}


def person_gate(j, hc):
    """✋: a person's face or head in the picture -> a failed gate with the seconds, else None. hanse-uv-10 and bimosonic-10 2027-01-01: a whole
    presenter in a hands clip, and the 📝 file was approved the moment it came back."""
    seen = (hc or {}).get("faces") or []
    if j.get("mode") != "hands" or not seen:
        return None
    return {"ok": False, "note": f"คลิปมือแต่เห็นหน้าคน วินาทีที่ {spans(seen)}", "seen": seen}


def her_voice(j, k, face, t):
    """A face in a ✋ shot: does she speak (t = hervoice.ask of the file)? Kept on the shot (hervoice.talking reads it at the build) and told to Fix next to the
    seconds of her face."""
    import hervoice
    shot(j, k)["talks"] = t
    if hervoice.on_her_face(t, face["seen"]):
        face["note"] += f" · เธอพูดว่า «{t['text']}» วินาทีที่ {t['t0']:.1f}-{t['t1']:.1f} ถ้าให้ผ่าน คลิปจะใช้เสียงเธอ ไม่ใส่เสียงพากย์ทับ"
    return face


def pixel_summary(px):
    return {"verdict": (px or {}).get("verdict"), "flags": pixel_flags(px), **({"sheet": px["sheet"]} if
                                                                                (px or {}).get("sheet") else {})}


def cmd_idcheck(j, k, raw):
    need_flow(j)
    if not j["refs"]:
        raise Refused("job has no reference photo to compare against")
    if not raw or not os.path.exists(raw):
        raise Refused(f"no such file: {raw}")
    info = ffprobe(raw)
    if not info or not info["dur"]:
        raise Refused(f"ffprobe cannot read {raw}")
    sheet, times = id_sheet(raw, j["refs"], os.path.join(j["workdir"], f"shot{k}_id.jpg"), info["dur"])
    if not sheet:
        raise Refused(f"ffmpeg made no identity sheet from {raw}")
    with ThreadPoolExecutor(5) as ex:             # side by side: Hermes' terminal kills a command at 180 s
        px = ex.submit(prod_check, raw, j["refs"], os.path.join(j["workdir"], f"shot{k}_prod.jpg"))
        parts = ex.submit(parts_check, raw, j["refs"], os.path.join(j["workdir"], f"shot{k}_parts.jpg"))
        shape = ex.submit(shape_check, j, raw)
        look = ex.submit(opus_look, sheet, min(len(j["refs"]), 2))
        count = ex.submit(hand_count, j, k, raw)
        px, parts, shape, look = pixel_summary(px.result()), parts.result(), shape.result(), look.result()
        count = count.result()
    soft = toolshape.is_soft(j.get("product"))
    if soft and parts["verdict"] == "change":     # a fold reads as another part (ergolab-duvet 12-20): kept as a reading, asks nothing
        parts = {**parts, "verdict": "soft"}
    sig = file_sig(raw)
    if parts["verdict"] == "change" and sig not in j.setdefault("parts_flagged", []):
        j["parts_flagged"].append(sig)
    shot(j, k)["idcheck"] = {"sig": file_sig(raw), "sheet": sheet, "pixel": px, "parts": parts, "look": look, **({"shape": shape} if shape else {}),
                             **({"hands": count} if count else {})}
    log(j, f"idcheck shot {k}" + (f" pixel: {'; '.join(px['flags'])}" if px["flags"] else "")
        + (f" parts: {'; '.join(parts['flags'])}" if parts["flags"] else f" parts: {parts['verdict']}")
        + (f" shape: {'; '.join(shape['flags']) or shape['verdict']}" if shape else "")
        + f" look: {look.get('error') or '; '.join([look['verdict'], *look['differences']])}"
        + (f" hands: {count.get('error') or '; '.join(g['note'] for g in (hands_gate(count), person_gate(j, count)) if g) or 'ok'}" if count else ""))
    q = id_question(min(len(j["refs"]), 2), times, body=j.get("mode") in HANDS_MODES) + (seen := showrule.look_for({**j, "must_show": [
        r for r in j.get("must_show") or [] if r.get("shot") == k]}))
    nxt = (f"ONE vision_analyze on the sheet, then clipjob.py ready {j['job']} {k} --raw {raw} "
           "--frame pass|flag:<…> --identity match|drift:<…>|count:<…>|presenter:<…>")
    if seen:
        nxt += (f" — Fix ordered to see «{j['order']['show']}»: vision does not find it = --frame flag:<what is missing>, and say so to him "
                "with the shot")
    if px["verdict"] == "change":
        q += (" PIXEL CHECK (measured): " + "; ".join(px["flags"]) + ". Look at that part of the product in every "
              "shot tile against the reference and say whether its colour really changed.")
        nxt += (" — the pixel check found a colour change: `--identity match` also needs --pixel-ok \"<what "
                "covers or lights it>\"; a real change is --identity drift:<part, from s>. "
                f"{px.get('sheet') or ''} shows the product straightened at those moments if the id sheet is unclear")
    if parts["verdict"] == "change":
        nxt += (f" — the parts check says the shot draws a different product ({'; '.join(parts['flags'])}). ONE more "
                f"vision_analyze on {parts.get('sheet') or sheet} with parts.ask_vision, word for word (it holds only "
                "the shot: a picture with the reference in it makes vision answer MATCH). It sees what the check saw = "
                "--identity drift:<part>. It sees the as-sold option = --identity match --parts-ok \"<its answer>\"")
    if shape and shape["flags"]:
        nxt += (f" — SHAPE CHECK: the picture and the shot were outlined apart, and differ ({'; '.join(shape['flags'])}). As sold: "
                f"\"{shape['sold']}\". Drawn: \"{shape['drawn']}\". A sheet with the reference in it makes vision answer MATCH "
                "(cm-atmos2-pro-gold 12-20), so its MATCH does not settle this: the same big part differs in these two texts = "
                "--identity drift:<part>. Fix sees the ⚠️ line either way")
    if look.get("verdict") == "wrong":
        nxt += (f" — LOOK CHECK (Opus): {'; '.join(look['differences'])}. `ready --identity match` is refused on this file: pass it as "
                f"{look_drift(look)}. That is a line for Fix, who decides; by itself it is no reason for another gen")
    if over := hands_gate(count):
        nxt += (f" — HAND COUNT (Opus): {over['note']}. Look at those seconds yourself; you see it too = --frame flag:limbs:<seconds>. `ready` tells "
                "Fix either way: never say the shot passed everything")
    if face := person_gate(j, count):
        nxt += (f" — A PERSON IN A ✋ SHOT (Opus): {face['note']}. `ready` fails the shot on it and Fix decides: say it in the message, and look in "
                f"shot{k}.txt for the words that asked for her")
    return {"shot": k, "sheet": sheet, "pixel": px, "parts": parts, **({"shape": shape} if shape else {}), "look": look,
            **({"hands": count} if count else {}), "ask_vision": q, "next": nxt}


def parse_identity(arg):
    if arg == "match":
        return {"ok": True, "note": ""}
    kind, _, what = (arg or "").partition(":")
    if kind in IDENTITY_KINDS and what.strip():
        return {"ok": False, "kind": kind, "note": f"{IDENTITY_KINDS[kind]}: {what.strip()}"}
    raise Refused("--identity must be match | drift:<product part that differs> | count:<part count that differs, "
                  "e.g. 2 compartments vs 3> | presenter:<how her face/hair differs> (from the idcheck sheet)")


def cmd_scan(j, k, raw):
    if j["mode"] not in FLOW_MODES:
        raise Refused(f"mode {j['mode']} has no Flow shots")
    if not raw or not os.path.exists(raw):
        raise Refused(f"no such file: {raw}")
    sheets = scan_sheets(raw, os.path.join(j["workdir"], f"shot{k}_scan"))
    if not sheets:
        raise Refused(f"ffmpeg made no sheet from {raw}")
    shot(j, k)["scan"] = {"sig": file_sig(raw), "sheets": sheets}
    log(j, f"scan shot {k}: {len(sheets)} sheet(s)")
    return {"shot": k, "sheets": sheets, "ask_vision": SCAN_Q,
            "next": "one vision_analyze per sheet, then clipjob.py ready … --frame pass|flag:<what>"}


# ---------------------------------------------------------------- commands
def cmd_shots(j, spec_path):
    """Write every shot<K>.txt from the spec (shotbuild.py) and run the prompt gates pack/reserve run."""
    if j["mode"] not in FLOW_MODES or not j.get("shots"):
        raise Refused("shots is for a Flow job after `new` (🧑/📦/✋ with --shots)")
    sys.path.insert(0, HERE)
    import shotbuild
    import recipe
    spec = shotbuild.load_spec(spec_path)
    spec["look"] = recipe.look((j.get("board") or {}).get("recipe"))       # the stamped recipe decides the style card, not the spec
    n = len(j["shots"])
    import footrule
    probs = shotbuild.spec_problems(spec, j["mode"], n) + shotbuild.parts_problems(spec, j.get("product"))
    if j["mode"] == "presenter" and footrule.is_shoe(j.get("product")) and not os.environ.get(footrule.OVERRIDE):
        spec["footwear"] = True                            # shotbuild: the style card must not end on the shoe held up
        probs = [p for p in probs if "at chest height" not in p]
    shape = ref_shape(j, shotbuild)
    card = (j.get("photo") or {}).get("verdict") in ("card", "painted")
    written = dict(spec)                          # a `ring` in the read outline is not a part IU has to pose
    shape_probs, shape_note = spec_shape(j, spec)
    probs += shape_probs + particle_problems(j, spec) + insert_spec_problems(j, spec)
    if not os.environ.get(showrule.SHOW_OVERRIDE):
        probs += showrule.show_problems(spec, (j.get("order") or {}).get("show"))
    if not os.environ.get(showrule.SCREEN_OVERRIDE):
        outline = (j.get("photo") or {}).get("shape") or {}
        probs += showrule.screen_problems(spec, j.get("product"), outline.get("en") or ())
        if spec.get("shape") and showrule.screen_state(spec)[0] == "lit":
            read, spec["shape"] = spec["shape"], showrule.lit_words(spec["shape"])
            shape_note = shape_note.replace(str(read), spec["shape"])
    slip = number_slips(j, [str(x.get("vo") or "") for x in spec.get("shots") or []])
    if slip:
        probs.append(slip)
    if (j.get("board") or {}).get("recipe") and j["mode"] in HANDS_MODES:
        probs += [f"shot {k}: no `camera` — copy the board's กล้อง: for this shot (recipe "
                  f"{j['board']['recipe']}, Fix 12-21: not just standing and talking)"
                  for k, sh in enumerate(spec.get("shots") or [], 1) if not str(sh.get("camera") or "").strip()]
    if spec["look"] == "ugc" and not os.environ.get(recipe.OVERRIDE) and (p := recipe.ugc_set_problem(spec.get("set"))):
        probs.append(p)
    if (j.get("board") or {}).get("recipe") == "rc-8" and not os.environ.get("RECIPE_OK"):
        probs += recipe.standing_spec_problems(spec, j.get("real_size"), toolshape.is_soft(j.get("product")))
    if not os.environ.get("COUNT_OK"):
        import countcue
        probs += countcue.spec_problems(spec, [shot_seconds(s) for s in j["shots"]])
    probs += outfit_problems(j, spec) + outfit_colour_problems(j, spec)
    can = j["mode"] == "presenter" and not os.environ.get("SPRAY_OK")
    if j["mode"] == "presenter":
        import sprayrule
        probs += recipe.walk_problems(_read(os.path.join(j["workdir"], "board.txt")), spec)
        probs += sprayrule.spec_problems(spec, j.get("product")) if can else []
        probs += [] if os.environ.get(footrule.OVERRIDE) else footrule.spec_problems(spec, j.get("product"))
        import heldrule
        probs += [] if os.environ.get(heldrule.OVERRIDE) else heldrule.spec_problems(spec)
    probs += toolshape.problems(spec, j.get("product"), card)
    probs += shotbuild.outline_problems(spec, j.get("product"), shape) + shotbuild.part_problems(written, j.get("product"), shape)
    import proportion
    probs += proportion.problems(spec, f"{j.get('product') or ''} {order_title(j)}", j.get("real_size"), toolshape.is_soft(j.get("product")))
    probs += proportion.game_problems(spec, j.get("product"))
    if "real_size" not in j:
        probs.append(f"no real size on the job: clipjob.py size {j['job']} \"<listing size, e.g. 4x3x2.5 นิ้ว>\" (title / "
                     "infographic — the photo gate reads it) or --unknown \"<why>\"; the spec's `size` words come from it")
    if probs:
        note_shots_gate(j, [s["k"] for s in j["shots"] if s["state"] in ("pending", "packed", "regen_approved")], "; ".join(probs))
        log(j, "shots refused: " + os.path.basename(spec_path)); save(j)
        raise Refused(f"{spec_path}: " + "; ".join(probs))
    # a submitted / approved shot keeps its file: the approved artifact is the prompt that rendered it
    ks = [k for k in range(1, n + 1) if shot(j, k)["state"] in ("pending", "packed", "regen_approved")]
    if not ks:
        raise Refused("no shot takes a new prompt: each one is submitted, in review or approved, and its shot<K>.txt "
                      "is the prompt Flow rendered (a regen Fix approves reopens that shot)")
    j["must_show"] = [r for r in spec.get("must_show") or [] if isinstance(r, dict)]
    if can:
        sprayrule.hold(spec, j.get("product"))
    hits = shotbuild.write_all(spec, j["workdir"], j["mode"], n, j.get("cast"), j.get("kid"), ks, card=card)
    gates = {}
    for k in ks:
        bad = [f"style word(s) outside the ON-SCREEN block: {', '.join(hits[k])} — reword the spec"] if hits[k] else []
        for chk in (cta_order_check, name_check, look_check, cast_check, spec_check, shade_check, vo_rate_check, hands_check,
                    lite_action_check, letter_wall_check, faceless_check):
            try:
                chk(j, k)
            except Refused as e:
                bad.append(str(e))
        gates[k] = bad or "ok"
    note_shots_gate(j, ks, gates=gates)
    log(j, "shots written from " + os.path.basename(spec_path)
        + ("" if all(v == "ok" for v in gates.values()) else " (gates failed)"))
    save(j)
    ok = all(v == "ok" for v in gates.values())
    warns = {k: w for k, w in shotbuild.negation_warnings(spec).items() if k in ks}
    return {"job": j["job"], "wrote": [os.path.join(j["workdir"], f"shot{k}.txt") for k in ks],
            **({"warnings": warns} if warns else {}), **({"shape": shape_note} if shape_note else {}),
            **({"kept": [k for k in range(1, n + 1) if k not in ks]} if len(ks) < n else {}), "gates": gates, "next": (shots_next(j) if ok else
                                     "fix the spec (never the shot files by hand) and run `shots` again")}


CLOTHES_TH_RE = re.compile(r"(?:สวม|ใส่|แต่ง)?(?:เสื้อ|กางเกง|กระโปรง|เดรส|ชุด(?=[ก-๙]*(?:นอน|ทำงาน|ลำลอง|กีฬา|เดรส|คลุม|สูท|ไทย|วอร์ม|ยีน))|"
                           r"สูท|แจ็[คก]เก็ต|ฮู้ด|คาร์ดิแกน|ผ้ากันเปื้อน)[^\s,·()]*")
CLOTHES_EN_RE = re.compile(r"\b(?:wear(?:s|ing)?|dressed|shirts?|t-shirts?|tees?|blouse|dress|robe|bathrobe|sweater|hoodie|jacket|cardigan|jeans|"
                           r"trousers|pants|shorts|skirt|suit|apron|uniform|polo|tank top|camisole|pyjamas|pajamas|overalls|outfit)\b", re.I)
CLOTHES_LINE_RE = re.compile(r"^\W*(?:Set|ฉาก|Presenter|พรีเซน\S*)\s*:.*$", re.M | re.I)


# the product IS a garment: the word is not what the thing clips to, irons, dries or stores ("ไมค์หนีบปกเสื้อ" is a microphone)
CLOTHES_PRODUCT_RE = re.compile(r"(?<!ปก)(?<!หนีบ)(?<!แขวน)(?<!รีด)(?<!ซัก)(?<!ตู้)(?<!พับ)(?<!เก็บ)(?<!อบ)(?<!ตาก)(?<!ราว)"
                                r"(?:เสื้อ(?!ผ้า)|กางเกง|กระโปรง|เดรส|สูท|แจ็[คก]เก็ต|ฮู้ด|คาร์ดิแกน)|ชุด(?:นอน|เดรส|วอร์ม|กีฬา|ว่ายน้ำ)")


# garments of the look line; a phrase = up to the next comma / "and" / "with", and the colour may stand after the noun ("a polo shirt in soft cream")
GARMENT_RE = re.compile(r"\b(?:t-?shirts?|shirts?|tees?|tops?|blouses?|dress|robe|sweaters?|hoodie|jacket|cardigan|jeans|denim|trousers|pants|shorts|skirt|"
                        r"suit|apron|polo|camisole|py?jamas?|overalls|vest|leggings|joggers|sweatpants|chinos)\b", re.I)
WEAR_RE = re.compile(r"\b(?:wear(?:s|ing)|dressed in)\b([^.;\n]*)", re.I)
COLOUR_RE = re.compile(r"\b(?:white|black|cream|ivory|beige|gr[ae]y|charcoal|navy|blue|red|pink|green|olive|khaki|brown|tan|yellow|orange|purple|lilac|lavender|"
                       r"mint|teal|mustard|peach|coral|maroon|burgundy|turquoise|gold|silver|sage|camel|sand|oatmeal|mocha|nude|rose|dark|light|pastel|"
                       r"earth[- ]tones?|denim|jeans)\b|-(?:white|blue|gr[ae]y|green|brown|pink)\b", re.I)


def colourless(line):
    """The garments of a look line that have no colour of their own."""
    parts = [p for m in WEAR_RE.finditer(str(line or "")) for p in re.split(r",|\band\b|\bwith\b|\bover\b|\bunder\b", m.group(1))]
    return [" ".join(p.split()) for p in parts if GARMENT_RE.search(p) and not COLOUR_RE.search(p)]


def outfit_colour_problems(j, spec):
    """Two shots, one outfit: a garment without a colour is drawn twice. air-mattress-pvc 2026-12-25: «comfortable lounge pants» came back cream in
    shot 1 and grey-brown in shot 2."""
    if j.get("mode") != "presenter" or len(spec.get("shots") or []) < 2 or os.environ.get("OUTFIT_OK") \
            or CLOTHES_PRODUCT_RE.search(j.get("product") or "") or CLOTHES_EN_RE.search(j.get("product") or ""):
        return []
    bare = colourless(spec.get("presenter"))
    return [f"`presenter`: no colour on {' / '.join(f'«{b}»' for b in bare)}. Every garment of a clip with 2+ shots carries its colour (`beige lounge "
            "pants`), or Flow picks a new one per shot (air-mattress-pvc 12-25: cream, then grey-brown)"] if bare else []


def outfit_problems(j, spec):
    """What the board dresses her in reaches the prompt. akam-4g-solar-cam 2026-12-23: the board Fix passed said เสื้อเชิ้ตลำลองสีขาว, no
    word of it was in shots.json and Flow drew a light-blue camisole; the same words were lost on sony-dualsense, cx750-white and
    wireless-mic-amp. OUTFIT_OK=1 = Fix dropped it. A product that is clothing has its own rules (look_check)."""
    if j.get("mode") != "presenter" or os.environ.get("OUTFIT_OK") or CLOTHES_PRODUCT_RE.search(j.get("product") or "") \
            or CLOTHES_EN_RE.search(j.get("product") or ""):
        return []
    try:
        with open(os.path.join(j["workdir"], "board.txt"), encoding="utf-8") as f:
            lines = CLOTHES_LINE_RE.findall(f.read())
    except OSError:
        return []
    said = next((m.group(0) for ln in lines if (m := CLOTHES_TH_RE.search(ln))), None)
    if not said:
        return []
    acts = [a for s in spec.get("shots") or [] for a in s.get("actions") or []]
    if any(CLOTHES_EN_RE.search(str(x or "")) for x in (spec.get("presenter"), spec.get("set"), *acts)):
        return []
    return [f"the board Fix passed dresses her in «{said}» and no field says it: add `wearing <that, in English, with its colour>` to "
            "`presenter` (akam 12-23: left out, Flow drew a camisole). OUTFIT_OK=1 only when Fix dropped it"]


def letter_wall_check(j, k):
    """A field written letter by letter never reaches Flow again (pack / reserve: a file written before the fix or by hand)."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if not os.path.exists(path):
        return
    sys.path.insert(0, HERE)
    import shotbuild
    with open(path, encoding="utf-8") as f:
        why = shotbuild.letter_wall(f.read())
    if why:
        raise Refused(f"shot {k} ({path}): {why}")


def faceless_check(j, k):
    """✋: no numbered action puts a person in front of the camera (pack / reserve: a file written before the rule or by hand)."""
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if j.get("mode") != "hands" or not os.path.exists(path):
        return
    import facelessrule
    with open(path, encoding="utf-8") as f:
        why = facelessrule.prompt_problem(f.read())
    if why:
        raise Refused(f"shot {k} ({path}): {why}")


def shots_gate_check(j, k):
    """Nothing is spent on a prompt its own gates refused. caspace-duo2 12-18 12:11: `shots` said gates failed, IU edited
    the file and reserved ONE second later; caspace-music 12-17 and mini-mono 12-15 were packed the same way. Only a
    passing `shots` run clears it, never a hand edit. A job without the record (older, or its file written by hand) =
    allowed."""
    if os.environ.get("SHOTS_OK"):
        return
    rec = (j.get("shots_gate") or {}).get(str(k)) or {}
    if rec.get("bad"):
        raise Refused(f"shot {k}: the last `shots` run ({rec['at'][11:16]}) refused its prompt: {rec['bad']} — fix shots.json "
                      f"and run `clipjob.py shots {j['job']} --spec {j['workdir']}/shots.json` until its gates are ok; editing "
                      f"shot{k}.txt by hand does not clear it (SHOTS_OK=1 only when Fix says to send it as it is)")
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    if rec.get("sig") and os.path.exists(path) and ref_sig(path) != rec["sig"]:     # edited after it passed
        sys.path.insert(0, HERE)
        import shotbuild
        with open(path, encoding="utf-8") as f:
            hits = shotbuild.style_word_hits(f.read())
        if hits:
            raise Refused(f"shot{k}.txt was edited by hand after `shots` passed and now has style word(s) {', '.join(hits)} outside "
                          "the ON-SCREEN block: make the change in shots.json and run `shots` again")


def note_shots_gate(j, ks, bad=None, gates=None):
    """What the last `shots` run said per shot: `bad` = the spec itself was refused (every shot of it)."""
    rec = j.setdefault("shots_gate", {})
    for k in ks:
        why = bad or ("" if (gates or {}).get(k) == "ok" else "; ".join((gates or {}).get(k) or []))
        rec[str(k)] = {"at": iso(), **({"bad": why[:400]} if why else
                                       {"sig": ref_sig(os.path.join(j["workdir"], f"shot{k}.txt"))})}


def ref_shape(j, shotbuild):
    """The case's outline measured on its clean ref (refshape.py), for a phone / tablet case only; None = abstain."""
    title, photo = j.get("product") or "", j.get("photo") or {}
    if not (shotbuild.DEVICE_CASE_RE.search(title) and shotbuild.DEVICE_RE.search(title)):
        return None
    if photo.get("verdict") != "clean" or not os.path.exists(photo.get("file") or ""):
        return None
    import refshape
    r = refshape.measure(photo["file"])
    return r if r.get("aspect") else None


def shots_next(j):
    if j.get("production") != "auto":
        return "clipjob.py pack (📝) / reserve (🤖)"
    return (f"skill flow-driver, now, in this turn: {turngate.CHROME}; then chips, prompt, "
            "chip_read.py --out chips<K>.json, `clipjob.py reserve … --chips` that file, Start once. "
            "Fix's tap covers all of it: no status report, no \"shall I go on?\"")


def ref_sig(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return None


def add_refs(j, paths):
    """`pack --ref IMG`: a new / re-cropped reference picture joins the job's refs (cuktech-bp01-1216: IU cropped the bare
    fan for shot 2, re-packed it, and the picture never reached Fix: "รูปพัดลมล้วนไม่มา")."""
    missing = [p for p in paths if not os.path.exists(p)]
    if missing:
        raise Refused(f"--ref not found: {missing}")
    for p in map(os.path.abspath, paths):
        if p not in j["refs"]:
            j["refs"].append(p)
            log(j, f"ref added: {os.path.basename(p)}")


def changed_refs(j, new=()):
    """Refs Fix does not hold yet: added since the last pack, or whose picture changed. A job packed before 12-17 has no
    record: only the ones named now."""
    held = j.get("refs_sent")
    if held is None:
        return [r for r in j["refs"] if r in set(map(os.path.abspath, new))]
    return [r for r in j["refs"] if held.get(r) != ref_sig(r)]


def cmd_pack(j, only, no_send, no_start_frame=False, new_refs=()):
    """no_start_frame: this pack attaches NO start frame (a Flow refusal test, a scene plate): the chain line
    says so and no frame photo goes out. ps2-hdd-175-pres 2026-11-24: the 'no start frame' re-pack still told
    Fix to attach it, so that round never tested what Hermes said it tested."""
    if new_refs:
        add_refs(j, new_refs)
    targets = pack_targets(j, only)
    no_frame_text = set()
    if not targets:
        packed = [s for s in j["shots"] if s["state"] == "packed"]
        if packed:
            k = packed[0]["k"]
            raise Refused(f"shot(s) {', '.join(str(s['k']) for s in packed)} already packed (msg "
                          f"{packed[0].get('pack_msg')}) — to re-send after editing shot{k}.txt: "
                          f"clipjob.py pack {j['job']} --shot {k}")
        raise Refused("nothing to pack (every shot is submitted, in review or approved)")
    wd = j["workdir"]
    missing = [k for k in targets if not os.path.exists(os.path.join(wd, f"shot{k}.txt"))]
    if missing:
        raise Refused(f"write the prompt files first: {', '.join(f'{wd}/shot{k}.txt' for k in missing)}")
    for k in targets:
        minors_check(j, k)
        cta_order_check(j, k)
        name_check(j, k)
        look_check(j, k)
        cast_check(j, k)
        spec_check(j, k)
        shade_check(j, k)
        vo_rate_check(j, k)
        hands_check(j, k)
        lite_action_check(j, k)
        squat_model_check(j, k)
        letter_wall_check(j, k)
        faceless_check(j, k)
        shot_length_check(j, k)
        shots_gate_check(j, k)
        with open(os.path.join(wd, f"shot{k}.txt"), encoding="utf-8") as f:
            asks_frame = START_FRAME_RX.search(f.read())
        if not asks_frame:
            no_frame_text.add(k)
        if no_start_frame and asks_frame:
            raise Refused(f"--no-start-frame but shot{k}.txt still asks for a start / last-frame image: "
                          "take that sentence out first")
    sent = []
    char_img = character_image(j.get("character"))
    if not no_send and not only:
        head = (f"📝 โหมดเตรียม prompt · {j['product']}\n"
                + (f"สลับจากโหมดอัตโนมัติ: {j['fallback']['reason']}\n" if j.get("fallback") else "")
                + (f"ตัวละคร: {j['character']} (แนบจาก Characters ใน Flow ทุกช็อต"
                   + (" · account ที่ไม่มีตัวนี้ ให้แนบรูปตัวละครด้านล่างเป็น Ingredient แทน" if char_img else "")
                   + ")\n" if j.get("character") else "")
                + pack_model_text(j, targets)
                + "".join(f"ช็อต {k}: ไอยูกด gen ไปแล้ว 1 รอบก่อนเปลี่ยนโหมด ดูใน Videos ของ Flow ก่อนได้\n" for k in targets
                          if (shot(j, k).get("attempts") or [{}])[-1].get("abandoned") == "Fix runs the gen himself"
                          and shot(j, k)["attempts"][-1].get("submitted_at"))
                + f"ช็อตที่ต้องทำ: {', '.join(map(str, targets))}\n\n"
                  "วิธีใช้: เซฟรูปอ้างอิงด้านล่างไปแนบใน Flow (Ingredients) → ก๊อป prompt ของแต่ละช็อต "
                  "→ gen ใน Flow → กด reply ข้อความ prompt ของช็อตนั้นแล้วแนบ mp4 กลับมา "
                  "(ส่งแบบ 'ไฟล์' จะได้ไม่โดนบีบ ไม่เกิน 20 MB)\n"
                  "ไฟล์ที่ส่งกลับมา = ฟิกรีวิวแล้ว ไอยูใช้เลย ไม่ถามซ้ำ"
                + (" (ยกเว้นเห็นหน้าคนในคลิปมือ จะถามก่อน)" if j.get("mode") == "hands" else "") + "\n"
                  "gen กี่รอบกว่าจะได้ไฟล์นี้ พิมพ์ใน caption ตอนส่ง เช่น 'รอบ 3' (ไว้วัดว่า Lite/Omni เพี้ยนบ่อยแค่ไหน)"
                  + ("\nก่อนส่งกลับดูให้ครบทั้งคลิป: แขน/มือเกิน 2 ข้าง หรือสินค้าลอยไม่มีมือ/พื้นรอง = gen ใหม่"
                     if j.get("mode") in HANDS_MODES else "")
                  + ("\nทำทีละช็อตตามลำดับ: ส่งช็อตก่อนหน้ากลับมาก่อน แล้วใช้รูปเฟรมเริ่มที่ไอยูส่งให้ "
                     "(gen พร้อมกันสินค้า/ฉากจะไม่ต่อกัน)" if len(targets) > 1 else ""))
        tg("sendMessage", {"chat_id": CHAT, "text": head})
        for i, r in enumerate(j["refs"], 1):
            tg("sendPhoto", {"chat_id": CHAT, "caption": f"รูปอ้างอิง {i}/{len(j['refs'])} · {j['job']}"},
               files={"photo": r})
        j["refs_sent"] = {r: ref_sig(r) for r in j["refs"]}
        if char_img:
            tg("sendPhoto", {"chat_id": CHAT, "caption": f"ตัวละคร {j['character']} · ใช้เมื่อ account นี้ไม่มีตัวละครนี้ "
                                                         "(แนบเป็น Ingredient ทุกช็อต)"}, files={"photo": char_img})
    refs_out = []
    if only and not no_send:
        for r in changed_refs(j, new_refs):
            i = j["refs"].index(r) + 1
            tg("sendPhoto", {"chat_id": CHAT, "caption": f"รูปอ้างอิงใหม่ {i}/{len(j['refs'])} · ช็อต {only} · {j['job']} — "
                                                         "แนบรูปนี้ใน Ingredients ของช็อตนี้"}, files={"photo": r})
            j["refs_sent"] = {**(j.get("refs_sent") or {}), r: ref_sig(r)}
            refs_out.append(os.path.basename(r))
        if refs_out:
            log(j, f"shot {only}: re-sent ref(s) {refs_out}")
    for k in targets:
        prompt = open(os.path.join(wd, f"shot{k}.txt"), encoding="utf-8").read().strip()
        prev = shot(j, k - 1) if k > 1 else None
        chain = ""
        if prev and no_start_frame:
            chain = "\nเฟรมเริ่ม: รอบนี้ไม่ต้องแนบ แนบแค่ตัวละคร + รูปสินค้าเหมือนช็อต 1"
        elif prev and shot_file(prev):
            sf = start_frame_for(j, k)
            if sf["file"]:
                if not no_send:
                    tg("sendPhoto", {"chat_id": CHAT, "caption": start_frame_text(j, k, sf)}, files={"photo": sf["file"]})
                chain = "\nเฟรมเริ่ม: แนบรูปเฟรมเริ่มที่ส่งไปเมื่อกี้เป็น start frame"
            elif sf["faceless"]:
                chain = "\nเฟรมเริ่ม: ไม่ต้องแนบ (ช็อตก่อนหน้าไม่เห็นหน้า) แนบตัวละคร + รูปสินค้าเหมือนช็อต 1"
        elif prev:
            chain = (f"\nเฟรมเริ่ม: ส่ง mp4 ของช็อต {k - 1} กลับมาก่อน แล้วรอรูป 'เฟรมเริ่มของช็อต {k}' ที่ไอยูส่งให้ "
                     "แนบรูปนั้นเป็น start frame (ห้อง แสง ชุด จะต่อเนื่อง)")
        mid = None
        for text in prompt_messages(j["job"], k, len(j["shots"]), prompt, shot_seconds(shot(j, k)), chain,
                                    shot_model(shot(j, k))):
            if not no_send:
                r = tg("sendMessage", {"chat_id": CHAT, "text": text, "parse_mode": "HTML"})
                mid = mid or r["message_id"]
        s = shot(j, k)
        card_settled(s)
        s.update({"state": "packed", "pack_msg": mid, "pack_sig": hashlib.sha256(prompt.encode()).hexdigest()[:16]})
        row = {"shot": k, "message_id": mid, **({"refs_sent": refs_out} if refs_out else {})}
        if "แนบรูปเฟรมเริ่ม" in chain and k in no_frame_text:
            row["warn"] = (f"shot {k}: Fix was told to attach the start frame, but shot{k}.txt never mentions one — "
                           "if this round is meant to run WITHOUT it (a refusal test), re-pack with --no-start-frame")
        sent.append(row)
    log(j, f"packed shots {targets}")
    kb = takeover_keyboard(j)
    if kb and not no_send:
        tg("sendMessage", {"chat_id": CHAT, "text": takeover_offer_text(j), "reply_markup": kb})
    return sent


def send_review(j, k):
    """Send shot k's file and its gate verdict with the ✅/🔁 keyboard. Raises Refused when a send fails."""
    s = shot(j, k)
    gates, file, total = s["gates"], s["file"], len(j["shots"])
    cap = f"รีวิวช็อต {k}/{total} · {j['product']}"[:1000]
    rc, out, err = (0, "", "") if fix_reviewed(j, k) else run(               # his own file is right above in the chat
        ["env", "SMALL_OK=1", "python3", os.path.join(HERE, "send_clip.py"), file, cap, CHAT,
         f"{j['job']}_shot{k}_review"])           # a raw 360p shot to look at, not a file to post
    if rc:
        raise Refused(f"shot send FAILED: {out[-300:]} {err[-300:]}")
    lines = [f"🎬 รีวิวช็อต {k}/{total} · {j['product']}", ""]
    for name, g in gates.items():
        lines.append(("ℹ️ " if g.get("info") else "⚠️ " if g.get("warn") else "✅ " if g.get("ok") else "❌ ") + name
                     + (f" — {g['note']}" if g.get("note") else ""))
    count = (gates.get("identity") or {}).get("kind") == "count"
    if count:
        lines += ["", "❌ จำนวนชิ้น/ช่องไม่ตรงสินค้าจริง — แก้ใน post ไม่ได้ ไอยูแนะนำ 🔁 gen ใหม่"]
    if gates.get("hands"):
        lines += ["", "⚠️ คลิปนี้เห็นมือเกิน ดูวินาทีข้างบนก่อนกดผ่านนะคะ"]
    failed = [n for n, g in gates.items() if g.get("ok") is not True]
    if "person" in failed:
        lines += ["", "❌ โหมดคลิปมือไม่ควรเห็นหน้าคน แก้ใน post ไม่ได้ ไอยูแนะนำ 🔁 ถ้ารับได้กดผ่านได้เลย"]
    seen_only = failed == ["identity"] and (gates.get("look") or {}).get("warn") and not count
    lines += ["", "⚠️ สินค้าต่างจากรูปตามข้อบน ข้ออื่นผ่านครบ ฟิกดูแล้วเลือกได้เลย รับได้ = ผ่าน" if seen_only else
              ("ผ่านข้ออื่นครบ" if gates.get("hands") else "ผ่านทุกข้อ") if gates_passed(gates) else "⚠️ มีข้อไม่ผ่าน ไอยูแนะนำ gen ใหม่",
              "ผ่าน = ล็อกช็อตนี้ · gen ใหม่ = " + ("เสียเครดิต" if j["production"] == "auto" else "ฟิกทำใน Flow ใหม่")]
    if s.get("chain_stale"):
        lines += ["", f"⚠️ ช็อตนี้เริ่มจากเฟรมท้ายของช็อต {k - 1} ชุดเดิม (ช็อต {k - 1} กำลัง gen ใหม่) รอยต่ออาจไม่ต่อเนื่อง"]
    others = [x["k"] for x in j["shots"] if x["state"] == "in_review" and x["k"] != k]
    if others:
        lines += ["", f"ปุ่มด้านล่างมีช็อต {', '.join(map(str, others))} ที่ยังรอรีวิวด้วย (คลิปอยู่ข้างบน)"]
    tg("sendMessage", {"chat_id": CHAT, "text": "\n".join(lines), "reply_markup": open_keyboard(j, k)})
    s["review_sent"] = iso()


def ad_card_gate(j, k, raw):
    """His file reached `ready` without the copy `ingest` trimmed (his own path, or a 🤖 download he did for IU)."""
    import adtail
    try:
        tail = adtail.find(raw)
    except (OSError, ValueError):
        return
    if tail:
        mine = (shot(j, k).get("attempts") or [{}])[-1].get("file_in")
        raise Refused(f"{raw} ends on an editor's ad card ({tail[0]:.2f}-{tail[1]:.2f} s, dark and silent): "
                      + (f"use the trimmed copy, --raw {mine}" if mine and os.path.exists(mine) and mine != raw else
                         f"cut it first: ffmpeg -i {raw} -t {tail[0]:.3f} -c:v libx264 -crf 14 -pix_fmt yuv420p -c:a aac "
                         "<workdir>/shotK_raw.mp4"))


def cmd_ready(j, k, raw, frame_arg, no_send, resend=False, identity_arg=None, pixel_ok=None, parts_ok=None):
    if resend:
        if shot(j, k)["state"] != "in_review":
            raise Refused(f"shot {k} is {shot(j, k)['state']}; --resend is for a shot already in review")
        send_review(j, k)
        return {"shot": k, "resent": True, "pass": gates_passed(shot(j, k)["gates"])}
    reviewed = fix_reviewed(j, k)
    if not raw or not (frame_arg or reviewed):
        raise Refused("ready needs --raw FILE and --frame pass|flag:<what you saw>")
    frame = parse_frame(frame_arg) if frame_arg else {"ok": True, "note": FIX_REVIEWED}
    if not os.path.exists(raw):
        raise Refused(f"no such file: {raw}")
    if shot(j, k)["state"] != "submitted":
        raise Refused(f"shot {k} is {shot(j, k)['state']}, not submitted")
    ad_card_gate(j, k, raw)
    if reviewed:
        return ready_reviewed(j, k, raw, frame, identity_arg, no_send)
    if j["mode"] == "hands" and (shot(j, k).get("scan") or {}).get("sig") != file_sig(raw):
        raise Refused(f"✋ shot {k} has no frame scan of this file: run clipjob.py scan {j['job']} {k} --raw {raw}, "
                      "vision-read every sheet (a face at the frame edge lasted under 1 s in the first ✋ job), then ready")
    identity = None
    if j["mode"] in FLOW_MODES and j["refs"]:
        if (shot(j, k).get("idcheck") or {}).get("sig") != file_sig(raw):
            raise Refused(f"shot {k} has no identity sheet of this file: run clipjob.py idcheck {j['job']} {k} --raw {raw}, "
                          "vision-read it against the reference (aukey-pby92 2026-11-18: the powerbank morphed inside "
                          "the shot and the review went to Fix as a pass), then ready … --identity match|drift:<what>")
        identity = parse_identity(identity_arg)
    look_match_gate(j, k, identity)
    pixel = pixel_gate(j, k, identity, pixel_ok)
    parts = parts_gate(j, k, identity, parts_ok)
    gates, file = auto_gates(j, k, raw)
    gates["frame"] = frame
    if identity:
        gates["identity"] = identity
    if pixel:
        gates["pixel"] = pixel
    if parts:
        gates["parts"] = parts
    if shape := shape_gate(j, k):
        gates["shape"] = shape
    if look := look_gate(j, k):
        gates["look"] = look
    if over := hands_gate((shot(j, k).get("idcheck") or {}).get("hands")):
        gates["hands"] = over
    if face := person_gate(j, (shot(j, k).get("idcheck") or {}).get("hands")):
        import hervoice
        gates["person"] = her_voice(j, k, face, hervoice.ask(file))
    mark_ready(j, k, file, gates)
    res = {"shot": k, "pass": gates_passed(gates), "file": os.path.abspath(file), "gates": gates}
    if not no_send:
        send_review_kept(j, k)
    return res


def send_review_kept(j, k):
    save(j)                                  # the checks are done: keep them even when the send fails
    try:
        send_review(j, k)
    except Refused as e:
        raise Refused(f"{e} — the shot IS in review; send it with: clipjob.py ready {j['job']} {k} --resend") from None


def pixel_gate(j, k, identity, pixel_ok):
    """cal-d-protein-1mo 2026-11-25: the pixels said the navy band went brown at 3 s, vision said MATCH. A match
    over a measured change needs the reason in words; a drift verdict carries the change itself."""
    px = (shot(j, k).get("idcheck") or {}).get("pixel") or {}
    if px.get("verdict") != "change" or not identity:
        return None
    if not identity["ok"]:
        return {"ok": False, "note": "; ".join(px["flags"])}
    if not (pixel_ok or "").strip():
        raise Refused("the pixel check measured a colour change on the product (" + "; ".join(px["flags"]) + ") and "
                      "the verdict is match. Re-look at that part (" + (px.get("sheet") or "the id sheet") + "): "
                      "a real change = --identity drift:<part, from s>; a hand / shadow / glare over it = keep match "
                      "and add --pixel-ok \"<what covers it>\"")
    return {"ok": True, "note": f"pixel change answered: {pixel_ok.strip()}"}


def parts_gate(j, k, identity, parts_ok):
    """iphone-duo-slimcase-standout 2026-12-13: Flow drew an ordinary phone (cameras in a column, not a row) for the
    whole shot, the id read answered "consistent", and the gate line told Fix it passed. Same shape as pixel_gate."""
    pc = (shot(j, k).get("idcheck") or {}).get("parts") or {}
    if identity and pc.get("verdict") == "unread":       # 6 shots of 12-20 went unchecked and nobody was told
        return {"ok": True, "info": True, "note": "ตัวเช็คชิ้นส่วนอ่านช็อตนี้ไม่ได้ ดูทรงสินค้าเองอีกที"}
    if identity and pc.get("verdict") == "soft":
        return {"ok": True, "info": True, "note": f"สินค้าเป็นผ้า ตัวเช็คอ่านรอยพับไม่แม่น (เห็นต่าง {len(pc['flags'])} จุด) ดูทรงเองอีกที"}
    if pc.get("verdict") != "change" or not identity:
        return None
    if not identity["ok"]:
        return {"ok": False, "note": "; ".join(pc["flags"])}
    if not (parts_ok or "").strip():
        raise Refused("the parts check says the shot draws a different product (" + "; ".join(pc["flags"]) + ") and the "
                      "verdict is match. Ask vision parts.ask_vision on " + (pc.get("sheet") or "the id sheet") + " (shot "
                      "only, no reference in the picture): the same difference = --identity drift:<part>; the as-sold "
                      "option = keep match and add --parts-ok \"<its answer>\"")
    return {"ok": True, "note": f"parts check answered: {parts_ok.strip()}"}


def shape_gate(j, k):
    """The ⚠ line of shape_check: the shot stays passable, Fix reads what differs before his ✅."""
    sc = (shot(j, k).get("idcheck") or {}).get("shape") or {}
    if sc.get("verdict") == "unread":
        return {"ok": True, "info": True, "note": "ตัวเช็คทรงอ่านช็อตนี้ไม่ได้ ดูทรงสินค้าเองอีกที"}
    if not sc.get("flags"):
        return None
    return {"ok": True, "warn": True, "note": "ทรงอาจไม่ตรงรูปจริง — " + "; ".join(sc["flags"]).replace("the picture = ", "รูปจริง = ")
            .replace("the shot = ", "ในคลิป = ").replace("= has it", "= มี").replace("= not there", "= หายไป")}


def look_note(lk):
    """opus_look for Fix, before his ✅: ⚠️ with the two biggest differences of a `wrong`, ℹ️ with the biggest one of a `minor` (39 of the
    77 replayed sheets had one: more words there would teach him to skip the line)."""
    lk = lk or {}
    d = lk.get("differences") or []
    if not d or lk.get("verdict") not in ("wrong", "minor"):
        return None
    if lk["verdict"] == "minor":
        return {"ok": True, "info": True, "note": f"ต่างเล็กน้อย: {d[0]}"}
    return {"ok": True, "warn": True, "note": "เทียบรูปร้านแล้วสินค้าอาจไม่ตรง: " + " / ".join(d[:2])}


def look_drift(lk):
    """The --identity argument that tells Fix what the look saw."""
    said = " / ".join((lk or {}).get("differences") or [])[:220].replace('"', "'").strip()
    return f'--identity "drift:{said or "<what differs>"}"'


LOOK_OVERRIDE = "LOOK_OK"


def look_match_gate(j, k, identity):
    """Nine shots of 12-26..27 went to Fix as `identity match` while the look on the same file said another product (moon-camp-chair, rolling-cart,
    re-ps5 …). It is stricter than he is, so it never stops a shot: he reads what differs and says."""
    lk = (shot(j, k).get("idcheck") or {}).get("look") or {}
    if not identity or not identity["ok"] or lk.get("verdict") != "wrong" or os.environ.get(LOOK_OVERRIDE):
        return
    raise Refused(f"shot {k}: --identity match, and the look on this very file says the product is wrong: {'; '.join(lk.get('differences') or [])}. Fix has to "
                  f"read that before his ✅, so send it with {look_drift(lk)} (reword it when you see it better on the sheet). {LOOK_OVERRIDE}=1 only when "
                  "the reference shows another colour / option than he ordered and the shot shows the ordered one")


def look_gate(j, k):
    return look_note((shot(j, k).get("idcheck") or {}).get("look"))


def look_at(j, k, raw):
    """opus_look on a file Fix rendered himself (📝 has no idcheck). samsung-odyssey-g3 and tixx-carpet-17000 2026-12-26 went out with nobody told:
    a squarer screen, another machine. -> the verdict | None (no reference, nothing readable)."""
    if not j.get("refs"):
        return None
    info = ffprobe(raw)
    if not info or not info.get("dur"):
        return None
    sheet, _ = id_sheet(raw, j["refs"], os.path.join(j["workdir"], f"shot{k}_id.jpg"), info["dur"])
    return {**opus_look(sheet, len(j["refs"][:2])), "sheet": sheet} if sheet else None


def fix_reviewed(j, k):
    """📝: the file came from Fix's own Flow as a reply to the prompt — he watched it before sending it."""
    at = (shot(j, k).get("attempts") or [{}])[-1]
    return at.get("via") == "prompt"          # stays his review when he hands Flow to Hermes after sending it


def ready_reviewed(j, k, raw, frame, identity_arg, no_send):
    """Fix 2026-11-22: a 📝 reply is his review — the shot is approved now, no ✅/🔁 message. Only the gates that
    change the file (probe, the repeated-line cut) run; a note goes to Fix only when one of them found something.
    One exception (his go 2027-01-01): a face in a ✋ shot. That one waits `in_review` for his ✅/🔁."""
    gates, file = auto_gates(j, k, raw)
    gates["frame"] = frame
    if identity_arg:
        gates["identity"] = parse_identity(identity_arg)
    import hervoice
    with ThreadPoolExecutor(4) as ex:             # side by side: Hermes' terminal kills a command at 180 s
        tk = ex.submit(hervoice.ask, file) if j["mode"] == "hands" else None
        # kiiz / cal-d 2026-11-25: 📝 had no product read at all; this one costs no vision
        px = ex.submit(prod_check, file, j["refs"], os.path.join(j["workdir"], f"shot{k}_prod.jpg")) if j["refs"] else None
        hc, lk = ex.submit(hand_count, j, k, file), ex.submit(look_at, j, k, file)
    if px and px.result().get("verdict") == "change":
        gates["pixel"] = {"ok": True, "note": "; ".join(pixel_flags(px.result(), thai=True)) + " — ดูก่อนโพสต์"}
    if look := look_note(lk.result()):
        gates["look"] = {**look, "seen": lk.result().get("differences")}
        if look.get("warn"):
            gates["look"]["note"] += " — ดูก่อนโพสต์ อยากได้ใหม่บอกไอยูได้ค่ะ"
    if over := hands_gate(hc.result()):
        gates["hands"] = {**over, "note": over["note"] + " — ดูก่อนโพสต์"}
    if face := person_gate(j, hc.result()):
        gates["person"] = her_voice(j, k, face, tk.result())
    mark_ready(j, k, file, gates)
    if face:
        log(j, f"shot {k} waits for Fix: {face['note']}")
        if not no_send:
            send_review_kept(j, k)
        return {"shot": k, "pass": False, "file": os.path.abspath(file), "gates": gates,
                "next": "Fix has the seconds and the ✅/🔁 buttons: end the turn and wait for his tap, never approve it yourself. ✅ = `decide --text`, go on. 🔁 = "
                        f"`decide --text`, take the person out of shots.json, `shots`, `pack {j['job']} --shot {k}`"}
    decide(j, k, "approve")
    log(j, f"shot {k} approved: {FIX_REVIEWED}")
    notes = [f"{n}: {g['note']}" for n, g in gates.items() if g.get("note") and g["note"] != FIX_REVIEWED]
    # 🔢 1/2/3/4+ tries buttons (12-11 (2)); removed 12-12 after 0 taps on 5 jobs, back the same day on Fix's word
    # ("เอาปุ่มนับจำนวน gen กลับมาให้หน่อย"). A 'รอบ N' caption still records it and skips the question.
    ask = (shot(j, k).get("attempts") or [{}])[-1].get("tries") is None
    if (notes or ask) and not no_send:
        notify(f"ℹ️ ช็อต {k} · {j['product']} รับแล้ว (ผ่านอัตโนมัติ)\n" + "\n".join(notes)[:900]
               + ("\n🔢 ช็อตนี้ gen ใน Flow ไปกี่รอบคะ? (กดปุ่ม)" if ask else ""),
               tries_keyboard(j, k) if ask else takeover_keyboard(j))
    left = [s["k"] for s in j["shots"] if s["state"] != "approved"]
    return {"shot": k, "pass": True, "auto_approved": True, "file": os.path.abspath(file), "gates": gates,
            "next": ("all shots approved -> post-production" if not left
                     else f"wait for Fix's file(s) for shot {', '.join(map(str, left))}")}


TEXTSWEEP_CMD = ["uv", "run", "-q", "--with", "rapidocr-onnxruntime", "--with", "numpy", "--with", "pillow", "python",
                 os.path.join(HERE, "textsweep.py")]


def text_gate(raw, floor=False):
    """onikuma-t27 2026-11-29: an Instagram post frame Flow drew (0-2.2 s) shipped from a 📝 file nobody looked at.
    textsweep.py = OCR every 0.5 s, text pinned at the top/bottom edge -> {"ok": False, "note"}; None = nothing
    pinned or the sweep failed (never blocks ready). floor (📦): the print mirrored in the floor is not text Flow drew
    (hoco-pm150 12-20). CLIPJOB_NO_TEXTSWEEP=1 skips it (tests)."""
    if os.environ.get("CLIPJOB_NO_TEXTSWEEP"):
        return None
    try:
        p = subprocess.run([*TEXTSWEEP_CMD, raw, *(["--floor"] if floor else [])], capture_output=True, text=True, timeout=240)
        v = json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError, OSError):
        return None
    import textsweep
    n = textsweep.note(v)
    # a warning, not a failed gate: the fix is free in post (zoom / freeze), so it must not recommend a paid regen
    # or hold back the next shot's reserve
    return {"ok": True, "warn": True, "note": n, "spans": v["flag"]} if n else None


FACE_CMD = ["uv", "run", "-q", "--no-project", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
            os.path.join(HERE, "facematch.py")]


def face_gate(j, k, raw, fix_review=False):
    """facematch.py: the same face as the character's portrait, and as the shot before. 🤖: another face fails the gate, so
    Fix reads it before his ✅; 📝: a note about the two shots only (which face he rendered is his own pick). None = not a
    🧑 shot or not readable (never blocks). CLIPJOB_NO_FACE=1 skips it (tests)."""
    if os.environ.get("CLIPJOB_NO_FACE") or j["mode"] != "presenter":
        return None
    portrait = character_image(j.get("character"))
    prev = shot_file(shot(j, k - 1)) if k > 1 else None
    prev = prev if prev and os.path.exists(prev) else None
    if not portrait and (not prev or j.get("cast") == "family"):      # two faces and no portrait: which one is she?
        return None
    cmd = [*FACE_CMD, raw] + (["--portrait", portrait] if portrait else []) + (["--prev", prev] if prev else [])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        v = json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None
    sim = {n: v[n] for n in ("portrait", "prev") if v.get(n)}
    if not sim:
        return None
    # Fix kept an earlier shot whose face is not the portrait's: from there on the clip follows that shot
    kept = any(((s.get("gates") or {}).get("face") or {}).get("sim", {}).get("portrait", {}).get("ok") is False
               and s["state"] == "approved" for s in j["shots"][:k - 1])
    notes = []
    if not fix_review and not kept and (sim.get("portrait") or {}).get("ok") is False:
        notes.append(f"หน้าไม่เหมือน{j['character']} ({sim['portrait']['best']:.2f} · คนเดียวกัน 0.36 ขึ้นไป)")
    if (sim.get("prev") or {}).get("ok") is False:
        notes.append(f"คนละหน้ากับช็อต {k - 1} ({sim['prev']['median']:.2f} · ปกติ 0.55 ขึ้นไป)")
    if fix_review:
        return {"ok": True, "warn": True, "note": notes[0], "sim": sim} if notes else None
    return {"ok": not notes, "note": " · ".join(notes), "sim": sim}


SCALE_CMD = ["uv", "run", "-q", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
             os.path.join(HERE, "scalecheck.py")]


def shot_camera(j, k):
    spec = read_dict(os.path.join(j.get("workdir") or "", "shots.json"))
    try:
        return str(spec["shots"][k - 1].get("camera") or "")
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def scale_gate(j, raw, fix_review=False, k=None):
    """scalecheck.py: product size vs the face (and vs j["real_size"]) + the in-shot jump. 🤖: a wrong size fails the
    gate (Fix sees it in the review); 📝 (his file is his review): a warning in the 'รับแล้ว' note. None = fine or not
    measurable (never blocks). CLIPJOB_NO_SCALE=1 skips it (tests)."""
    if os.environ.get("CLIPJOB_NO_SCALE") or not j.get("refs"):
        return None
    import recipe
    fast = k is not None and recipe.fast_camera(shot_camera(j, k))
    if fast and j["mode"] != "presenter":      # no face = only the in-shot jump is measured, and the ordered camera makes it
        return None                            # (4 of 4 rc-8 clips on 12-23 were warned, x1.50-2.65)
    cmd = [*SCALE_CMD, raw, "--ref", j["refs"][0], *(["--no-jump"] if fast else [])]
    real = (j.get("real_size") or {}).get("max_cm")
    usual = None if real else (j.get("real_size") or {}).get("typical")
    usual = usual if usual and usual.get("face") else None
    if real or usual:
        cmd += ["--real-cm", str(real or usual["cm"])]
        if (j.get("real_size") or {}).get("min_cm"):
            cmd += ["--min-cm", str(j["real_size"]["min_cm"])]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        v = json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError, OSError):
        return None
    if v.get("ok") is not False:
        return None
    if toolshape.is_soft(j.get("product")):      # a duvet held folded is not its listing size (ergolab-duvet 12-20)
        return {"ok": True, "info": True, "note": "สินค้าเป็นผ้า วัดขนาดได้ไม่แม่น: " + v["note"], "est_cm": v.get("est_cm")}
    size_wrong = v.get("ratio") is not None and "เท่า" in (v.get("note") or "")
    if usual and size_wrong:                  # the kind's usual size, not his listing's: a word to Fix, never a failed shot
        return {"ok": True, "warn": True, "note": f"{v['note']} (เทียบขนาดทั่วไปของ{usual['kind']} {usual['text']} ร้านไม่ได้บอกขนาด)",
                "est_cm": v.get("est_cm"), "typical": True}
    if fix_review or not size_wrong:          # a jump alone / 📝 = a warning (the fix may be free: a crop in post)
        return {"ok": True, "warn": True, "note": v["note"], "est_cm": v.get("est_cm"), "jump": v.get("jump")}
    return {"ok": False, "note": v["note"], "est_cm": v.get("est_cm"), "ratio": v.get("ratio")}


def auto_gates(j, k, raw):
    """The file checks that need no vision: probe, pinned on-screen text (Flow modes), and for a presenter the
    repeated-line cut + a spoken link line."""
    if is_360(raw):              # Flow's own upscale was not used (flow_upscale.py): scale a copy, the raw stays as is
        up = os.path.splitext(raw)[0] + "_720.mp4"
        shutil.copy2(raw, up)
        upscale_360(up)
        raw = up
    info = ffprobe(raw)
    gates = {"probe": probe_verdict(info, telegram=fix_reviewed(j, k))}   # 🤖 = IU's own download, never compressed
    if j["mode"] in FLOW_MODES and (tg_ := text_gate(raw, j["mode"] == "product")):
        gates["text"] = tg_
    if j["mode"] in FLOW_MODES and (sg := scale_gate(j, raw, fix_reviewed(j, k), k)):
        gates["scale"] = sg
    if fg := face_gate(j, k, raw, fix_reviewed(j, k)):
        gates["face"] = fg
    file = raw
    if j["mode"] == "presenter":
        script = os.path.join(j["workdir"], f"shot{k}.txt")
        if not os.path.exists(script):
            raise Refused(f"missing {script} (the shot prompt; detect_repeats needs its voiceover line)")
        gates["repeats"], file, asr = repeats_gate(raw, script)
        hits = cta_hits(asr)                  # no link line in any shot, the last one included (Fix 2026-12-04)
        gates["cta"] = {"ok": not hits, "note": ("พูดประโยคลิงก์/ใต้คลิป (ห้ามแล้วทุกช็อต): " + ", ".join(hits)) if hits else ""}
        if info and not info["has_audio"]:
            gates["probe"] = {"ok": False, "note": "ไม่มีเสียง — presenter ต้องมีเสียงพากย์จาก Flow"}
    return gates, file


def adopt_gateway_env():
    """Fill ADOPT_ENV names missing from this process from the gateway's own environ. -> names adopted.
    Children (the detached mirror, the send scripts) inherit them; the token never goes on argv."""
    missing = [n for n in ADOPT_ENV if not os.environ.get(n, "").strip()]
    if not missing:
        return []
    try:
        with open(GATEWAY_PID, encoding="utf-8") as f:
            pid = int(json.load(f)["pid"])
        with open(os.path.join(PROC, str(pid), "environ"), "rb") as f:
            env = dict(kv.split(b"=", 1) for kv in f.read().split(b"\0") if b"=" in kv)
    except (OSError, ValueError, KeyError, TypeError):
        return []
    got = []
    for n in missing:
        v = env.get(n.encode(), b"").decode("utf-8", "replace").strip()
        if v:
            os.environ[n] = v
            got.append(n)
    if "TZ" in got:
        time.tzset()
    return got


def mirror_chat():
    """The Secretary chat id when both its env vars are set, else None (no copy, silently)."""
    if os.environ.get(MIRROR_TOKEN_ENV, "").strip():
        return os.environ.get(MIRROR_CHAT_ENV, "").strip() or None
    return None


def _store_mirror(job, m):
    """Write only delivery.mirror back: the close sleeper / a 🏁 tap may have saved the job meanwhile."""
    j = load(job)
    if (j.get("delivery") or {}).get("sha256") == m.get("sha256"):
        j["delivery"]["mirror"] = m
        save(j)
    return j


def send_mirror(job):
    """Send the delivered clip + copy-button message + cover to the Secretary chat. Never raises.
    Steps already ok are skipped, so a rerun (`clipjob.py mirror JOB`) never double-posts."""
    j = load(job)
    m = (j.get("delivery") or {}).get("mirror")
    if not m:
        return None
    chat = mirror_chat()
    if not chat:
        m["state"] = "off"
        _store_mirror(job, m)
        return m
    via = ["env", f"TG_TOKEN_ENV={MIRROR_TOKEN_ENV}", "python3"]
    buttons, words = copy_steps(via, m["hashtags"], m["link"], chat, m["product"], m.get("post_hook"), m.get("comment"), m.get("keyword"))
    steps = [("clip", via + [os.path.join(HERE, "send_clip.py"), m["file"], m["caption"], chat, m["label"] + "_secretary"]),
             ("copy_buttons", buttons)]
    if m.get("cover"):                              # Fix 2026-11-17: the cover goes to the Secretary chat too
        steps.append(("cover", via + [os.path.join(HERE, "send_photo.py"), m["cover"], "ปกคลิป", chat,
                                      m["label"] + "_cover_secretary"]))
    if words:
        steps.append(("keyword", words))
    sent = m.setdefault("sent", {})
    for name, cmd in steps:
        if sent.get(name) == "ok":
            continue
        if os.environ.get("CLIPJOB_NO_TG"):
            sent[name] = "skipped (CLIPJOB_NO_TG)"
            continue
        need = m["cover"] if name == "cover" else m["file"]
        if not os.path.exists(need):
            sent[name] = f"failed: {need} is gone"
            break
        try:
            rc, out, err = run(cmd)
        except OSError as e:
            rc, out, err = 1, "", str(e)
        if rc:
            sent[name] = "failed: " + (out[-200:] + " " + err[-200:]).strip()
            break                                   # no copy buttons under a clip that never arrived
        sent[name] = "ok"
        _store_mirror(job, m)
    if all(sent.get(n) == "ok" for n, _ in steps):
        m["state"] = "ok"
    elif sent and all(str(v).startswith("skipped") for v in sent.values()):
        m["state"] = "skipped"
    else:
        m["state"] = "failed"
    j = _store_mirror(job, m)
    log(j, f"secretary copy: {m['state']}"); save(j)
    return m


def mirror_fail_text(m):
    return (f"⚠️ ส่งสำเนาคลิป {m['label']} ไปแชท Secretary ไม่สำเร็จค่ะ (คลิปของฟิกส่งครบแล้ว)\n"
            f"ส่งซ้ำ: clipjob.py mirror {m['job']}")


def spawn_mirror(j):
    """Detached like spawn_closer: the delivery returns at once, the second upload runs on its own."""
    if os.environ.get("CLIPJOB_MIRROR_INLINE") or os.environ.get("CLIPJOB_NO_TG"):
        return send_mirror(j["job"])
    os.makedirs(os.path.dirname(CLIP_LOG), exist_ok=True)
    out = open(os.path.join(os.path.dirname(CLIP_LOG), "mirror.log"), "a")
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "mirror", j["job"], "--auto"],
                         stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                         start_new_session=True, close_fds=True, cwd="/")
    out.close()
    return p.pid


ENDCARD = os.path.join(os.path.dirname(SKILL), "gameplay-clips", "scripts", "endcard_check.py")


CTA_SHOW_S = 2.0      # the last seconds a product film must show the product in (sticker) when it has no end card


def cta_product_problems(gfx, dur):
    """honor-600-gp 2026-11-30: a brand film with no end card; the product sticker ended at 16.0 s of 20.3 and the
    old 'LINK BELOW' CTA ran over a water bottle and a sea creature from the ad. A game clip ends on its title card; a
    product film ends on the product: one image sticker covers the last CTA_SHOW_S."""
    if not dur:
        return []
    for st in gfx.get("image_stickers") or []:
        try:
            if float(st["start"]) <= dur - CTA_SHOW_S and float(st["end"]) >= dur - 0.4:
                return []
        except (KeyError, TypeError, ValueError):
            continue
    ends = ", ".join(f"{float(x.get('end', 0)):.1f}" for x in gfx.get("image_stickers") or []) or "none"
    return [f"the clip ends without the product: a footage clip with no end card needs the product sticker on until "
            f"the end (dur {dur:.1f} s, sticker ends: {ends}) — extend its \"end\" to {dur:.2f} in gfx.json and "
            "re-render graphics, or end on a product shot"]


def link_text_problems(report, gfx):
    """No link CTA on screen (Fix 2026-12-04): every pill post drew (report.json) and every text in gfx.json."""
    import ctarule
    texts = [p.get("text") if isinstance(p, dict) else p[-1] if isinstance(p, (list, tuple)) and p else None
             for p in (report.get("pills") or []) + (report.get("headlines") or [])]   # pills = [t0, t1, text]

    def walk(o):
        if isinstance(o, dict):
            for key, v in o.items():
                if key == "text" and isinstance(v, str):
                    texts.append(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(gfx)
    return [why + " — remove it (gfx.json / plan pills) and re-render" for t in dict.fromkeys(texts)
            if t and (why := ctarule.pill_problem(t))]


def endcard_rect(j, final):
    """The end-card picture rect build_v5 wrote (work/timeline_v5.json in the job's workdir; the last build is the
    one shipped) -> "x0,y0,x1,y1" or None (no timeline / an older build_v5 without the key)."""
    tl = os.path.join(j.get("workdir") or "", "work", "timeline_v5.json")
    try:
        r = json.load(open(tl, encoding="utf-8")).get("endcard_rect")
    except (OSError, ValueError):
        return None
    if not (isinstance(r, list) and len(r) == 4):
        return None
    return ",".join(str(int(v)) for v in r)


def endcard_problems(final, rect=None):
    """🎬 end card: a title cut by the 1:1 window (ffr-swt-dec04 'L FANTASY RESONANCE', sniper-elite3-sw
    'NIPER ELITE', 2026-11-20/21) or by the card picture's own top/bottom (switch2-oblivion-rd 2026-11-22, a crop
    that left "OUT NOW" 1 px from the edge). OCR of the last seconds; text touching the left/right frame edge
    or, with `rect`, the picture's top/bottom = cut."""
    cmd = ["uv", "run", "-q", "--with", "rapidocr-onnxruntime", "--with", "numpy", "--with", "pillow",
           "python", ENDCARD, final]
    if rect:
        cmd += ["--rect", rect]
    rc, out, err = run(cmd)
    try:
        v = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return [f"endcard_check printed no verdict (rc {rc}): {(out + err)[-300:]} — fix it or rerun with ENDCARD_OK=1 "
                "after looking at the last 2 s yourself"]
    if v.get("ok"):
        return []
    cut = "; ".join(f"'{h['text']}' at {h['t']} s ({h['side']} edge)" for h in v.get("hits", [])[:4])
    return [f"end card text touches the frame / picture edge = cut: {cut}. End-card seg = the ORIGINAL trailer with "
            "\"wide\": true, or \"crop\" from `endcard_crop.py` (margins around the title), never a pre-cropped "
            "endcard file; rebuild. ENDCARD_OK=1 only when that text is HUD / gameplay, not the title"]


def black_tail_problems(final):
    """A Flow clip that ends on black: the editor's ad card came through the post (its white logo would show too)."""
    import adtail
    try:
        b = adtail.black_end(final)
    except (OSError, ValueError):
        return []
    return [f"the final ends on black from {b:.2f} s (an editor's ad card left in): cut the raw shot there "
            f"(`python3 {HERE}/adtail.py <raw>`), rerun the post"] if b is not None else []


SILENT_S = 1.5            # 2026-12-30: 4 of the 8 🎬 finals on disk went over it, the other 4 have no gap of 1.2 s


def silent_problems(j, final):
    """xbx-one-pro 2026-12-31 had no sound at all for the last 8.8 of 14.6 s. IU had measured the mean of the whole file (-25 dB) and `deliver` only
    compared the lengths of sound and picture."""
    if kit.said_silent([t for _, t in job_words(j, job_start(j))]):
        return []
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", final, "-vn", "-af", f"silencedetect=n=-50dB:d={SILENT_S}", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return []
    gaps = list(zip(re.findall(r"silence_start: (-?[\d.]+)", p.stderr), re.findall(r"silence_duration: ([\d.]+)", p.stderr)))
    if not gaps:
        return []
    return ["no sound at all " + ", ".join(f"from {max(0.0, float(a)):.1f} s for {float(d):.1f} s" for a, d in gaps) + ": the film's own sound was left out (cut with "
            "-an?). Lay the sound of the same windows under the voice, ducked (gameplay-clips/references/short-clip-ffmpeg.md steps 2 and 5). Those windows are "
            "silent in the source = the sound of another clean window of the film, or a phrase more in the voice"]


def job_paths(j, a, names=("final", "report", "gfx", "cover")):
    """A relative file arg that is not there from the shell's cwd is read from the job workdir: Hermes runs from
    /opt/data, so a bare `--cover cover.jpg` was refused as missing (live note, 2026-11-29)."""
    for n in names:
        v = getattr(a, n, None)
        if v and not os.path.isabs(v) and not os.path.exists(v) and os.path.exists(os.path.join(j["workdir"], v)):
            setattr(a, n, os.path.join(j["workdir"], v))


COVER_MARK = b"poster-cover v"                # make_poster_cover.MARK


def cover_problem(j, path):
    """Fix 2026-12-13: "ปกของคลิปที่ทำมาให้บางทีเหมือนแค่ cap คลิปไม่เป็น template". 11 of 75 covers were a bare frame, the old
    make_cover picture or box art, all from sessions that never opened poster-cover.md. -> a problem line or None."""
    if os.environ.get("CLIPJOB_COVER_OK"):
        return None
    with open(path, "rb") as f:
        head = f.read(8192)
    i = head.find(COVER_MARK)
    how = (f"write {j['workdir']}/cover_spec.json "
           '{"hero": "hero.jpg", "title": ["<what it is>", "<the benefit>"], "sub": "<short>", "chips": ["…", "…"], '
           '"theme": "auto"} (references/poster-cover.md) and run: uv run --with pillow python '
           f"{HERE}/make_poster_cover.py {j['workdir']}/cover_spec.json --out {j['workdir']}/cover.jpg")
    if i < 0:
        return (f"{path} is not the poster template (a frame, box art, or a poster that was re-saved / resized). Every "
                f"mode uses the poster: {how}")
    made = re.match(rb"poster-cover v\d+ spec=([^\x00\xff|]*)(?:\|hero=([^\x00\xff]*))?", head[i:])
    hero = (made.group(2) or b"").decode("utf-8", "replace") if made else ""
    made = os.path.realpath(made.group(1).decode("utf-8", "replace")) if made else ""
    work, mine = os.path.realpath(WORK), os.path.realpath(j["workdir"])
    if made.startswith(work + os.sep) and made != mine and not made.startswith(mine + os.sep):
        return f"{path} was made from another job's spec ({made}): {how}"
    return hero_problem(j, path, hero) if j.get("mode") in FLOW_MODES else None


LISTING_PIC_RE = re.compile(r"^file:(?:ref|img|off|listing|cut|plate|card)", re.I)      # a listing photo keeps its own name


def hero_problem(j, path, hero):
    """The cover's hero is a RAW frame. amd-5500gt and cear-wipes 2026-12-14: the hero was cut out of the finished clip,
    so the poster carried half a subtitle and a pill under its own headline. `hero` = what the poster's mark says."""
    raws = {os.path.realpath(f) for s in j.get("shots") or []
            for f in [s.get("file"), *(at.get("file_in") for at in s.get("attempts") or [])] if f}
    files = [f for f in (shot_file(s) for s in j.get("shots") or []) if f]
    listing = LISTING_PIC_RE.match(hero)
    if os.path.realpath(hero) in raws or listing and (os.environ.get("HERO_OK") or not any(os.path.exists(f) for f in files)):
        return None
    if listing:
        shot_ = next(f for f in files if os.path.exists(f))
        return (f"{path}: the hero is the listing's picture ({hero[5:]}) and the clip has its own shots: five covers of 12-27 were the shop's ad with our title "
                f"on it. Take the frame where the product is biggest: `uv run --with numpy --with pillow python {HERE}/hero_pick.py {shot_} --times <3 "
                f"moments> --out {j['workdir']}/hero.jpg`, hero.jpg in cover_spec.json, make_poster_cover.py again. The listing's picture may stand in "
                "`circles`. HERO_OK=1 only when no raw frame shows the whole product clean (say so in --notes)")
    return (f"{path}: the hero is {'of unknown origin (' + hero[5:] + ')' if hero.startswith('file:') else hero or 'unmarked'}, "
            "not a raw shot: a frame of the finished clip carries its subtitle and pills. Take it with `uv run --with numpy "
            f"--with pillow python {HERE}/hero_pick.py {files[0] if files else '<raw shot>'} --times <3 moments> --out "
            f"{j['workdir']}/hero.jpg` (crop with `hero_box` in the spec); then run make_poster_cover.py again")


def cmd_deliver(j, a):
    job_paths(j, a)
    lack = [f"missing --{k}" for k in ("final", "hashtags", "cover", "caption") if not (getattr(a, k) or "").strip()]
    if a.report:
        report = json.load(open(a.report, encoding="utf-8"))
    elif j["mode"] == "gameplay" and os.path.exists(a.final):
        v, au = av_durations(a.final)        # build_v5 writes no report; its --check and the gates ran before
        if v is None or au is None:
            raise Refused(f"deliver refused: {a.final} has no {'video' if v is None else 'audio'} stream")
        report = {"v_dur": round(v, 2), "a_dur": round(au, 2), "flags": []}
    else:
        report = {}
        if j["mode"] != "gameplay":                  # one refusal names it all (12-20..26: 424 refusals, many a flag at a time)
            lack.append("deliver needs --report report.json (only 🎬 gameplay may omit it)")
    gfx = json.load(open(a.gfx, encoding="utf-8")) if a.gfx else {}
    acks = parse_acks(a.ack)
    probs = lack + deliver_problems(j, report, gfx, a.hashtags, acks, a.style == "footage")
    a.hashtags = hashtags.complete(a.hashtags)       # this set goes to the buttons, the log row and the Reel
    fdigest = sha256(a.final) if os.path.exists(a.final) else None
    probs += [f"post hook: {p}" for p in post_hook_problems(a.post_hook, j, fdigest)]
    probs += [f"comment: {p}" for p in comment_problems(a.comment, j, a.post_hook, fdigest)]
    if a.style and not (j["mode"] == "gameplay" and a.style in ("gameplay", "footage")):
        probs.append("--style is only for 🎬 jobs: gameplay (a game) or footage (a brand product film)")
    if a.final and not os.path.exists(a.final):
        probs.append(f"no final file {a.final}")
    if not os.path.exists(a.cover):
        probs += [f"no cover {a.cover}"] if a.cover else []
    elif cover_problem(j, a.cover):
        probs.append("cover: " + cover_problem(j, a.cover))
    if j["mode"] in FLOW_MODES and os.path.exists(a.final):
        probs += black_tail_problems(a.final)
    if j["mode"] == "gameplay" and os.path.exists(a.final):
        probs += silent_problems(j, a.final)
    if j["mode"] == "gameplay" and os.path.exists(a.final) and not os.environ.get("ENDCARD_OK"):
        probs += endcard_problems(a.final, endcard_rect(j, a.final))
    if a.style == "footage" and gfx and os.path.exists(a.final) and not endcard_rect(j, a.final):
        probs += cta_product_problems(gfx, av_durations(a.final)[0])
    if not os.environ.get("CTA_OK"):
        probs += link_text_problems(report, gfx)
    probs += spec_deliver_problems(j, a, report, gfx)
    probs += listing_problems(j, a)
    probs += model_deliver_problems(j, a, report, gfx)
    probs += claim_deliver_problems(j, a, report, gfx)
    probs += health_deliver_problems(j, a, report, gfx)
    probs += own_use_deliver_problems(j, a, gfx)
    probs += identity_problems(j, a.identity)
    probs += headline_note_problems(a.notes, gfx)
    probs += link_problems(j)
    if probs:
        raise Refused("deliver refused:\n- " + "\n- ".join(probs))
    again = ["--again"] if (j.get("delivery") or {}).get("sha256") == fdigest else []      # a rerun after a failed send: its own row
    rc, out, err = run(["python3", os.path.join(HERE, "verify-clip.py"), a.final, "--log", CLIP_LOG, *again])
    if rc:
        raise Refused(f"verify-clip failed: {out[-400:]} {err[-400:]}")
    try:
        verdict = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise Refused(f"verify-clip printed no verdict: {out[-300:]}") from None
    final = verdict.get("sent_from") or a.final
    digest = sha256(final)
    if verdict.get("sha256") and verdict["sha256"] != digest:
        raise Refused("verify-clip checked a different file than the one about to be sent")
    prev = j.get("delivery") or {}
    if prev.get("sha256") != digest:          # a different final = a fresh delivery
        prev = {}
    done = dict(prev.get("partial") or {})
    if not prev.get("logged"):
        edit_ids = [at["edit_id"] for s in j["shots"] for at in s["attempts"] if real_edit_id(at.get("edit_id"))]
        credits = billed_credits(j)
        notes = (f"REVISED: {j['revision']} | " if j.get("revision") else "") + (a.notes or "")
        notes += f" | job {j['job']} production={j['production']}"
        if j.get("fallback"):
            notes += f" fallback: {j['fallback']['reason']}"
        notes += ack_notes(j, acks)
        notes += "".join(f" | {n}" for n in report.get("notes") or [])
        if a.identity:
            notes += f" | identity {a.identity}"
        row = {"date": dt.date.today().isoformat(), "product": j["product"], "category": a.category,
               "style": a.style or j["mode"], "character": j.get("character"),
               **({"cast": j["cast"]} if j.get("cast") else {}), "edit_id": edit_ids[-1] if edit_ids else None,
               "sha256": digest, "hook_id": a.hook_id, "recipe": (j.get("board") or {}).get("recipe"), "post_hook": a.post_hook.strip(),
               "comment": a.comment.strip(), "hashtags": a.hashtags,
               "duration_s": round(float(report.get("v_dur") or 0), 2),
               "credits": (0 if j["mode"] == "gameplay" else
                           sum(c for c in credits if c) if credits and all(c is not None for c in credits) else None),
               **({"credits_est": True} if any(at.get("credits_est") for s in all_shots(j) for at in s["attempts"]) else {}),
               "notes": notes.strip(" |"), "timing": timeline(j, now(), job_asks(j, now()), queue_gate(j)),
               "vision": job_vision(j), **({"plate": j["plate"]["state"]} if j.get("plate") else {})}
        os.makedirs(os.path.dirname(CLIP_LOG), exist_ok=True)
        with open(CLIP_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    j["delivery"] = {"sha256": digest, "logged": True, "partial": done}
    label = j["job"] + ("-rev" if j.get("revision") else "")
    word = search_words(j, a.keyword)
    buttons, words = copy_steps(["python3"], a.hashtags, j["link"], CHAT, j["product"], a.post_hook.strip(), a.comment.strip(), word)
    steps = [("clip", ["python3", os.path.join(HERE, "send_clip.py"), final, a.caption[:1000], CHAT, label]),
             ("copy_buttons", buttons),
             ("cover", ["python3", os.path.join(HERE, "send_photo.py"), a.cover, "ปกคลิป", CHAT, f"{label}_cover"])]
    if words:
        steps.append(("keyword", words))
    for name, cmd in steps:
        if done.get(name) == "ok":
            continue
        if os.environ.get("CLIPJOB_NO_TG"):
            done[name] = "skipped (CLIPJOB_NO_TG)"
            continue
        rc, out, err = run(cmd)
        if rc:
            j["delivery"].update({"partial": done, "failed_at": name})
            log(j, f"deliver failed at {name}")
            save(j)
            raise Refused(f"{name} send FAILED — rerun the same deliver command (finished steps are skipped): "
                          f"{out[-300:]} {err[-300:]}")
        done[name] = "ok"
        j["delivery"]["partial"] = done
        save(j)
    if (a.identity or "").startswith("drift:") and not os.environ.get("CLIPJOB_NO_TG"):
        notify(drift_text(j, a.identity))
    j["status"] = "delivered"
    j.pop("revision", None)
    was = (j.get("delivery") or {}).get("kit") or {}
    j["delivery"] = {"at": iso(), "sha256": digest, "file": final, "sent": done, "logged": True, "kit": kit.counts(report, gfx)}
    if j["mode"] == "gameplay":
        if gfx == {} and was.get("image_stickers"):
            j["delivery"]["kit"]["image_stickers"] = was["image_stickers"]
        j["delivery"]["sticker_prints"] = sorted({h for f in kit.sticker_files(gfx, j.get("workdir")) if (h := kit.picture_print(f))})
    try:
        j["delivery"]["kept"] = keep_final(label, final, a.cover)
        keep_ref(j)
    except OSError as e:                                # a full disk never blocks a delivery that already went out
        j["delivery"]["kept"] = f"not kept: {e}"
    log(j, "delivered")
    t_end = now()
    j["timing"] = timeline(j, t_end, job_asks(j, t_end), queue_gate(j, t_end))
    j["timing"]["vision"] = job_vision(j, t_end)
    kept = j["delivery"]["kept"]
    j["delivery"]["mirror"] = {"job": j["job"], "sha256": digest,
                               # pending = spawn_mirror sends it once this job is saved; off = recorded anyway,
                               # so `clipjob.py mirror JOB` can send it later from a process that has the env
                               **({"state": "pending"} if mirror_chat() else
                                  {"state": "off", "why": f"{MIRROR_TOKEN_ENV} / {MIRROR_CHAT_ENV} not set "
                                                          "in the deliver process"}),
                               "file": kept[0] if isinstance(kept, list) and kept else final,
                               "cover": kept[1] if isinstance(kept, list) and len(kept) > 1 else a.cover,
                               "caption": a.caption[:1000], "hashtags": a.hashtags,
                               "link": j["link"], "product": j["product"], "label": label,
                               "post_hook": a.post_hook.strip(), "comment": a.comment.strip(), **({"keyword": word} if word else {})}
    arm_close(j)
    first = (j.get("timing_earlier") or [None])[0]
    ask = needs_account(j)
    info = report_info(report) + [f"ℹ️ คลิปนี้ไม่มีหัวข้อ «{h}» ที่อยู่บนบอร์ด" for h in undrawn_headlines(j, report, gfx)]
    info += [f"ℹ️ ป้าย «{t}» ไม่มีที่วางในคลิป" for t in lost_pills(report, gfx)] if j["mode"] in HANDS_MODES else []
    info += [f"ℹ️ หัวข้อ «{h['text']}» ไม่มีที่ว่างในช็อตของบอร์ด เลยขึ้นที่วินาที {float(h['start']):g} แทน" for h in gfx.get("headlines") or []
             if isinstance(h, dict) and str(h.get("shot_why") or "").startswith("no free")]
    notify(f"ส่งงาน {j['job']} ครบแล้วค่ะ\n{timeline_text(j['timing'])}\n"
           + (f"(รอบแรก {timeline_text(first).removeprefix('⏱ ')})\n" if first else "")
           + "".join(f"{x}\n" for x in info)
           + delivery_credit_text(j, ask) +
           f"กด {CLOSE_BTN} เพื่อปิดงาน · ไม่กดภายใน {CLOSE_S // 60} นาที ปิดให้เอง",
           close_keyboard(j["job"], ask))             # replaces the review reply keyboard
    left = credit_left_text()
    if left:
        notify(left, close_keyboard(j["job"], ask))   # the same buttons again: a message without them removes 🏁
    return j["delivery"]


def delivery_credit_text(j, ask):
    """Fix 2026-12-18: a 🤖 job re-reads the balance live while Chrome is still up (drift shown), a 📝 job asks which
    account its files came from (buttons, never a wait). What is left today goes out on its own (credit_left_text).
    Never raises."""
    lines = []
    try:
        main = [_epoch(at["submitted_at"]) for sh in all_shots(j) for at in sh.get("attempts") or []
                if at.get("submitted_at") and attempt_account(j, at) == "main"]
        if main:
            c = credits_load() or {}             # flow_chrome.py down read it when the post build closed Chrome
            fresh = c.get("at") and str(c.get("src", "")).startswith("live read") and _epoch(c["at"]) >= max(main)
            r = j["credit_read"] = ({"balance": c["balance"], "drift": c.get("drift"), "at": c["at"], "how": "Chrome close"}
                                    if fresh else {**live_credit_read(), "at": iso()})
            lines.append(f"💳 อ่านสดหลังจบงาน: {r['balance']}"
                         + (f" (บัญชีคาดไว้ {r['balance'] - r['drift']}, ต่าง {r['drift']:+d})" if r.get("drift") else "")
                         if r.get("balance") is not None else f"💳 อ่านเครดิตสดไม่สำเร็จ ({r['error'][:80]}) · ใช้ยอดประมาณ")
        if ask:
            lines.append("📝 ไฟล์งานนี้ gen จากบัญชีไหนคะ? กด 💳 บัญชีหลัก / 🆓 บัญชีฟรี ตอนไหนก็ได้ "
                         "(ไม่กด = ไม่นับ)")
    except Exception as e:                            # a credit line never blocks a delivery
        lines.append(f"💳 คำนวณเครดิตไม่สำเร็จ ({type(e).__name__})")
    return "".join(ln + "\n" for ln in lines)


def cmd_reel(j, again=False):
    """Fix 2026-11-25: the delivered final goes to the Facebook Page as a DRAFT Reel with the caption, the hashtags
    and the AI label (reels.py); Fix adds the Shopee affiliate basket in the Facebook app and publishes it. The
    Reels API has no product-tag field, so the draft is as far as a script can take it."""
    m = (j.get("delivery") or {}).get("mirror")
    if j["status"] != "delivered" or not m:
        raise Refused(f"job {j['job']} is not delivered (or was delivered before the caption was recorded)")
    if (j.get("reel") or {}).get("video_id") and not again:
        return {"job": j["job"], "reel": j["reel"], "note": "draft already uploaded; --again uploads another"}
    page, token = (os.environ.get(n, "").strip() for n in REEL_ENV)
    if not page or not token:
        raise Refused("FB_PAGE_ID / FB_PAGE_TOKEN not set in this container (vault stacks.hermes_agent.facebook.*)")
    if not os.path.exists(m["file"]):
        raise Refused(f"final {m['file']} is gone (clips/finals keeps {KEEP_DAYS} days)")
    sys.path.insert(0, HERE)
    import reels
    try:
        r = reels.draft(m["file"], reels.description_for(m.get("caption"), m.get("hashtags")), page, token)
    except (reels.GraphError, OSError) as e:
        log(j, f"reel draft failed: {e}")
        save(j)
        raise Refused(f"Facebook did not take the draft: {e}") from None
    j["reel"] = {"video_id": r["video_id"], "state": "draft", "at": iso(), "status": r["status"]}
    log(j, f"reel draft uploaded: {r['video_id']}")
    save(j)
    return {"job": j["job"], "reel": j["reel"],
            "next": "tell Fix: ร่าง Reel (แคปชัน + hashtag + ป้าย AI) อยู่ในเพจแล้ว — เปิดร่างในแอป/Meta Business Suite "
                    "ปักตะกร้า Shopee แล้วกดโพสต์"}


def summary(j):
    out = {"job": j["job"], "mode": j["mode"], "production": j["production"], "status": j["status"],
           "product": j["product"], "updated": j["updated"],
           "shots": {s["k"]: s["state"] for s in j["shots"]}}
    if j["shots"]:
        out["model"] = {s["k"]: MODELS[shot_model(s)] for s in j["shots"]}
    if j.get("stage"):
        out["stage"] = j["stage"]
    if names := todo_names(j):
        out["still_missing"] = ", ".join(names) + f" (clipjob.py todo {j['job']} says how)"
    if j.get("twin"):
        out["twin"] = j["twin"]
    if left := ai_left(j):
        out["ai_upscale_min_left"] = left
    if j.get("fallback"):
        out["fallback"] = j["fallback"]
    if j.get("close"):
        out["close"] = {k: v for k, v in j["close"].items() if k in ("state", "due", "at", "by", "freed_mb")}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new"); s.add_argument("job"); s.add_argument("--mode", required=True, choices=MODES)
    s.add_argument("--product", required=True); s.add_argument("--link", default="")
    s.add_argument("--shots", type=int, default=0); s.add_argument("--ref", action="append", default=[])
    s.add_argument("--workdir")
    s.add_argument("--character", type=no_character, help="🧑 only: the roster pick. Nobody in the clip = leave it out")
    s.add_argument("--cast", choices=CASTS, help="family = mother (the --character chip) + a prompt-described child")
    s.add_argument("--kid", help="family cast: the child's look line (age with unit, hair, outfit), verbatim in every shot")
    s.add_argument("--seconds", help="Omni only: per-shot length 8 or 8,6,8 (3-10, default 10)")
    s.add_argument("--model", choices=sorted(MODEL_ARGS), help="lite (default: Veo 3.1 Lite, ~8 s, 10 cr) | omni (360p, "
                   "1 cr/s) | omni720 (3 cr/s, only when Fix asked for 720p)")
    s = sub.add_parser("board"); s.add_argument("job")
    s.add_argument("--hook-id"); s.add_argument("--mode", choices=MODES)
    s.add_argument("--recipe", help="🧑/✋: the story recipe on this board (`clipjob.py pick-recipe <job>`, recipe.py)")
    s.add_argument("--check", action="store_true")
    s.add_argument("--model", choices=sorted(MODEL_ARGS), help="omni = the order named Omni: use beats may stay on the "
                                                           "shot lines (Lite boards show hold-and-show)")
    s = sub.add_parser("spec"); s.add_argument("job")
    s.add_argument("--ok", action="append", default=[], metavar="TOKEN", help="Fix picked this number (e.g. 800A)")
    s.add_argument("--rescan", action="store_true")
    s = sub.add_parser("intake"); s.add_argument("job"); s.add_argument("--product", required=True)
    s.add_argument("--link", default=""); s.add_argument("--mode", choices=MODES); s.add_argument("--workdir")
    s.add_argument("--order", help="his order text, only when state.db does not hold it")
    s = sub.add_parser("idcheck"); s.add_argument("job"); s.add_argument("shot", type=int); s.add_argument("--raw")
    s = sub.add_parser("startframe"); s.add_argument("job"); s.add_argument("shot", type=int)
    s = sub.add_parser("photo"); s.add_argument("job")
    s.add_argument("--use", help="the picture that shows the whole product best (img2.jpg, or a crop in the workdir)")
    s.add_argument("--none", help="why there is none: only an order that came with no picture")
    s.add_argument("--shape", help="the outline of the ORDERED option, when the picture shows another colour / a pack")
    s = sub.add_parser("size"); s.add_argument("job"); s.add_argument("text", nargs="?", default="")
    s.add_argument("--unknown", help="why no size exists (no unit in the title or any image)")
    s = sub.add_parser("tries"); s.add_argument("job"); s.add_argument("shot", type=int, nargs="?")
    s.add_argument("n", nargs="?"); s.add_argument("--tap", help="Fix's button text, verbatim: 🔢 2 รอบ · ช็อต 1 · <job>")
    s = sub.add_parser("genrate"); s.add_argument("--since", help="YYYY-MM-DD (job created on or after)")
    s = sub.add_parser("vofit"); s.add_argument("line", nargs="+"); s.add_argument("--seconds", required=True)
    s = sub.add_parser("shots"); s.add_argument("job"); s.add_argument("--spec", required=True)
    s = sub.add_parser("cost"); s.add_argument("job", nargs="?"); s.add_argument("--seconds")
    s.add_argument("--res", default="720p"); s.add_argument("--model", choices=sorted(MODEL_ARGS))
    s.add_argument("--shots", type=int, default=0, help="Lite: how many shots (no --seconds)")
    s = sub.add_parser("model"); s.add_argument("job"); s.add_argument("value", choices=sorted(MODEL_ARGS))
    s.add_argument("--shot", type=int); s.add_argument("--seconds")
    s = sub.add_parser("production"); s.add_argument("job"); s.add_argument("value", choices=["auto", "prompt"])
    s.add_argument("--fix", help="🤖 -> 📝: a phrase from Fix's own message that asks for it")
    s = sub.add_parser("reshape"); s.add_argument("job"); s.add_argument("--shots", type=int, required=True)
    s.add_argument("--seconds")
    s = sub.add_parser("status"); s.add_argument("job", nargs="?")
    s = sub.add_parser("reserve"); s.add_argument("job"); s.add_argument("shot", type=int)
    s.add_argument("--wait", action="store_true")
    s.add_argument("--chips", help="the file chip_read.py --out wrote for the box as it is now (product, character; shot ≥2: the start frame)")
    s = sub.add_parser("submitted"); s.add_argument("job"); s.add_argument("shot", type=int)
    s.add_argument("--edit-id"); s.add_argument("--credits", type=int)
    s = sub.add_parser("edit-id"); s.add_argument("job"); s.add_argument("shot", type=int); s.add_argument("edit_id")
    s = sub.add_parser("submit-failed"); s.add_argument("job"); s.add_argument("shot", type=int)
    s.add_argument("--reason", required=True); s.add_argument("--credits-spent", action="store_true")
    s = sub.add_parser("refused"); s.add_argument("job"); s.add_argument("shot", type=int); s.add_argument("--card", required=True)
    s = sub.add_parser("trouble"); s.add_argument("job"); s.add_argument("--step", required=True)
    s.add_argument("--reason", required=True)
    s = sub.add_parser("fallback"); s.add_argument("job"); s.add_argument("--reason", required=True)
    s = sub.add_parser("pack"); s.add_argument("job"); s.add_argument("--shot", type=int)
    s.add_argument("--no-send", action="store_true")
    s.add_argument("--ref", action="append", default=[],
                   help="a new / re-cropped reference picture: joins the job's refs and goes out with this pack")
    s.add_argument("--no-start-frame", action="store_true",
                   help="attach no start frame this round (the chain line says so; the prompt must not ask for one)")
    s = sub.add_parser("ingest"); s.add_argument("job"); s.add_argument("file")
    s.add_argument("--reply-text"); s.add_argument("--shot", type=int)
    s.add_argument("--sure", help="two 📝 jobs open and the file replied to nothing: Fix's words naming the clip it is for")
    s.add_argument("--credits", type=int, help="the real spend when Fix names it (the file's length already "
                                                 "tells Lite from Omni)")
    s.add_argument("--tries", type=int, help="gens Fix ran in Flow for this file (his caption: 'รอบ 3')")
    s.add_argument("--caption", help="Fix's caption on the file message, verbatim: the tries count is read from it")
    s = sub.add_parser("scan"); s.add_argument("job"); s.add_argument("shot", type=int); s.add_argument("--raw")
    s = sub.add_parser("ready"); s.add_argument("job"); s.add_argument("shot", type=int)
    s.add_argument("--raw"); s.add_argument("--frame"); s.add_argument("--identity"); s.add_argument("--pixel-ok")
    s.add_argument("--parts-ok", help="why the parts check's difference is not real: the blind read's answer")
    s.add_argument("--no-send", action="store_true"); s.add_argument("--resend", action="store_true")
    s = sub.add_parser("decide"); s.add_argument("job", nargs="?"); s.add_argument("shot", nargs="?", type=int)
    s.add_argument("decision", nargs="?", choices=["approve", "regen"]); s.add_argument("--text")
    s = sub.add_parser("account-tap", help=argparse.SUPPRESS)
    for k in ("--text", "--chat", "--user"):
        s.add_argument(k, required=True)
    sub.add_parser("account-sweep", help=argparse.SUPPRESS)
    s = sub.add_parser("assemble-check"); s.add_argument("job")
    s = sub.add_parser("ai-wait"); s.add_argument("job")
    s = sub.add_parser("ai-skip"); s.add_argument("job")
    s = sub.add_parser("deliver"); s.add_argument("job")
    for k in ("--final", "--hashtags", "--cover", "--caption"):
        s.add_argument(k, default="")               # a missing one is refused by cmd_deliver, together with everything else
    s.add_argument("--post-hook", default=""); s.add_argument("--comment", default="")
    s.add_argument("--keyword", help="the Shopee search words sent with the clip; left out = made from the product name (searchword.py)")
    s.add_argument("--report"); s.add_argument("--style"); s.add_argument("--gfx"); s.add_argument("--hook-id"); s.add_argument("--category")
    s.add_argument("--notes"); s.add_argument("--ack", action="append", default=[])
    s.add_argument("--identity", help="📝 Flow job with refs: match | drift:<what>@<s> from the post sheet read")
    s = sub.add_parser("cancel"); s.add_argument("job"); s.add_argument("--reason", required=True)
    s = sub.add_parser("todo", help="what the clip still lacks for deliver: the list deliver checks, before the work"); s.add_argument("job")
    s = sub.add_parser("drop-shot", help="finish with fewer shots: Flow keeps refusing the last one, or Fix cut it"); s.add_argument("job")
    s.add_argument("shot", type=int); s.add_argument("--why", required=True)
    s = sub.add_parser("pick-recipe", help="🧑/✋: the story recipe for this board (IU picks, Fix 12-21)"); s.add_argument("job")
    s.add_argument("--mode", choices=("presenter", "hands"))
    s = sub.add_parser("twin", help="Fix tapped 🎬+🧑 (or typed both): this intake job = 🧑, <job>-ft = its 🎬 twin, queued behind it")
    s.add_argument("job")
    s = sub.add_parser("remode"); s.add_argument("job"); s.add_argument("mode", choices=["presenter", "hands", "product"])
    s.add_argument("--fix", required=True, help="a phrase from Fix's own message that asks for the other kind of clip")
    s = sub.add_parser("to-presenter"); s.add_argument("job")
    s.add_argument("--why", required=True, help="Thai, short: goes on the board question (ฟุตเทจทางการ …)")
    s.add_argument("--unique", type=float, help="unique clean seconds when windows.py counted one film twice")
    s.add_argument("--fix", help="Fix's own words asking for 🧑")
    s = sub.add_parser("note"); s.add_argument("job"); s.add_argument("text")
    s = sub.add_parser("rename", help="the job's short product name (a misread model number)"); s.add_argument("job"); s.add_argument("product")
    s = sub.add_parser("link"); s.add_argument("job"); s.add_argument("url")      # Fix moved the clip to another listing
    s.add_argument("--product", help="the new listing's title"); s.add_argument("--not-mine", help="Fix's words: that link is not for this clip")
    s = sub.add_parser("vision-gate", help=argparse.SUPPRESS)        # the clip-vision-gate plugin's question
    s.add_argument("--session", default=""); s.add_argument("--call", default=""); s.add_argument("--url", default="")
    s = sub.add_parser("tool-gate", help=argparse.SUPPRESS); s.add_argument("--tool", default="")   # the plugin's
    s = sub.add_parser("cron-gate", help=argparse.SUPPRESS); s.add_argument("--args", required=True)   # the plugin's
    s = sub.add_parser("turn-gate", help=argparse.SUPPRESS); s.add_argument("--session", default=""); s.add_argument("--no-retry", action="store_true")    # the plugin's
    s = sub.add_parser("ask-gate", help=argparse.SUPPRESS); s.add_argument("--session", default="")     # the plugin's
    s.add_argument("--args", required=True)
    s = sub.add_parser("turn-count", help=argparse.SUPPRESS); s.add_argument("--verdict", required=True)
    s = sub.add_parser("turn-tell", help=argparse.SUPPRESS); s.add_argument("--verdict", required=True)
    s = sub.add_parser("vision-more"); s.add_argument("job")
    s.add_argument("--fix", required=True, help="Fix's own words asking for another look")
    s = sub.add_parser("credits")
    s.add_argument("--set", type=int, dest="balance", help="the balance Flow shows / Fix's figure")
    s.add_argument("--read", help="YYYY-MM-DD the number was read (default today)")
    s.add_argument("--reset", help="YYYY-MM-DD of the next credit reset, when Flow shows it")
    s.add_argument("--src", default="", help="'live read' or 'Fix'")
    s.add_argument("--daily", action="store_true", help="the morning budget message (the credit-daily cron)")
    s.add_argument("--plan", nargs="+", metavar="KEY=VALUE", help=f"change the plan: {', '.join(CREDIT_PLAN)}")
    s = sub.add_parser("account")
    s.add_argument("job")
    s.add_argument("account", choices=sorted(ACCOUNT_BTN))
    s = sub.add_parser("face-refused"); s.add_argument("job"); s.add_argument("--why", required=True)
    s = sub.add_parser("pick-character"); s.add_argument("--seed", type=int)
    s.add_argument("job", nargs="?", help="always give it: Fix's words on this job name the cast (a man, the บ้านๆ faces), else the normal female roll")
    s.add_argument("--male", action="store_true", help="the order asks for a man (characters/male.txt)")
    s.add_argument("--female", action="store_true", help="a woman (the normal roll)")
    s.add_argument("--folk", action="store_true", help="only for an order that says «ตัวละครบ้านๆ», with its job; «รีวิวถ่ายเอง» / «รีวิวบ้านๆ» is the look of the clip, not the cast")
    s = sub.add_parser("wait"); s.add_argument("job"); s.add_argument("text")
    s = sub.add_parser("stage"); s.add_argument("job"); s.add_argument("text", metavar="name")
    s = sub.add_parser("plate"); s.add_argument("job"); s.add_argument("state", choices=PLATE_STATES)
    s.add_argument("--why"); s.add_argument("--file")
    s = sub.add_parser("reopen"); s.add_argument("job"); s.add_argument("--reason", required=True)
    s = sub.add_parser("mirror"); s.add_argument("job"); s.add_argument("--auto", action="store_true", help=argparse.SUPPRESS)
    s = sub.add_parser("reel"); s.add_argument("job")
    s.add_argument("--again", action="store_true", help="upload another draft of the same final")
    s = sub.add_parser("close"); s.add_argument("job", nargs="?")
    s.add_argument("--auto", action="store_true", help=argparse.SUPPRESS)       # the deliver timer
    s.add_argument("--token", help=argparse.SUPPRESS); s.add_argument("--after", type=float, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if getattr(a, "model", None):
        a.model = MODEL_ARGS[a.model]
    if a.cmd == "model":
        a.value = MODEL_ARGS[a.value]
    if a.cmd == "tool-gate":         # the plugin, before a working tool call on a 🎬 job: never an error
        try:
            msg = timebox_gate(a.tool)
        except Exception as e:      # fail open
            print(json.dumps({"allow": True, "error": str(e)[:200]}))
            return 0
        print(json.dumps({"block": msg} if msg else {"allow": True}, ensure_ascii=False))
        return 0
    if a.cmd == "cron-gate":         # the plugin, before cronjob_manage: never an error
        try:
            msg = cron_gate(json.loads(a.args))
        except Exception as e:      # fail open
            print(json.dumps({"allow": True, "error": f"{type(e).__name__}: {e}"[:200]}))
            return 0
        print(json.dumps({"block": msg} if msg else {"allow": True}, ensure_ascii=False))
        return 0
    if a.cmd == "ask-gate":          # the plugin, before a clarify: never an error
        try:
            msg = ask_gate(a.session, json.loads(a.args))
        except Exception as e:      # fail open: the question goes out, as before the gate
            print(json.dumps({"allow": True, "error": f"{type(e).__name__}: {e}"[:200]}))
            return 0
        print(json.dumps({"block": msg} if msg else {"allow": True}, ensure_ascii=False))
        return 0
    if a.cmd in ("turn-gate", "turn-count", "turn-tell"):      # the plugin, after a turn ended: never an error
        try:
            if a.cmd == "turn-gate":
                res = turn_gate(a.session, retry=not a.no_retry)
            elif a.cmd == "turn-count":
                res = turn_count(json.loads(a.verdict))
            else:                                               # no reply_markup: a keyboard may be up
                res = {"sent": tg("sendMessage", {"chat_id": CHAT, "text": json.loads(a.verdict)["tell"]})["message_id"]}
        except Exception as e:      # fail open: the turn simply ends, as before the gate
            res = {"allow": True, "error": f"{type(e).__name__}: {e}"[:200]}
        print(json.dumps(res, ensure_ascii=False))
        return 0
    if a.cmd in ("account-tap", "account-sweep"):    # the plugin, on his 💳 / 🆓 tap / after a turn: no LLM turn, never an error
        try:
            if a.cmd == "account-sweep":
                res = {"swept": account_sweep()}
            elif not (a.chat == CHAT and a.user == CHAT):     # the hook runs before the gateway's own auth
                res = {"error": "not Fix's chat"}
            else:
                got = parse_account_text(a.text)
                res = account_tap(*got, "tap") if got else {"error": "not an account button"}
        except (Exception, SystemExit) as e:     # fail open: the tap goes to IU as before (read_token exits without a token)
            res = {"error": f"{type(e).__name__}: {e}"[:200]}
        print(json.dumps(res, ensure_ascii=False))
        return 0
    if a.cmd == "vision-gate":       # every vision_analyze: no env adoption, no close sweep, never an error
        try:
            msg = vision_gate(a.session, a.call or None, a.url)
        except Exception as e:      # fail open: a broken gate must not stop the agent's eyes
            print(json.dumps({"allow": True, "error": str(e)[:200]}))
            return 0
        print(json.dumps({"block": msg} if msg else {"allow": True}, ensure_ascii=False))
        return 0
    adopt_gateway_env()
    if a.cmd != "close":
        sweep_closes()

    def out(obj):
        if isinstance(obj, dict) and isinstance(obj.get("job"), str):   # the time box rides EVERY job command,
            try:                                                         # first, so a cut print still shows it
                tb = timebox(load(obj["job"]))
            except Exception:
                tb = None
            if tb:
                obj = {"timebox": tb, **{k: v for k, v in obj.items() if k != "timebox"}}
        print(json.dumps(obj, ensure_ascii=False, indent=1)[:6000])
        return 0

    try:
        if a.cmd == "intake":
            if os.path.exists(path_of(a.job)):
                raise Refused(f"job {a.job} exists (pick another slug, or `status {a.job}` to resume it)")
            j = intake_job(a.job, a.product, a.link, a.mode, a.workdir)
            if probs := model_problems(j, [("--product", a.product)]):
                raise Refused(probs[0])
            os.makedirs(j["workdir"], exist_ok=True)
            j["started"] = iso(workdir_started(j["workdir"], now(), lookback=INTAKE_LOOKBACK_S))
            log(j, "intake")
            settled = read_order(j, a.order)
            ahead = jobs_ahead(j["job"])
            if ahead:
                names = ", ".join(x["job"] for x in ahead)
                j["queued_behind"] = [x["job"] for x in ahead]      # clip_heartbeat skips it until those close
                try:          # no reply_markup: the job ahead may have its ✅/🔁 keyboard up
                    sent = tg("sendMessage", {"chat_id": CHAT, "text": queue_text(j, ahead)})
                    log(j, f"queued behind {names} (queue line msg {sent.get('message_id')})")
                except (Refused, OSError, ValueError, SystemExit) as e:   # read_token exits; intake must still save
                    log(j, f"queued behind {names} (queue line not sent: {str(e)[:120]})")
            # photos already copied (intake_images.py ran first: it found no job JSON, so it scanned nothing —
            # deli-100w-cable 2026-11-30): the spec scan happens here, before any board text is written
            if order_images(j):
                spec_scan(j)
            save(j)
            twin = make_twin(j) if (j.get("order") or {}).get("twin") and j.get("mode") == "presenter" else None
            nxt = (f"{settled}. " + ("" if j.get("mode") == "gameplay" else
                                     f"Pick the product picture with `clipjob.py photo {j['job']}` (never ask him for one). ")
                   + "clipjob.py note <job> \"<done; next>\" after each stage (photo, board sent/approved); "
                     "clipjob.py new <job> … after the board")
            sn = spec_next(j) if j.get("spec") else None
            if sn:
                nxt = f"{sn}. Then: {nxt}"
            if ahead and not held(j):
                nxt = (f"{ahead[0]['job']} waits on Fix / the AI upscale, so this order STARTS NOW (the line to Fix went out, send no "
                       f"other): {nxt}. Two clips are open: Fix's file or answer for {ahead[0]['job']} goes first when it comes, then "
                       "back to this one; every `clarify` names its product")
            elif ahead:
                nxt = (f"queue line (คิวที่ {len(ahead) + 1}) already sent to Fix — send no other. clipjob.py note "
                       f"{j['job']} \"gated until {ahead[-1]['job']} delivered\", then finish {ahead[0]['job']} first")
            if twin:
                nxt = f"{nxt}. {twin_next(j, twin)}"
                j = load(j["job"])
            return out({**summary(j), **({"queued_behind": j["queued_behind"]} if ahead else {}), "next": nxt})
        if a.cmd == "pick-recipe":
            import recipe
            j = load(a.job)
            mode = a.mode or j.get("mode")
            if mode not in HANDS_MODES:
                raise Refused(f"recipes are for 🧑 / ✋ boards; {a.job} is {mode or 'mode-less'} (--mode presenter|hands)")
            rid, recent = recipe.pick(mode, recipe_uses(exclude=j["job"]), j.get("cast"))
            if mode == "presenter" and (said := recipe_said(j)):
                rid = said
            return out({**recipe.card(rid), "recent": recent,
                        "next": f"write board.txt in this recipe: its `board_line` as is, its beats, `กล้อง: <move>` on every "
                                f"shot line ({' / '.join(recipe.CAMERA)}), one `✂️ ตัดต่อ: <trick> @<วิ>` line; then `board "
                                f"{a.job} --check --recipe {rid}` (same flag on the stamp) and `camera` per shot in shots.json. "
                                "Never ask Fix which recipe: he changes it with ✏️ on the board"})
        if a.cmd == "twin":
            j = load(a.job)
            t = make_twin(j)
            return out({**summary(load(a.job)), "twin_job": summary(t),
                        "next": f"{twin_next(j, t)}. Now the 🧑 one: `clipjob.py photo {j['job']}` … board (router step 5)"})
        if a.cmd == "board":
            j = load(a.job); need_open(j)
            if a.mode and j.get("shots") and a.mode != j.get("mode"):
                # nextool-gemini-s30e 12-26 20:10: a ✋ board stamped on a 🧑 job with both prompts packed turned the record into a ✋ job
                raise Refused(f"job {a.job} runs as {MODE_TH.get(j.get('mode'), j.get('mode'))}: `clipjob.py remode {a.job} {a.mode} --fix \"<his words>\"` "
                              "first, then this board")
            if a.mode:
                j["mode"] = a.mode
            if not j.get("mode"):
                raise Refused("board needs --mode presenter|product|hands|gameplay: intake ran without one and the "
                              "board is where the hand plan is checked (🧑/✋), so the mode Q1 settled goes on here")
            if a.check:
                squat_board_check(j, a.model or (j.get("order") or {}).get("model"))
                length_board_check(j)
                board_hands_check(j)
                lift_board_check(j)
                words_board_check(j)
                hook_board_check(j, a.hook_id)
                recipe_board_check(j, a.recipe)
                lite_board_check(j, a.model)
                showcase_board_check(j)
                ins3 = insert_board_check(j)
                cast_board_check(j)
                vo = vo_board_check(j)
                board_numbers_check(j)
                model_board_check(j)
                cta_board_check(j)
                credits_board_check(j)
                particle_board_check(j)
                sh_next = shade_board_check(j)
                if a.mode:
                    log(j, f"mode={a.mode} (board check)"); save(j)
                res = {"job": a.job, "mode": j["mode"], "board_ok": True, **({"vo": vo} if vo else {}), **({"insert3d": ins3} if ins3 else {})}
                if j["mode"] in FLOW_MODES:
                    res["credits_line"] = credits_line()
                    res["model_advice"] = model_advice(j)
                    btxt = os.path.join(j["workdir"], "board.txt")
                    try:
                        has = res["credits_line"].split(": ", 1)[1][:12] in open(btxt, encoding="utf-8").read()
                    except (OSError, IndexError):
                        has = True
                    if not has:
                        res["warning"] = "board.txt's 💳 line does not quote credits_line — paste it verbatim"
                if j["mode"] in FLOW_MODES:
                    res["approval_question"] = approval_question(j, a.model or (j.get("order") or {}).get("model"),
                                                                 res.get("model_advice"))
                    photo_board_check(j, res); save(j)
                    import orderact
                    if said := orderact.notes((j.get("order") or {}).get("acts"), _read(os.path.join(j["workdir"], "board.txt"))):
                        res["warning"] = "; ".join(x for x in (res.get("warning"), *said) if x)
                return out({**res, "next": "stamp it first: clipjob.py board <job> --hook-id <id> with these same flags "
                              + ("(--recipe included) " if j["mode"] in HANDS_MODES else "")
                              + 
                              "(a refused stamp after the send = a board Fix has that was never checked)"
                            + (f" — {sh_next}" if sh_next else "")
                            + ", then send the board from board.txt, then `--check` again and ONE clarify = its "
                              "`approval_question` as printed (no model question, no driver question, no photo question)"})
            if not HOOK_ID_RE.match(a.hook_id or ""):
                raise Refused("board needs --hook-id: the hooks.md id of the hook on this board (`perf.py pick-hook`), "
                              "or custom-<slug>-N for a line written for this clip. The picker counts every board as a "
                              "use: game-2 went on 3 boards in 12 days because Fix's rewrite logged a custom id and "
                              "the template never aged (Fix 2026-11-26: hooks all sound the same)")
            squat_board_check(j, a.model or (j.get("order") or {}).get("model"))
            length_board_check(j)
            board_hands_check(j)
            lift_board_check(j)
            words_board_check(j)
            hook_board_check(j, a.hook_id)
            recipe_board_check(j, a.recipe)
            lite_board_check(j, a.model)
            showcase_board_check(j)
            insert_board_check(j)
            cast_board_check(j)
            vo_board_check(j)
            board_numbers_check(j)
            model_board_check(j)
            cta_board_check(j)
            credits_board_check(j)
            particle_board_check(j)
            shade_board_check(j)
            adv = model_advice(j).get("recommend") if j["mode"] in FLOW_MODES else None
            t = iso()
            hooks = [*((j.get("board") or {}).get("hooks") or []), {"id": a.hook_id, "at": t}]
            if j["mode"] in FLOW_MODES and "เกิน" in approval_question(j, a.model or (j.get("order") or {}).get("model"))["question"]:
                j[OVER_TOLD_KEY] = f"{int(day_start(now(), credits_plan(credits_load())))}"     # reserve need not say it again
            rcp = {}
            if a.recipe and j["mode"] in HANDS_MODES:
                rcp = {"recipe": a.recipe, "recipes": [*((j.get("board") or {}).get("recipes") or []), {"id": a.recipe, "at": t}]}
            j["board"] = {"sent": t, "hook_id": a.hook_id, "hooks": hooks, **({"ranges": rg} if (rg := board_ranges(j)) else {}), **rcp, **({"advice": adv} if adv else {})}
            log(j, f"board sent (hook {a.hook_id}" + (f", recipe {a.recipe})" if rcp else ")"))
            spec_scan(j); save(j)
            nxt = ("NOW send the board from board.txt as its own message (send_status.py), then one clarify with "
                   "`approval_question` as printed, then wait. "
                   "`new` refuses until Fix replies after this moment (stamped after his answer = refused)")
            sn = spec_next(j)
            aq = ({"approval_question": approval_question(j, a.model or (j.get("order") or {}).get("model"), model_advice(j))}
                  if j["mode"] in FLOW_MODES else {})
            return out({"job": a.job, "board": j["board"], **aq, **({"spec": j["spec"]} if sn else {}),
                        "next": nxt + (f". {sn}" if sn else "")})
        if a.cmd == "new":
            if not a.ref and os.path.exists(path_of(a.job)):
                pic = (load(a.job).get("photo") or {}).get("file")
                a.ref = [pic] if pic else []
            missing = [r for r in a.ref if not os.path.exists(r)]
            if missing:
                d = os.path.dirname(missing[0]) or "."
                imgs = sorted(f for f in os.listdir(d) if ORDER_IMG_RE.match(f)) if os.path.isdir(d) else []
                raise Refused(f"ref not found: {missing}" + (f" — intake wrote {', '.join(imgs)}; a photo that passed AS "
                                                            f"IS is that file (--ref {os.path.join(d, imgs[0])})"
                                                            if imgs else ""))
            old = load(a.job) if os.path.exists(path_of(a.job)) else None
            if (a.mode == "presenter" and a.character and not character_image(a.character)
                    and not os.environ.get("CLIPJOB_NO_PORTRAIT_OK")):
                raise Refused(f"no portrait {CHAR_DIR}/{a.character}.jpg — without it the identity check cannot compare "
                              "her face and the prompt pack cannot give Fix's other account the character "
                              "(champion-trashbag-roll 2026-11-22: น้องเอิร์ธ, the one MALE roster entry, came back a "
                              "woman). Create the character in Flow first (0 credits, also in 📝) or open its tile, "
                              "and save its image there (flow-driver templates/character-prompt.md) "
                              "or pick a roster name that has one")
            if a.mode == "presenter" and a.character:
                character_check(a.character, j=old)
            board = board_gate(old, a.mode)
            sq = squat_hold({**(old or {}), "mode": a.mode, "product": a.product or (old or {}).get("product")})
            if sq:
                if a.model in OMNI or model_of((board or {}).get("answer"), ((old or {}).get("order") or {}).get("model")) in OMNI:
                    raise Refused(squat_refusal(sq))
                a.model = "lite"
            if old and a.seconds and a.mode in FLOW_MODES:
                picked = a.model or model_of((board or {}).get("answer"), (old.get("order") or {}).get("model"))
                new_length_check(old, a.seconds, a.shots, picked)
                if passed_ranges(old) and {int(x) for x in re.findall(r"\d+", a.seconds)} != {LITE_SECONDS}:
                    a.model = picked or "omni360"        # as without --seconds: a board of other lengths is no Lite plan
            if old and not a.seconds and a.mode in FLOW_MODES and len(bs := [x for x, _ in passed_ranges(old)]) == a.shots \
                    and any(x != LITE_SECONDS for x in bs):
                # the lengths he approved on the board (pliers / adjwrench 12-17: 10 s boards opened as 8 s Lite)
                picked = a.model or model_of((board or {}).get("answer"), (old.get("order") or {}).get("model"))
                if picked != "lite":
                    a.seconds, a.model = ",".join(map(str, bs)), picked or "omni360"
            j = new_job(a.job, a.mode, a.product, a.link, a.shots, a.ref, a.workdir, a.character, a.seconds,
                        a.cast, a.kid, a.model)
            if old and a.mode == "presenter" and a.character:
                cast_board_check({**old, "mode": a.mode}, a.character)
            if old:
                j = promote_intake(old, j)
                log(j, "created (from intake)")
            else:
                log(j, "created")
            if board:
                j["board"] = board
                log(j, "board approved: " + (f"{board['answer']!r} at {board['answer_at'][11:16]}" if board.get("answer")
                                             else f"unverified ({board.get('unverified')})"))
            os.makedirs(j["workdir"], exist_ok=True)
            j.setdefault("started", iso(workdir_started(j["workdir"], now())))
            drv = driver_of((board or {}).get("answer")) if j.get("shots") else None
            if drv:
                set_production(j, drv)                   # his tap named it: no `production` call, no second question
            tap = model_of((board or {}).get("answer"), (j.get("order") or {}).get("model") or a.model) if j.get("shots") else None
            if tap and any(shot_model(s) != tap for s in j["shots"]):
                set_model(j, tap)                        # 📝 Lite / 🤖 Omni: not the driver's default, so pinned
            save(j)
            rates = {k: vo_rate(j, k) for k in range(1, len(j["shots"]) + 1)}
            nxt = {}
            if j.get("shots"):
                todo = "" if j.get("real_size") else f"clipjob.py size {a.job} \"<listing size>\" | --unknown \"<why>\", then "
                nxt = {"next": (f"{todo}write shots.json, clipjob.py shots {a.job} --spec <workdir>/shots.json, then "
                                + (f"clipjob.py pack {a.job}" if drv == "prompt" else "skill flow-driver from shot 1"
                                   if drv == "auto" else f"clipjob.py production {a.job} prompt (he named no driver: zero "
                                                         f"spend), clipjob.py pack {a.job}")
                                + ". Do it in this turn, without asking")}
            return out({**summary(j), **nxt, **({"board": j["board"]} if j.get("board") else {}),
                        "vo_rate": {k: f"{r[0]} chars / {r[1]} s = {r[2]}/s" for k, r in rates.items() if r}})
        if a.cmd == "rename":
            j = load(a.job); rename(j, a.product); save(j)
            return out({"job": a.job, "product": j["product"], "next": "the same name in the board, cover_spec.json, caption and search words"})
        if a.cmd == "link":
            j = load(a.job); set_link(j, a.url, a.product, a.not_mine); save(j)
            return out({"job": a.job, "link": j["link"], "product": j["product"],
                        "next": "go on" if a.not_mine else "the product name in pills, caption, comment and cover must fit the new listing"})
        if a.cmd == "vision-more":
            j = load(a.job); res = vision_more(j, a.fix); save(j)
            return out({**res, "next": "one more look is allowed now; settle it, then answer Fix"})
        if a.cmd == "account":
            j = load(a.job)
            set_account(j, a.account)
            save(j)
            return out({"job": a.job, "account": a.account, "line": credits_line()})
        if a.cmd == "credits" and a.daily:
            text = daily_credit_text()
            if text:
                print(text)
            return 0
        if a.cmd == "credits" and a.plan:
            return out({"plan": credits_plan_set(a.plan), "line": credits_line()})
        if a.cmd == "credits":
            if a.balance is not None:
                c = credits_set(a.balance, a.read, a.reset, a.src)
                return out({"saved": {k: c[k] for k in ("balance", "read", "reset", "src")}, "line": credits_line(c)})
            return out({"credits": {k: v for k, v in (credits_load() or {}).items() if k != "history"},
                        "budget": credits_budget(), "line": credits_line(),
                        "next": "quote `line` on the board's 💳 line verbatim; a live read in Flow or Fix's figure -> "
                                "credits --set N --src 'live read'|'Fix' [--reset YYYY-MM-DD]"})
        if a.cmd == "pick-character":
            if a.male and a.female:
                raise Refused("--male or --female, not both")
            j = load(a.job) if a.job else None
            said = folk_gate(j) if a.folk else cast_said(j)
            if a.folk or said["folk"] or said["named"]:
                want = said["named"] in folk_men() if said["named"] else {"male": True, "female": False}.get(said["folk"])
                res = pick_character(True if a.male else False if a.female else want, a.seed, True)
            else:
                res = pick_character(a.male or (said["man"] and not a.female), a.seed)
            return out(res)
        if a.cmd == "face-refused":
            j = load(a.job); need_open(j)
            name = face_refused(j, a.why); save(j)
            res = pick_character(name in male_names(), folk=name in folk_lines())
            return out({"job": a.job, "refused": name, "rests_days": FACE_REFUSED_DAYS, "pick": res["pick"], "look": res.get("look"),
                        "next": (f"do not ask Fix who: clipjob.py cancel {a.job} --reason \"Flow refused {name}\", then `intake` a new "
                                 f"job (<job>-2) and send its board with {res['pick']} and the line `⚠️ Flow ไม่รับหน้า{name} "
                                 f"เปลี่ยนเป็น{res['pick']}`; `new --character {res['pick']}` takes it. " + res["next"])})
        if a.cmd == "photo":
            j = load(a.job)
            if a.shape:
                need_open(j); sh = set_shape(j, a.shape); save(j)
                return out({"job": a.job, "shape": sh, "next": f"write its Thai line on the board yourself: `{SHAPE_MARK}: …`"})
            row = photo_pick(j, a.use, a.none); save(j)
            sh = photo_shape(j) if row["verdict"] != "none" and (j.get("mode") in (None, *FLOW_MODES)) else None
            save(j)
            return out({"job": a.job, "photo": row,
                        "next": ("the order came with no picture: references/no-photo-sourcing.md; ONE clarify for a picture only when that ladder ends empty"
                                 if row["verdict"] == "none" else
                                 "the photo is settled: no question about it, no more crops. "
                                 + (f"Put this line on the board: {row['line']} " if row.get("line") else "")
                                 + (f"And this one, word for word: {shape_line(sh)} . Compare it with the picture: it is the outline Flow "
                                    f"gets. Wrong, or another option than he ordered = clipjob.py photo {a.job} --shape \"<outline>\". "
                                    if shape_line(sh) else PACK_NEXT.format(job=a.job) + ". " if shape_is_pack(sh) else "")
                                 + "Go on with the board; `new` takes ref1.jpg by itself")})
        if a.cmd == "size":
            j = load(a.job); need_open(j)
            rs = set_real_size(j, a.text, a.unknown); save(j)
            usual = rs.get("typical")
            return out({"job": a.job, "real_size": rs,
                        "next": (f"the listing gives none, so the usual size of its kind counts: {usual['kind']} ≈ {usual['text']} (a size on the listing "
                                 f"or the box wins: clipjob.py size {a.job} \"<it>\"). " if usual else "") + "shots.json `size` = this size in WORDS against the hand / body (palm-sized, as long "
                                "as her forearm), no digits (templates/clip-prompt.md → Real size)"})
        if a.cmd == "tries":
            if a.tap:
                tap = parse_tries_tap(a.tap)
                if not tap:
                    raise Refused("not a tries button text (🔢 N รอบ · ช็อต K · <job>)")
                job_, k, n = tap
                if job_ != a.job:
                    raise Refused(f"the button belongs to job {job_}, not {a.job}")
            else:
                if a.shot is None or not (a.n or "").rstrip("+").isdigit():
                    raise Refused("tries <job> <shot> <n> | tries <job> --tap '<button text>'")
                k, n = a.shot, int(a.n.rstrip("+"))
            j = load(a.job)
            res = set_tries(j, k, n); save(j)
            return out(res)
        if a.cmd == "genrate":
            jobs = []
            for f in sorted(glob.glob(os.path.join(DIR, "*.json"))):
                try:
                    jobs += [d for d in [json.load(open(f, encoding="utf-8"))] if isinstance(d, dict)]
                except (OSError, ValueError):
                    continue
            return out({"since": a.since, "by_model": gen_rate(jobs, a.since),
                        "note": "🤖 = attempts; 📝 = tries Fix reported in his caption ('รอบ 3'); unknown = 📝 shots "
                                "with no count (not in gens)"})
        if a.cmd == "vofit":
            rows = vofit(a.line, parse_seconds(a.seconds, 0))
            bad = [r for r in rows if r["verdict"] != "ok"]
            return out({"lines": rows, "next": "rewrite the lines whose verdict is not ok (stay inside `fits`), or "
                        "size --seconds from the line" if bad else "every line fits: put them on the board"})
        if a.cmd == "cost":
            if a.job:
                return out(job_cost(load(a.job), a.res))
            model = a.model or DEFAULT_MODEL
            if not (a.seconds or (model == "lite" and a.shots)):
                raise Refused("cost needs a job, --shots N (Lite) or --model omni --seconds 8,6")
            return out(cost(parse_seconds(a.seconds, a.shots, model), a.res, model))
        if a.cmd == "status":
            if a.job:
                j = load(a.job)
                return out({**j, "vision": job_vision(j), "todo": cmd_todo(j)} if j["status"] == "open" else j)
            rows = []
            for f in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
                if f.endswith(".json") and f != "pacing.json":
                    jj = json.load(open(os.path.join(DIR, f), encoding="utf-8"))
                    if jj["status"] == "open":
                        rows.append({**summary(jj), "last": [e["msg"] for e in jj["events"][-3:]]})
                        if uf := unread_file(jj):
                            rows[-1]["unread_file"] = (f"Fix ALREADY sent shot {uf['k']} at {iso(uf['at'])[11:16]}: `clipjob.py ingest "
                                                       f"{jj['job']} {uf['path']} --shot {uf['k']}` now, never ask him for it")
            return out({"open_jobs": rows})
        if a.cmd == "close" and a.after is not None:         # the sleeper spawned by deliver
            time.sleep(max(0.0, a.after))
            j = load(a.job); c = j.get("close") or {}
            if j["status"] != "delivered" or c.get("state") != "pending" or c.get("token") != a.token:
                return out({"job": a.job, "skipped": "closed, reopened or re-delivered since this timer started"})
            res = close_job(j, "auto")
            save(j)
            notify(close_text(j), account_keyboard(j["job"]) if needs_account(j) else None)
            return out(res)
        if a.cmd == "close" or (a.cmd == "decide" and parse_close_text(a.text)):
            jobs = [a.job or parse_close_text(a.text)] if (a.job or a.cmd == "decide") else due_closes(now() + CLOSE_S + CLOSE_GRACE_S)
            done = []
            for job in jobs:
                j = load(job); res = close_job(j, "tap" if a.cmd == "decide" else "manual"); save(j)
                notify(close_text(j) if "closed" in res else f"งาน {job} ปิดไปแล้วค่ะ",
                       account_keyboard(job) if needs_account(j) else None)
                done.append(res)
            q = queue_next(jobs[0]) if len(jobs) == 1 else None
            return out({"closed": done, "next": (f"one short line, no cleanup of your own; then {q}" if q else
                                                 "end the turn: one short line, no cleanup of your own")})
        if a.cmd == "decide" and parse_account_text(a.text):
            job, acc = parse_account_text(a.text)
            j = load(job)
            if not (j.get("account") == acc and j.get("account_told")):       # else the plugin answered this tap already
                account_tap(job, acc, "decide")
            return out({"job": job, "account": acc, "next": "end the turn: no message of your own (Fix got the line)"})
        if a.cmd == "decide" and parse_takeover_text(a.text):
            j = load(parse_takeover_text(a.text)); res = takeover(j)
            if "why" in res:
                notify(res["why"])
                return out({**summary(j), "takeover": False, "why": res["why"], "next": "one short line at most, end the turn"})
            save(j)
            notify(f"รับทราบค่ะ ไอยูกด Flow ต่อเอง · ช็อต {', '.join(map(str, res['todo']))} ≈{res['credits']} เครดิต "
                   f"· เริ่มช็อต {res['todo'][0]}")
            unread = [s["k"] for s in j["shots"] if s["state"] == "submitted"]
            return out({**summary(j), "takeover": True, **res,
                        "next": (f"first clipjob.py ready {j['job']} K --raw <file> for shot {', '.join(map(str, unread))} "
                                 "(Fix's file = his review), then " if unread else "")
                                + f"load skill flow-driver and render shot {res['todo'][0]} (clipjob.py reserve; shot ≥2: "
                                  "clipjob.py startframe). A file Fix still sends for a shot: ingest it before its reserve"})
        if a.cmd == "decide":
            if a.text:
                parsed = parse_decision_text(a.text)
                if not parsed:
                    raise Refused("text is not a review button (✅ ผ่าน / 🔁 gen ใหม่ ช็อต K · job, "
                                  f"{TAKEOVER_BTN} · job, {CLOSE_BTN} · job, 💳 บัญชีหลัก / 🆓 บัญชีฟรี · job)")
                job, k, dec = parsed
            else:
                if not (a.job and a.shot and a.decision):
                    print("decide JOB K approve|regen  (or --text)", file=sys.stderr)
                    return 2
                job, k, dec = a.job, a.shot, a.decision
            j = load(job); stale = decide(j, k, dec); save(j)
            notify(f"รับทราบ ช็อต {k} · {'ผ่าน' if dec == 'approve' else 'gen ใหม่'}", open_keyboard(j))
            if stale and stale["ask"]:
                notify(stale_text(j, stale["shot"]), open_keyboard(j, stale["shot"]))
            nxt = ("next: all shots approved -> post-production" if all(s["state"] == "approved" for s in j["shots"])
                   else ("next: " + ("reserve + regenerate in Flow (only when the PRODUCT was wrong: new words first, `shape` / `product` in "
                                     "shots.json, then `shots`)" if j["production"] == "auto" else f"clipjob.py pack {job} --shot {k}"))
                   if dec == "regen" else "next: wait for the remaining shots")
            return out({**summary(j), "next": nxt, **({"next_shot_chain": stale} if stale else {})})

        j = load(a.job)
        if j.get("stage") == "intake" and a.cmd not in INTAKE_CMDS:
            raise Refused(f"job {a.job} is still at intake: run clipjob.py new {a.job} --mode … after Fix approves the board")
        if a.cmd == "production":
            if a.value == "prompt" and (why := hand_over_problem(j, a.fix)):
                raise Refused(why)
            set_production(j, a.value); save(j)
            return out({**summary(j), **({"next": f"clipjob.py pack {a.job} NOW: it sends Fix the prompt with the copy block, "
                                                  "the reference photos and the character. Never paste the prompt or send "
                                                  "shot<K>.txt as a file"} if a.value == "prompt" else {})})
        if a.cmd == "shots":
            need_open(j)
            return out(cmd_shots(j, a.spec))
        if a.cmd == "model":
            moved = set_model(j, a.value, a.shot, a.seconds); save(j)
            packed = [k for k in moved if shot(j, k)["state"] == "packed"]
            return out({**summary(j), "moved": moved, "cost": job_cost(j),
                        "next": (f"clipjob.py pack {a.job} --shot K for shot(s) {packed}: the prompt Fix holds names "
                                 "the old model" if packed and j["production"] == "prompt" else
                                 "board and pack quote the new cost")})
        if a.cmd == "reshape":
            secs = reshape(j, a.shots, a.seconds); save(j)
            return out({**summary(j), "seconds": secs, "cost": job_cost(j),
                        "next": "rewrite shot<K>.txt for the new plan (delete the extra ones), then pack / reserve; a "
                                "prompt message sent before the reshape now maps to the new shot of the same number"})
        if a.cmd == "reserve":
            try:
                t = reserve(j, a.shot, pacing_get(), chips=a.chips)
            except Pacing as p:
                if not a.wait:
                    print(json.dumps({"pacing": True, "wait_s": p.wait_s}))
                    return 4
                w = min(p.wait_s + 2, WAIT_CAP_S)
                print(f"pacing: sleeping {w}s", file=sys.stderr)
                time.sleep(w)
                j = load(a.job)
                try:
                    t = reserve(j, a.shot, pacing_get(), chips=a.chips)
                except Pacing as p2:             # the cap is shorter than the pacing window: call again
                    print(json.dumps({"pacing": True, "wait_s": p2.wait_s, "next": "run the same reserve --wait again"}))
                    return 4
            over = over_budget_note(j, a.shot, t)
            pacing_set(t); save(j)
            if over:
                try:                                        # no reply_markup: a shot in review may have its ✅/🔁 up
                    tg("sendMessage", {"chat_id": CHAT, "text": over})
                except (Refused, OSError, ValueError, SystemExit):
                    pass
            m360 = shot_model(shot(j, a.shot)) == "omni360"
            return out({"ok": True, "shot": a.shot, "next": (
                "Settings must read Omni 1.2 Flash + 360p and `Generating will use "
                f"{est_credits(shot(j, a.shot))} credits` (three times that = still 720p: switch first); then " if m360 else "")
                + "click Start generation, then clipjob.py submitted"})
        if a.cmd == "submitted":
            submitted(j, a.shot, a.edit_id, a.credits); save(j)
            nxt = [] if real_edit_id(a.edit_id) else [f"once the tile is open: clipjob.py edit-id {a.job} {a.shot} <id>"]
            if shot_model(shot(j, a.shot)) == "omni360":
                nxt.append("save it as 720p, free: open the clip's /edit/<id> page, then `uv run -q --no-project --with "
                           "websocket-client python -I /opt/data/skills/flow-driver/scripts/flow_upscale.py "
                           f"{j['workdir']}/shot{a.shot}_raw.mp4` (flow-driver references/flow-browser-env.md); failed twice = "
                           "save the raw 360p clip, `ready` scales it")
            return out({**summary(j), **({"next": "; ".join(nxt)} if nxt else {})})
        if a.cmd == "edit-id":
            set_edit_id(j, a.shot, a.edit_id); save(j)
            return out(summary(j))
        if a.cmd == "spec":
            need_open(j)
            if a.rescan or "spec" not in j:
                if a.rescan:
                    j.pop("spec", None)
                    cache = os.path.join(j["workdir"], "spec.json")
                    if os.path.exists(cache):
                        os.remove(cache)
                spec_scan(j)
            s = j.get("spec")
            if not s:
                save(j)
                return out({"job": a.job, "spec": None, "next": "nothing to check: the product title names no number + "
                            "unit, or the workdir has no img* order photos"})
            if a.ok:
                import speccheck
                every = speccheck.banned(s["conflicts"])
                toks = sorted({x.upper().replace(" ", "") for x in a.ok})
                bad = [x for x in toks if x not in every]
                if bad:
                    raise Refused(f"--ok {', '.join(bad)}: not a number in conflict (in conflict: {', '.join(every) or 'none'})")
                replies = board_replies(_epoch(s["at"]))
                named = [(ts, txt) for ts, txt in replies or [] if all(re.search(rf"(?<!\d){re.escape(re.match(r'[\d.]+', x).group())}(?!\d)",
                                                                                   txt.translate(speccheck.thainum.THAI_DIGITS)) for x in toks)]
                if replies is not None and not named:
                    raise Refused(f"no reply from Fix naming {', '.join(toks)} since the conflict was found at "
                                  f"{s['at'][11:16]} — a plain ผ่าน is not his pick (keem-herm-loud-800a). Put one "
                                  "button per number in the approval clarify (e.g. 'ใช้ 800A ตาม listing' / 'ใช้ 300A "
                                  "ตามรูป' / 'ไม่พูดตัวเลข'); --ok records the number HE tapped")
                s["ok"] = sorted(set(s.get("ok") or []) | set(toks))
                s["answer"] = named[-1][1] if named else "unverified (state.db unreadable)"
                log(j, f"spec ok {', '.join(s['ok'])}: {s['answer'][:80]}")
            save(j)
            return out({"job": a.job, "spec": s, "banned": spec_banned(j),
                        "next": spec_next(j) or "no banned number left"})
        if a.cmd == "plate":
            need_open(j); need_flow(j)
            p = set_plate(j, a.state, a.why, a.file); save(j)
            return out({"job": a.job, "plate": p, "next": "reserve shot 1 (Video tab, credit line = clipjob.py cost)"})
        if a.cmd in ("note", "wait", "stage"):
            need_open(j)
            if a.cmd == "wait" and (no := turngate.wait_refusal(j, a.text) or footage_wait_refusal(j, a.text)
                                      or picture_wait_refusal(j, a.text) or size_refusal(j, a.text) or chipask.problem(a.text)):
                raise Refused(no)
            if a.cmd == "stage":
                j["stage"] = a.text
            log(j, f"{a.cmd}: {a.text}"); save(j)
            v = job_vision(j)
            warn = vision_warning(v)
            tb = timebox(j)
            q = queue_next(a.job) if a.cmd == "wait" else None
            return out({**summary(j), **({"next": f"this job waits on Fix. Meanwhile {q}"} if q else {}),
                        "events": j["events"][-5:], "vision": v, **({"warning": warn} if warn else {}),
                        **({"timebox": tb} if tb else {})})
        if a.cmd == "mirror":
            m = (j.get("delivery") or {}).get("mirror")
            if j["status"] != "delivered" or not m:
                raise Refused(f"job {a.job} has no Secretary copy to send (not delivered, or delivered before the copy "
                              "was recorded)")
            if not mirror_chat():
                raise Refused(f"{MIRROR_TOKEN_ENV} / {MIRROR_CHAT_ENV} not set in this container")
            if m.get("state") == "ok":
                return out({"job": a.job, "mirror": "already sent"})
            m = send_mirror(a.job)
            if m["state"] not in ("ok", "skipped"):
                if a.auto:                                  # the detached run after deliver: tell Fix, keep 🏁
                    c = load(a.job).get("close") or {}
                    notify(mirror_fail_text(m), close_keyboard(a.job) if c.get("state") == "pending" else None)
                raise Refused(f"Secretary copy failed: {m['sent']}")
            return out({"job": a.job, "mirror": m["sent"]})
        if a.cmd == "reel":
            return out(cmd_reel(j, a.again))
        if a.cmd == "reopen":
            if j["status"] != "delivered":
                raise Refused(f"job {a.job} is {j['status']}; only a delivered job is reopened for a revision")
            j["status"] = "open"; j["revision"] = a.reason; j.pop("close", None)        # a waiting timer is now void
            if j.get("timing"):          # the revision's deliver writes its own; keep the earlier rounds (apothecary-sw2)
                j.setdefault("timing_earlier", []).append(j["timing"])
            log(j, f"reopened for a revision: {a.reason}"); save(j)
            return out({**summary(j), "next": "rebuild, rerun the gates, then the same deliver command with the new final"})
        if a.cmd in ("submit-failed", "trouble"):
            fb = (submit_failed(j, a.shot, a.reason, a.credits_spent) if a.cmd == "submit-failed"
                  else trouble(j, a.step, a.reason))
            asked = None
            if a.cmd == "submit-failed" and shot(j, a.shot)["state"] == "failed" and not turngate.minors_shot(j):      # no 🔁 on that one
                save(j)
                asked = notify(f"❌ ช็อต {a.shot} · {j['product']}\nFlow ล้มหลังเสียเครดิตไปแล้ว: {a.reason[:300]}\n"
                               "gen ใหม่ = เสียเครดิตอีกรอบ · ไม่ทำต่อพิมพ์ \"เลิกทำ\"",
                               review_keyboard(a.job, a.shot, approve=False))
            if fb:
                todo = fallback(j, a.reason); save(j)
                return out({**summary(j), "FALLBACK": True, "pack_shots": todo,
                            **({"asked_fix_regen": asked} if asked is not None else {}),
                            "next": f"stop driving Flow; tell Fix in one line (reason, credits spent, shots left); "
                                    f"flow-driver flow_chrome.py down; clipjob.py pack {a.job}"})
            save(j)
            stop = {"next": turngate.minors_order(j, a.shot)} if a.cmd == "submit-failed" and turngate.minors_shot(j) else {}
            return out({**summary(j), "FALLBACK": False, **({"asked_fix_regen": asked} if asked is not None else {}), **stop})
        if a.cmd == "refused":
            nxt = card_refused(j, a.shot, a.card); save(j)
            return out({**summary(j), "next": nxt})
        if a.cmd == "fallback":
            todo = fallback(j, a.reason); save(j)
            return out({**summary(j), "pack_shots": todo, "next": f"clipjob.py pack {a.job}"})
        if a.cmd == "pack":
            sent = cmd_pack(j, a.shot, a.no_send, a.no_start_frame, a.ref); save(j)
            q = queue_next(j["job"])
            return out({"packed": sent, "next": "wait for Fix's replies; each reply -> clipjob.py ingest" + (f". Meanwhile {q}" if q else "")})
        if a.cmd == "ingest":
            file_owner_check(j, a.file, a.sure)
            if a.shot:
                k = a.shot
            else:
                tag = parse_tag(a.reply_text)
                if not tag:
                    raise Refused("the file is not a reply to a shot prompt — ask Fix which shot it is "
                                  "(never guess), then rerun with --shot K")
                if tag[0] != a.job:
                    raise Refused(f"reply belongs to job {tag[0]}, not {a.job}")
                k = tag[1]
            if not os.path.exists(a.file):
                raise Refused(f"no file {a.file}")
            dst = ingest(j, k, a.file, a.credits, a.tries or parse_tries(a.caption))
            cut, copies = (shot(j, k)["attempts"][-1].get(x) for x in ("ad_cut", "copies_cut"))
            ai_stop(j, "a newer file replaced it", keep_newest=True)
            ai = ai_start(j, k, dst, a.caption) if is_360(dst) else None
            save(j)
            sf = next_start_frame(j, k, dst)
            sent_sf = None
            if sf and (sf["file"] or sf["faceless"]):
                try:
                    kb = takeover_keyboard(j)
                    extra = {"reply_markup": kb} if kb else {}
                    if sf["file"]:
                        tg("sendPhoto", {"chat_id": CHAT, "caption": start_frame_text(j, k + 1, sf), **extra},
                           files={"photo": sf["file"]})
                    else:
                        tg("sendMessage", {"chat_id": CHAT, "text": start_frame_text(j, k + 1, sf), **extra})
                    sent_sf = k + 1
                except (Refused, OSError, ValueError) as e:
                    print(f"start frame for shot {k + 1} not sent: {e}", file=sys.stderr)
            return out({**summary(j), "file": dst,
                        **({"ad_cut": f"{cut[0]:.2f}-{cut[1]:.2f} s of editor ad card removed from the job's copy; use "
                                      "`file`, never the original"} if cut else {}),
                        **({"copies_cut": f"{copies} frames the editor's export showed twice are out of the job's copy "
                                          "(24 fps again); use `file`, never the original"} if copies else {}),
                        **({"ai_upscale": f"running, ~{ai_left(j)} min for the job, Fix was told. `file` is usable now (plain "
                                          "720p) and turns sharper in place. Go on with `next`; when every shot is approved "
                                          f"run `clipjob.py ai-wait {a.job}` in the background (notify_on_complete) and end "
                                          "the turn" + (f". With ai-wait running, {q}" if (q := queue_next(a.job, (a.job,))) else "")}
                           if ai and ai["state"] in ai_upscale.OPEN else {}),
                        "start_frame_sent": sent_sf if sf and sf["file"] else None,
                        **({"start_frame": {kk: sf[kk] for kk in ("from", "faceless", "unchecked")}} if sf else {}),
                        "next": (f"clipjob.py ready {a.job} {k} --raw {dst} — Fix's reply is his review: no vision, no "
                                 "idcheck, the shot is approved at once" + (" unless a face shows in it" if j["mode"] == "hands" else "")
                                 if fix_reviewed(j, k) else
                                 f"vision-check frames, then clipjob.py ready {a.job} {k} --raw {dst} --frame …")})
        if a.cmd == "scan":
            res = cmd_scan(j, a.shot, a.raw); save(j)
            return out(res)
        if a.cmd == "idcheck":
            res = cmd_idcheck(j, a.shot, a.raw); save(j)
            return out(res)
        if a.cmd == "startframe":
            need_flow(j)
            if a.shot < 2:
                raise Refused("shot 1 has no start frame")
            sf = start_frame_for(j, a.shot)
            note_start_frame(j, a.shot, sf); save(j)
            return out({"shot": a.shot, **sf, "next": start_frame_next(j, a.shot, sf)})
        if a.cmd == "ready":
            res = cmd_ready(j, a.shot, a.raw, a.frame, a.no_send, a.resend, a.identity, a.pixel_ok, a.parts_ok); save(j)
            return out(res)
        if a.cmd == "assemble-check":
            assemble_files(j)
            ai_settle(j); save(j)
            print("\n".join(assemble_files(j)))
            if names := todo_names(j):                    # stderr: stdout is the file list and nothing else
                print(f"TODO on this clip: {', '.join(names)}. How: clipjob.py todo {j['job']}", file=sys.stderr)
            return 0
        if a.cmd == "todo":
            return out(cmd_todo(j))
        if a.cmd == "drop-shot":
            res = drop_shot(j, a.shot, a.why); save(j)
            return out(res)
        if a.cmd == "ai-wait":
            ai_wait(j)
            return out({"job": a.job, "ai_upscale": {k: {x: st.get(x) for x in ("state", "took_min", "why") if st.get(x)}
                                                     for k, st in ai_states(j).items()},
                        "next": (f"clipjob.py assemble-check {a.job}, then {post_line(j)}, through to deliver"
                                 if all(s["state"] == "approved" for s in j["shots"]) else f"clipjob.py status {a.job}")})
        if a.cmd == "ai-skip":
            need_open(j)
            j["ai_off"] = True
            hit = ai_stop(j, "Fix is in a hurry")
            log(j, f"AI upscale off for this job (stopped on shots {hit or '-'}): the plain 720p is used"); save(j)
            return out({"job": a.job, "stopped_shots": hit, "next": f"clipjob.py assemble-check {a.job}, then {post_line(j)}"})
        if a.cmd == "deliver":
            d = cmd_deliver(j, a); save(j)
            try:
                pid = spawn_closer(j)
            except OSError as e:                                # the sweep closes it on a later call
                pid = f"timer not started: {e}"
            mirror = None
            if (j["delivery"].get("mirror") or {}).get("state") == "pending":
                try:
                    mirror = spawn_mirror(j)                    # Secretary copy: detached, reports its own failure
                except OSError as e:
                    mirror = f"copy not started: {e} (clipjob.py mirror {j['job']})"
                mirror = mirror if isinstance(mirror, (str, int)) else (mirror or {}).get("state")
            elif j["delivery"].get("mirror"):
                mirror = "off: " + j["delivery"]["mirror"].get("why", "")
            rc, o, e = run(["python3", os.path.join(HERE, "check_delivery.py")])
            return out({"delivered": d, "check_delivery_exit": rc, "check_delivery": (o + e)[-600:],
                        "close": {**j["close"], "timer_pid": pid}, "secretary_copy": mirror,
                        "next": (f"one short line to Fix, then {q}. No cleanup" if (q := queue_next(j["job"])) else
                                 "one short line to Fix, then end the turn. No cleanup")
                                + f": Fix's {CLOSE_BTN} tap or the timer runs clipjob.py close in {CLOSE_S // 60} min"})
        if a.cmd == "remode":
            j = remode(j, a.mode, a.fix); save(j)
            pic = "" if j.get("photo") else f"`clipjob.py photo {a.job} --use <the picture that shows it best>`, "
            who = f"`clipjob.py pick-character {a.job}`, " if a.mode == "presenter" else ""
            rec = "" if a.mode == "product" else f"`clipjob.py pick-recipe {a.job}`, "
            return out({**summary(j), "switched": j["switched"],
                        "next": f"no question to Fix, go on in this turn: {pic}{who}{rec}board.txt anew for {MODE_TH[a.mode]} (templates/storyboard.md; the old board "
                                f"and prompts are in before-{a.mode}/), `clipjob.py board {a.job} --check`, stamp it, send it, then ONE clarify = its "
                                "`approval_question`: that tap is the only approval. A prompt he already has for the old kind is void: say so in one line"})
        if a.cmd == "to-presenter":
            sw = to_presenter(j, a.why, a.unique, a.fix); save(j)
            pic = "" if j.get("photo") else f"`clipjob.py photo {a.job} --use <the picture that shows it best>`, "
            return out({**summary(j), "switched": sw,
                        "next": f"no question to Fix, go on in this turn: {pic}`clipjob.py pick-character {a.job}`, `clipjob.py pick-recipe {a.job}`, "
                                f"board.txt (templates/storyboard.md, 🧑), `clipjob.py board {a.job} --check --recipe <rc-N>`, send it, stamp it, then the ONE "
                                "clarify = `approval_question` (it says why the footage fell through)"})
        if a.cmd == "cancel":
            need_open(j)
            why = cancel_gate(j)
            if why:
                raise Refused(why)
            ai_stop(j, "job cancelled")
            j["status"] = "cancelled"; log(j, f"cancelled: {a.reason}"); save(j)
            notify(f"ยกเลิกงาน {a.job} แล้วค่ะ")
            tw = read_dict(path_of(j["twin"])) if j.get("twin") else {}
            if tw.get("status") == "open":
                return out({**summary(j), "spent_shots": spent_shots(j), "twin": summary(tw),
                            "next": f"its twin {tw['job']} is still open. Fix's words called off both clips: `clipjob.py cancel "
                                    f"{tw['job']} --reason …` too. Otherwise go on with it: "
                                    + (queue_next(j["job"]) or f"`clipjob.py status {tw['job']}`, continue from its last step")})
            return out({**summary(j), "spent_shots": spent_shots(j)})
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
