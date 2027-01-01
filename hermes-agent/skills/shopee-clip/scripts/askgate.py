#!/usr/bin/env python3
"""Which questions to Fix are already settled (Fix 2026-12-14: "ด่านตรวจให้ confirm หลายรอบเกินไปงานไม่ flow เลย", "บางทีรูปผมหา
ได้แค่นี้แต่ไม่ยอมให้ไปต่อ"). The Hermes plugin clip-vision-gate asks `clipjob.py ask-gate` before every `clarify`; a settled
question is refused with the command that answers it. Pure functions, stdlib only.

Always his: the board (approve / revise / cancel), mode when his order names none, where a 🎬 clip goes when clean
footage is 5 s or less (over 5 s = build it at that length: Fix 2026-12-18 "ช่วงคลีนมากกว่า 5 วิสามารถทำได้เลยไม่ต้องมาถาม confirm"),
what to do with a render he saw go wrong, anything that spends credits again, price / variant facts.
Unknown wording = let it through: a missed block costs one tap, a wrong one costs an order.
"""
import re

from toolshape import SHAPE_Q, TOOL_RE

BLOCK_MAX = 2                 # refusals per job and kind; the third ask goes through (the gate may be wrong)

BOARD_RE = re.compile(r"ผ่าน|อนุมัติ")
REVISE_RE = re.compile(r"แก้|ปรับ|ยกเลิก")
MODEL_RE = re.compile(r"^\W*(?:\d+[.)]?)?\W*(?:\(?แนะนำ\)?\s*)?(?:google\s*)?(?:veo|omni|lite)\b", re.I)
MODEL_Q_RE = re.compile(r"(?:เลือก|ใช้)?โมเดล\s*(?:ไหน|อะไร|ตัวไหน)|เลือกโมเดล", re.I)
DRIVER_RE = re.compile(r"📝|🤖|ฟิก(?:ไป)?\s*(?:กด|gen|เจน)|ไอยู(?:ลอง)?\s*(?:กด|ทำใน|ขับ)", re.I)
MODE_RE = {"presenter": re.compile(r"🧑|👩|presenter", re.I), "product": re.compile(r"📦|graphic\s*ล้วน", re.I),
           "hands": re.compile(r"✋|มือ\s*\+"), "gameplay": re.compile(r"🎬|footage|ฟุตเ", re.I)}
MODE_Q_RE = re.compile(r"โหมด|แบบไหน")
SHORT_RE = re.compile(r"คลีน|สะอาด(?:รวม|จริง)|ต่ำกว่า|ไม่พอ|ไม่ถึง|สลับ|เปลี่ยนเป็น|ส่งฟุต|ยกเลิก")
CLEAN_RE = re.compile(r"(?:คลีน|สะอาด|clean)\D{0,30}?(\d{1,2}(?:\.\d+)?)\s*(?:วิ|s\b|sec)", re.I)
# the count itself, either order ("only 7.4s clean in …", "คลีนรวม 1.0 วิ"), never the bar ("clean windows sum < 15 s")
COUNT_RE = re.compile(r"(?<![<\d.])(?<!< )(\d{1,2}(?:\.\d+)?)\s*s(?:ec)?\s*(?:moving\s*)?clean|"
                      r"(?:คลีน|สะอาด|clean)[^\d<]{0,30}(\d{1,2}(?:\.\d+)?)\s*(?:วิ|s\b|sec)", re.I)
SHORT_S = 5.0                 # windows.py SHORT_S: more clean seconds than this = build, no question
YT_RE = re.compile(r"you\s?tube|yt-dlp|ยูทู[บป]|วิดีโอทางการ|ฟุตเ", re.I)
YT_BAD_RE = re.compile(r"บล็อก|not a bot|\bbot\b|sign in|โหลด[^\n]{0,60}ไม่(?:ได้|สำเร็จ)|block(?:ed|s)?\b|download[^\n]{0,40}(?:fail|refus)", re.I)
SECS_RE = re.compile(r"^\W*\d{1,2}\s*(?:วิ|s\b)", re.I)
FLAG_RE = re.compile(r"\bASR\b|whisper|\bFLAG\b|ถอดเสียง|ได้ยิน|ตรวจเสียง|ตรวจจับได้|เสียงสั้น|แจ้งเตือน|ซับ(?:ขาด)?คำว่า|ไม่มีเสียงให้จับ|"
                     r"เสียงพูดว่า", re.I)
