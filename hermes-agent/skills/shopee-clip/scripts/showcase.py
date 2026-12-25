#!/usr/bin/env python3
"""📦 (product only, no person) = a product SHOW: what its board and its spec must hold.

Fix 2026-10-31: "ถ้าคลิปสินค้าแนวโชว์ตัวสินค้า อยากให้ทำแบบโชว์สินค้าแบบจัดเต็ม อลังการ เสียงสีแสงอลังการที่สุด"; 2026-12-19: "ใช่ขอแบบ
อลังกว่าเดิม". Both 12-19 orders said อลังการที่สุด and got `a plain light-grey studio floor … empty backdrop` with one 8 s
turntable beat (baseus-qpow3) and `a plain light studio backdrop, soft even light` (remax-fp60): the showcase recipe sat in
templates/styles.md, which no 📦 step opens, and the style card in the prompt asked for soft light, a smile and the product
held up by hand. So the look is in the 📦 style card (templates/style-card.md) and these checks refuse a plain one.

  spec_problems(spec)  -> problem lines for shots.json      SHOWCASE_OK=1 = his order asks for a plain / calm look
  people_hits(spec)    -> person words in a product-only prompt    PEOPLE_OK=1 = the word names the product (a doll's hands)
  board_problems(text) -> problem lines for board.txt
"""
import os
import re

import boardread

OVERRIDE = "SHOWCASE_OK"
PEOPLE_OVERRIDE = "PEOPLE_OK"
MIN_MOVES = 3               # of the four, over the whole clip (baseus 0, remax 1, deli-battery 2, airnub 2)
MOVES = {
    "push-in": re.compile(r"\bpush(?:es|ing)?\b(?:\s+\w+){0,2}?[\s-]+(?:in|closer|toward)\b|\bdoll(?:y|ies)\b|\bzoom\w*|"
                          r"\b(?:camera|lens|shot)\b[^.;,]{0,40}\b(?:rush|glid|div|fl|mov|track|sweep)\w*\s+(?:\w+\s+){0,2}?"
                          r"(?:in|into|closer|toward)\b|พุ่งเข้า|ดันเข้า|ดันกล้อง|ซูม|เลื่อนเข้า|push[- ]?in", re.I),
    "orbit": re.compile(r"\borbit\w*|\barc(?:s|ing)?\s+(?:\w+\s+){0,2}?(?:around|round)\b|\bcamera\b[^.;,]{0,30}\b(?:circl|around)\w*|"
                        r"โคจร|กล้องวน|กล้องหมุนรอบ|วนรอบ", re.I),
    "macro": re.compile(r"\bmacro\b|\b(?:extreme\s+)?close[- ]?up\b|มาโคร|โคลสอัพ|โคลสอัป|ระยะประชิด", re.I),
    "hero": re.compile(r"\bhero\b|\blow[- ]angle\b|\bpull(?:s|ing)?\s+back\b|\bfill(?:s|ing)?\s+the\s+frame\b|"
                       r"\bcamera\b[^.;,]{0,30}\b(?:tilt|ris|cran)\w*|ฮีโร่|มุมเสย|เต็มเฟรม|เต็มจอ|ถอยกล้อง", re.I)}
PLAIN_RE = re.compile(
    r"\b(?:plain|empty|seamless|bare|blank|featureless)\b[^.;]{0,30}?\b(?:backdrop|background|studio|floor|table(?:top)?|surface|wall)\b|"
    r"\b(?:backdrop|background)\s+(?:is\s+|stays\s+)?(?:plain|empty|bare|blank)\b|"
    r"\b(?:white|beige|neutral|(?:light|pale)[- ]gr[ea]y)\b[^,.;]{0,12}?\b(?:backdrop|background|studio)\b|\b(?:soft\s+)?even\s+(?:studio\s+)?light", re.I)
LIGHT_RE = re.compile(
    r"\brim[- ]?light|\blight\s+(?:sweep|streak|beam|trail|ring)s?|\bbeams?\b|\bspot\s?lights?\b|\bneon\b|\bglow\w*|\bsparkl\w*|"
    r"\bback[- ]?lit\b|\bshimmer\w*|\b(?:lens\s+)?flares?\b|\bsun(?:light|beams?|set|rise|\s+rays?)?\b|\bgolden hour\b|\bvolumetric\b", re.I)
# the board (Thai shot lines)
BOARD_PLAIN_RE = re.compile(r"พื้น(?:หลัง)?(?:สตูดิโอ)?(?:สี)?(?:เทาอ่อน|เทา|ขาว|เรียบ)|ฉากเรียบ|ฉากโล่ง|แสงนุ่ม")
BOARD_LIGHT_RE = re.compile(r"rim|แสง|นีออน|ประกาย|ไล่สี|ไล่เฉด|สปอ[ตท]ไล[ทต]", re.I)
BOARD_SIDE = ("⚠", "💳", "📎", "🔎", "📌", "😣", "🎨", "📊", "🔁", "ฮุก")
# person words. "no hands" / "without people" say nothing is there; มือถือ, เครื่องมือ, a hand blender name products
ABSENT_RE = re.compile(r"\b(?:no|without|zero|never)\s+(?:\w+\s+){0,2}?(?:people|persons?|humans?|hands?|fingers?|faces?|models?)\b"
                       r"(?:\s*(?:,|or|and)\s*(?:no\s+)?(?:people|persons?|hands?|fingers?|faces?)\b)*|"
                       r"(?:ไม่มี|ห้ามมี|ไม่เห็น)\s*(?:คน|มือ)(?:\s*(?:และ|หรือ|/|,)?\s*(?:คน|มือ))*", re.I)
