#!/usr/bin/env python3
"""A property the clip promises in big letters has to come from somewhere, and stay long enough to be read. Pure rules, stdlib only.

msi-rtx5070ti-ventus-hands 2026-12-25: the headline said «แรงเย็นเงียบ 3 พัดลม» and the cover «เย็นเงียบ». Neither the listing title, the
board Fix passed nor the voice says เงียบ. It showed at 15.6-16.5 s of a 16.6 s clip.

  claim_problems   headline / cover words against title + board + voice, at deliver (clipjob.py), Flow jobs only
  placed_why       a headline shorter than MIN_S or only in the clip's last LAST_S, where it is placed (autogfx --headline) and in
                   graphics_layer --check
  health_problems  fever / cure words against the LISTING TITLE alone, on the board and at deliver
Only hard properties are listed: แรง, ไว, ลื่น, เบา are how a clip talks. Replay on 150 Flow jobs: daily_log 2026-12-25 (3).
"""
import os
import re

OVERRIDE, TIME_OVERRIDE, HEALTH_OVERRIDE = "CLAIM_OK", "HEADLINE_TIME_OK", "HEALTH_OK"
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
    ("กันลื่น", r"กันลื่น|(?<!พื้น)ไม่ลื่น", r"กันลื่น|ไม่ลื่น|(?:non|anti)\s*-?\s*slip"),
    ("กันไฟ", r"กันไฟ(?!ฟ้าสถิต)|ไม่ลามไฟ|ทนไฟ", r"กันไฟ(?!ฟ้าสถิต)|ไม่ลามไฟ|ทนไฟ|fire\s*-?\s*(?:proof|resist)|flame"),
    ("กันสนิม", r"(?:กัน|ทน|ไม่เป็น|ไม่ขึ้น|ไร้)สนิม", r"(?:กัน|ทน|ไม่เป็น|ไม่ขึ้น|ไร้)สนิม|สแตนเลส|stainless|rust"),
    ("ทน", r"(?<!แ)(?<!อด)ทน(?!ไม่|สนิม|ไฟ|ๆ)", r"(?<!แ)(?<!อด)ทน(?!ไม่)|แข็งแรง|durable|heavy\s*-?\s*duty|tough"),
    ("ประกัน", r"ประกัน", r"ประกัน|warranty|guarantee"),
    ("ทั้งวัน", r"(?:ใช้|เล่น|แบต|ชาร์จ|เปิด|ลม)[^\s,]{0,12}ทั้งวัน", r"ทั้งวัน|\d\s*(?:ชม|ชั่วโมง|hrs?\b|hours?)|\d\s*mAh|all\s*-?\s*day"),
    ("USB-C", r"(?:USB|Type)\s*-?\s*C(?![A-Za-z])", r"(?:USB|Type)\s*-?\s*C(?![A-Za-z])|(?<![A-Za-z])C\s*(?:to|-)\s*C(?![A-Za-z])|Thunderbolt"),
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



# where the listing says it, in --notes: CLAIM_OK without that is IU's word against the title
WHERE_RE = re.compile(r"รูป|ภาพ|กล่อง|ฉลาก|หน้า(?:ร้าน|สินค้า|เว็บ|shopee)|สเปก|listing|picture|photo|page|label", re.I)


def listing_problems(texts, listing):
    """The cover, and a voice line that was not on the board: the LISTING says it, or it goes. IU wrote the board, the job's product name and the other
    voice lines, so none of them is a source here. yy-balance-bike 2026-12-29: «ล้อใหญ่ไม่ลื่น» on the board backed «ล้อกันลื่น» on the cover, the
    picture says «ล้อใหญ่ ขับลื่น มั่นคง»; cuktech-bf02-fan-2: «USB-C» on the cover, «ลมแรงพอใช้ทั้งวัน» in the voice. texts = [(where, words)]."""
    found = [(where, flat(t), w) for where, t in texts if (w := unbacked(t, [listing]))]
    if not found:
        return []
    return ["; ".join(f"the {where} «{t[:60]}» promises {', '.join(w)}" for where, t, w in found)
            + f" — the listing does not say it («{flat(listing)[:90]}»). Use the title's or the picture's own words. {OVERRIDE}=1 only when the listing's picture or page "
              "has it: --notes says where"]


# cuktech-bf02-fan-2 2026-12-29: «สายต่อพ่วงแม่เหล็ก Power-Pin» went on the cover as «ตัวหนีบแม่เหล็ก». The word is in the title, on another part
PARTS = r"ตัวหนีบ|ที่หนีบ|คลิปหนีบ|ขาตั้ง|ขาหนีบ|ฐาน|ฝา|เคส|สาย(?:ต่อพ่วง|ชาร์จ|ต่อ|คล้อง)?|แท่น|ที่จับ|ที่ยึด|หัว(?:ชาร์จ|ต่อ|ดูด)|ด้าม"
MAGNET_RE = re.compile(rf"({PARTS})(?:แบบ|เป็น|มี)?\s*แม่เหล็ก")


