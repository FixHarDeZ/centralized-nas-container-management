#!/usr/bin/env python3
"""Product hooks open on the BUYER'S PROBLEM (Fix 2026-12-12).

Fix: "สังเกตหลายคลิปแล้วชอบใช้ hook ว่าของที่ใช้ทุกวันมีอยู่ไม่กี่ชิ้น, ใช้ชิ้นนี้แล้วบอกตรงๆว่าติด … hook ซ้ำซากมาก
อยากให้ hook พูดถึงปัญหาของลูกค้าที่จะต้องการสินค้าเรามากกว่า" — his examples: a bed → "เจอปัญหาปวดหลังกันไหม ปัญหา
อาจจะเพราะเตียงที่ใช้อยู่"; a tool bag → "มีปัญหาพกอุปกรณ์ช่างลำบาก หาอุปกรณ์ไม่เจออยู่ไหม".

The review of 12-07 … 12-12 boards: gadget-2 ("ใช้มาสักพักแล้ว ขอยอมรับตรงๆ ว่าติด") went out twice although hooks.md
already said to skip personal-use openers, and gadget-6 ("…ใช้ทุกวันจริงๆ มีไม่กี่ชิ้น") once more on 12-12 — the doc
did not stop it, so the board stamp does:

  1. a product board (not a game / 🎬 footage board) carries a `😣 ปัญหาลูกค้า: <the buyer's problem>` line — the
     problem the hook opens on, written before the hook so Fix sees and signs it with the board;
  2. no พากย์ line uses a personal-use claim (nobody on the team used the product), and the first one does not open
     on a retired stock template (templates/hooks.md → ถ้อยคำที่เลิกใช้แล้ว (สินค้า)).

Not a "sounds like a problem" keyword test on purpose: the custom openers Fix liked ("ในรถมีฝุ่นซ่อนทุกซอก",
"ประตูฝืด…") carry no fixed marker and a fuzzy gate would refuse them.

Shared by clipjob.py (`board`, both --check and the stamp; the shot prompt before credits). Stdlib only.

  hookrule.py board.txt [hook_id] [product]    # exit 1 + the reasons
"""
import re
import sys

import boardread

# a claim that someone on the team used the product (nobody did: every product comes from its listing / ad)
PERSONAL = re.compile(r"ใช้มา(?:สัก|หนึ่ง|นาน|ตั้ง|ได้|\s*\d)|ลองใช้มา|ขอยอมรับ|ยอมรับ(?:ตรง|เลย)|บอกตรง\s*ๆ?|"
                      r"บอกเลยว่าติด|ติดใจมาก|ซื้อมาแล้วใช้|ใช้ทุกวันจริง|หยิบมาใส่บ่อย|สั่งซ้ำแล้ว|"
                      r"ครั้งแรกที่ลอง|เพื่อนทักว่าทำอะไรมา|มีคนถามว่าซื้อที่ไหน")
# stokke-jetkids-backpack 2026-12-31: «เราลองใช้กระเป๋าเป้ตัวนี้มาเองแล้วค่ะ» passed PERSONAL (the product stood between ลองใช้ and มา), the board was headed
# «รีวิวใช้เอง» and the caption said «รีวิวใช้เองจริง»; Fix had written none of it. Read on the board, the shot prompt and everything `deliver` sends.
# Not a claim: «รีวิวถ่ายเอง» (his name for a filming style), «ใช้แล้วทิ้ง», «ลองใช้ให้ดู», «ใครเคยลองใช้…», «เด็กใช้เองได้», «ซื้อไว้ใช้เอง»
WHO = r"(?<!ที่)(?<!เพื่อน)(?<!พวก)(?:เรา|ผม|หนู|ฉัน|แม่|พี่|น้อง)(?:เอง)?\s*(?:ก็|ได้|เคย)?\s*"
OWN_USE = re.compile(r"(?<!เคย)ลองใช้[^\n\"“”?!]{0,40}?มา(?:เอง|แล้ว|หลาย)|รีวิว(?:จาก)?(?:การ|คน|ผู้)?ใช้(?:งาน)?(?:เอง|จริง)|ใช้เองจริง|ใช้เองทุกวัน|ใช้เองมา|"
                     + WHO + r"(?:ลองแล้ว(?!มา)|(?:ลอง)?ใช้(?:เอง(?!ได้)|ประจำ|[^\n\"“”?!]{0,30}?มา(?:เอง|แล้ว|นาน|หลาย|ตลอด)))|^\s*ลองแล้ว(?!มา)")
