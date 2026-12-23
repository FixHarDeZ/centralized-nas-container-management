#!/usr/bin/env python3
"""scalecheck.py — is the product drawn at its real size, and does it keep that size through the shot?

  uv run --with 'opencv-python-headless<5' --with numpy python scalecheck.py shot.mp4 --ref ref1.jpg [--real-cm 10.2]
  -> one JSON line: {"rows": [{"t", "side", "face"}], "est_cm", "real_cm", "ratio", "jump", "jump_raw", "ok", "note"}
     ok: True / False / None (not measurable: <3 frames with a product box)

Why (Fix 2026-12-11: "ตั้งแต่ใช้ Veo … size สินค้าไม่ค่อยตรงกับของจริง"): measured on the 12-10/11 finals, Lite drew
small rigid products ~1.4-2x too big (a 4-inch hinge pack ≈24 cm, a desktop charger's 2.8-inch screen as wide as
her face) and let a box grow ~20 % when lifted; the Omni case of the same day was right. No prompt said how big.

Product box = autogfx `boxes` (hue model, else ONE vision call). Face = facecheck.detect (Haar + skin), whose box
on an adult is ≈ FACE_CM tall. side = the box's longer side; est_cm = median(side / face) × FACE_CM. A product
held toward the lens reads bigger (depth), so the band is wide: flagged only past BIG / under SMALL. ✋/📦 (no
face): only the in-shot jump is measured.

The in-shot jump (2026-12-20): all 4 warnings still on disk were false. A hue box holds the parts the hue sees
(markura-blower ×2.46 = the red battery alone in 3 frames, the MSI laptop = its orange screen), a tape measure grew by
its pulled-out tape. So a hue jump counts only when a vision read of the same frames has it too (markura ×1.0, MSI
×1.05), and only when the box's short side jumps with the long one (the 📦 macro of remax-fp60: ×1.75 -> ×1.22).
"""
import argparse
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FACE_CM = 15.0
BIG, SMALL = 1.7, 0.55       # est / real outside this band = wrong scale (12-11: hinge 2.3x vs its 4 in, vde case ok)
JUMP = 1.35                  # sustained longest side high / low inside one shot (zentor lift 1.19, hinge 1.23 = not flagged)
HOLD = 3                     # a size counts only when it holds this many sampled frames in a row (12-12: one-frame
                             # spikes — airnub 754 among ~595, a waistpouch body turn 1205 — read ×1.65 / ×2.11)
N = 8


def sustained_jump(sides):
    """max over HOLD-frame windows of the window's min ÷ min over windows of the window's max: a level the box keeps
    for HOLD frames, so one misread / turned frame cannot make a jump. Fewer than HOLD frames: plain max / min."""
    if len(sides) < HOLD:
        return max(sides) / min(sides)
    wins = [sides[i:i + HOLD] for i in range(len(sides) - HOLD + 1)]
    return max(1.0, max(min(w) for w in wins) / min(max(w) for w in wins))


def jump_of(rows):
    """The sustained size change over the rows: the long side's, capped by the short side's where the rows carry it. A
    product that really grows grows both ways; one that turns or is pulled out moves one side."""
    sides = [r["side"] for r in rows if r.get("side")]
    short = [r["short"] for r in rows if r.get("side") and r.get("short")]
    return min(sustained_jump(x) for x in (sides, short) if len(x) == len(sides))


