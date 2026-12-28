#!/usr/bin/env python3
"""Veo 3.1 Lite gates: what Lite draws wrong, checked before a board or a shot goes out.

Review 2026-12-10 (12-09 pm → 12-10, every shot Lite): the takes that failed were the beats where the product
touches ANOTHER object exactly — cuktech-ad653u t1/t2 "plug it into the power strip, cable into the laptop" (Lite ran
the cable from the strip), escrewdriver-47pcs t1/t2 "drive a screw into the shelf" (wrong end, then flipped). Both
boards' ⚠️ named the สำรอง "hold it still" and clip-prompt.md said "write the FALLBACK", yet both prompts wrote the
risky beat; both t3 = hold-and-show passed, as did every 📝 file Fix sent. Then the clip no longer matched the board
he approved. So: the Lite board shows the hold-and-show beat it can render, the use beat goes to Omni.

Lite also redraws rigid products with a screen or fine parts as a generic slab (ad1204u a phone shape, ad653u t3,
screwdriver t3 lost its orange buttons) and tiny refs (156×650, 142×553) make it worse: `advice()` recommends Omni.

  python3 literule.py shot <shot.txt>        # Lite contact verbs in the Sequence lines (exit 1 = hits)
  python3 literule.py board <board.txt>      # same for the board's shot lines (Thai)
"""
import json
import os
import re
import subprocess
import sys

import boardread

# English: the product meets another object exactly (connect, insert, fasten, assemble)
ACTION_RE = re.compile(
    r"\bplug(?:s|ged|ging)?\b(?:\s+[\w'-]+){0,4}?\s+(?:in|into)\b|"
    r"\b(?:un)?plug(?:s|ged|ging)?\s+(?:it|them)\b|"
    r"\binsert(?:s|ed|ing)?\b|\bconnect(?:s|ing)?\b|"
    # a cable / cord RUNNING into something (a cable product merely held is fine)
    r"\b(?:cable|cord|wire)s?\b[^.;,]{0,40}?\b(?:runs?|running|goes|going|leads?|leading|plugged|connected)\b"
    r"[^.;,]{0,30}?\b(?:into|to)\b|"
    r"\b(?:un)?screw(?:s|ing)?\b(?:\s+[\w'-]+){0,4}?\s+(?:in|into|onto|on|off|tight)\b|"
    r"\b(?:drives?|driving|tightens?|tightening|loosens?|loosening)\b(?:\s+[\w'-]+){0,3}?\s+(?:screw|bolt|nut)s?\b|"
    r"\b(?:tighten|loosen)(?:s|ing)?\b|\bdrill(?:s|ing)?\s+(?:into|through|a\s+hole)\b|"
    r"\b(?:install|mount)(?:s|ing)?\b|\bassembl(?:es|ing)\b|"
    r"\battach(?:es|ing)?\b(?:\s+[\w'-]+){0,4}?\s+(?:to|onto)\b|"
    r"\b(?:snap|slot|click|fit|clip|hook|thread)(?:s|ped|ted|ing)?\b(?:\s+[\w'-]+){0,4}?\s+(?:into|onto)\b", re.I)
# Thai board lines: the same moves
# review 12-22: a noun (ช่องเสียบมีด, ที่เสียบ; 12-28 คอมประกอบ, ส่วนประกอบ) and the camera move ดันเข้า are no action
BOARD_RE = re.compile(r"(?<!ช่อง)(?<!ที่)(?<!หัว)เสียบ|ต่อสาย|ขันสกรู|ไขสกรู|ขันน็อต|ไขน็อต|เจาะ|ติดตั้ง|(?<!คอม)(?<!ส่วน)ประกอบ|ร้อยสาย|หมุนเกลียว|"
                      r"(?:ใส่|สอด|ยัด|(?<!กล้อง)(?<!กล้อง )ดัน)เข้า")
BOARD_SHOT_RE = re.compile(r"^\s*\d+\.\s*\[")
# rigid products with a screen or small parts: Lite redraws them generic
RIGID_DETAIL_RE = re.compile(
    r"หัวชาร์จ|ชาร์จเจอร์|พาวเวอร์แบงค์|อะแดปเตอร์|ไขควง|สว่าน|ประแจ|คีม|รีโมท|นาฬิกา|หูฟัง|คีย์บอร์ด|เมาส์|"
    r"กล้อง|มือถือ|แท็บเล็ต|เราเตอร์|จอย|มีจอ|หน้าจอ|ดิจิทัล|เครื่องชั่ง|เครื่องวัด|มัลติมิเตอร์|"
    r"\b(?:chargers?|gan|power\s?banks?|adapters?|screwdrivers?|drills?|wrench(?:es)?|pliers|remotes?|"
    r"(?:smart)?watch(?:es)?|earbuds?|headphones?|keyboards?|mouse|cameras?|smartphones?|tablet\s?pc|"
    r"routers?|controllers?|display|screen|digital)\b", re.I)
