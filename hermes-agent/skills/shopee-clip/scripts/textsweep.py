#!/usr/bin/env python3
"""Text PINNED on screen in a raw Flow shot — 0 vision, run by `clipjob.py ready` (📝 and 🤖).

onikuma-t27 (2026-11-29): Fix's own 📝 render opened on an Instagram post frame (the "onikuma ✓" handle, the
♥ 💬 ✈ row, carousel dots) for 0-2.2 s; a 📝 file is his review, so nothing looked at it and it shipped. This sweep
OCRs a frame every STEP s and keeps the strings that stay PUT: the same text at the same place for at least
PIN_MIN s. Print on the product moves with it (her hands, the camera) and is left alone — the rule frame-check.md
uses for brand text ("settle it with a TIME SWEEP"). A pinned string in the top or bottom band (UI chrome, a
handle, a caption Flow drew) is flagged; one pinned mid-frame (a product held still) is only listed.

  uv run -q --with rapidocr-onnxruntime --with numpy --with pillow python textsweep.py shot1_a1.mp4 [--floor]
  --floor (📦): the set's glossy floor mirrors the product's own print; that read is listed, not flagged
  -> one JSON line: {"flag": [{"text", "t0", "t1", "zone"}], "listed": [...], "frames": N}
"""
import difflib
import json
import os
import re
import subprocess
import sys

STEP = 0.5            # s between OCR frames
WIDTH = 540           # px the frame is read at (720 Flow -> 540: "onikuma" reads at 0.95+)
MIN_SCORE = 0.6
PIN_MIN = 1.0         # s a string must stay put to count (3 frames at 0.5 s)
DRIFT = 0.03          # x frame size: how far the box centre may move and still be "the same place"
MIRROR_DX, MIRROR_LIKE = 0.05, 0.6   # a reflection: centre under the print (x frame width), how alike the two reads are
TOP, BOTTOM = 0.2, 0.78   # zone edges (share of the height): above TOP / below BOTTOM = chrome, captions


def key(text):
    return re.sub(r"[\W_]+", "", text.lower())


def zone(box):
    """box = (x0, y0, x1, y1) as shares of the frame."""
    return "top" if box[3] <= TOP else "bottom" if box[1] >= BOTTOM else "middle"


def tracks(frames):
    """frames = [(t, [(text, box, score)])] in time order -> pinned tracks [{text, t0, t1, zone, n}].
    A track continues while a read of the same text (fuzzy, OCR wobbles a letter) sits within DRIFT of its last box
    in the next frame; a gap of one missed frame is bridged."""
    open_, done = [], []
    for t, items in frames:
        used = set()
        for tr in open_:
            best = None
            for i, (text, box, score) in enumerate(items):
                if i in used or score < MIN_SCORE:
                    continue
                k = key(text)
                if not k or difflib.SequenceMatcher(None, k, tr["key"]).ratio() < 0.75:
                    continue
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                if abs(cx - tr["cx"]) <= DRIFT and abs(cy - tr["cy"]) <= DRIFT:
                    best = i
                    break
            if best is not None:
                used.add(best)
                tr["t1"], tr["n"], tr["miss"] = t, tr["n"] + 1, 0
            else:
                tr["miss"] += 1
        for tr in [x for x in open_ if x["miss"] > 1]:
            open_.remove(tr)
            done.append(tr)
        for i, (text, box, score) in enumerate(items):
            if i in used or score < MIN_SCORE or len(key(text)) < 2:
                continue
            open_.append({"text": text.strip(), "key": key(text), "t0": t, "t1": t, "n": 1, "miss": 0,
                          "cx": (box[0] + box[2]) / 2, "cy": (box[1] + box[3]) / 2, "zone": zone(box)})
    done += open_
    out = [{"text": tr["text"], "t0": round(tr["t0"], 2), "t1": round(tr["t1"] + STEP, 2), "zone": tr["zone"],
            "n": tr["n"]} for tr in done if tr["t1"] - tr["t0"] + STEP >= PIN_MIN and tr["n"] >= 3]
    return sorted(out, key=lambda x: (x["t0"], x["text"]))


