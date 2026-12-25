#!/usr/bin/env python3
"""Poster-style posting cover (Fix 2026-11-17: "แนวนี้โอเคเลยเอาแบบนี้ … gen ปกแบบนี้ให้ทุกคลิป").

Usage:
  uv run --with pillow python make_poster_cover.py spec.json --out cover.jpg

A 1080x1920 JPG: blurred hero behind a rounded card that holds a Thai headline, an optional sub ribbon,
the hero photo (optional corner badge), 0-3 detail circles and a row of selling-point chips.
Recipe, where each picture and each word comes from, and the checks: references/poster-cover.md.

spec.json (paths are relative to the spec file):
  {"hero": "frame.jpg",                  # picture WITHOUT burned text: a raw shot frame, key art, a clean listing photo
   "hero_box": [x0, y0, x1, y1],         # optional crop of the hero, source pixels
   "hero_focus": [0.5, 0.42],            # optional: which part survives the cover-fit crop (0..1, 0..1)
   "title": ["น้ำหอมติดช่องแอร์", "แค่คลิป ก็หอม!"],   # 1-2 lines
   the last line takes the accent colour
   "sub": "เปลี่ยนกลิ่นอับในรถ ให้หอมสดชื่น",             # optional ribbon
   "badge": ["มี 2 สี", "ฟ้า / ดำ"],                    # optional sticker on the hero, 1-2 short lines
   "circles": [{"image": "img1.jpg", "box": [372, 262, 772, 662], "label": "แพ็กเกจสีฟ้า"},   # 0-3 detail slots
               {"image": "case.jpg", "shape": "card", "label": "ปกเกม"}],
   "chips": ["ติดช่องแอร์", "ดีไซน์คริสตัลใส"],          # 2-4
   "theme": "auto"}                      # auto = hue of the hero
   or blue|green|pink|purple|orange|red|teal|gold

Detail slots (Fix 2026-11-18: blurry / meaningless / cropped circles):
  shape "circle" (default) — a square-ish close-up of ONE detail. The source (after box + border trim) must be
    roughly square (w/h 0.8-1.25) and at least as many pixels as the circle shows (no upscaling): a 170 px crop of a
    720p frame is refused — take a listing detail photo instead.
  shape "card" — the WHOLE picture in a rounded rectangle at its own aspect (a game case, a pack, a box art);
    nothing is cut off. Also needs enough pixels.
  A uniform white/black border is trimmed off every picture first (listing photos and screenshots carry them).
  1-2 slots draw bigger than 3.

A presenter's face is always whole (Fix 2026-12-13: "ปกอยากให้เห็นหน้าเต็ม"; 14 of 64 posters cut it at the eyes or the
forehead): the face is found on the hero (facecheck.py), the crop keeps the whole head, and the detail slots sit as
insets in the hero's bottom corners (max 2) so the hero stays tall. A hero_box that cuts the head is refused.
"hero_face": "none" in the spec switches this off - only when the hit is not a face (the JSON prints `head`).

The JPG carries a comment (`poster-cover v1 spec=<file>`; the folder alone until 2026-12-25): clipjob.py deliver takes no cover without it.

Every text shrinks to fit down to a floor size
one that still does not fit stops the run and names the
element (shorten it — nothing is ever clipped). Price / discount wording is refused like make_cover.py.
Thai needs Raqm shaping: the run stops when Pillow has none (tone marks would be dropped silently).
"""
import argparse
import colorsys
import json
import math
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features

W, H = 1080, 1920
PX, PY, PW, PH = 90, 150, 900, 1600          # the card
PAD = 40
FONT = os.environ.get("POSTER_FONT") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gameplay-clips", "fonts", "Itim-Regular.ttf")
HUES = {"blue": 0.60, "green": 0.36, "pink": 0.92, "purple": 0.75, "orange": 0.07, "red": 0.99, "teal": 0.50, "gold": 0.12}
YEL, WHITE = (255, 214, 92), (255, 255, 255)
BANNED = [
    re.compile(r"\d[\d,.\s]*\s*(%|฿|\$|€|£|¥|baht|thb|บาท|usd)", re.I),
    re.compile(r"[%฿$€£¥]"),
    re.compile(r"\b(price[sd]?|pricing|sale|sales|off|baht|thb|discount|promo|cheap(er|est)?|deal|free)\b", re.I),
    re.compile(r"(ราคา|บาท|ลด|ส่วนลด|โปร|แถม|ฟรี|ถูกสุด|คูปอง)"),
]


