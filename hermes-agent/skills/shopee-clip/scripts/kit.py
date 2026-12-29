"""What every delivered clip carries, checked by code instead of remembered (Fix 2026-12-26 «ช่วงนี้ทำคลิป shopee เหมือนทำงานพลาดบ่อยมาก ลืมนู่นลืมนี่»).

`deliver` refuses on these and `clipjob.py todo JOB` prints the same list before the post, so the list survives a context compaction
and IU learns it before the work, not from the refusal after it. clipjob.kit_items() runs them; this file holds the parts that need no job.
"""
import os
import re

STICKER_MIN_S = 2.0          # a cover that flashes by is not «รูปสินค้าเป็น popup ขยับได้บนคลิป»
SAME_BITS = 10              # of 256
GENERIC = set("the of and a an for nintendo switch 2 ns1 ns2 ps4 ps5 xbox pc game key card eng jp asia zone us eu edition deluxe dx แผ่นเกม เกม แผ่น ตลับ ภาษา ไทย "
              "มือ 1 pre order พรีออเดอร์".split())
_THING = r"(?:สติ๊?กเกอร์|sticker|ปก(?:เกม)?|แผ่น(?:เกม)?|กล่องเกม|รูป(?:สินค้า|เกม)|กราฟิก|graphic|popup|ป๊อปอัพ)"
# «ไม่ต้องใส่แผ่นเกม», «ไม่เอาสติกเกอร์», «เอาแผ่นเกมออก»; «ทำไมไม่ใส่แผ่นเกม» is the complaint this gate comes from
NO_STICKER_RE = re.compile(rf"(?:ไม่ต้อง|ไม่เอา|อย่าใส่|อย่า(?:แปะ|มี))\s*(?:ใส่|แปะ|มี|ทำ|เอา)?\s*{_THING}|เอา\s*{_THING}\S{{0,10}}\s*ออก|"
                           rf"{_THING}\s*(?:ไม่ต้อง|ไม่เอา|เอาออก)", re.I)
# «ไม่ต้องพากย์», «ไม่เอาเสียงพากย์», «ไม่ต้องมีซับ», «เอาแค่เพลง»
NO_VOICE_RE = re.compile(r"(?:ไม่ต้อง|ไม่เอา|อย่าใส่|อย่ามี)\s*(?:ใส่|มี|ทำ|เอา)?\s*(?:เสียง|พากย์|ซับ|voice|vo\b)|(?:เอา|ใช้)\s*(?:แค่|แต่)\s*(?:เพลง|เสียงเพลง|เสียงเกม)", re.I)
GAME_RE = re.compile(r"switch|\bps ?[45]\b|xbox|nintendo|playstation|แผ่นเกม", re.I)
THAI_LINE_RE = re.compile(r"^Dialogue:.*[\u0e01-\u0e59]", re.M)
VOICE_FILE_RE = re.compile(r"^vo(?:[_.\-\d].*)?\.?(?:wav|mp3|m4a)$", re.I)
QUESTION_RE = re.compile(r"หรอ|เหรอ|ไหม|มั้ย|ทำไม|\?")
# he cuts a shot himself: «จบที่ shot แรกพอ gen ยังไงก็ไม่ผ่าน» (yy-balance-bike 12-29, asked again for it), «ตัดช็อต 2 ออก», «เอาช็อตเดียวพอ», «ใช้แค่ช็อต 1»
CUT_SHOT_RE = re.compile(r"(?:ตัด|ข้าม|ทิ้ง|ไม่ต้อง(?:มี|ทำ|gen|เจน)?|ไม่เอา|ยกเลิก)\s*(?:ช็อต|ช๊อต|shot)|(?:ช็อต|ช๊อต|shot)\s*(?:เดียว|ที่\s*1|1)\s*(?:ก็)?(?:พอ|ได้|ไปเลย)|(?:จบ|หยุด|พอ)\s*(?:ที่|แค่)\s*(?:ช็อต|ช๊อต|shot)\s*(?:แรก|(?:ที่\s*)?1)|"
                         r"(?:ใช้|เอา|ทำ|ส่ง)\s*(?:แค่|แต่|เฉพาะ)\s*(?:ช็อต|ช๊อต|shot)", re.I)


def said_no_sticker(texts):
    return next((t for t in texts if NO_STICKER_RE.search(t) and not QUESTION_RE.search(t)), None)


def said_no_voice(texts):
    return next((t for t in texts if NO_VOICE_RE.search(t) and not QUESTION_RE.search(t)), None)


