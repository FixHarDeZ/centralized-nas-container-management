#!/usr/bin/env python3
"""What Fix ordered to SEE, and a screen that is on, have to be in the prompt. Pure rules, stdlib only.

huawei-watch-d3-mocha 2026-12-22: he wrote «โชว์เรื่องใช้วัดความดันเลือดได้»; shots.json said `sleek black screen` / `flat black screen` in
four places and `the black screen shows a … graphic` in one half-sentence, and the clip never showed a reading. huawei-pura-x-max
12-23: the listing's phone glows with a purple wallpaper, the prompt said `wide dark screen`, Flow drew a phone switched off.

  must_show  [{"shot": 2, "words": "<copied from that shot's actions>"}]   needed when his order says โชว์ … / ให้เห็น …
  screen     "lit: <what it shows, no digits>" or "off: <why>"             needed when the product has a screen
"""
import re

SHOW_OVERRIDE, SCREEN_OVERRIDE = "SHOW_OK", "SCREEN_OK"
ASK_RE = re.compile(r"\S*(?:โชว์|ให้เห็น)[^\n]*")
ASK_MAX, WORDS_MIN = 100, 4

TITLE_RE = re.compile(r"สมาร์ท?โฟน|โทรศัพท์มือถือ|แท็บเล็ต|นาฬิกา(?:อัจฉริยะ|สมาร์ท|ดิจิ)|โน[้๊]ต?บุ๊[คก]|แล็ปท็อป|จอ(?:มอนิเตอร์|คอม|เกม)|มอนิเตอร์|"
                      r"สมาร์ททีวี|\b(?:smart\s?phone|tablet|smart\s?watch|watch\s?(?:gt|fit|d|ultra|se)?\s?\d*|notebook|laptop|monitor|"
                      r"smart\s?tv|iphone|ipad)\b", re.I)
# sold FOR a screen device: the device is a prop
FOR_RE = re.compile(r"เคส|ซอง|ฟิล์ม|กระจกกัน|สาย|ขาตั้ง|ขายึด|ที่วาง|ที่ยึด|ที่จับ|แท่น|ชาร์จ|พาวเวอร์แบงค์|กระเป๋า|เป้|หูฟัง|ปากกา|คีย์บอร์ด|เมาส์|พัดลม|"
                    r"\b(?:case|cover|film|strap|band|stand|mount|holder|dock|hub|charger|cable|power\s?bank|sleeve|bag|earbuds?|headset|"
                    r"stylus|keyboard|mouse|cooler|motherboard|psu|cpu)\b", re.I)
SCREEN_WORD = r"(?:screens?|displays?|touchscreens?)"
HAS_RE = re.compile(rf"\b{SCREEN_WORD}\b", re.I)
SMALL_RE = re.compile(rf"\b(?:small|tiny|little|narrow)\b(?:\W+\w+){{0,3}}\W+{SCREEN_WORD}\b", re.I)
DARK = r"(?:black|dark|blank|unlit|switched[- ]off|powered[- ]off|turned[- ]off)"
DARK_RE = re.compile(rf"\b{DARK}\b(?!-)(?:,?\s+(?:glass|flat|sleek|glossy|wide|large|big|smooth|inner|outer|main|front|cover)){{0,2}}\s+{SCREEN_WORD}\b"
                     rf"|\b{SCREEN_WORD}\s+(?:is|stays|remains)\s+{DARK}\b", re.I)
DIGIT_RE = re.compile(r"[0-9\u0E50-\u0E59]")


def asked(text):
    """The words of his order that name something to see, or ""."""
    m = ASK_RE.search(text or "")
    return " ".join(m.group(0).split())[:ASK_MAX] if m else ""


def flat(s):
    return " ".join(re.findall(r"[^\W_]+", str(s or "").lower()))