FACE_RE = re.compile(r"(?:บัง|ใกล้|ทับ)\s*(?:หน้า|ใบหน้า|สินค้า)")
SCRIPT_RE = re.compile(r"ต่างจาก(?:บอร์ด|บท|สคริปต์)|ราคา|ลิงก์|ลิงค์|฿")
PHOTO_RE = re.compile(r"(?:ส่ง|ขอ|ใช้|หา)\s*รูป|รูป(?:สินค้า|อ้างอิง|โฆษณา|การ์ด)|การ์ดโปร|ภาพอ้างอิง")
PHOTO_BAD_RE = re.compile(r"สะอาด|ลายน้ำ|โปรโม|ราคา|ตัวหนังสือ|ข้อความ|ความละเอียด|รูปเล็ก|\d{2,4}\s*[x×]\s*\d{2,4}|โลโก้|ชัด")
GO_RE = re.compile(r"ต่อ(?:เลย|ได้)?\s*(?:ไหม|มั้ย|มั๊ย|หรือ)|(?:ส่ง|deliver)\S*(?:\s\S+)?\s*(?:ไหม|มั้ย|ได้ไหม)|หรือ\s*deliver", re.I)
CREDIT_RE = re.compile(r"วันนี้ใช้(?:ได้อีก|ครบแล้ว|เกินไปแล้ว)")        # clipjob.credit_head
GEN_RE = re.compile(r"gen\s*ใหม่|เจนใหม่|🔁|regen|ไม่ตรงกับ|เพี้ยน|failed|error|เครดิตอีก", re.I)

# which story / recipe / concept the board takes: IU's pick (Fix 2026-12-21 «ไอยูเลือกเองบนบอร์ด»)
RECIPE_Q_RE = re.compile(r"สูตร|แนว(?:เรื่อง|เล่า|คลิป)|คอนเซ็?ปต์|concept|recipe|rc-\d", re.I)
REGEN_RE = re.compile(r"gen\s*ใหม่|เจนใหม่|🔁|regen", re.I)        # a button that renders again spends credits: his

PIC = r"(?:รูป(?!แบบ)|ภาพ|การ์ด)"
# asks for another picture, or says this one shows something else; `ภาพอาจเบี้ยว`, `อ่านรูปได้ 3 ชั้น` are neither
PICTURE_DOUBT_RE = re.compile(rf"(?:ส่ง|ขอ|หา|เปลี่ยน)\s*{PIC}|{PIC}[^\n]{{0,90}}?(?:ไม่ใช่|คนละ|ดูเหมือน|render|CGI|ภาพ\s*AI|อ้างอิง\S*ไหม)|"
                              rf"ใช้\s*{PIC}[^\n]{{0,40}}ไหม", re.I)
RETRY_RE = re.compile(r"ลองใหม่|รันใหม่")


def doubts_picture(text, choices):
    """A question (or `wait` text) whether the picture is the product, or for another one."""
    both = text + " " + " ".join(choices)
    if kind(text, choices) not in (None, "photo", "go") or REGEN_RE.search(both) or RETRY_RE.search(both):
        return False
    modes = {m for c in choices for m, rx in MODE_RE.items() if rx.search(c)}
    return bool(PICTURE_DOUBT_RE.search(both)) and len(modes) < 2 and not any(BOARD_RE.search(c) for c in choices)


# "the picture you sent is not the product you linked". 12-29..12-31: 9 orders stopped on it, and every picture that could still be opened was the
# listing's own: «ฟ้าหม่น» (the colour) was read as the brands «ฟาร์มชิค» and «พัคคิม», the ROG logo on its side as Z270, a clip-on fan as an oximeter
NOT_IT = (r"ไม่ใช่(?!\s*(?:packshot|(?:รูป|ภาพ)\S{0,8}(?:เปล่า|คลีน|สะอาด)))|คนละ|ไม่ตรง(?!กัน)|ไม่มี(?:ชื่อ|โลโก้)|ไม่เห็นชื่อ|ผิด(?:ยี่ห้อ|รุ่น|สินค้า|แบรนด์|ตัว)|แต่\s*(?:แท็ก|ใน)?\s*(?:ลิงก์|ลิงค์|ลิสต์?|ออเดอร์|รายการ|ชื่อ(?!เรื่อง))")
CLAIM_RE = re.compile(rf"{PIC}[^\n]{{0,140}}?(?:{NOT_IT})|(?:ไม่ตรง|คนละ\S{{0,10}})\s*(?:กับ)?\s*{PIC}", re.I)
CLIP_RE = re.compile(r"(?<!ใส่)ใน(?:คลิป|วิดีโอ)|ช็อต|ชอต|เฟรม|เรนเดอร์|Flow|พรอม|prompt", re.I)       # the drawn product against the picture: another question
WANT_RE = re.compile(rf"(?:ส่ง|ขอ|หา|เปลี่ยน)\s*{PIC}")
AGAIN_RE = re.compile(r"ซ้ำ|เคยทำ|เพิ่งทำ")                                       # "made this one before, again?" with a remark on the picture
SEVERAL_RE = re.compile(rf"{PIC}[^\n]{{0,40}}?(?:มี|เป็น)[^\n]{{0,20}}?(?:สอง|สาม|[2-9]\s*(?:แบบ|ใบ|กล่อง|สี|ขนาด|รุ่น|ตัว|ชิ้น))")     # which one of them: his


