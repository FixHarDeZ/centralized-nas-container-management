"""✋ = two hands and the product. Words that put a person in front of the camera are refused before a credit is spent.

hanse-uv-10 and bimosonic-10 2027-01-01: «she looks at the camera and speaks the opening line», «smiles warmly at the camera» came over from a 🧑 spec,
and Flow drew the whole woman in nearly every second of both clips. Fix: «บอกทำคลิปมือแต่ได้เป็นคลิปพรีเซ็นเตอร์».
"""
import re

WHO = r"(?:she|he|presenter|(?:wo)?man|lady|girl|boy|person|model|mother|father)"
SHOWN = [re.compile(x, re.I) for x in (
    r"\bsmil(?:e|es|ing)\b|\bgrin(?:s|ning)?\b",
    r"\b(?:looks?|looking|glanc(?:es?|ing)|gaz(?:es?|ing)|star(?:es?|ing)|nods?|nodding|wav(?:es?|ing))\s+(?:\w+\s+){0,2}?(?:at|to|toward|towards|into)\s+(?:the\s+)?"
    r"(?:camera|lens|viewers?|audience)\b",
    rf"\b{WHO}\s+(?:\w+ly\s+)?(?:turns|faces)\s+(?:(?:back|to|toward|towards)\s+)*(?:the\s+)?(?:camera|lens|viewers?)\b",   # «turns it toward the camera» = the product
    rf"\b{WHO}\s+(?:\w+ly\s+)?(?:says?|speaks?|talks?|narrates?|introduces)\b",
    r"\b(?:speaks?|speaking|talks?|talking|says?|saying)\s+(?:\w+\s+){0,2}?(?:to|into|at)\s+(?:the\s+)?(?:camera|lens|viewers?|audience)\b",
    r"\b(?:speaks?|speaking|says?|saying|delivers?|narrates?)\s+(?:the|her|his)\s+(?:\w+\s+){0,2}?(?:line|hook|script|voice-?over)\b",
    r"\b(?:her|his|(?:wo)?man's|person's|presenter's)\s+(?:(?:smiling|whole|upper|own|happy|surprised|tired)\s+)?(?:face|head(?!\s*(?:band|phone|set|lamp))|eyes?|mouth|"
    r"lips|cheeks?|chin|forehead|nose|hair(?!\s*(?:dryer|drier|clip|brush|band|tie|comb|straightener|oil|spray|trimmer)))\b",
    r"\b(?:the|a)\s+presenter\b",
    r"ยิ้ม|มอง(?:มาที่|ไปที่|มาทาง|เข้า|ตรงมาที่)?\s*กล้อง|พูด(?:กับ|เข้า|ใส่)\s*กล้อง|ใบหน้า|หันหน้า(?:เข้า|มาที่|หา)",
)]
OUTSIDE_RE = re.compile(r"\b(?:out of|outside|beyond|off)\s+(?:the\s+)?(?:frame|picture|shot|view)\b|\b(?:not|never|nor|un)\s*(?:visible|shown|seen|appears?|enters?|in (?:the )?frame)\b|"
                        r"\bcropped (?:out|off)\b|นอกเฟรม|นอกภาพ", re.I)
ABSENT_RE = re.compile(r"\b(?:no|without|never|not|nobody|cannot|doesn't|don't|isn't)\b[^,.;]*(?:,\s*(?:no|nor|or)\b[^,.;]*)*|(?:ไม่|ห้าม)(?:มี|เห็น|โชว์|ให้เห็น)?[^\s,.;]*", re.I)
NUMBERED_RE = re.compile(r"^\d+\.\s", re.M)


def hits(text):
    """The words of `text` that show a person; what the text says is absent or out of the frame does not count."""
    out = []
    for part in re.split(r"[.;\n]", str(text or "")):
        if OUTSIDE_RE.search(part):
            continue
        part = ABSENT_RE.sub(" ", part)
        out += [m.group(0).strip() for rx in SHOWN for m in rx.finditer(part)]
    return list(dict.fromkeys(out))


def _list(v):
    return v if isinstance(v, list) else [v] if v else []


def spec_problems(spec):
    rows = [("presenter", spec.get("presenter")), ("set", spec.get("set"))]
    for k, s in enumerate(spec.get("shots") or [], 1):
        rows += [(f"shot {k} {name} {i}", x) for key, name in (("actions", "action"), ("hands", "hands"), ("extra", "extra"))
                 for i, x in enumerate(_list(s.get(key)), 1)]
    bad = [f"{where}: {', '.join(f'«{h}»' for h in found)}" for where, x in rows if (found := hits(x))]
    if str(spec.get("presenter") or "").strip():
        bad = [b for b in bad if not b.startswith("presenter: ")] + ["`presenter` is filled in: a ✋ spec has none"]
    return [_why("; ".join(bad))] if bad else []


def prompt_problem(text):
    """shot<K>.txt: the numbered actions only, the fixed blocks talk about captions and speech on purpose."""
    found = [h for ln in str(text or "").splitlines() if NUMBERED_RE.match(ln) for h in hits(ln)]
    return _why(", ".join(f"«{h}»" for h in dict.fromkeys(found))) if found else ""


def _why(what):
    return (f"a ✋ clip shows two hands and the product, never a person: {what}. Flow draws the whole woman from these words (hanse-uv-10, bimosonic-10 01-01). "
            "Write what the hands do and how the camera moves; the voice is added in post, nobody speaks it")