MARK = "poster-cover v2 spec="                # clipjob.cover_problem() reads it: keep both in step
HERO_MARK = b"hero-src="                      # hero_pick.MARK


def hero_source(path):
    """Where the hero picture came from: the video hero_pick.py took it out of, else `file:<name>`."""
    with Image.open(path) as im:
        note = im.info.get("comment") or b""
    note = note if isinstance(note, bytes) else str(note).encode()
    return note[len(HERO_MARK):].decode("utf-8", "replace") if note.startswith(HERO_MARK) else "file:" + os.path.basename(path)


FACE_MIN = 120                                # px on a 720-wide frame; palms are boxed at 94-140, hence the next line
FACE_SURE = 150                               # below this a hit counts only in the upper half of the picture
INSET_R = {1: 135, 2: 120}                    # detail slots on a hero with a face


class Bad(Exception):
    pass


def font(sz):
    return ImageFont.truetype(FONT, sz, layout_engine=ImageFont.Layout.RAQM)


_probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))


def width(s, sz, stroke=0):
    return _probe.textlength(s, font=font(sz)) + 2 * stroke


def fit_size(s, maxw, start, floor, what, stroke_ratio=0.0):
    """Largest size in [floor, start] at which `s` is no wider than maxw."""
    for sz in range(start, floor - 1, -2):
        if width(s, sz, round(sz * stroke_ratio)) <= maxw:
            return sz
    raise Bad(f"{what} does not fit: '{s}' is wider than {maxw} px even at {floor} px — shorten it")


def check_text(s, what):
    if not isinstance(s, str) or not s.strip():
        raise Bad(f"{what} is empty")
    for rx in BANNED:
        m = rx.search(s)
        if m:
            raise Bad(f"REFUSED {what}: '{s}' contains price/discount wording ({m.group(0)!r}) — house rule")


def cover_fit(im, w, h, cx=0.5, cy=0.5):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = round((r.width - w) * cx), round((r.height - h) * cy)
    return r.crop((x, y, x + w, y + h))


def crop_box(im, box, what):
    if box is None:
        return im
    if len(box) != 4:
        raise Bad(f"{what}: box must be [x0, y0, x1, y1]")
    x0, y0, x1, y1 = (int(v) for v in box)
    if not (0 <= x0 < x1 <= im.width and 0 <= y0 < y1 <= im.height):
        raise Bad(f"{what}: box {box} is outside the {im.width}x{im.height} image")
    return im.crop((x0, y0, x1, y1))


def find_face(im):
    """The biggest face (x0, y0, x1, y1) in the picture's own pixels, or None. Best effort: no OpenCV = None + a note."""
    s = min(720 / im.width, 1280 / im.height)
    small = contain(im, 720, 1280)
    pad = Image.new("RGB", (720, 1280))       # facecheck squeezes its input to 720x1280: pad, never distort
    pad.paste(small, (0, 0))
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "hero.jpg")
        pad.save(f, quality=95)
        try:
            p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
                                os.path.join(os.path.dirname(os.path.abspath(__file__)), "facecheck.py"),
                                "--min", str(FACE_MIN), f], capture_output=True, text=True, timeout=180)
            found = json.loads(p.stdout)["frames"][0] or []
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError) as e:
            print(f"make_poster_cover: face not checked ({type(e).__name__}) - look at the cover", file=sys.stderr)
            return None
    found = [b for b in found if b[2] - b[0] >= FACE_SURE or (b[1] + b[3]) / 2 < small.height / 2]
    if not found:
        return None
    return tuple(v / s for v in max(found, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])))