def claims_other(text, choices=()):
    """A question (or `wait` text) that tells Fix the picture he attached shows another product / brand / model than his order."""
    both = text + " " + " ".join(choices)
    if REGEN_RE.search(both) or RETRY_RE.search(both) or CLIP_RE.search(text) or SEVERAL_RE.search(text) or AGAIN_RE.search(text) \
            or board_buttons(choices) or len({m for c in choices for m, rx in MODE_RE.items() if rx.search(c)}) > 1:
        return False
    return bool(CLAIM_RE.search(text) or any(re.search(rf"{PIC}[^\n]{{0,40}}?(?:ผิด|ไม่ใช่|ไม่ตรง)", c) for c in choices))


def wants_another(text, choices=()):
    """Asks for a picture although his own is there ("ขอรูปแว่น XREAL One พื้นขาว")."""
    if CLIP_RE.search(text):                         # a screenshot of Flow's error, a frame of the clip
        return False
    return bool(WANT_RE.search(text + " " + " ".join(choices))) and doubts_picture(text, list(choices))


OTHER_RE = re.compile(r"ไม่ใช่|คนละ|ไม่ตรง|แต่รูป|แต่ภาพ")


def says_other_product(text):
    """"your link is a nail gun but the picture is an impact wrench": a claim about what a tool is, read off a picture."""
    return bool(OTHER_RE.search(text) and re.search(PIC, text) and len({m.lower() for m in TOOL_RE.findall(text)}) > 1)


def about_picture(args):
    return any(doubts_picture(*q) for q in questions(args))


def footage_kind(text, asks=True):
    """ytblock / noclean / short for a 🎬 question (asks) or `wait` text about its official footage, else None."""
    if YT_RE.search(text) and YT_BAD_RE.search(text):
        return "ytblock"
    m = COUNT_RE.search(text)
    if m and (SHORT_RE.search(text) or not asks):
        return "short" if float(m.group(1) or m.group(2)) > SHORT_S else "noclean"
    return None


def questions(args):
    """The clarify call's questions as [(text, [choices])], whichever shape the model wrote."""
    args = args if isinstance(args, dict) else {}
    rows = args.get("questions")
    if not isinstance(rows, list):
        rows = [args]
    out = []
    for r in rows:
        if isinstance(r, str):
            out.append((r, []))
        elif isinstance(r, dict):
            c = r.get("choices") or r.get("options") or []
            c = [c] if isinstance(c, str) else [x.get("label", "") if isinstance(x, dict) else str(x) for x in c]
            out.append((str(r.get("question") or r.get("text") or ""), c))
    return [q for q in out if q[0] or q[1]]


def board_buttons(choices):
    """The board question's own buttons: every one is "ผ่าน + who runs Flow (model)"."""
    return len(choices) >= 2 and all(BOARD_RE.search(c) and DRIVER_RE.search(c) for c in choices)


