"""What every delivered clip carries, checked by code instead of remembered (Fix 2026-12-26 «ช่วงนี้ทำคลิป shopee เหมือนทำงานพลาดบ่อยมาก ลืมนู่นลืมนี่»).

`deliver` refuses on these and `clipjob.py todo JOB` prints the same list before the post, so the list survives a context compaction
and IU learns it before the work, not from the refusal after it. clipjob.kit_items() runs them; this file holds the parts that need no job.
"""
import re

STICKER_MIN_S = 2.0          # a cover that flashes by is not «รูปสินค้าเป็น popup ขยับได้บนคลิป»
_THING = r"(?:สติ๊?กเกอร์|sticker|ปก(?:เกม)?|แผ่น(?:เกม)?|กล่องเกม|รูป(?:สินค้า|เกม)|กราฟิก|graphic|popup|ป๊อปอัพ)"
# «ไม่ต้องใส่แผ่นเกม», «ไม่เอาสติกเกอร์», «เอาแผ่นเกมออก»; «ทำไมไม่ใส่แผ่นเกม» is the complaint this gate comes from
NO_STICKER_RE = re.compile(rf"(?:ไม่ต้อง|ไม่เอา|อย่าใส่|อย่า(?:แปะ|มี))\s*(?:ใส่|แปะ|มี|ทำ|เอา)?\s*{_THING}|เอา\s*{_THING}\S{{0,10}}\s*ออก|"
                           rf"{_THING}\s*(?:ไม่ต้อง|ไม่เอา|เอาออก)", re.I)
QUESTION_RE = re.compile(r"หรอ|เหรอ|ไหม|มั้ย|ทำไม|\?")
# he cuts a shot himself: «ตัดช็อต 2 ออก», «เอาช็อตเดียวพอ», «ใช้แค่ช็อต 1»
CUT_SHOT_RE = re.compile(r"(?:ตัด|ข้าม|ทิ้ง|ไม่ต้อง(?:มี|ทำ|gen|เจน)?|ไม่เอา|ยกเลิก)\s*(?:ช็อต|ช๊อต|shot)|(?:ช็อต|ช๊อต|shot)\s*(?:เดียว|ที่\s*1|1)\s*(?:ก็)?(?:พอ|ได้|ไปเลย)|"
                         r"(?:ใช้|เอา|ทำ|ส่ง)\s*(?:แค่|แต่|เฉพาะ)\s*(?:ช็อต|ช๊อต|shot)", re.I)


def said_no_sticker(texts):
    return next((t for t in texts if NO_STICKER_RE.search(t) and not QUESTION_RE.search(t)), None)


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
