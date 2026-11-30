"""Telegram long-poll loop: the entire interface of this stack.

No HTTP server, no scheduler — see docs/adr/0002.
"""
from __future__ import annotations

import asyncio
import logging
import os
import random
import re
import secrets
import shutil
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from app import (analytics, backfill, experiment, history, learning, locales, manifest,
                 model_choice, pronunciation, prune, research,
                 render, retention, schedule, script as script_gen,
                 snapshots,
                 telegram, trends, youtube)
from app.render_lock import render_slot
from app import state as st
# Re-exported: the tests and the dashboard reach these through `main`.
from app.state import (BUSY_MODES,  # noqa: F401
                       REVIEW_LIFETIME, auto_pick_due, auto_slots,
                       review_expired)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("shorts-factory")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "/output"))
STATE_PATH = DATA_DIR / "state.json"
WORK_DIR = DATA_DIR / "work"

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = int(os.environ["TELEGRAM_CHAT_ID"])
API = f"https://api.telegram.org/bot{TOKEN}"

RENDER_CB, DISCARD_CB, UPLOAD_CB = "render", "discard", "upload"
# 🌏 under a /trends list: the same Topic in both Locales, one after the other.
PAIR_CB = "pair"
# Prefix of the 💡 buttons under a /trends list: `pick:<suggested_at>:<index>`.
PICK_CB = "pick"
# The ✋ button under an automatic list: `cancel:<suggested_at>`.
CANCEL_CB = "cancel"
# When the bot goes looking for a Topic on its own, and how long the human has
# to pick one before it picks for them, now live per Locale in app/schedule.py:
# the dashboard edits them and `TRENDS_HOURS`/`AUTO_PICK_MINUTES` are only the
# defaults for a container that has never been given a schedule.
# How far back /retention walks looking for a Clip YouTube has a curve for.
# ponytail: one Reports call per Clip tried. Skip Clips whose snapshots show
# too few views to have a curve (observed: 361 yes, 27 no) if this gets slow.
RETENTION_TRIES = 10
# How long a /trends list stays creditable for a Topic typed back.
SUGGESTION_LIFETIME = timedelta(days=2)
# How long to leave mimo alone after every request in flight went silent. Both
# recorded stalls were over inside four minutes: 62s and 51s answers came back
# 3 and 20 minutes after the deadline. Seconds, because asyncio.sleep takes
# seconds and the tests turn it down to nothing.
STALL_COOLDOWN = float(os.environ.get("MIMO_STALL_COOLDOWN_SECONDS", "180"))
# Every Locale keeps its finished Clips in its own folder under /output, so
# nobody has to guess from a filename which channel a file belongs to. Thai
# stays exactly where it has always been.
def output_dir(locale: str | None = None) -> Path:
    return OUTPUT_DIR / locales.get(locale)["subdir"]


# sendMessage refuses anything longer; say() splits on it (app/telegram.py).
TELEGRAM_TEXT_LIMIT = telegram.TEXT_LIMIT
# How many finished Clips keep a live upload button. They are only a path and
# a Script each, but state.json is rewritten on every tick.
MAX_PENDING_UPLOADS = 10
def upload_keyboard(clip_id: str | None) -> dict:
    """The upload button for one specific Clip.

    The Clip id travels in the callback data because this button outlives the
    Topic that made it: two Clips can be rendered back to back — a Locale pair
    does exactly that — and a button that meant "whatever was rendered last"
    would publish the wrong one.
    """
    data = f"{UPLOAD_CB}:{clip_id}" if clip_id else UPLOAD_CB
    return {"inline_keyboard": [[
        {"text": "⬆️ อัปโหลดขึ้น YouTube", "callback_data": data}
    ]]}
REVIEW_KEYBOARD = {
    "inline_keyboard": [
        [
            {"text": "🎬 render", "callback_data": RENDER_CB},
            {"text": "🗑 ทิ้ง", "callback_data": DISCARD_CB},
        ],
    ]
}
HELP = """🎬 shorts-factory

ส่งหัวข้อมาเฉยๆ = เริ่มทำคลิปไทยใหม่
ระหว่างรอรีวิวสคริปต์ พิมพ์บอกได้ว่าอยากแก้ตรงไหน (บอทเขียนใหม่ให้)
🎬 render = ทำคลิปเลย (footage จาก Pexels) · 🗑 ทิ้ง = เริ่มใหม่ · ⬆️ = อัปขึ้น YouTube (ต้องกดเอง)

/stats — คลิปที่อัปแล้วทำได้แค่ไหน
   เรียงตาม % ที่คนดูจนจบ (ไม่ใช่ยอดวิว) เพราะมันคือตัวที่บอกว่า "เขียนดีขึ้นไหม"
   YouTube ประมวลผลช้ากว่าปัจจุบันหลายวัน คลิปที่เพิ่งอัปจะยังไม่มีตัวเลข

/snapshot — เก็บตัวเลขของวันนี้เดี๋ยวนี้เลย
   ปกติบอทเก็บเองวันละครั้งตอน 10 โมง ไม่ต้องสั่ง — คำสั่งนี้ไว้ใช้ตอนอยากได้เดี๋ยวนั้น
   ตัวเลข ณ วันที่ 7 หลังอัปคือตัวที่ใช้ตัดสินผลทดลอง (เก็บทุกวันแต่ใช้วันที่ 7)

หัวข้อที่ต้องรู้ผลแข่ง/ผลประกาศ บอทจะไม่รับ (ไม่ได้ต่อเน็ต เขียนไปก็แต่งตัวเลขเอง)
   อยากให้ทำจริงๆ ใส่ ! นำหน้าหัวข้อ

/en <หัวข้อ> — ทำคลิปภาษาอังกฤษสำหรับคนอเมริกา (ช่องคนละช่องกับไทย)
   สคริปต์ ข้อความบนจอ ซับ และเสียงอ่านเป็นอังกฤษหมด (เสียง en-US-AndrewNeural)
   ไฟล์ลงที่ /volume1/shorts/en แยกจากคลิปไทย
   ตัวหนังสือละตินกว้างกว่าไทยเท่าตัว บรรทัดบนจอเลยสั้นกว่า (24 ตัวอักษร)
   ปุ่มทุกปุ่มและข้อความของบอทยังเป็นไทยเหมือนเดิม

/both <หัวข้อ> — เรื่องเดียวกัน ทำทั้งไทยและอังกฤษ
   ทำไทยก่อน รีวิว/แก้/กด render ตามปกติ พอคลิปไทยเสร็จบอทเขียนอังกฤษต่อเอง
   แล้วให้รีวิวอีกรอบ — **คนละสคริปต์ ไม่ใช่คำแปล** (บรรทัดอังกฤษสั้นกว่า มุก hook คนละแบบ)
   แต่ส่งสคริปต์ไทยที่อนุมัติแล้วเข้าไปเป็นตัวอย่าง ให้เล่ามุมเดียวกัน
   ในลิสต์ /trends ไทย กดปุ่มแถวล่าง 🌏1 🌏2 ... ได้เหมือนกัน
   ลิสต์ /trends en ไม่มีแถว 🌏 — ปุ่มเลขทำคลิปอังกฤษอย่างเดียว
   คลิปไทย render ไม่ผ่าน หรือกด 🗑 ทิ้ง = ยกเลิกอังกฤษด้วย
   อัปขึ้น YouTube ยังกดเอง ปุ่มแยกกันคนละคลิป คนละช่อง

/redo — render คลิปล่าสุดซ้ำ ด้วยสคริปต์เดิมเป๊ะ ไม่ต้องรอเขียนใหม่
   ใช้ตอนแก้เสียงอ่านด้วย /say แล้วอยากได้ไฟล์ใหม่ (เพลงประกอบสุ่มใหม่ด้วย)
   คลิปที่อัป YouTube ไปแล้วไม่ถูกแทนที่ ต้องอัปใหม่เอง

/say <คำที่อ่านผิด> = <คำที่อยากให้อ่าน> — แก้เสียงอ่านคำนั้นถาวร
   ดูคำที่บอทจะอ่านได้จากบรรทัด 🗣 ใต้สคริปต์ ก๊อปคำที่ผิดมาวางได้เลย
   หลังเขียน/แก้สคริปต์ บอทส่ง 🎧 รายการคำที่ควรลองฟัง พร้อม card และคำอ่าน
   รายการคัดจากข้อความ ยังไม่ได้ตรวจเสียงจริง; /say อาจแทนที่คำตอน render
   เช่น /say ทีเอไอ = ไทย  ·  ดูรายการทั้งหมด: /say  ·  ลบ: /say ทีเอไอ =
   ใช้ตอนเสียงอ่านชื่อผิด หรืออ่านคำที่สะกดถูกแล้วแต่ออกเสียงเพี้ยน

/learn — บอทเรียนอะไรจากคลิปตัวเองบ้าง
   คลิปแมส = วิววันที่ 7 ≥2 เท่าของค่ากลางช่อง และคนดูไม่ทิ้งกลางคัน
   หมวดไหนคนดูมาก/น้อย + คลิปแมส → ป้อนเข้าตัวเลือกหัวข้อ /trends และตอนเขียนสคริปต์
   ป้อนแค่มุมเล่า/การวางเรื่อง ไม่ใช่หัวข้อเดิม (กติกาห้ามซ้ำยังอยู่)

/experiment — ผลการทดลองตอนนี้
   ทุกคลิปถูกสุ่มแบบเปิดเรื่อง: เปิดด้วยตัวเลขช็อก หรือเปิดด้วยคำถาม
   1 ใน 3 คลิปเป็นคลิป "ลองของใหม่" ไม่นับเข้าผลทดลอง (กันไม่ให้ระบบวนอยู่กับของเดิม)
   บอทจะยังไม่ฟันธงว่าฝั่งไหนชนะ จนกว่าจะครบ 10 คลิป + 300 views ทั้งสองฝั่ง
   และต่างกันเกิน 5 จุด — ไม่งั้นตอบ "สรุปไม่ได้" ซึ่งเป็นคำตอบที่ถูกต้อง ไม่ใช่ความล้มเหลว

/retention — คนดูหนีตอนไหน
   ส่งกราฟมาให้ พร้อมบอกว่าวินาทีที่คนหนีเยอะสุดคือ card ไหน พูดอะไรอยู่
   ใส่ id ต่อท้ายได้ เช่น /retention abc123 — ไม่ใส่ = ไล่หาคลิปล่าสุดที่มีข้อมูล
   YouTube ทำกราฟนี้ให้เฉพาะคลิปที่มีคนดูมากพอ (วัดแล้ว: 361 views มี, 27 views ไม่มี)

/trends en — ของฝั่งอเมริกา (Google Trends US + ชาร์ต YouTube US) เสนอหัวข้ออังกฤษ
   กดปุ่มเลขจากลิสต์นี้ = ได้คลิปอังกฤษ ไม่ต้องพิมพ์ /en เอง

/trends — ตอนนี้คนไทยค้นอะไร ดูอะไรกันอยู่
   ดึงจาก Google Trends (ประเทศไทย) + ชาร์ตคลิปฮิตของ YouTube ไทย
   ส่งของดิบมาให้ดูด้วย แล้วค่อยเสนอหัวข้อที่ทำได้จริง 5 อัน — ชอบอันไหนกดปุ่มเลขได้เลย
   (พิมพ์หัวข้อเองก็ยังได้เหมือนเดิม ปุ่มเป็นแค่ทางลัด)
   ข่าวสด การเมือง คดี ผลแข่ง และเรื่องของคนจริง ถูกกรองทิ้ง (บอทจะแต่งข้อมูลมั่ว)
   🌱 evergreen = ดูได้อีกนาน · ⚡️ spike = ตายพร้อมกระแส
   บอทสั่ง /trends เองตามเวลาที่ตั้งไว้ — รอบอัตโนมัติจะมีปุ่ม ✋
   ไม่กดอะไรเลยภายในเวลาที่ตั้งไว้ = บอทสุ่มหัวข้อมา 1 อัน เขียนสคริปต์แล้ว
   render ให้เองเลย (อัปขึ้น YouTube ยังต้องกดปุ่มเองเหมือนเดิม)

รอบอัตโนมัติตั้งเองได้ที่ dashboard http://<NAS>:5071/settings แยกไทย/อังกฤษ
   เปิด-ปิดต่อช่อง · ตั้งได้หลายเวลา (0-23) · ตั้งเวลารอคนเลือกต่อช่อง
   แก้แล้วมีผลรอบถัดไปเลย ไม่ต้อง restart · ฝั่งอังกฤษปิดไว้ตั้งแต่ต้น เปิดเองเมื่อพร้อม
   ยิงทีละช่อง ตั้งเวลาชนกันได้ ช่องที่สองจะไปรอบถัดไป

/help — หน้านี้"""


