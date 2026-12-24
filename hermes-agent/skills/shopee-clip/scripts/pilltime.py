#!/usr/bin/env python3
"""EN pill windows for plan.json, measured from the scene's own voice — one whisper pass, no hand script.

    uv run --with faster-whisper --with numpy python pilltime.py <scene.mp4> --shot <workdir>/shot1.txt \
        --pill "Oversized Fit=โอเวอร์ไซส์|oversize" --pill "Air Flow=ระบายอากาศ" [--final]

Every 🧑 post in 12-01/12-02 began with 2-3 hand-written ASR scripts (asr_*, pilltime_*, pillwin_*: 4-5 min a
job) doing exactly this recipe from presenter-graphics.md §2. Same pipeline as post_presenter (pcm16k -> asr ->
normalised chars), so the pill and sub clocks agree.

--pill "<pill text>=<spoken key>[|<alt key>…]": the key is the word(s) she says for that pill; add a Latin alt
when ASR may romanise a loanword (โอเวอร์ไซส์ came back as `Oversize`). Best fuzzy window per key (length
len(key)±4, SequenceMatcher ratio >= 0.6). Window = [word start - 0.1, word end + 0.3]; with --final (the scene
holding the link line) it ends by link_start - 0.2, and < 0.8 s is marked `short` (post drops it silently:
plan it as a gfx --headline instead).
An opening the prompted pass skipped (first SEG > 1 s in) is re-read without the prompt and printed first.
Prints every SEG line, then the heard chars of each pill's window, then one JSON line:
  {"pills": [{"text", "start", "end", "heard", "ratio"} | {"text", "miss": true, "best": r}], "link_start": t|null}
"""
import argparse
import difflib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

HIT = 0.6
LEAD, TAIL = 0.1, 0.3          # presenter-graphics.md §2: ~0.1 s before the word, to its end + 0.3 s
LINK_GAP, MIN_LEN = 0.2, 0.8   # auto-CTA pulls pills back to link_start - 0.2; shorter than 0.8 s = dropped
LINK_KEY = "ลิงก์"
HEAD_GAP = 1.0                 # first prompted segment later than this = re-read the head without the prompt


def best_window(chars, key):
    """chars = [(c, t0, t1)] normalised, key normalised -> (ratio, i, j) of the best fuzzy window (j inclusive),
    or (0.0, None, None). Ties go to the later window (the link line closes the scene)."""
    best = (0.0, None, None)
    if not key or not chars:
        return best
    text = "".join(c for c, _, _ in chars)
    for L in range(max(1, len(key) - 4), len(key) + 5):
        for i in range(0, len(text) - L + 1):
            r = difflib.SequenceMatcher(None, key, text[i:i + L]).ratio()
            if r >= best[0]:
                best = (r, i, i + L - 1)
    return best


def plan_pills(chars, pills, norm, final=False):
    """pills = [(text, [key, alt…])] -> (rows, link_start). Pure: unit-tested in test_pilltime.py."""
    link_start = None
    if final:
        r, i, _ = best_window(chars, norm(LINK_KEY))
        if r >= HIT:
            link_start = round(chars[i][1], 2)
    rows = []
    for text, keys in pills:
        cands = [(best_window(chars, norm(k)), k) for k in keys]
        (r, i, j), _ = max(cands, key=lambda c: c[0][0])
        if r < HIT:
            rows.append({"text": text, "miss": True, "best": round(r, 2)})
            continue
        t0, t1 = chars[i][1], chars[j][2]
        start, end = max(0.0, t0 - LEAD), t1 + TAIL
        row = {"text": text, "start": round(start, 2), "end": round(end, 2),
               "heard": "".join(c for c, _, _ in chars[i:j + 1]), "ratio": round(r, 2),
               "word": [round(t0, 2), round(t1, 2)]}
        if link_start is not None and end > link_start - LINK_GAP:
            row["end"] = round(link_start - LINK_GAP, 2)
        if row["end"] - row["start"] < MIN_LEN:
            row["short"] = "under 0.8 s by the link line: post drops it — plan a gfx --headline instead"
        rows.append(row)
    return rows, link_start


def with_head(r, head_asr, gap=HEAD_GAP):
    """Prompted whisper skips an opening it 'already read' in the prompt (yuedpao-sweatpant-2 2026-12-02: SEG from
    3.06 s, the hook said at 0.20-2.66 missing, then a hand-written probe). When the first segment starts later
    than `gap`, transcribe [0, that start] again WITHOUT the prompt and put it in front."""
    if not r["segments"] or r["segments"][0][0] <= gap:
        return r
    t = r["segments"][0][0]
    h = head_asr(t)
    segs = [(s0, min(s1, t), x) for s0, s1, x in h["segments"] if s0 < t and x]
    chars = [c for c in h["chars"] if c[1] < t]
    if not segs:
        return r
    return {"text": (h["text"] + " " + r["text"]).strip(), "segments": segs + r["segments"],
            "chars": chars + r["chars"], "head": True}


def parse_pill(s):
    if "=" not in s:
        raise SystemExit(f"--pill needs '<pill text>=<spoken key>': {s!r}")
    text, keys = s.split("=", 1)
    return text.strip(), [k.strip() for k in keys.split("|") if k.strip()]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--shot", help="shot<K>.txt: its Audio (Thai voiceover) line is the whisper prompt")
    g.add_argument("--script", help="the spoken line itself")
    ap.add_argument("--pill", action="append", default=[], required=True)
    ap.add_argument("--final", action="store_true", help="this scene holds the link line (auto-CTA rules)")
    ap.add_argument("--model", default="small")
    a = ap.parse_args(argv)
    import heavylock
    heavylock.acquire("pilltime")
    import post_presenter as pp
    script = pp.script_from_prompt(a.shot) if a.shot else a.script
    dur = pp.ffdur(a.scene, "a:0")
    r = pp.asr(pp.pcm16k(a.scene, 0.0, dur), a.model, prompt=script)
    r = with_head(r, lambda t: pp.asr(pp.pcm16k(a.scene, 0.0, t), a.model, prompt=None))
    for s0, s1, t in r["segments"]:
        print(f"SEG {s0:6.2f}-{s1:6.2f} {t}")
    rows, link = plan_pills(r["chars"], [parse_pill(p) for p in a.pill], pp.norm, a.final)
    import countcue                             # "1=หนึ่ง" "2=สอง": in counting order, no overlap (สอง is also in 200 ล้าน)
    hit = [x for x in rows if not x.get("miss")]
    fixed, notes = countcue.snap(hit, r["chars"], dur - 0.1)
    for x, y in zip(hit, fixed):
        x.update(y)
    for n in notes:
        print("COUNT " + n)
    for row in rows:
        if row.get("miss"):
            print(f"MISS {row['text']!r} (best {row['best']}) — read the SEG lines, add a |alt key as heard")
        else:
            print(f"PILL {row['text']!r} heard {row['heard']!r} {row['word'][0]:.2f}-{row['word'][1]:.2f} "
                  f"-> start {row['start']:.2f} end {row['end']:.2f}" + (" SHORT" if row.get("short") else ""))
    print(json.dumps({"pills": rows, "link_start": link}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
