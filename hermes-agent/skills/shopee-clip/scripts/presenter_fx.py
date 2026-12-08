#!/usr/bin/env python3
"""Presenter pre-pass (Fix 2026-11-07): punch-in zooms + product insert cutaways on ONE raw
Flow scene, BEFORE post_presenter.py. Video only - the scene's audio is copied untouched, so
post_presenter's ASR/sub timing and the duration stay exactly the same (0 credits).

Usage:
  python3 presenter_fx.py scene_raw.mp4 fx.json scene_fx.mp4

fx.json (scene-LOCAL seconds of the RAW file):
{
  "punch":   [{"start": 2.4, "end": 5.0, "zoom": 1.12, "cx": 360, "cy": 520, "ease": 0.12}],
  "inserts": [{"image": "product_clean.jpg", "start": 5.2, "dur": 0.7, "bg": "pink"}],
  "hook_card": {"image": "product_clean.jpg", "dur": 0.9, "bg": "yellow"}   # covers 0..dur
}
DEFAULT since Fix's pick (2026-11-07): add "mode": "overlay", "x", "y" (centre), "h" (px) to any
insert / hook_card -> the product is CUT OUT (background removed) and placed beside the presenter
instead of a full-screen card, so she is never hidden. Read the empty backdrop rect off real frames
with vision first (typically right side x 520-720, y 260-555). Optional "cut": "flood" (default,
product on a white background) | "rect" (a game case / box cover crop: keep the whole crop).
* punch: zoom snaps in over `ease` s (default 0.12 = reads as a jump-cut on the beat) and snaps
  back at `end`; (cx,cy) is the point to keep centred (presenter face / product in hand).
  Keep zoom <= 1.15 - Flow's 720p gets soft above that.
* inserts / hook_card: full-screen product card (pastel bg + white rounded card + sparkles) with
  a slow 1.00->1.05 push-in. The VO keeps running underneath; use them on a word that names the
  product, or to hide a seam / a looped phrase. hook_card = the cold open (the product in the
  first second, before the presenter's face).
Then feed scene_fx.mp4 to post_presenter.py as that scene's `video`.
Before rendering, each punch gets one measured `PUNCH OK|INFO|CUT:` line (faces on the raw scene vs the zoomed
view). That line IS the head verdict: CUT exits 3 (move it, or PUNCH_OK=1); OK / INFO need no further probe.
"""
import json, math, os, subprocess, sys, tempfile

W, H, FPS = 720, 1280, 24
BG = {"pink": (255, 214, 226), "yellow": (255, 240, 196), "mint": (210, 244, 226),
      "lavender": (232, 222, 255), "peach": (255, 224, 206), "sky": (210, 232, 255)}


