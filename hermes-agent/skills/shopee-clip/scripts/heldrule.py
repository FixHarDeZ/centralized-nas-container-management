#!/usr/bin/env python3
"""One thing is in one place: in her hand, or standing in the set. Pure rules, stdlib only. 🧑 only.

niuyean-inflatable-sofa 2026-12-27: the set said the small black air pump is `arranged neatly on the rug`, the hands said `right = holds the small
black electric air pump`, the next beat pointed at the `air pump beside it`. Flow drew two pumps. dr-walker the same day: the shoes are on both
feet and `left = holds the shoe midsole toward camera` (footrule keeps footwear out of her hands).

Picked up or put down in an action = one thing that moves, no problem. ✋ and 📦 put things down all the time: not checked.
"""
import re

import boardread

OVERRIDE = "HELD_OK"
SIDE_RE = re.compile(r"\b(?:left|right|both)(?:\s+hands?)?\s*[=:]\s*([^;]+)", re.I)
HOLD_RE = re.compile(r"\b(?:holds?|holding|carries|carrying|grips?|gripping)\s+(?:up\s+)?(?:the|a|an|her|his|one)?\s*([a-z][a-z0-9 \-]*)", re.I)
STOP_RE = re.compile(r"\b(?:beside|toward|towards|upright|closer|in|at|on|by|up|near|with|from|to|against|steady|tilted|and|while|facing|close|above|below|next|of)\b.*", re.I)
# an edge of a thing that stands there is touched, not carried
PART_RE = re.compile(r"\b(?:edge|edges|side|sides|rim|rims|handle|pole|corner|leg|frame|strap|door|lid|cap|finger|fingers|hand)\b", re.I)
PLACED = (r"[^.;]{0,40}?\b(?:arranged|placed|lying|lies|laid|sits|sitting|stands|standing|resting|rests|set up|displayed)\b|"
          r"[^.;,]{0,12}?\b(?:on|upon)\s+the\s+(?:\w+\s+){0,3}(?:rug|floor|table|desk|counter|shelf|ground|grass|sofa|bed|mat)\b|\s+beside\s+(?:it|her|him)\s*(?=[.,;]|$)")
MOVED = r"\b(?:picks?|picking|takes?|taking|lifts?|lifting|grabs?|sets?|setting|puts?|putting|places|placing|lays?|laying|lowers?)\b[^.;]{0,60}?"
# Thai board
TH_HOLD_RE = re.compile(r"(?:ซ้าย|ขวา|สองมือ|ทั้งสองมือ)\s*[^/·—\n]{0,40}?ถือ\s*([ก-๙A-Za-z][^/·—→\n]*)")
TH_CUT_RE = re.compile(r"(?:แล้ว|ไว้|ขึ้น|โชว์|หัน|เข้า|ให้|ระดับ|ข้าง|ใกล้|เอียง|ตลอด|จน|ตาม|ด้วย|ขนาด).*")
TH_PLACED = r"[^—\n]{0,24}?(?:ไว้บน|วางอยู่|วางตั้ง|ตั้งอยู่|วางไว้|อยู่บน(?:พื้น|พรม|โต๊ะ|ชั้น))"
TH_MOVED_RE = re.compile(r"หยิบ|วางลง|วาง[^—\n]{0,20}ลง|ยกขึ้นจาก|เก็บลง|คว้า")
TH_MIN = 6


def head(words):
    """The last two content words of what the hand holds: `small black electric air pump` -> `air pump`."""
    ws = re.findall(r"[a-z0-9\-]+", STOP_RE.sub("", words.lower()))
    return " ".join(ws[-2:]) if len(ws) >= 2 else ""


def spec_problems(spec):
    out = []
    for k, s in enumerate(spec.get("shots") or [], 1):
        rows = [x for r in s.get("hands") or [] for x in SIDE_RE.findall(str(r))]
        acts = [str(a) for a in s.get("actions") or []]
        seen = set()
        for m in (m for x in rows for m in HOLD_RE.finditer(x)):
            thing = head(m.group(1))
            if not thing or thing in seen or PART_RE.search(m.group(1)):
                continue
            seen.add(thing)
            rx = re.escape(thing) + r"s?\b"
            if any(re.search(MOVED + rx, a, re.I) for a in acts):
                continue
            for where, text in [("`set`", str(spec.get("set") or "")), *((f"action {i}", a) for i, a in enumerate(acts, 1))]:
                if p := re.search(rx + "(?:" + PLACED + ")", text, re.I):
                    out.append(f"shot {k}: a hand holds the {thing} and {where} has it standing there («{' '.join(p.group(0).split())[:70]}»)")
                    break
    return [_why(out)] if out else []


def board_problems(text):
    out = []
    for k, ln in enumerate(boardread.shots(text), 1):
        ln = boardread.VO_RE.sub(" ", ln)
        hands = " / ".join(re.findall(r"มือ\s*:([^·—\n]*)", ln))
        scene = re.sub(r"มือ\s*:[^·—\n]*", " ", re.sub(r"(?:กราฟิก|กล้อง)\s*:[^—\n]*", " ", ln))
        for m in TH_HOLD_RE.finditer(hands):
            thing = TH_CUT_RE.sub("", m.group(1)).strip()
            if len(thing) < TH_MIN or TH_MOVED_RE.search(scene) or TH_MOVED_RE.search(hands):
                continue
            if p := re.search(re.escape(thing) + TH_PLACED, scene):
                out.append(f"shot {k}: มือ holds «{thing}» and the scene has it standing there («{p.group(0)[:60]}»)")
                break
    return [_why(out)] if out else []


def _why(out):
    return ("one thing in two places: " + "; ".join(out) + ". Flow draws two of them (niuyean-inflatable-sofa 12-27: a pump in her hand and one on the rug). "
            "Keep it in one place for the whole shot: in the set with a free hand that points at it, or in the hand and out of `set`. "
            f"{OVERRIDE}=1 only when the product really is two of them")