def show_problems(spec, ask):
    if not ask:
        return []
    shots = spec.get("shots") or []
    rows = [r for r in spec.get("must_show") or [] if isinstance(r, dict)]
    how = ("`must_show`: [{\"shot\": <n>, \"words\": \"<copied from that shot's actions: what the camera sees>\"}], one row per thing he named "
           f"({SHOW_OVERRIDE}=1 only when Fix dropped it)")
    if not rows:
        return [f"Fix ordered to see: «{ask}». Say which action draws it — {how}"]
    out = []
    for r in rows:
        k, words = r.get("shot"), flat(r.get("words"))
        acts = shots[k - 1].get("actions") or [] if isinstance(k, int) and 1 <= k <= len(shots) else None
        if acts is None:
            out.append(f"must_show: there is no shot {k!r}")
        elif len(words.split()) < WORDS_MIN or not any(f" {words} " in f" {flat(a)} " for a in acts):
            out.append(f"must_show «{ask}»: {r.get('words')!r} is not in an action of shot {k} — {how}")
    return out


def has_screen(title, outlines=()):
    """The product itself has a screen people look at: named in the title, or both blind outlines drew one that is not a small readout."""
    t = title or ""
    if FOR_RE.search(t):
        return False
    return bool(TITLE_RE.search(t)) or bool(outlines) and all(HAS_RE.search(o) and not SMALL_RE.search(o) for o in outlines)


def texts(spec):
    out = [("product", x) for x in spec.get("product") or []] + [("size", spec.get("size")), ("pitch", spec.get("pitch"))]
    for k, s in enumerate(spec.get("shots") or [], 1):
        for key in ("actions", "hands", "extra", "product"):
            v = s.get(key) or []
            out += [(f"shot {k} {key}", x) for x in (v if isinstance(v, list) else [v])]
    return [(w, str(x)) for w, x in out if x]


def screen_state(spec):
    """("lit" | "off" | None, what)"""
    kind, _, what = str(spec.get("screen") or "").partition(":")
    kind = kind.strip().lower()
    return (kind, what.strip()) if kind in ("lit", "off") and what.strip() else (None, "")


def screen_problems(spec, title, outlines=()):
    state, what = screen_state(spec)
    if state is None:
        if not has_screen(title, outlines) and not spec.get("screen"):
            return []
        return ["the product has a screen: say what is on it, `screen`: \"lit: <what the product picture shows on it, or the function Fix wants "
                "seen: shapes and colours, no digits>\", or \"off: <why>\" (pura-x-max 12-23: `dark screen` = a phone switched off in the clip)"]
    if state == "off":
        return []
    out = [f"`screen` has digits ({what[:40]!r}): Flow paints numerals wrong — say the reading in shapes (a heart icon, two rows of white figures)"] \
        if DIGIT_RE.search(what) else []
    dark = [f"{w}: `{m.group(0)}`" for w, x in texts(spec) if (m := DARK_RE.search(x))]
    if dark:
        out.append(f"the screen is lit but the words draw it off ({'; '.join(dark[:5])}): Flow draws the words. Write what is on it, or just `screen`")
    return out


def lit_words(text):
    """A read outline leaves graphics out, so a lit screen comes back as `a flat black screen`."""
    return DARK_RE.sub(lambda m: " ".join(re.sub(rf"\b{DARK}\b,?|\b(?:is|stays|remains)\b", "", m.group(0), flags=re.I).split()), str(text or ""))


def screen_line(spec):
    state, what = screen_state(spec)
    return f"SCREEN (switched on and bright in every beat): {what.rstrip('.')}." if state == "lit" else ""


def look_for(j):
    """The extra question for the identity sheet: is what he ordered to see really there."""
    ask, rows = (j.get("order") or {}).get("show"), j.get("must_show") or []
    if not ask or not rows:
        return ""
    return " ALSO, on the shot tiles only: is this visible, and in which tiles: " + "; ".join(f"\"{r['words']}\" (shot {r['shot']})" for r in rows) + "?"
