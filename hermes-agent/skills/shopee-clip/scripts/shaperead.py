#!/usr/bin/env python3
"""The product's outline, read off the real picture by a reader who is never told what it is. 0 calls of Hermes' vision budget.

    uv run --with 'opencv-python-headless<5' --with numpy python shaperead.py ref  REF.jpg
    … shaperead.py spec REF.jpg              < {"a": ["<outline>", …], "b": "<the spec's product lines>"}
    … shaperead.py shot REF.jpg --raw S.mp4  < {"a": ["<outline>", …]}

Why (cm-atmos2-pro-gold 2026-12-20): the shop sells an octagonal black pump block and gold fan blades; the spec said `a round pump
block with gold accents`, `three black fans`, Flow drew exactly that, and the check (reference and shot in ONE picture) answered
MATCH. The same model, shown the reference alone, named the octagon and the gold blades 5 times out of 5. So:

  ref   two blind outlines of the picture (clipjob puts one in the prompt as SHAPE and a Thai line on the board)
  spec  do the words the prompt carries contradict the picture?
  shot  do the product crops of the rendered shot, outlined alone, contradict the picture?

A contradiction is proposed by comparing the two TEXTS, kept only when this file's word classes say the two cannot both be true
(round / hexagonal, gold / black), then put to the pictures as a P/Q question, twice with the options swapped: the reference must
answer its own option both times, and the shot the other one. Replay of 28 jobs of 12-14..20: daily_log 2026-12-20 (6).

A part the shot leaves out is no contradiction between two texts (corsair-cx750-white 2026-12-23: a power supply without its rocker
switch passed), so `gone` asks for it: parts of the picture's outline the shot's outlines never name, kept when the reference has the
part and the shot, on a tile where that face is turned to the camera, has not, GONE_ROUNDS times out of GONE_ROUNDS.

JSON on stdout, exit 0 always: a call that fails gives {"error"}, never a block.
"""
import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import partcheck as pc  # noqa: E402

READS, ROWS, GONE_ROUNDS = 2, 6, 3
FRACS = (0.05, 0.2, 0.4, 0.6, 0.8, 0.95)
BACKOFF = (3, 8, 15, 0)
CALL_S = 40                # a whole answer takes 3-8 s; urllib's timeout is per read, so a body that never comes hangs for good
LOOK = ("for somebody who must draw it without seeing it: at most 60 words, part by part from its front (or top) end to its rear (or "
        "bottom) end. For each big part its form (round, octagonal, flat slab, thick block with rounded corners, cylinder …), its "
        "colour, where it joins the next part, and how long or thick it is compared with another part. Say how many there are of a "
        "repeated part. Several copies or colour variants of the same thing: describe one. Do not name the kind of product, the "
        "brand or what it is for. Leave out every word, number, badge and graphic on the picture, hands, people and the background. "
        "Write numbers as words.")
# the reference only: bibistori-b8 2026-12-24 was read as `transparent case with a hinged lid` off a closed case and Flow drew the lid
# standing open; deli-dl240006's six cap colours came without their rows and the lower row was drawn in other colours
LOOK_REF = (LOOK.replace("at most 60 words", "at most 75 words") + " STATE: a part that can move or come off (a lid, cap, cover, door, stand, "
            "handle) is named with the state this picture shows, in positive words (`clear dome, closed, flush on the body`, `stand folded "
            "flat`). `hinged`, `opening`, `foldable` or `removable` only when the picture shows it standing open. COLOURS: parts of one kind "
            "in different colours are listed in their order: which row (upper / lower) and from left to right (`upper row, left to right: "
            "yellow, red`).")
ASK_REF = ("Describe only the OUTLINE of the ONE product in this picture " + LOOK_REF + " Then say the same in one short Thai line (at most "
           "110 characters, plain words, no product name). Answer JSON only: {\"en\": \"...\", \"th\": \"...\"}")