# Work that outlives one poll tick. Writing a Script takes 1-7 minutes and
# rendering takes longer; awaiting either inline froze the whole bot, so
# `/stats` or even `/help` would sit unanswered until it finished.
_running: set[asyncio.Task] = set()


def spawn(coro, label: str) -> asyncio.Task:
    """Run something long off the poll loop, and never lose its exception."""
    task = asyncio.create_task(coro, name=label)
    _running.add(task)

    def done(finished: asyncio.Task) -> None:
        _running.discard(finished)
        if not finished.cancelled() and finished.exception():
            logger.error("%s ล้ม", label, exc_info=finished.exception())

    task.add_done_callback(done)
    return task


# --- state -------------------------------------------------------------------

def load_state() -> dict:
    return st.load()


def save_state(state: dict) -> None:
    st.save(state)


# --- the unattended run ------------------------------------------------------

def take_auto_pick(state: dict, now: datetime | None = None) -> bool:
    """Claim an owed unattended pick, and say whether to act on it. The
    transition lives in `state.claim_auto_pick`; the save stays here."""
    claimed = st.claim_auto_pick(state, now)
    if claimed is None:
        return False
    save_state(state)
    return claimed


# --- telegram ----------------------------------------------------------------
# Thin names over app/telegram.py (vendored from shared/). They stay as
# module-level functions because that is what the rest of this file and the
# tests know; the transport rules themselves live in one place now.

def _bot(client: httpx.AsyncClient) -> telegram.Bot:
    return telegram.Bot(client, TOKEN, CHAT_ID)


chunks = telegram.chunks


async def api(client: httpx.AsyncClient, method: str, **payload):
    return await _bot(client).api(method, **payload)


async def say(client: httpx.AsyncClient, text: str, **extra):
    return await _bot(client).say(text, **extra)


async def send_video(client: httpx.AsyncClient, path: Path, caption: str, **extra) -> dict | None:
    sent = await _bot(client).send_video(path, caption, **extra)
    if sent is not None:
        return sent
    # Bots cannot send over 50 MB, and a long Clip gets there (62 s = 57 MB).
    # Any buttons meant for the video go on this note instead, so the caller
    # still gets a message id to retire them by — an upload button that rode
    # on the refused video would otherwise be gone for good.
    size = path.stat().st_size / 1_000_000 if path.exists() else 0
    return await say(
        client,
        f"ส่งไฟล์เข้า Telegram ไม่ผ่าน ({size:.0f} MB, บอทส่งได้ไม่เกิน 50 MB)"
        " แต่คลิปอยู่บน NAS แล้ว",
        **({"reply_markup": extra["reply_markup"]} if "reply_markup" in extra else {}),
    )


async def send_document(client: httpx.AsyncClient, path: Path, caption: str = "", **extra) -> dict | None:
    return await _bot(client).send_document(path, caption, **extra)


async def toast(client: httpx.AsyncClient, query: dict | None, text: str = "") -> None:
    """Answer a button tap, with a line that flashes over the chat.

    The only sign a tap landed when the work behind it takes a minute: an
    answer without text just stops the spinner, which reads as "nothing".
    """
    if query and query.get("id"):
        await api(client, "answerCallbackQuery", callback_query_id=query["id"],
                  **({"text": text[:200]} if text else {}))


async def close_prompt(client: httpx.AsyncClient, message_id: int | None, note: str) -> None:
    """Retire a message's buttons in place. editMessageText fires no
    notification, so anything the human must see follows as a fresh message."""
    await _bot(client).edit(message_id, note)


# --- presentation ------------------------------------------------------------

def format_script(script: dict, sources: str = "",
                  footer: str = "พิมพ์บอกได้เลยว่าอยากแก้ตรงไหน") -> str:
    parts = [f"📝 {script['title']}", ""]
    for i, card in enumerate(script["cards"], 1):
        label = "hook" if i == 1 else f"card {i}"
        parts.append(f"[{label}] {' / '.join(card['lines'])}")
        parts.append(f"   🔊 {card['narration']}")
        # The voice reads `spoken`, not `narration`; show it when they differ
        # so a mispronounced word can be copied straight into /say.
        if (card.get("spoken") or card["narration"]) != card["narration"]:
            parts.append(f"   🗣 {card['spoken']}")
        if (card.get("code") or "").strip():
            parts.append(f"   ```{card['code'].strip()}```")
    parts += ["", " ".join(script["hashtags"])]
    if sources:
        parts += ["", sources]
    parts += ["", footer]
    return "\n".join(parts)[:4096]


def metadata_text(script: dict) -> str:
    return (
        f"{script['title']}\n\n{script['description']}\n\n{' '.join(script['hashtags'])}\n"
    )


async def send_pronunciation_checks(client: httpx.AsyncClient,
                                    script: dict, locale: str) -> None:
    """Separate from the review message/id; a lost checklist cannot lose a Clip."""
    try:
        await say(client, pronunciation.format_checks(script, locale))
    except Exception:
        logger.exception("ส่งรายการคำที่ควรฟังตรวจไม่สำเร็จ")


def slugify(title: str) -> str:
    """Filename-safe stem. Thai characters are kept; separators are not."""
    cleaned = re.sub(r"[^\w฀-๿ -]", "", title).strip().replace(" ", "-")
    return (cleaned or "clip")[:60]


# --- pipeline ----------------------------------------------------------------