def verdict(rows, real_cm=None, min_cm=None, jump_rows=None, no_jump=False):
    """rows: [{"t", "side" (px, 720x1280 frame) or None, "face" (px) or None}] -> the summary dict (no cv2).
    min_cm: the smallest size of a range (S..XL): too small is judged against it, too big against real_cm.
    jump_rows: a second read of the same frames that decides the jump ([] = it could not be read: no jump is claimed)."""
    sides = [r["side"] for r in rows if r.get("side")]
    res = {"rows": rows, "real_cm": real_cm, "est_cm": None, "ratio": None, "jump": None, "ok": None, "note": ""}
    if len(sides) < 3:
        res["note"] = f"not measured ({len(sides)} frame(s) with a product box)"
        return res
    res["jump"] = round(jump_of(rows), 2)
    if jump_rows is not None:
        res["jump_first"] = res["jump"]
        res["jump"] = round(jump_of(jump_rows), 2) if sum(1 for r in jump_rows if r.get("side")) >= 3 else None
    res["jump_raw"] = round(max(sides) / min(sides), 2)
    per = [r["side"] / r["face"] for r in rows if r.get("side") and r.get("face")]
    if len(per) >= 3:
        res["est_cm"] = round(statistics.median(per) * FACE_CM, 1)
    notes = []
    if real_cm and res["est_cm"]:
        low = min_cm if min_cm and min_cm < real_cm else real_cm
        real = f"{low:g}–{real_cm:g}" if low != real_cm else f"{real_cm:g}"
        res["ratio"] = round(res["est_cm"] / real_cm, 2)
        if res["ratio"] > BIG:
            notes.append(f"สินค้าใหญ่กว่าของจริง ~{res['ratio']:.1f} เท่า (วาดราว {res['est_cm']:.0f} ซม. ของจริง "
                         f"{real} ซม.)")
        elif res["est_cm"] / low < SMALL:
            res["ratio"] = round(res["est_cm"] / low, 2)
            notes.append(f"สินค้าเล็กกว่าของจริง ~{1 / res['ratio']:.1f} เท่า (วาดราว {res['est_cm']:.0f} ซม. ของจริง "
                         f"{real} ซม.)")
    if res["jump"] and res["jump"] > JUMP and not no_jump:
        notes.append(f"ขนาดสินค้าเปลี่ยนในช็อต ×{res['jump']:.2f}")
    res["ok"] = not notes
    res["note"] = "; ".join(notes)
    return res


def duration(video):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True)
    return float(p.stdout.strip() or 0)


def box_sides(b, w=720, h=1280):
    """(long, short) side of a box in a 720x1280 frame, (None, None) without a box."""
    if not b:
        return None, None
    x, y = round((b[2] - b[0]) * 720 / w), round((b[3] - b[1]) * 1280 / h)
    return max(x, y), min(x, y)


def second_read(video, ref, times):
    """The same frames by vision, which sees the whole product -> rows, [] when it cannot be read."""
    import autogfx
    try:
        boxes, _, _ = autogfx.vision_boxes(video, ref, times)
    except Exception:
        return []
    return [dict(zip(("t", "side", "short"), (t, *box_sides(b)))) for t, b in zip(times, boxes)]


def measure(video, ref, times):
    sys.path.insert(0, HERE)
    import autogfx
    import facecheck
    d = autogfx.cmd_boxes(argparse.Namespace(product=ref, at=",".join(f"{t:.2f}" for t in times), video=video))
    grab = autogfx.lp().frame
    rows = []
    for t, b in d.get("boxes") or []:
        img = grab(video, t)
        if img is None:
            continue
        h, w = img.shape[:2]
        side, short = box_sides(b, w, h)
        fbox, _ = facecheck.detect(img)
        rows.append({"t": t, "side": side, "short": short, "face": (fbox[3] - fbox[1]) if fbox else None})
    return rows, d.get("why"), d.get("how") == "vision"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--ref", required=True)
    ap.add_argument("--real-cm", type=float)
    ap.add_argument("--min-cm", type=float, help="smallest size of a range (S..XL); too small is judged against it")
    ap.add_argument("--no-jump", action="store_true", help="the shot has a fast camera move: a size change is the camera's")
    a = ap.parse_args(argv)
    dur = duration(a.video)
    times = [round(dur * (i + 0.5) / N, 2) for i in range(N)] if dur else []
    try:
        rows, why, by_vision = measure(a.video, a.ref, times)
    except Exception as e:                                   # never blocks: the caller treats it as not measured
        print(json.dumps({"ok": None, "note": f"not measured ({str(e)[:160]})"}))
        return 0
    res = verdict(rows, a.real_cm, a.min_cm, no_jump=a.no_jump)
    if (res["jump"] or 0) > JUMP and not by_vision and not a.no_jump:
        res = verdict(rows, a.real_cm, a.min_cm, second_read(a.video, a.ref, times))
    if why and res["ok"] is None:
        res["note"] += f"; {why}"
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