def overlap(a, b):
    return max(0.0, min(a["t1"], b["t1"]) - max(a["t0"], b["t0"]))


def mirrored(p, frames):
    """Is this bottom string the floor's reflection of print on the product? hoco-pm150 12-20: `hoco.` at 0.60 of the height
    read `poco` at 0.91, the same centre and width under it. True when most of its reads have such a twin above them."""
    reads = twins = 0
    for t, items in frames:
        if p["zone"] != "bottom" or not p["t0"] - 0.01 <= t < p["t1"] - 0.01:
            continue
        for text, box, _ in items:
            if zone(box) != "bottom" or difflib.SequenceMatcher(None, key(text), key(p["text"])).ratio() < 0.75:
                continue
            reads += 1
            cx, w = (box[0] + box[2]) / 2, box[2] - box[0]
            twins += any(b[3] < box[1] and abs((b[0] + b[2]) / 2 - cx) <= MIRROR_DX and 0.7 <= (b[2] - b[0]) / w <= 1.4
                         and s >= MIN_SCORE and difflib.SequenceMatcher(None, key(x), key(text)).ratio() >= MIRROR_LIKE
                         for x, b, s in items if w > 0)
    return reads > 0 and twins >= 0.6 * reads


def verdict(pinned, floor=None):
    """Edge text is flagged unless pinned mid-frame text shares its time: a product close-up filling the frame
    carries its own print top to bottom (saga3-switch 2026-11-29: NINTENDO SWITCH / SQUARE ENIX on the held case,
    with DESTINIES UNITED between them). floor = the OCR frames of a 📦 shot: a mirrored print is listed too."""
    mid = [p for p in pinned if p["zone"] == "middle"]
    flag, listed = [], list(mid)
    for p in pinned:
        if p["zone"] == "middle":
            continue
        if floor and mirrored(p, floor):
            listed.append({**p, "why": "the floor's reflection of the product's print"})
        elif any(overlap(p, m) >= 0.5 * (p["t1"] - p["t0"]) for m in mid):
            listed.append({**p, "why": "with product print mid-frame (close-up)"})
        else:
            flag.append(p)
    return {"flag": flag, "listed": sorted(listed, key=lambda x: (x["t0"], x["text"]))}


def note(v):
    """Thai line for the review / Fix's note, or '' when nothing is flagged."""
    if not v["flag"]:
        return ""
    where = {"top": "บนสุด", "bottom": "ล่างสุด"}
    spans = "; ".join(f"{p['t0']:.1f}-{p['t1']:.1f} วิ ({where[p['zone']]}): '{p['text'][:24]}'" for p in v["flag"][:4])
    return f"ตัวหนังสือค้างบนจอ (Flow วาดเอง ไม่ใช่ซับเรา) {spans} — ตัด/freeze ช่วงนั้นได้ 0 เครดิต"


def frames_of(video, step=STEP, width=WIDTH):
    """-> [(t, PIL.Image)] every `step` s."""
    import io

    from PIL import Image
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={1 / step},scale={width}:-2",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True)
    data, out = p.stdout, []
    sig = b"\x89PNG\r\n\x1a\n"
    starts = [m.start() for m in re.finditer(re.escape(sig), data)]
    for n, s in enumerate(starts):
        e = starts[n + 1] if n + 1 < len(starts) else len(data)
        out.append((round(n * step, 2), Image.open(io.BytesIO(data[s:e])).convert("RGB")))
    return out


def sweep(video, floor=False):
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR()
    frames = []
    for t, im in frames_of(video):
        w, h = im.size
        res, _ = ocr(np.array(im))
        items = []
        for pts, text, score in res or []:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            items.append((text, (min(xs) / w, min(ys) / h, max(xs) / w, max(ys) / h), float(score)))
        frames.append((t, items))
    v = verdict(tracks(frames), frames if floor else None)
    v["frames"] = len(frames)
    return v


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--floor"]
    if len(args) != 1 or not os.path.exists(args[0]):
        raise SystemExit("usage: textsweep.py <video> [--floor]")
    print(json.dumps(sweep(args[0], "--floor" in sys.argv), ensure_ascii=False))