def card_full(src, out, bg="pink"):
    from PIL import Image, ImageDraw, ImageFilter
    c0 = BG.get(bg, BG["pink"])
    c1 = tuple(min(255, v + 22) for v in c0)
    canvas = Image.new("RGB", (W, H), c0)
    d = ImageDraw.Draw(canvas)
    for y in range(H):  # vertical gradient
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - k) + c0[i] * k) for i in range(3)))
    # soft dots pattern
    for i in range(0, W, 90):
        for j in range(0, H, 90):
            d.ellipse((i + (j // 90 % 2) * 45, j, i + (j // 90 % 2) * 45 + 10, j + 10),
                      fill=tuple(min(255, v + 30) for v in c0))
    im = Image.open(src).convert("RGB")
    maxw, maxh = 500, 400
    s = min(maxw / im.width, maxh / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    cw, ch = im.width + 36, im.height + 36
    x0, y0 = (W - cw) // 2, 262 + (436 - ch) // 2      # y 262-698: below the pill band, ABOVE the subtitle band (subs must not cover the product)
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 12, x0 + cw, y0 + ch + 12), 40, fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    canvas.paste((120, 60, 90), (0, 0), sh)
    m = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, cw, ch), 40, fill=255)
    canvas.paste((255, 255, 255), (x0, y0), m)
    pm = Image.new("L", im.size, 0)
    ImageDraw.Draw(pm).rounded_rectangle((0, 0, im.width, im.height), 28, fill=255)
    canvas.paste(im, (x0 + 18, y0 + 18), pm)

    def sparkle(cx, cy, r, col=(255, 209, 102)):
        pts = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * 0.28
            a = math.pi * k / 4 - math.pi / 2
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        d.polygon(pts, fill=col, outline=(90, 42, 74))
    d = ImageDraw.Draw(canvas)
    sparkle(x0 + cw - 10, y0 + 6, 34)
    sparkle(x0 + 8, y0 + ch - 20, 24, (255, 143, 177))
    sparkle(x0 + cw + 10, y0 + ch // 2, 16, (255, 255, 255))
    canvas.save(out, quality=95)


CUTS = ("flood", "rect")
ISLAND_MAX = 0.1      # a flood-cut part under this share of the biggest part, outside its box = a shop mark


def border_bg(im, light=200, share=0.8, thresh=38):
    """The colour the flood starts from: the photo's own border colour when that border is one plain light colour
    (a grey studio sweep), else white. blueelephant-andy-2 2026-12-02: the frames sat on (232, 232, 232); PIL's
    flood threshold is the SUM of the channel differences (3 x 23 = 69 > 38), so a white seed removed nothing and
    the sticker shipped as a grey card with faint frames on it."""
    w, h = im.size
    px = im.load()
    edge = [px[x, y] for x in range(w) for y in (0, h - 1)] + [px[x, y] for y in range(h) for x in (0, w - 1)]
    med = tuple(sorted(c[i] for c in edge)[len(edge) // 2] for i in range(3))
    near = sum(1 for c in edge if sum(abs(a - b) for a, b in zip(c, med)) <= thresh)
    return med if min(med) >= light and near >= share * len(edge) else (255, 255, 255)


def drop_islands(alpha):
    """L mask (0/255) -> the same mask without small parts that sit outside the product's own box.

    yuedpao polo / shorts + moleculogy 2026-12-01/02: the flood cut removes only the white that touches the photo
    border, so the shop's corner badge ("YUEDPAO", "OFFICIAL STORE") stayed as a floating island beside the
    sticker (0.5-3 % of the product's area). Parts of the product itself are kept: anything inside the biggest
    part's box, or at least ISLAND_MAX of its area (a second item, a cap beside the tube)."""
    w, h = alpha.size
    px = alpha.load()
    seen = bytearray(w * h)
    parts = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0 * w + x0] or not px[x0, y0]:
                continue
            seen[y0 * w + x0] = 1
            stack, pts = [(x0, y0)], []
            while stack:
                x, y = stack.pop()
                pts.append((x, y))
                for nx in (x - 1, x, x + 1):
                    for ny in (y - 1, y, y + 1):
                        if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny]:
                            seen[ny * w + nx] = 1
                            stack.append((nx, ny))
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            parts.append((len(pts), (min(xs), min(ys), max(xs), max(ys)), pts))
    if len(parts) < 2:
        return alpha
    big = max(parts, key=lambda q: q[0])
    bx0, by0, bx1, by1 = big[1]
    out = alpha.copy()
    po = out.load()
    for n, (x0, y0, x1, y1), pts in parts:
        inside = x0 >= bx0 and y0 >= by0 and x1 <= bx1 and y1 <= by1
        if n < ISLAND_MAX * big[0] and not inside:
            for x, y in pts:
                po[x, y] = 0
    return out


def cut_layers(src, h, cut="flood"):
    """-> (RGB image, L alpha) of the product alone, `h` px tall.
    The cut runs at up to 2x the target size, then the result is cropped to the product's own box and scaled to
    `h` — so `h` is the PRODUCT's height, not the photo's. moleculogy-oil 2026-12-02: a thin bottle in the middle
    of a 950x950 packshot was drawn at h 140 with the white margin (now transparent) still in the frame, so the
    bottle showed ~60 % of that. cut="rect" without its own alpha keeps the whole crop (it IS the product)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    if cut not in CUTS:
        raise ValueError(f"cut must be one of {CUTS}, got {cut!r}")
    rgba = Image.open(src).convert("RGBA")
    own_alpha = rgba.getchannel("A").getextrema()[0] < 250
    wh = max(h, min(rgba.height, 2 * h))
    size = (max(1, round(rgba.width * wh / rgba.height)), wh)
    if own_alpha:   # premultiplied resize: transparent pixels are often black underneath and would bleed into the edge
        rgba = rgba.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    else:
        rgba = rgba.resize(size, Image.LANCZOS)
    im = rgba.convert("RGB")
    if own_alpha:
        alpha = rgba.getchannel("A")
    elif cut == "rect":
        alpha = Image.new("L", im.size, 0)
        r = max(2, round(min(im.size) * 0.03))           # the plastic case corners are slightly rounded
        ImageDraw.Draw(alpha).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    else:
        # flood-fill near-white from the border on a padded copy
        pad = 4
        big = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), border_bg(im))
        big.paste(im, (pad, pad))
        ImageDraw.floodfill(big, (0, 0), (255, 0, 255), thresh=38)
        mag = Image.new("RGB", big.size, (255, 0, 255))
        diff = ImageChops.difference(big, mag).convert("L")
        alpha = diff.point(lambda v: 255 if v > 8 else 0).crop((pad, pad, pad + im.width, pad + im.height))
        alpha = drop_islands(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    if own_alpha or cut != "rect":
        box = alpha.point(lambda v: 255 if v > 64 else 0).getbbox()
        if box:
            im, alpha = im.crop(box), alpha.crop(box)
    if im.height != h:
        fs = (max(1, round(im.width * h / im.height)), h)
        im, alpha = im.resize(fs, Image.LANCZOS), alpha.resize(fs, Image.LANCZOS)
    return im, alpha


def cut_aspect(src, cut="flood"):
    """w / h of the product as cutout_png draws it — what a layout must reserve (autogfx), not the photo's aspect."""
    im, _ = cut_layers(src, 160, cut)
    return im.width / im.height


def cutout_png(src, out, h=260, outline=7, cut="flood"):
    """Product photo / game case -> RGBA sticker with a white sticker outline and a soft drop shadow, the product
    `h` px tall (cut_layers). Returns (w, h) of the PNG.
      cut="flood": a product photo on a plain light background - the white around it is removed by an
                   edge flood-fill (so cream/white parts INSIDE the product survive).
      cut="rect":  a tight crop of a rectangular object (game case / box cover) - the whole crop is kept.
                   A flood-fill eats any white band that touches the crop edge: the PS5 header, the
                   regulation strip, a white sky (sth-ps5 lost 9 % of its case, forza-h6-ps5 35 %).
    A source that already carries transparency (a PNG cut-out) keeps its own alpha in either mode."""
    from PIL import Image, ImageFilter
    im, alpha = cut_layers(src, h, cut)
    M = outline + 14
    W2, H2 = im.width + 2 * M, im.height + 2 * M
    a_big = Image.new("L", (W2, H2), 0); a_big.paste(alpha, (M, M))
    ring = a_big.filter(ImageFilter.MaxFilter(2 * outline + 1)).filter(ImageFilter.GaussianBlur(1))
    shadow = ring.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.45))
    canvas = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    canvas.paste((90, 42, 74, 255), (0, 6), shadow)          # brown soft shadow, offset down
    canvas.paste((255, 255, 255, 255), (0, 0), ring)          # white sticker border
    prod = Image.new("RGBA", (W2, H2), (0, 0, 0, 0)); prod.paste(im, (M, M))
    canvas.paste(prod, (0, 0), a_big)
    canvas.save(out)
    return canvas.size


