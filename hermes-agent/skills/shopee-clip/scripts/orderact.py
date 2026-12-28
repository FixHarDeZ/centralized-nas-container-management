#!/usr/bin/env python3
"""What Fix ordered the person to DO is drawn in a shot of the board. Pure rules, stdlib only.

dr-walker-orange-shoe 2026-12-27: he wrote «ใส่สินค้าวิ่งที่สวน»; the board said she stands in the park and counts, and nobody runs in the clip. Only
the mode, length, model and «โชว์ …» of an order were read. tiger-balm-plaster the same day: «กำลังปวดหลัง และใช้สินค้าอยู่», the packet is held up.

A closed list of movements a camera can see: each row = (name, his words, the words on a board that draw it). What she is to SAY (hook …,
พูดประมาณว่า …, ขายว่า …) is no movement. «ใช้สินค้าให้ดู» names no movement of its own: a note for IU, never a refusal.
"""
import re

import boardread

OVERRIDE = "ORDER_ACT_OK"
# from here on his words are the line or the pitch. «พูดอีสาน» = how, «พูดกับกล้อง» = an action
SPEECH_RE = re.compile(r"hook|พูด(?!\s*(?:ภาษา)?\s*(?:อีสาน|ไทย|กลาง|กับ|หน้า|คุย))|(?:เน้น)?ขาย\s*(?:ว่า|ประมาณ|เหม)|(?:นำเสนอ|เสนอ|present|บอก)\s*(?:ว่า|จุด)|เสียง.{0,12}พูด", re.I)
SPEECH_END_RE = re.compile(r"\s(?=ฉาก|ตัวละคร)|\n")
WORK = r"(?:หญ้า|ไม้|กิ่ง|กล้วย|ข้าว|กระจก|เหล็ก|พลาสติก|ท่อ|กระดาษ|ผ้า)"
# not «อย่าง», and not the name of a dish or a pot: ไก่ย่าง, ปลาทอด, เตาย่าง, หม้อทอด
COOK = "".join(f"(?<!{x})" for x in ("อ", "ไก่", "หมู", "เนื้อ", "ปลา", "กุ้ง", "หมึก", "เตา", "หม้อ", "ของ", "แบบ", "ถ่าย", "กระทะ", "ลูกชิ้น", "ตะแกรง", "ที่", "เครื่อง", "อก", "ปีก"))
ACTS = (
    ("วิ่ง", r"(?<!สนาม)(?<!ชุด)(?<!รองเท้า)(?<!ลู่)(?<!ที่)(?<!ทาง)วิ่ง", r"(?<!สนาม)(?<!ชุด)(?<!รองเท้า)(?<!ลู่)(?<!ทาง)วิ่ง|จ็อก"),
    ("เดิน", r"(?<!ทาง)(?<!ลู่)(?<!รองเท้า)เดิน(?!ทาง|เครื่อง|สาย|ระบบ)", r"(?<!ทาง)(?<!ลู่)(?<!รองเท้า)(?<!หยุด)เดิน(?!ทาง|เครื่อง|สาย|ระบบ)|ก้าว"),
    ("หมุนตัว", r"หมุนตัว|หันหลัง", r"หมุนตัว|หมุน(?:ช้า|รอบ)|หันหลัง|หันให้เห็น(?:ด้าน)?หลัง|หันโชว์(?:ด้าน)?หลัง|ด้านหลัง(?:กางเกง|เสื้อ|ชุด)"),
    ("ล้างรถ", r"ล้างรถ", r"ล้าง|ฉีด|เช็ด|ถู|โฟม"),
    ("ทาปาก", r"ทาปาก", r"ทา(?!ง|น)|ปาด|แตะ[^—\n]{0,12}ปาก"),
    ("ฉีด", r"ฉีด(?:ผม|ตัว|พ่น|ให้)", r"ฉีด|พ่น|สเปรย์ลง"),
    ("ขัน", r"(?:กำลัง|ใช้|มา)ขัน|ขัน(?:น็อต|ก๊อก|สกรู)", r"ขัน|ไข(?!ควง|่)|หมุน(?:น็อต|สกรู|หัว)"),
    ("เจาะ", r"เจาะ(?:กำแพง|รู|ผนัง|ไม้|ปูน)", r"เจาะ"),
    ("ถอดล้อ", r"ถอด(?:ล้อ|น็อต)", r"ถอด|คลาย|ขัน"),
    ("ตัด", rf"(?:ตัด|เจียร์?|เกี่ยว|เลื่อย)\s*(?:ตัด\s*)?{WORK}", r"(?<!ชุด)ตัด(?!ฉับ|ต่อ|ภาพ|กับ|สลับ)|เจียร|เลื่อย|เกี่ยว|หั่น"),
    ("ดูดฝุ่น", r"(?:ใช้|กำลัง|มา)(?:สินค้า)?ดูด(?:ฝุ่น)?", r"ดูด"),
    ("เสียบ", r"(?:มา|กำลัง|ให้ดู|ใช้)\s*เสียบ|เสียบปลั๊ก", r"เสียบ|ต่อสาย"),
    ("ประกอบ", r"(?<!รับ)ประกอบ(?:ชั้น|ตู้|โต๊ะ|เฟอ|เฟอร์)", r"ประกอบ|ขัน|ไข(?!ควง|่)|เจาะ|ต่อ(?:ชั้น|ขา|ไม้)"),
    ("ซ่อม", r"(?:กำลัง|ใช้สินค้า|มา)ซ่อม", r"ซ่อม|ขัน|ไข(?!ควง|่)|ถอด|คลาย|มุด"),
    ("ห้อย / สะพาย", r"ห้อยสินค้า|สะพาย", r"ห้อย|สะพาย|แขวน|คล้อง|พวง"),
    # 12-28: «ย่างไก่ให้ดูแล้วจัดใส่จานสวยๆ», «เอาไปติดเองได้ง่ายๆเลย» were read by nobody. The dish on the shot line (ไก่ย่าง, หม้อทอด, แสงอุ่น) draws nothing
    ("ย่าง", rf"{COOK}(?:ย่าง|ปิ้ง)(?!เนย)", rf"{COOK}(?:ย่าง|ปิ้ง)(?!เนย)|(?:พลิก|คีบ|กลับ|วาง)[^—\n]{{0,40}}บน(?:เตา|ตะแกรง|กระทะ)"),
    ("ทอด", rf"{COOK}ทอด(?!มัน|กรอบ|ยาว|สะพาน|ตัว|สด)", rf"{COOK}ทอด(?!มัน|กรอบ|ยาว|สะพาน|ตัว|สด)|(?:พลิก|คีบ|กลับ|วาง|หย่อน|ใส่|เท)[^—\n]{{0,40}}(?:ลง|ใน|บน|เข้า|ใส่)\s*(?:กระทะ|น้ำมัน|หม้อทอด)"),
    ("อุ่น", r"(?:กำลัง|มา|เอาไป|เอา|ใช้|นำไป|โชว์|ให้ดู|แล้ว|^)\s*อุ่น(?!ใจ|ๆ|สบาย)|อุ่น(?:อาหาร|ข้าว|ให้ดู|ร้อน|ใน)",
     r"(?<!แสง)(?<!โทน)(?<!อบ)(?<!สี)(?<!ความ)(?<!พร้อม)(?<!แค่)อุ่น(?!ใจ|ๆ|สบาย|ง่าย|นวล)|ไมโครเวฟ|ควัน|เข้าเตา|เปิดเตา|บนเตา"),
    ("จัดจาน", r"จัด(?:ใส่)?(?:ลง)?จาน", r"จัด[^—\n]{0,24}(?:จาน|ชาม)|(?:วาง|คีบ|ตัก|เรียง|ใส่|เท)[^—\n]{0,40}(?:ลง|ใส่|บน|ใน)\s*(?:จาน|ชาม)"),
    ("ติดตั้ง", r"ติดตั้ง(?!ง่าย|ฟรี|ได้|เอง)|(?:เอาไป|เอามา|กำลัง|ใช้|โชว์)\s*ติด(?:ตั้ง|เอง|ผนัง|กำแพง|รั้ว)",
     r"ติดตั้ง(?!ง่าย|ฟรี|เสร็จ|แล้ว)|ประกบ|กด[^—\n]{0,24}(?:ติด|แนบ)|แปะ|ยึด|ขัน|ไข(?!ควง|่)|เจาะ|สวมเข้า|เสียบเข้า|ล็อกเข้า|แขวน[^—\n]{0,16}(?:ผนัง|กำแพง)"),
    ("ใส่ของลงกระเป๋า", r"(?:สาธิต|กำลัง)ใส่ของ", r"ใส่|เก็บ[^—\n]{0,12}ลง|วาง[^—\n]{0,20}ใน|หยิบ[^—\n]{0,30}ลง"),
)
ROWS = [(name, re.compile(a), re.compile(b)) for name, a, b in ACTS]
USE_RE = re.compile(r"(?:ใช้|สาธิต)(?:สินค้า|อุปกรณ์)?(?:นี้)?\s*(?:ให้ดู|อยู่)|กำลังใช้(?:สินค้า|อุปกรณ์)?|ใช้[ก-๙]{2,16}ให้ดู")
USES_RE = re.compile(r"(?<!ช่าง)(?<!ลอง)ใช้(?!งาน)|(?<!แผ่น)แปะ|ทา(?!ง|น)|กด|เปิด(?!ตัว)|เสียบ|สวม|ฉีด|ถู|เช็ด|ตัด(?!ฉับ|ต่อ|ภาพ)|ขัน|เจาะ|เท|นวด|ดูด|เล่น(?!เกมเก่ง)|นั่งบน|นอนบน")


