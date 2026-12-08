#!/usr/bin/env python3
"""Keep a caption pill off the presenter's face.

The pill band is fixed (y 196-252, centred). In a close-up the face fills that band and the pill lands on her
forehead or nose (venita-sunscreen shot 2, 2026-11-16: `GEL TEXTURE` across the eyes for 2.5 s). This module
measures how much of the pill's rectangle is skin over the scene and moves the pill, inside its own scene, to
the nearest window where it is not. No window = the pill is dropped and the report says so; it is never left
on the face and never moved to another scene.

Measured on the real scenes: hair and wall under the pill read 0.15-0.57 skin, a close-up face 0.69-0.93.

Skin share alone misses a medium / full-body shot (yuedpao-rushbag 2026-11-25: her ~140 px face plus orange hair
under a 230 px pill read 0.44-0.65, so `No Bounce` and `Link below!` sat on her forehead and eyes). So the pill
also slides SIDEWAYS: the head box (Haar face, padded for hair) is measured over the pill's window, and a pill
that would touch it moves left or right of the head inside the same band (y 196-252, so every reader of the
pill band stays right), shrinking from 40 to 30 pt to fit. The band's sides are free on every app (the right
rails start at y 560, the top bars end at y 192); X_MIN/X_MAX keep Meta's 6 % side margin. No room beside the
head = the old path: move in time inside the scene, or drop (the CTA goes to autogfx as a headline instead).

  pillclear.py scene.mp4 [--text "GEL TEXTURE"]      # prints the skin share every 0.25 s (debug)
  pillclear.py faces scene.mp4 [--ss S] [--dur D] [--all]   # head boxes every 0.25 s as JSON (needs cv2);
                                                            # --all = every face per sample (mother + child)
"""
import json
import os
import subprocess
import sys

W, H = 720, 1280
PILL_Y, PILL_H = 196, 56
STEP = 0.25
ON_FACE = 0.62          # mean skin share of the pill rect over its window
ON_FACE_PEAK = 0.75     # or any single sample above this
MIN_DUR = 1.5
GAP = 0.2               # kept between two pills
X_MIN, X_MAX = 60, 660  # pill box inside these columns when it slides beside the head
FONTS = (40, 38, 36, 34, 32, 30)    # biggest that fits beside the head (yuedpao: `No Bounce` 32, `Link below!` 30;
                                    # the CTA otherwise becomes a headline on her torso)
HAIR_X, HAIR_TOP = 0.2, 0.5     # head = Haar face box widened by 0.2 w a side and raised by 0.5 h (yuedpao: hair
SLOT_GAP = 10                   # top 57 px over a 140 px box, hair 21-29 px beside it in the pill rows)
FACE_MIN = 60           # Haar minSize: a full-body face is 103-145 px (yuedpao); smaller hits were hands / shirt
SKIN_MIN = 0.35         # facecheck.py: middle 60 % of a real face box is 0.82-0.98 skin, knit / phone 0.00-0.08
VERIFY_SKIN = 0.6       # a box with an eye (haarcascade_eye) in its top 60 % AND this much skin = a verified face.
# apothecary-sw2 / yuedpao-sweatpant 2026-12-02 (every 0.25 s): her face 0.71-0.92 skin with 1-4 eyes; a cream
# cable-knit sweater (0.68-0.99), her hand / beige trousers (0.91-1.00) never showed an eye; folded trousers held
# beside her (0.36-0.48) sometimes did. Skin alone let the sweater out-vote her face for a whole sub.


def pill_width(text):
    """Fredoka 40 runs ~24 px a glyph; the box adds 14 px each side."""
    return int(min(560, max(120, 24 * len(text) + 28)))


def on_face(series, t0, t1, step=STEP):
    """series = skin share sampled every `step` s from the scene's first kept frame."""
    i0, i1 = int(t0 / step + 0.999), int(t1 / step)
    s = series[i0:i1 + 1]
    if not len(s):
        return False
    return sum(s) / len(s) > ON_FACE or max(s) > ON_FACE_PEAK


