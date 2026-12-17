#!/usr/bin/env python3
"""Build every shot<K>.txt of a Flow job from one small spec, so no prompt is copied from an older job by hand.

hyundai-keem-pump 2026-12-08: writing shot1.txt + shot2.txt took one 32k-token model call (15 min) spent copying
two older jobs' files and swapping product, beats and VO. Every fixed block (style card, ON-SCREEN TEXT, voiceover
suffix, visual-style / location / rules lines) is read here from the reference files that own it, so the prompt
always carries today's wording; the spec carries only what is new for this product.

  clipjob.py shots <job> --spec <workdir>/shots.json      # writes shot1.txt … and runs the prompt gates

shots.json:
{
  "pitch": "Thai pitch line: the pain, then the product as the fix",
  "presenter": "The presenter is the attached character chip — <recorded look>, wearing … (🧑, a man too; omit for 📦/✋)",
  "set": "the shared set, one line (no location named in an action)",
  "product": ["Product structure (keep exact): …", "Physical counts …", "Stray-prop prohibition: …", "…"],
  "size": "palm-sized: the whole charger fits inside her closed hand, shorter than her fingers",   # words, no digits

  "shots": [
    {"actions": ["(0-2 วิ) … holds it beside her cheek, at shoulder height, front side to the camera", "(2-4 วิ) …"],
     "hands": ["left = …; right = …; products = …", "…"],          # one per action (🧑/✋)
     "vo": "the Thai line, spoken in this shot",                     # 🧑 only
     "extra": ["optional extra lines for this shot only"]}
  ]
}
`size` (every Flow mode, Fix 2026-12-11 "size สินค้าไม่ค่อยตรงกับของจริง"): the real size in WORDS against the
hand / body (no digits, a model number like `16-inch` included: write `a big-screen laptop`; Flow paints numerals and
size numbers never reach the clip). Lite drew small rigid products
~1.4-2x too big and let them grow inside one shot when no prompt said how big they are.
Family cast (references/kids-mode.md): the mother/child lines are added from the job; the spec writes none.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import liftrule  # noqa: E402
import literule  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
STYLE_CARD = os.path.join(SKILL, "templates", "style-card.md")
CLIP_PROMPT = os.path.join(SKILL, "templates", "clip-prompt.md")
PRESENTER_POST = os.path.join(SKILL, "references", "presenter-post.md")

HANDS_HEADER = ("HANDS AND LIMBS: exactly TWO arms and TWO hands in every frame, never a third arm or an extra hand; "
                "nothing floats in mid-air — every product is worn, held in a hand or resting on a surface.")
HANDS_HEADER_FAMILY = ("HANDS AND LIMBS: the mother has exactly TWO arms and TWO hands, the child exactly two arms and "
                       "two hands, never a third arm or an extra hand; nothing floats in mid-air — every product is "
                       "worn, held in a hand or resting on a surface.")
LOCATION = ("Never move to another location in any beat: every action happens in the SET above, same backdrop and "
            "lighting.")     # the clip-prompt.md paragraph of that name is advice to the writer, not prompt text
ATTACHED = "use the attached product images so the product matches them exactly"
ATTACHED_RE = re.compile(r"attached product images?\b", re.I)
# the reference is the shop's ad card (clipjob.py photo): two cards used with this kind of line (amd-5500gt, mat-xpe-mom-2
# 2026-12-14) gave the product and none of the card's text
REF_GRAPHICS = ("The attached reference image is an advertising picture: copy only the product itself from it. Its headline, "
                "badges, icons, logo bar, background and any people or hands in it stay out of the video.")
NO_SPEECH = "Audio: no speech, no voiceover, no music — natural ambient sound only."
# words Flow turns into drawn graphics: allowed only inside the ON-SCREEN TEXT block (style-card.md → scan)
SIZE_HEAD = "REAL SIZE (keep exact; the product stays this same size in every frame, first to last): "
DIGIT_RE = re.compile(r"[0-9\u0E50-\u0E59]")
# a listing title that sells N tiers / layers: the product lines must name them (zentor 2026-12-11: "2 ชั้น" in the
# title and the pitch only -> Flow drew one deep box, the tray never shown)
TIERS_RE = re.compile(r"\d+\s*(?:ชั้น|tiers?\b|layers?\b|levels?\b|decks?\b)", re.I)
TIER_WORDS = re.compile(r"tier|layer|level|tray|shelf|shelves|deck|compartment|ชั้น|ถาด", re.I)
# A case for a phone / tablet: the model draws the phone it knows, a tall slab with rounded corners (caspace 12-17,
# iPhone Duo case: gen 1 "สัดส่วนสูงเกินไป iphone duo เตี้ยกว่านี้" = one paid re-gen; the prompt named the print and
# the camera cutout, never the outline). The product lines must say the outline as a measured fraction in words.
DEVICE_CASE_RE = re.compile(r"(?:เคส|ซอง|ฝาพับ|\bcase\b|\bcover\b)", re.I)
DEVICE_RE = re.compile(r"iphone|ipad|galaxy|samsung|oppo|vivo|xiaomi|redmi|realme|pixel|huawei|honor|infinix|tecno|"
                       r"\bfold|\bflip|มือถือ|โทรศัพท์|\bphone\b|แท็บเล็ต|tablet", re.I)
OUTLINE_RE = re.compile(
    r"\b(?:half|a third|two[- ]thirds|a quarter|three[- ]quarters|(?:one and a half|twice|two|three) times)\b"
    r"[^.;]{0,25}?\b(?:as )?(?:wide|tall|long|high)\b"
    r"|\bas (?:wide|tall|long) as it is (?:tall|wide|long|high)\b"
    r"|\b(?:wider|taller|longer) than (?:it is )?(?:tall|wide|long)\b", re.I)
# The subs are burned at y 700-835 = her chest (venita 11-16: the label sat under them 7 s). clip-prompt.md said so
# since 11-16 and 5 of 5 hand-held specs of 12-09..13 still wrote "at chest height": a rule in prose only.
CHEST_RE = re.compile(
    r"chest[- ](?:height|level|high)\b|ระดับ(?:หน้า)?อก"
    r"|\b(?:hold|held|lift|rais|bring|keep|show)\w*\b[^.;\n]{0,80}\b(?:at|near|against|in front of|to)\s+(?:her|his|the)\s+chest\b",
    re.I)
CHEST_NOT = re.compile(r"\b(?:never|not|above|higher than|instead of)\b[^.;\n]{0,60}$", re.I)
STYLE_WORDS = re.compile(r"caption|label|pill(?!ow|ar)|ป้าย|font|ฟอนต์|subtitle|link below", re.I)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def fixed_blocks():
    """The fixed prompt text, read from the files that own it. A missing block raises: never a stale copy."""
    card = re.search(r"```\n(การ์ดสไตล์.*?)\n```", _read(STYLE_CARD), re.S)
    post = re.search(r"```\n(ON-SCREEN TEXT: NONE.*?)\n(Audio \(Thai voiceover\): \"<exact Thai lines>\"(.*?))\n```",
                     _read(PRESENTER_POST), re.S)
    cp = _read(CLIP_PROMPT)
    lines = {k: re.search(rf"^({re.escape(k)}.*)$", cp, re.M) for k in ("Visual style:", "Rules baked in:")}
    missing = [n for n, m in (("style card", card), ("ON-SCREEN block", post), *lines.items()) if not m]
    if missing:
        raise ValueError(f"fixed block(s) not found in the templates: {', '.join(missing)}")
    return {"card": card.group(1), "onscreen": post.group(1), "vo_suffix": post.group(3),
            # the template's "~10 s single scene is enough" is one job's length, not a rule: the job sets its seconds
            "tail": [lines["Visual style:"].group(1),
                     re.sub(r";?\s*~\d+\s*s single scene is enough\.?$", ".", lines["Rules baked in:"].group(1))]}


def chest_hits(spec):
    """Where the spec puts the product at chest height -> ['shot 1 action 2: "at chest height"', ...]"""
    rows = [(f"product line {i}", x) for i, x in enumerate(spec.get("product") or [], 1)]
    for k, s in enumerate(spec.get("shots") or [], 1):
        for key, name in (("actions", "action"), ("hands", "hands"), ("extra", "extra")):
            rows += [(f"shot {k} {name} {i}", x) for i, x in enumerate(s.get(key) or [], 1)]
    res = []
    for where, text in rows:
        for m in CHEST_RE.finditer(str(text)):
            if not CHEST_NOT.search(str(text)[:m.end() - len("chest")]):
                res.append(f'{where}: "{m.group(0)[-40:]}"')
    return res


def spec_problems(spec, mode, n_shots):
    probs = []
    shots = spec.get("shots") or []
    if len(shots) != n_shots:
        probs.append(f"spec has {len(shots)} shot(s), the job has {n_shots}")
    for key in ("pitch", "set"):
        if not str(spec.get(key) or "").strip():
            probs.append(f"spec needs `{key}`")
    size = str(spec.get("size") or "").strip()
    if not size:
        probs.append("spec needs `size`: the real size in words against the hand / body (palm-sized, as long as her "
                     "forearm, waist-high) from `clipjob.py size` — Lite draws an unsized product too big "
                     "(templates/clip-prompt.md → Real size)")
    elif DIGIT_RE.search(size):
        probs.append("`size` has digits: Flow paints numerals on screen — say it against the hand / body in words")
    if mode == "presenter" and not str(spec.get("presenter") or "").strip():
        probs.append("🧑 spec needs `presenter` (the chip + look line)")
    chest = [] if mode != "presenter" or os.environ.get("CLIPJOB_CHEST_OK") else chest_hits(spec)
    if chest:
        probs.append(f"the product is written at chest height ({'; '.join(chest[:4])}): the subtitles sit there. Write "
                     "`beside her cheek, at shoulder height or higher, front side to the camera` (clip-prompt.md → Where "
                     "she holds the product). Only a product too big to lift that high (a PC case, an open laptop): "
                     "CLIPJOB_CHEST_OK=1")
    lift = liftrule.spec_why(spec) if mode in ("presenter", "hands") and not os.environ.get(liftrule.OVERRIDE) else ""
    if lift:
        probs.append(lift)
    lid = "" if os.environ.get(liftrule.LID_OVERRIDE) else liftrule.lid_why(spec)
    if lid:
        probs.append(lid)
    flip = liftrule.flip_why(spec) if mode in ("presenter", "hands") and not os.environ.get(liftrule.FLIP_OVERRIDE) else ""
    if flip:
        probs.append(flip)
    for k, s in enumerate(shots, 1):
        acts = s.get("actions") or []
        if not acts:
            probs.append(f"shot {k}: no actions")
        if mode in ("presenter", "hands") and len(s.get("hands") or []) != len(acts):
            probs.append(f"shot {k}: {len(s.get('hands') or [])} hand row(s) for {len(acts)} action(s)")
        if mode == "presenter" and not str(s.get("vo") or "").strip():
            probs.append(f"shot {k}: 🧑 shot needs `vo`")
        if mode != "presenter" and s.get("vo"):
            probs.append(f"shot {k}: `vo` in a {mode} shot — 📦/✋ VO is added in post (product_build)")
    return probs


def build(spec, k, n, mode, cast=None, kid=None, blocks=None, card=False):
    """-> the text of shot k (1-based) of n."""
    b = blocks or fixed_blocks()
    s = spec["shots"][k - 1]
    later = k > 1
    head = [("ต่อจากฉากก่อนหน้า — " if later else "") + spec["pitch"].strip() + " 9:16 vertical, short product review video."]
    if spec.get("presenter"):
        head.append(spec["presenter"].strip())
    if cast == "family":
        head += [f"The mother is the attached character chip. The child: {kid}.",
                 "The child does not speak; only the mother speaks the Thai voiceover."]
    product = [str(x).strip() for x in spec.get("product") or []]
    if str(spec.get("size") or "").strip():
        product.append(SIZE_HEAD + str(spec["size"]).strip().rstrip(".") + ".")
    if card:
        product.append(REF_GRAPHICS)
    if not ATTACHED_RE.search(" ".join(head + product)):     # presenter lines say "image … matches it": one is enough
        head.append(ATTACHED[0].upper() + ATTACHED[1:] + ".")
    seq = ["Sequence of actions (do them IN ORDER — every numbered action must actually happen on camera"
           + ("; start from the attached start-frame image, the previous shot's last frame" if later else "") + "):"]
    seq += [f"{i}. {a.strip()}" for i, a in enumerate(s["actions"], 1)]
    hands = []
    if mode in ("presenter", "hands"):
        hands = [HANDS_HEADER_FAMILY if cast == "family" else HANDS_HEADER]
        hands += [f"Beat {i} hands: {h.strip()}" for i, h in enumerate(s["hands"], 1)]
    audio = (f'Audio (Thai voiceover): "{s["vo"].strip()}"{b["vo_suffix"]}' if mode == "presenter" else NO_SPEECH)
    sections = [head,
                [f"SET (identical for every beat{', SAME as the previous shot' if later else ''}): {spec['set'].strip()}"],
                seq, hands, product, [str(x).strip() for x in s.get("extra") or []], [b["card"]],
                [b["onscreen"], audio], [b["tail"][0], LOCATION, b["tail"][1]]]
    return "\n\n".join("\n".join(x) for x in sections if x) + "\n"


def parts_problems(spec, title):
    """The listing title sells tiers / layers the product lines never name -> one problem line, else []."""
    m = TIERS_RE.search(title or "")
    if not m or TIER_WORDS.search(" ".join(str(x) for x in spec.get("product") or [])):
        return []
    return [f"the title sells '{m.group(0)}' but no product line names the tiers / tray / layers — describe each part "
            "in `Product structure` (zentor 12-11: Flow drew one deep box, the 2nd tier never shown)"]


def outline_problems(spec, title):
    """A phone / tablet case whose product lines never state its outline -> one problem line, else []."""
    if not (DEVICE_CASE_RE.search(title or "") and DEVICE_RE.search(title or "")):
        return []
    text = " ".join(str(x) for x in spec.get("product") or []) + " " + str(spec.get("size") or "")
    if OUTLINE_RE.search(text):
        return []
    return ["a phone / tablet case: no product line states its outline, so Flow draws the phone it knows (a tall "
            "slab; caspace 12-17, iPhone Duo: gen 1 too tall, one re-gen). Measure the case's width ÷ height on the "
            "front-on ref and write it in words in `Product structure` (`about three-quarters as wide as it is tall`, "
            "`about half as wide as it is tall`), then name each part that differs from a plain slab phone (a hinge "
            "spine along one long side, a stepped corner, how much of the width the camera bar covers). No digits, "
            "and not `nearly square` unless it measures square (templates/clip-prompt.md → Outline of a case)"]


def style_word_hits(text, blocks=None):
    """Banned graphic words outside the ON-SCREEN TEXT block (the block itself names them on purpose)."""
    b = blocks or fixed_blocks()
    rest = text.replace(b["onscreen"], "")
    for line in b["tail"]:
        rest = rest.replace(line, "")
    return sorted({m.group(0).lower() for m in STYLE_WORDS.finditer(rest)})


def negation_warnings(spec, threshold=6):
    """Veo reads 'NO power strip' as a power strip (Google's Veo guide: never write no / don't, describe what is
    there). -> {k: warning} for shots whose spec-written text (set, product, actions, extra) has many negations;
    the fixed blocks are not counted. A warning, never a refusal (12-10 review: ~35 negations per Lite prompt)."""
    common = " ".join([str(spec.get("set") or ""), *[str(x) for x in spec.get("product") or []]])
    res = {}
    for k, s in enumerate(spec.get("shots") or [], 1):
        n = literule.negations(" ".join([common, *map(str, s.get("actions") or []), *map(str, s.get("extra") or [])]))
        if n > threshold:
            res[k] = (f"{n} negations (no / never / without / ห้าม / ไม่มี) in the spec text — say what IS in frame "
                      "('the table holds only the laptop and a coffee cup', 'the orange buttons face the camera') "
                      "instead of listing what is not (templates/clip-prompt.md → Positive wording)")
    return res


def write_all(spec, workdir, mode, n, cast=None, kid=None, only=None, card=False):
    """Write shot<K>.txt for each K in `only` (default 1..n); -> {k: [style-word hits]} (empty = clean)."""
    blocks = fixed_blocks()
    hits = {}
    for k in only or range(1, n + 1):
        txt = build(spec, k, n, mode, cast, kid, blocks, card)
        with open(os.path.join(workdir, f"shot{k}.txt"), "w", encoding="utf-8") as f:
            f.write(txt)
        hits[k] = style_word_hits(txt, blocks)
    return hits


def load_spec(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
