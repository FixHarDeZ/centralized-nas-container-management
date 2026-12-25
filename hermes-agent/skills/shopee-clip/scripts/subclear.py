#!/usr/bin/env python3
"""Keep a burned Thai subtitle off the product the presenter holds.

The subtitle sits in a fixed band (bottom y 815, 2 lines ~ y 690-815, x 60-580): chest height, which is exactly
where Flow puts a held product however the prompt asks for "beside her cheek". 2026-11-27 all three 🧑 clips
(keem, airnub, decker) ran a sub across the product: the case and driver at 5.4-7.5 s, the drill at 5.4-9.6 s.

post_presenter measures the product box at 3 moments of each subtitle event (`autogfx.py boxes`, the ref's hue)
and the head box (pillclear), and `choose()` picks where that event goes. The overlap of a rect with the product
is the worst moment's max(share of the product it covers, share of the sub drawn on the product): a union of the
boxes over a cut reads small against its own size while the one-line "แบตสองก้อน" sat right on the battery.
  * a moment whose product box fills > CLOSE_UP of the frame (an insert close-up: nothing can miss it) is left
    out — except a held product up to HELD_MAX with her face in frame clear of it and the box above the frame
    bottom (zentor-toolbag 12-12); no moment left -> kept;
  * overlap <= COVER_MAX -> kept where it is;
  * else the nearest rect (bottom y, centre x) inside the safe box (x 60-580, y 270-832: under the pill band,
    above the bottom-UI band) that misses the head and overlaps the least — moved when that brings it under
    COVER_MAX, halves it, or cuts it by GAIN (decker 5.8-8.1: 0.75 -> 0.40, the drill's tip instead of its body);
  * nothing better -> left in the band ("stuck": a close-up insert the product fills), a report note, never on
    the face.
With no head measured the sub never climbs above its band (it could land on a face it cannot see).
Mother + child cast (`faces`, every head of the window): a sub over ANY face moves like a sub over the product,
and no candidate may touch one. saker-stroller 2026-12-08: the toddler's face sat at y 640-775 in the stroller,
right in the sub band, and 4 subs covered it (FLAG only, Fix shipped it).
Pure geometry, no I/O: unit-tested in test_subclear.py.
"""
import itertools

import thainum

W, H = 720, 1280
X_LO, X_HI = 60, 580          # sub text area (safe-zones.md; the style's MarginL 60 / MarginR 140)
Y_TOP, Y_BOT = 270, 832       # under the pill band (196-262) / the bottom-UI band starts at 832
LINE_H = 48                   # libass sets lines one Fontsize apart (asssize.py)
OUTLINE = 6                   # Outline 5 + shadow
COVER_MAX = 0.2               # overlap (see covered) a sub may have with the product and stay put
GAIN = 0.25                   # an overlap cut by this much is worth the move
CLOSE_UP = 0.3                # a product box over this share of the frame = an insert close-up, not avoidable ...
HELD_MAX = 0.5                # ... unless her face is in frame clear of it and it stops above the frame bottom: a
                              # big HELD product (zentor-toolbag 12-12: 0.30 of the frame at chest height, under the
                              # sub every frame, left out as a "close-up"); over HELD_MAX / reaching the bottom
                              # (worn: a waist pouch, a hoodie) / over her face stays a close-up
BOTTOM_EDGE = 40
FACE_PAD = 12
ON_FACE = 0.1                 # share of a face (padded) the sub may cover before it has to move (family cast)
STEP = 10


def area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def inter(a, b):
    return area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def union(boxes):
    boxes = [b for b in boxes if b]
    if not boxes:
        return None
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def size(line_widths, scale=1.0):
    """Text widths of the lines (px at the render size) -> (w, h) of the drawn subtitle (at `scale` of the style size)."""
    return max(line_widths) * scale + 2 * OUTLINE, len(line_widths) * LINE_H * scale + 2 * OUTLINE


def fold(line, room, width):
    """One line -> the rows it is drawn in: broken at spaces only, as few rows as fit `room` px, evenly filled. gen_vo writes a whole
    sentence as one line and libass wraps it (ugreen-n52-mount 12-23: 805 px in 620), so a box of the unbroken line is not where
    the sub is; the burner writes these rows with \\N."""
    words, best = line.split(" "), None
    if width(line) <= room or len(words) > 14:
        return [line]
    for n in range(2, len(words) + 1):
        for cuts in itertools.combinations(range(1, len(words)), n - 1):
            rows = [" ".join(words[a:b]) for a, b in zip((0, *cuts), (*cuts, len(words)))]
            wide = max(width(r) for r in rows)
            cost = (wide > room, any(thainum.keep_together(a, b) for a, b in zip(rows, rows[1:])), wide)
            if best is None or cost < best[2]:
                best = (wide, rows, cost)
        if best[0] <= room:
            break
    return best[1] if best else [line]


def rect(cx, yb, w, h):
    return (cx - w / 2, yb - h, cx + w / 2, yb)


def covered(r, prods):
    """Worst moment: max over the product boxes of max(share of the box under r, share of r over the box)."""
    out = 0.0
    for b in prods:
        if b and area(b):
            i = inter(r, b)
            out = max(out, i / area(b), i / area(r))
    return out


def pad(f):
    return (f[0] - FACE_PAD, f[1] - FACE_PAD, f[2] + FACE_PAD, f[3] + FACE_PAD)


