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
# the quote belongs to the พากย์ field itself: «พากย์: (ไม่มีเสียงพูด) — … headline "ซ็อกเก็ต AM5"» was read as a voice line (3 silent boards, 12-29)
VO_RE = re.compile(r'พากย์[^"“\n—–]*["“]([^"”\n]+)["”]')
SILENT_RE = re.compile(r"ไม่มี(?:เสียง|บท)?(?:พูด|พากย์)|ไม่พูด|เงียบทั้งช็อต")
FIELD_RE = re.compile(r"[—–]\s*([^—–:：\"“”]{1,30}?)\s*[:：]\s*[\"“]([^\"”\n]{2,})[\"”]")
NOT_VOICE_RE = re.compile(r"พากย์|มือ|กราฟิก|กล้อง|สินค้า|ตัดต่อ|ซับ|สติกเกอร์|เอฟเฟกต์|เสียงประกอบ|headline|pill|sfx", re.I)
INSERT_RE = re.compile(r"\s*(?:🧊(?!\s*❓)|พากย์\s*(?:ช่วง|ท่อน)?\s*3\s*D)", re.I)
QUOTE_RE = re.compile(r'["“«]([^"“”«»\n]+)["”»]')


def norm(text):
    """The board with every voice field called พากย์."""
    return _SAID.sub(r"\1พากย์\2", text or "")


def shots(text):
    return [ln for ln in norm(text).splitlines() if SHOT_RE.match(ln)]


def insert(text):
    """The phrases over the 3D insert: every quote after พากย์ on the 🧊 line, or on a `พากย์ช่วง 3D:` line of its own."""
    fields = [m.group(1) for ln in norm(text).splitlines() if INSERT_RE.match(ln) and (m := re.search(r"พากย์[^\"“\n]*[:：](.*)$", ln))]
    return [q.strip() for f in fields for q in QUOTE_RE.findall(f)]


def voice(text):
    """Every spoken line of the board, the 3D insert's phrases included (once: 🧑 has them inside a line of her own)."""
    own = [m.strip() for ln in norm(text).splitlines() if not INSERT_RE.match(ln) for m in VO_RE.findall(ln)]
    return own + [p for p in insert(text) if not any(p in ln for ln in own)]


def silent(text):
    """A board with shot lines and no spoken line on any of them. The 3D insert's own phrases are no voice of a shot."""
    lines = shots(text)
    return bool(lines) and not any(VO_RE.search(ln) for ln in lines)


def drawn(text):
    """Every quoted word outside the voice: headlines, pills, sticker texts."""
    said = insert(text)
    return [q.strip() for ln in norm(text).splitlines() for q in QUOTE_RE.findall(VO_RE.sub(" ", ln)) if not (INSERT_RE.match(ln) and q.strip() in said)]


PILL_FIELD_RE = re.compile(r"กราฟิก\s*[:：]\s*([^—\n]*)")
PILL_NO_RE = re.compile(r"^\s*\d\s*[-.)]\s*")


def pills(text):
    """The quoted pills of the กราฟิก fields that a build can draw (English, 2 words at most), in order."""
    out = []
    for field in PILL_FIELD_RE.findall(norm(text)):
        for part in re.split(r"\b(?=(?:pill|headline)\b)|(?=สติกเกอร์)", field, flags=re.I):
            if re.match(r"pill\b", part, re.I):
                out += [q.strip() for q in QUOTE_RE.findall(part) if q.strip().isascii() and len(q.split()) <= 2]
    return list(dict.fromkeys(out))


def pills_lost(text, drawn_texts):
    """-> the board's pills that are in none of `drawn_texts`. Its number may go (`1-VYLON FLEX` = `VYLON FLEX`), the words may not. adda-butterbear-slipper
    2026-12-28: 3-SIZE 4-7 became «Slip On» one slot later, and the size she names was nowhere; 9 of 11 clips with pills on the board had lost one."""
    flat = lambda t: re.sub(r"[\W_]+", "", PILL_NO_RE.sub("", str(t or ""))).lower()                 # noqa: E731
    seen = [flat(t) for t in drawn_texts]
    return [p for p in pills(text) if flat(p) and not any(flat(p) in t for t in seen)]


def pills_why(lost, where):
    return (f"pill(s) of the board Fix passed that are not on the clip: {', '.join('«' + p + '»' for p in lost)}. Put them in {where} as written, at the moment they "
            "are said (no room beside her head = the script moves it by itself). PILL_OK=1 only when Fix dropped them or approved a shot whose own burned-in banners stay")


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
