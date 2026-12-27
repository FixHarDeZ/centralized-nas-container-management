#!/usr/bin/env python3
"""A property the clip promises in big letters has to come from somewhere, and stay long enough to be read. Pure rules, stdlib only.

msi-rtx5070ti-ventus-hands 2026-12-25: the headline said «แรงเย็นเงียบ 3 พัดลม» and the cover «เย็นเงียบ». Neither the listing title, the
board Fix passed nor the voice says เงียบ. It showed at 15.6-16.5 s of a 16.6 s clip.

  claim_problems   headline / cover words against title + board + voice, at deliver (clipjob.py), Flow jobs only
  placed_why       a headline shorter than MIN_S or only in the clip's last LAST_S, where it is placed (autogfx --headline) and in
                   graphics_layer --check
Only hard properties are listed: แรง, ไว, ลื่น, เบา are how a clip talks. Replay on 150 Flow jobs: daily_log 2026-12-25 (3).
"""
import os
import re

OVERRIDE, TIME_OVERRIDE = "CLAIM_OK", "HEADLINE_TIME_OK"
# 49 headlines of old jobs: five at 0.8-0.9 s, then none until 1.2 (adata, ergolab), 1.35 (corsair-cx750-hands, the clip Fix made the
# standing recipe) and 1.4: 1.5 would have refused that one
MIN_S, LAST_S = 1.2, 1.5
# what the big letters say -> what makes it true (the same words, or the listing's own way to say them)
CLAIMS = (
    ("เงียบ", r"เงียบ|ไร้เสียง", r"เงียบ|ไร้เสียง|เสียงเบา|silent|quiet|noiseless"),
    ("กันน้ำ", r"กันน้ำ", r"กันน้ำ|water\s*-?\s*(?:proof|resist)|\bIPX?\d|\d\s*ATM"),
    ("กันฝุ่น", r"กันฝุ่น", r"กันฝุ่น|dust\s*-?\s*proof|\bIP[56]\d"),
    ("กันกระแทก", r"กันกระแทก|กันตก", r"กันกระแทก|กันตก|shock|drop\s*-?\s*proof|military"),
    ("กันรอย", r"กันรอย", r"กันรอย|scratch"),
    ("กันลื่น", r"กันลื่น", r"กันลื่น|ไม่ลื่น|(?:non|anti)\s*-?\s*slip"),
    ("กันไฟ", r"กันไฟ(?!ฟ้าสถิต)|ไม่ลามไฟ|ทนไฟ", r"กันไฟ(?!ฟ้าสถิต)|ไม่ลามไฟ|ทนไฟ|fire\s*-?\s*(?:proof|resist)|flame"),
    ("กันสนิม", r"(?:กัน|ทน|ไม่เป็น|ไม่ขึ้น|ไร้)สนิม", r"(?:กัน|ทน|ไม่เป็น|ไม่ขึ้น|ไร้)สนิม|สแตนเลส|stainless|rust"),
    ("ทน", r"(?<!แ)(?<!อด)ทน(?!ไม่|สนิม|ไฟ|ๆ)", r"(?<!แ)(?<!อด)ทน(?!ไม่)|แข็งแรง|durable|heavy\s*-?\s*duty|tough"),
    ("ประกัน", r"ประกัน", r"ประกัน|warranty|guarantee"),
    ("ปลอดสาร", r"ปลอดสาร", r"ปลอดสาร|ไร้สาร|-free\b|non\s*-?\s*toxic"),
)
CLAIMS = tuple((n, re.compile(a, re.I), re.compile(b, re.I)) for n, a, b in CLAIMS)


def flat(text):
    return re.sub(r"\s+", " ", str(text or "").replace("\\N", " ")).strip()


def unbacked(text, sources):
    """[claim words of `text` nothing in `sources` says]"""
    t, src = flat(text), " ".join(map(flat, sources))
    return [m.group(0) for _, say, ok in CLAIMS if (m := say.search(t)) and not ok.search(src)]


def claim_problems(texts, sources):
    """texts = [(where, words)]. -> [reason]"""
    found = [(where, flat(t), w) for where, t in texts if (w := unbacked(t, sources))]
    if not found:
        return []
    return ["; ".join(f"the {where} «{t[:60]}» promises {', '.join(w)}" for where, t, w in found)
            + " — not in the listing title, the board Fix passed or the voice: use the board's own words, or a number from the title "
              f"(msi 12-25: «เงียบ»). {OVERRIDE}=1 only when the listing's picture or page says it: name where in --notes"]



# niuyean-inflatable-sofa 2026-12-27: «…พร้อมที่วางเท้าและปั๊มลมไฟฟ้า» was sold as «ปั๊มไฟฟ้าในตัว». Only things that come loose in the box:
# «พร้อมไฟ», «พร้อมจอ», «พร้อมขาตั้ง», «พร้อมแบต 4000mAh» are often built in
LOOSE = (("ปั๊ม", r"ปั๊ม"), ("รีโมท", r"รีโมท|รีโมต"), ("สายชาร์จ", r"สายชาร์จ"), ("หัวชาร์จ", r"หัวชาร์จ|อะแดปเตอร์"), ("กระเป๋า / ถุง", r"กระเป๋า|ถุงเก็บ"),
         ("หมอน", r"หมอน"), ("แบต", r"แบต[^\s]{0,8}\s*\d+\s*ก้อน"))
SAID = {"แบต": r"แบต"}
WITH_RE = r"(?:พร้อม|แถม|ฟรี|\+)"
INSIDE_RE = re.compile(r"ในตัว|built\s*-?\s*in|บิ[ลว]ท์?\s*อิน|integrated", re.I)


def inbuilt_problems(title, texts):
    """A separate accessory called part of the product, on the voice or in big letters. -> [reason]"""
    t = flat(title)
    if INSIDE_RE.search(t):
        return []
    out = []
    for name, rx in LOOSE:
        if not re.search(WITH_RE + r"[^+/|,()]{0,40}?(?:" + rx + ")", t):
            continue
        said = re.compile(rf"(?:{SAID.get(name, rx)})[^\s,]{{0,14}}\s*ในตัว(?!เดียว|เอง)")
        out += [f"«{m.group(0)}»" for x in texts if (m := said.search(flat(x)))][:1]
    return [f"{', '.join(out)}: the listing sells it as a separate piece («{t[:80]}»), so it is not ในตัว (niuyean sofa 12-27). Say แถม… / มี…ให้. "
            f"{OVERRIDE}=1 only when the listing's page says it is built in"] if out else []


def placed_why(text, start, end, dur=None):
    """-> why nobody can read this headline, or ''."""
    if os.environ.get(TIME_OVERRIDE):
        return ""
    start, end = float(start), float(end)
    how = ("put it where the sub sits elsewhere on the frame (a voice gap is not needed); no such place = fewer words or a smaller size, not "
           f"less time. {TIME_OVERRIDE}=1 when Fix set it")
    if end - start < MIN_S - 0.01:
        return f"headline '{flat(text)}' shows {end - start:.1f} s ({start:g}-{end:g}), a phone needs {MIN_S} s: {how}"
    if dur and start > float(dur) - LAST_S:
        return f"headline '{flat(text)}' starts at {start:g} s of a {float(dur):.1f} s clip, people have swiped by then: {how}"
    return ""