ASK_SHOT = "Every tile shows the same product, cut out of one video at different moments. Describe only its OUTLINE " + LOOK
ASK_DIFF = (
    "Two people each described ONE object without naming it. A saw the real object. B {who}. Find the parts that A and B BOTH mention "
    "and where the two descriptions cannot both be true, in one of: form (round against hexagonal, flat slab against thick block, "
    "pistol grip against straight body), main colour of the part, or the number of a repeated part. Same form in other words is not a "
    "difference (octagonal / hexagonal, block / box, slab / panel, grey / silver, rounded rectangle / block with rounded corners). Not a "
    "difference either: a part only one of them mentions, size, length, order, angle, which end is the front, material, gloss, print.\n\n"
    "A: {a}\n\nB: {b}\n\nAnswer JSON only: {{\"differs\": [{{\"part\": \"...\", \"a\": \"...\", \"b\": \"...\", \"kind\": "
    "\"form|colour|number\"}}]}}, at most 4 rows, the biggest parts first, a and b in at most 6 words each, an empty list when nothing "
    "contradicts.")
ASK_PICK = ("The picture shows ONE product (several tiles = the same product). For every line say which option the product in the picture "
            "really shows, P or Q; \"X\" when neither or both fit, or the picture does not show that part clearly. {qs} Answer JSON only: "
            "{{\"1\": \"P\", \"2\": \"X\"}}")

ASK_GONE = (
    "Two people each described ONE object without naming it. A saw the real object and described it "
    "twice, B saw frames of a video of it. List the parts that BOTH descriptions of A name and B does not mention at all, neither by that "
    "name nor by another one: something set in or fixed on the body that anybody "
    "would see (a grille, a switch, a screen, a handle, a camera block, a wheel, a second unit). Not a part: the body itself, a face or "
    "side, an edge, rim, seam, trim, screw, print, label, texture, material, and a loose piece that comes off (a cap, lid, cable, box).\n\nA: {a}\n\n"
    "B: {b}\n\nAnswer JSON only: {{\"missing\": [{{\"part\": \"its colour and form in at most 6 words\", \"where\": \"the face it sits on, or "
    "the part it sits beside, at most 6 words\"}}]}}, at most 4 rows, the most striking first, an empty list when B mentions them all.")
ASK_HAS = ("The picture shows ONE product. For every line: is that part on the product in this picture? {qs} Answer JSON only: "
           "{{\"1\": \"yes\", \"2\": \"no\"}}, \"no\" also when you are not sure.")
ASK_TILE = ("The tiles S1, S2 … show ONE product at different moments of a video. For every line look for the part. {qs} First name the tile "
            "where the face it should sit on is turned most to the camera, then how that face is seen there: \"full\" (turned to the camera), "
            "\"angled\" (its details can still be read) or \"sliver\" (a narrow side strip, turned away, or a hand over it), then if the part is "
            "there. Answer JSON only: {{\"1\": {{\"tile\": \"S3\", \"face\": \"full|angled|sliver\", \"there\": \"yes|no\"}}}}")

# word -> class; two sides contradict only when both have a class and share none
OUTLINES = {"round": r"round|circular|circle|discs?|domed?|spher\w+|ball|oval|cylind\w+",
            "angular": r"octagonal|hexagonal|polygonal|square|rectangular|angular|triangular", "grip": r"pistol|trigger"}
BLOCK = {"angular": r"blocks?|cubes?|box"}           # says the outline only when no other word does (`a round pump block`)
DEPTHS = {"thin": r"flat|slabs?|thin|sheet", "thick": r"thick|cubes?|chunky"}
COLOURS = {"black": r"black|dark gr[ae]y|charcoal|space gr[ae]y", "light": r"white|silver\w*|gr[ae]y|chrome|metallic|steel",
           "gold": r"gold\w*|yellow|brass", "orange": r"orange", "red": r"red|maroon|burgundy",
           "blue": r"blue|navy|turquoise|teal|cyan", "green": r"green|olive", "pink": r"pink|rose|magenta", "purple": r"purple|violet",
           "brown": r"brown|bronze|copper|tan|beige|cream", "clear": r"clear|transparent|translucent"}
NUMBERS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
NUMBERS.update(a=1, single=1, pair=2, no=None)
ABSENT_RE = re.compile(r"\b(?:no|not|none|without|unspecified|implied|unclear)\b|mention", re.I)
# vision reads these differently from one picture to the next (a 40 px button, a strip of light on an edge)
SMALL_RE = re.compile(r"\b(?:buttons?|ports?|slots?|screws?|holes?|logo|leds?|lights?|icons?|prints?|labels?|dials?|stripes?|accents?|"
                      r"trims?|insets?|edges?|rims?|feet|foot|tips?|sockets?|grooves?|rings? detail|stitch\w*|tags?)\b", re.I)

