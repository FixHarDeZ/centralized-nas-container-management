#!/usr/bin/env python3
"""Labelled frame sheet of a clip for ONE vision_analyze — the post check, a defect window, a zoom.

    uv run --with pillow python postsheet.py final.mp4 --at 0.5=hook --at 3.35=sub --at 5.62="pill Air Flow" \
        [--zoom "0.5=0,395,170,515"] [--tile 300] [--cols 4] [--ref ref1.jpg --every 1.5] --out frame_sheet.jpg

Every 🧑 post of 12-01/12-02 wrote its own sheet script (framesheet_*, framesheet2/3_*, qcsheet_*), 1-3 per job.
Rules from frame-check.md built in: each label sits in its own dark gutter ABOVE the tile with a gap, never on the
picture (a label bar flush on the frame read as "hair cut flat by the top edge"); `--zoom T=x0,y0,x1,y1` crops
source pixels of frame T and scales the crop up to the tile; output is a JPEG with its longest side <= 1600
(vprep's size), ready for vision. Prints the sheet path and the line to put in the vision question, saying the
labels are sheet furniture, not on-screen text.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile

MAX_SIDE = 1600
GUTTER, GAP, PAD = 26, 6, 8
FONTS = ("/usr/share/fonts/truetype/tlwg/Waree-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
ASK = ("The text in the dark strip above each frame is my label for that tile, not part of the video; the sheet's "
       "gutters and borders are not the frame's edges.")
# deli-cs36 2026-12-06: the pen screwdriver turned into a pistol-grip drill at 2-4 s and 6-7 s of a 📝 clip (Fix's own
# gen, so no idcheck ran) and the post sheet - pill and sub moments only - never asked. --ref puts the product
# photo first and --every samples the whole clip, so the SAME vision read answers the identity question.
ASK_ID = (" The REF tile is the product as sold. In every other tile, is the product the same object as REF - same "
          "shape, size, parts and colour? Name each tile where it differs (a different tool, an extra or missing "
          "part, a changed colour).")


def frame(video, t):
    from PIL import Image
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "f.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", p],
                       capture_output=True, check=True)
        return Image.open(p).convert("RGB")


def font(size):
    from PIL import ImageFont
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def layout(n, cols, tw, th):
    """-> (sheet w, sheet h, [(x, y_label, y_tile)]) for n tiles. Pure: test_postsheet.py."""
    cols = max(1, min(cols, n))
    rows = math.ceil(n / cols)
    w = PAD + cols * (tw + PAD)
    h = PAD + rows * (GUTTER + GAP + th + PAD)
    spots = []
    for i in range(n):
        r, c = divmod(i, cols)
        x = PAD + c * (tw + PAD)
        y = PAD + r * (GUTTER + GAP + th + PAD)
        spots.append((x, y, y + GUTTER + GAP))
    return w, h, spots


def sheet(video, items, out, tile=300, cols=4, refs=()):
    """items = [(t, label, crop or None)] -> out path. crop = (x0, y0, x1, y1) in source pixels. refs = product
    photo paths, shown first as REF tiles."""
    from PIL import Image, ImageDraw
    tiles = [(Image.open(r).convert("RGB"), f"REF {k + 1}" if len(refs) > 1 else "REF") for k, r in enumerate(refs)]
    for t, label, crop in items:
        im = frame(video, t)
        if crop:
            im = im.crop(crop)
        tiles.append((im, label))
    ratio = max(im.height / im.width for im, _ in tiles)
    th = round(tile * ratio)
    w, h, spots = layout(len(tiles), cols, tile, th)
    s = Image.new("RGB", (w, h), (90, 90, 90))           # mid grey: neither a black frame edge nor a white bg
    d = ImageDraw.Draw(s)
    f = font(15)
    for (im, label), (x, yl, yt) in zip(tiles, spots):
        d.rectangle((x, yl, x + tile - 1, yl + GUTTER - 1), fill=(20, 20, 20))
        d.text((x + 4, yl + 4), label, fill=(255, 220, 80), font=f)
        k = min(tile / im.width, th / im.height)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        s.paste(im, (x + (tile - im.width) // 2, yt + (th - im.height) // 2))
    s.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    s.save(out, "JPEG", quality=85, optimize=True)
    return out


def parse_at(s):
    t, _, label = s.partition("=")
    return float(t), (label or f"{float(t):.2f}s")


def parse_zoom(s):
    t, _, box = s.partition("=")
    x0, y0, x1, y1 = (int(v) for v in box.split(","))
    return float(t), f"{float(t):.2f}s zoom {x0},{y0}-{x1},{y1}", (x0, y0, x1, y1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--at", action="append", default=[], help="T or T=label (seconds)")
    ap.add_argument("--zoom", action="append", default=[], help="T=x0,y0,x1,y1 (source pixels)")
    ap.add_argument("--tile", type=int, default=300)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", action="append", default=[], help="product photo (refN.jpg): REF tile + identity ask")
    ap.add_argument("--every", type=float, help="also one frame every S seconds over the whole clip")
    a = ap.parse_args(argv)
    items = [(*parse_at(x), None) for x in a.at] + [parse_zoom(z) for z in a.zoom]
    if a.every:
        items += [(t, f"{t:.1f}s", None) for t in every_times(duration(a.video), a.every)]
        items.sort(key=lambda x: x[0])
    if not items:
        raise SystemExit("give at least one --at, --zoom or --every")
    print(sheet(a.video, items, a.out, a.tile, a.cols, a.ref))
    print("ASK:", ASK + (ASK_ID if a.ref else ""))
    if a.ref:
        print("then: deliver --identity match | drift:<what>@<s> (a drift reaches Fix as a note; post cannot fix it)")
    return 0


def every_times(dur, step):
    """0.5 s in, then every `step`, never the last 0.2 s (black / end card frames)."""
    out, t = [], 0.5
    while t < dur - 0.2:
        out.append(round(t, 2))
        t += step
    return out


def duration(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


if __name__ == "__main__":
    sys.exit(main())