async def deliver(client: httpx.AsyncClient, state: dict, script: dict, clip: Path) -> None:
    """Copy the Clip and its metadata to /output, then send it to Telegram."""
    locale = state.get("locale", locales.DEFAULT)
    out = output_dir(locale)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{datetime.now():%Y%m%d-%H%M}-{slugify(script['title'])}"
    final = out / f"{stem}.mp4"
    shutil.copy2(clip, final)
    (out / f"{stem}.txt").write_text(metadata_text(script), encoding="utf-8")

    srt = clip.parent / "captions.srt"
    final_srt = out / f"{stem}.srt"
    if srt.exists():
        shutil.copy2(srt, final_srt)

    # Publishing is outward-facing and cannot be undone quietly, so it stays
    # behind a button even though everything up to here is automatic.
    # Per Locale: no credentials for this Locale's channel means no button,
    # rather than a button that would publish to the other channel.
    offer_upload = youtube.configured(locale)
    clip_id = state.get("clip_id")
    sent = await send_video(
        client, final, metadata_text(script),
        **({"reply_markup": upload_keyboard(clip_id)} if offer_upload else {}),
    )
    await say(client, f"✅ เสร็จแล้ว เก็บไว้ที่ {final}")
    # The upload button outlives this Topic — the human can send a new one and
    # press upload on an older clip afterwards. Everything the upload needs is
    # snapshotted here for that reason; reading the live `clip_id`/`topic`
    # would stamp the new Topic's Manifest with the old clip's video id.
    # Everything an upload needs, kept per Clip rather than in one "last"
    # slot: a Locale pair renders two Clips minutes apart and both buttons
    # stay live. Trimmed so state.json cannot grow without bound.
    pending = state.setdefault("uploads", {})
    if clip_id and offer_upload:
        pending[clip_id] = {
            "clip": str(final),
            "srt": str(final_srt) if srt.exists() else None,
            "script": script,
            "topic": state.get("topic"),
            "locale": locale,
            "message_id": (sent or {}).get("message_id"),
        }
        for stale in sorted(pending)[:-MAX_PENDING_UPLOADS]:
            pending.pop(stale, None)
    state.update(
        last_clip=str(final),
        last_srt=str(final_srt) if srt.exists() else None,
        last_script=script,
        last_clip_id=state.get("clip_id"),
        last_topic=state.get("topic"),
        # /redo renders this Script again long after a Clip in the other
        # Locale may have taken over the live slots; reading the live one
        # would speak an English script in a Thai voice.
        last_locale=locale,
        upload_message_id=(sent or {}).get("message_id") if offer_upload else None,
    )
    save_state(state)


def trend_origin(state: dict, topic: str) -> dict | None:
    """Whether this Topic came off the last /trends list, and from where.

    Matched loosely on purpose: the human retypes or trims a suggestion rather
    than copying it byte for byte.
    """
    # state.json outlives restarts, so an ancient list would credit a Topic to
    # a trend it has nothing to do with — corrupting the one field that exists
    # to answer whether trend topics did better.
    try:
        age = datetime.now() - datetime.fromisoformat(state.get("suggested_at", ""))
    except (TypeError, ValueError):
        return None
    if age > SUGGESTION_LIFETIME:
        return None

    head = topic.strip()[:16]
    for suggestion in state.get("suggested") or []:
        text = str(suggestion.get("topic", ""))
        if head and (head in text or text[:16] in topic):
            return {
                "from": suggestion.get("from", ""),
                "kind": suggestion.get("kind", ""),
                "category": suggestion.get("category", ""),
                "search": suggestion.get("search", ""),
                # Popped by make_script() before the origin is written to the
                # Manifest; it is the Fact sheet, recorded as `research`.
                "news": suggestion.get("news"),
            }
    return None


# A Topic that hinges on what actually happened: a score, a result, who won.
# Such a Topic is written only from web search results (app/research.py) and
# refused when there are none. Unattended rounds search the same way: the
# auto-pick draws from the trends list, which is full of tournament Topics, and
# refusing them outright threw away rounds a search would have grounded. Before
# research existed the model had no source for any of it and the prompt sent
# it to "ความรู้ทั่วไปที่ตรวจสอบได้" instead. Measured on six volleyball clips
# (2026-08-29..31): every one came back with the same skeleton, two of them
# reached YouTube carrying numbers the model made up. `/trends` already drops
# news and sport before suggesting anything; this is the same rule for Topics
# the human types.
RESULT_TOPIC = re.compile(
    # ชนะ/แพ้ bare also sit inside idioms that say nothing about a result
    # ("ไม่แพ้ตัว MV", "ชนะใจ", "แพ้อาหาร") and turned those Topics away.
    r"(?<!ไม่)(?:ชนะ|แพ้)(?!ใจ|ทาง|ภัย|อาหาร|ยา|ฝุ่น|กุ้ง|นม)|ผลการแข่ง|ผลบอล|สกอร์|ตกรอบ|เข้ารอบ|คว้าแชมป์|ได้แชมป์|"
    r"ประกาศผล|เมื่อคืน|\d\s*[-:]\s*\d|"
    # The same trap in English, for Topics sent with /en. One regex rather
    # than one per Locale: these words do not collide across the two, and a
    # false positive already has an escape hatch in FORCE_PREFIX.
    r"\b(beat|beats|defeated|final score|scoreline|standings|highlights|"
    r"last night|who won|won the|wins the|knocked out)\b",
    re.IGNORECASE,
)
BARE_URL = re.compile(r"https?://\S+\Z", re.IGNORECASE)
FORCE_PREFIX = "!"


STALE_REFUSAL = (
    "หัวข้อนี้มาจากกระแส แต่ค้นข่าว 7 วันล่าสุดไม่เจอว่ามีอะไรใหม่ "
    "เขียนไปก็ได้แค่คลิปปูพื้นของเก่า (คนดูบ่นว่าช่องเอาข้อมูลเก่ามาเล่า)\n\n"
    "เลือกหัวข้ออื่นในลิสต์ หรือพิมพ์หัวข้อเอง\n"
    f"ถ้ายืนยันว่าจะทำ ใส่ {FORCE_PREFIX} นำหน้าหัวข้อ"
)

RESULT_REFUSAL = (
    "หัวข้อนี้ต้องรู้ว่าเกิดอะไรขึ้นจริง แต่บอทไม่รู้ผลแข่ง/ผลประกาศ "
    "(ค้นเว็บไม่เจอแหล่งอ้างอิง) เขียนไปก็ได้แต่ความรู้ทั่วไปโครงเดิม แถมมีสิทธิ์แต่งตัวเลขเอง\n\n"
    "ลองเปลี่ยนเป็นมุมที่อธิบายได้โดยไม่ต้องอ้างผล เช่น "
    "“วอลเลย์บอลไทยเล่นสไตล์ไหน ต่างจากทีมตัวสูงยังไง”\n"
    f"ถ้ายืนยันว่าจะทำ ใส่ {FORCE_PREFIX} นำหน้าหัวข้อ"
)


def result_shaped(topic: str) -> bool:
    return bool(RESULT_TOPIC.search(topic))


