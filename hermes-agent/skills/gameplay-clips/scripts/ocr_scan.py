#!/usr/bin/env python3
"""ocr_scan.py — timed OCR text map of a video window (the §5d gate), every hit with a verdict.

Run: uv run --with rapidocr-onnxruntime --with numpy --with pillow \
         python ocr_scan.py SRC START END OUT.json [STEP]

STEP defaults to 1.0 s; pass 0.5 when a short caption is suspected (sub-second
check the 1 fps map can miss). Extracts one frame per step with ffmpeg and runs
RapidOCR on each, writing {t: [{text, box, score, persist, verdict}]} (times in source
seconds) plus one stdout line per frame WITH text, so the map can be read without opening files.
On a long source scan only the speech-gap windows (±1 s), never the whole file.
Keep text printed ON the scene (costume/device logos), drop burned-in supers —
footage-sourcing §5d.

Verdict per hit (huawei-freeclip2s-2 2026-12-04): RapidOCR has no Thai model, so a Thai line comes back as
Latin gibberish at 0.5-0.6 ("wsaunasusunsiw aw" = the "สื่อเพื่อการโฆษณา | สี รูปร่าง…" legal line). Hermes
spent 44 min of pixel scripts deciding it was moving scene content — it was the burned line, and the clip
shipped with it. A score is never a reason to drop a hit. Instead each hit's box is checked for EDGE
PERSISTENCE: the share of its edge pixels that stay put over ±SPAN s (PERSIST_N frames, counting only
the frames where the box shows something — that line fades in and out). Burned text holds still while the
picture moves; scene content moves with it. Measured on that job's three sources: the Thai line over moving
shots 0.67 / 0.82 / 0.88, the HUAWEI title + edition 0.92 / 0.93 -> TEXT; the same line over a still white
shot 0.45 -> BORDER (the sheet read); scene reads ('96' x2, '中', 'J') 0.0 -> MOVING.
  TEXT    persist >= PERSIST_TEXT: burned text -> dirty. Crop its band out or move the in/out
          (product-footage.md). Final: no further probing.
  STILL   would be TEXT, but the WHOLE shot holds still (frame persistence >= STILL_FRAME), so persistence
          cannot tell print ON the product from a burned line (immziv-xbox-pad 2026-12-06: a static pad shot's
          A/B/X buttons read TEXT 0.91-1.0, frame 0.88-1.0; the freeclip Thai line over moving shots sat at
          frame 0.02). It goes on the hit sheet like MOVING / BORDER.
  MOVING  persist < PERSIST_SCENE: moves with the picture (product geometry, texture).
  BORDER  in between.
MOVING / BORDER / STILL hits: ONE vision read of the sheet this script writes (<OUT stem>_hits.jpg, a crop
around every such hit) settles them all. Never write your own pixel / OCR probes for a hit.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import windows  # noqa: E402

PERSIST_TEXT = 0.5      # >= : burned text (calibrated, see the docstring)
PERSIST_SCENE = 0.4     # <  : moves with the picture
STILL_FRAME = 0.7       # >= : the whole frame holds still (static 0.88-1.0, logo card 0.47-0.52, moving 0.0-0.18)
FRAME_W = 320           # frame persistence is measured on a downscaled frame
SPAN = 0.5              # s each side of the hit
PERSIST_N = 9           # frames over 2*SPAN
EDGE = 40               # FIND_EDGES level that counts as an edge pixel
KEEP = 0.8              # an edge pixel present in this share of the frames is persistent
PAD = 4                 # px around the OCR box
PRESENT = 0.25          # a frame "shows" the box when it holds this share of the busiest frame's edges
MIN_PRESENT = 3


def box_of(quad, pad=PAD):
    xs = [int(p[0]) for p in quad]
    ys = [int(p[1]) for p in quad]
    return max(0, min(xs) - pad), max(0, min(ys) - pad), max(xs) + pad, max(ys) + pad


def persistence(frames, box, edge=EDGE, keep=KEEP):
    """frames: PIL images of the same shot around the hit. -> share of the box's edge pixels that stay put
    (persistent edges / mean edges per frame), 0..~1, over the frames where the box shows something (a caption
    that fades in or out mid-span counts only where it is up: the freeclip line was up in 6 of 9 frames).
    None when fewer than MIN_PRESENT frames show edges (nothing to judge: the sheet read decides)."""
    from PIL import ImageFilter
    maps = []
    for im in frames:
        e = im.convert("L").crop(box).filter(ImageFilter.FIND_EDGES)
        e = e.crop((1, 1, e.size[0] - 1, e.size[1] - 1))     # the filter marks the crop's own border
        maps.append([v > edge for v in e.tobytes()])
    counts = [sum(m) for m in maps]
    top = max(counts, default=0)
    present = [m for m, c in zip(maps, counts) if top and c >= PRESENT * top]
    if len(present) < MIN_PRESENT:
        return None
    mean = sum(sum(m) for m in present) / len(present)
    stay = sum(1 for col in zip(*present) if sum(col) >= keep * len(present))
    return round(stay / mean, 3)


def verdict(persist):
    if persist is None:
        return "BORDER"
    if persist >= PERSIST_TEXT:
        return "TEXT"
    return "MOVING" if persist < PERSIST_SCENE else "BORDER"


def frame_still(frames):
    """Whole-frame edge persistence of the probe frames (downscaled), or None."""
    small = [im.resize((FRAME_W, max(1, round(FRAME_W * im.height / im.width)))) for im in frames]
    return persistence(small, (0, 0, small[0].width, small[0].height)) if small else None


def verdict_in_shot(persist, still):
    v = verdict(persist)
    return "STILL" if v == "TEXT" and still is not None and still >= STILL_FRAME else v


def probe_times(t, t0, t1, dur=None, span=SPAN, n=PERSIST_N):
    """n times over t±span, kept inside the source (not the scanned window: the line may run past it)."""
    hi = dur if dur else t + span
    out = []
    for i in range(n):
        x = round(t - span + 2 * span * i / (n - 1), 3)
        if 0.0 <= x <= hi:
            out.append(x)
    return out


def grab(src, t, path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-update", "1", path],
                   check=True)


def duration(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def hit_sheet(src, rows, out, scratch):
    """One image: a crop around every MOVING / BORDER hit (2x when small), labelled. -> path or None."""
    from PIL import Image, ImageDraw
    tiles = []
    for t, i in rows:
        f = os.path.join(scratch, f"_hs_{t}.png")
        grab(src, t, f)
        im = Image.open(f).convert("RGB")
        os.remove(f)
        x0, y0, x1, y1 = box_of(i["box"], pad=60)
        crop = im.crop((x0, y0, min(x1, im.size[0]), min(y1, im.size[1])))
        if crop.size[0] < 400:
            crop = crop.resize((crop.size[0] * 2, crop.size[1] * 2))
        crop.thumbnail((900, 300))
        tiles.append((f"{t}s {i['verdict']} p={i['persist']} '{i['text'][:20]}'", crop))
    if not tiles:
        return None
    w = max(c.size[0] for _, c in tiles)
    h = sum(c.size[1] + 22 for _, c in tiles)
    canvas = Image.new("RGB", (w, h), "black")
    d = ImageDraw.Draw(canvas)
    y = 0
    for label, c in tiles:
        d.text((4, y + 4), label, fill="yellow")
        canvas.paste(c, (0, y + 22))
        y += c.size[1] + 22
    canvas.save(out, quality=88)
    return out


def items_of(found, size):
    """RapidOCR(text_score=0) result -> the hits to judge: every read at READ_MIN and up, and the boxes it could not read where a
    subtitle sits (kana has no letters in its model: マジかよ… came back as "", re-requiem-anniv 2026-12-24)."""
    out = []
    for box, txt, score in found or []:
        b = windows.raw_box(box, txt, score, *size)
        if b["text"] and b["score"] >= windows.READ_MIN or windows.sub_place(b):
            out.append({"text": b["text"] if b["score"] >= windows.READ_MIN and b["text"] else windows.UNREAD_SUB,
                        "box": [[int(v) for v in p] for p in box], "score": b["score"]})
    return out


def main(argv):
    from PIL import Image
    from rapidocr_onnxruntime import RapidOCR
    src, t0, t1, out = argv[0], float(argv[1]), float(argv[2]), argv[3]
    step = float(argv[4]) if len(argv) > 4 else 1.0
    scratch = os.path.dirname(os.path.abspath(out))
    dur = duration(src)

    ocr = RapidOCR(text_score=0.0)
    times = []
    t = t0
    while t < t1:
        times.append(round(t, 2))
        t += step

    result = {}
    for t in times:
        frame = os.path.join(scratch, f"_ocr_{t}.jpg")
        grab(src, t, frame)
        try:
            found, _ = ocr(frame)
            items = items_of(found, windows.frame_size(frame))
        finally:
            if os.path.exists(frame):
                os.remove(frame)
        if not items:
            continue
        frames = []
        for x in probe_times(t, t0, t1, dur):
            f = os.path.join(scratch, f"_ocrp_{x}.png")
            grab(src, x, f)
            frames.append(Image.open(f).convert("L"))
            os.remove(f)
        still = frame_still(frames)
        for i in items:
            i["persist"] = persistence(frames, box_of(i["box"]))
            i["frame"] = still
            i["verdict"] = verdict_in_shot(i["persist"], still)
        result[str(t)] = items

    with open(out, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"src={src} step={step} {len(times)} frames, {len(result)} with text -> {out}")
    for t in sorted(result, key=float):
        print(f"{t} | " + " / ".join(f"{i['verdict']} {i['text'][:40]} (s{i['score']} p{i['persist']})"
                                     for i in result[t])[:200])
    text = sorted({float(t) for t, v in result.items() if any(i["verdict"] == "TEXT" for i in v)})
    ask = [(t, i) for t in sorted(result, key=float) for i in result[t] if i["verdict"] != "TEXT"]
    sheet = hit_sheet(src, ask, os.path.splitext(out)[0] + "_hits.jpg", scratch) if ask else None
    if text:
        print(f"TEXT at {', '.join(f'{x:g}' for x in text)} s = burned text, dirty (a score under 0.6 is often a Thai "
              f"line, not noise) -> crop its band out or move the in/out (product-footage.md). Final, no more probes")
    still = sorted({float(t) for t, v in result.items() if any(i["verdict"] == "STILL" for i in v)})
    if still:
        print(f"STILL at {', '.join(f'{x:g}' for x in still)} s = the whole shot holds still, persistence cannot tell "
              "print on the product from a burned line -> on the sheet below")
    if sheet:
        print(f"MOVING/BORDER/STILL hits -> ONE vision read of {sheet} settles them all (product print / texture = clean, "
              f"a caption = dirty). Do not write pixel or OCR probes for a hit")
    if not result:
        print("CLEAN: no hit")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
