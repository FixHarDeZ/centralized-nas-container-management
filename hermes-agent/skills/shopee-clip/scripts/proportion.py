#!/usr/bin/env python3
"""The product's proportions in words, from its real size; a boxed game is its case. Stdlib only.

Review 2026-12-26, three clips of one afternoon: the real size was on the job and no prompt said what SHAPE it makes.
- samsung-odyssey-g3: "a flat wide black monitor panel", "as wide as a forearm" -> a screen 1.42 and 1.24 as wide as it is tall (real 1.78).
- tixx-carpet-17000: 41.5 x 35.5 x 20 cm on the job, "as big as a small suitcase" in the prompt -> an upright drum for a long, low machine.
- kirby-switch2-2: "one flat card ... never a game case" for a (GAME KEY CARD) listing -> she shows a thin card; the buyer gets a red case. An hour
  later the same kind of listing written as `a flat rectangular game box` came out right.
Flow gets no numbers on screen, so the prompt carries a fraction in words (refshape.words), the form shotbuild.outline_values reads back.
"""
import os
import re

import refshape
import shotbuild

OVERRIDE = "PROPORTION_OK"          # a folded / hanging / soft thing whose listed box is not its outline
CASE_OVERRIDE = "GAME_CARD_OK"      # the thing he sells is the bare card
TOL = 1.25                          # written vs real, either way
SCREEN_NOT_RE = re.compile(r"notebook|laptop|โน[้๊]?[ตท]บุ๊?[กค]|tablet|แ[ทต][ป็]*เล็ต|\bipad\b|\bpad\b|phone|โทรศัพท์|มือถือ|console|handheld|เครื่องเล่นเกม", re.I)
WIDE_RE = re.compile(r"21\s*:\s*9|ultra\s*-?wide|อัลตร้าไวด์|3440|2560\s*[x×]\s*1080", re.I)
NUM = r"(\d+(?:\.\d+)?)"
BOX_RE = re.compile(NUM + r"\s*(?:cm|ซม\.?|mm|มม\.?|นิ้ว|inch(?:es)?|in|\"|″)?\s*[x×*]\s*" + NUM + r"\s*(?:cm|ซม\.?|mm|มม\.?|นิ้ว|inch(?:es)?|in|\"|″)?\s*[x×*]\s*" + NUM, re.I)
BIG_CM = 20.0                       # smaller things fit in a hand: `size` says enough
UNEVEN = 1.7                        # longest / shortest side: below it a block is a block
LOW_RE = re.compile(r"\b(?:low|flat|squat|shallow|short)\b[^.;]{0,40}\b(?:long|wide|broad)\b|\b(?:long|wide|broad)\b[^.;]{0,40}\b(?:low|flat|squat|shallow|short)\b|"
                    r"\b(?:tall|slim|narrow|upright)\b[^.;]{0,30}\b(?:tall|slim|narrow|thin|column|tower)\b|\bflat\b(?!\s+(?:\w+\s+)?(?:base|surface|floor|bottom|counter|table|top|head)\b)", re.I)


def _text(spec):
    return " ".join(shotbuild._lines(spec, ("product", "size")))


def screen_ratio(title, real_size):
    """16:9 / 21:9 of a monitor or TV sized by its diagonal, else None. A notebook or a tablet is not its panel."""
    rs = real_size or {}
    both = f"{title or ''} {rs.get('text') or ''}"
    return None if not rs.get("diagonal") or SCREEN_NOT_RE.search(both) else 21 / 9 if WIDE_RE.search(both) else 16 / 9


def uneven(real_size):
    """shortest / longest side of a listed A x B x C that is plainly not a block, else None. Which one is the height is in the picture, not in the
    order of the figures (a carpet cleaner is L x W x H, a backpack H x W x D)."""
    m = BOX_RE.search(str((real_size or {}).get("text") or ""))
    if not m or float((real_size or {}).get("max_cm") or 0) < BIG_CM:
        return None
    a = sorted(float(x) for x in m.groups())
    return a[0] / a[2] if a[0] > 0 and a[2] / a[0] >= UNEVEN else None


