#!/usr/bin/env python3
"""Story recipes and camera moves for 🧑 / ✋ boards (Fix 2026-12-21: «อยากให้ storyboard มีความสร้างสรรค์ขึ้น ไม่ใช่แค่ถือ
สินค้าพูดเฉยๆ»). Stdlib only.

Why: 25 boards in a row (12-17..12-21) were one shot of "holds it from the first frame, looks unsure, turns it to the camera,
smiles", a static camera. The gates that made the product draw right stay (in her hand from frame 1, no back flip, no
contact move on Lite); what changes is the story, the camera and the acting, picked by IU (no question to Fix):

  clipjob.py pick-recipe <job>          # least recently used recipe that fits the mode, not one of the last RECENT boards
  board.txt: `🎨 สูตร: <name> (rc-N)`, every shot line `กล้อง: <move> [→ <move>]`, one `✂️ ตัดต่อ: …` line
  clipjob.py board <job> --check --recipe rc-N … / board <job> --hook-id … --recipe rc-N
  shots.json: every shot `"camera": "<the same Thai moves>"` -> a Camera line in the prompt

A camera move never circles a hand-held product (an orbit shows its back: the flip that tumbled acer-predator-atlas 12-17)
and never leaves the SET (shots chain from the last frame).
"""
import os
import re

OVERRIDE = "RECIPE_OK"        # Fix asked for this very recipe again / a static board
RECENT = 3                    # a recipe on one of the last RECENT 🧑/✋ boards is not picked again

# Thai label on the board -> the prompt words (shotbuild). Closed list: Flow draws these without touching the product.
CAMERA = {
    "นิ่ง": "a locked-off camera at her eye level",
    "ดันเข้า": "the camera slowly pushes in toward her and the product",
    "ถอยออก": "the camera slowly pulls back to reveal more of the set",
    "เดินตาม": "a handheld tracking shot: the camera moves backward ahead of her as she walks toward it through the set",
    "แพนตาม": "the camera pans smoothly to follow her",
    "สไลด์ข้าง": "the camera slides slowly sideways past her (a lateral dolly), the product stays front-on",
    "มุมต่ำ": "a low-angle shot looking up at her",
    "มุมสูง": "a high-angle shot looking down at her and the product",
    "มือถือ": "a casual, slightly handheld phone-camera feel at her eye level",
    "ถอยเร็ว": "one snappy pull-back, finished in about two seconds, that reveals the whole set",
    "ดันเร็ว": "one snappy push-in to a close-up of the product",
}
# ✋ has nobody in frame: "toward her" / "her eye level" in the Camera line invites a person into it
NO_FACE_WORDS = (("toward her and the product", "toward the product"), ("down at her and the product", "down at the product"),
                 ("at her eye level", "at table height"), ("to follow her", "to follow the hands"),
                 ("sideways past her", "sideways past the product"))
NO_FACE_OK = {"นิ่ง", "ดันเข้า", "ถอยออก", "แพนตาม", "สไลด์ข้าง", "มุมสูง", "มือถือ", "ถอยเร็ว", "ดันเร็ว"}       # ✋: no face, no walking toward
ORBIT_RE = re.compile(r"โคจร|หมุนรอบ|วนรอบ|360|orbit|circl|around (?:her|the product)", re.I)
CAMERA_RE = re.compile(r"กล้อง\s*:\s*([^—·\n]+)")
RECIPE_LINE_RE = re.compile(r"🎨\s*สูตร\s*:[^\n]*?\((rc-\d+)\)")
CUT_LINE_RE = re.compile(r"✂️?\s*ตัดต่อ\s*:\s*\S")
SHOT_RE = re.compile(r"^\s*\d+\.\s*\[", re.M)
CLICHE_RE = re.compile(r"ทำหน้าลังเล(?:ถามคนดู)?[^—\n]{0,90}?(?:โชว์|เอียง|หัน[^—\n]{0,20}?กล้อง|ชู|ยิ้ม)")   # the stock opener

