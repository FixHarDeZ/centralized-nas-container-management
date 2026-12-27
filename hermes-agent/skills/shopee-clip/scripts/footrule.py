#!/usr/bin/env python3
"""Shoes go on her feet, not beside her face. Pure rules, stdlib only.

shu-gummies-moncheri 2026-12-25: the holding rule sends every product «beside her cheek, at shoulder height or higher», so a platform clog was held
up next to her face and Fix cancelled the job: «ยกเลิกงานนี้ รองเท้าคู่ใหญ่มากเท่าตัวคนเลย». One job on record, and the height is the likely cause, not a
proven one. A foot in the frame gives Flow the size of the shoe. 🧑 only: ✋ holds a shoe over a table, with no face to compare it to.
"""
import re

import boardread

OVERRIDE = "FOOT_OK"
# no bare boots / clogs / heels: Boots is a pharmacy brand, `anti-clog` a shower head, `cracked heels` a cream
SHOE_RE = re.compile(r"รองเท้า|(?<![a-z])(?:shoes?|sneakers?|sandals?|slippers?|loafers?|high\s+heels|(?:ankle|rain|hiking|chelsea|combat|work|safety)\s+boots?|flip[- ]?flops?)(?![a-z])", re.I)
NOT_SHOE_RE = re.compile(r"(?:ชั้น|ตู้|กล่อง|ที่|ราว|เครื่อง|แปรง|น้ำยา|สเปรย์|โฟม|ถุง|กระเป๋า|เชือก|แผ่น|พื้น|กาว|ครีม|ผ้า|หุ้ม|คลุม)[ก-๙\s]{0,18}รองเท้า|"
                         r"shoe\s*(?:rack|cabinet|box|dryer|cleaner|brush|bag|lace|care|tree|deodor\w*)|"
                         r"(?:rack|cabinet|dryer|cleaner|brush|bag|spray)s?\s+(?:for|of)\s+shoes?|insoles?", re.I)
HIGH_EN_RE = re.compile(r"\b(?:beside|next to|near|by|against|at|to|in front of)\s+(?:her|his|the)\s+(?:\w+\s+)?(?:cheek|face|chin|head|ear|shoulders?|chest)\b|"
                        r"\b(?:cheek|face|shoulder|chest|head)[- ](?:height|level|high)\b", re.I)
NOT_RE = re.compile(r"\b(?:never|not|away from|instead of|below)\b[^.;\n]{0,40}$", re.I)
# `ข้างหน้า` / `ตรงหน้า` = in front of, not beside her face
HIGH_TH_RE = re.compile(r"(?:ข้าง|แนบ|ใกล้|ระดับ|เสมอ|ตรง|หน้า)\s*(?:แก้ม|ใบหน้า|คาง|ไหล่|อก)|(?:แนบ|ใกล้|ระดับ|เสมอ)\s*หน้า(?!แข้ง|ต่าง|เท้า|จอ|บ้าน|กล้อง|กระจก)")
WORN_RE = re.compile(r"\b(?:on|onto|into)\s+(?:her|his|both|the)\s+(?:\w+\s+)?(?:foot|feet)\b|\b(?:wear|wears|wearing|worn|slips?|steps?)\b[^.;\n]{0,60}"
                     r"\b(?:shoes?|clogs?|sandals?|sneakers?|slippers?|boots?|heels|pair|foot|feet)\b|\b(?:beside|next to|by|near)\s+(?:her|his)\s+(?:\w+\s+)?(?:foot|feet|ankle)\b", re.I)
WORN_TH_RE = re.compile(r"(?:สวม|ใส่)[^—\n]{0,25}รองเท้า|รองเท้า[^—\n]{0,40}บนพื้น|(?:ที่|บน|ข้าง|ใกล้|ติด)\s*(?:ปลาย)?(?<!รอง)เท้า(?!แขน)")
# dr-walker-orange-shoe 2026-12-27: worn on both feet and `left = holds the shoe midsole toward camera`: Flow drew a third shoe in her hand
SHOE_EN = r"(?:shoes?|sneakers?|sandals?|clogs?|slippers?|loafers?|boots?|heels|soles?|midsoles?|outsoles?)"
HAND_EN_RE = re.compile(rf"\b(?:holds?|holding|held|lifts?|lifting|raises?|raising|grips?|gripping|brings?|extends?|picks?\s+up|carries)\b"
                        rf"(?:(?!\b(?:foot|feet|legs?|ankle|knees?|toes?|heel|fingers?|while|and|so|as|camera|phone|hands?\s+free)\b)[^.;,]){{0,40}}?\b{SHOE_EN}\b", re.I)