def zoom_expr(punch):
    if not punch:
        return "1"
    terms = []
    for p in punch:
        s, e, z, ea = float(p["start"]), float(p["end"]), float(p.get("zoom", 1.12)), float(p.get("ease", 0.12))
        if z > 1.2:
            sys.exit(f"FX ERROR: zoom {z} > 1.2 (720p source goes soft)")
        terms.append(f"{z-1:.4f}*clip((t-{s})/{ea},0,1)*lt(t,{e})")
    return "1+" + "+".join(terms)


# hyundai-keem-pump 2026-12-08: the clip was ready 54 min into post, then IU spent 107 min of hand-written pixel
# probes on "does the punch cut his head?" - the window was Flow's hands-only close-up (no head by design) followed
# by a wide shot with his full head. The punch's head verdict is measured here, before the render, in one line.
HEAD_SLACK = 6          # px of hair the zoom may trim before it counts as cutting the head


def punch_view(p):
    """Raw-frame rect (x0, y0, x1, y1) a punch shows at full zoom (same crop as the ffmpeg filter)."""
    z = float(p.get("zoom", 1.12))
    cx, cy = int(p.get("cx", 360)), int(p.get("cy", 640))
    x0 = min(max(cx * z - W / 2, 0), W * (z - 1))
    y0 = min(max(cy * z - H / 2, 0), H * (z - 1))
    return (x0 / z, y0 / z, (x0 + W) / z, (y0 + H) / z)