# beats = what the shot line(s) do; every recipe keeps the product in her hand(s) from the first frame
RECIPES = {
    "rc-0": {"th": "ลังเล → โชว์ → ยิ้ม (คลาสสิก)", "modes": ("presenter",), "auto": False,   # Fix asked away from it: ✏️ only
             "beats": "ถือสินค้าตั้งแต่เฟรมแรก ทำหน้าลังเลถามคนดู → หันจุดเด่นเข้ากล้อง → ยิ้มมั่นใจ",
             "camera": "นิ่ง → ดันเข้า", "cut": "ซูมกระแทกตอนหันจุดเด่น"},
    "rc-1": {"th": "ก่อน/หลัง ในช็อตเดียว", "modes": ("presenter", "hands"),
             "beats": "ปัญหาเห็นได้ในฉากจริง (ของเลอะ/รก/ร้อน/แบตหมด) หน้าหงุดหงิด สินค้าอยู่ในมือแนบตัว → ใช้/โชว์จุดที่แก้ → ผลลัพธ์ หน้าโล่งใจ",
             "camera": "มุมสูง → ดันเข้า", "cut": "ซูมกระแทกตอนเห็นผลลัพธ์ · สติกเกอร์ 'ก่อน'/'หลัง'"},
    "rc-2": {"th": "เดินคุยแบบวล็อก", "modes": ("presenter",),
             "beats": "เดินเข้าหากล้องในที่ที่ใช้สินค้าจริง (ร้าน/ออฟฟิศ/ทางเดิน) ถือสินค้าคุยเหมือนวล็อก → หยุด ยกจุดเด่นเข้ากล้อง",
             "camera": "เดินตาม → นิ่ง", "cut": "ซูมกระแทกตอนหยุดเดิน"},
    "rc-3": {"th": "ใช้งานจริงกลางกิจกรรม", "modes": ("presenter", "hands"),
             "beats": "กำลังทำกิจกรรมที่สินค้าช่วย (ทำงาน/เดินทาง/ทำอาหาร/เล่นเกม) ใช้สินค้าตัวเดียว (Lite: ถือ/สวม/ใช้ตัวมันเอง) → หันมาเล่าจุดเด่น",
             "camera": "สไลด์ข้าง → ดันเข้า", "cut": "สติกเกอร์ฟีเจอร์เด้งข้างสินค้า"},
    "rc-4": {"th": "ค้นพบฟีเจอร์ (รีแอคชั่น)", "modes": ("presenter",),
             "beats": "พูดกับคนดูอยู่แล้วชะงัก 'เดี๋ยวนะ' → ยกสินค้าเข้าใกล้กล้อง ตาโต → มืออีกข้างชี้จุดเด่น (มือที่ถือไม่ชี้)",
             "camera": "นิ่ง → ดันเข้า", "cut": "ซูมกระแทกตอนตาโต · สติกเกอร์ฟีเจอร์"},
    "rc-5": {"th": "3 เหตุผล นับนิ้ว", "modes": ("presenter",),
             "beats": "มือหนึ่งถือสินค้าหันจุดเด่น อีกมือนับนิ้ว 1-2-3 ตามพากย์ทีละข้อ (ข้อละ 1 action เริ่มตรงคำที่นับ)",
             "camera": "มุมต่ำ → ดันเข้า", "cut": "pill เลข 1 / 2 / 3 ตามจังหวะนับ (post เลื่อนให้ตรงคำที่พูดเอง)"},
    "rc-6": {"th": "POV เล่าให้เพื่อนฟัง", "modes": ("presenter",), "solo": True,   # a family board has the child in frame
             "beats": "นั่งโต๊ะคาเฟ่/โซฟา คุยกับกล้องเหมือนเพื่อนนั่งตรงข้าม ยื่นสินค้าเข้าหากล้องให้ดู (ไม่มีคนอื่นในเฟรม)",
             "camera": "มือถือ → ดันเข้า", "cut": "ซูมกระแทกตอนยื่นสินค้า"},
    "rc-7": {"th": "POV มือ ใช้งานจริง", "modes": ("hands",),
             "beats": "มุมมองคนใช้ เห็นแค่มือ ใช้สินค้ากับงานของมันในฉากจริง ทีละขั้น",
             "camera": "มุมสูง → ดันเข้า", "cut": "สติกเกอร์ฟีเจอร์ทีละขั้น"},
    # Fix 2026-12-23, on corsair-cx750-hands (built after a clip he sent): «ชอบครับ บันทึกได้เลย» = the standing ✋ recipe
    "rc-8": {"th": "จ่อ ถอย ดัน แล้วตัดฉับ", "modes": ("hands",), "default": True,
             "beats": "2 ช็อต (10 วิ = 6+4): ช็อต 1 สินค้าจ่อเต็มจอตั้งแต่เฟรมแรก → ถอยเร็วเห็นฉากแต่งเต็มตามธีมสินค้า วางลง → "
                      "ดันเร็วเข้าจุดขาย · ช็อต 2 ตัดฉับ ฉากเดิม สองมือถือเอียงโชว์เล็กน้อย "
                      "(ของใหญ่/ตั้งพื้น: ไม่ยกไม่เอียง มือค้างที่เดิมจากท้ายช็อต 1 กล้องดันเข้าแทน)",
             "camera": "ช็อต 1: ถอยเร็ว → ดันเร็ว · ช็อต 2: ดันเร็ว",
             "cut": "ตัดฉับเข้าช็อต 2 · ข้อความไทยตัวใหญ่ · pill จุดขายทีละอัน"},
    # Fix 2026-12-30, on another maker's UGC prompt: «เราปรับเอาแบบเขามาใช้กับของเราได้ไหม เน้นว่าปรับให้เข้ากับระบบเรานะ». Only on his
    # word (orderread.LOOK_RE) until he has passed one clip in it; then `auto` can go True. `look` = its own style card (shotbuild)
    "rc-9": {"th": "รีวิวถ่ายเอง", "modes": ("presenter",), "auto": False, "look": "ugc",
             "beats": "เปิดมาสินค้าอยู่ในมือและกำลังใช้อยู่แล้ว พูดประโยคแรกเลย (ช่วงแรก ~1/5) → ใช้จริงให้เห็นผลทีละอย่าง (~1/3) → "
                      "ขยับเข้าใกล้ให้เห็นรายละเอียดกับจุดขาย (~1/3) → ชวนแบบเพื่อนบอกเพื่อน ถือโชว์เข้ากล้อง ยิ้ม (ช่วงท้าย ~1/5)",
             "camera": "มือถือ → ดันเข้า", "cut": "โพสต์เบาๆ: ซับ + headline 1 อัน + pill จุดขาย 1-2 อัน"},
}
UGC = "rc-9"
# the two things that turn a home review back into an ad: a studio set, and the hard post tricks
ADSET_RE = re.compile(r"\b(?:studio|show\s?room|soft\s?box|ring light|seamless|plinth|podium|pedestal|spotlight|neon|led wall|luxur\w*)|"
                      r"สตูดิโอ|โชว์รูม|ซอฟต์บ็อกซ์|แท่นโชว์|นีออน", re.I)