async def make_script(client: httpx.AsyncClient, state: dict, topic: str,
                      feedback: str = "", auto: bool = False,
                      locale: str | None = None,
                      sibling: dict | None = None,
                      pair_id: str | None = None) -> bool:
    """False when the Topic was turned away before any Script was attempted."""
    previous = state.get("script") if feedback else None
    needs_facts = False
    # A revision belongs to the Clip already open, and that Clip's Locale is
    # not up for renegotiation halfway through.
    locale = state.get("locale", locales.DEFAULT) if previous is not None else (
        locale or locales.DEFAULT)
    # Checked here rather than in on_text so the trend buttons and the
    # automatic pick go through the same door, and before anything is claimed:
    # a Topic that is turned away leaves the state exactly as it was. Only a
    # fresh Topic is judged — a revision is about a Script that already exists.
    origin = None
    news = None
    fresh = False
    if previous is None:
        if BARE_URL.fullmatch(topic.strip()):
            await say(client, (
                "บอทเห็นแค่ลิงก์ ไม่เห็นหัวข้อหรือข้อความใน link preview ของ Telegram\n\n"
                "พิมพ์หัวข้อหรือพาดหัวที่อยากทำเป็นคลิปมาด้วย แล้วค่อยแปะลิงก์อ้างอิงต่อท้ายได้"
            ))
            return False
        forced = topic.startswith(FORCE_PREFIX)
        if forced:
            topic = topic[len(FORCE_PREFIX):].strip()
        elif result_shaped(topic) and not research.configured():
            await say(client, RESULT_REFUSAL)
            return False
        needs_facts = not forced and result_shaped(topic)
        origin = trend_origin(state, topic)
        news = origin.pop("news", None) if origin else None
        # A trend Topic is about what just happened, so it is written from this
        # week's news or not at all (2026-11-23: viewers said the channel
        # retells old news). No key = the old behaviour; `!` opts out.
        fresh = bool(origin) and not forced and research.configured()
    # Every way a Topic can start routes through here, and any of them means a

    # pending automatic pick is no longer wanted.
    state.pop("auto_pick", None)
    # A revision belongs to the Manifest already open for this Topic; only a
    # fresh Topic starts a new one.
    if previous is None:
        state["locale"] = locale
        state["clip_id"] = manifest.start(topic, locale)
        # Both halves of a pair point at the Thai half's id, so "the same Topic
        # in two languages" is answerable later without matching on text.
        pair = state.get("pair")
        if pair is not None and not pair.get("pair_id"):
            pair["pair_id"] = state["clip_id"]
        pair_id = pair_id or (pair or {}).get("pair_id")
        if pair_id:
            manifest.update(state["clip_id"], pair_id=pair_id)
        # Assigned before the Script exists and never re-rolled: a Script
        # rewritten on feedback keeps the Variant it was born with, or the
        # human's taste would quietly pick the winner (docs/adr/0004).
        assignment = experiment.assign(locale=locale)
        manifest.update(state["clip_id"], **assignment)
        state["style"] = assignment["style"]
        if origin:
            manifest.update(state["clip_id"], trend=origin)
    # Retire the buttons on the script being replaced. Two live keyboards would
    # let the human approve the message they are looking at and get a different
    # script rendered, since state.message_id only tracks the newest one.
    await close_prompt(client, state.get("message_id"), f"📝 {previous['title']} — กำลังแก้ตามที่บอก" if previous else "")
    state["message_id"] = None

    # Claimed before the first await: the poll loop keeps running now, so a
    # second Topic could otherwise arrive mid-generation and overwrite this
    # one's clip_id and Variant.
    state["mode"] = "writing"
    save_state(state)
    await say(client, "🤔 กำลังเขียนสคริปต์... (ระหว่างนี้ใช้คำสั่งอื่นได้)")

    # A revision keeps the Fact sheet its Script was written from: searching
    # again could hand the model different numbers mid-edit.
    if previous is None:
        if fresh:
            found = news or await research.recent(
                [origin.get("search", ""), origin.get("from", ""), topic], locale)
        else:
            found = await research.research(topic, locale)
        state["research"] = found
        if found:
            manifest.update(state.get("clip_id"), research=found)
        elif fresh or needs_facts:
            manifest.update(state.get("clip_id"),
                            outcome="no_recent_news" if fresh else "no_sources")
            st.to_idle(state)
            state.pop("pair", None)
            save_state(state)
            await say(client, STALE_REFUSAL if fresh else RESULT_REFUSAL)
            return False
        # Kept for revisions: a rewrite of a trend Script stays about the news.
        state["fresh"] = (origin.get("from") or topic) if fresh else None
    facts = research.fact_sheet(state.get("research"))

    async def write() -> dict:
        """One Script, asked for again once if mimo went quiet on everyone.

        A stall is a window, not a property of the request. Both episodes on
        record — 2026-09-07 17:04 and 2026-09-08 08:02 — had the primary and
        every hedge alongside it still silent at the 600s deadline, and the
        same Topic answered in 62s and 51s a few minutes later. No hedge inside
        the budget has ever rescued one. Sitting out the window and asking
        again has, both times. Once only: past that it is not a window.
        """
        for final in (False, True):
            try:
                return await script_gen.generate(
                    topic,
                    previous=previous,
                    feedback=feedback,
                    # Both lists are read per channel: what a Thai audience
                    # watched says nothing about a US one, and each Locale
                    # reaches ADR 0004's Gate on its own count (docs/adr/0008).
                    avoid=history.recent_titles(locale=locale),
                    winners=learning.winning_lines(locale),
                    style=state.get("style", ""),
                    locale=locale,
                    sibling=sibling,
                    # Only when there is one, so a Script written without
                    # research calls generate() exactly as it always did.
                    **({"facts": facts} if facts else {}),
                    **({"fresh": state["fresh"]} if state.get("fresh") else {}),
                )
            except script_gen.ScriptStalled:
                if final:
                    raise
                logger.warning("mimo stalled, retrying in %.0fs", STALL_COOLDOWN)
                await say(client, f"😵 mimo เงียบทั้งยวง — พัก {STALL_COOLDOWN / 60:.0f} นาที "
                                  "แล้วบอทจะลองเขียนใหม่ให้เอง ไม่ต้องพิมพ์ซ้ำ")
                await asyncio.sleep(STALL_COOLDOWN)
        raise AssertionError("unreachable")

    try:
        script = await write()
    except Exception as exc:
        logger.exception("generate failed")
        if previous is not None:
            # A blip during a revision must not throw away the script being
            # worked on; re-post it so its buttons come back.
            sent = await say(client, format_script(previous), reply_markup=REVIEW_KEYBOARD)
            st.to_review(state, script=previous,
                         message_id=(sent or {}).get("message_id"))
        else:
            # A Topic that never produced a Script is not a Clip. Recorded so
            # the Gate cannot be reached on failures, and so a clause that
            # makes the model return junk shows up as its own number.
            manifest.update(state.get("clip_id"), outcome="generate_failed",
                            error=str(exc)[:500])
            st.to_idle(state)
            state.pop("pair", None)
        save_state(state)
        if previous is not None:
            await send_pronunciation_checks(client, previous, locale)
        await say(client, f"เขียนสคริปต์ไม่สำเร็จ: {exc}")
        return True

    pronunciation.normalize(script)
    manifest.add_script(state.get("clip_id"), script)
    # An unattended Script gets no review keyboard and no tracked message id:
    # nobody is going to press anything, and do_render() would overwrite the
    # message with "กำลัง render", erasing the only copy of what it rendered.
    sent = await say(client, format_script(script, research.sources_line(state.get("research"))),
                     **({} if auto else {"reply_markup": REVIEW_KEYBOARD}))
    st.to_review(
        state, topic=topic, script=script,
        message_id=None if auto else (sent or {}).get("message_id"),
    )
    if auto:
        # The poll loop can run while the checklist is being delivered. An
        # unattended Clip has no review buttons; keep it busy so a typed
        # revision or /redo cannot take its state before do_render starts.
        state["mode"] = "rendering"
    save_state(state)
    await send_pronunciation_checks(client, script, locale)
    if auto:
        # Inside the success path on purpose: a generate failure returns above
        # with no Script in state, and rendering that is a KeyError.
        await do_render(client, state)
    return True


async def do_render(client: httpx.AsyncClient, state: dict) -> None:
    script = state["script"]
    # The Script stays on screen with only its buttons gone: once the clip is
    # out, the 🗣 lines are what the human copies into /say to fix a word.
    await close_prompt(client, state.get("message_id"), format_script(
        script, research.sources_line(state.get("research")),
        footer="🎬 กำลัง render — เสียงเพี้ยนคำไหน /say <ผิด> = <ถูก> แล้ว /redo"))
    state.update(mode="rendering", message_id=None)
    save_state(state)

    # Unique even within a second: the `finally` below deletes it, and a
    # second render sharing the name loses its files mid-encode.
    workdir = WORK_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
    delivered = False
    try:
        async with render_slot():
            clip, details = await render.build(
                script, workdir, locale=state.get("locale", locales.DEFAULT))
        manifest.update(state.get("clip_id"), outcome="rendered", render=details)
        await deliver(client, state, script, clip)
        delivered = True
    except Exception as exc:
        logger.exception("render failed")
        manifest.update(state.get("clip_id"), outcome="render_failed", error=str(exc)[:500])
        await say(client, f"render ล้มเหลว: {exc}")
        # The other half of a pair is not written for a Clip that never
        # existed: a failure here is usually the topic or the model, and it
        # would fail the same way again in the other language.
        if state.pop("pair", None):
            await say(client, "ยกเลิกภาษาอังกฤษของหัวข้อนี้ด้วย (คลิปแรกยัง render ไม่ผ่าน)")
    finally:
        # Intermediate PNG/audio dwarf the mp4; never leave them behind.
        shutil.rmtree(workdir, ignore_errors=True)
        st.to_idle(state)
        save_state(state)
    # Outside the finally: the second half starts from an idle bot, exactly as
    # a Topic typed by hand would, and only once the first Clip is really out.
    if delivered and state.get("pair"):
        spawn(continue_pair(client, state), "continue_pair")


async def retire_buttons(client: httpx.AsyncClient, message_id: int | None) -> None:
    """Drop a message's keyboard.

    `editMessageText` cannot touch a video message — that carries a caption,
    not text — so removing the markup is the one edit that works on both.
    """
    if message_id:
        await api(
            client, "editMessageReplyMarkup",
            chat_id=CHAT_ID, message_id=message_id, reply_markup={"inline_keyboard": []},
        )


async def drop_review(client: httpx.AsyncClient, stale: dict) -> None:
    """A Script nobody answered. Let go of, out loud.

    Said out loud and not merely forgotten because the bot is about to look
    busy on its own: the freed slot means the next tick may fire an owed
    trends round, and a list arriving unexplained reads as the bot going off
    on its own.
    """
    manifest.update(stale.get("clip_id"), outcome="abandoned")
    await close_prompt(client, stale.get("message_id"), "⌛️ สคริปต์นี้ค้างรีวิวนานเกินไป")
    hours = REVIEW_LIFETIME.total_seconds() / 3600
    note = (f"⌛️ ปล่อยสคริปต์ที่ค้างรีวิวเกิน {hours:.0f} ชั่วโมงแล้ว "
            "(ค้างอยู่ = รอบ /trends อัตโนมัติไม่ยิงเลย)\n"
            "ส่งหัวข้อใหม่มาได้ หรือรอรอบอัตโนมัติรอบถัดไป")
    if stale.get("pair"):
        note += "\n(ยกเลิกภาษาอังกฤษของหัวข้อนี้ด้วย)"
    await say(client, note)


