#!/usr/bin/env python3
"""Is the product in a Flow shot BUILT like the reference? A blind quiz, 0 calls of Hermes' vision budget.

    uv run --with 'opencv-python-headless<5' --with numpy python partcheck.py SHOT.mp4 --ref ref1.jpg [--ref ref2.jpg]
        [--times 0.4,2,3.6] [--sheet out.jpg]      (default: six moments inside the shot, whatever its length)

Why (iphone-duo-slimcase-standout, 2026-12-13): Flow drew an ordinary phone with its cameras in a vertical column for
the whole shot; the idcheck read answered "consistently show the reference … correct horizontal camera cutout". Two
causes, both reproduced on that take: the product was ~70 px wide in the sheet's tiles, and a picture holding BOTH the
reference and the shot makes the model describe one from the other (with big crops it saw the vertical cameras and then
called the reference vertical too). So the two sides never meet in one request here:

  1. the reference alone -> multiple-choice questions about big visible structure, with the true answer
  2. the product cut out of the shot frames alone -> the same questions answered per tile (no answer, no reference)
  3. the reference alone again -> the same questions; a question it answers differently itself is dropped
  4. this code compares

A part counts as different when most of the tiles that show it disagree with the reference, in EVERY one of
three independently written quizzes (a single quiz misreads a part now and then). It cannot see size, text or a colour
shade (scalecheck / speccheck / prodcheck do), and `ok` is not a proof: the idcheck read still decides.

JSON on stdout: {"verdict": "ok" | "change" | "unread", "parts": [{"part", "sold", "drawn", "tiles"}], "flags": [...],
"sheet", "ask_vision"}. Exit 0 = ok / unread (never blocks), 1 = change, 2 = usage error. --sheet: the product
crops alone; `ask_vision` is the neutral question for it (never add the reference to that picture).
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.request

ROUNDS = 3                 # every quiz must report the part; 2 let a shot through as "changed" 3 times in 35
MIN_TILES = 3              # a part judged from fewer readable tiles is not judged
SHARE = 0.6                # of the tiles that show the part
CELL = 400
FRACS = (0.05, 0.25, 0.45, 0.65, 0.82, 0.96)     # of the shot: fixed seconds up to 7.9 left every 6 s shot unread (6 shots on 12-20)
W, H = 720, 1280
STOP = {"the", "of", "a", "and", "main", "product", "overall", "part", "parts", "body", "shape", "position", "layout",
        "colour", "color", "arrangement", "number", "count", "type"}

ASK_REF = (
    "These are shop photos of ONE product ({n} tile(s)). Write 6 multiple-choice questions that a checker who has NEVER "
    "seen these photos could answer from a small video frame of somebody holding or showing the product, to tell this "
    "exact product from a look-alike. Ask only about big visible structure of the product itself: how repeated parts "
    "are lined up (vertical column / horizontal row), in which corner or end a part sits, how many of a part, the "
    "outline, the main colour. Never about text, size, which of two parts is larger or higher, thin lines or printed "
    "patterns, material, background, hands or what is inside, and never about anything that changes when the product "
    "is turned, opened, folded, filled or held differently. Each question has 3 "
    "or 4 short options that cannot both be true; exactly one is true for this product, the others are plausible for a "
    "look-alike. Answer JSON only: {{\"questions\": [{{\"part\": \"camera lenses\", \"q\": \"...\", \"options\": "
    "{{\"A\": \"...\", \"B\": \"...\", \"C\": \"...\"}}, \"answer\": \"B\"}}]}}")
ASK_TILES = (
    "The {n} tile(s) {names} each show a product{where}. For EVERY tile answer every question from what THAT tile shows. "
    "Use \"X\" when that tile does not show it clearly (blur, side view, covered by a hand). Questions:\n{qs}\n"
    "Answer JSON only: {{\"{first}\": {{\"1\": \"A\", \"2\": \"X\"}}, ...}}")


def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def questions(text):
    """The quiz -> [{part, q, options, answer}], malformed rows dropped."""
    out = []
    for q in (parse_json(text) or {}).get("questions") or []:
        if not isinstance(q, dict) or not isinstance(q.get("options"), dict):
            continue
        opts = {str(k).strip().upper(): str(v).strip() for k, v in q["options"].items()}
        ans = str(q.get("answer") or "").strip().upper()
        if q.get("part") and q.get("q") and ans in opts and len(opts) >= 2:
            out.append({"part": str(q["part"]).strip(), "q": str(q["q"]).strip(), "options": opts, "answer": ans})
    return out


def quiz_text(qs):
    return "\n".join(f"{i}. {q['part']}: {q['q']} " + " / ".join(f"{k}) {v}" for k, v in q["options"].items())
                     for i, q in enumerate(qs, 1))


def answers(text, names):
    """-> {tile name: {question number: letter}}"""
    d = parse_json(text) or {}
    return {n: {str(k): str(v).strip().upper() for k, v in d[n].items()} for n in names if isinstance(d.get(n), dict)}


def round_changes(qs, ref_ans, shot_ans):
    """One quiz -> [{part, sold, drawn, tiles}] for the parts most readable tiles draw differently."""
    out = []
    for i, q in enumerate(qs, 1):
        refs = [a.get(str(i)) for a in ref_ans.values()]
        if q["answer"] not in refs:                 # the reference itself does not give that answer back: a bad question
            continue
        seen = {n: a.get(str(i)) for n, a in shot_ans.items() if a.get(str(i)) in q["options"]}
        if len(seen) < MIN_TILES:
            continue
        wrong = {n: v for n, v in seen.items() if v != q["answer"]}
        if len(wrong) < SHARE * len(seen):
            continue
        top = max(sorted(set(wrong.values())), key=list(wrong.values()).count)
        out.append({"part": q["part"], "sold": q["options"][q["answer"]], "drawn": q["options"][top],
                    "tiles": sorted(wrong)})
    return out


def words(part):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", part.lower())} - {s.rstrip("s") for s in STOP}


def agreed(rounds):
    """The changes of the first quiz that every other quiz also reports on the same part."""
    if len(rounds) < ROUNDS:
        return []
    return [c for c in rounds[0]
            if all(any(words(c["part"]) & words(o["part"]) for o in r) for r in rounds[1:])]


def flags(parts, times):
    res = []
    for p in parts:
        at = ", ".join(f"{times[int(t[1:]) - 1]:.1f}" for t in p["tiles"])
        res.append(f"{p['part']}: as sold = {p['sold']}; in the shot = {p['drawn']} (at {at} s)")
    return res


def blind_question(parts):
    """What a second reader is asked about the crops: the two options, in an order that gives nothing away."""
    qs = [f"{i}. {p['part']}: {' / '.join(sorted((p['sold'], p['drawn'])))}" for i, p in enumerate(parts, 1)]
    return ("Each tile is the same product cut out of one video at different moments. For every line say which option "
            "the tiles show, tile by tile, or 'unclear': " + " ".join(qs))


# ---------------------------------------------------------------- pictures and the model (container only)
def cell(img, name):
    import cv2
    import numpy as np
    s = min(CELL / img.shape[1], CELL / img.shape[0])
    r = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    o = np.full((CELL, CELL, 3), 255, np.uint8)
    y, x = (CELL - r.shape[0]) // 2, (CELL - r.shape[1]) // 2
    o[y:y + r.shape[0], x:x + r.shape[1]] = r
    cv2.rectangle(o, (0, 0), (54, 34), (0, 0, 0), -1)
    cv2.putText(o, name, (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return o


def grid(cells, cols):
    import numpy as np
    cells = list(cells)
    while len(cells) % cols:
        cells.append(np.full((CELL, CELL, 3), 255, np.uint8))
    return np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)])


def ask(img, text):
    """One request, thinking off (~3-8 s). autogfx owns the endpoint and the key."""
    import autogfx as ag
    import cv2
    pic = "data:image/jpeg;base64," + base64.b64encode(
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1]).decode()
    body = {"model": ag.VISION_MODEL, "temperature": 0, "thinking": {"type": "disabled"},
            "messages": [{"role": "user", "content": [{"type": "text", "text": text},
                                                      {"type": "image_url", "image_url": {"url": pic}}]}]}
    req = urllib.request.Request(ag.VISION_URL, json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + ag.vision_key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def times_in(video, fracs=FRACS):
    """Moments that lie inside the video, in seconds."""
    import cv2
    cap = cv2.VideoCapture(video)
    fps, n = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
    if not fps or n < 2:
        raise RuntimeError(f"no length in {video}")
    return [round((n - 2) / fps * f, 2) for f in fracs]


def crops(video, ref, times):
    """The product cut out of each frame with a small margin -> [(time, crop)]; a frame without it is left out."""
    import autogfx as ag
    import cv2
    cap = cv2.VideoCapture(video)

    def grab(_, t):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            raise RuntimeError(f"no frame at {t} s")
        return cv2.resize(f, (W, H))
    frames = {t: grab(video, t) for t in times}
    boxes, _, _ = ag.vision_boxes(video, ref, times, grab=lambda v, t: frames[t])
    out = []
    for t, b in zip(times, boxes):
        if b:
            px, py = (b[2] - b[0]) * 0.12 + 8, (b[3] - b[1]) * 0.12 + 8
            out.append((t, frames[t][int(max(0, b[1] - py)):int(min(H, b[3] + py)),
                                     int(max(0, b[0] - px)):int(min(W, b[2] + px))]))
    return out


def quiz(refs_img, n_refs, shots_img, names, call):
    """One independent quiz -> its changes, or None when an answer could not be read."""
    qs = questions(call(refs_img, ASK_REF.format(n=n_refs)))
    if not qs:
        return None
    txt, rn = quiz_text(qs), [f"R{i}" for i in range(1, n_refs + 1)]
    ref_ans = answers(call(refs_img, ASK_TILES.format(n=n_refs, names=", ".join(rn), where="", qs=txt, first="R1")), rn)
    shot_ans = answers(call(shots_img, ASK_TILES.format(
        n=len(names), names=", ".join(names), where=" cut out of one video at different moments", qs=txt, first="S1")), names)
    return round_changes(qs, ref_ans, shot_ans) if ref_ans and shot_ans else None


def check(video, refs, times, sheet=None, call=None):
    import cv2
    call = call or ask
    ref_imgs = [cv2.imread(r) for r in refs[:2]]
    if any(i is None for i in ref_imgs):
        return {"verdict": "unread", "why": "a reference photo cannot be read", "flags": [], "parts": []}
    cut = crops(video, refs[0], times)
    if len(cut) < MIN_TILES:
        return {"verdict": "unread", "why": f"the product was found in {len(cut)} of {len(times)} frames", "flags": [], "parts": []}
    names = [f"S{i}" for i in range(1, len(cut) + 1)]
    rc = [cell(im, f"R{i}") for i, im in enumerate(ref_imgs, 1)]
    sc = [cell(im, n) for n, (_, im) in zip(names, cut)]
    if sheet:
        cv2.imwrite(sheet, grid(sc, 3))
    r_img, s_img = grid(rc, len(rc)), grid(sc, 3)
    rounds = []
    for _ in range(ROUNDS):
        got = quiz(r_img, len(rc), s_img, names, call)
        if got is None:
            return {"verdict": "unread", "why": "the model's answer was not readable", "flags": [], "parts": [], "sheet": sheet}
        rounds.append(got)
        if not got:                                 # nothing differs in this quiz: no part can be agreed on
            break
    parts = agreed(rounds)
    return {"verdict": "change" if parts else "ok", "parts": parts, "flags": flags(parts, [t for t, _ in cut]), "sheet": sheet,
            **({"ask_vision": blind_question(parts)} if parts else {})}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--ref", action="append", required=True)
    ap.add_argument("--times", help="seconds, comma separated; default = FRACS of the shot")
    ap.add_argument("--sheet")
    a = ap.parse_args(argv)
    if not os.path.exists(a.video):
        print(json.dumps({"error": f"no such file: {a.video}"}))
        return 2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        times = [float(t) for t in a.times.split(",") if t.strip()] if a.times else times_in(a.video)
        res = check(a.video, a.ref, times, a.sheet)
    except Exception as e:                          # key, network, timeout: not measured, never a block
        res = {"verdict": "unread", "why": str(e)[:200], "flags": [], "parts": []}
    print(json.dumps(res, ensure_ascii=False))
    return 1 if res["verdict"] == "change" else 0


if __name__ == "__main__":
    sys.exit(main())