ADCUT_RE = re.compile(r"(?<!ไม่)(?<!ไม่มี)(?:ซูมกระแทก|สติกเกอร์)", re.I)


def fits(rid, mode):
    return rid in RECIPES and mode in RECIPES[rid]["modes"]


def card(rid):
    r = RECIPES[rid]
    return {"id": rid, "name": r["th"], "beats": r["beats"], "camera": r["camera"], "cut": r["cut"],
            "board_line": f"🎨 สูตร: {r['th']} ({rid})"}


def pickable(rid, mode, cast=None):
    """IU's own pick: rc-0 (the stock opener Fix asked to move away from, 12-21) only when Fix names it with ✏️; a solo
    recipe never on a family board."""
    r = RECIPES.get(rid) or {}
    return fits(rid, mode) and r.get("auto", True) and not (r.get("solo") and cast == "family")


def cast_problem(rid, cast):
    if cast == "family" and (RECIPES.get(rid) or {}).get("solo"):
        return f"{rid} has no other person in frame; a family board has the child in it: `pick-recipe` again"
    return None


def pick(mode, uses, cast=None):
    """uses = [(iso time, recipe id)] of every stamped board. -> the least recently used recipe for `mode` outside the last
    RECENT distinct ones (all used recently = the oldest). rc-0 is never picked (pickable). A mode with a `default`
    recipe (✋ rc-8, Fix 2026-12-23) always gets it, and it never counts as recent."""
    std = next((r for r in RECIPES if RECIPES[r].get("default") and pickable(r, mode, cast)), None)
    if std:
        return std, []
    pool = [r for r in RECIPES if pickable(r, mode, cast)]
    seq = [rid for _, rid in sorted(uses) if rid in pool]
    recent = []
    for rid in reversed(seq):
        if rid not in recent:
            recent.append(rid)
    recent = recent[:min(RECENT, max(1, len(pool) - 1))]
    last = {rid: i for i, rid in enumerate(seq)}
    cands = [r for r in pool if r not in recent] or pool
    return sorted(cands, key=lambda r: (last.get(r, -1), int(r.split("-")[1])))[0], recent