def reap_orphan(state: dict) -> dict | None:
    """A busy mode with no job left running behind it: free the bot.

    Every job that claims "writing"/"rendering" runs in a spawn()ed task, so a
    busy mode while `_running` is empty means a job died without handing the
    bot back. 2026-11-22 12:04: the Script was written, posting it hit
    ConnectTimeout, and every Topic for 27 hours got "busy" while the
    automatic rounds -- which wait for idle -- never fired. Any live task
    counts, so this can only ever be late, never early.
    """
    mode = state.get("mode")
    if mode not in BUSY_MODES or any(not task.done() for task in _running):
        return None
    stale = {"mode": mode, "clip_id": state.get("clip_id"), "pair": state.pop("pair", None)}
    record = manifest.load(stale["clip_id"]) if stale["clip_id"] else None
    if record and record.get("outcome") == "drafting":
        manifest.update(stale["clip_id"],
                        outcome="generate_failed" if mode == "writing" else "render_failed",
                        error="งานล้มกลางทางโดยไม่คืนสถานะบอท (orphaned)")
    st.to_idle(state)
    return stale


async def drop_orphan(client: httpx.AsyncClient, stale: dict) -> None:
    job = "เขียนสคริปต์" if stale.get("mode") == "writing" else "render"
    note = (f"⚠️ งาน{job}ล้มกลางทาง (ดู log) บอทเลยค้างสถานะไม่ว่าง — ปลดให้แล้ว\n"
            "ส่งหัวข้อใหม่มาได้เลย")
    if stale.get("pair"):
        note += "\n(ยกเลิกภาษาอังกฤษของหัวข้อนี้ด้วย)"
    await say(client, note)


# --- uploads -------------------------------------------------------------------

def _to_upload(state: dict, clip_id: str | None) -> dict | None:
    """The Clip a pressed upload button belongs to.

    Buttons sent before Clip ids travelled in the callback data carry no id at
    all; those still mean "the last thing rendered", which is what they meant
    when they were sent.
    """
    pending = state.get("uploads") or {}
    if clip_id:
        return pending.get(clip_id)
    if not state.get("last_script"):
        return None
    return {
        "clip": state.get("last_clip"),
        "srt": state.get("last_srt"),
        "script": state.get("last_script"),
        "topic": state.get("last_topic"),
        # Snapshotted at deliver(): the live slots may belong to a Clip in the
        # other Locale by now, and this upload is outward-facing and final.
        "locale": state.get("last_locale", locales.DEFAULT),
        "message_id": state.get("upload_message_id"),
    }


async def do_upload(client: httpx.AsyncClient, state: dict,
                    clip_id: str | None = None) -> None:
    entry = _to_upload(state, clip_id)
    clip = Path((entry or {}).get("clip") or "")
    script = (entry or {}).get("script")
    locale = (entry or {}).get("locale", locales.DEFAULT)
    if not script or not clip.is_file():
        await say(client, "ไม่เจอคลิปที่จะอัปแล้ว (บอทน่าจะรีสตาร์ทไป) ลอง render ใหม่")
        return

    await retire_buttons(client, entry.get("message_id"))
    entry["message_id"] = None
    if clip_id is None:
        state["upload_message_id"] = None
    save_state(state)
    await say(client, "⬆️ กำลังอัปโหลด...")

    try:
        video_id, privacy = await youtube.upload(clip, script, locale)
    except Exception as exc:
        logger.exception("upload failed")
        await say(client, f"อัปโหลดไม่สำเร็จ: {exc}")
        return

    # Off by default: the Shorts feed and the channel grid ignore custom
    # thumbnails and show a frame YouTube picks itself, so setting one only
    # reaches search and suggestions. Kept behind a flag rather than deleted.
    thumbnail_note = ""
    if os.environ.get("YOUTUBE_SET_THUMBNAIL", "").lower() in ("1", "true", "yes"):
        try:
            cover = render.first_frame(clip, clip.with_suffix(".jpg"))
            await youtube.set_thumbnail(video_id, cover, locale)
            thumbnail_note = "\nปก: เฟรมแรกของคลิป"
        except Exception as exc:
            logger.exception("thumbnail failed")
            thumbnail_note = f"\n⚠️ ตั้งปกไม่ได้: {exc} (คลิปขึ้นแล้ว ตั้งเองใน Studio ได้)"

    captions_note = ""
    srt = Path(entry.get("srt") or "")
    if srt.is_file():
        try:
            await youtube.add_captions(video_id, srt, locale)
            captions_note = "\nซับ: ใส่แล้ว"
        except Exception as exc:
            logger.exception("captions failed")
            captions_note = f"\n⚠️ ใส่ซับไม่ได้: {exc}"

    history.record(video_id, script, entry.get("topic") or "", locale)
    manifest.update(
        clip_id or state.get("last_clip_id"),
        published=True,
        video_id=video_id,
        privacy=privacy,
        published_at=datetime.now().isoformat(timespec="seconds"),
    )
    save_state(state)

    url = f"https://youtu.be/{video_id}"
    note = (
        f"⬆️ ขึ้นช่องแล้ว: {url}\n"
        f"สถานะ: {privacy}{thumbnail_note}{captions_note}\n\n"
        # The Shorts feed ignores custom thumbnails and picks its own frame, and
        # there is no API for that cover — only the mobile app can set it, where
        # the first option is the opening frame.
        "ปกในฟีด Shorts ตั้งผ่าน API ไม่ได้ — เปิดในแอป YouTube → Edit → Cover → เลือกอันแรก"
    )
    if privacy != (youtube._env("PRIVACY", locale) or "public"):
        # Google forces uploads from an unaudited project to private.
        note += "\n⚠️ YouTube เปลี่ยนสถานะเอง — โปรเจกต์ยังไม่ผ่าน API audit"
    await say(client, note)
    (state.get("uploads") or {}).pop(clip_id, None)
    # The "last rendered" slots feed /redo as well as an id-less button, so
    # they are only cleared when it was that Clip that just went out.
    if clip_id in (None, state.get("last_clip_id")):
        state.update(
            last_clip=None, last_srt=None, last_script=None,
            last_clip_id=None, last_topic=None,
        )
    save_state(state)


async def send_photo(client: httpx.AsyncClient, path: Path, caption: str) -> None:
    with path.open("rb") as handle:
        reply = await client.post(
            f"{API}/sendPhoto",
            data={"chat_id": CHAT_ID, "caption": caption[:1024]},
            files={"photo": (path.name, handle, "image/png")},
            timeout=120,
        )
    if not reply.json().get("ok"):
        logger.error("sendPhoto: %s", reply.text[:400])
        await say(client, caption)


# --- dispatch ----------------------------------------------------------------

async def on_stats(client: httpx.AsyncClient) -> None:
    """One report per channel this bot can read.

    A Locale whose channel has no credentials is skipped rather than reported
    empty: its Clips were uploaded by hand and this bot cannot see them. With
    only the Thai channel configured that is exactly the report it always was.
    """
    await say(client, "📊 กำลังดึงสถิติ...")
    asked = 0
    for locale in locales.codes():
        if not youtube.configured(locale):
            continue
        asked += 1
        label = locales.get(locale)["label"]
        try:
            rows = await analytics.performance(locale)
            as_of = await analytics.latest_data_date(locale) if not rows else None
            report = analytics.format_report(rows, as_of, locale)
            await say(client, f"[{label}]\n{report}" if asked > 1 else report)
        except Exception as exc:
            logger.exception("stats failed (%s)", locale)
            await say(client, f"ดึงสถิติของช่อง{label}ไม่ได้: {exc}")
    if not asked:
        await say(client, "ยังไม่ได้ตั้งค่าช่อง YouTube เลยสักช่อง")


async def take_snapshots(client: httpx.AsyncClient, state: dict, announce: bool = False) -> None:
    """Record today's numbers. Never fatal — the bot's job is making clips."""
    try:
        written = await snapshots.run()
        logger.info("snapshot %d คลิป", written)
        if announce:
            await say(client, f"📸 บันทึกตัวเลขของ {written} คลิปแล้ว")
    except Exception as exc:
        logger.exception("snapshot failed")
        if announce:
            await say(client, f"เก็บ snapshot ไม่ได้: {exc}")
    finally:
        # Stamped even on failure. `due()` is checked on every poll tick, so a
        # dead refresh token (ADR 0001) would otherwise mean a token request
        # every 30 seconds until someone noticed. Losing a day costs nothing:
        # day7() takes the first reading at age 7 or later.
        state["last_snapshot"] = datetime.now().date().isoformat()
        save_state(state)


def format_topics(topics: list[dict]) -> str:
    lines = ["💡 หัวข้อที่น่าทำ (กดเลขข้างล่าง หรือพิมพ์หัวข้อเองก็ได้)", ""]
    for i, topic in enumerate(topics, 1):
        tag = "🌱 evergreen" if topic.get("kind") == "evergreen" else "⚡️ spike"
        lines.append(f"{i}. {topic['topic']}")
        lines.append(
            f"    {tag} · {topic.get('category', '?')} · มาจาก: {topic.get('from', '?')[:40]}"
        )
        if topic.get("why"):
            lines.append(f"    {topic['why'][:90]}")
        news = ((topic.get("news") or {}).get("results") or [{}])[0]
        if news.get("title"):
            lines.append(f"    📰 {news.get('published', '')[5:16]} {news['title'][:70]}")
    return "\n".join(lines)