# 360p A/B 2026-12-14: the Acer lost its numpad and the bezel logo read "ANAS". Products sold on keys / a screen / a label.
SMALL_PRINT_RE = re.compile(
    r"โน[้๊]?ตบุ[๊ํ]?[กค]|แล็ปท็?อป|คอมพิวเตอร์|คอมประกอบ|จอคอม|มอนิเตอร์|ทีวี|โทรศัพท์|เครื่องคิดเลข|หนังสือ|"
    r"วิตามิน|อาหารเสริม|เซรั่ม|กันแดด|แชมพู|(?<!สี)ครีม|"
    r"\b(?:notebooks?|laptops?|macbooks?|computers?|monitors?|televisions?|phones?|iphones?|calculators?|books?|"
    r"vitamins?|serums?|sunscreens?|shampoos?)\b", re.I)
SMALL_REF_AREA = 150_000    # w*h below this = drift risk (screwdriver 156×650 = 101k, anitech 142×553 = 78k; every
                            # clean ref since 11-25 >= 366k; a tall crop like create-go-16fan 387×945 rendered fine)
# Veo reads "NO power strip" as a power strip (Google's guide: never write no/don't, describe what is there)
NEG_RE = re.compile(r"\b(?:no|not|never|without|don't|doesn't|nothing)\b|ห้าม|ไม่มี", re.I)
NEG_WARN = 6
OVERRIDE = "LITE_ACTION_OK"


def sequence_lines(text):
    """The numbered action lines of a shot file (after 'Sequence of actions', up to the blank line)."""
    out, on = [], False
    for ln in text.splitlines():
        if ln.startswith("Sequence of actions"):
            on = True
            continue
        if on:
            if not ln.strip():
                break
            if re.match(r"^\s*\d+\.\s", ln):
                out.append(ln.strip())
    return out


def hits(lines, rx=ACTION_RE):
    """-> [(line number 1-based, matched words)] for lines with a contact move."""
    res = []
    for i, ln in enumerate(lines, 1):
        found = sorted({m.group(0).lower().strip() for m in rx.finditer(ln)})
        if found:
            res.append((i, found))
    return res


def shot_hits(text):
    return hits(sequence_lines(text))


def board_hits(text):
    """Board shot lines: only the scene part (before '— พากย์' / กราฟิก / กล้อง), never the VO, graphics or camera."""
    rows = []
    for ln in boardread.norm(text).splitlines():
        if BOARD_SHOT_RE.match(ln):
            rows.append(re.split(r"—\s*(?:พากย์|\(ไม่มีเสียงพูด\)|กราฟิก|กล้อง)", ln, 1)[0])
    return hits(rows, BOARD_RE)


def negations(text):
    return len(NEG_RE.findall(text or ""))


def ref_size(path):
    """-> (w, h) or None."""
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        w, h = (int(x) for x in p.stdout.strip().split(",")[:2])
        return w, h
    except ValueError:
        return None


def small_print(product):
    """True = the product is recognised by keys / a screen / a printed label, which Omni 360p draws wrong."""
    return bool(SMALL_PRINT_RE.search(product or "") or RIGID_DETAIL_RE.search(product or ""))


def advice(product, refs=(), sizes=None):
    """Board model advice -> {"recommend": "omni"|"lite", "why": [...]} (Fix still picks; unanswered = Lite)."""
    why = []
    m = RIGID_DETAIL_RE.search(product or "")
    if m:
        why.append(f"rigid product with a screen / fine parts ({m.group(0)}): Lite redraws it generic "
                   "(cuktech-ad1204u phone shape 12-10)")
    for r in refs:
        wh = (sizes or {}).get(r) if sizes is not None else ref_size(r)
        if wh and wh[0] * wh[1] < SMALL_REF_AREA:
            why.append(f"small ref {os.path.basename(r)} ({wh[0]}×{wh[1]} px)")
    return {"recommend": "omni" if why else "lite", "why": why}


def main(argv):
    if len(argv) != 3 or argv[1] not in ("shot", "board"):
        print(__doc__)
        return 2
    text = open(argv[2], encoding="utf-8").read()
    h = shot_hits(text) if argv[1] == "shot" else board_hits(text)
    print(json.dumps({"hits": h, "negations": negations(text)}, ensure_ascii=False))
    return 1 if h else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