# an order for a clip without speech; «ไม่ต้องพูด» alone is about the person on camera, the voice over the clip stays
SILENT_ORDER_RE = re.compile(r"(?:ไม่(?:ต้องมี|มี|เอา|ใส่|ต้องใส่))\s*(?:เสียง\s*)?(?:พูด|พากย์|เสียง)|ไม่(?:ต้อง)?พากย์|คลิปเงียบ|เงียบๆ\s*ทั้งคลิป", re.I)


def said_silent(texts):
    return said_no_voice(texts) or next((t for t in texts if SILENT_ORDER_RE.search(t) and not QUESTION_RE.search(t)), None)


def voice_lacks(wd):
    """What the workdir of a 🎬 clip lacks of its voice: both build paths (build_v5.py, short_clip_build.py) leave vo* audio and an .ass with Thai lines."""
    voice = subs = False
    for d, _, fs in os.walk(wd):
        for f in fs:
            p = os.path.join(d, f)
            voice |= bool(VOICE_FILE_RE.match(f)) and os.path.getsize(p) > 4096
            if f.endswith(".ass") and not subs:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    subs = bool(THAI_LINE_RE.search(fh.read()))
    return [w for w, ok in (("Thai voice-over", voice), ("Thai subtitles", subs)) if not ok]


def case_on_cover(spec):
    return any(isinstance(c, dict) and c.get("shape") == "card" for c in spec.get("circles") or [])


def cut_words(texts):
    return next((t for t in texts if CUT_SHOT_RE.search(t) and not QUESTION_RE.search(t)), None)


def sticker_seconds(gfx):
    """Longest time one product sticker stays on the clip."""
    best = 0.0
    for st in gfx.get("image_stickers") or []:
        try:
            if st.get("image"):
                best = max(best, float(st["end"]) - float(st["start"]))
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    return best


def sticker_problem(gfx, footage=False):
    """kirby-switch2 12-26: read "DEFAULT on every clip", skipped it, and nothing refused («kirby ล่าสุดก็ไม่มีแผ่นเกมให้เห็นเลย»)."""
    s = sticker_seconds(gfx)
    if s >= STICKER_MIN_S:
        return None
    what = "product" if footage else "game case"
    have = f"its {what} sticker shows for {s:.1f} s only" if s else f"no moving {what} sticker on the clip"
    return (f"{have}: every 🎬 clip has one (`image_stickers` in gfx.json, {STICKER_MIN_S:.0f} s or more, then graphics_layer.py on the "
            "mastered file and `deliver --gfx gfx.json`; gameplay-clips/references/cover-sticker.md: cover crop, x / y, avoid zones). "
            "Only Fix's own words («ไม่ต้องใส่แผ่นเกม») leave it out")


def picture_print(path):
    """256-bit difference hash: survives a re-save or a resize, not another picture. None = not readable."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGBA")
            flat = Image.new("RGBA", im.size, (128, 128, 128, 255))
            flat.alpha_composite(im)
            px = flat.convert("L").resize((17, 16), Image.LANCZOS).tobytes()
    except Exception:  # noqa: BLE001 - PIL missing, half a file: this check must never be what stops a clip
        return None
    bits = 0
    for y in range(16):
        for x in range(16):
            bits = bits << 1 | (px[y * 17 + x] > px[y * 17 + x + 1])
    return f"{bits:064x}"


def spec_pictures(spec):
    return [p for p in [spec.get("hero"), *(c.get("image") for c in spec.get("circles") or [] if isinstance(c, dict))] if isinstance(p, str)]


def same_picture(a, b):
    return bool(a and b) and bin(int(a, 16) ^ int(b, 16)).count("1") <= SAME_BITS


def sticker_files(gfx, wd):
    return [os.path.join(wd or "", st["image"]) for st in gfx.get("image_stickers") or [] if isinstance(st, dict) and isinstance(st.get("image"), str)]


def title_words(name):
    """The words that tell one game from another: no bracket, platform or edition word."""
    return set(re.findall(r"[a-z0-9\u0e00-\u0e7f]+", re.sub(r"\([^)]*\)", " ", (name or "").lower()))) - GENERIC


def same_title(a, b):
    a, b = title_words(a), title_words(b)
    return bool(a and b) and (a <= b or b <= a)


def counts(report, gfx):
    """What the delivered clip carried, kept on the job: gfx.json and report.json go with the workdir."""
    n = {k: len(gfx[k]) for k in ("headlines", "stickers", "callouts", "badges", "image_stickers") if isinstance(gfx.get(k), list) and gfx[k]}
    if gfx.get("endcard"):
        n["endcard"] = 1
    for k in ("pills", "subs"):
        if report.get(k):
            n[k] = len(report[k])
    if report.get("insert3d"):
        n["insert3d"] = 1
    return n