def head_of(face, im):
    """Face box (eyebrows to chin) -> the whole head with hair, inside the picture."""
    x0, y0, x1, y1 = face
    w, h = x1 - x0, y1 - y0
    return (max(0, x0 - 0.1 * w), max(0, y0 - 0.45 * h), min(im.width, x1 + 0.1 * w), min(im.height, y1 + 0.12 * h))


def place_hero(im, w, h, fx, fy, head=None):
    """Cover-fit like cover_fit(), moved as little as needed to keep the whole head. -> (picture, scale, left, top)"""
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = (r.width - w) * fx, (r.height - h) * fy
    if head:
        a = [v * s for v in head]
        if a[3] - a[1] > h + 2 or a[2] - a[0] > w + 2:
            raise Bad(f"the presenter's head fills the hero ({round(a[3] - a[1])} px of {h}) - pick a frame where the "
                      f"whole head and the product both show")
        m = min(16, (h - (a[3] - a[1])) / 2)
        y = min(max(y, a[3] + m - h), a[1] - m)
        x = min(max(x, a[2] - w), a[0])
    x, y = round(min(max(x, 0), r.width - w)), round(min(max(y, 0), r.height - h))
    return r.crop((x, y, x + w, y + h)), s, x, y


def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def busy(im, box):
    """Edge energy of a region: the inset goes to the calmer corner, away from the product."""
    g = im.crop(tuple(round(v) for v in box)).convert("L").filter(ImageFilter.FIND_EDGES)
    h = g.histogram()
    return sum(i * n for i, n in enumerate(h)) / max(1, sum(h))


def trim_border(im, tol=18):
    """Drop a uniform near-white or near-black frame (a listing photo's padding, a screenshot's bar).
    Only a border whose colour is near white or near black is cut; a coloured edge is picture."""
    for edge in ((255, 255, 255), (0, 0, 0)):
        corners = [im.getpixel(p) for p in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1))]
        if not any(max(abs(a - b) for a, b in zip(c, edge)) <= tol for c in corners):
            continue
        diff = ImageChops.difference(im, Image.new("RGB", im.size, edge)).convert("L").point(lambda v: 255 if v > tol else 0)
        bb = diff.getbbox()
        if bb and (bb[2] - bb[0]) * (bb[3] - bb[1]) >= 0.25 * im.width * im.height:
            im = im.crop(bb)
    return im


def need_pixels(im, w, h, what):
    """Refuse a picture shown bigger than it is (upscaled = mush)."""
    if im.width < 0.9 * w or im.height < 0.9 * h:
        raise Bad(f"{what} is too small: {im.width}x{im.height} px shown at {round(w)}x{round(h)} would be upscaled "
                  f"(blurry) — use a bigger box or a higher-resolution picture (a listing detail photo)")


def contain(im, w, h):
    s = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


def rounded(im, rad):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width, im.height), rad, fill=255)
    im = im.convert("RGBA")
    im.putalpha(m)
    return im


def shadow(base, box, rad, blur=14, off=8, colour=(10, 30, 60, 110)):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + off, box[2], box[3] + off), rad, fill=colour)
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))


def hero_hue(im):
    """Mean hue of the saturated pixels (circular mean)
    None for a grey picture."""
    small = im.resize((64, 64)).convert("HSV")
    sx = sy = n = 0.0
    raw = small.tobytes()
    for h, s, v in zip(raw[0::3], raw[1::3], raw[2::3]):
        if s > 70 and v > 60:
            a = h / 255 * 2 * math.pi
            sx += math.cos(a) * s
            sy += math.sin(a) * s
            n += s
    if n < 64 * 64 * 0.04 * 70:
        return None
    return (math.atan2(sy, sx) / (2 * math.pi)) % 1.0


def palette(theme, hero):
    if theme in (None, "auto"):
        hue = hero_hue(hero)
        hue = HUES["blue"] if hue is None else hue
    elif theme in HUES:
        hue = HUES[theme]
    else:
        raise Bad(f"theme '{theme}' unknown: auto or one of {', '.join(sorted(HUES))}")
    def rgb(lum, sat):
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue, lum, sat))

    return {"dark": rgb(0.26, 0.62), "mid": rgb(0.53, 0.62), "top": rgb(0.95, 0.9), "bottom": rgb(0.78, 0.8)}