def kind(text, choices):
    """board / letters / model / driver / length / short / mode / flag / photo / go, or None = not a settled kind."""
    both = text + " " + " ".join(choices)
    clean = CLEAN_RE.search(text)
    if clean and SHORT_RE.search(both) and float(clean.group(1)) > SHORT_S:
        return "short"
    if len(choices) >= 8 and sum(len(c) <= 1 for c in choices) > len(choices) / 2:
        return "letters"
    # clipjob's own board question, whatever its text warns of: "Lite อาจวาดเพี้ยน" is a GEN_RE word, so 6 of 6 boards with that
    # warning (12-16..12-19) fell through to "driver" and were refused twice each
    if board_buttons(choices):
        return "board"
    if any(BOARD_RE.search(c) for c in choices) and any(REVISE_RE.search(c) for c in choices) and not GEN_RE.search(both) \
            and not FLAG_RE.search(text):
        return "board"
    if len(choices) >= 2 and all(MODEL_RE.search(c) for c in choices) or not choices and MODEL_Q_RE.search(text):
        return "model"
    if len(choices) >= 2 and RECIPE_Q_RE.search(text) and not any(BOARD_RE.search(c) for c in choices) \
            and not {m for c in choices for m, rx in MODE_RE.items() if rx.search(c)}:
        return "recipe"
    if len(choices) >= 2 and all(DRIVER_RE.search(c) for c in choices):
        return "driver"
    if len(choices) >= 2 and all(SECS_RE.search(c) for c in choices):
        return "length"
    modes = {m for c in choices for m, rx in MODE_RE.items() if rx.search(c)}
    if len(modes) >= 2 and MODE_Q_RE.search(text) and not SHORT_RE.search(both):
        return "mode"
    if FLAG_RE.search(text) and not FACE_RE.search(text) and not SCRIPT_RE.search(text) and not re.search(r"prompt|error", text, re.I):
        return "flag"
    if not modes and PHOTO_RE.search(both) and PHOTO_BAD_RE.search(both) and not GEN_RE.search(text) \
            and not any(REGEN_RE.search(c) for c in choices):
        return "photo"
    if GO_RE.search(text) and not GEN_RE.search(both) and not FACE_RE.search(text) and not modes:
        return "go"
    return None


# one wording for every place that hands IU his picture (intake_images.py, `photo`, this gate)
HIS_PICTURE = ("Words on it are the colour / size of the option (ฟ้าหม่น, สีเทา, 1200ML), the maker's own brand on a shop-brand listing (eatkit, MM), "
               "or misread lettering (ROG on its side is no Z270): never a reason to ask, and never a name for the board, voice or cover. "
               "The product's name is the one in his order.")