def look(rid):
    """The style card a recipe asks for (shotbuild.LOOKS), None = the channel's own."""
    return (RECIPES.get(rid) or {}).get("look")


def light_post(board):
    """A board stamped rc-9: autogfx leaves its own punch zoom and stickers out (Fix's «one graphic at least» stays: the headline)."""
    m = RECIPE_LINE_RE.search(board or "")
    return bool(m and m.group(1) == UGC) and not os.environ.get(OVERRIDE)


def ugc_set_problem(text):
    m = ADSET_RE.search(text or "")
    return (f"{UGC} is a home review, the set says {m.group(0)!r}: write a real place of its use in daily life (kitchen counter, bedroom, "
            f"shop, yard), the natural light of that place, two or three plain props by name. {OVERRIDE}=1 only when Fix named that place"
            if m else None)


def ugc_board_problems(text, shots):
    """rc-9: hand-held from the first shot line, a real place, no hard post trick."""
    out = [f"shot line {n}: {UGC} is hand-held all the way, its camera starts with `มือถือ` (e.g. `{RECIPES[UGC]['camera']}`)"
           for n, ln in enumerate(shots, 1) if (m := CAMERA_RE.search(ln)) and not m.group(1).strip().startswith("มือถือ")]
    if p := ugc_set_problem(board_set(text)):
        out.append(p)
    cut = next((ln for ln in text.splitlines() if CUT_LINE_RE.search(ln)), "")
    if m := ADCUT_RE.search(cut):
        out.append(f"the ✂️ line has {m.group(0)!r}: that is the ad look {UGC} leaves out. Write `✂️ ตัดต่อ: {RECIPES[UGC]['cut']}` with its "
                   "second")
    if not HEADLINE_RE.search(text):
        out.append(f'{UGC} carries one short Thai headline and no sticker (a clip without any graphic is refused at deliver): `กราฟิก: headline '
                   '"<จุดขายสั้นๆ>"` on the shot line it belongs to')
    return out


def camera_moves(text):
    """'มุมสูง → ดันเข้า' -> (['มุมสูง', 'ดันเข้า'], [unknown words]). A label may carry a few words after it ('ดันเข้าช้าๆ')."""
    labels, bad = [], []
    for part in re.split(r"→|->|,|แล้ว", text):
        p = part.strip()
        if not p:
            continue
        hit = next((k for k in sorted(CAMERA, key=len, reverse=True) if p.startswith(k)), None)
        (labels if hit else bad).append(hit or p)
    return labels, bad


def prompt_line(text, mode=None):
    labels, bad = camera_moves(text or "")
    if bad or not labels:
        return None
    moves = ", then ".join(CAMERA[k] for k in labels)
    if mode == "hands":
        for a, b in NO_FACE_WORDS:
            moves = moves.replace(a, b)
    return "Camera: " + moves + ". The product stays front-on to the camera the whole shot."


# review 12-23: the first three rc-8 clips after Fix approved the recipe (wd-hdd, hiksemi-e100, huawei-pura-x-max) had no big
# headline (their boards said `ข้อความไทยตัวใหญ่` and never which words), and one bare dark-wood desk between them
HEADLINE_RE = re.compile(r"headline\s*[\"“«']([^\"”»'\n]*[\u0e01-\u0e59][^\"”»'\n]*)[\"”»']", re.I)
SET_RE = re.compile(r"^\W*(?:Set|ฉาก)\s*:\s*(.+)$", re.M | re.I)
HANDS_ONLY_RE = re.compile(r"\([^)]*\)|เห็น(?:เฉพาะ|แค่|แต่)?(?:ข้อ)?มือ.*$|ไม่มีหน้า.*$")      # said on every ✋ board
BARE_TH_RE = re.compile(r"สะอาดตา|โล่ง|เรียบ\s*ๆ|เรียบง่าย|มินิมอล")
BARE_EN_RE = re.compile(r"\b(?:clean|tidy|plain|empty|bare|minimal\w*|uncluttered)\b[^,.;:]{0,25}\b(?:desk|table|counter\w*|background|surface)\b", re.I)
SAME_SET = 0.5              # 54 pairs of real ✋ boards: the copied ones 0.54-1.0, every other pair 0.44 or less
PROPS = ("name 3+ things of the product's world on it (cx750-hands: a white PC case with pink / blue RGB, a white keyboard, a "
         "grey work mat, a row of screwdrivers)")