def problems(spec, title, real_size, soft=False):
    if os.environ.get(OVERRIDE) or soft:
        return []
    text = _text(spec)
    want = screen_ratio(title, real_size)
    if want:
        vals = shotbuild.outline_values(text)
        if any(max(v, want) / min(v, want) <= TOL for _, v in vals):
            return []
        said = f"the prompt says `{vals[0][0]}`" if vals else "no product line says how wide the screen is for its height"
        return [f"a {'21:9' if want > 2 else '16:9'} screen and {said}: Flow draws a squarer one (samsung-odyssey-g3 12-26: 1.24 and 1.42 for 1.78). Write "
                f"`the screen is {refshape.words(want)}` in a product line and in `size` ({OVERRIDE}=1: the panel is not that shape)"]
    want = uneven(real_size)
    if want and not (shotbuild.OUTLINE_RE.search(text) or LOW_RE.search(text)):
        part = refshape.words(want).split(" as ")[0]                         # "about half"
        return [f"the real size is {real_size['text'].strip()[:60]} and no product line says what shape that makes: Flow drew an upright drum for a long, low "
                f"machine (tixx-carpet-17000 12-26). The shortest side is {part} the longest; see in the picture which one is the height and write it in a "
                f"product line: lying low = `{part} as tall as it is long`, standing = `{part} as wide as it is tall`, thin = `{part} as deep as it is long, "
                f"flat` ({OVERRIDE}=1: folded, hanging, or that is the box it comes in)"]
    return []


# ---------------------------------------------------------------- a boxed game
GAME_RE = re.compile(r"game[- ]?key[- ]?card|แผ่นเกม|ตลับเกม|เกม\s*(?:switch|ps ?[45]|xbox|nintendo)|"
                     r"(?:\bswitch(?:[- ]?2)?\b|\bnsw2?\b|\bps ?[45]\b|\bplaystation|\bxbox|\bnintendo)(?=.*(?:\b(?:edition|eng|asia|zone ?\d|multi|pre-?order|ภาษา|deluxe|remaster(?:ed)?|dx)\b|พรีออเดอร์|ซับไทย))", re.I)
NOT_GAME_RE = re.compile(r"controller|จอย|เคส|กระเป๋า|ฟิล์ม|\b(?:dock|headset|case|cover|bag|charger|stand|cable|grip|ssd|console|skin|adapter|holder|cooler|fan|wheel|"
                         r"keyboard|mouse|monitor|gift card|eshop|figure|amiibo|plush|microsd|sd card)\b|บัตร|โค้ด|พวงมาลัย|ที่ชาร์จ|แท่น|หูฟัง|พัดลม|เครื่องเกม|เครื่องเล่น|จอ|"
                         r"สาย|ชั้น|ที่แขวน|ตุ๊กตา|เมมโมรี|การ์ดความจำ", re.I)
NO_CASE_RE = re.compile(r"\b(?:never|not|no|without|isn't|rather than|instead of)\b[^.;,]{0,40}\b(?:case|box|package)\b", re.I)
CASE_RE = re.compile(r"\b(?:case|box|boxed|package)\b", re.I)


def is_game(title):
    return bool(GAME_RE.search(title or "") and not NOT_GAME_RE.search(title or ""))


def game_problems(spec, title):
    if os.environ.get(CASE_OVERRIDE) or not is_game(title):
        return []
    text = " ".join(shotbuild._lines(spec, ("product", "size")))
    if CASE_RE.search(NO_CASE_RE.sub(" ", text)):
        return []
    return ["the listing is a boxed game and no product line calls it a case: she would show a thin card, the buyer gets a case with the cover art on it "
            "(kirby-switch2-2 12-26, `one flat card … never a game case`; GAME KEY CARD is what lies inside). Write `a flat rectangular game case, <colour> plastic "
            f"edge, the cover art printed on its front` and its size as a case (a little taller than her palm). {CASE_OVERRIDE}=1 only when the card alone is sold"]
