#!/usr/bin/env python3
"""Build every shot<K>.txt of a Flow job from one small spec, so no prompt is copied from an older job by hand.

hyundai-keem-pump 2026-12-08: writing shot1.txt + shot2.txt took one 32k-token model call (15 min) spent copying
two older jobs' files and swapping product, beats and VO. Every fixed block (style card, ON-SCREEN TEXT, voiceover
suffix, visual-style / location / rules lines) is read here from the reference files that own it, so the prompt
always carries today's wording; the spec carries only what is new for this product.

  clipjob.py shots <job> --spec <workdir>/shots.json      # writes shot1.txt … and runs the prompt gates

shots.json:
{
  "pitch": "Thai pitch line: the pain, then the product as the fix",   # printed in 🧑 prompts only: 📦/✋ would speak it
  "presenter": "The presenter is the attached character chip — <recorded look>, wearing … (🧑, a man too; omit for 📦/✋)",
  "set": "the shared set, one line (no location named in an action)",
  "shape": "front to rear: a thin steel pin, a long straight teal barrel, then a curved grip at an angle below the rear end, about a third as long as the barrel",
                                             # tools (toolshape.py refuses without it), words only; any product may have it
  "product": ["Product structure (keep exact): …", "Physical counts …", "Stray-prop prohibition: …", "…"],
  "size": "palm-sized: the whole charger fits inside her closed hand, shorter than her fingers",   # words, no digits
                                             # (📦: no hand in frame, so `palm-sized` alone or against the plinth)

  "shots": [
    {"actions": ["(0-2 วิ) … holds it beside her cheek, at shoulder height, front side to the camera", "(2-4 วิ) …"],
     "hands": ["left = …; right = …; products = …", "…"],          # one per action (🧑/✋)
     "vo": "the Thai line, spoken in this shot",                     # 🧑 only
     "camera": "มุมสูง → ดันเข้า",                                  # 🧑/✋ on a recipe board: the board's กล้อง: (recipe.py)
     "extra": ["optional extra lines for this shot only"]}
  ]
}
📦 is a product show (showcase.py): the set is a lit stage, the camera does 3 of push-in / orbit / macro / hero, no person word.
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
import facelessrule  # noqa: E402
import footrule  # noqa: E402
import liftrule  # noqa: E402
import recipe  # noqa: E402
import literule  # noqa: E402
import showcase  # noqa: E402
import showrule  # noqa: E402
import toolshape  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
STYLE_CARD = os.path.join(SKILL, "templates", "style-card.md")
CLIP_PROMPT = os.path.join(SKILL, "templates", "clip-prompt.md")
PRESENTER_POST = os.path.join(SKILL, "references", "presenter-post.md")

HANDS_HEADER = ("HANDS AND LIMBS: exactly TWO arms and TWO hands in every frame, never a third arm or an extra hand; "
                "nothing floats in mid-air — every product is worn, held in a hand or resting on a surface.")
# a beat whose hand is out of the frame: "exactly TWO in every frame" would ask Flow to draw it
HANDS_HEADER_MOST = HANDS_HEADER.replace("exactly TWO arms and TWO hands in every frame", "never more than TWO arms and TWO hands in any frame")
HANDS_HEADER_FAMILY = ("HANDS AND LIMBS: the mother has exactly TWO arms and TWO hands, the child exactly two arms and "
                       "two hands, never a third arm or an extra hand; nothing floats in mid-air — every product is "
                       "worn, held in a hand or resting on a surface.")
LOCATION = ("Never move to another location in any beat: every action happens in the SET above, same backdrop and "
            "lighting.")     # the clip-prompt.md paragraph of that name is advice to the writer, not prompt text
STAGE = "Every beat stays on the SET above: same stage, same backdrop, same light rig."       # 📦, the light moves there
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
# caspace-duo 12-18: a fraction was there but wrong (`about twice as tall as it is wide` = 0.5, ref 0.73) and the beats
# said `tall slim … case` 4 times; Flow drew the tall slab again. With a measured ref (refshape.py) the fraction is read
# back and compared. Only phrases pinned to the object itself are read (`… as wide as it is tall`): a loose `half as
# wide` can be the camera bar.
FRAC_WORDS = {"half": 1 / 2, "a half": 1 / 2, "one half": 1 / 2, "a third": 1 / 3, "one third": 1 / 3,
              "two-thirds": 2 / 3, "two thirds": 2 / 3, "a quarter": 1 / 4, "one quarter": 1 / 4,
              "three-quarters": 3 / 4, "three quarters": 3 / 4, "one and a half times": 1.5, "twice": 2.0,
              "two times": 2.0, "three times": 3.0}
SELF_OUTLINE_RE = re.compile(
    r"\b(?:(" + "|".join(sorted((re.escape(k) for k in FRAC_WORDS), key=len, reverse=True)) + r")\s+)?"
    r"as\s+(wide|tall|long|high)\s+as\s+it\s+is\s+(wide|tall|long|high)\b", re.I)
SLAB_RE = re.compile(r"\btall,?\s+(?:and\s+)?(?:slim|slender|narrow|thin)\b|\b(?:slim|slender|narrow),?\s+tall\b|"
                     r"\bstandard\s+(?:[\w-]+\s+){0,2}proportions\b|\btall\s+rectangular\b|\btall\s+slab\b|"
                     r"\bnot\s+(?:wide|squat|short)\b", re.I)
# a slab word describes the case only when the case noun follows in the same phrase (no comma): `the tall, slim
# rectangular … iPhone case` yes, her `tall, slim build, holding the case` no
CASE_AFTER_RE = re.compile(r"[\w\s-]{0,50}?\b(?:case|cover|phone|iphone|smartphone|galaxy|ipad|tablet)\b", re.I)
OUTLINE_TOL = 1.2       # written vs measured w/h, either way (two-thirds and three-quarters both pass at 0.73)
OUTLINE_OVERRIDE = "OUTLINE_OK"   # the ref is shot at an angle / lying sideways: the measure does not apply
# A part that moves on the product (a MagSafe ring, a kickstand, a lanyard): caspace-duo 12-18 — the ref shows the
# ring standing open past the case's left edge, the spec said `firmly attached to the back (never floating or
# detached)` and `without pulling or moving the ring`; Flow drew no ring, then a loose ring in her hand. Veo reads a
# negated move as the move, and a pose the ref contradicts leaves it guessing.
# trigger (title or anywhere in the spec, VO included): a word that only a MOVING part uses — a plain `MagSafe
# magnetic ring` is a flat magnet print (iphone-duo hybrid), `RGB ring fans` are fans (advice-pc): no trigger
PART_TRIGGER_RE = re.compile(r"(?<!เป็น)ห่วง(?!ยาง|ใย|หา)|\bkick-?stand\b|ขาตั้ง|\blanyard\b|สายคล้อง|\bring[- ](?:holder|stand|grip)\b|"
                             r"\b(?:finger|stand|holder|grip)[- ]ring\b|\bfinger\s+(?:grip|loop)\b", re.I)
# once triggered, the part as the product lines name it (a bare `MagSafe ring` included)
PART_RE = re.compile(r"\bring\b(?![- ](?:light|finger))|(?<!เป็น)ห่วง(?!ยาง|ใย|หา)|\bkick-?stand\b|ขาตั้ง|\blanyard\b|สายคล้อง|"
                     r"\bfinger\s+(?:grip|loop)\b", re.I)
# A ring / grip that is part of the body never moves. matikaili-wrench-graphic 12-19: `a thin teal trim ring`, `a glossy teal
# finger grip at an angle under the rear body` on a tool = 3 refusals in a row, and no word named in any of them. A `metal
# ring` is not here: on a phone case that is the ring holder
PART_FIXED_RE = re.compile(r"\b(?:trim|accent|seal(?:ing)?|ribbed|grooved|knurled|decorative|collar|clutch|LED|"
                           r"light)[- ]ring\b(?![- ](?:holder|stand|grip))", re.I)
TOOL_FIXED_RE = re.compile(r"\bfinger\s+grip\b|(?<!finger[- ])(?<!stand[- ])(?<!holder[- ])(?<!grip[- ])\bring\b"
                           r"(?![- ](?:holder|stand|grip|finger))", re.I)
PART_ACTS_RE = re.compile(r"\b(?:hinged?|stands?|standing|open\w*|unfold\w*|fold\w*|flip\w*|swing\w*|swung|"
                          r"rotat\w*|kick-?stand)\b|กาง|พับ|ตั้ง", re.I)    # a ring doing / holding any of these moves
PART_NEG_RE = re.compile(r"\b(?:never|not|no|without|don'?t)\b[^.;]{0,40}?\b(?:mov|pull|detach|float|loose|open|fold|"
                         r"touch|swing|fall|drop|flip|rotat|spin|twist)\w*", re.I)
PART_POSE_RE = re.compile(r"\b(?:open|opened|unfolded|folded|closed|flat|flush|stands?|standing|upright|extended|"
                          r"tucked|lies|lying|angled|tilted|propped|sticks?|sticking)\b", re.I)
PART_ATTACH_RE = re.compile(r"\b(?:hinged|hinge|attached|mounted|pivots?|pivoting|joined|clipped|fixed|connected|"
                            r"built\s+into|set\s+into|tied|threaded)\b|\b(?:on|at|into|in|along)\s+(?:the\s+)?"
                            r"(?:back|rear|centre|center|middle|upper|lower|top|bottom|side|rim|edge|corner)", re.I)
PART_OPEN_RE = re.compile(r"\b(?:open|opened|unfolded|extended|propped|swung\s+out|flipped\s+out|"
                          r"stands?\s+(?:open|out)|standing\s+(?:open|out)|sticks?\s+out|sticking\s+out)\b", re.I)
PART_FLAT_RE = re.compile(r"\b(?:attached\s+firmly|firmly\s+attached|flat|flush|folded|closed|on\s+the\s+back)\b", re.I)
PART_MOVE_RE = re.compile(r"\b(?:unfold|open|fold|flip|rotat|swing|swivel|pull|spin|twist|pop)(?:s|es|ing)\b|"
                          r"กาง|พับ|หมุน|ดึง", re.I)
PART_PROTRUDE = 0.10    # measured on device-case refs: plain cases ≤ 0.02, caspace-duo's open ring 0.23
PART_OVERRIDE = "PART_OK"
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
    card = re.search(r"```\n(การ์ดสไตล์ \(.*?)\n```", _read(STYLE_CARD), re.S)
    ugc = re.search(r"```\n(การ์ดสไตล์รีวิวถ่ายเอง \(.*?)\n(Visual style:[^\n]*)\n```", _read(STYLE_CARD), re.S)
    show = re.search(r"```\n(การ์ดสไตล์ภาพสินค้าล้วน \(.*?)\n```", _read(STYLE_CARD), re.S)
    post = re.search(r"```\n(ON-SCREEN TEXT: NONE.*?)\n(Audio \(Thai voiceover\): \"<exact Thai lines>\"(.*?))\n```",
                     _read(PRESENTER_POST), re.S)
    cp = _read(CLIP_PROMPT)
    lines = {k: re.search(rf"^({re.escape(k)}.*)$", cp, re.M) for k in ("Visual style:", "Rules baked in:")}
    missing = [n for n, m in (("style card", card), ("📦 style card", show), ("ugc style card", ugc), ("ON-SCREEN block", post), *lines.items()) if not m]
    if missing:
        raise ValueError(f"fixed block(s) not found in the templates: {', '.join(missing)}")
    return {"card": card.group(1), "show": show.group(1), "ugc": ugc.groups(), "onscreen": post.group(1), "vo_suffix": post.group(3),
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
        probs.append("spec needs `size`: `palm-sized` alone, or the product against the stage in words (`about a third as wide as "
                     "the plinth`)" if mode == "product" else
                     "spec needs `size`: the real size in words against the hand / body (palm-sized, as long as her "
                     "forearm, waist-high) from `clipjob.py size` — Lite draws an unsized product too big "
                     "(templates/clip-prompt.md → Real size)")
    elif DIGIT_RE.search(size):
        probs.append("`size` has digits: Flow paints numerals on screen — say it " +
                     ("against the stage" if mode == "product" else "against the hand / body") + " in words")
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
    if mode == "product":
        probs += showcase.spec_problems(spec)
    if mode == "hands":
        probs += facelessrule.spec_problems(spec)
    for k, s in enumerate(shots, 1):
        acts = s.get("actions") or []
        if not acts:
            probs.append(f"shot {k}: no actions")
        if mode in ("presenter", "hands") and len(s.get("hands") or []) != len(acts):
            probs.append(f"shot {k}: {len(s.get('hands') or [])} hand row(s) for {len(acts)} action(s)")
        if mode == "presenter" and not str(s.get("vo") or "").strip():
            probs.append(f"shot {k}: 🧑 shot needs `vo`")
        if s.get("camera") and not recipe.prompt_line(s["camera"]):
            probs.append(f"shot {k}: camera {s['camera']!r} — Thai moves from the closed list only ({' / '.join(recipe.CAMERA)}), "
                         "the same as the board's กล้อง:")
        elif s.get("camera") and recipe.ORBIT_RE.search(str(s["camera"])):
            probs.append(f"shot {k}: camera circles the product — an orbit shows its back")
        if mode != "presenter" and s.get("vo"):
            probs.append(f"shot {k}: `vo` in a {mode} shot — 📦/✋ VO is added in post (product_build)")
    return probs


# the cut is made in post; in the prompt it contradicts "continues from the previous shot" and the start frame (hanze-uv35 2026-12-25)
HARD_CUT_RE = re.compile(r"\bhard[- ]cut\b\s*(?:to\b)?\s*[:,.—–-]?\s*", re.I)


def no_cut(action):
    return re.sub(r"\s{2,}", " ", HARD_CUT_RE.sub("", action)).strip()


def build(spec, k, n, mode, cast=None, kid=None, blocks=None, card=False):
    """-> the text of shot k (1-based) of n."""
    b = blocks or fixed_blocks()
    s = spec["shots"][k - 1]
    later = k > 1
    if mode == "presenter":
        head = [("ต่อจากฉากก่อนหน้า — " if later else "") + spec["pitch"].strip() + " 9:16 vertical, short product review video."]
    else:       # corsair-cx750-hands 12-23: Flow SPOKE the Thai pitch in both shots under NO_SPEECH, the ambient bed was lost
        head = [("Continues from the previous shot. " if later else "") + "9:16 vertical, short product demo video."]
    if spec.get("presenter"):
        head.append(spec["presenter"].strip())
    if cast == "family":
        head += [f"The mother is the attached character chip. The child: {kid}.",
                 "The child does not speak; only the mother speaks the Thai voiceover."]
    product = [str(x).strip() for x in spec.get("product") or []]
    if str(spec.get("shape") or "").strip():
        product.insert(0, toolshape.SHAPE_HEAD + str(spec["shape"]).strip().rstrip(".") + ".")
    if str(spec.get("size") or "").strip():
        product.append(SIZE_HEAD + str(spec["size"]).strip().rstrip(".") + ".")
    if showrule.screen_line(spec):
        product.append(showrule.screen_line(spec))
    if card:
        product.append(REF_GRAPHICS)
    if not ATTACHED_RE.search(" ".join(head + product)):     # presenter lines say "image … matches it": one is enough
        head.append(ATTACHED[0].upper() + ATTACHED[1:] + ".")
    seq = ["Sequence of actions (do them IN ORDER — every numbered action must actually happen on camera"
           + ("; start from the attached start-frame image, the previous shot's last frame" if later else "") + "):"]
    seq += [f"{i}. {no_cut(a) if later else a.strip()}" for i, a in enumerate(s["actions"], 1)]
    hands = []
    if mode in ("presenter", "hands"):
        hands = [HANDS_HEADER_FAMILY if cast == "family" else
                 HANDS_HEADER_MOST if any(re.search(r"\b(?:left|right)\s*[=:]\s*(?:none|no hand|out of frame|not in frame)", str(h), re.I)
                                          for h in s["hands"]) else HANDS_HEADER]
        hands += [f"Beat {i} hands: {h.strip()}" for i, h in enumerate(s["hands"], 1)]
    audio = (f'Audio (Thai voiceover): "{s["vo"].strip()}"{b["vo_suffix"]}' if mode == "presenter" else NO_SPEECH)
    # 📦: its own card; the 🧑 one asks for soft light, a smile and the product held up (baseus, remax 12-19)
    style, close = ((b["show"], [STAGE, b["tail"][1]]) if mode == "product" else
                    (b["card"], [b["tail"][0], LOCATION, b["tail"][1]]))
    if mode == "presenter" and spec.get("look") == "ugc":      # set by clipjob from the board's recipe (rc-9)
        style, close = b["ugc"][0], [b["ugc"][1], LOCATION, b["tail"][1]]
    if mode == "hands":     # nobody to smile or narrate: both lines invite a person / a voice
        style = "\n".join(x.replace(" + ยิ้ม", "") for x in style.splitlines() if not x.startswith("- ผู้บรรยาย"))
    if spec.get("footwear"):     # set by clipjob for a worn shoe: the card ends on the product held up to the camera
        style = style.replace(footrule.CARD_END, footrule.CARD_END_SHOE)
    cam = recipe.prompt_line(s.get("camera"), mode) if s.get("camera") and mode != "product" else None
    sections = [head,
                [f"SET (identical for every beat{', SAME as the previous shot' if later else ''}): {spec['set'].strip()}"],
                seq, [cam] if cam else [], hands, product, [str(x).strip() for x in s.get("extra") or []], [style],
                [b["onscreen"], audio], close]
    return "\n\n".join("\n".join(x) for x in sections if x) + "\n"


def parts_problems(spec, title):
    """The listing title sells tiers / layers the product lines never name -> one problem line, else []."""
    m = TIERS_RE.search(title or "")
    if not m or TIER_WORDS.search(" ".join(str(x) for x in spec.get("product") or [])):
        return []
    return [f"the title sells '{m.group(0)}' but no product line names the tiers / tray / layers — describe each part "
            "in `Product structure` (zentor 12-11: Flow drew one deep box, the 2nd tier never shown)"]


def _lines(spec, keys=("product",)):
    out = []
    for k in keys:
        v = spec.get(k)
        out += [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v else [])
    return out


def _beats(spec):
    return [str(x) for s in spec.get("shots") or [] for key in ("actions", "hands", "extra") for x in s.get(key) or []]


def outline_values(text):
    """-> [(phrase, w/h)] for every outline phrase pinned to the object itself ('… as wide as it is tall')."""
    res = []
    for m in SELF_OUTLINE_RE.finditer(text):
        v = FRAC_WORDS[m.group(1).lower()] if m.group(1) else 1.0
        d1, d2 = m.group(2).lower(), m.group(3).lower()
        if (d1 == "wide") == (d2 == "wide"):
            continue
        res.append((m.group(0), v if d1 == "wide" else 1 / v))
    return res


def outline_problems(spec, title, shape=None):
    """A phone / tablet case whose product lines never state its outline, or (with a measured ref, refshape.py)
    state a different one -> problem lines, else []."""
    if not (DEVICE_CASE_RE.search(title or "") and DEVICE_RE.search(title or "")):
        return []
    text = " ".join(_lines(spec, ("product", "size")))
    if not OUTLINE_RE.search(text):
        return ["a phone / tablet case: no product line states its outline, so Flow draws the phone it knows (a tall "
                "slab; caspace 12-17, iPhone Duo: gen 1 too tall, one re-gen). Measure the case's width ÷ height on the "
                "front-on ref and write it in words in `Product structure` (`about three-quarters as wide as it is tall`, "
                "`about half as wide as it is tall`), then name each part that differs from a plain slab phone (a hinge "
                "spine along one long side, a stepped corner, how much of the width the camera bar covers). No digits, "
                "and not `nearly square` unless it measures square (templates/clip-prompt.md → Outline of a case)"]
    m = (shape or {}).get("aspect")
    if not m or os.environ.get(OUTLINE_OVERRIDE):
        return []
    import refshape
    want = f"`{refshape.words(m)}`"
    probs = []
    vals = outline_values(text)
    if not vals:
        probs.append(f"the case's ref measures w/h ≈ {m:.2f} = {want}; write the outline in that form in `Product "
                     "structure` and `size` (a comparison alone, `taller than it is wide`, lets Flow draw the tall slab)")
    bad = list(dict.fromkeys(f"`{p}` (= {v:.2f})" for p, v in vals if max(v, m) / min(v, m) > OUTLINE_TOL))
    if bad:
        probs.append(f"outline written as {', '.join(bad)} but the case's ref measures w/h ≈ {m:.2f} = {want} "
                     "(caspace-duo 12-18: `twice as tall as it is wide` on a 0.73 case = a tall slab on screen). Write "
                     f"{want} in `Product structure` and `size`")
    if m >= 0.65:
        # the presenter / pitch / set sentence is the prompt's opening line (caspace-duo: `She is reviewing the tall,
        # slim rectangular … case`); there a slab word counts only next to the case, not her `tall, slim build`
        prose = [h.group(0) for t in _lines(spec, ("presenter", "pitch", "set")) for h in SLAB_RE.finditer(t)
                 if CASE_AFTER_RE.match(t, h.end())]
        hits = sorted({h.group(0).lower() for t in [text, *_beats(spec)] for h in SLAB_RE.finditer(t)}
                      | {h.lower() for h in prose})
        if hits:
            probs.append(f"slab words on a case whose ref measures w/h ≈ {m:.2f}: {' / '.join(f'`{h}`' for h in hits)} — each one pulls "
                         "Flow back to a tall phone; use the case's own outline words (`compact`, `short and wide`, "
                         f"{want})")
    if probs:
        probs[-1] += (f" (templates/clip-prompt.md → Outline of a case; a ref shot at an angle or lying sideways: "
                      f"{OUTLINE_OVERRIDE}=1)")
    return probs


def _near(text, a_re, b_re, gap=80):
    a = [m.span() for m in a_re.finditer(text)]
    return [m.group(0) for m in b_re.finditer(text)
            if any(s - gap <= m.end() and m.start() <= e + gap for s, e in a)]


def _without_fixed(x, tool):
    """The spec with every fixed ring (and, on a tool, the grip a hand closes round) renamed, at any depth."""
    if isinstance(x, dict):
        return {k: _without_fixed(v, tool) for k, v in x.items()}
    if isinstance(x, list):
        return [_without_fixed(v, tool) for v in x]
    if not isinstance(x, str):
        return x
    x = PART_FIXED_RE.sub("band", x)
    return TOOL_FIXED_RE.sub("band", x) if tool else x


def part_words(spec, title):
    """Which words make this a product with a moving part, and where they stand -> ['`finger grip` in shape', …]"""
    rows = [("the title", title or "")]
    for key in ("pitch", "presenter", "set", "shape", "size"):
        rows.append((key, str(spec.get(key) or "")))
    rows += [(f"product line {i}", x) for i, x in enumerate(_lines(spec), 1)]
    for k, s in enumerate(spec.get("shots") or [], 1):
        for key in ("actions", "hands", "extra"):
            rows += [(f"shot {k} {key} {i}", str(x)) for i, x in enumerate(s.get(key) or [], 1)]
        rows.append((f"shot {k} vo", str(s.get("vo") or "")))
    out = []
    for where, text in rows:
        words = [m.group(0) for m in PART_TRIGGER_RE.finditer(text)] or _near(text, PART_ACTS_RE, PART_RE, 50)
        out += [f"`{w}` in {where}" for w in dict.fromkeys(w.lower() for w in words)]
    return out


def part_problems(spec, title, shape=None):
    """A product with a part that moves (ring / kickstand / lanyard) -> problem lines, else [].
    The part gets one positive pose line (where it joins the product, the pose it holds, the same as the ref); no
    negated move next to it; a beat that moves it carries a DIRECTION lock; a ref where the part stands out of the
    outline (refshape protrude) means the pose is that open one."""
    if os.environ.get(PART_OVERRIDE):
        return []
    spec = _without_fixed(spec, toolshape.is_tool(title))
    prod = _lines(spec, ("product", "size"))
    allt = (title or "") + " " + json.dumps(spec, ensure_ascii=False)
    if not (PART_TRIGGER_RE.search(allt) or _near(allt, PART_RE, PART_ACTS_RE, 50)):
        return []
    probs = []
    beats = _beats(spec)
    prose = _lines(spec, ("presenter", "pitch", "set"))
    negs = sorted({n for t in prod + beats + prose for n in _near(t, PART_RE, PART_NEG_RE)})
    if negs:
        probs.append(f"a negated move next to the moving part ({'; '.join(negs)}): Veo reads `never floating` / "
                     "`without moving the ring` as the move (caspace-duo 12-18: the ring came and went, then floated in "
                     "her hand). Say what it IS: `the white ring stands open at the upper-left, joined to the case at "
                     "its rim, rigid, at the same angle in every frame`")
    pose = [x for x in prod if PART_RE.search(x) and PART_POSE_RE.search(x) and PART_ATTACH_RE.search(x)]
    p = (shape or {}).get("protrude") or 0
    seen = (f" — this ref shows it standing out ≈{p:.0%} past the {shape.get('side')} edge, i.e. open"
            if p >= PART_PROTRUDE else "")
    if not pose:
        probs.append("the moving part has no product line that says where it joins the "
                     "product AND the pose it holds as the ref shows it (`hinged at …`, `stands open …`, `folded flat "
                     f"into …`){seen}; without it Flow guesses, and a ring left to guess comes off the case")
    flat = [x[max(0, m.start() - 30):m.end() + 40].strip() for x in prose for m in [PART_RE.search(x)]
            if m and PART_FLAT_RE.search(x) and not PART_OPEN_RE.search(x)]
    if p >= PART_PROTRUDE and flat:
        probs.append(f"the opening line says the part sits flat / attached (`…{'…`; `…'.join(flat)}…`) but the ref shows it "
                     f"standing out ≈{p:.0%} past the {shape.get('side')} edge: say it open there too, the same words "
                     "as the pose line")
    if p >= PART_PROTRUDE and pose and not any(PART_OPEN_RE.search(x) for x in pose):
        probs.append(f"the ref shows a part standing out ≈{p:.0%} past the {shape.get('side')} edge of the outline (an "
                     "open ring / kickstand), but the pose line does not describe it open: write it open where the ref "
                     "has it, or pick a ref where it is folded")
    moves = sorted({mv for t in beats for mv in _near(PART_NEG_RE.sub(" ", t), PART_RE, PART_MOVE_RE, 60)})
    if moves and "DIRECTION (critical" not in json.dumps(spec, ensure_ascii=False):
        probs.append(f"a beat moves the part ({', '.join(moves)}) with no `DIRECTION (critical — …)` lock naming the "
                     "pivot and the start / end poses (templates/clip-prompt.md → Motion direction)")
    if probs:
        words = part_words(spec, title)
        probs[-1] += ((f". Read as a moving part: {'; '.join(words[:4])}. If that part is fixed, call it `band` / `rear handle` / "
                       "`collar` and run again" if words else "")
                      + f" (templates/clip-prompt.md → Moving parts; {PART_OVERRIDE}=1 when the word is not a moving part)")
    return probs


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


LETTER_LINES = 5


def letter_wall(text):
    """A prompt with a field written one character per line, whatever the cause -> the reason, or "". 17 prompts of 11 jobs up to
    2026-12-25 had 67-180 such lines, the other 200 on disk have none."""
    n = sum(len(ln.strip()) == 1 for ln in (text or "").splitlines())
    return (f"{n} lines hold a single character: a field of shots.json was read letter by letter. Write it as a list of lines "
            '(`["…", "…"]`) and run `shots` again') if n >= LETTER_LINES else ""


def _seq(v):
    """`product` of the spec and `actions` / `hands` / `extra` of one shot are lists of lines; a bare STRING written in shots.json is
    one line. Iterating it put one character per line into the prompt (msi-rtx5070ti-ventus-hands 12-25: a 163-line wall of single
    letters after the product block, and wd-passport-2tb shot 2 would not generate at all; `product` did it on 5 more jobs)."""
    if v is None:
        return []
    return [v] if isinstance(v, str) else [str(x) for x in v]


def load_spec(path):
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    if "product" in spec:
        spec["product"] = _seq(spec["product"])
    if isinstance(spec.get("must_show"), dict):          # one row without its list: iterated, it was dropped without a word
        spec["must_show"] = [spec["must_show"]]
    for s in spec.get("shots") or []:
        if isinstance(s, dict):
            for k in ("actions", "hands", "extra"):
                if k in s:
                    s[k] = _seq(s[k])
    return spec