LIFT_RE = re.compile(r"\b(?:lift|pick|raise)s?\b|\bup from\b", re.I)


def board_set(text):
    m = SET_RE.search(text or "")
    return HANDS_ONLY_RE.sub("", m.group(1)).strip() if m else ""


def alike(a, b):
    """Dice of the letter triples, 0..1."""
    def tri(s):
        s = re.sub(r"[\W_]+", "", s.lower())
        return {s[i:i + 3] for i in range(len(s) - 2)}
    a, b = tri(a), tri(b)
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0


def standing_board_problems(text, sets=()):
    """rc-8 board: the headline's own words, a dressed set, not the set of a recent ✋ clip. sets = [(job, board text)]."""
    probs = []
    if not HEADLINE_RE.search(text):
        probs.append('rc-8 has one big Thai headline: write its words on a shot line, `กราฟิก: headline "<ไทยสั้นๆ>"` (post draws '
                     "exactly that; `ข้อความไทยตัวใหญ่` alone was forgotten 3 times out of 3)")
    mine = board_set(text)
    if mine and (m := BARE_TH_RE.search(mine)):
        probs.append(f"the set is bare ({m.group(0)!r}): {PROPS}")
    for job, other in sets:
        if mine and (d := alike(mine, board_set(other))) >= SAME_SET:
            probs.append(f"the set is the one of {job} again ({d:.0%} the same words): another place, light and props")
            break
    return probs


# Too big to be picked up and tilted by its sides. rolling-cart-4tier (103 cm) and hanze-uv35 (a countertop cabinet) 2026-12-25: shot 2
# starts from shot 1's last frame, the hand in that frame stayed where it was and Flow drew a new one on the far grip = three hands. The
# five hand-sized ✋ jobs with the same change of hands between the shots stayed clean.
BIG_CM = 45
BIG_RE = re.compile(r"\b(?:counter-?top[- ]sized|(?:ankle|knee|thigh|hip|waist|chest|shoulder|head)[- ]high|floor[- ]standing|"
                    r"(?:standing|stands)\s+(?:\w+\s+)?on\s+(?:the|all)\s+(?:\w+\s+){0,2}(?:floor|wheels|grass|ground)|outstretched\s+(?:fore)?arms|"
                    # hanse-uv-10 and bimosonic-10 2027-01-01: «about as wide as a microwave oven» was read as hand-sized
                    r"microwave(?:[- ]oven)?[- ]sized|(?<!half )(?<!third )(?<!quarter )(?<!not )as\s+(?:wide|big|large|tall|deep|long)\s+as\s+(?:an?|the)\s+(?:\w+\s+)?"
                    r"(?:microwave|oven)|(?:wider|bigger|larger|taller)\s+than\s+(?:an?|the)\s+(?:\w+\s+)?(?:microwave|oven))\b", re.I)
MOVED_RE = re.compile(r"\bboth\s+hands\b[^.;]*?\b((?:tilt|lift|rais|pick)(?:s|es|ed|ing|e)?)\b", re.I)      # one hand may tilt a handle


ALREADY_BOTH_RE = re.compile(r"\b(?:both|two)\s+hands\b[^.;]{0,40}\b(?:hold|grip|grasp)", re.I)


def is_big(spec, real_size=None):
    return ((real_size or {}).get("max_cm") or 0) >= BIG_CM or bool(BIG_RE.search(str(spec.get("size") or "")))


def _row(shot, i):
    """{"left", "right", "product"} of one hands row of the spec."""
    import handsrule
    rows = (shot or {}).get("hands") or [""]
    got = handsrule.rows(f"Beat 1 hands: {' '.join(str(rows[i]).split())}")
    return got[0][1] if got else {}