LOOSE_RE = re.compile(r"\b(?:separate|loose|caps?|lids?|covers?|cables?|cords?|plugs?|hoses?|box|pouch|bags?|bristles?|textures?|patterns?|"
                      r"stickers?|faces?|sides?|body|nozzles?|spouts?|tabs?|woven|fabric)\b", re.I)


def classes(text, table):
    t, out = " " + str(text or "").lower() + " ", set()
    for name, rx in table.items():
        rx = rf"\b(?:{rx})\b"
        if re.search(rx, t):
            out.add(name)
            t = re.sub(rx, " ", t)
    return out


def is_outline(text):
    """An outline names a form and a colour. yoole-se-dryer 2026-12-24: the answer was `The request was rejected because it was
    considered high risk`, it was compared as if it were the shot, nothing contradicted it and the check said ok. Replay: 28 of 28
    real answers and every picture read pass, that one does not."""
    return bool(classes(text, OUTLINES) | classes(text, BLOCK) | classes(text, DEPTHS)) and bool(classes(text, COLOURS))


def outline_of(sheet, ask):
    """One blind outline of the shot, asked once more when the answer is none; "" = still none."""
    for _ in range(2):
        t = " ".join(str(ask(sheet, ASK_SHOT) or "").split())
        if is_outline(t):
            return t
    return ""


def count_of(text):
    for w in re.findall(r"[a-z]+|\d+", str(text or "").lower()):
        if w.isdigit():
            return int(w)
        if w != "a" and NUMBERS.get(w):
            return NUMBERS[w]
    return None


def contradicts(row):
    """Two wordings of one big part that cannot both be true. The model's own `differs` also lists synonyms and omissions."""
    a, b, kind = str(row.get("a") or ""), str(row.get("b") or ""), row.get("kind")
    if not row.get("part") or not a or not b or ABSENT_RE.search(a) or ABSENT_RE.search(b) or SMALL_RE.search(str(row["part"])):
        return False
    if kind == "colour" and re.search(r"\b(?:screen|display)\b", str(row["part"]), re.I):        # lit in one, off in the other: no other product
        return False
    if kind == "number":
        return bool(count_of(a) and count_of(b) and count_of(a) != count_of(b))
    pairs = ([(classes(a, OUTLINES) or classes(a, BLOCK), classes(b, OUTLINES) or classes(b, BLOCK)),
              (classes(a, DEPTHS), classes(b, DEPTHS))] if kind == "form" else
             [(classes(a, COLOURS), classes(b, COLOURS))] if kind == "colour" else [])
    return any(ca and cb and not ca & cb for ca, cb in pairs)


def merge(rows, kinds):
    """Contradicting rows, one per part and kind, biggest first, at most ROWS."""
    out = []
    for r in rows:
        r = {n: str(r.get(n) or "").strip() for n in ("part", "a", "b", "kind")} if isinstance(r, dict) else {}
        if r and r["kind"] in kinds and contradicts(r) and not any(
                r["kind"] == o["kind"] and (pc.words(r["part"]) & pc.words(o["part"]) or r["part"] == o["part"]) for o in out):
            out.append(r)
    return out[:ROWS]


def within(f, seconds=None):
    """f() under a wall clock; the stuck request stays on its daemon thread (seen 2026-12-20: 15 minutes on one answer)."""
    box = {}

    def run():
        try:
            box["ok"] = f()
        except BaseException as e:
            box["err"] = e
    th = threading.Thread(target=run, daemon=True)
    th.start(); th.join(CALL_S if seconds is None else seconds)
    if "err" in box:
        raise box["err"]
    if "ok" not in box:
        raise TimeoutError("no answer")
    return box["ok"]


def retry(f, sleep=time.sleep):
    """429 (two checks share the key), an error body without `choices` and a silent request are asked again."""
    for w in BACKOFF:
        try:
            return within(f)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or not w:
                raise
        except (KeyError, TimeoutError, ConnectionError):
            if not w:
                raise
        sleep(w)


