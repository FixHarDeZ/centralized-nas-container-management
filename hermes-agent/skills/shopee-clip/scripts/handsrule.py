#!/usr/bin/env python3
"""Every 🧑 / ✋ beat must be physically possible: two hands, nothing floating (Fix 2026-12-01).

yuedpao-cardigan-2026: the board had her hold the mint and the cream cardigan one per hand, then point at
and stroke the buttons of the one she wore (= a third arm), and end pointing down while saying the link
line with nothing said about the two garments (= they float). Fix caught it reading the 📝 pack. Flow
renders an impossible beat literally: an arm grows, or the product hangs in the air.

So every presenter / hands shot prompt carries a hand ledger the agent writes beat by beat, and this file
checks it before credits or Fix's time are spent (clipjob.py pack / reserve):

  HANDS AND LIMBS: exactly TWO arms and TWO hands in every frame, never a third arm or an extra hand;
  nothing floats in mid-air — every product is worn, held in a hand or resting on a surface.
  Beat 1 hands: left = holds the cream cardigan hanger; right = holds the mint cardigan hanger; products = brown cardigan worn, mint cardigan in right, cream cardigan in left
  Beat 2 hands: left = holds both hangers; right = free, points at the neckline; products = brown cardigan worn, mint cardigan in left, cream cardigan in left

Rules: one `Beat N hands:` row per numbered action (1..N); each row names left, right and products; a hand
that holds something does not also point / touch / stroke something else; a product said to be in a hand
needs that hand holding; a left / right row speaks of its own hand only (never `both hands`); every product has a
place (worn / in left / in right / in both / on <surface>);
a product listed in one beat is listed in every later beat (nothing vanishes mid-clip). Stdlib only.

  handsrule.py shot1.txt        # exit 1 + the reasons, or "ok"
"""
import re
import sys

HEADER = re.compile(r"HANDS AND LIMBS", re.I)
TWO_HANDS = re.compile(r"\btwo hands\b|\b2 hands\b|มือ\s*2\s*ข้าง|สองมือ", re.I)
ROW = re.compile(r"^\s*Beat\s+(\d+)\s+hands\s*:\s*(.+?)\s*$", re.I | re.M)
ACTION = re.compile(r"^\s*(\d+)\.\s+\S", re.M)
FIELD = re.compile(r"^\s*(left|right|products?)\s*[=:]\s*(.*)$", re.I | re.S)

ABSENT = re.compile(r"^(none|no hands?|out of frame|not in frame|ไม่มี|นอกเฟรม)\b", re.I)
FREE = re.compile(r"^(free|empty|ว่าง)\b", re.I)
HOLDS = re.compile(r"\b(holds?|holding|grips?|gripping|carries|carrying|clutches)\b|ถือ|จับ", re.I)
# a gesture AT something else: a hand busy holding cannot also do these
GESTURE = re.compile(r"\b(points?|pointing|touch(es|ing)?|taps?|tapping|strokes?|stroking|waves?|waving|"
                     r"thumbs?[- ]up|runs? (her|his|the)?\s*(hand|fingers?)|rubs?|pats?|caress(es)?)\b|ชี้|แตะ|ลูบ|โบก",
                     re.I)

WORN = re.compile(r"\b(worn|wears|wearing|on (her|his) (body|head|face|wrist|feet|ear|ears|neck|shoulders?))\b|ใส่อยู่|สวม",
                  re.I)
IN_HAND = re.compile(r"\bin (her |his |the )?(left|right|both)( hands?)?\b|มือ(ซ้าย|ขวา|ทั้งสอง)", re.I)
SURFACE = re.compile(r"\b(on|inside|in|into|under|against|hangs? on|hanging on|stands? on|rests? on|lies on)\s+"
                     r"(the|a|an|its|her|his)?\s*\w+|บน|ใน|แขวน", re.I)
AIR = re.compile(r"\bmid[- ]?air\b|\bfloat(s|ing)?\b|\bin the air\b|ลอย", re.I)
NO_SIDE = re.compile(r"\bin (her|his|the|one|a) hand\b|\bin hand\b", re.I)
# hanze-uv35 2026-12-25: `left = holding the cabinet's left side with both hands already up; right = holding the cabinet's right side` =
# three hands, and Flow drew three. The only such row of 445.
BOTH_IN_ROW = re.compile(r"\b(?:both|two)\s+hands\b|สองมือ|มือทั้งสอง", re.I)
SELF = {"it", "its", "them", "their", "with"}     # "strokes it across her cheek", "points it at the car"
ARTICLES = re.compile(r"\b(the|a|an|her|his|its|one)\b", re.I)


def _side(v):
    v = v.strip()
    if ABSENT.match(v):
        return "absent"
    if FREE.match(v):
        return "free"
    if HOLDS.search(v):
        return "holds"
    return "free"           # a bare gesture ("points down") = a free hand doing it


