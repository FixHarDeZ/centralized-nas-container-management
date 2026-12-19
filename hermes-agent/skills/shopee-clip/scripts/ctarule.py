#!/usr/bin/env python3
"""No link line in a clip (Fix 2026-12-04).

Fix: "ทุกคลิปหลังจากนี้ไม่อยากให้ทิ้งท้ายประมาณว่า link อยู่ใต้คลิปแล้ว เอาออกไปให้หมดเลย". Until then the
final shot closed on "ลิงก์อยู่ใต้คลิปนะ" + a `Link below!` pill (the 2026-11-17 rule only kept that line last).
Now no shot may say it, and no pill, headline or arrow may show it. The basket link itself still goes out as
the 🛒 copy button in the delivery: the post carries the link, the clip does not talk about it.

Shared by clipjob.py (refuses the prompt before credits are spent) and post_presenter.py (flags a shot whose
audio still says one). Stdlib only.

  ctarule.py shot3.txt        # exit 1 + the reason when the voiceover has a link line
"""
import re
import sys

# the SCRIPT's spelling (clipjob.CTA_PATTERNS is looser: it reads whisper's spelling of the audio)
LINK = re.compile(r"ลิ[้]?ง[กค]์|ใต้คลิป|คำอธิบาย|พิกัด|ตะกร้า|\blink\b", re.I)
# a maker's name is not a link line (TP-Link Deco 12-18: the board was refused twice, the post report flagged "ทีพีลิงก์")
# "ของดี ลิงก์อยู่…" must still be caught, so D-Link in Thai needs its hyphen
BRAND = re.compile(r"\btp[\s-]*link\b|\bd-link\b|ที\s?-?พี[\s-]*ลิ[่้]?ง?[กค]?์?|(?<![ก-๙])ดี-ลิ[้]?ง[กค]์", re.I)
# the call to action that rides on the link line ("ไปดูรายละเอียดกันได้เลย", "กดดูได้เลย") — narrow on purpose:
# a bare สั่ง / ดู is ordinary speech
CLOSER = re.compile(r"ไปดูรายละเอียด|กดดู|กดเลย|กดสั่ง|จิ้มเลย|ไปตำ|ตามไปดู", re.I)
# the link GESTURE an old shot file still carries (the 2026-11 style card ended every clip on ท่าชี้ลง + wink, and
# new prompts are copied from the last delivered shot<K>.txt) — read over the WHOLE prompt, not just the VO
GESTURE = re.compile(r"(?<!ไม่มีท่า)(?<!ไม่ต้อง)(?<!ห้าม)ชี้ลง|(?<!no )(?<!never )(?<!not )(?:points? down|pointing down)"
                     r"|CTA อยู่เฉพาะ|CTA gesture", re.I)       # a negated mention ("no pointing down") is fine
# a pill / headline / caption that points at the link ("Link below!", "LINK IN BIO", "Tap the cart")
PILL = re.compile(r"\blink|below|\bcart\b|basket|\bbio\b|ใต้คลิป|ลิงก์|ลิ้ง|ตะกร้า|พิกัด", re.I)


def voiceover(text):
    """The script inside  Audio (Thai voiceover): "..."  — or "" when the prompt has no such block (a silent shot;
    its prompt may carry a 'no link wording' line that must not count as speech)."""
    m = re.search(r'Audio \(Thai voiceover\)[^"“]*["“](.+?)["”]', text, re.S)
    return m.group(1).strip() if m else ""


def mask_brands(text):
    """The text with every brand name blanked, word count unchanged (link_span returns phrase indexes)."""
    return BRAND.sub(lambda m: re.sub(r"\S", "x", m.group(0)), text or "")


def phrases(script):
    return [p for p in re.split(r"\s+", script) if p]


def link_hits(phr):
    masked = mask_brands("\n".join(phr)).split("\n")          # joined first: "TP Link" is two phrases
    return [i for i, p in enumerate(masked) if LINK.search(p) or CLOSER.search(p)]


def link_span(phr):
    """-> (first, last) phrase index of the link line / its call to action, or None when the script has none."""
    hits = link_hits(phr)
    return (hits[0], hits[-1]) if hits else None


def problem(script):
    phr = phrases(script)
    hits = [phr[i] for i in link_hits(phr)]
    if hits:
        return ("ห้ามมีประโยคลิงก์/ใต้คลิปในคลิป (ฟิกสั่ง 2026-12-04): " + " / ".join(hits)
                + " — ตัดออก จบด้วยจุดขายหรือคำปิดสั้นๆ แทน")
    return ""


def gesture_problem(prompt):
    hits = sorted(set(m.group(0) for m in GESTURE.finditer(prompt)))
    if hits:
        return ("prompt ยังมีท่า/บรรทัด CTA ลิงก์เดิม: " + " / ".join(hits)
                + " — จบด้วยถือสินค้าโชว์เข้ากล้องแทน (templates/style-card.md)")
    return ""


def pill_problem(text):
    return (f"'{text}' points at the link — no link CTA on screen (Fix 2026-12-04)"
            if PILL.search(mask_brands(text)) else "")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    text = open(sys.argv[1], encoding="utf-8").read()
    why = problem(voiceover(text)) or gesture_problem(text)
    if why:
        sys.exit(why)
    print("ok")