def punch_verdicts(punch, boxes, step=0.25, ss=0.0):
    """punch = fx["punch"], boxes = pillclear face boxes of the RAW scene every `step` s from `ss` ->
    [(verdict, line)]: verdict "ok" / "info" (nothing to fix) or "cut" (the zoom trims a head the raw shot shows)."""
    out = []
    for p in punch:
        s, e = float(p["start"]), float(p["end"])
        tag = f"punch {s:.2f}-{e:.2f}s"
        idx = [i for i in range(len(boxes)) if s <= ss + i * step <= e]
        win = [(round(ss + i * step, 2), boxes[i]) for i in idx]
        faces = [(t, b) for t, b in win if b]
        if not win:
            out.append(("info", f"{tag}: faces not sampled in the window - check the frame sheet, no probes"))
            continue
        if not faces:
            out.append(("ok", f"{tag}: no face in the window (a hands / product insert) - nothing to check"))
            continue
        vx0, vy0, vx1, vy1 = punch_view(p)
        cuts, flow_cut = [], []
        for t, b in faces:
            h = b[3] - b[1]
            top = b[1] - 0.5 * h                       # hair above the Haar box (pillclear HAIR_TOP)
            if top < 0:
                flow_cut.append(t)                     # Flow framed the head cut already: not the zoom's doing
            elif top < vy0 - HEAD_SLACK or b[0] < vx0 - HEAD_SLACK or b[2] > vx1 + HEAD_SLACK:
                cuts.append((t, int(max(vy0 - top, vx0 - b[0], b[2] - vx1))))
        none = len(win) - len(faces)
        mix = f" (no face in {none}/{len(win)} samples: a cut inside the window)" if none else ""
        if cuts:
            t, px = cuts[0]
            out.append(("cut", f"{tag}: the zoom trims the head by ~{px} px at {t:.2f}s{mix} - lower cy / zoom "
                               f"or move the punch (PUNCH_OK=1 = keep it as is)"))
        elif flow_cut:
            out.append(("info", f"{tag}: head cut by Flow's own frame top at {flow_cut[0]:.2f}s (raw shot), not by "
                                f"the zoom{mix} - nothing to fix here"))
        else:
            out.append(("ok", f"{tag}: head fully in frame in {len(faces)}/{len(win)} samples{mix}"))
    return out