def place(series, t0, t1, lo, hi, taken=(), step=STEP):
    """Where a pill planned for scene-local [t0, t1] may show: the same window when it is clear of the face,
    else the nearest clear window inside [lo, hi] that misses every `taken` span (first at full length, then
    shorter down to MIN_DUR). Returns (t0, t1) or None when the scene has no such window."""
    got = relocate(lambda a, b: None if on_face(series, a, b, step) else True, t0, t1, lo, hi, taken, step)
    return got and got[:2]


def relocate(fit, t0, t1, lo, hi, taken=(), step=STEP):
    """place() for any test: `fit(a, b)` -> a slot (truthy) or None. Returns (t0, t1, slot) or None."""
    def free(a, b):
        return all(b + GAP <= x0 or a >= x1 + GAP for x0, x1 in taken)

    got = fit(t0, t1)
    if got is not None:
        return (t0, t1, got)
    dur = t1 - t0
    while dur >= MIN_DUR - 1e-6:
        best, a = None, lo
        while a + dur <= hi + 1e-6:
            if free(a, a + dur) and (best is None or abs(a - t0) < abs(best[0] - t0)):
                got = fit(a, a + dur)
                if got is not None:
                    best = (a, got)
            a = round(a + step, 3)
        if best is not None:
            return (round(best[0], 2), round(best[0] + dur, 2), best[1])
        dur = round(dur - 0.5, 3)
    return None


