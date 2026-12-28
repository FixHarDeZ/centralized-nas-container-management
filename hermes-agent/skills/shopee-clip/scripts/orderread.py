#!/usr/bin/env python3
"""What Fix's order already says: the mode, the cast, the length, the model, who runs Flow. Stdlib only.

12-14: "ทำคลิป shopee 8 วิ ตัวละครผู้หญิง ฉากร้านขายคอม" was answered with "โหมดไหนดี?" on 3 of 4 evening orders, 5-10 min
each. His order = "ลองดู <title> ในราคา ฿… ที่ Shopee <link> ทำคลิป shopee <what he wants>": only the words after the
link are his; the title sells "gameplay mouse" and "มีดมือ" too.

  read(text) -> {"mode", "cast", "seconds", "model", "driver", "conflict", "twin", "folk"} with only the keys he named

🎬 footage + 🧑 presenter in one order (Fix 2026-12-21: «ทำคลิปแบบ footage กับ presenter พร้อมกันจากที่สั่งงานทีเดียว») = two
clips, not a conflict: mode = presenter (its board goes first), twin = gameplay (clipjob.py makes the second job).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orderact  # noqa: E402
import showrule  # noqa: E402

LINK_RE = re.compile(r"https?://\S*?shopee\S*?(?=ทำคลิป|\s|$)", re.I)
IMG_RE = re.compile(r"@image:\S+|\[The user sent an image[^\]]*\]?|\[If you need a closer look[^\]]*\]?")
MODES = {
    "gameplay": re.compile(r"gameplay|footage|ฟุตเ[ทต][จซ]?|คลิปทางการ", re.I),
    "presenter": re.compile(r"presenter|พรีเซ[็]?น(?:เตอร์|ต์)|ตัวละคร|\bpresent\b", re.I),
    "hands": re.compile(r"คลิปมือ|โหมดมือ|มือ\s*\+\s*สินค้า|(?:เห็น)?(?:แค่|แต่)มือ|ไม่เห็นหน้า", re.I),
    "product": re.compile(r"graphic\s*ล้วน|ไม่มีคน|ภาพสินค้าล้วน", re.I),
}
# "graphic ล้วน present แบบอลังการ": present is the verb there (baseus, remax 12-19: asked for a mode, answered 📦 twice)
CAST_RE = re.compile(r"presenter|พรีเซ[็]?น(?:เตอร์|ต์)|ตัวละคร", re.I)
# two clips need the noun itself: "gameplay ตัวละครหญิง" can be the game's own hero, "footage พรีเซนต์" the verb
TWIN_RE = re.compile(r"presenter|พรีเซ[็]?นเตอร์", re.I)
FAMILY_RE = re.compile(r"แม่\s*(?:\+|กับ|และ)?\s*ลูก")
CHILD_RE = re.compile(r"เด็ก|ลูก(?!ค้า|บล็?อก|เต๋า|กลิ้ง|บิด)|ขวบ")
# Fix 2026-12-28: the บ้านๆ faces run only when he says so; "ฉากบ้านๆ" / "ของใช้ในบ้าน" is a set, not the cast
FOLK_RE = re.compile(r"(?:ตัวละคร|พรีเซ[็]?น(?:เตอร์|ต์)|presenter|คน|ผู้ชาย|ผู้หญิง|ชาย|หญิง|น้อง|หน้าตา|ลุง|ป้า)"
                     r"(?:(?!ฉาก|สถานที่)[^\n]){0,16}?(?:แนว|แบบ)?\s*บ้าน\s*(?:ๆ|บ้าน)", re.I)
SECS_RE = re.compile(r"(\d{1,2})\s*(?:วิ|วินาที|s\b|sec)", re.I)
# "omni" = the 720p render, only when he writes 720; a plain "omni" = 360p + Flow's free upscale (Fix 2026-12-19)
MODEL = (("omni", re.compile(r"omni[^\n]{0,12}720|720\s*p?[^\n]{0,12}omni", re.I)), ("omni360", re.compile(r"omni|360\s*p", re.I)),
         ("lite", re.compile(r"\blite\b|veo", re.I)))


def tail(text):
    """Fix's own words: after the basket link, else after "ทำคลิป", else the whole message."""
    t = IMG_RE.sub(" ", text or "")
    hits = list(LINK_RE.finditer(t))
    if hits and t[hits[-1].end():].strip():
        return t[hits[-1].end():].strip()
    i = t.find("ทำคลิป")
    return t[i:].strip() if i >= 0 else ("" if hits else t.strip())


def read(text):
    t = tail(text)
    out = {}
    got = [m for m, rx in MODES.items() if rx.search(t)]
    if set(got) == {"presenter", "product"} and not CAST_RE.search(t):
        got = ["product"]
    if set(got) == {"gameplay", "presenter"} and TWIN_RE.search(t) and not FAMILY_RE.search(t) and not CHILD_RE.search(t):
        out.update(mode="presenter", twin="gameplay")
    elif FAMILY_RE.search(t) and not set(got) - {"presenter"}:
        out.update(mode="presenter", cast="family")
    elif len(got) > 1:
        out["conflict"] = got
    elif got and not (got != ["gameplay"] and CHILD_RE.search(t)):     # a child in the clip is a cast he must name
        out["mode"] = got[0]
    if FOLK_RE.search(t):
        man, woman = "ชาย" in t or "ลุง" in t, "หญิง" in t or "ป้า" in t
        out["folk"] = "any" if man == woman else "male" if man else "female"
    m = SECS_RE.search(t)
    if m and 3 <= int(m.group(1)) <= 60:
        out["seconds"] = int(m.group(1))
    for name, rx in MODEL:
        if rx.search(t):
            out["model"] = name
            break
    if show := showrule.asked(t):
        out["show"] = show
    if acts := orderact.asked(t):
        out["acts"] = acts
    return out


if __name__ == "__main__":
    print(json.dumps(read(sys.stdin.read()), ensure_ascii=False))
