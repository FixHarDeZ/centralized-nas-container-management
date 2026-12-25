#!/usr/bin/env python3
"""One way to read a board's voice line. Stdlib only.

Review 2026-12-25: five boards of that day named the field `พูด:` where the template says `พากย์:`. Every reader looked for the one word, so the
length, particle, number, hook and 3D checks saw no voice at all and passed. `norm` makes the two words one for every reader; `unread` refuses
a board whose voice line nobody can read, so the next new word is a refusal and not a silent pass.

The word counts only as a field of its own (`— พูด: "…"`): a scene may say `พูดกับคนดู` and quote what somebody mutters.
"""
import re

SHOT_RE = re.compile(r"^\s*\d+\.\s*\[")
_SAID = re.compile(r"([—–-]\s*)(?:เสียง|บท)?พูด(?:ภาษา)?(?:ไทย)?\s*((?:\([^)]*\)\s*)?[:：])")
VO_RE = re.compile(r'พากย์[^"“\n]*["“]([^"”\n]+)["”]')
SILENT_RE = re.compile(r"ไม่มี(?:เสียง|บท)?(?:พูด|พากย์)|ไม่พูด|เงียบทั้งช็อต")
FIELD_RE = re.compile(r"[—–]\s*([^—–:：\"“”]{1,30}?)\s*[:：]\s*[\"“]([^\"”\n]{2,})[\"”]")
NOT_VOICE_RE = re.compile(r"พากย์|มือ|กราฟิก|กล้อง|สินค้า|ตัดต่อ|ซับ|สติกเกอร์|เอฟเฟกต์|เสียงประกอบ|headline|pill|sfx", re.I)
QUOTE_RE = re.compile(r'["“«]([^"“”«»\n]+)["”»]')


def norm(text):
    """The board with every voice field called พากย์."""
    return _SAID.sub(r"\1พากย์\2", text or "")


def shots(text):
    return [ln for ln in norm(text).splitlines() if SHOT_RE.match(ln)]


def voice(text):
    """Every spoken line of the board, the 3D insert's phrases included."""
    return [m.strip() for m in VO_RE.findall(norm(text))]


def drawn(text):
    """Every quoted word outside the voice: headlines, pills, sticker texts."""
    return [q.strip() for ln in norm(text).splitlines() for q in QUOTE_RE.findall(VO_RE.sub(" ", ln))]


def unread(text, mode=""):
    """-> [why] for shot lines whose voice no gate can read."""
    out = []
    for k, ln in enumerate(shots(text), 1):
        if VO_RE.search(ln):
            continue
        other = next((m for m in FIELD_RE.finditer(ln) if not NOT_VOICE_RE.search(m.group(1)) and len(re.findall(r"[ก-๙]", m.group(2))) >= 12), None)
        if other:
            out.append(f"shot {k}: the line under `{other.group(1).strip()}:` is no field the checks read; write it as `— พากย์: \"…\"`")
        elif mode == "presenter" and not SILENT_RE.search(ln):
            out.append(f"shot {k}: no `— พากย์: \"<the exact Thai line>\"` on the shot line itself (a shot without speech says `— (ไม่มีเสียงพูด)`)")
    return out