NAMES_RE = re.compile(r"มือถือ|เครื่องมือ|คู่มือ|มือสอง|มือจับ|ลายมือ|(?:hour|minute|second|clock|watch)\s+hands?\b|"
                      r"\bhand[- ]?(?:held|blender|mixer|cream|wash|soap|gel|towel|fan|warmer|vacuum|grip|bag|strap|le|made)s?\b|"
                      r"\bfinger[- ](?:loop|grip|ring|hole|strap)s?\b|\bpalm[- ](?:tree|oil|rest|leaf)\w*|"
                      r"\b(?:left|right)[- ]hand\s+(?:side|edge|corner)|\b(?:palm|hand|fist|finger(?:tip)?|thumb)[- ]sized\b", re.I)
PERSON = (r"\b(?:she|her|hers|he|his|him|presenter|someone|person|people|smil(?:e|es|ing))\b|"
          r"\b(?:an?|the|young|thai)\s+(?:woman|man|girl|boy|lady)\b|"                    # not Spider-Man, Game Boy
          r"ยิ้ม|พรีเซนเตอร์|เธอ|ผู้หญิง|ผู้ชาย")
HOLD = r"|\b(?:hands?|fingers?|fingertips?|thumbs?|palms?)\b|ถือ|มือ|นิ้ว|หยิบ"
PERSON_RE, BODY_RE = re.compile(PERSON, re.I), re.compile(PERSON + HOLD, re.I)


def _moves(text):
    return [k for k, rx in MOVES.items() if rx.search(text)]


def _found(rx, text):
    t = NAMES_RE.sub(" ", ABSENT_RE.sub(" ", text))
    return sorted({m.group(0).lower() for m in rx.finditer(t)})


def people_hits(spec):
    """-> ['size: hand', 'shot 1 action 2: she', …]. A product line may name a part (`a finger loop`), so there only a person counts."""
    rows = [("set", BODY_RE, spec.get("set")), ("size", BODY_RE, spec.get("size"))]
    rows += [(f"product line {i}", PERSON_RE, x) for i, x in enumerate(spec.get("product") or [], 1)]
    for k, s in enumerate(spec.get("shots") or [], 1):
        rows += [(f"shot {k} {key[:-1] if key == 'actions' else key} {i}", BODY_RE, x)
                 for key in ("actions", "extra") for i, x in enumerate(s.get(key) or [], 1)]
    return [f"{where}: {', '.join(h)}" for where, rx, x in rows if (h := _found(rx, str(x or "")))]


def spec_problems(spec):
    probs = []
    who = [] if os.environ.get(PEOPLE_OVERRIDE) else people_hits(spec)
    if spec.get("presenter"):
        who.insert(0, "`presenter` is set")
    if who:
        probs.append(f"person words in a 📦 prompt ({'; '.join(who[:5])}): nobody is in this clip, and a hand named there gets "
                     "drawn. `size` = `palm-sized` alone, or against the stage (`about a third as wide as the plinth`); an action = "
                     f"what the camera, the light and the product do ({PEOPLE_OVERRIDE}=1 when the word names the product itself)")
    if os.environ.get(OVERRIDE):
        return probs
    stage = str(spec.get("set") or "")
    plain = PLAIN_RE.search(stage)
    if plain or not LIGHT_RE.search(stage):
        probs.append((f"the `set` is plain (`{plain.group(0)}`)" if plain else "the `set` names no light effect")
                     + ": 📦 is a show (Fix 10-31, 12-19 «ขอแบบอลังกว่าเดิม»). Write a stage: a glossy plinth, a vivid backdrop that "
                     "contrasts with the product's colour, a two-tone rim light, light streaks and sparkles behind it, a reflection "
                     "(references/product-mode.md → The show)")
    acts = " ".join(str(a) for s in spec.get("shots") or [] for a in s.get("actions") or [])
    got = _moves(acts)
    if len(got) < MIN_MOVES:
        probs.append(f"the camera does {', '.join(got) or 'nothing'}; a 📦 clip needs {MIN_MOVES} of: push-in, orbit (about 45 "
                     "degrees), macro on the selling point, hero finish (references/product-mode.md → The show)")
    if probs:
        probs[-1] += f" ({OVERRIDE}=1 only when his order asks for a plain / calm look)"
    return probs


def board_problems(text):
    """The board sells what will render: the stage and the camera moves stand on it before he taps."""
    if os.environ.get(OVERRIDE):
        return []
    body = "\n".join(re.split(r"—\s*พากย์", ln, maxsplit=1)[0] for ln in boardread.norm(text).splitlines() if not ln.strip().startswith(BOARD_SIDE))
    probs = []
    plain = BOARD_PLAIN_RE.search(body)
    if plain or not BOARD_LIGHT_RE.search(body):
        probs.append(f"ฉากเรียบ (`{plain.group(0)}`)" if plain else "no light / stage on it")
    got = _moves(body)
    if len(got) < MIN_MOVES:
        probs.append(f"camera moves named: {', '.join(got) or 'none'} (needs {MIN_MOVES} of กล้องพุ่งเข้า / โคจร / มาโคร / จบเต็มเฟรม)")
    return probs