OWN_NOT = re.compile(r"(?:ไม่|อย่า|ห้าม|งด|เลิก)[^\n]{0,24}$")
# the stock product templates retired 2026-12-12 (hooks.md) — distinctive fragments, matched on the OPENER only:
# a selling point later in the line ("แมตช์ได้หลายลุค") is fine, opening the clip on it is the repeat Fix hears
STOCK = re.compile(r"มีไม่กี่ชิ้น|มีบ่กี่ชิ้น|หนึ่งในนั้น|ดูแพงขึ้นทันที|ชนะขาด|เล็กแค่ฝ่ามือ|ทำได้เยอะเกินคาด|"
                   r"เหลือแค่กดปุ่มเดียว|ตัวนี้จัดให้|ไม่ต้องรีโนเวท|ขี้เกียจทำงานบ้านเหมือนกัน|ข้อแรกเลยคือ|"
                   r"ใช้แทนตัวที่เคยใช้|หายากนะ|แล้วผิวเปลี่ยน|แล้วผมเปลี่ยน|แมตช์ได้หลายลุค|ไม่เคยพลาด|ดีไซน์โดน|ไม่อยากถอด|"
                   r"ไม่เคยเหลือ|ของกินเล่นที่ไม่ต้องรู้สึกผิด|เปิดถุงแล้วหยุดไม่ได้|หยิบอันนี้ตลอด|ต้องลองเองถึงจะเข้าใจ|"
                   r"ซื้อแล้วไม่เสียดาย|ต้องมีตัวนี้ติดไป|ลูกชอบ\s*แม่ก็สบาย|ที่อยากให้รู้จัก")
PROBLEM_LINE = re.compile(r"^\s*😣\s*ปัญหาลูกค้า\s*[:：]\s*(.*)$", re.M)
THAI = re.compile(r"[ก-๙]")
# boards whose opener sells a game / brand film, not a fix for a buyer's problem
NOT_PRODUCT_ID = re.compile(r"^(?:game|gph|pft)-")
GAME_PRODUCT = re.compile(r"\b(?:PS[3-5]|PS VITA|Xbox|NSW|Nintendo|Switch[- ]?2|SW[- ]?2|GAME)\b|ตลับเกม|แผ่นเกม|เกม(?!มิ่ง)", re.I)


def vo_lines(board):
    return boardread.voice(board)


def opener(line, n=2):
    """The hook = the first phrases of shot 1's line (Thai breaks phrases with spaces)."""
    return " ".join([p for p in re.split(r"\s+", line or "") if p][:n])


def applies(hook_id="", product="", mode=""):
    if mode == "gameplay" or NOT_PRODUCT_ID.match(hook_id or ""):
        return False
    return not GAME_PRODUCT.search(product or "")


def own_use(text):
    """The words that say somebody on the team used the product: [str]."""
    t = str(text or "").replace("\\N", " ")
    return list(dict.fromkeys(m.group(0).strip() for m in OWN_USE.finditer(t) if not OWN_NOT.search(t[:m.start()])))


def own_use_problems(texts, his=()):
    """texts = [(where, words)], his = what Fix typed for this clip: his own words make it true. -> [reason]"""
    if any(own_use(t) for t in his):
        return []
    found = [f"{where} «{h}»" for where, t in texts for h in own_use(t)]
    return [f"{', '.join(found)}: says somebody here used the product. Nobody did, and Fix did not write it (stokke-jetkids 2026-12-31). "
            "Say what the listing says, or what the picture shows"] if found else []


def problems(board, hook_id="", product="", mode=""):
    """-> [reason] for a product board; [] when it passes or the rule does not apply (game / 🎬 footage)."""
    if not applies(hook_id, product, mode):
        return []
    probs = []
    m = PROBLEM_LINE.search(board or "")
    if not m or len(THAI.findall(m.group(1))) < 6:
        probs.append("no `😣 ปัญหาลูกค้า: <ปัญหาของคนซื้อ>` line — write the buyer's problem this product answers "
                     "(from the listing / ad), then open shot 1's พากย์ on it (templates/hooks.md → Pain-point opener)")
    lines = vo_lines(board)
    personal = sorted({h.group(0) for ln in lines for h in PERSONAL.finditer(ln)})
    if personal:
        probs.append(f"personal-use claim in the voiceover ({' / '.join(personal)}) — nobody on the team used the "
                     "product; say the buyer's problem instead")
    if lines:
        hook = opener(lines[0])
        stock = sorted({h.group(0) for h in STOCK.finditer(hook)})
        if stock:
            probs.append(f"the hook '{hook}' opens on a retired stock template ({' / '.join(stock)}) — Fix 2026-12-12: "
                         "hooks all sound the same; open on the 😣 problem instead")
    return probs


def prompt_problem(script):
    """The shot prompt's spoken line (ctarule.voiceover) — a personal-use claim costs credits to hear."""
    hits = sorted({h.group(0) for h in PERSONAL.finditer(script or "")})
    return (f"personal-use claim in the voiceover ({' / '.join(hits)}) — nobody on the team used the product "
            "(hookrule.py, Fix 2026-12-12)") if hits else ""


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    text = open(sys.argv[1], encoding="utf-8").read()
    why = problems(text, *(sys.argv[2:4]))
    if why:
        sys.exit("\n".join(why))
    print("ok")