def on_faces(r, faces):
    """The sub rect covers > ON_FACE of a padded face."""
    return any(area(pad(f)) and inter(r, pad(f)) > ON_FACE * area(pad(f)) for f in faces or ())


def close_up(b, face, faces=()):
    """An insert close-up / a worn product / one with a face in it (the child in a stroller): nothing a moved sub
    can miss, so the moment is left out."""
    a = area(b)
    if a <= CLOSE_UP * W * H:
        return False
    return (a > HELD_MAX * W * H or face is None or b[3] >= H - BOTTOM_EDGE
            or any(inter(b, pad(f)) > 0 for f in (face, *(faces or ()))))


def left_out(rect_, prods, face=None, faces=()):
    """The close-up moments choose() does not count although the sub sits on the product there -> [(index, share of the frame)].
    rc-8 opens on them: hanze-uv35, ryzen-5500x3d-hands and deli-dl240006-hands 2026-12-24 / 25 had the product at 0.51-0.63 of the frame
    for 1.5-2 s, wider and taller than the whole safe box, the sub on it, and the note said 0%."""
    return [(i, round(area(b) / (W * H), 2)) for i, b in enumerate(prods or [])
            if b and close_up(b, face, faces) and covered(rect_, [b]) > COVER_MAX]


def choose(w, h, prods, face, mv=465, ml=60, mr=140, faces=(), faceless=False):
    """prods = the product box at each sampled moment (None = not found), face = her head, faces = every other
    head to keep clear of (mother + child cast) -> {"how": kept|moved|stuck, "cx", "yb", "cover", "cover0",
    "rect", "on_face"}. "on_face" = the kept/stuck rect still covers one of `faces`.
    faceless = no person in the shot (✋ hands, 📦): the sub may climb above its band with no head measured."""
    # one box = a flat list of numbers; a list of moments may lead with None (product not found then).
    # adjwrench-tap / deli-trekking-pole 2026-11-28/30: [None, None, None] was read as ONE box -> TypeError
    one = bool(prods) and isinstance(prods[0], (int, float))
    prods = [b for b in ([prods] if one else prods or []) if b and not close_up(b, face, faces)]
    cx0, yb0 = (ml + W - mr) / 2, H - mv
    r0 = rect(cx0, yb0, w, h)
    c0 = covered(r0, prods)
    hit0 = on_faces(r0, faces)
    res = {"how": "kept", "cx": cx0, "yb": yb0, "cover": round(c0, 2), "cover0": round(c0, 2), "rect": r0,
           "on_face": hit0}
    if c0 <= COVER_MAX and not hit0:
        return res
    fr = pad(face) if face else None
    others = [pad(f) for f in faces or ()]
    xs = list(range(int(X_LO + w / 2), int(X_HI - w / 2) + 1, STEP)) or [int(cx0)]
    best = None
    for yb in range(Y_BOT, int(Y_TOP + h) - 1, -STEP):
        if fr is None and yb < yb0 and not faceless:
            continue
        for cx in xs:
            r = rect(cx, yb, w, h)
            if fr and inter(r, fr) > 0 or any(inter(r, f) > 0 for f in others):
                continue
            c = covered(r, prods)
            cost = c + abs(yb - yb0) / 2000 + abs(cx - cx0) / 4000
            if best is None or cost < best[0]:
                best = (cost, cx, yb, c, r)
    # off a face: any spot that touches no face and covers no more of the product than the band did (or <= COVER_MAX)
    # a big held box (over CLOSE_UP) moves the sub only clear of it: a half-way move up a worn hoodie just puts the
    # sub on her neck still over the garment (gq-ed-oversized-hoodie replay 12-12: 100% -> 61-73%)
    big = any(area(b) > CLOSE_UP * W * H for b in prods)
    if best and (best[3] <= COVER_MAX or not big and (best[3] <= c0 / 2 or best[3] <= c0 - GAIN)
                 or hit0 and best[3] <= max(c0, COVER_MAX)):
        return {"how": "moved", "cx": best[1], "yb": best[2], "cover": round(best[3], 2), "cover0": round(c0, 2),
                "rect": best[4], "on_face": False}
    return {**res, "how": "stuck"}


# review 12-22: subs left on the held product (surface 4/4, mali 3/3, dodo 2/4); a smaller sub fits beside it more often
SMALL = 0.75
ROOM = X_HI - X_LO - 2 * OUTLINE     # a row that can be moved around inside the safe box
SMALL_TAG = "{\\fscx75\\fscy75}"


def shrink(line_widths, prods, face, stuck, **kw):
    """A `stuck` choice -> the same sub at SMALL size placed off the product ({..., "scale": SMALL, "w": w}), else `stuck`.
    kw = choose()'s keywords (mv, faces, faceless). The burner prefixes the Dialogue text with SMALL_TAG."""
    w, h = size(line_widths, SMALL)
    ch = choose(w, h, prods, face, **kw)
    if ch["how"] in ("moved", "kept") and ch["cover"] < stuck["cover0"]:     # kept = the small one fits in the band
        return {**ch, "how": "moved", "scale": SMALL, "w": w}
    return stuck


def margins(choice, w):
    """ASS Dialogue MarginL / MarginR / MarginV that draw the sub at the chosen place (alignment 2, no wrap)."""
    ml = round(choice["cx"] - w / 2 - 4)
    mr = round(W - (choice["cx"] + w / 2 + 4))
    return max(1, ml), max(1, mr), max(1, round(H - choice["yb"]))
