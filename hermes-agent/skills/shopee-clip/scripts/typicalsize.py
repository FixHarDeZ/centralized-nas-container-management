#!/usr/bin/env python3
"""The size of a product whose listing names none, when its KIND has a standard one. Pure rules, stdlib only.

Review 2026-12-28: `size --unknown` on game cases, M.2 drives, mainboards, shoes: the prompt then had no words for the size and the size check had
nothing to compare with. A kind whose sizes differ widely (graphics cards, PC cases, monitors, tents, bags) stays unknown.

A typical size is never his listing's size: it is kept apart from `max_cm` (nothing that refuses reads it), and a shot off it is a ⚠️, never a fail.
"""
import re

ACCESSORY = (r"(?:ชั้น|ตู้|กล่องใส่|กล่องเก็บ|กระเป๋า|ถุง|ซอง|ที่วาง|แท่น|ขาตั้ง|ฟิล์ม|กระจก|สาย|สติ[๊ก]*เกอร์|ฝาครอบ|อะแดปเตอร์|พัดลม|ซิงค์|ฮีทซิงค์|น้ำยา|แปรง)|"
             r"\b(?:rack|stand|dock|holder|bag|pouch|sleeve|enclosure|adapter|cooler(?! master)|heatsink|cable|film|screen protector|skin|sticker|charger|mount|organizer)\b")
GAME = r"(?:\((?:GAME|TH|EN)|\bR[1-6]/|GAME KEY CARD|แผ่นเกม|เกมส์?|\bgames?\b|edition|pre-?order|zone\s?\d)"
# (kind, title says, title must not say, words, longest side cm, comparable with her face in the frame)
KINDS = (
    ("กล่องเกม PS5 / PS4", rf"(?:\bPS[45]\b|playstation\s?[45]).*?{GAME}|{GAME}.*?\bPS[45]\b", r"จอย|เครื่องเกม|controller|dualsense|console|headset|หูฟัง|\bSSD\b",
     "17 x 13.5 x 1.4 ซม.", 17.0, True),
    ("กล่องเกม Switch", rf"\b(?:SWITCH|NS2?)\b.*?{GAME}|{GAME}.*?\bSWITCH\b", r"จอย|เครื่องเกม|เครื่อง\s*console|controller|console|headset|หูฟัง|\bmicro ?sd\b|เคส|เมมโมรี่",
     "17 x 10.5 x 1.1 ซม.", 17.0, True),
    ("SSD M.2 2280", r"\bM\.?2\b.*?(?:2280|SSD|NVMe)|(?:NVMe|SSD).*?\bM\.?2\b", r"\b(?:mainboard|motherboard|2230|2242|laptop|notebook|portable|external)\b|เมนบอร์ด|โน[้๊]ต?บุ๊|พกพา",
     "8 x 2.2 ซม.", 8.0, True),
    ("แรม DIMM", r"\bDDR[345]\b.*?(?:\bRAM\b|แรม|DIMM)|(?:แรม|\bRAM\b).*?\bDDR[345]\b", r"SO-?DIMM|เมนบอร์ด|mainboard|motherboard|โน[้๊]ต?บุ๊|notebook|laptop|คอมประกอบ|computer|\bPC\b|\bLGA|\bAM[45]\b",
     "13.3 x 3.5 ซม.", 13.3, True),
    ("เมนบอร์ด Micro-ATX", r"(?:เมนบอร์ด|main\s?board|motherboard).*?(?:m-?ATX|micro-?ATX|\b[ABHXZ]\d{3}M\b)|\b[ABHXZ]\d{3}M\b.*?(?:เมนบอร์ด|main\s?board|motherboard)",
     r"คอมประกอบ|ชุดคอม|\bset\b|\bbundle\b", "24.4 x 24.4 ซม.", 24.4, True),
    ("พาวเวอร์ซัพพลาย ATX", r"(?:power\s?supply|พาวเวอร์ซัพพลาย|\bPSU\b)", r"\bSFX\b|คอมประกอบ|อะแดปเตอร์|เคส", "15 x 14 x 8.6 ซม.", 15.0, True),
    ("ถ่านกระดุม", r"\bCR\s?20(?:32|25|16)\b", r"รีโมท|นาฬิกา|เครื่อง", "กว้าง 2 ซม.", 2.0, True),
    ("แว่นกันแดด", r"แว่น(?:ตา)?กันแดด|sunglasses", r"คลิป|คลุม|หน้ากาก|รถ", "กว้าง 14.5 ซม.", 14.5, True),
    ("จอยเกม", r"จอย(?:เกม|สติ๊?ก|โปร)|\b(?:gamepad|dualsense|(?:wireless|pro|game) controller)\b", r"มือถือ|mobile|phone|เคส|ซิลิโคน|arcade|พวงมาลัย|\bX[235]\b|จุก|\bgalileo\b|iphone|android",
     "16 x 10.5 ซม.", 16.0, True),
    # on her feet by the lens, her face far behind: words for the prompt only
    ("รองเท้าผู้ใหญ่", None, None, "ยาวราว 26 ซม.", 26.0, False),
)
ROWS = [(k, re.compile(y, re.I | re.S) if y else None, re.compile(n + "|" + ACCESSORY, re.I) if n else None, t, cm, f) for k, y, n, t, cm, f in KINDS]


def of(title):
    """-> {"kind", "text", "cm", "face"} or None."""
    import footrule
    for kind, yes, no, text, cm, face in ROWS:
        hit = footrule.is_shoe(title) and not re.search(r"เด็ก|kids?\b|baby|ทารก", title or "", re.I) if yes is None else yes.search(title or "") and not no.search(title or "")
        if hit:
            return {"kind": kind, "text": text, "cm": cm, "face": face}
    return None