async def on_trends(client: httpx.AsyncClient, state: dict, auto: bool = False,
                    locale: str = locales.DEFAULT) -> None:
    """What the Locale's country is searching for and watching, as Topics.

    The raw list is sent too: a suggestion that drifted from its source is only
    catchable against the thing it came from.

    Marked as running for the length of it. Two rounds overlapping would leave
    one `suggested` list in state and buttons from the other still on screen,
    which is a 💡 button that writes about something the human never saw —
    reachable since two Locales can be scheduled for the same hour.
    """
    if state.get("trends_running"):
        await say(client, "📈 กำลังดู trend รอบก่อนอยู่ รอให้จบก่อนนะ")
        return
    state["trends_running"] = True
    save_state(state)
    try:
        await _trends_round(client, state, auto, locale)
    finally:
        state.pop("trends_running", None)
        save_state(state)


# The picker is asked for more than are shown: a trend with no news this week
# is dropped before the list goes out (2026-11-23 dry run: 3 of 5 had none —
# a new MV or an iQIYI episode is trending on YouTube but nobody writes it up).
SHOWN_TOPICS = 5


async def with_news(topics: list[dict], locale: str) -> list[dict]:
    """The suggestions that have news from the last seven days, each carrying it.

    Checked here, once per suggestion, so no button on the list leads to a
    refusal, and the result rides along in `suggested` so make_script() does
    not search again. One query each (Tavily is 1000 searches a month): the
    picker's short search term, or the raw trend. Without a key, unchanged.
    """
    if not research.configured():
        return topics[:SHOWN_TOPICS]
    found = await asyncio.gather(*(
        research.recent([t.get("search") or t.get("from") or t.get("topic", "")], locale)
        for t in topics))
    kept = []
    for topic, news in zip(topics, found):
        if news:
            kept.append({**topic, "news": news})
    logger.info("trends: %d/%d หัวข้อค้นเจอข่าว 7 วันล่าสุด", len(kept), len(topics))
    return kept[:SHOWN_TOPICS]


async def _trends_round(client: httpx.AsyncClient, state: dict, auto: bool,
                        locale: str) -> None:
    await say(client, "📈 กำลังดู trend...")
    rows = await trends.collect(locale)
    await say(client, trends.format_raw(rows))
    if not rows:
        return
    try:
        topics = await script_gen.suggest_topics(rows, locale,
                                                 covered=manifest.covered(locale),
                                                 learned=learning.picker_note(locale))
    except Exception as exc:
        logger.exception("suggest_topics failed")
        await say(client, f"แปลง trend เป็นหัวข้อไม่สำเร็จ: {exc}")
        return
    topics = await with_news(topics, locale)
    if not topics:
        await say(client, "📭 รอบนี้ไม่มีกระแสไหนค้นเจอข่าว 7 วันล่าสุด — ข้ามรอบนี้ "
                          "(พิมพ์หัวข้อเองได้ตามปกติ)")
        return

    # Remembered so a Topic typed back gets its origin recorded — the point of
    # the whole exercise is answering "did trend topics do better?" later.
    state["suggested"] = topics
    # A Topic picked off this list is written for the audience the list came
    # from; without this, an 💡 button on a US list would write in Thai.
    state["suggested_locale"] = locale
    state["suggested_at"] = datetime.now().isoformat(timespec="seconds")
    keyboard = topics_keyboard(topics, state["suggested_at"], locale)
    if auto:
        # Per Locale, from the dashboard's schedule: a channel nobody watches
        # closely can be given longer to be rescued than one that is.
        wait = schedule.settings()[locale]["auto_pick_minutes"]
        deadline = datetime.now() + timedelta(minutes=wait)
        state["auto_pick"] = {"deadline": deadline.isoformat(timespec="seconds")}
        keyboard["inline_keyboard"].append([{
            "text": f"✋ ไม่ต้องทำรอบนี้ (ไม่กด = สุ่มทำเองใน {wait} นาที)",
            "callback_data": f"{CANCEL_CB}:{state['suggested_at']}",
        }])
    save_state(state)
    sent = await say(client, format_topics(topics), reply_markup=keyboard)
    if auto:
        state["trends_message_id"] = (sent or {}).get("message_id")
        save_state(state)


async def auto_pick(client: httpx.AsyncClient, state: dict) -> None:
    """Nobody chose and nobody said no: take one at random and make the clip.

    The Topic goes in verbatim so trend_origin() still credits the list it came
    from — an unattended clip is the same kind of record as a chosen one.
    """
    topics = [str(t.get("topic", "")).strip() for t in state.get("suggested") or []]
    topics = [t for t in topics if t]
    if not topics:
        return
    # In random order, and on to the next when one is turned away: a trend
    # Topic with no news this week is refused, and one refusal must not cost
    # the whole unattended round.
    random.shuffle(topics)
    await retire_buttons(client, state.pop("trends_message_id", None))
    for index, topic in enumerate(topics):
        if index and state.get("mode", "idle") != "idle":
            return  # the human started something while this one was refused
        lead = "🎲 ไม่มีใครเลือก สุ่มได้" if index == 0 else "🎲 ลองหัวข้อถัดไป"
        await say(client, f"{lead}: {topic}\nเขียนสคริปต์แล้ว render ให้เลย")
        if await make_script(client, state, topic, auto=True,
                             locale=state.get("suggested_locale", locales.DEFAULT)) is not False:
            return
    await say(client, "🎲 ทุกหัวข้อในรอบนี้ค้นข่าวล่าสุดไม่เจอ ข้ามรอบนี้ไป")


def topics_keyboard(topics: list[dict], stamp: str,
                    locale: str = locales.DEFAULT) -> dict:
    """One button per suggestion, each carrying the list it belongs to.

    The numbers make one Clip in the Locale the list was read for. The 🌏 row
    makes the same Topic in both Locales, and only appears on a Thai list: a
    pair is always written Thai first, so offering it under `/trends en` would
    answer a US search spike with a Thai Clip nobody asked for. Deliberately
    not the default either — a Thai spike is often about something a US
    audience has no reason to care about, and a pair costs two Scripts and two
    renders.
    """
    rows = [[{"text": str(i), "callback_data": f"{PICK_CB}:{stamp}:{i - 1}"}
             for i in range(1, len(topics) + 1)]]
    if locale == locales.DEFAULT:
        rows.append([{"text": f"🌏{i}", "callback_data": f"{PAIR_CB}:{stamp}:{i - 1}"}
                     for i in range(1, len(topics) + 1)])
    return {"inline_keyboard": rows}


def picked(state: dict, data: str) -> str | None:
    """The Topic behind a 💡 button, or None if its list is no longer the live one.

    The index alone means nothing: run /trends twice and button 3 on the older
    message points into the newer list, so the bot would start writing a Topic
    nobody chose. The list's timestamp travels in the callback data and a tap
    on a superseded message is refused instead.
    """
    prefix, _, rest = data.partition(":")
    stamp, _, index = rest.rpartition(":")
    if not stamp or stamp != state.get("suggested_at"):
        return None
    # Same expiry the recorder uses: past it, trend_origin() refuses to credit
    # the Topic, so accepting the tap would write a Clip with no trend field —
    # losing the one number /trends exists to produce.
    if datetime.now() - datetime.fromisoformat(stamp) > SUGGESTION_LIFETIME:
        return None
    try:
        return str((state.get("suggested") or [])[int(index)]["topic"])
    except (ValueError, IndexError, KeyError, TypeError):
        return None


async def on_retention(client: httpx.AsyncClient, video_id: str = "") -> None:
    """The retention curve of one Clip, read against its own Cards.

    Without an id it walks back from the newest published Clip until one has a
    curve: YouTube only builds them once a Clip has been watched enough, so the
    newest is usually not the one with data.
    """
    published = [r for r in manifest.load_all() if r.get("video_id")]
    published.sort(key=lambda r: r.get("published_at") or "", reverse=True)
    if video_id:
        published = [r for r in published if r["video_id"] == video_id]
    if not published:
        await say(client, "ไม่เจอคลิปที่อัปแล้วในบันทึก")
        return

    await say(client, "📉 กำลังดึงเส้น retention...")
    last_error = "ยังไม่มีคลิปไหนมีเส้น retention"
    # One session for the whole walk: refreshing the access token once per
    # Clip is three requests where one will do.
    async with httpx.AsyncClient(timeout=60) as session:
        for record in published[:RETENTION_TRIES]:
            details = record.get("render") or {}
            cards = details.get("cards") or []
            duration = details.get("seconds") or 0
            if not duration:
                continue
            try:
                rows = await retention.fetch(
                    record["video_id"], session,
                    record.get("locale", locales.DEFAULT),
                )
            except retention.NoCurve as exc:
                last_error = str(exc)
                continue
            except Exception as exc:
                logger.exception("retention failed")
                await say(client, f"ดึงเส้น retention ไม่ได้: {exc}")
                return

            title = record.get("title") or (record.get("scripts") or [{}])[-1].get(
                "script", {}
            ).get("title", record["video_id"])
            png = DATA_DIR / f"retention-{record['video_id']}.png"
            retention.chart(rows, duration, cards, png, title)
            await send_photo(
                client, png,
                f"📉 {title}\n{retention.summary(rows, duration, cards)}",
            )
            return

    await say(client, last_error)


