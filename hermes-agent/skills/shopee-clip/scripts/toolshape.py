#!/usr/bin/env python3
"""A hand / power tool needs its outline in the prompt, not its category name. Pure rules, stdlib only.

nailgun-1 2026-12-19 (Fix: "Nailgun gen เพี้ยนตลอดเลย"): the spec said `a powder-actuated nail gun … a black nailer head … a
trigger grip`; the shop sells a long straight barrel with a pin at the front and a small angled grip.
Flow drew the nail gun it knows, twice, and
painted the ad card's headline `10MM` on the body because the spec called it a print. The prompt has to carry the
shape part by part, front end to rear end, and no word that names another silhouette.

`shape` in shots.json (words, no digits): `front to rear: a thin steel pin, a short black ribbed cylinder, a long straight
teal barrel with a black ribbed ring round its middle, then a curved teal grip at an angle below the rear end, about a
third as long as the barrel`.
"""
import json
import re

SHAPE_OVERRIDE, PRINT_OVERRIDE = "SHAPE_OK", "PRINT_OK"
SHAPE_HEAD = "SHAPE (keep exact, front end to rear end; copy this silhouette from the attached reference image): "
# what to ask vision: the category word in the question brings the category's shape back in the answer
SHAPE_Q = ("Describe only the OUTLINE of the product in this picture, part by part, from its front end to its rear end: the form "
           "and colour of each part, where it joins the next one, and how long each part is compared with the others. Is "
           "the grip in line with the body, or at an angle under it? Do not name the kind of tool and do not guess "
           "what it is for; leave out every word and number on the picture.")

TOOL_RE = re.compile(
    r"ปืนยิง|สว่าน|ประแจ|ไขควง|คีม|เลื่อย|ค้อน|เจียร|เครื่องขัด|เครื่องเป่า|เครื่องตัด|เคียว|ปืนกาว|ปืนลม|"
    r"\b(?:wrench|drill|saw|nailer|nail\s?gun|grinder|blower|screwdriver|hammer|pliers|sander|sickle|trimmer)\b", re.I)
# a box, bag or set named before the tool IS the product: no single silhouette to describe
CONTAINER_RE = re.compile(r"กล่อง|กระเป๋า|เป้|เข็มขัด|ชุด|\d+\s*ชิ้น|\b(?:tool\s?box|tool\s?bag|bag|backpack|set)\b", re.I)

# bedding and loose cloth have no outline of their own: a fold reads as a part, a folded duvet as a wrong size (ergolab-duvet 12-20).
# Worn clothes are not here: their cut is the product.
# + review 12-22: a folded muslin / swaddle (mali scale ⚠); a disposable nappy is no cloth
SOFT_RE = re.compile(r"ผ้าอ้อม(?!\s*(?:สำเร็จรูป|ผู้ใหญ่|แบบกางเกง|แบบเทป))|สาลู|มัสลิน|ผ้าห่อตัว|\b(?:muslins?|swaddles?)\b|ผ้านวม|ผ้าห่ม|ผ้าปู|ผ้ารองที่นอน|ปลอกหมอน|ปลอกผ้านวม|ชุดเครื่องนอน|ผ้าม่าน|ผ้าเช็ด(?:ตัว|ผม|หน้า|มือ)|ผ้าขนหนู|ผ้าคลุม(?:เตียง|โซฟา|ไหล่)|"
                     r"\b(?:duvet|comforter|quilt|blankets?|bed\s?sheets?|bedding|pillow\s?cases?|curtains?|towels?)\b", re.I)
SOFT_NOT_RE = re.compile(r"ถุง|กล่อง|เครื่อง|ราว|ไม้|น้ำยา|ตะกร้า|ชั้น|คลิป|หนีบ|แขวน|\b(?:rack|hanger|box|bag|dryer|warmer|clips?)\b", re.I)

PART_SPLIT_RE = re.compile(r"[,;→]|\bthen\b|\bwith\b")
PLACE_RE = re.compile(r"\b(?:front|rear|back|top|bottom|under|underneath|below|behind|above|in line|beneath)\b", re.I)
RATIO_RE = re.compile(r"\b(?:half|third|quarter|quarters|thirds|twice|times)\b|\bas (?:long|wide|thick|tall|deep) as\b|"
                      r"\b(?:longer|shorter|wider|thicker|thinner|taller|narrower|slimmer) than\b|"
                      r"\bsame (?:length|width|thickness|height)\b", re.I)
DIGIT_RE = re.compile(r"[0-9\u0E50-\u0E59]")

# (title, the category word in the prompt, what in `shape` makes that word true, how Flow draws the word, what `shape` lacks)
PULLS = (
    (re.compile(r"ตะปู|\bnail", re.I), re.compile(r"\bnail[\s-]?(?:gun|er|driver)s?\b", re.I),
     re.compile(r"\bmagazine\b", re.I), "a pistol body with a nail magazine", "magazine"),
    # matikaili-wrench-graphic 12-19: an in-line teal barrel with an angled handle and no battery came back as a pistol-grip
    # impact wrench. A hand wrench / a drill BIT has no such twin, so only powered titles
    (re.compile(r"ประแจ(?:กระแทก|ไฟฟ้า|ลม)|ประแจ[^\n]{0,20}ไร้สาย|(?<!ดอก)สว่าน|\bimpact\b|\bcordless\b|\bdrill\b(?!\s*bit)", re.I),
     re.compile(r"\b(?:(?:impact|cordless|electric|power)\s+)*(?:wrench(?:es)?|drills?)\b(?!\s*bit)|\bimpact\s+(?:gun|driver)s?\b", re.I),
     re.compile(r"\bbatter(?:y|ies)\s+(?:foot|pack|base|block|box)\b|\b(?:power\s+)?cord\b|\bair\s+hose\b", re.I),
     "a pistol grip with a battery foot under it", "battery pack or cord"),
)