def magnet_problems(title, texts):
    """แม่เหล็ก said of another part than the one the title gives it to. -> [reason]"""
    own = MAGNET_RE.findall(flat(title))
    if not own:
        return []
    bad = [f"the {where} «{m.group(0)}»" for where, t in texts for m in MAGNET_RE.finditer(flat(t)) if not any(m.group(1)[:3] == p[:3] for p in own)]
    return [f"{', '.join(dict.fromkeys(bad))}: in the title the magnet is on «{', '.join(own)}», not there (cuktech 12-29)"] if bad else []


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


# deli-ir-thermo 2026-12-28: the title sells «วัดพื้นผิว -30-380°C», the board, the voice, the cover and #วัดไข้ sold it for a child's forehead.
# IU wrote the board and the job's product name, so neither is a source here: only the title Fix sent.
NOT_IT = r"(?:ไม่ใช่(?!แค่|เพียง)|ไม่ได้ใช้|ห้ามใช้?|อย่าใช้?|ไม่ควรใช้?|ไม่เหมาะ|ใช้ไม่ได้)[^,.;«»\"\n]{0,24}"
HEALTH = (
    ("ไข้", r"ไข้(?!เลือดออก|หวัด)|อุณหภูมิ(?:ของ)?(?:ร่างกาย|ตัวคน)|วัดตัวลูก|(?:วัด|ยิง|จ่อ)[^,.;\"\n]{0,12}หน้าผาก|fever|body\s*temp",
     r"ไข้|อุณหภูมิ(?:ของ)?ร่างกาย|หน้าผาก|ทางการแพทย์|fever|forehead|body\s*temp|clinical"),
    ("แก้ปวด", r"(?:แก้|ลด|หาย|คลาย|บรรเทา)(?:อาการ)?(?:ปวด|เมื่อย)", r"ปวด|เมื่อย|นวด|บาล์ม|pain|massage|muscle"),
    ("รักษา", r"(?<!เก็บ)(?<!ดูแล)รักษา(?:อาการ|โรค|สิว|ฝ้า|แผล|ผมร่วง|ภูมิแพ้|เชื้อรา|นอนกรน|ข้อ|หลัง|ให้หาย)|หายขาด",
     r"(?<!เก็บ)(?<!ดูแล)รักษา|แก้|ยา(?!ง|ว)|treat|cure"),
    ("หายป่วย", r"(?:แก้|ลด|หาย)(?:อาการ)?(?:ไอ|คัน|อักเสบ|ผื่น|นอนกรน|ไมเกรน|ภูมิแพ้|เบาหวาน)", r"ไอ|คัน|อักเสบ|ผื่น|กรน|ไมเกรน|ภูมิแพ้|เบาหวาน|ยา(?!ง|ว)|snor|itch"),
)
HEALTH = tuple((n, re.compile(a, re.I), re.compile(b, re.I)) for n, a, b in HEALTH)
THERMO_RE = re.compile(r"วัดอุณหภูมิ|เทอร์โม|thermometer|เลเซอร์วัด", re.I)
SURFACE_RE = re.compile(r"พื้นผิว|อุตสาหกรรม|surface|industrial", re.I)
DEGREES_RE = re.compile(r"(\d{2,4})\s*(?:°|º|องศา|℃)", re.I)


def surface_thermometer(title):
    """A thermometer for things: «วัดพื้นผิว», or a scale past 100 °C. It reads a forehead 2-4 °C wrong, whatever else its title says."""
    t = flat(title)
    return bool(THERMO_RE.search(t) and (SURFACE_RE.search(t) and not HEALTH[0][2].search(t) or any(int(n) >= 100 for n in DEGREES_RE.findall(t))))


def health_problems(title, texts):
    """Fever and cure words need the listing title itself; a surface thermometer takes no fever word at all. texts = [(where, words)] -> [reason]"""
    if os.environ.get(HEALTH_OVERRIDE):
        return []
    t, surface, out = flat(title), surface_thermometer(title), []
    for name, say, ok in HEALTH:
        hard = surface and name == "ไข้"
        if not hard and ok.search(t):
            continue
        hits = [f"{where} «{m.group(0)}»" for where, x in texts
                for m in say.finditer(flat(x)) if not re.search(NOT_IT + "$", flat(x)[:m.start()])]
        if not hits:
            continue
        out.append(f"{', '.join(dict.fromkeys(hits))}: " + (
            f"this listing is a SURFACE thermometer («{t[:90]}»); on a forehead it is degrees off, and somebody will trust it with a sick child (deli 12-28). "
            "Sell what the title measures: a pan, frying oil, an air conditioner, a motor. No fever, no forehead, no 37 on the screen" if hard else
            f"the listing title does not say so («{t[:90]}»), and the board or the voice is no proof of it. Say what the title sells") +
            f". {HEALTH_OVERRIDE}=1 only when Fix says the listing page has it: name where in --notes")
    return out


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