async def on_say(client: httpx.AsyncClient, arg: str) -> None:
    """/say <คำที่อ่านผิด> = <คำที่อยากให้อ่าน>: fix a word's pronunciation.

    Keys are Thai because that is what reaches the voice — the Latin spelling
    on screen never does. An empty right-hand side deletes the entry.
    """
    if arg and "=" in arg:
        wrong, right = (part.strip() for part in arg.split("=", 1))
        if not wrong:
            await say(client, "ต้องบอกคำที่อ่านผิดด้วย เช่น /say ทีเอไอ = ไทย")
            return
        render.say_set(wrong, right)
        await say(client, f"โอเค อ่าน “{wrong}” ว่า “{right}”" if right
                  else f"ลบ “{wrong}” ออกแล้ว")
        return

    entries = render.say_as()
    if not entries:
        await say(client, "ยังไม่มีคำที่ตั้งไว้\nเพิ่มด้วย /say ทีเอไอ = ไทย (ลบ: /say ทีเอไอ =)")
        return
    listing = "\n".join(f"• {k} → {v}" for k, v in entries.items())
    await say(client, f"🗣 คำที่ตั้งให้อ่านแบบนี้:\n{listing}\n\nลบ: /say <คำ> =")


async def on_redo(client: httpx.AsyncClient, state: dict) -> None:
    """/redo: render the last Script again, without going back to the model.

    A pronunciation entry from /say, or a different music track, only changes
    what synthesis does with words that are already written. Rewriting them
    costs minutes of model time and comes back a different Script, which is the
    one thing the human did not ask for.
    """
    if state.get("mode", "idle") != "idle":
        await say(client, "⏳ กำลังทำงานอยู่ รอให้เสร็จก่อนนะ")
        return
    script = state.get("last_script")
    if not script:
        await say(client, "ยังไม่มีคลิปล่าสุดให้ render ซ้ำ ส่งหัวข้อมาก่อนนะ")
        return
    # The Clip is re-opened where it left off, so the re-render lands in the
    # Manifest it belongs to instead of starting an untitled one.
    state.update(script=script, topic=state.get("last_topic"),
                 clip_id=state.get("last_clip_id"),
                 locale=state.get("last_locale", locales.DEFAULT), message_id=None)
    await say(client, f"🔁 render ซ้ำ: {script['title']}")
    spawn(do_render(client, state), "do_render")


async def on_english(client: httpx.AsyncClient, state: dict, topic: str) -> None:
    """/en <topic>: the same pipeline, written and spoken for a US audience.

    Refused rather than queued while something else is open. A Topic typed
    while a Script is under review means "revise this one", and letting /en
    through there would silently abandon a Script the human is still reading.
    """
    if not topic:
        await say(client, (
            "พิมพ์หัวข้อภาษาอังกฤษต่อท้ายด้วยนะ เช่น\n"
            "/en why your docker logs eat the whole disk\n\n"
            "หัวข้อภาษาไทยก็ใส่ได้ บอทเขียนสคริปต์ออกมาเป็นอังกฤษให้อยู่ดี"
        ))
        return
    mode = state.get("mode", "idle")
    if mode in st.HOLDING_MODES:
        await say(client, st.busy_note(mode))
        return
    if mode == "review":
        await say(client, "ยังมีสคริปต์ค้างรีวิวอยู่ กด 🎬 หรือ 🗑 ให้อันนั้นก่อนนะ")
        return
    spawn(make_script(client, state, topic, locale="en"), "make_script")


async def on_both(client: httpx.AsyncClient, state: dict, topic: str) -> None:
    """/both <topic>: the same Topic in Thai and then in English."""
    if not topic:
        await say(client, (
            "พิมพ์หัวข้อต่อท้ายด้วยนะ เช่น\n/both ทำไม log ของ Docker กินดิสก์จนเต็ม\n\n"
            "บอทจะทำคลิปไทยก่อน แล้วค่อยเขียนอังกฤษของเรื่องเดียวกันต่อให้เอง "
            "(คนละสคริปต์ คนละช่อง ไม่ใช่คำแปล)"
        ))
        return
    mode = state.get("mode", "idle")
    if mode in st.HOLDING_MODES:
        await say(client, st.busy_note(mode))
        return
    if mode == "review":
        await say(client, "ยังมีสคริปต์ค้างรีวิวอยู่ กด 🎬 หรือ 🗑 ให้อันนั้นก่อนนะ")
        return
    spawn(start_pair(client, state, topic), "start_pair")


async def on_text(client: httpx.AsyncClient, state: dict, text: str) -> None:
    if text.startswith("/help") or text.startswith("/start"):
        # No parse_mode: Telegram's Markdown rejects unbalanced markers and
        # answers 400, which would leave the help unreachable.
        await say(client, HELP)
        return
    if text.startswith("/stats"):
        await on_stats(client)
        return
    if text.startswith("/snapshot"):
        await take_snapshots(client, state, announce=True)
        return
    if text.startswith("/trends"):
        # `/trends en` reads the US lists and asks for English Topics; bare
        # /trends is Thai, as it always has been.
        wanted = text[len("/trends"):].strip().lower()
        if wanted and wanted not in locales.codes():
            await say(client, f"ไม่รู้จักภาษา {wanted} — มีแค่ {', '.join(locales.codes())}")
            return
        spawn(on_trends(client, state, locale=wanted or locales.DEFAULT), "on_trends")
        return
    if text.startswith("/say"):
        await on_say(client, text[len("/say"):].strip())
        return
    if text.startswith("/learn"):
        # What the bot feeds its own prompts (docs/adr/0019), per channel; a
        # channel with nothing measured stays quiet like /experiment's.
        for locale in locales.codes():
            if locale != locales.DEFAULT and not learning.measured(locale):
                continue
            await say(client, learning.report(locale))
        return
    if text.startswith("/experiment"):
        records = manifest.load_all()
        for locale in locales.codes():
            # Thai always: it is the channel that has been running. Another
            # Locale only appears once it has Clips, so the report stays what
            # it was until the second channel has something to say.
            if locale != locales.DEFAULT and not experiment.for_locale(records, locale):
                continue
            await say(client, experiment.report(records, locale))
        return
    if text.startswith("/retention"):
        await on_retention(client, text.split(maxsplit=1)[1].strip() if " " in text else "")
        return
    if text.startswith("/redo"):
        await on_redo(client, state)
        return
    if text.startswith("/en"):
        await on_english(client, state, text[len("/en"):].strip())
        return
    if text.startswith("/both"):
        await on_both(client, state, text[len("/both"):].strip())
        return
    # A mistyped command is not a Topic. Letting it fall through spends minutes
    # of model time and leaves a Manifest named after the typo — /stat did that
    # on 2026-08-30, /redo on 2026-08-31.
    if text.startswith("/"):
        await say(client, f"ไม่รู้จักคำสั่ง {text.split()[0]} — /help ดูรายการทั้งหมด")
        return

    mode = state.get("mode", "idle")
    if mode in st.HOLDING_MODES:
        await say(client, st.busy_note(mode))
    elif mode == "review":
        # A pending Script is work in progress: plain text revises it rather
        # than silently discarding it. Starting over is the 🗑 button.
        spawn(make_script(client, state, state["topic"], feedback=text), "make_script")
    else:
        spawn(make_script(client, state, text), "make_script")


async def on_callback(client: httpx.AsyncClient, state: dict, query: dict) -> None:
    data = query.get("data") or ""
    await api(client, "answerCallbackQuery", callback_query_id=query["id"])
    if data.startswith(f"{PICK_CB}:"):
        await on_pick(client, state, data)
        return
    if data.startswith(f"{PAIR_CB}:"):
        await on_pick(client, state, data, pair=True)
        return
    if data.startswith(f"{CANCEL_CB}:"):
        # Above the mode guard below: the bot is idle while a list is pending,
        # so that guard would drop this tap without a word.
        await on_cancel(client, state, data[len(CANCEL_CB) + 1:])
        return
    if not data.startswith(UPLOAD_CB) and state.get("mode") != "review":
        return
    if data == UPLOAD_CB or data.startswith(f"{UPLOAD_CB}:"):
        # An upload button carries the Clip it was sent under; only the oldest
        # buttons, sent before that, carry nothing and mean "the last one".
        clip_id = data[len(UPLOAD_CB) + 1:] or None
        spawn(do_upload(client, state, clip_id), "do_upload")
        return
    if query.get("data") == RENDER_CB:
        # Claimed here, not inside do_render: its first line runs only after
        # this handler yields, and taps Telegram held through an outage arrive
        # in one batch — each would pass the guard above and render again.
        state["mode"] = "rendering"
        spawn(do_render(client, state), "do_render")
    elif query.get("data") == DISCARD_CB:
        await close_prompt(client, state.get("message_id"), "🗑 ทิ้งสคริปต์แล้ว")
        manifest.update(state.get("clip_id"), outcome="discarded")
        dropped_pair = state.pop("pair", None)
        st.to_idle(state)
        save_state(state)
        note = "ทิ้งแล้ว ส่งหัวข้อใหม่มาได้เลย"
        if dropped_pair:
            note += "\n(ยกเลิกภาษาอังกฤษของหัวข้อนี้ด้วย)"
        await say(client, note)