def his_moves(text):
    """His words without what she is to say."""
    t, out = str(text or ""), []
    while m := SPEECH_RE.search(t):
        out.append(t[:m.start()])
        end = SPEECH_END_RE.search(t, m.end())
        t = t[end.start():] if end else ""
    return " ".join([*out, t])


def asked(text):
    """Names of the movements his own words (orderread.tail) ask for, "ใช้สินค้า" last when he asks to see it used."""
    t = his_moves(text)
    got = [name for name, his, _ in ROWS if his.search(t)]
    return got or (["ใช้สินค้า"] if USE_RE.search(t) else [])


def drawn(board):
    """What the shot lines show: no voice, no graphics, no camera word (เดินตาม is the camera's)."""
    out = []
    for ln in boardread.shots(board):
        ln = boardread.VO_RE.sub(" ", ln)
        out.append(re.sub(r"(?:—|–|·)?\s*(?:กราฟิก|กล้อง|พากย์)\s*:[^—\n]*", " ", ln))
    return " ".join(out)


def problems(acts, board):
    """-> [reason]: none of the movements he named is on a shot line."""
    scene, acts = drawn(board), [a for a in acts or [] if a != "ใช้สินค้า"]
    miss = [name for name, _, on in ROWS if name in acts and not on.search(scene)]
    if not scene.strip() or not acts or len(miss) < len(acts):
        return []
    return [f"Fix ordered an action and no shot line draws it: «{' / '.join(miss)}» (dr-walker 12-27: he wrote ใส่สินค้าวิ่งที่สวน, the board let her stand). "
            f"Put it in the shot's own words (who does it, with the product where), and in `actions` of shots.json. {OVERRIDE}=1 only when Fix dropped it"]


def notes(acts, board):
    """-> [note]: a second movement left out, or «ใช้สินค้าให้ดู» on a board that only holds it up."""
    scene, acts = drawn(board), acts or []
    if not scene.strip():
        return []
    miss = [name for name, _, on in ROWS if name in acts and not on.search(scene)]
    out = [f"Fix also ordered «{' / '.join(miss)}» and no shot line draws it: say on the board that it does not fit, or draw it"] \
        if miss and len(miss) < len(acts) else []
    if "ใช้สินค้า" in acts and not USES_RE.search(scene):
        out.append("Fix ordered to see it USED («ใช้สินค้า…») and the shot lines only hold / point at it: draw the use itself (a plaster goes on the back)")
    return out