PRINT_RE = re.compile(r"\b(?:print(?:ed)?|figure|marking|engraved|lettering|written|logo|decal)\b", re.I)
TOKEN_RE = re.compile(r"[A-Za-z]*\d[\w./]*", re.I)


# a picture of a pack: its outline is a box with two tubes inside (senka) or a pyramid of rolls (trashbag), not the piece in her hand
PACK_RE = re.compile(r"^\W*(?:front[^:]{0,12}:\s*)?(?:two|three|four|five|six|several|many|a (?:pair|pile|stack|set) of)\b(?! (?:round|silver|black) \w+ "
                     r"(?:mesh )?heads?)|\bseveral\b|\bpyramid\b|\bpile\b|\binside (?:are|is|it)\b|\b(?:holds?|holding|contain(?:s|ing)) (?:two|several|many) "
                     r"(?:identical |rows of )|\brows of\b|\bwith a pile\b", re.I)


def is_pack(outline):
    """The outline describes several pieces, not the one product the prompt must draw."""
    return bool(PACK_RE.search(str(outline or "")))


def prompt_words(outline):
    """The read outline as it may enter the prompt: no digit, no word the graphics gate keeps out (a `label` is drawn as a caption)."""
    t = DIGIT_RE.sub("", str(outline))
    for rx, to in ((r"\blabels?\b", "panel"), (r"\bpill[- ]shaped\b", "oval"), (r"\bpills?\b", "oval piece"), (r"\bcaptions?\b", "strip"),
                   (r"\bfonts?\b|\bsubtitles?\b", "")):
        t = re.sub(rx, to, t, flags=re.I)
    return " ".join(t.split())


def is_tool(title):
    t = title or ""
    m, c = TOOL_RE.search(t), CONTAINER_RE.search(t)
    return bool(m and (not c or m.start() < c.start()))


def is_soft(title):
    """The product itself is bedding / a loose cloth, not a thing that holds, dries or washes one."""
    t = title or ""
    m = SOFT_RE.search(t)
    return bool(m and not SOFT_NOT_RE.search(t[:m.start()]) and not re.search(r"\b(?:rack|hanger|dryer|warmer|clips?)\b", t[m.end():m.end() + 12], re.I))


def prompt_text(spec):
    """Every spec field that reaches the English prompt, except the Thai line and `shape` itself."""
    keep = {k: spec.get(k) for k in ("presenter", "set", "product", "size")}
    shots = [{k: s.get(k) for k in ("actions", "hands", "extra")} for s in spec.get("shots") or []]
    return json.dumps([keep, shots], ensure_ascii=False)


def shape_why(shape):
    """What is missing in the `shape` line -> [reasons]."""
    s = str(shape or "").strip()
    if not s:
        return ["it is missing"]
    why = []
    if DIGIT_RE.search(s):
        why.append("it has digits (Flow paints numerals)")
    if sum(len(p.split()) >= 2 for p in PART_SPLIT_RE.split(s)) < 3:
        why.append("it names fewer than 3 parts")
    if not PLACE_RE.search(s):
        why.append("no word says where a part sits (front / rear / under / in line)")
    if not RATIO_RE.search(s):
        why.append("no part is measured against another (`about three times as long as the handle`)")
    return why


def problems(spec, title, card=False, env=None):
    """-> problem lines for a tool's spec, [] = fine or not a tool."""
    import os
    env = os.environ if env is None else env
    if not is_tool(title):
        return []
    out, shape = [], str(spec.get("shape") or "")
    if not env.get(SHAPE_OVERRIDE):
        if why := shape_why(shape):
            out.append("a tool: the spec needs `shape`, its outline in words from front end to rear end, and " + "; ".join(why)
                       + ". One vision_analyze on the job's ref (not the memory of what such a tool looks like): \"" + SHAPE_Q
                       + "\" Then write e.g. `front to rear: a thin steel pin, a short black ribbed cylinder, a long straight teal barrel, "
                       "then a curved teal grip at an angle below the rear end, about a third as long as the barrel` (nailgun-1 12-19: "
                       f"two gens drew another tool; templates/clip-prompt.md → Shape of a tool; {SHAPE_OVERRIDE}=1 only "
                       "when the product has no tool silhouette)")
        for title_re, word_re, true_re, drawn, lacks in PULLS:
            hits = sorted({h.lower() for h in word_re.findall(prompt_text(spec) + " " + shape)})
            if hits and title_re.search(title) and not true_re.search(shape):
                out.append(f"{' / '.join(f'`{h}`' for h in hits)} makes Flow draw {drawn}, and `shape` has no {lacks}: call it by "
                           "its form everywhere (`the long teal barrel tool`), the Thai line may keep the real name. Really there "
                           f"in the picture? Say where in `shape`")
    if card and not env.get(PRINT_OVERRIDE):
        named = {t.lower() for t in TOKEN_RE.findall(title)}
        bad = sorted({t for x in [*(spec.get("product") or []), shape] if PRINT_RE.search(str(x))
                      for t in TOKEN_RE.findall(str(x)) if t.lower() in named})
        if bad:
            out.append(f"{' / '.join(f'`{b}`' for b in bad)} is written as a print on the product, but the ref is the shop's ad card and "
                       "that is its headline: take it out (nailgun-1 12-19: Flow painted it on the body, each gen in another "
                       f"place). Really on the body in the picture, seen zoomed in: {PRINT_OVERRIDE}=1")
    return out
