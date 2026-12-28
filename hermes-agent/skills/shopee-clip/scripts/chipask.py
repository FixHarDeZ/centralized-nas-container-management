#!/usr/bin/env python3
"""Nobody asks Fix to delete a picture from Flow's prompt box that chip_read.py did not see there. Pure rules, stdlib only.

chashu-hands-10s 2026-12-28, 10:50-11:27: three messages asked him to delete «รูปแนวตั้งที่ค้างในช่องพรอมต์». The box held no such picture (a thumbnail of
another job in the grid below it), he deleted two of his own. One rule for all four ways a line reaches him: send_status.py, `clipjob.py wait`, a clarify, the last reply.
"""
import glob
import json
import os
import re
import time

WORK = os.environ.get("CLIP_WORK_DIR", "/opt/data/clips/work")
FRESH_S = 15 * 60
OVERRIDE = "CHIP_ASK_OK"
PIC_RE = re.compile(r"รูป|ภาพ|ชิป|chip", re.I)
BOX_RE = re.compile(r"ช่อง\s*(?:พร[อ้็]{0,3}ม|prompt|ใส่คำสั่ง)|prompt\s*box|กล่อง\s*(?:พร[อ้็]{0,3}ม|prompt)", re.I)
DEL_RE = re.compile(r"ลบ|เอา[^\n]{0,30}ออก|ค้างอยู่|ค้างใน|ตกค้าง|กด\s*(?:x\b|✕|กากบาท)", re.I)
NEAR = 110           # letters on each side of «ช่องพรอมต์», on its own line: a long reply may talk of a picture and of a deleted file far apart


# what he is told once the box was read: nothing to do, nothing there, IU took it out. «ให้ไอยูเอาใบแนวตั้งออกแล้วกด…» (10:50) is a question, no report
DONE_RE = re.compile(r"[^\n]*(?:ไม่(?:จำเป็น)?ต้อง(?:ให้ฟิก)?\s*(?:ลบ|ทำอะไร|เอา[^\n]{0,20}ออก)(?![^\n]{0,8}สินค้า)|ไม่มีจริง|(?:เข้าใจ|อ่าน|ดู)ผิด)[^\n]*"
                     r"|ไม่(?:มี|เจอ|พบ|เห็น)\s*(?:รูป|ภาพ|ชิป|อะไร)[^\n,.]{0,24}?ค้าง(?:อยู่|ใน)?"
                     r"|(?<!ให้)ไอยู\s*(?:ได้)?(?:ลบ(?!ไม่)|เอา)[^\n]{0,60}?(?:ออก|ลบ|เรียบร้อย)?(?:ไป)?แล้ว", re.I)


def asks(text):
    """The words around «ช่องพรอมต์» that speak of a picture to delete, or None."""
    t = "\n".join(DONE_RE.sub(" ", ln) if BOX_RE.search(ln) else ln for ln in str(text or "").split("\n"))
    for m in BOX_RE.finditer(t):
        near = t[max(0, m.start() - NEAR):m.start()].rpartition("\n")[2] + m.group(0) + t[m.end():m.end() + NEAR].partition("\n")[0]
        if PIC_RE.search(near) and DEL_RE.search(near):
            return near
    return None


def seen_stray(now=None, work=None):
    """Did a fresh chip_read.py find a picture in the box that does not belong there?"""
    now = now or time.time()
    for p in glob.glob(os.path.join(work or WORK, "*", "chips*.json")):
        try:
            if now - os.path.getmtime(p) > FRESH_S:
                continue
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("reader") == "chip_read" and (d.get("doubled") or any(r.get("verdict") in ("WRONG", "no-match") for r in d.get("chips") or [])):
            return True
    return False


def problem(text, now=None, work=None):
    """-> why this line may not go to Fix, or None."""
    if os.environ.get(OVERRIDE) or not asks(text) or seen_stray(now, work):
        return None
    return ("this asks Fix to delete a picture from Flow's prompt box, and no chip_read.py of the last 15 minutes saw one in it. A picture that survives a reload is a "
            "thumbnail of the media grid (chashu 12-28: 37 minutes, and he deleted two pictures that were fine). Run flow-driver scripts/chip_read.py --expect <ref> "
            "--out <workdir>/chipsK.json: `in_box` is the truth, go on by it without him. A real stray: remove it yourself with its cancel icon (hover, real click), read again. "
            f"Only when that failed twice ask him, with that file on disk ({OVERRIDE}=1 = you checked another way)")