def big_problems(shots):
    """rc-8 with a big product: shot 2 goes on with the hands where shot 1 left them (or without them, hanze-uv35's last frame had none), and
    the product stays standing."""
    import handsrule
    if len(shots) < 2:
        return []
    probs, last, first = [], _row(shots[0], -1), _row(shots[1], 0)
    acts = [str(a) for a in shots[1].get("actions") or []] or [""]
    new = [s for s in ("left", "right") if not handsrule.ABSENT.match(first.get(s) or "") and
           (first.get(s) or "").lower() != (last.get(s) or "-").lower()]
    if new:
        want = "; ".join(f"{s} = {last.get(s) or 'none'}" for s in ("left", "right"))
        probs.append(f"a big product: shot 2 starts from shot 1's last frame, so in its first hands row each hand is what shot 1's last row says "
                     f"(`{want}`) or `none`; {' and '.join(new)} differ. The frame `startframe` makes decides which: a hand that is not in it is "
                     "`none`. One hand may move in a later beat. New hands on another grip = three hands on screen (rolling-cart-4tier 12-25)")
    if ALREADY_BOTH_RE.search(acts[0]) and not all(handsrule.HOLDS.search(last.get(s) or "") for s in ("left", "right")):
        probs.append("a big product: shot 2's first action says both hands hold it, and shot 1 does not end that way. Flow follows the action: "
                     "write where the hands of the last frame are (`the left hand is still on …, the right hand is still on …`), or no hands")
    if m := next((m for a in acts if (m := MOVED_RE.search(a))), None):
        probs.append(f"a big product stays standing in shot 2 (both hands `{m.group(1)}` it): the camera moves, or one hand opens / slides / points at a part")
    return probs


def standing_spec_problems(spec, real_size=None, soft=False):
    """rc-8 shots.json: a dressed set, and shot 2 opens with the product already in both hands (the hard cut's other half); a big product
    has its own shot 2 (big_problems)."""
    probs = []
    if m := BARE_EN_RE.search(str(spec.get("set") or "")):
        probs.append(f"`set` is bare ({m.group(0)!r}): {PROPS}")
    if is_big(spec, real_size) and not soft:              # a swaddle or a duvet is long and is held up all the same
        return probs + big_problems(spec.get("shots") or [])
    acts = ((spec.get("shots") or [{}, {}])[1:2] or [{}])[0].get("actions") or [""]
    if not re.search(r"\balready\b[^.]{0,40}\b(?:hold|held|in)", str(acts[0]), re.I) or LIFT_RE.search(str(acts[0])):
        probs.append("shot 2 opens after the hard cut with `both hands already hold the <product> …`, no lift / pick up from the "
                     "table (Flow then opens on the product lying there, and the cut is lost)")
    return probs


# ทางเดิน = a corridor, เดินทาง = to travel, เดินสาย = wiring, หยุดเดิน = she stops
WALK_TH_RE = re.compile(r"(?<!ทาง)(?<!หยุด)เดิน(?!ทาง|สาย|เครื่อง)")
WALK_EN_RE = re.compile(r"\b(?:walk(?:s|ing)?(?!-)|stroll(?:s|ing)?|steps?\s+(?:toward|forward|into|through|out)\w*)\b", re.I)


def walk_problems(board, spec):
    """The walk Fix passed on the board stands in an action, not only in the Camera line. saker-eucalyptus-spray 2026-12-24: the board
    said «เดินเข้าหากล้อง … แล้วหยุดเดินข้างเตียง», the Camera line `as she walks toward it`, the action `stands beside the cream bed`, and
    she stood. Replay: 8 other boards with a walk, all 8 have it in an action."""
    lines, shots = [ln for ln in (board or "").splitlines() if SHOT_RE.match(ln)], spec.get("shots") or []
    if os.environ.get("WALK_OK") or len(lines) != len(shots):
        return []
    out = []
    for k, (ln, s) in enumerate(zip(lines, shots), 1):
        act = CAMERA_RE.sub(" ", re.split("—", ln, maxsplit=1)[0])
        m = WALK_TH_RE.search(act)
        if m and not any(WALK_EN_RE.search(str(a)) for a in s.get("actions") or []):
            out.append(f"shot {k}: the board Fix passed has her walk («{act[m.start():m.start() + 24].strip()}…») and no action does. Flow follows the "
                       "actions, the Camera line alone is not enough: `(0-3s) She walks slowly toward the camera through the <set>, already "
                       "holding …`, then the stop. WALK_OK=1 only when Fix dropped the walk")
    return out


FAST = ("ถอยเร็ว", "ดันเร็ว")


def fast_camera(camera):
    """The camera itself changes the product's size on screen."""
    return any(k in FAST for k in camera_moves(camera or "")[0])


