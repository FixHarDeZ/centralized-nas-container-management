#!/usr/bin/env python3
"""The words Fix types into Shopee's search to find more shops / similar items for the basket (Fix 2026-12-25: "งาน HDD ก็ยิงว่า WD 2 TB EXT
HDD 2.5 My Passport"). `clipjob.py deliver` sends them as their own message with a copy button (the 💬 comment button under it); `--keyword "<words>"` replaces them.

Made from the job's short product name, else the listing title: brand, model, size and kind stay; codes, brackets, option lists, selling
words, warranty and a colour at the end go. Stdlib only.

  searchword.py "WD 2 TB EXT HDD 2.5'' MY PASSPORT BLACK (BG6U0020BBK - A0187777"
"""
import re
import sys

MAX = 60
BRACKETS = re.compile(r"\([^()]*(?:\)|$)|\[[^\[\]]*(?:\]|$)|【[^【】]*(?:】|$)")
PLATFORM = re.compile(r"\(\s*((?:nintendo\s+)?switch\s*-?\s*2?|ps\s*[45]|xbox[^()]{0,16})\s*\)", re.I)       # Resident Evil … (PS5)
SHOP_CODE = re.compile(r"\s-\s*A0\d{5,}\b.*$|\bA0\d{5,}\b")
PREORDER = re.compile(r"\bpre[- ]?order\b(?:\s+\d{1,2}\s+[a-z]{3,9}\s+\d{2,4})?|พรี\s*-?\s*ออเดอร์", re.I)
TRY = re.compile(r"^\s*(?:ลองดู|ส่งด่วน|ซื้อ\s*\d+\s*แถม\s*\d+)\s*")
# from here on the title sells or explains, it no longer names. Only after the name has begun
SELL = re.compile(r"\s(?:พร้อม|รับประกัน|ประกัน|รองรับ|เหมาะ|สำหรับงาน|ใช้งานง่าย|ใช้งานสูงสุด|ใช้กับ|แข็งแรง|ทนทาน|คุณภาพ|ชาร์จเร็ว|พกพา(?:สะดวก|ง่าย)|จุของ|ความจุ|"
                  r"ความแม่นยำ|ช่วย|มีเพลง|ควบคุม|ปรับ(?:ความเร็ว|ระดับ)|เสริมพัฒนาการ|จัดการ|อากาศสะอาด|กันสนิม|กันฝุ่น|เคลื่อนย้าย|รับน้ำหนัก|หอมติด|w/)", re.I)
UNITS = r"(?:\s*(?:ซม\.?|นิ้ว|ชั้น|ผืน|เมตร|pcs|cm|mm|gb|tb|mah)(?![a-zก-๙]))?"
OPTIONS = re.compile(r"(?<![\w/.-])\d[\d.]*[a-z]*(?:/\d[\d.]*[a-z]*)+" + UNITS, re.I)      # 1TB/2TB/4TB, 90/120 ซม.
SPEC_TAIL = re.compile(r"(?<=[a-z])(?:/\d+)+\b", re.I)                                      # X2 Plus/16/256
PART_NO = re.compile(r"(?<!\S)(?=\S*\d)(?=\S*[A-Z])(?:[A-Z0-9]+-){2,}[A-Z0-9]+/[A-Z0-9]+(?!\S)|(?<!\S)(?=(?:\S*\d){4})(?=\S*[A-Z])[A-Z0-9]{10,}(?!\S)")
COLOUR = re.compile(r"(?:\s+(?:black|white|blue|red|green|grey|gray|silver|gold|pink|purple|platinum|beige|สี\S+))$", re.I)
SYMBOL = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F®™“”\"•|,;]+|'{2,}|(?<=\d)['′″]+|\s[-–—+&]+(?=\s|$)|:(?=\s)")


def clean(text):
    s = " ".join(str(text or "").split())
    s = TRY.sub("", BRACKETS.sub(" ", PLATFORM.sub(r" \1 ", s))).strip()
    s = PREORDER.sub(" ", SHOP_CODE.sub(" ", s))
    s = SPEC_TAIL.sub("", s)
    s = PART_NO.sub(" ", OPTIONS.sub(" ", s))
    s = " ".join(SYMBOL.sub(" ", s).split())
    if m := SELL.search(s, 8):
        s = s[:m.start()]
    if len(s.split()) > 2:
        s = COLOUR.sub("", s)
    while len(s) > MAX and " " in s:
        s = s.rsplit(" ", 1)[0]
    return s[:MAX].strip(" -–—+/.")


def keyword(product, title=""):
    """-> the search words, "" when neither text names anything."""
    for text in (product, title):
        s = clean(text)
        if len(s) >= 4:
            return s
    return ""


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(keyword(*sys.argv[1:3]))
