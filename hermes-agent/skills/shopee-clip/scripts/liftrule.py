#!/usr/bin/env python3
"""No lift off a spot where more of the same kind of product is on show (Fix 2026-12-14).

"ตอนยกที่ตำแหน่งวางไม่หายไป หรือตอนแรกไม่มีวางอยู่ พอยกออกมาเครื่องโผล่มาเอง": acer-aspire-lite-15 and both takes of
msi-crosshair-a16-hx had her lift the laptop off a shop shelf of laptops. 3 of 3 takes left a laptop on the spot she
lifted it from (a different one in its place, or the old base still there while an open one appeared in her hands).
The prompts already said "ONE laptop only … never duplicated" while the SET line put laptops on the same shelf: the
model follows the set. dell-ds14-linen, same prompt the same morning, came back clean, and it is the one take where
Flow happened to draw a BARE counter under the laptop. Lifts off a bare surface are 3 of 3 clean (dell, zper's tool
case, a tissue box), and the ~45 other presenter jobs since 12-05 start with the product in hand: none did this.

So: the product is in hand from the first frame, or it is lifted off a spot that holds only this one.

A laptop's lid (Fix 2026-12-14, acer-butterbear-al14: "ปรับ prompt ให้เปิดจอไว้ให้ดูไว้เลยได้ไหมเพราะหลังเครื่อง gen ออกมาเพี้ยนตลอดเลย"):
the only reference was the open front, the prompt began with the lid closed, so Flow invented the back of the lid on
every take. His take of the open-from-the-start prompt came back clean. So: lid open, screen to the camera, first frame
to last, unless a reference photo shows the closed lid (LID_OK=1).

  python3 liftrule.py spec <shots.json>      # exit 1 + the hits
  python3 liftrule.py board <board.txt>      # the same for the board's Thai shot lines
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handsrule  # noqa: E402

OVERRIDE = "LIFT_OK"
LID_OVERRIDE = "LID_OK"
LAPTOP_RE = re.compile(r"\b(?:laptop|chromebook|macbook|ultrabook|notebook(?= computer))s?\b|โน[้๊]?ตบุ[๊้]?[กค]|แล็ปท็อป", re.I)
LID_RE = re.compile(
    r"\b(?:closed|shut|folded)\b|\b(?:opens|opening|closes|closing|unfolds?)\b[^.;]{0,30}\b(?:lid|laptop|screen|it)\b|"
    r"\b(?:lifts?|raises?|flips?)\s+(?:up\s+)?(?:the|its)\s+(?:lid|screen)\b|\blid\s+up\b|"
    r"\b(?:back|rear|outside)\s+of\s+(?:the|its)\s+(?:lid|laptop|screen)\b|\blid'?s?\s+(?:back|logo)\b", re.I)
BOARD_LID_RE = re.compile(r"เปิดฝา|ปิดฝา|กางจอ|พับจอ|พับเครื่อง|เปิดเครื่องออก|เปิดจอ(?!ไว้|อยู่|ค้าง|ตั้งแต่)|ฝาหลัง|หลังเครื่อง|หลังจอ")
BOARD_LID_OPEN_RE = re.compile(r"(?:เปิดฝา|กางจอ)(?:จอ)?(?:ไว้|อยู่|ค้าง|ตั้งแต่)")
IN_HAND = ("left", "right", "both")
# lifted off / taken from a named surface (the ledger's surface -> hand step is the other sign)
PICKUP_RE = re.compile(
    r"\b(?:lift|pick|take|grab|rais|pull)\w*\b[^.;]{0,70}?\b(?:off|from)\b[^.;]{0,30}?"
    r"\b(?:shelf|shelves|counter(?:top)?|table(?:top)?|display|rack|stand|desk|bench|workbench|showcase)\b", re.I)
# one product, several names: a "notebook" lifted in a shop of "laptops" is the same case
SAME_KIND = (("laptop", "notebook", "computer"), ("phone", "smartphone", "handset"), ("shoe", "sneaker"))
FURNITURE = {"shelf", "rack", "stand", "table", "counter", "door", "desk"}    # the set's own furniture, not stock
BOARD_SHOT_RE = re.compile(r"^\s*(\d+)\.\s*\[")
BOARD_LIFT_RE = re.compile(r"หยิบ|คว้า|ยก[^→—]{0,40}(?:จาก|ออกจาก)\s*(?:ชั้น|โต๊ะ|เคาน์เตอร์|แผง|ราว|ตู้)")
BOARD_STOCK_RE = re.compile(
    r"ร้านขาย[ก-๙]*|ร้านคอม[ก-๙]*|ร้านมือถือ|ชั้น(?:วาง|โชว์|ขาย)?\s*(?:สินค้า|โน[้๊]?ตบุ[๊้]?[กค]|แล็ปท็อป|คอม|มือถือ|เคส|"
    r"รองเท้า|กระเป๋า|เสื้อ|หูฟัง)|ชั้นโชว์|ตู้โชว์|แผงขาย|ราวแขวนเสื้อ|ราวเสื้อ")
BOARD_BARE_RE = re.compile(r"โล่ง|มี(?:แค่|เพียง)|(?:เครื่อง|ชิ้น|อัน|ตัว|ใบ)เดียว")        # the spot holds only this one


def _plurals(noun):
    if re.search(r"(?:s|x|z|ch|sh)$", noun):
        return noun + "es"
    if re.search(r"[^aeiou]y$", noun):
        return noun[:-1] + "ies"
    return noun + "s"


def kinds(item):
    """'silver dell laptop' -> ('laptop', 'notebook', 'computer'); () = the item itself is plural / furniture."""
    words = re.findall(r"[a-z]+", item.lower())
    noun = words[-1] if words else ""
    if len(noun) < 3 or noun in FURNITURE or (noun.endswith("s") and not noun.endswith("ss")):
        return ()
    return next((g for g in SAME_KIND if noun in g), (noun,))


def stock(spec, shot, item):
    """Where the set or the actions put MORE of this kind of product -> the matched words, or ''."""
    ks = kinds(item)
    if not ks:
        return ""
    many = "|".join(re.escape(_plurals(k)) for k in ks)
    one = "|".join(re.escape(k) for k in ks)
    for text, rx in [(str(spec.get("set") or ""), rf"(?:[\w'-]+\s+){{0,3}}\b(?:{many})\b")] + [
            (str(a), rf"\b(?:rows?|lines?|shel(?:f|ves)|racks?|walls?|displays?)\b[^.;,]{{0,30}}\b(?:{many})\b|"
                     rf"(?<!no )\b(?:other|another|old|older)\b[^.;,]{{0,30}}\b(?:{one}|{many})\b")
            for a in shot.get("actions") or []]:
        m = re.search(rx, text, re.I)
        if m:
            return m.group(0).strip()
    return ""


def lifts(shot):
    """Items that go from no hand into a hand inside the shot -> [(beat, item)]."""
    acts = [str(a) for a in shot.get("actions") or []]
    seen, out = {}, []
    for i, row in enumerate(shot.get("hands") or [], 1):
        prod = next((f.get("product") or "" for _, f in handsrule.rows(f"Beat {i} hands: {row}")), "")
        for entry in (e for e in re.split(r",|、", prod) if e.strip()):
            item, place = handsrule._place(entry)
            first = item not in seen
            act = acts[i - 1] if i <= len(acts) else ""
            if place in IN_HAND and seen.get(item) not in IN_HAND + ("worn",) and (
                    (first and i > 1) or not first or PICKUP_RE.search(act)):
                out.append((i, item))
            seen[item] = place
    return out


def spec_hits(spec):
    """-> [(shot, beat, item, stock words)]"""
    res = []
    for k, shot in enumerate(spec.get("shots") or [], 1):
        for beat, item in lifts(shot):
            words = stock(spec, shot, item)
            if words:
                res.append((k, beat, item, words))
    return res


def spec_why(spec):
    """The refusal text, or ''. The safe wording leads: it is what the clean jobs wrote."""
    h = spec_hits(spec)
    if not h:
        return ""
    item = h[0][2]
    return ("; ".join(f'shot {k} beat {b} lifts the {i} off its spot while more of the same are on show ("{w}")'
                      for k, b, i, w in h)
            + " — Flow refills the empty spot, or the product pops up in her hand (3 of 4 laptop takes 12-14; \"never "
              "duplicated\" did not help). Write it in her hands from the FIRST frame: beat 1 `she already holds the "
            + item + " in her left hand`, its row `products = the " + item + " in left`, lid / cap already open, and no "
              "pick-up beat; the customer's problem is her face and the line, never an old one on the shelf. The clip "
              "needs the lift: a bare counter with only this one on it, nothing of its kind in `set` or the actions "
              f"(clip-prompt.md → Lifting the product). Fix asked for that very set: {OVERRIDE}=1")


def board_hits(text):
    """Thai board shot lines (scene part only, before '— พากย์') that pick the product up among its kind."""
    res = []
    for ln in text.splitlines():
        m = BOARD_SHOT_RE.match(ln)
        if not m:
            continue
        scene = re.split(r"—\s*พากย์", ln, 1)[0]
        up, many = BOARD_LIFT_RE.search(scene), BOARD_STOCK_RE.search(scene)
        if up and many and not BOARD_BARE_RE.search(scene):
            res.append((int(m.group(1)), up.group(0).strip(), many.group(0).strip()))
    return res


def board_why(text):
    h = board_hits(text)
    if not h:
        return ""
    return ("; ".join(f'shot line {n} picks the product up ("{u}") in a set full of its kind ("{w}")' for n, u, w in h)
            + " — Flow refills the spot it left, or the product pops up in her hand (3 of 4 laptop takes 12-14). Write "
              "the shot line with the product in her hands from the start: `ถือ<สินค้า>ไว้ในมือตั้งแต่ต้นคลิป ทำหน้าลังเลถามคนดู "
              "→ หันจอ/พลิกโชว์ → ยิ้ม`, and `มือ:` = `ซ้าย ถือ<สินค้า>` from the first beat; the clip needs the lift = "
              "`เคาน์เตอร์โล่ง มีเครื่องเดียว` as the scene (templates/storyboard.md → Hand plan). "
              f"Fix asked for the pick-up in that very set: {OVERRIDE}=1")


def lid_why(spec):
    """A laptop that is closed, opened or shown from behind in the shot -> the refusal text, or ''."""
    if not LAPTOP_RE.search(" ".join([str(x) for x in spec.get("product") or []] + [str(spec.get("pitch") or "")]
                                     + [str(a) for s in spec.get("shots") or [] for a in s.get("actions") or []])):
        return ""
    hit = [(k, m.group(0)) for k, s in enumerate(spec.get("shots") or [], 1)
           for t in (s.get("actions") or []) + (s.get("hands") or []) if (m := LID_RE.search(str(t)))]
    if not hit:
        return ""
    return ("; ".join(f'shot {k}: "{w}"' for k, w in hit[:4])
            + " — the laptop's lid is closed, opened or seen from behind, and Flow draws the back of the lid from nothing "
              "(acer-butterbear-al14 12-14). Write the lid ALREADY OPEN, the screen to the camera, from the first frame to "
              "the last: `she already holds the laptop in her left hand, lid open, the screen facing the camera`, then only "
              f"a small tilt. Only when a reference photo shows the closed lid: {LID_OVERRIDE}=1")


def lid_board_why(text, product=""):
    """The same on the board's Thai shot lines."""
    res = []
    for ln in text.splitlines():
        m = BOARD_SHOT_RE.match(ln)
        if not m or not LAPTOP_RE.search(f"{product} {ln}"):
            continue
        hit = BOARD_LID_RE.search(BOARD_LID_OPEN_RE.sub("", re.split(r"—\s*พากย์", ln, 1)[0]))
        if hit:
            res.append((int(m.group(1)), hit.group(0)))
    if not res:
        return ""
    return ("; ".join(f'shot line {n} "{w}"' for n, w in res)
            + " — a laptop that opens, closes or shows its back on camera: Flow invents the back of the lid (al14 12-14). "
              "Write `ถือโน้ตบุ๊กที่เปิดฝาไว้แล้ว หันจอเข้ากล้อง ตั้งแต่เฟรมแรกจนจบ → เอียงจอเล็กน้อย → ยิ้ม`. Only when a reference photo "
              f"shows the closed lid: {LID_OVERRIDE}=1")


def main(argv):
    if len(argv) != 3 or argv[1] not in ("spec", "board"):
        print(__doc__)
        return 2
    with open(argv[2], encoding="utf-8") as f:
        text = f.read()
    h = spec_hits(json.loads(text)) if argv[1] == "spec" else board_hits(text)
    print(json.dumps({"hits": h}, ensure_ascii=False))
    return 1 if h else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