def _aimed_elsewhere(v):
    """A holding hand's gesture -> its text when it targets something OTHER than the held item, else ''.
    'holds the brush and strokes it across her cheek' / 'touches the brush to her cheek' operate the held item;
    'holds the mint hanger and points at the buttons' needs a third hand."""
    held = set(_name(re.split(r"\band\b|,", HOLDS.split(v, 1)[-1])[0]).split()) if HOLDS.search(v) else set()
    for m in GESTURE.finditer(v):
        raw = v[m.end():].lower().split()[:1]
        nxt = _name(v[m.end():]).split()[:1]
        if (raw and raw[0].strip(",.") in SELF) or (nxt and nxt[0] in held):
            continue
        return m.group(0)
    return ""


def _place(entry):
    """-> (item name, place) where place is worn / left / right / both / surface / None."""
    e = entry.strip()
    if AIR.search(e) or NO_SIDE.search(e):
        return _name((AIR.split(e)[0] if AIR.search(e) else NO_SIDE.split(e)[0])), None
    m = IN_HAND.search(e)
    if m:
        side = (m.group(2) or {"ซ้าย": "left", "ขวา": "right", "ทั้งสอง": "both"}.get(m.group(4), "")).lower()
        return _name(e[:m.start()]), side
    m = WORN.search(e)
    if m:
        return _name(e[:m.start()]), "worn"
    m = SURFACE.search(e)
    if m:
        return _name(e[:m.start()]), "surface"
    return _name(e), None


def _name(s):
    return " ".join(ARTICLES.sub(" ", s.lower()).replace("-", " ").split())


def rows(text):
    out = []
    for m in ROW.finditer(text):
        fields = {}
        for part in m.group(2).split(";"):
            f = FIELD.match(part)
            if f:
                key = f.group(1).lower().rstrip("s")
                fields["product" if key == "product" else key] = f.group(2).strip()
        out.append((int(m.group(1)), fields))
    return out


def problems(text):
    """-> list of reasons (empty = ok)."""
    why = []
    if not HEADER.search(text) or not TWO_HANDS.search(text):
        why.append("no 'HANDS AND LIMBS' block saying exactly TWO arms and TWO hands, nothing floating "
                   "(templates/clip-prompt.md → Hands ledger)")
    rs = rows(text)
    actions = [int(a) for a in ACTION.findall(text)]
    if not rs:
        why.append("no 'Beat N hands: left = …; right = …; products = …' row — write one per numbered action")
        return why
    nums = [n for n, _ in rs]
    want = list(range(1, (max(actions) if actions else len(rs)) + 1))
    if nums != want:
        why.append(f"hand rows are beats {nums}, the numbered actions are {want} — one row per action, in order")
    prev_items = None
    for n, f in rs:
        miss = [k for k in ("left", "right", "product") if not f.get(k)]
        if miss:
            why.append(f"beat {n}: missing {', '.join(miss)}")
            continue
        side = {"left": _side(f["left"]), "right": _side(f["right"])}
        for s in ("left", "right"):
            if m := BOTH_IN_ROW.search(f[s]):
                why.append(f"beat {n}: the {s} row says '{m.group(0)}' — with the other row that is three hands, and Flow draws three; the row "
                           f"is the {s} hand alone ('{s} = holds the <product> by its {s} side')")
            g = _aimed_elsewhere(f[s]) if side[s] == "holds" else ""
            if g:
                why.append(f"beat {n}: the {s} hand holds something AND {g} at something else — a busy hand "
                           "cannot point/touch too; free it first (move the item into the other hand or set it down "
                           "on a surface) or this renders a third arm. Operating the held item is fine: write "
                           "'<verb> it …' / '<verb> the <held item> …'")
        items = {}
        for entry in [e for e in re.split(r",|、", f["product"]) if e.strip()]:
            name, place = _place(entry)
            if place is None:
                why.append(f"beat {n}: '{entry.strip()}' has no place — say worn / in left / in right / in both / "
                           "on <surface> ('in her hand' = which one?); a product with none floats")
                continue
            items[name] = place
            need = ["left", "right"] if place == "both" else [place] if place in ("left", "right") else []
            for s in need:
                if side[s] != "holds":
                    why.append(f"beat {n}: '{name}' is in the {s} hand but that hand is {side[s]} "
                               f"('{f[s]}') — a product with no hand under it floats")
        if prev_items is not None:
            gone = [i for i in prev_items if i not in items]
            if gone:
                why.append(f"beat {n}: {', '.join(gone)} listed in beat {n - 1} but not here — where did it go? keep "
                           "it in a hand or put it 'on <surface>' (same item name every beat)")
        prev_items = items or prev_items
    return why


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as fh:
        found = problems(fh.read())
    if found:
        sys.exit("\n".join(found))
    print("ok")