def head_box(boxes):
    """Face boxes [x0, y0, x1, y1] sampled over one window (None = no face in that sample) -> her head with
    hair as one rect, or None when no sample found a face. One stray box (shirt, hand) is dropped by the median.
    When any sample is a verified face (5th value, pick_face) only those count: apothecary-sw2 2026-12-02 had her
    face in 4 samples and her sweater in 5 of the first sub's window, the median took the sweater for her head and
    subclear moved the sub up onto her real face."""
    fl = [b for b in boxes if b]
    if not fl:
        return None
    fl = [b[:4] for b in ([b for b in fl if len(b) > 4 and b[4]] or fl)]
    med = [sorted(c)[len(c) // 2] for c in zip(*fl)]
    ok = [b for b in fl if all(abs(v - m) < 80 for v, m in zip(b, med))] or fl
    w, h = med[2] - med[0], med[3] - med[1]
    return [int(min(b[0] for b in ok) - HAIR_X * w), int(min(b[1] for b in ok) - HAIR_TOP * h),
            int(max(b[2] for b in ok) + HAIR_X * w), int(max(b[3] for b in ok))]


CUT_PX = 120            # a head centre that jumps this far between samples = a cut (wide -> close-up)
CUT_ABOVE = 0.45        # skin share above the pill band with no face found = a face cut by the frame top
# yuedpao-sleep-3 2026-12-07: `Sleep Mode` window 1.10-3.96 spans Flow's cut wide -> close-up at 2.0 s; the verified
# samples split 3 wide (x0 390-402) / 3 close-up (x0 67-70), head_box's median landed on the wide shot and the pill
# slid "beside her head" onto the close-up face. One box cannot summarise a window that spans a cut.
# clip-coppexton-disc 2026-12-07: `Clean Cut` moved in time into a lean-in shot whose head is cut by the frame top
# (Haar: no face, 3.6-5.2 s) and sat on his chin. Skin above the band there read 0.64-0.77; every other shot of 9
# presenter clips without a found face read 0.00-0.12 (a warm bedroom wall reads 1.00, but there Haar finds her).


def head_boxes(boxes):
    """Samples of one window -> one head rect per run of consistent samples (a cut starts a new run). A run of one
    unverified sample is a stray (shirt, hand) unless it is all there is."""
    runs, cur, last = [], [], None
    for b in boxes:
        if not b:
            continue
        if last is not None:
            w0, w1 = last[2] - last[0], b[2] - b[0]
            if (abs((last[0] + last[2]) - (b[0] + b[2])) / 2 > CUT_PX
                    or abs((last[1] + last[3]) - (b[1] + b[3])) / 2 > CUT_PX
                    or max(w0, w1) > 1.6 * max(1, min(w0, w1))):
                runs.append(cur)
                cur = []
        cur.append(b)
        last = b
    if cur:
        runs.append(cur)
    keep = [r for r in runs if len(r) >= 2 or (len(r[0]) > 4 and r[0][4])] or runs
    return [head_box(r) for r in keep]


def slot_all(heads, width):
    """slot() against every head of the window: centred when it misses all, else the widest free stretch of the
    band beside them at the biggest font that fits, else None."""
    heads = [h for h in heads if h]
    w = width(40)
    if not any(_hits(h, (W - w) // 2 - SLOT_GAP, (W + w) // 2 + SLOT_GAP) for h in heads):
        return (None, 40)
    blocks = sorted((h[0] - SLOT_GAP, h[2] + SLOT_GAP) for h in heads if h[1] < PILL_Y + PILL_H and h[3] > PILL_Y)
    free, x = [], X_MIN
    for b0, b1 in blocks:
        if b0 > x:
            free.append((x, min(b0, X_MAX)))
        x = max(x, b1)
    if x < X_MAX:
        free.append((x, X_MAX))
    for f in FONTS:
        w = width(f)
        rooms = [r for r in free if r[1] - r[0] >= w]
        if rooms:
            lo, hi = max(rooms, key=lambda r: r[1] - r[0])
            return ((lo + hi - w) // 2, f)
    return None


def cut_face(above, boxes, a, b, step=STEP):
    """True when [a, b] finds no face while the scene has one elsewhere, and the centre column above the pill band
    is mostly skin: a face cut by the frame top (lean-in) that Haar cannot see."""
    if not any(boxes):
        return False
    win = window(boxes, a, b, step)
    if any(win):
        return False
    s = window(above, a, b, step)
    return bool(s) and sum(s) / len(s) >= CUT_ABOVE


def _hits(head, x0, x1):
    return head[1] < PILL_Y + PILL_H and head[3] > PILL_Y and head[0] < x1 and head[2] > x0


def slot(head, width):
    """-> (x of the pill box's left edge, font) or None. `width(font)` = the box width in px. Centred at 40 pt
    when that misses the head (x None = keep ffmpeg's own centring), else beside the head on the side with more
    room at the biggest font that fits."""
    w = width(40)
    if head is None or not _hits(head, (W - w) // 2 - SLOT_GAP, (W + w) // 2 + SLOT_GAP):
        return (None, 40)
    for f in FONTS:
        w = width(f)
        rooms = [(lo, hi) for lo, hi in ((X_MIN, head[0] - SLOT_GAP), (head[2] + SLOT_GAP, X_MAX)) if hi - lo >= w]
        if rooms:
            lo, hi = max(rooms, key=lambda r: r[1] - r[0])
            return ((lo + hi - w) // 2, f)
    return None


def width_fn(font_path):
    """Pill box width per font size: Fredoka advance + boxborderw 14 a side + borderw 3 a side."""
    try:
        from PIL import ImageFont
        fonts = {}

        def width(text, size):
            if size not in fonts:
                fonts[size] = ImageFont.truetype(font_path, size)
            return int(round(fonts[size].getlength(text))) + 34
        width("x", 40)
        return width
    except Exception:
        return lambda text, size: int(pill_width(text) * size / 40)


def _skin(r, g, b):
    cr = 128 + 0.5 * r - 0.4187 * g - 0.0813 * b
    cb = 128 - 0.1687 * r - 0.3313 * g + 0.5 * b
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return (cr > 135) & (cr < 175) & (cb > 85) & (cb < 128) & (y > 90)


def pick_face(cands):
    """cands = [(x, y, w, h, skin, eyes)] Haar hits of one frame -> [x0, y0, x1, y1, verified] or None.
    Skin under SKIN_MIN is never a face; a verified face (an eye + VERIFY_SKIN) beats any bigger unverified hit."""
    ok = [c for c in cands if c[4] >= SKIN_MIN]
    if not ok:
        return None
    x, y, w, h, sk, e = max(ok, key=lambda c: (c[5] >= 1 and c[4] >= VERIFY_SKIN, c[2] * c[3]))
    return [int(x), int(y), int(x + w), int(y + h), int(e >= 1 and sk >= VERIFY_SKIN)]


def _same_face(a, b, frac=0.3):
    """Two boxes overlap by >= frac of the smaller one (the same face found twice)."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix >= frac * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))


def pick_faces(cands):
    """Every face of one frame for a two-person cast (mother + child, references/kids-mode.md): pick_face()'s face
    first, then each other VERIFIED box (an eye + VERIFY_SKIN; hands and knits never show an eye) that is not the
    same face. [] = no face. A solo presenter keeps pick_face(): one face, no new false positives."""
    first = pick_face(cands)
    if not first:
        return []
    out = [first]
    for x, y, w, h, sk, e in sorted(cands, key=lambda c: -c[2] * c[3]):
        b = [int(x), int(y), int(x + w), int(y + h), 1]
        if e >= 1 and sk >= VERIFY_SKIN and not any(_same_face(b, o) for o in out):
            out.append(b)
    return out


def primary(sets):
    """pick_faces() samples -> the pick_face() series every single-face reader takes (None = no face)."""
    return [s[0] if s else None for s in sets] if sets is not None else None


def heads_all(sets):
    """Samples of one window, each a pick_faces() list -> one head rect per face: the first face of each sample
    through head_boxes() as before, every other face clustered by position (centre within CUT_PX, size within
    1.6x) and kept when seen in >= 2 samples (a child who holds still for 0.5 s)."""
    heads = head_boxes(primary(sets))
    clusters = []
    for s in sets:
        for b in (s or [])[1:]:
            for c in clusters:
                a = c[-1]
                w0, w1 = a[2] - a[0], b[2] - b[0]
                if (abs((a[0] + a[2]) - (b[0] + b[2])) / 2 <= CUT_PX and abs((a[1] + a[3]) - (b[1] + b[3])) / 2 <= CUT_PX
                        and max(w0, w1) <= 1.6 * max(1, min(w0, w1))):
                    c.append(b)
                    break
            else:
                clusters.append([b])
    return heads + [head_box(c) for c in clusters if len(c) >= 2]


def face_boxes(video, ss=0.0, dur=None, step=STEP, all_faces=False):
    """One face per sample every `step` s from `ss` (pick_face): [[x0, y0, x1, y1, verified] | None].
    `all_faces` = a list per sample instead (pick_faces; a mother + child cast).
    Needs cv2 (opencv-python-headless<5 ships the cascades); post_presenter calls measure_faces()."""
    import cv2
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", video]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vf", f"fps={1 / step},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    eye = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
    out = []
    for i in range(len(raw) // (W * H * 3)):
        img = np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3)
        g = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        cands = []
        for x, y, w, h in casc.detectMultiScale(g, 1.1, 5, minSize=(FACE_MIN, FACE_MIN)):
            a = img[y + h // 5:y + h - h // 5, x + w // 5:x + w - w // 5].astype(np.float32)
            sk = float(_skin(a[..., 2], a[..., 1], a[..., 0]).mean()) if a.size else 0.0
            e = 0
            if sk >= SKIN_MIN:
                m = max(8, w // 10)
                e = len(eye.detectMultiScale(g[y:y + h * 6 // 10, x:x + w], 1.1, 3, minSize=(m, m),
                                             maxSize=(w // 2, w // 2)))
            cands.append((x, y, w, h, sk, e))
        out.append(pick_faces(cands) if all_faces else pick_face(cands))
    return out


def measure_faces(video, ss=0.0, dur=None, step=STEP, all_faces=False):
    """face_boxes() in a uv subprocess (post_presenter's own env has no cv2). None = not measured."""
    cmd = ["uv", "run", "-q", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
           os.path.abspath(__file__), "faces", video, "--ss", str(ss), "--step", str(step)]
    if all_faces:
        cmd.append("--all")
    if dur:
        cmd += ["--dur", str(dur)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=True)
        return json.loads(r.stdout)
    except Exception:
        return None


def window(samples, a, b, step=STEP):
    """The samples of scene-local [a, b] (same indexing as on_face)."""
    return samples[int(a / step + 0.999):int(b / step) + 1]


def skin_series(video, text, ss=0.0, dur=None, step=STEP):
    """Skin share of the pill's rectangle, one value every `step` s of `video` from `ss`."""
    import numpy as np
    w = pill_width(text)
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", video]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vf", f"fps={1 / step},scale={W}:{H},crop={w}:{PILL_H}:{(W - w) // 2}:{PILL_Y}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * PILL_H * 3)
    if not n:
        return []
    a = np.frombuffer(raw[:n * w * PILL_H * 3], np.uint8).reshape(n, PILL_H, w, 3).astype(np.float32)
    skin = _skin(a[..., 0], a[..., 1], a[..., 2])
    return [round(float(v), 3) for v in skin.reshape(n, -1).mean(axis=1)]


def skin_above(video, ss=0.0, dur=None, step=STEP):
    """Skin share of the centre column above the pill band (x 240-480, y 40-190), one value every `step` s."""
    import numpy as np
    x0, w, y0, h = 240, 240, 40, 150
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-i", video]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vf", f"fps={1 / step},scale={W}:{H},crop={w}:{h}:{x0}:{y0}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    if not n:
        return []
    arr = np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3).astype(np.float32)
    return [round(float(v), 3) for v in _skin(arr[..., 0], arr[..., 1], arr[..., 2]).reshape(n, -1).mean(axis=1)]


def overlay_hits(boxes, items, step=STEP, min_share=0.15):
    """items = [(name, t0, t1, (x0, y0, x1, y1))] in clip seconds, boxes = face_boxes of the same clip from 0 ->
    [(name, t, face box)] for each item whose rect covers >= min_share of a face in >= 2 samples (1 when the item
    spans fewer than 3). The graphics layer runs it on post's out.mp4 (pills and subs drawn, headlines not yet).
    A sample may be a pick_faces() list (mother + child): an item on ANY of its faces counts."""
    out = []
    for name, t0, t1, r in items:
        idx = range(int(t0 / step + 0.999), min(len(boxes), int(t1 / step) + 1))
        hit = []
        for i in idx:
            fs = boxes[i] or []
            for f in (fs if fs and isinstance(fs[0], list) else [fs] if fs else []):
                ix = max(0, min(r[2], f[2]) - max(r[0], f[0])) * max(0, min(r[3], f[3]) - max(r[1], f[1]))
                if ix >= min_share * (f[2] - f[0]) * (f[3] - f[1]):
                    hit.append((round(i * step, 2), f[:4]))
                    break
        if len(hit) >= (2 if len(idx) >= 3 else 1):
            out.append((name, hit[0][0], hit[0][1]))
    return out


def _arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


if __name__ == "__main__":
    if sys.argv[1] == "faces":
        d = _arg("--dur")
        print(json.dumps(face_boxes(sys.argv[2], float(_arg("--ss", 0)), float(d) if d else None,
                                    float(_arg("--step", STEP)), all_faces="--all" in sys.argv)))
    else:
        print(" ".join(f"{int(v * 100)}" for v in skin_series(sys.argv[1], _arg("--text", "GEL TEXTURE"))))