def punch_check(src, punch):
    """Measure faces on the raw scene and print one PUNCH line per punch. Exit 3 on a zoom that cuts a head."""
    if not punch or os.environ.get("NO_PUNCH_CHECK"):
        return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import pillclear
        ss = max(0.0, min(float(p["start"]) for p in punch) - 0.25)
        boxes = pillclear.measure_faces(src, ss, max(float(p["end"]) for p in punch) - ss + 0.25)
    except Exception as e:
        boxes = None
        print(f"PUNCH check not run ({e}) - the frame sheet is the only head check; no hand probes")
    if boxes is None:
        print("PUNCH check not run (uv/cv2) - the frame sheet is the only head check; no hand probes")
        return
    bad = False
    for v, line in punch_verdicts(punch, boxes, ss=ss):
        print(f"PUNCH {v.upper()}: {line}")
        bad |= v == "cut"
    if bad and not os.environ.get("PUNCH_OK"):
        sys.exit(3)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, fxp, out = sys.argv[1:]
    fx = json.load(open(fxp, encoding="utf-8"))
    pdir = os.path.dirname(os.path.abspath(fxp))
    P = lambda p: p if os.path.isabs(p) else os.path.join(pdir, p)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True, check=True).stdout.strip())
    wd = tempfile.mkdtemp(prefix="pfx_", dir=os.environ.get("TMPDIR", "/opt/data/cache/scratch"))
    punch = fx.get("punch", [])
    punch_check(src, punch)
    # per-window centre: piecewise cx/cy (default 360/640)
    cx = "+".join(f"({int(p.get('cx', 360))}-360)*between(t,{p['start']},{p['end']})" for p in punch) or "0"
    cy = "+".join(f"({int(p.get('cy', 640))}-640)*between(t,{p['start']},{p['end']})" for p in punch) or "0"
    Z = zoom_expr(punch)
    # scale up by Z then crop back to 720x1280 around (360+cx', 640+cy') scaled
    fv = [f"[0:v]fps={FPS},scale=w='trunc({W}*({Z})/2)*2':h='trunc({H}*({Z})/2)*2':eval=frame,"
          f"crop={W}:{H}:x='clip((360+({cx}))*iw/{W}-360,0,iw-{W})':y='clip((640+({cy}))*ih/{H}-640,0,ih-{H})',"
          f"setsar=1,format=yuv420p[b0]"]
    ins = ["-i", src]
    cards = list(fx.get("inserts", []))
    if fx.get("hook_card"):
        hc = dict(fx["hook_card"]); hc["start"] = 0.0
        cards.insert(0, hc)
    vl = "b0"
    for i, c in enumerate(cards):
        if c.get("mode") == "overlay":   # product cutout sticker beside the presenter (Fix's pick 2026-11-07)
            png = os.path.join(wd, f"cut{i}.png")
            cw, chh = cutout_png(P(c["image"]), png, int(c.get("h", 260)), cut=c.get("cut", "flood"))
            s, d_ = float(c["start"]), float(c["dur"])
            x0, y0 = int(c["x"]) - cw // 2, int(c["y"]) - chh // 2
            ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", png]
            fv.append(f"[{i+1}:v]format=rgba,fade=t=in:st={s}:d=0.15:alpha=1,"
                      f"fade=t=out:st={s+d_-0.15:.3f}:d=0.15:alpha=1[c{i}]")
            # slide up 40 px while fading in, then a gentle 6 px bob
            fv.append(f"[{vl}][c{i}]overlay=x={x0}:y='{y0}+40*max(0\\,1-(t-{s})/0.2)+6*sin(2*PI*(t-{s})/1.2)'"
                      f":enable='between(t,{s},{s+d_})'[o{i}]")
            vl = f"o{i}"
            continue
        img = os.path.join(wd, f"card{i}.jpg")
        card_full(P(c["image"]), img, c.get("bg", "pink"))
        s, d_ = float(c["start"]), float(c["dur"])
        n = max(1, int(round(d_ * FPS)))
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d_:.3f}", "-i", img]
        k = len(ins) // 2 - 1 if False else i + 1
        fv.append(f"[{k}:v]scale={W*2}:{H*2},zoompan=z='1+0.05*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'"
                  f":d=1:s={W}x{H}:fps={FPS},format=yuv420p,setpts=PTS-STARTPTS+{s}/TB[c{i}]")
        fv.append(f"[{vl}][c{i}]overlay=eof_action=pass:enable='between(t,{s},{s+d_})'[o{i}]")
        vl = f"o{i}"
    fv.append(f"[{vl}]setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]")
    cmd = ["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fv), "-map", "[vout]", "-map", "0:a?",
           "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.0", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv", "-c:a", "copy", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(f"OK {out} punch={len(punch)} cards={len(cards)} dur={dur:.3f}")


if __name__ == "__main__":
    main()
