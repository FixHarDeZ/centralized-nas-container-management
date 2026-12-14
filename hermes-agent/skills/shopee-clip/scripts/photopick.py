#!/usr/bin/env python3
"""Make ref1.jpg from the picture IU chose off the intake sheet. A photo never stops a job (Fix 2026-12-14:
"บางทีรูปผมหาได้แค่นี้แต่ไม่ยอมให้ไปต่อ"). 0 vision; run by `clipjob.py photo`.

The old gate asked him for a clean photo and held the order; every time he answered it was "use what there is". Two ad
cards used as they are (amd-5500gt, mat-xpe-mom-2, 12-14) gave the right product and none of the ad's text in the clip.

WHICH picture is not decided here: on six December orders the picture with the least text was the wrong one four times
(hands wiping a pan, a laptop's edge, a monitor's underside); the one IU picked by eye was right on all six. This only
takes the shop's price / discount print off it. Narrow on purpose: "99.9%" on the wipes' own pack and "10,000" on a
power bank are the product. rapidocr misses most Thai, so a Thai promo word can stay: the prompt tells Flow to draw none
of the graphics around the product (shotbuild.REF_GRAPHICS).

  uv run -q --no-project --with rapidocr-onnxruntime --with "opencv-python-headless<5" --with numpy \\
      python photopick.py <picture> --out ref1.jpg
  -> one JSON line: {"src", "verdict": clean|card|painted, "px": [w, h], "text_share", "painted": [...], "left": [...]}
"""
import argparse
import json
import os
import re
import sys

READ_MAX = 1600        # long side the OCR sees
CARD_SHARE = 0.01      # text over this share of the picture = an ad card, said on the board
BADGE_MAX = 0.12       # a flat badge larger than this share of the picture is not painted whole
GROW = 0.35            # of the box height, painted around a price box (its ฿, the badge edge)
# rapidocr has no ฿: a price comes back as "B1,290" (the comma tells it from a B12 vitamin or a B760 board), or with ".-"
PROMO_RE = re.compile(r"[฿$¥]\s*\d|\d\s*(?:฿|บาท|baht\b|thb\b)|^B\s?\d{1,3}(?:,\d{3})+$|\d\s*\.-|\d\s*%\s*off|\b(?:sale|discount|promo(?:tion)?|"
                      r"vouchers?|coupons?|free\s*ship\w*)\b|ราคา|ส่วนลด|ลด\s*\d|โปรโมชั่?น|ส่งฟรี|แถมฟรี|คูปอง", re.I)


def promo(text):
    return bool(PROMO_RE.search((text or "").strip()))


def verdict(row):
    return "painted" if row["promo"] else "card" if row["text_share"] >= CARD_SHARE else "clean"


def read(path, ocr):
    import cv2
    im = cv2.imread(path)
    if im is None:
        return None
    h, w = im.shape[:2]
    s = min(1.0, READ_MAX / max(h, w))
    res, _ = ocr(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im)
    boxes = []
    for pts, text, _score in res or []:
        xs, ys = [p[0] / s for p in pts], [p[1] / s for p in pts]
        boxes.append({"box": [min(xs), min(ys), max(xs), max(ys)], "text": text})
    area = sum((b["box"][2] - b["box"][0]) * (b["box"][3] - b["box"][1]) for b in boxes) / (w * h)
    return {"px": [w, h], "text_share": round(area, 4), "boxes": boxes, "promo": [b["text"] for b in boxes if promo(b["text"])]}


def badge(im, rect):
    """The whole flat badge the price sits on (its colour, connected, under BADGE_MAX of the picture) as a mask, else None.
    Painting the text box alone smeared the badge's own colour into a coloured wedge beside the product."""
    import cv2
    import numpy as np
    h, w = im.shape[:2]
    x0, y0, x1, y1 = rect
    edge = np.concatenate([im[y0, x0:x1], im[y1 - 1, x0:x1], im[y0:y1, x0], im[y0:y1, x1 - 1]]).astype(int)
    near = (np.abs(im.astype(int) - np.median(edge, axis=0)).max(axis=2) < 36).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(near)
    inside = np.bincount(lab[y0:y1, x0:x1][near[y0:y1, x0:x1] > 0].ravel(), minlength=n)
    if not inside.any():
        return None
    k = int(inside.argmax())
    bx, by, bw, bh = stats[k][:4]
    if bw * bh > BADGE_MAX * w * h:                  # the picture's own background, or the product: not a badge
        return None
    shape = np.zeros((h, w), np.uint8)
    hull = cv2.convexHull(cv2.findNonZero((lab == k).astype(np.uint8)))
    cv2.fillPoly(shape, [hull], 255)
    return cv2.dilate(shape, np.ones((7, 7), np.uint8))


def paint(src, row, out):
    """The price boxes filled from the pixels around them (a flat patch would add a colour that autogfx's hue match
    of the product reads as product)."""
    import cv2
    import numpy as np
    im = cv2.imread(src)
    h, w = im.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    for b in row["boxes"]:
        if promo(b["text"]):
            x0, y0, x1, y1 = b["box"]
            g = GROW * (y1 - y0)
            rect = int(max(0, x0 - g)), int(max(0, y0 - g)), int(min(w, x1 + g)), int(min(h, y1 + g))
            cv2.rectangle(mask, rect[:2], rect[2:], 255, -1)
            whole = badge(im, [int(max(0, x0 - 3)), int(max(0, y0 - 3)), int(min(w, x1 + 3)), int(min(h, y1 + 3))])
            if whole is not None:
                mask = cv2.bitwise_or(mask, whole)
    s = min(1.0, 900 / max(h, w))          # TELEA on a full listing picture is slow, and the fill is blur anyway
    small = cv2.inpaint(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA),
                        cv2.resize(mask, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST), 5, cv2.INPAINT_TELEA)
    fill = cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
    im[mask > 0] = fill[mask > 0]
    cv2.imwrite(out, im, [cv2.IMWRITE_JPEG_QUALITY, 95])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import cv2
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR()
    row = read(a.image, ocr)
    if not row:
        print(json.dumps({"error": f"not a readable picture: {a.image}"}))
        return 1
    v, tmp, left = verdict(row), a.out + ".tmp.jpg", []
    if v == "painted":
        paint(a.image, row, tmp)
        left = (read(tmp, ocr) or {}).get("promo") or []
    else:
        cv2.imwrite(tmp, cv2.imread(a.image), [cv2.IMWRITE_JPEG_QUALITY, 95])
    os.replace(tmp, a.out)
    print(json.dumps({"src": a.image, "verdict": v, "px": row["px"], "text_share": row["text_share"], "painted": row["promo"],
                      "left": left}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