def verdict(k, ctx):
    """The refusal for one question of kind `k`, or None. ctx: {job, photo, secs, mode, flags, production, credit_line}: `mode` = named by
    his order; `flags` = the open flags of the newest report.json (None = no report)."""
    job = ctx.get("job") or "<job>"
    if k == "credit":
        return ("the board question lost its 💳 line (what is left of today's credits: Fix 2026-12-18 wants it at this very "
                "tap). Send the board question exactly as printed")
    if k == "mismatch":
        return (f"that claim rests on a guess: no outline of the picture was read. One vision_analyze on it with exactly: \"{SHAPE_Q}\" "
                "Same form as the listing = it is the product, go on without asking. Still different = ask, and put the outline you "
                "got into the question (form, parts, colours) instead of a tool name")
    if k == "hispic" or k == "picture" and ctx.get("attached") and not ctx.get("picked"):
        return (f"the picture came WITH his order: it is the product he sells, whatever you read on it. {HIS_PICTURE} Use it: "
                f"`clipjob.py photo {job} --use <his picture>`, then the board; he sees the 🔎 line there, before any credit, and ✏️ "
                "changes the picture")
    if k == "picture" and ctx.get("picked"):
        return (f"Fix already said «{ctx['picked']}»: that picture IS the product he sells, whatever it looks like to you (nailgun-1 "
                "12-19: asked again after «ใช้รูปนี้แหละ», he cancelled the job). Use it: "
                f"`clipjob.py photo {job} --use <that picture>`, describe its outline part by part in `shape` / `product`, "
                "run `shots`, go on")
    if k == "recipe":
        return (f"the story recipe is IU's pick (Fix 2026-12-21: «ไอยูเลือกเองบนบอร์ด»): `clipjob.py pick-recipe {job}`, write the "
                "board in it with its 🎨 line; he changes it with ✏️ on the board question")
    if k == "letters":
        return "the choices came out as single letters: pass `choices` as a JSON list of strings, not one string"
    if k == "model":
        return ("the model is never a question of its own: it is on the board buttons (📝 / 🤖 x Omni / Lite), no word from "
                "him = 📝 Omni 360p, 🤖 Lite. After a file is in, "
                f"`clipjob.py status {job}` shows the model read off it")
    if k == "driver":
        if ctx.get("production"):
            return f"who runs Flow is on the job already: {ctx['production']}. Go on with that"
        return ("who runs Flow is part of the ONE board question: send a single `clarify` with exactly the "
                f"`approval_question` of `clipjob.py board {job} --check` (question + its 4 choices)")
    if k == "short" and not ctx.get("secs"):
        return (f"over {SHORT_S:.0f} s of clean footage is enough (Fix 2026-12-18: «ช่วงคลีนมากกว่า 5 วิสามารถทำได้เลยไม่ต้องมาถาม "
                "confirm»): build the clip at the counted length now (SKILL.md Short clip path, no padding, no held frame), "
                f"write `DUR <n> s: <clean> s clean` with `clipjob.py note {job}` and put the count on deliver --notes")
    if k in ("ytblock", "noclean") and ctx.get("twin") and (k == "noclean" and ctx.get("footage") or ctx.get("yt") == "blocked"):
        return (f"{job} is the 🎬 twin of 🧑 {ctx['twin']} (Fix ordered both): no footage = no 🎬 clip, never a second presenter. "
                "Blocked download: Steam's trailer, the brand page, then Dailymotion first; none left, or 5 s clean or less = "
                f"`clipjob.py cancel {job} --reason \"<ไทยสั้นๆ>\"`, one line to Fix, no question")
    if k == "ytblock":
        if ctx.get("yt") == "blocked":
            return ("ytget gave up on it after its retries and Fix settled this case (2026-12-18/19): Steam's trailer or the brand page first, "
                    "then the same official trailer on Dailymotion (a re-host on another channel is fine); none "
                    f"left = `clipjob.py to-presenter {job} --why \"<ไทยสั้นๆ>\"` and send the 🧑 board, no question")
        return ("a bot check is per request, not a block: run gameplay-clips/scripts/ytget.py get <url> -o main.mp4 "
                f"--job {job} (terminal, timeout 600; up to 8 spaced tries), then windows.py. Only what ytget gives up on is blocked")
    if k == "noclean" and ctx.get("footage"):
        return (f"{SHORT_S:.0f} s clean or less over the official sources is settled (Fix 2026-12-18): `clipjob.py to-presenter {job} "
                "--why \"<ไทยสั้นๆ: ช่วงคลีนรวม N วิ>\"`, then the 🧑 board. His tap on it is the one question")
    if k == "length":
        return f"length is settled: {ctx.get('secs') or 8} s. Write it on the board; he can tap แก้ there"
    if k == "mode" and ctx.get("mode"):
        return f"his order already names the mode: {ctx['mode']}. Use it (`clipjob.py intake` / `new --mode {ctx['mode']}`)"
    if k == "photo" and (ctx.get("photo") or {}).get("verdict") != "none":
        if ctx.get("photo"):
            return ("the picture is settled: use `ref1.jpg` and put the job's 📎 line on the board; never ask for a cleaner "
                    "one (no clean cutout for a sticker = build without the sticker)")
        return (f"a missing clean picture never stops a job: run `clipjob.py photo {job} --use <the picture that shows the "
                "product best>` (price boxes are painted out) and go on. Only an order that came with no picture at all: "
                f"`clipjob.py photo {job} --none \"<why>\"`, then references/no-photo-sourcing.md")
    if k == "flag" and ctx.get("flags") == []:
        return ("report.json has no open flag: a note is not a question. Deliver now and put it on deliver's --notes when "
                "he should know")
    if k == "go" and not ctx.get("flags"):
        return ("he approved this job: do not ask whether to go on or deliver. Do the next step now "
                f"(`clipjob.py status {job}`); deliver asks him nothing")
    return None


def gate(args, ctx, blocked=()):
    """-> (message | None, [kinds refused]). One settled question refuses the whole call: he sees one clarify, not two."""
    msgs, kinds = [], []
    for i, (text, choices) in enumerate(questions(args), 1):
        k = kind(text, choices)
        if ctx.get("footage") and k != "board" and (fk := footage_kind(text + " " + " ".join(choices))):
            k = fk
        if ctx.get("outline") is False and says_other_product(text):
            k = "mismatch"
        if not ctx.get("footage") and (ctx.get("picked") and doubts_picture(text, choices) or ctx.get("attached") and wants_another(text, choices)):
            k = "picture"
        if ctx.get("attached") and k != "board" and claims_other(text, choices):
            k = "hispic"
        if ctx.get("credit_line") and board_buttons(choices) and not CREDIT_RE.search(text):
            k = "credit"
        why = verdict(k, ctx) if k else None
        if not why and k != "board" and ctx.get("size") and (why := ctx["size"](text + " " + " ".join(choices))):
            k = "size"
        if why and (k == "hispic" or list(blocked).count(k) < BLOCK_MAX):       # asked 6 times on one teether (12-30): this one never gets through
            msgs.append(f"Q{i} ({k}): {why}")
            kinds.append(k)
    if not msgs:
        return None, []
    return ("clarify refused, Fix was not asked. " + " | ".join(msgs) + ". Ask only what is left, in one `clarify`; "
            "nothing left = go on in this turn"), kinds