async def on_cancel(client: httpx.AsyncClient, state: dict, stamp: str) -> None:
    """✋ on an automatic list: drop the pending pick, keep the list usable.

    The stamp travels in the callback data for the same reason picked() checks
    it — a tap on an older message must not call off today's run.
    """
    if not stamp or stamp != state.get("suggested_at"):
        await say(client, "ลิสต์นี้เก่าแล้ว สั่ง /trends ใหม่ก่อนนะ")
        return
    cancelled = state.pop("auto_pick", None)
    message_id = state.pop("trends_message_id", None)
    save_state(state)
    # Only the ✋ row goes; the 💡 numbers stay pressable if the human changes
    # their mind, and editMessageReplyMarkup leaves the list text alone.
    if message_id:
        await api(client, "editMessageReplyMarkup", chat_id=CHAT_ID, message_id=message_id,
                  reply_markup=topics_keyboard(
                      state.get("suggested") or [], stamp,
                      state.get("suggested_locale", locales.DEFAULT)))
    await say(client, "ได้ ไม่ทำรอบนี้" if cancelled else "รอบนี้ยกเลิกไปแล้ว")


async def start_pair(client: httpx.AsyncClient, state: dict, topic: str) -> None:
    """Make this Topic in both Locales, Thai first.

    One at a time rather than both at once: two Scripts on screen would have to
    be read side by side on a phone and every revision would have to name which
    one it meant. The English half is queued and starts on its own once the
    Thai Clip is delivered, so the review, the buttons and the render path are
    the ones that already exist.
    """
    state["pair"] = {"topic": topic, "waiting_for": locales.DEFAULT,
                     "created_at": datetime.now().isoformat(timespec="seconds")}
    await say(client, (
        f"🌏 ทำ 2 ภาษา: {topic}\n"
        "เริ่มจากไทยก่อน — รีวิว/แก้/กด render ตามปกติ "
        "พอคลิปไทยเสร็จ บอทจะเขียนอังกฤษต่อให้เองโดยเล่าเรื่องเดียวกัน"
    ))
    await make_script(client, state, topic, locale=locales.DEFAULT)


async def continue_pair(client: httpx.AsyncClient, state: dict) -> None:
    """The Thai half is delivered; write the English one from the same angle."""
    pair = state.pop("pair", None)
    if not pair:
        return
    sibling = state.get("last_script")
    await say(client, "🌏 ต่อภาษาอังกฤษของหัวข้อเดิม กำลังเขียนสคริปต์...")
    await make_script(client, state, pair["topic"], locale="en", sibling=sibling,
                      pair_id=pair.get("pair_id"))


async def on_pick(client: httpx.AsyncClient, state: dict, data: str,
                  pair: bool = False) -> None:
    """A suggestion tapped instead of retyped. Same path as a Topic sent by hand."""
    topic = picked(state, data)
    if topic is None:
        await say(client, "ลิสต์นี้เก่าแล้ว สั่ง /trends ใหม่ก่อนนะ")
        return
    mode = state.get("mode", "idle")
    if mode in st.HOLDING_MODES:
        await say(client, st.busy_note(mode))
        return
    if mode == "review":
        # Starting a new Topic here would abandon the pending Script without
        # marking it discarded, leaving an outcome-less record in the Manifest.
        await say(client, "ยังมีสคริปต์ค้างอยู่ กด 🗑 ทิ้งก่อนแล้วค่อยเลือกหัวข้อใหม่")
        return
    # Verbatim, so trend_origin matches it and the origin gets recorded.
    if pair:
        # A 🌏 button from a non-Thai list can only be an old message still on
        # screen: a pair starts in Thai, which is not what that list asked for.
        if state.get("suggested_locale", locales.DEFAULT) != locales.DEFAULT:
            await say(client, "ลิสต์นี้เป็นภาษาอังกฤษ กดปุ่มเลขเพื่อทำคลิปอังกฤษได้เลย")
            return
        spawn(start_pair(client, state, topic), "start_pair")
        return
    await say(client, f"👍 {topic}")
    spawn(make_script(client, state, topic,
                      locale=state.get("suggested_locale", locales.DEFAULT)),
          "make_script")


def is_ours(update: dict) -> bool:
    """The only trust boundary this stack has — see docs/adr/0002."""
    return telegram.chat_of(update) == CHAT_ID


async def handle(client: httpx.AsyncClient, state: dict, update: dict) -> None:
    if not is_ours(update):
        logger.warning("ทิ้ง update จาก chat อื่น")
        return
    if "callback_query" in update:
        await on_callback(client, state, update["callback_query"])
        return
    message = update.get("message") or {}
    if message.get("video") or message.get("document") or message.get("photo"):
        # Nothing takes a file any more: the Flow features that did (🎨 footage,
        # 📋 storyboard clips, 🎞 Studio exports) were removed on 2026-11-30.
        await say(client, "บอทไม่รับไฟล์แล้ว (งาน Flow ถอดออกแล้ว) — ส่งหัวข้อเป็นข้อความได้เลย")
        return
    text = message.get("text", "").strip()
    if text:
        await on_text(client, state, text)


async def main() -> None:
    state = load_state()
    if state.get("mode") in BUSY_MODES:
        # Crashed or restarted mid-job; the workdir is gone either way.
        st.to_idle(state)
        save_state(state)
    if st.drop_removed_leftovers(state):
        # /shop and the Flow features were removed 2026-11-30; a state file
        # from before still holding their waits would keep records nothing
        # answers (a Brief would even hold the bot).
        save_state(state)
    if state.pop("trends_running", None):
        # Set for the length of a round and cleared in a `finally` that a kill
        # does not run. Left behind, it blocks every future round silently.
        save_state(state)
    if st.stamp_review(state):
        # A review carried over from a state file written before reviews had a
        # clock. Dated from now rather than guessed at: the point is only that
        # it can no longer wait forever.
        logger.info("ตั้งนาฬิกาให้สคริปต์ที่ค้างรีวิวอยู่")
        save_state(state)

    restored = backfill.run()
    if restored:
        logger.info("สร้าง manifest ย้อนหลัง %d คลิป", restored)

    async with httpx.AsyncClient() as client:
        await say(client, "🎬 shorts-factory พร้อมแล้ว ส่งหัวข้อมาได้เลย")
        while True:
            # The daily pull rides the poll loop rather than a scheduler
            # thread: getUpdates already wakes every 30s. See app/snapshots.py.
            if snapshots.due(state):
                await take_snapshots(client, state)
            # Same ride as the snapshots: a few unlinks, inline. Stamped first
            # so a file that cannot be removed is retried tomorrow, not every 30s.
            if prune.due(state):
                state["last_prune"] = datetime.now().date().isoformat()
                save_state(state)
                prune.run(keep=prune.held(state))
            # The dashboard's model dropdown is this list; it has no key to
            # fetch it itself. Off the loop so a slow endpoint never stalls polling.
            if model_choice.refresh_due():
                spawn(model_choice.refresh(), "model_catalog")
            orphan = reap_orphan(state)
            if orphan:
                save_state(state)
                spawn(drop_orphan(client, orphan), "drop_orphan")
            owed = auto_slots(state)
            # One round at a time, and only from a standing start. Two rounds
            # in flight would overwrite each other's `suggested` list and the
            # 💡 buttons would make a Clip off the wrong one; a round started
            # while a human is mid-Script would do the same to them. The other
            # Locale keeps its slot owed and goes out on a later tick — same
            # rule the unattended pick already follows.
            if (owed and state.get("mode", "idle") == "idle"
                    and not state.get("auto_pick") and not state.get("trends_running")):
                locale, slot = owed[0]
                # Stamped before the work: suggest_topics() can take minutes and
                # runs off the loop, so an unstamped slot fires again in 30s.
                stamped = schedule.stamps(state)
                stamped[locale] = slot
                state["last_auto_trends"] = stamped
                save_state(state)
                spawn(on_trends(client, state, auto=True, locale=locale),
                      f"auto_trends:{locale}")
            if review_expired(state):
                # Cleared before the notice goes out, same as the two sweeps
                # below: a slow sendMessage would let the next tick find the
                # review still there and drop it a second time.
                stale = {"message_id": state.get("message_id"),
                         "clip_id": state.get("clip_id"),
                         "pair": state.pop("pair", None)}
                st.to_idle(state)
                save_state(state)
                spawn(drop_review(client, stale), "drop_review")
            if take_auto_pick(state):
                spawn(auto_pick(client, state), "auto_pick")
            try:
                updates = await api(
                    client, "getUpdates", offset=state.get("offset", 0), timeout=30
                ) or []
            except Exception:
                logger.exception("getUpdates ล้มเหลว")
                await asyncio.sleep(5)
                continue

            for update in updates:
                state["offset"] = update["update_id"] + 1
                save_state(state)
                try:
                    await handle(client, state, update)
                except Exception:
                    logger.exception("handle ล้มเหลว")


if __name__ == "__main__":
    asyncio.run(main())
