#!/usr/bin/env python3
"""Where a two-line subtitle may be cut: px of penalty for one place, added to the width of the wider line (post_presenter.split_thai).

Review 2027-01-01 (30 clips): 9 cuts read wrong in 7 clips although every one sat on a word border newmm gave: «มีเสีย / งกรุ๊งกริ๊ง», «ที่ยอด / หัวให้ลูก»,
«กระเป๋าผ้า / หนาซิปใบนี้», «ไม้จิ้มฟันแบบ / พกพามีกล่อง», «ลาย / แมวตัวนี้», «เครื่องโกน / หนวด». The middle of the line was all that counted.
Now a cut before a word that opens something new (มี, ให้, จน, กับ …) or after one that closes (นี้, เลย) beats a cut that is only central.
Pure rules, stdlib only: the words and the dictionary come from the caller. What must NEVER be parted is thainum.keep_together.
"""
import re

GOOD, PLAIN, BAD, WORST = 0, 60, 240, 480        # px; a line is 480 wide (post_presenter.SUB_MAXW)
OPENERS = {"มี", "ให้", "จน", "กับ", "และ", "หรือ", "แต่", "ที่", "เพราะ", "ถ้า", "เป็น", "ใช้", "ช่วย", "เพื่อ", "สำหรับ", "ใส่", "ต้อง", "ก็", "แถม", "ไว้"}
CLOSERS = {"นี้", "เลย", "ค่ะ", "ครับ", "คะ", "ด้วย", "ๆ", "ทีไร"}
# a line that ends on one of these waits for its other half
HANGING = {"กับ", "และ", "หรือ", "แต่", "ที่", "จน", "แบบ", "ของ", "ให้", "เพราะ", "ใน", "บน", "จาก", "ถึง", "ต้อง", "จะ", "เป็น", "มี", "ไว้", "สำหรับ", "เพื่อ", "พร้อม",
           "ทุก", "ตัว", "ใบ", "อัน", "ชิ้น", "คู่", "เข้ากับ", "ลาย", "ทรง", "สี", "รุ่น", "ยี่ห้อ", "แรง", "ความ", "การ", "น่า", "กว่า", "พอ", "ทั้ง", "ยัง", "ก็", "สาย"}
# what a line must not open on: it describes, or ends, what stands before it
TRAILING = {"หนา", "บาง", "ใหญ่", "เล็ก", "นุ่ม", "นิ่ม", "แข็ง", "ธรรมดา", "สั้น", "ยาว", "สูง", "ต่ำ", "กว้าง", "แคบ", "ใส", "แน่น", "ใหม่", "เก่า", "เดิม", "เดียว", "คม", "แหลม",
            "พกพา", "เอง", "ด้วย", "เลย", "ค่ะ", "ครับ", "คะ", "นะ", "อยู่", "ไหม", "มาก", "จริงๆ", "สนิท", "ทันที", "ทีไร", "บ้าง"}
THAI = re.compile(r"[ก-๙]")


def _known(w, known):
    w = w.strip()
    return not THAI.search(w) or w in known


def spanning_word(words, k, known, reach=4):
    """A dictionary word that starts where a token starts and runs over the border between words[k-1] and words[k]: «เสีย|งกรุ๊ง» -> เสียง,
    «เครื่องโกน|หนวด» -> เครื่องโกนหนวด. It may end inside a token only when that token is no word itself."""
    for i in range(max(0, k - reach), k):
        left = "".join(words[i:k])
        if " " in left:
            continue
        acc = left
        for w in words[k:k + reach]:
            if " " in w or not THAI.search(w):
                break
            if not _known(w, known):
                for n in range(1, len(w)):
                    if acc + w[:n] in known:
                        return acc + w[:n]
            acc += w
            if acc in known:
                return acc
    return ""


def penalty(words, k, known, title=""):
    """px a cut before words[k] costs. `title` = the listing's own words: «เครื่องโกนหนวด» is no dictionary word, but it stands there in one piece."""
    left, right = next((w for w in reversed(words[:k]) if w.strip()), ""), [w.strip() for w in words[k:] if w.strip()]
    space = words[k - 1].endswith(" ") or words[k].startswith(" ")
    a, b, after = left.strip(), right[0] if right else "", right[1] if len(right) > 1 else ""
    if not space and (spanning_word(words, k, known) or THAI.search(a) and THAI.search(b) and a + b in title):
        return WORST
    if b == "ได้" and (not after or after in TRAILING):             # «แปรงซอกฟัน / ได้ค่ะ»; «… / ได้สะดวก» opens something
        return BAD
    if b in TRAILING or a in HANGING or a[-1:].isascii() and a[-1:].isalpha() and b[:1].isascii() and b[:1].isalpha():
        return BAD
    if not space and not (_known(a, known) and _known(b, known)):
        return BAD
    return GOOD if space or b in OPENERS or a in CLOSERS else PLAIN