HAND_TH_RE = re.compile(r"(?<!ไม่)(?:ถือ|ยื่น|จับ|ยก|หยิบ|ชู|หิ้ว)(?:(?!เท้า(?!แตะ|ผ้า)|ขา|นิ้ว|กล้อง|มือถือ)[^—/·→\n]){0,12}?(?:รองเท้า|พื้นรองเท้า|ส้นรองเท้า)")
FOOT_SIZE_RE = re.compile(r"\b(?:foot|feet)\b", re.I)
HOW = ("the pair is on her feet from the first frame (she sits on a bench or stands, her whole body and the floor in frame, the camera low), or one shoe "
       "stands on the floor / bench right beside her foot and her hand points at it. The sole is shown by her foot (she lifts one foot toward the camera), no hand "
       "on the shoe")


# the style card of every 🧑 shot closes on the product held up to the camera
CARD_END, CARD_END_SHOE = "จบด้วยถือสินค้าโชว์เข้ากล้อง", "จบด้วยรองเท้าที่สวมอยู่บนเท้าโชว์เข้ากล้อง"


def is_shoe(title):
    t = title or ""
    return bool(SHOE_RE.search(t)) and not NOT_SHOE_RE.search(t)


def _high(text):
    return next((m.group(0) for m in HIGH_EN_RE.finditer(text) if not NOT_RE.search(text[:m.start()])), "")


def _in_hand(text):
    return next((m for m in HAND_EN_RE.finditer(text) if not NOT_RE.search(text[:m.start()]) and not re.search(r"\b(?:no|never|not)\b", m.group(0), re.I)), None) \
        or HAND_TH_RE.search(text)


def spec_problems(spec, title):
    if not is_shoe(title):
        return []
    rows = [("size", spec.get("size"))] + [(f"product line {i}", x) for i, x in enumerate(spec.get("product") or [], 1)]
    shots = spec.get("shots") or []
    for k, s in enumerate(shots, 1):
        rows += [(f"shot {k} {name}", x) for name in ("actions", "hands", "extra") for x in s.get(name) or []]
    out = [f"{where} holds the shoe up («{h}»)" for where, x in rows if (h := _high(str(x or "")))][:4]
    out += [f"shot {k} never says the shoe is on or beside her foot" for k, s in enumerate(shots, 1)
            if not any(WORN_RE.search(str(a)) for a in s.get("actions") or [])]
    held = [(where, m.group(0)) for where, x in rows if where.startswith("shot ") for m in [_in_hand(str(x or ""))] if m]
    out += [f"{where} puts it in a hand («{h}»)" for where, h in held][:3]
    if spec.get("size") and not FOOT_SIZE_RE.search(str(spec["size"])):
        out.append("`size` does not measure it against her foot (`as long as her foot, the sole as thick as two fingers`)")
    return [_why(out)] if out else []


def board_problems(text, title):
    if not is_shoe(title):
        return []
    scenes = [re.split(r"—\s*(?:พากย์|กราฟิก)", ln, maxsplit=1)[0] + " " + " ".join(re.findall(r"มือ\s*:[^—\n]*", ln)) for ln in boardread.shots(text)]
    out = [f"shot {k} holds the shoe up («{m.group(0)}»)" for k, s in enumerate(scenes, 1) if (m := HIGH_TH_RE.search(s))]
    out += [f"shot {k} does not say the shoe is worn or stands beside her foot" for k, s in enumerate(scenes, 1) if not WORN_TH_RE.search(s)]
    fields = [" / ".join(re.findall(r"มือ\s*:([^·—\n]*)", ln)) for ln in boardread.shots(text)]
    out += [f"shot {k} มือ: puts the shoe in a hand («{m.group(0)}»)" for k, f in enumerate(fields, 1) if (m := HAND_TH_RE.search(f))]
    return [_why(out)] if out else []


def _why(out):
    return ("footwear in a 🧑 clip: " + "; ".join(out) + f". Write that {HOW}. Beside her face Flow drew it as big as her (shu-gummies 12-25, cancelled). "
            f"{OVERRIDE}=1 only when Fix asks to see it held up")