def chip_rows(chips, maxw):
    """-> (font size, rows of (text, width)). One row when it fits at >=30 px, else two."""
    for nrows in (1, 2):
        for sz in range(40, 28, -2):
            ws = [width(c, sz) + 92 for c in chips]
            if max(ws) > maxw:
                continue
            rows, cur, used = [], [], 0
            for c, w in zip(chips, ws):
                if cur and used + 18 + w > maxw:
                    rows.append(cur)
                    cur, used = [], 0
                used += w + (18 if cur else 0)
                cur.append((c, w))
            rows.append(cur)
            if len(rows) <= nrows:
                return sz, rows
    raise Bad(f"chips do not fit in two rows of {maxw} px: {chips} — shorten them or drop one")


def build(spec, base=".", slot_pics=None):
    """-> the cover. slot_pics (a list) receives each detail slot exactly as it is pasted."""
    if not features.check("raqm"):
        raise Bad("Pillow has no Raqm here: Thai tone marks would be dropped. Run inside the Hermes container "
                  "(uv run --with pillow) — never on a machine without libraqm")
    def path(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    title = spec.get("title") or []
    title = [title] if isinstance(title, str) else list(title)
    if not 1 <= len(title) <= 2:
        raise Bad("title needs 1 or 2 lines")
    sub, badge = spec.get("sub"), spec.get("badge")
    badge = [badge] if isinstance(badge, str) else list(badge or [])
    circles, chips = list(spec.get("circles") or []), list(spec.get("chips") or [])
    if len(badge) > 2:
        raise Bad("badge takes at most 2 lines")
    if len(circles) > 3:
        raise Bad("at most 3 circles")
    if not 2 <= len(chips) <= 4:
        raise Bad("chips: 2 to 4 selling points")
    for i, t in enumerate(title):
        check_text(t, f"title line {i + 1}")
    if sub is not None:
        check_text(sub, "sub")
    for i, t in enumerate(badge):
        check_text(t, f"badge line {i + 1}")
    for i, c in enumerate(circles):
        check_text(c.get("label"), f"circle {i + 1} label")
    for i, t in enumerate(chips):
        check_text(t, f"chip {i + 1}")
    if not spec.get("hero"):
        raise Bad("spec needs a hero image")
    for i, c in enumerate(circles):
        if c.get("shape", "circle") not in ("circle", "card"):
            raise Bad(f"circle {i + 1}: shape must be 'circle' or 'card', not {c.get('shape')!r}")
    src = Image.open(path(spec["hero"])).convert("RGB")
    look = spec.get("hero_face") != "none"
    face = find_face(src) if look else None
    if face and spec.get("hero_box"):
        hb, head = spec["hero_box"], head_of(face, src)
        if len(hb) == 4 and overlap(head, hb) < 0.97 * (head[2] - head[0]) * (head[3] - head[1]):
            raise Bad(f"hero_box {hb} cuts the presenter's head (head = {[round(v) for v in head]}): posters show the "
                      f"whole face - drop hero_box or widen it")
    hero = trim_border(crop_box(src, spec.get("hero_box"), "hero_box"))
    if face and hero.size != src.size:
        face = find_face(hero)
    head = head_of(face, hero) if face else None
    if face and len(circles) > 2:
        raise Bad("a hero with the presenter's face takes at most 2 detail slots - drop the weakest one")
    fx, fy = spec.get("hero_focus") or (0.5, 0.42)
    pal = palette(spec.get("theme"), hero)
    DARK, MID = pal["dark"], pal["mid"]
    inner = PW - 2 * PAD

    # ---- measure everything first: the hero takes what is left
    tsz = [fit_size(t, inner, 124 if i == len(title) - 1 and len(title) > 1 else 108, 60, f"title line {i + 1}", 0.09)
           for i, t in enumerate(title)]
    ssz = fit_size(sub, inner - 68, 46, 32, "sub") if sub else 0
    csz, rows = chip_rows(chips, PW - 24)
    n = len(circles)
    inset = bool(head and n)
    R = INSET_R[n] if inset else {1: 170, 2: 160}.get(n, 122)     # 1-2 detail slots draw bigger
    step = {2: 380, 3: 285}.get(n, 0)             # centre-to-centre
    slot_w = 2 * R + 40 if inset else {1: 640, 2: 360, 3: 262}.get(n, 0)      # widest a card may be
    lsz = [fit_size(c["label"], slot_w if n == 1 and not inset else 2 * R + 30, 40, 32, f"circle {i + 1} label")
           for i, c in enumerate(circles)]
    slots = []                                    # (shape, picture ready to paste)
    for i, c in enumerate(circles):
        what = f"circle {i + 1} ('{c['label']}')"
        src = trim_border(crop_box(Image.open(path(c["image"])).convert("RGB"), c.get("box"), what))
        if c.get("shape", "circle") == "circle":
            ratio = src.width / src.height
            if not 0.8 <= ratio <= 1.25:
                raise Bad(f"{what}: a circle needs a square-ish picture, this one is {src.width}x{src.height} "
                          f"(w/h {ratio:.2f}) and the circle would cut most of it off — give a square box around the "
                          f"detail, or \"shape\": \"card\" to show the whole picture")
            need_pixels(src, 2 * R, 2 * R, what)
            im = cover_fit(src, 2 * R, 2 * R).convert("RGBA")
            m = Image.new("L", (2 * R, 2 * R), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 2 * R, 2 * R), fill=255)
            im.putalpha(m)
            slots.append(("circle", im))
        else:
            dw = min(slot_w, 2 * R * src.width / src.height)
            dh = dw * src.height / src.width
            need_pixels(src, dw, dh, what)
            slots.append(("card", rounded(contain(src, dw, dh), 24)))
    if slot_pics is not None:
        slot_pics.extend(im for _, im in slots)
    bsz = [fit_size(t, 260, 54 if i == 0 else 42, 30, f"badge line {i + 1}") for i, t in enumerate(badge)]
    y = 28
    title_y = []
    for sz in tsz:
        title_y.append(y + round(sz * 0.62))
        y += round(sz * 1.2)
    sub_y = None
    if sub:
        sub_y = y + 6
        y = sub_y + 68
    hero_top = y + 22
    chips_h = len(rows) * 78 + (len(rows) - 1) * 14
    chips_y = PH - 52 - chips_h
    hero_bot = chips_y - 40
    circ_cy = None
    if inset:
        circ_cy = hero_bot - 20 - 44 - R
    elif circles:
        circ_cy = chips_y - 56 - 44 - R
        hero_bot = circ_cy - R - 26
    if hero_bot - hero_top < 420:
        raise Bad(f"only {hero_bot - hero_top} px left for the hero photo — drop a title line, the sub or the circles")

    # ---- paint
    bg = cover_fit(hero, W, H, fx, fy).filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (W, H), (*(c // 3 for c in DARK), 95)))
    shadow(bg, (PX, PY, PX + PW, PY + PH), 44, 30, 16, (0, 0, 0, 150))
    grad = Image.new("RGB", (1, PH))
    for gy in range(PH):
        t = gy / PH
        grad.putpixel((0, gy), tuple(round(a + (b - a) * t) for a, b in zip(pal["top"], pal["bottom"])))
    card = grad.resize((PW, PH)).convert("RGBA")
    hb = (PAD, hero_top, PW - PAD, hero_bot)
    shadow(card, hb, 36)
    shown, hs, hx, hy = place_hero(hero, hb[2] - hb[0], hb[3] - hb[1], fx, fy, head)
    card.alpha_composite(rounded(shown, 36), hb[:2])
    on_card = None                                # the face in card coordinates: nothing is drawn over it
    if face:
        on_card = (face[0] * hs - hx + hb[0], face[1] * hs - hy + hb[1], face[2] * hs - hx + hb[0], face[3] * hs - hy + hb[1])
    cxs = [PW // 2 + round((i - (n - 1) / 2) * step) for i in range(n)]
    if inset:
        left, right = hb[0] + 24 + R, hb[2] - 24 - R
        def spot(cx):
            return (cx - R, circ_cy - R, cx + R, circ_cy + R + 44)
        cxs = [left, right]
        if n == 1:
            def cost(cx):
                b = spot(cx)
                return (overlap(b, on_card) > 0, busy(shown, (b[0] - hb[0], b[1] - hb[1], b[2] - hb[0], b[3] - hb[1])))
            cxs = [min((right, left), key=cost)]
        if any(overlap(spot(cx), on_card) for cx in cxs):
            raise Bad("a detail slot would cover the presenter's face - drop the slots or pick a frame with a smaller face")
    d = ImageDraw.Draw(card)
    d.rounded_rectangle(hb, 36, outline=WHITE, width=8)
    soft = (*DARK, 140)
    for i, (t, sz, ty) in enumerate(zip(title, tsz, title_y)):
        f, sw = font(sz), round(sz * 0.09)
        fill = YEL if (i == len(title) - 1 and len(title) > 1) else WHITE
        d.text((PW // 2 + 4, ty + 6), t, font=f, fill=soft, anchor="mm", stroke_width=sw, stroke_fill=soft)
        d.text((PW // 2, ty), t, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=DARK)
    if sub:
        tw = width(sub, ssz)
        d.rounded_rectangle((PW / 2 - tw / 2 - 34, sub_y, PW / 2 + tw / 2 + 34, sub_y + 68), 34, fill=DARK)
        d.text((PW // 2, sub_y + 32), sub, font=font(ssz), fill=WHITE, anchor="mm")
    if badge:
        bw = max(width(t, sz) for t, sz in zip(badge, bsz)) + 56
        bh = 36 + sum(round(sz * 1.15) for sz in bsz)
        sb = (hb[2] - bw + 14, hb[1] + 24, hb[2] + 14, hb[1] + 24 + bh)
        if on_card and overlap(sb, on_card):      # top right would hide the face: top left, else under the chin
            low = on_card[3] + 20
            spots = [(hb[0] - 14, sb[1], hb[0] - 14 + bw, sb[3]), (sb[0], low, sb[2], low + bh)]
            sb = min(spots, key=lambda b: overlap(b, on_card))
        shadow(card, sb, 30, 10, 6)
        d = ImageDraw.Draw(card)
        d.rounded_rectangle(sb, 30, fill=YEL, outline=DARK, width=6)
        by = sb[1] + 18
        for t, sz in zip(badge, bsz):
            d.text(((sb[0] + sb[2]) // 2, by + round(sz * 0.55)), t, font=font(sz), fill=DARK, anchor="mm")
            by += round(sz * 1.15)
    for i, (c, sz, (shape, im)) in enumerate(zip(circles, lsz, slots)):
        cx = cxs[i]
        if shape == "circle":
            shadow(card, (cx - R, circ_cy - R, cx + R, circ_cy + R), R)
            card.alpha_composite(im, (cx - R, circ_cy - R))
            d = ImageDraw.Draw(card)
            d.ellipse((cx - R, circ_cy - R, cx + R, circ_cy + R), outline=WHITE, width=9)
            d.ellipse((cx - R - 5, circ_cy - R - 5, cx + R + 5, circ_cy + R + 5), outline=MID, width=4)
        else:
            x0, y0 = cx - im.width // 2, circ_cy + R - im.height     # bottom-aligned, label sits on its foot
            box = (x0, y0, x0 + im.width, y0 + im.height)
            shadow(card, box, 24)
            card.alpha_composite(im, (x0, y0))
            d = ImageDraw.Draw(card)
            d.rounded_rectangle(box, 24, outline=WHITE, width=8)
            d.rounded_rectangle((box[0] - 5, box[1] - 5, box[2] + 5, box[3] + 5), 28, outline=MID, width=4)
        tw = width(c["label"], sz)
        d.rounded_rectangle((cx - tw / 2 - 20, circ_cy + R - 14, cx + tw / 2 + 20, circ_cy + R + 44), 28,
                            fill=WHITE, outline=MID, width=4)
        d.text((cx, circ_cy + R + 14), c["label"], font=font(sz), fill=DARK, anchor="mm")
    cy = chips_y
    for row in rows:
        x = (PW - sum(w for _, w in row) - 18 * (len(row) - 1)) / 2
        for t, w in row:
            d.rounded_rectangle((x, cy, x + w, cy + 78), 39, fill=WHITE, outline=DARK, width=4)
            d.ellipse((x + 14, cy + 14, x + 64, cy + 64), fill=MID)
            d.line((x + 27, cy + 40, x + 36, cy + 50, x + 52, cy + 29), fill=WHITE, width=6, joint="curve")
            d.text((x + 74, cy + 37), t, font=font(csz), fill=DARK, anchor="lm")
            x += w + 18
        cy += 78 + 14
    bg.alpha_composite(rounded(card, 44), (PX, PY))
    ImageDraw.Draw(bg).rounded_rectangle((PX, PY, PX + PW, PY + PH), 44, outline=WHITE, width=6)
    out = bg.convert("RGB")
    out.info["head"] = [round(v) for v in head] if head else None
    return out


SHEET_H = 640
TILE = 300


def check_sheet(cover, slot_pics, out):
    """ONE vision call checks the whole cover (2026-11-19..22: the per-slot pre-checks + cover reads were 47 vision
    calls / ~99 min over 11 covers). Picture 1 = the cover, 2.. = each detail slot as pasted, no captions (vision
    quotes captions back instead of reading the picture). -> (path, question)"""
    tiles = [cover.resize((round(cover.width * SHEET_H / cover.height), SHEET_H))]
    for im in slot_pics:
        t = Image.new("RGB", (TILE, SHEET_H), (128, 128, 128))
        pic = contain(im.convert("RGBA"), TILE - 20, SHEET_H - 20)
        t.paste(pic, ((TILE - pic.width) // 2, (SHEET_H - pic.height) // 2), pic)
        tiles.append(t)
    gap = 16
    sheet = Image.new("RGB", (sum(t.width for t in tiles) + gap * (len(tiles) - 1), SHEET_H), (255, 255, 255))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width + gap
    sheet.save(out, quality=88)
    n = len(slot_pics)
    if not n:          # price / QR / tofu are cover_check.py's (pixels, no vision); a hero-only cover needs no read
        return out, None
    which = "Picture 2 is its detail picture" if n == 1 else f"Pictures 2-{n + 1} are its {n} detail pictures, left to right"
    q = (f"Picture 1 (left, tall) is a shop posting cover. {which}. For EACH detail picture, name the main object "
         "it shows in 3-6 words, from what you see — do not guess what it is meant to show; say 'unclear' when it is "
         "a blur, a background or a cut-off part — and say whether a store logo or watermark is inside it.")
    return out, q


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not a.out.lower().endswith((".jpg", ".jpeg")):
        print("make_poster_cover: --out must be a .jpg (the mark deliver checks is a JPEG comment)", file=sys.stderr)
        return 1
    try:
        with open(a.spec, encoding="utf-8") as f:
            spec = json.load(f)
        pics = []
        img = build(spec, os.path.dirname(os.path.abspath(a.spec)), pics)
    except (Bad, OSError, ValueError, KeyError, TypeError) as e:
        print(f"make_poster_cover: {e}", file=sys.stderr)
        return 1
    here = os.path.dirname(os.path.abspath(a.spec))
    hero = hero_source(os.path.join(here, spec["hero"]))
    img.save(a.out, quality=92, comment=f"{MARK}{os.path.abspath(a.spec)}|hero={hero}".encode())
    sheet, q = check_sheet(img, pics, os.path.splitext(a.out)[0] + "_sheet.jpg")
    labels = [c.get("label") for c in spec.get("circles") or []]
    print(json.dumps({"ok": True, "out": os.path.abspath(a.out), "size": list(img.size), "head": img.info.get("head"),
                      "check_sheet": os.path.abspath(sheet), "ask_vision": q, "slot_labels": labels,
                      "next": "cover_check.py " + os.path.basename(a.spec) + " (price/QR/tofu, no vision); then " + (
                          "ONE vision_analyze of check_sheet with ask_vision; every slot answer must name its label's "
                          "thing (slot_labels, same order). A miss = fix that slot, rebuild, ONE re-check" if q else
                          "no vision call (hero-only cover)")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