def text_call(text):
    import autogfx as ag
    body = {"model": ag.VISION_MODEL, "temperature": 0, "thinking": {"type": "disabled"}, "messages": [{"role": "user", "content": text}]}
    req = urllib.request.Request(ag.VISION_URL, json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + ag.vision_key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def call(img, text):
    return retry(lambda: text_call(text) if img is None else pc.ask(img, text))


def differ(pairs, who, kinds, ask):
    """A count is taken from the first pair only: that outline is the one in the prompt."""
    rows = []
    for i, (a, b) in enumerate(pairs):
        got = (pc.parse_json(ask(None, ASK_DIFF.format(who=who, a=a, b=b))) or {}).get("differs") or []
        rows += [r for r in got if isinstance(r, dict) and (not i or r.get("kind") != "number")]
    return merge(rows, kinds)


def picks(img, rows, ask):
    """Per row what the picture answered in both orders: 'a', 'b' or None. X or two different answers = None; a letter that was never
    offered (`"3": "A"`, atmos) is no answer, and then the other order decides."""
    seen = []
    for flip in (False, True):
        qs = " ".join(f"{i}. {r['part']}: P) {r['b' if flip else 'a']} / Q) {r['a' if flip else 'b']}" for i, r in enumerate(rows, 1))
        d = pc.parse_json(ask(img, ASK_PICK.format(qs=qs))) or {}
        m = {"P": "b", "Q": "a", "X": "x"} if flip else {"P": "a", "Q": "b", "X": "x"}
        seen.append([m.get(str(d.get(str(i)) or "").strip().upper()[:1]) for i in range(1, len(rows) + 1)])
    return [v.pop() if len(v := {x, y} - {None}) == 1 and v <= {"a", "b"} else None for x, y in zip(*seen)]


SHUT_RE = re.compile(r"\b(?:closed|shut)\b", re.I)
AJAR_RE = re.compile(r"\b(?:open(?:ed)?|ajar|raised)\b", re.I)
HINGE_RE = re.compile(r"\b(?:hinged|foldable|openable|removable|flip-?(?:up|top))\s+(?=\w)", re.I)
IN_ORDER_RE = re.compile(r"\b(?:left to right|right to left|top to bottom|bottom to top|(?:upper|lower|top|bottom) row)\b", re.I)


# yamaha-trbx304 2026-12-27: `The body is about twice as wide as the neck is long.` A bass neck is three times as long as the body is wide, and Flow draws
# the words. A width set against ANOTHER part's length is a guess of the reader; `twice as long as it is wide` is one part and stays
CROSS_RE = re.compile(r"\bas\s+(?:wide|thick|deep|broad)\s+as\s+(?:the|its|their|each|one|a)\b[^.;]*?\b(?:is|are)\s+(?:long|tall|high)\b|"
                      r"\bas\s+(?:long|tall|high)\s+as\s+(?:the|its|their|each|one|a)\b[^.;]*?\b(?:is|are)\s+(?:wide|thick|deep|broad)\b", re.I)


def no_cross(text):
    """The outline without a sentence that measures one part's width by another part's length."""
    keep = [s for s in re.split(r"(?<=[.;])\s+", text) if not CROSS_RE.search(s)]
    return " ".join(keep) if keep else text


def as_seen(text):
    """A part read as closed is not called hinged in the same breath: Flow draws the hinge at work."""
    return HINGE_RE.sub("", text) if SHUT_RE.search(text) and not AJAR_RE.search(text) else text


def read_ref(img, ask=call):
    got = [pc.parse_json(ask(img, ASK_REF)) or {} for _ in range(READS)]
    en = [as_seen(t) for g in got if is_outline(t := no_cross(" ".join(str(g.get("en") or "").split())))]
    en.sort(key=lambda t: not IN_ORDER_RE.search(t))             # the first one goes into the prompt: the one that says which colour is where
    th = next((" ".join(str(g["th"]).split()) for g in got if g.get("th")), "")
    return {"en": en, "th": th} if en else {"error": "no outline in the answer"}


def check_spec(img, a, b, ask=call):
    rows = differ([(x, b) for x in a[:READS]], "wrote what an artist must draw", ("form", "colour", "number"), ask)
    ok = picks(img, rows, ask) if rows else []
    return {"rows": [r for r, v in zip(rows, ok) if v == "a"]}


def gone(img, sheet, a, seen, ask):
    """Parts of the real product the shot does not have -> rows of kind "missing"."""
    got = (pc.parse_json(ask(None, ASK_GONE.format(a=" / ".join(a[:READS]), b=" / ".join(seen)))) or {}).get("missing") or []
    rows = [{"part": str(r["part"]).strip(), "where": str(r.get("where") or "").strip()} for r in got if isinstance(r, dict) and r.get("part")]
    rows = [r for r in rows if not SMALL_RE.search(r["part"]) and not LOOSE_RE.search(r["part"])][:4]
    for i in range(GONE_ROUNDS if rows else 0):
        order = rows[::-1] if i % 2 else rows
        qs = " ".join(f"{n}. {r['part']} ({r['where']})." for n, r in enumerate(order, 1))
        with ThreadPoolExecutor(2) as ex:
            has, shot = ex.submit(ask, img, ASK_HAS.format(qs=qs)), ex.submit(ask, sheet, ASK_TILE.format(qs=qs))
            has, shot = pc.parse_json(has.result()) or {}, pc.parse_json(shot.result()) or {}
        keep = []
        for n, r in enumerate(order, 1):
            s = shot.get(str(n))
            if str(has.get(str(n))).lower() == "yes" and isinstance(s, dict) and str(s.get("there")).lower() == "no" \
                    and str(s.get("face")).lower() in ("full", "angled"):
                keep.append(r)
        rows = [r for r in rows if r in keep]
        if not rows:
            break
    return [{"part": r["part"], "a": f"has it ({r['where']})" if r["where"] else "has it", "b": "not there", "kind": "missing"} for r in rows]


def check_shot(img, sheet, a, ask=call):
    with ThreadPoolExecutor(READS) as ex:
        seen = list(ex.map(lambda _: outline_of(sheet, ask), range(min(READS, len(a)))))
        said = next((s for s in seen if s), None)
        if not said:
            raise RuntimeError("no outline of the shot in the answers")
        seen = [s or said for s in seen]
        lost = ex.submit(gone, img, sheet, a, seen, ask)
        res = differs_in_shot(img, sheet, a, seen, ask)
        try:
            res["rows"] += lost.result()
        except Exception as e:                      # the older check keeps its answer
            res["gone_error"] = f"{type(e).__name__}: {e}"[:120]
    return res


def differs_in_shot(img, sheet, a, seen, ask):
    rows = differ(list(zip(a, seen)), "saw frames of a video of it", ("form", "colour"), ask)     # tiles hide parts: no counting
    if rows:
        ref = picks(img, rows, ask)
        rows = [r for r, v in zip(rows, ref) if v == "a"]
    shot = picks(sheet, rows, ask) if rows else []
    return {"seen": seen[0] if seen else "", "rows": [r for r, v in zip(rows, shot) if v == "b"]}


def picture(path, side=1280):
    import cv2
    im = cv2.imread(path)
    if im is None:
        raise RuntimeError(f"not a readable picture: {path}")
    s = min(1.0, side / max(im.shape[:2]))
    return cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("ref", "spec", "shot"))
    ap.add_argument("ref")
    ap.add_argument("--raw")
    a = ap.parse_args(argv)
    try:
        img = picture(a.ref)
        d = {} if a.what == "ref" else json.load(sys.stdin)
        if a.what == "ref":
            res = read_ref(img)
        elif a.what == "spec":
            res = check_spec(img, d["a"], d["b"])
        else:
            cut = pc.crops(a.raw, a.ref, pc.times_in(a.raw, FRACS))
            if len(cut) < pc.MIN_TILES:
                raise RuntimeError(f"the product was found in {len(cut)} frame(s)")
            res = check_shot(img, pc.grid([pc.cell(im, f"S{i}") for i, (_, im) in enumerate(cut, 1)], 3), d["a"])
    except Exception as e:                          # key, network, timeout: not read, never a block
        res = {"error": f"{type(e).__name__}: {e}"[:200]}
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
