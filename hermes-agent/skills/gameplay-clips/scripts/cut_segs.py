#!/usr/bin/env python3
"""cut_segs.py — cut a 🎬 product-footage plan's segs to 9:16 shots + the music bed, and keep the recipe.

Run (from the clip workdir):
  python <skill>/scripts/cut_segs.py segs.json [--prefix shot]
  -> shot1.mp4 … shotN.mp4, segs.json rewritten with what was cut (dur, bed_offset, layout, file, recipe),
     and the "shots" + "xfade" lines to paste into the product_build plan.

segs.json:
{
  "bed": "music_bed.m4a",          # ONE music-only track, sliced at a running offset (product-footage step 8)
  "xfade": 0.25,                   # = product_build's xfade: the bed offsets assume it
  "fps": 30,
  "segs": [{"src": "hqc.mp4", "in": 0.6, "out": 3.0}, {"src": "src_RS2cQ8Tauag.mp4", "in": 5.4, "out": 7.8}]
}

Why (huawei-freeclip2s-2 2026-12-04): reusing the 11-24 job's footage, Hermes spent ~30 min matching the old
shots' pixels to find "the band recipe" (band y, blur, brightness, cover-fit vs stretch) and then cut 8 shots by
hand. The recipe is fixed, so it lives here:
  * portrait source  -> scale to cover 720x1280, centre crop;
  * landscape source -> the picture scaled to 720 wide as a band at y=BAND_Y over its own cover-fit copy,
    boxblur 24:2 + eq brightness -0.12 (the old shots match this at mad ~3; the pill band 186-262 and the
    subtitle band 700-835 stay clear for a 16:9 band 280-685);
  * audio: the bed from offset sum(d_j - xfade) for shot k, so acrossfade blends the same musical moment.
The segs.json left in the workdir is the record: a later job on the same product copies it with the sources
and edits it — never re-derive a layout from an old clip's pixels.
"""
import argparse
import json
import os
import subprocess
import sys

W, H = 720, 1280
BAND_Y = 280
BLUR = "boxblur=24:2,eq=brightness=-0.12"
RECIPE = f"band{BAND_Y}-coverblur24-b-0.12"


def frame_dur(a, b, fps):
    """Seg length snapped to whole frames."""
    return round(round((b - a) * fps) / fps, 4)


def bed_offsets(durs, xfade):
    """Bed start of each shot: sum of (d_j - xfade) for the shots before it."""
    out, t = [], 0.0
    for d in durs:
        out.append(round(t, 4))
        t += d - xfade
    return out


def footage(durs, xfade):
    return round(sum(durs) - xfade * max(len(durs) - 1, 0), 4)


def layout(w, h):
    return "portrait" if h > w else "band"


def video_filter(w, h, fps):
    if layout(w, h) == "portrait":
        return (f"[0:v]fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v]")
    return (f"[0:v]fps={fps},split[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{BLUR}[bg];"
            f"[b]scale={W}:-2[fg];[bg][fg]overlay=(W-w)/2:{BAND_Y},setsar=1[v]")


def check(plan, probe):
    """-> list of problems (empty = cut). probe(path) -> (w, h, dur) or None."""
    probs = []
    segs = plan.get("segs") or []
    if not segs:
        probs.append("no segs")
    if not plan.get("bed"):
        probs.append('no "bed": one music-only track for every shot (product-footage step 8)')
    xf = plan.get("xfade")
    if not isinstance(xf, (int, float)) or not 0 <= xf < 1:
        probs.append('"xfade" must be the product_build xfade (0.25)')
        xf = 0.25
    fps = plan.get("fps", 30)
    durs = []
    for k, s in enumerate(segs, 1):
        p = probe(s.get("src", ""))
        if p is None:
            probs.append(f"seg {k}: {s.get('src')!r} not found / no video")
            continue
        a, b = float(s.get("in", -1)), float(s.get("out", -1))
        if not 0 <= a < b <= p[2] + 0.05:
            probs.append(f"seg {k}: in {a} / out {b} outside {s['src']} (0-{p[2]:.2f})")
            continue
        d = frame_dur(a, b, fps)
        if d <= xf:
            probs.append(f"seg {k}: {d} s is not longer than the {xf} s crossfade")
        durs.append(d)
    if plan.get("bed") and len(durs) == len(segs) and durs:
        bp = probe(plan["bed"], audio=True)
        need = bed_offsets(durs, xf)[-1] + durs[-1]
        if bp is None:
            probs.append(f"bed {plan['bed']!r} not found")
        elif bp[2] + 0.01 < need:
            probs.append(f"bed {plan['bed']} is {bp[2]:.2f} s, the shots need {need:.2f} s: the last shot's audio would "
                         "truncate — a longer bed, or a crossfade loop of it (product-footage step 8)")
    return probs


def ffprobe(path, audio=False):
    if not path or not os.path.exists(path):
        return None
    sel = "a:0" if audio else "v:0"
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", path], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
        dur = float(j["format"]["duration"])
        st = (j.get("streams") or [{}])[0]
        if not j.get("streams"):
            return None
        return (st.get("width", 0), st.get("height", 0), dur)
    except (ValueError, KeyError, IndexError):
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--prefix", default="shot")
    a = ap.parse_args(argv)
    wd = os.path.dirname(os.path.abspath(a.plan))
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)

    def probe(p, audio=False):
        return ffprobe(p if os.path.isabs(p) else os.path.join(wd, p), audio)

    probs = check(plan, probe)
    if probs:
        sys.exit("cut_segs: nothing cut —\n  " + "\n  ".join(probs))
    xf, fps = plan["xfade"], plan.get("fps", 30)
    durs = [frame_dur(float(s["in"]), float(s["out"]), fps) for s in plan["segs"]]
    offs = bed_offsets(durs, xf)
    bed = plan["bed"] if os.path.isabs(plan["bed"]) else os.path.join(wd, plan["bed"])
    files = []
    for k, (s, d, off) in enumerate(zip(plan["segs"], durs, offs), 1):
        src = s["src"] if os.path.isabs(s["src"]) else os.path.join(wd, s["src"])
        w, h, _ = probe(src)
        out = f"{a.prefix}{k}.mp4"
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{float(s['in']):.4f}", "-t", f"{d:.4f}", "-i", src,
               "-ss", f"{off:.4f}", "-t", f"{d:.4f}", "-i", bed,
               "-filter_complex", video_filter(w, h, fps), "-map", "[v]", "-map", "1:a",
               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps),
               "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{d:.4f}", os.path.join(wd, out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"cut_segs: seg {k} failed: {r.stderr[-800:]}")
        s.update({"dur": d, "bed_offset": off, "layout": layout(w, h), "file": out})
        files.append(out)
        print(f"{out}  {s['src']} {float(s['in']):.2f}-{float(s['out']):.2f}  {d:.3f}s  {layout(w, h)}  bed@{off:.3f}")
    plan.update({"recipe": RECIPE, "footage": footage(durs, xf), "shots": files})
    with open(a.plan, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print(f"footage {plan['footage']:.3f} s (xfade {xf}) · last shot starts {footage(durs[:-1], xf) - xf if len(durs) > 1 else 0:.3f} s")
    print(f'product_build plan: "shots": {json.dumps(files)}, "xfade": {xf}  (segs.json = this job\'s recipe record)')
    return 0


if __name__ == "__main__":
    sys.exit(main())