def board_problems(text, rid, mode, recent=()):
    """-> [reason] for a 🧑 / ✋ board.txt stamped with recipe `rid`."""
    probs = []
    if not rid:
        return ["no recipe: run `clipjob.py pick-recipe <job>`, write the board in that recipe and pass the same --recipe to "
                "`board --check` and the stamp"]
    if rid not in RECIPES:
        return [f"--recipe {rid}: unknown (rc-0 … rc-{len(RECIPES) - 1})"]
    if not fits(rid, mode):
        probs.append(f"{rid} ({RECIPES[rid]['th']}) is not a {mode} recipe: `clipjob.py pick-recipe <job>` picks one that is")
    if rid in recent:
        probs.append(f"{rid} ({RECIPES[rid]['th']}) was on one of the last {RECENT} boards: take the one `pick-recipe` prints "
                     f"({OVERRIDE}=1 only when Fix asked for this recipe)")
    m = RECIPE_LINE_RE.search(text)
    if not m or m.group(1) != rid:
        probs.append(f"the board has no `{card(rid)['board_line']}` line (Fix reads which recipe it is; ✏️ to change it)")
    if not CUT_LINE_RE.search(text):
        probs.append(f"no `✂️ ตัดต่อ: …` line: the post trick of this recipe ({RECIPES[rid]['cut']}), the second it lands "
                     "(autogfx --punch-at / --sticker-at take it)")
    shots = [ln for ln in text.splitlines() if SHOT_RE.match(ln)]
    still = 0
    for n, ln in enumerate(shots, 1):
        cam = CAMERA_RE.search(ln)
        if not cam:
            probs.append(f"shot line {n} has no `กล้อง: <move>` ({' / '.join(CAMERA)}; e.g. `{RECIPES[rid]['camera']}`)")
            continue
        if ORBIT_RE.search(cam.group(1)):
            probs.append(f"shot line {n} circles the product ({cam.group(1).strip()!r}): an orbit shows its back, Flow tumbles a "
                         "hand-held product (acer-predator-atlas 12-17). Push in / slide sideways instead")
            continue
        labels, bad = camera_moves(cam.group(1))
        if bad:
            probs.append(f"shot line {n} camera {', '.join(map(repr, bad))}: not a move Flow is told how to do — use "
                         f"{' / '.join(CAMERA)}")
        if mode == "hands" and any(k not in NO_FACE_OK for k in labels):
            probs.append(f"shot line {n}: {', '.join(k for k in labels if k not in NO_FACE_OK)} shows a person walking toward / "
                         "looking at the camera, a ✋ clip shows no face")
        if labels and set(labels) == {"นิ่ง"}:
            still += 1
    if shots and still == len(shots):
        probs.append("every shot is `กล้อง: นิ่ง`: at least one move (Fix 12-21: not just standing and talking)")
    # review 12-22: two rc-2 boards (nacon: seated hold-and-show) never walked; the recipe IS the walk
    if rid == "rc-2" and shots and not any(re.search(r"เดิน", re.split(r"—", ln, 1)[0]) for ln in shots):
        probs.append(f"{rid} ({RECIPES[rid]['th']}) has no shot where she walks: write the walk in a shot's action "
                     f"(before the first —), e.g. {RECIPES[rid]['beats']}")
    if rid == "rc-8":
        cams = [m.group(1) if (m := CAMERA_RE.search(ln)) else "" for ln in shots]
        if len(shots) < 2:
            probs.append(f"{rid} ({RECIPES[rid]['th']}) needs 2 shots, the hard cut is half of it (10 s = Omni 6+4)")
        elif "ถอยเร็ว" not in cams[0] or "ดันเร็ว" not in cams[0]:
            probs.append(f"{rid} ({RECIPES[rid]['th']}): shot 1 is `กล้อง: ถอยเร็ว → ดันเร็ว`")
    if rid == UGC:
        probs += ugc_board_problems(text, shots)
    if rid != "rc-0":
        hit = next((n for n, ln in enumerate(shots, 1) if CLICHE_RE.search(ln)), None)
        if hit:
            probs.append(f"shot line {hit} is the classic ลังเล → โชว์ → ยิ้ม (rc-0), not {RECIPES[rid]['th']}: write its beats "
                         f"({RECIPES[rid]['beats']})")
    return probs
