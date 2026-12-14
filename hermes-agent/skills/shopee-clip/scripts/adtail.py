#!/usr/bin/env python3
"""What an editing app does to Fix's own Flow render — its ad card and its repeated frames — undone on the job's copy, 0 vision.

Fix runs Omni 360p himself and scales it up on the phone in CapCut, which appends ~2 s: black, its white logo in the
middle, no sound (cear-wipes 2026-12-14: an 8 s clip came back as 10.0 s, black 8.00-9.96 s, silent from 8.00 s).
He asked that the card is always removed. The file's length decides its model and credits, so the card has to go
before anything reads the file: it was logged as a 10 s Omni render, 30 credits for an 8-credit spend.

The card comes in two shapes: silence to the end (cear-wipes), or an audio track that simply stops with the clip
(cear-leather-car 2026-12-14: sound 8.02 s, picture 10.0 s; silencedetect sees nothing there and the card went through).

A tail is cut only when the picture is dark AND the sound is gone from the same moment to the very end of the file.
A clip that only fades out, or only goes quiet, stays as it is.

Copies: Flow renders 24 fps, CapCut exports 30 (or 25) by showing some frames twice. The post then samples 24 of those
blindly, so copies stay and real frames go: 46 of 188 frames in shopee-i7-14700's final, 31 of 140 in cear-leather-car's
(2026-12-14, Fix: "360p ชัดกว่าอีก"). The copies come every 4 to 6 frames, not on a beat (ffmpeg's `decimate` left 13 of 46),
so each one is found by its picture and dropped; a file that really was filmed at 30 fps stays as it is.

  python3 adtail.py <video>        # one JSON line: {"tail": [start, end] | null, "black_end": s | null, "copies": n}
"""
import json
import os
import re
import subprocess
import sys

PIC_TH = 0.90         # share of dark pixels: the logo card leaves ~4% of the frame white
PIX_TH = 0.10
BLACK_MIN = 0.5       # s; a fade-out of the clip itself is shorter
END_SLACK = 0.25      # the black may stop a few frames before the file does (9.96 of 10.00)
QUIET_DB = -40
QUIET_SLACK = 0.35    # the sound may stop a little after the picture (a word's decay under the cut)
KEEP_MIN = 3.0        # never cut a clip down to less than a Flow shot
FLOW_FPS = 24
COPY_RATIO = 0.25     # a copy changes less than this share of what the frames around it change
COPIES_MIN = 0.6      # share of the surplus frames that must be copies
STILL = 0.1           # grey levels; where nothing moves a copy cannot be told from a frame
DRIFT = 2.0           # frames the picture may run ahead of / behind its sound while copies go

BLACK_RE = re.compile(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)")
QUIET_RE = re.compile(r"silence_start:\s*(-?[\d.]+)")
QUIET_END_RE = re.compile(r"silence_end:\s*([\d.]+)")
DIFF_RE = re.compile(r"signalstats\.YAVG=([\d.]+)")


def duration(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,duration", "-of",
                        "json", path], capture_output=True, text=True)
    d = json.loads(p.stdout or "{}")
    v = [s.get("duration") for s in d.get("streams") or [] if s.get("codec_type") == "video"]
    audio = any(s.get("codec_type") == "audio" for s in d.get("streams") or [])
    return float((v and v[0]) or (d.get("format") or {}).get("duration") or 0), audio


def audio_len(path):
    """Seconds the sound track really lasts (last packet), or None."""
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "packet=pts_time,duration_time",
                        "-of", "json", path], capture_output=True, text=True)
    pk = [x for x in json.loads(p.stdout or "{}").get("packets") or [] if x.get("pts_time")]
    return float(pk[-1]["pts_time"]) + float(pk[-1].get("duration_time") or 0) if pk else None


def black_end(path, dur=None, min_s=0.2):
    """Start (s) of the dark stretch the video ends on, or None."""
    dur = dur or duration(path)[0]
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-vf",
                        f"blackdetect=d={min_s}:pic_th={PIC_TH}:pix_th={PIX_TH}", "-f", "null", "-"],
                       capture_output=True, text=True)
    spans = [(float(a), float(b)) for a, b in BLACK_RE.findall(p.stderr)]
    return round(spans[-1][0], 3) if spans and dur - spans[-1][1] <= END_SLACK else None


def quiet_end(path):
    """Start (s) of the silence the file ends on (a track that stops early is silent from there), or None."""
    dur, heard = duration(path)[0], audio_len(path)
    if heard is None:
        return 0.0
    stops = heard if dur - heard > END_SLACK else None
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                        f"silencedetect=noise={QUIET_DB}dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True)
    starts, ends = QUIET_RE.findall(p.stderr), [float(x) for x in QUIET_END_RE.findall(p.stderr)]
    if not starts:
        return stops
    # ffmpeg 5+ closes the last silence at the end of the file, older ones leave it open
    if len(ends) >= len(starts) and min(dur, heard) - ends[-1] > END_SLACK:
        return stops
    return max(0.0, float(starts[-1]))


def find(path):
    """[start, end] of the dark + silent tail, or None."""
    dur, audio = duration(path)
    b = black_end(path, dur, BLACK_MIN)
    if b is None or b < KEEP_MIN:
        return None
    if audio:
        q = quiet_end(path)
        if q is None or q > b + QUIET_SLACK:
            return None
    return [b, round(dur, 3)]


def fps(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of",
                        "csv=p=0", path], capture_output=True, text=True)
    n, _, d = p.stdout.strip().strip(",").partition("/")
    return float(n or 0) / (float(d or 1) or 1)


def surplus(d, rate):
    """Frame numbers to drop so `rate` fps becomes 24: the ones that change least from the frame before them, never more
    than DRIFT frames away from an even spread (lips stay on the voice). d[i] = change of frame i, frame 0 stays."""
    share = 1 - FLOW_FPS / rate
    best = {0: (0.0, ())}                      # frames dropped so far -> (change lost, linked list of them)
    for i, x in enumerate(d):
        nxt = {}
        for n, (cost, gone) in best.items():
            for m, c, g in ((n, cost, gone), (n + 1, cost + x, (i, gone))):
                if (i or m == n) and abs(m - (i + 1) * share) <= DRIFT and (m not in nxt or c < nxt[m][0]):
                    nxt[m] = (c, g)
        best = nxt
    want = round(len(d) * share)
    gone, out = best[min(best, key=lambda n: abs(n - want))][1], []
    while gone:
        out.append(gone[0]); gone = gone[1]
    return out[::-1]


def any_of(frames):
    """ffmpeg expression true on these frame numbers; a tree, because a flat sum of 100+ terms is refused."""
    if len(frames) == 1:
        return f"eq(n,{frames[0]})"
    half = len(frames) // 2
    return f"({any_of(frames[:half])}+{any_of(frames[half:])})"


def copies(path, end=None):
    """Frame numbers an export added to a 24 fps clip ([] = none, or a clip that really is faster)."""
    rate = fps(path)
    if not FLOW_FPS + 0.5 < rate < 61:
        return []
    p = subprocess.run(["ffmpeg", "-v", "error", *(["-t", f"{end:.3f}"] if end else []), "-i", path, "-an", "-vf",
                        "scale=360:-2,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                        "-f", "null", "-"], capture_output=True, text=True)
    d = [0.0] + [float(x) for x in DIFF_RE.findall(p.stdout)]
    if len(d) < rate:
        return []
    drop = surplus(d, rate)
    gone, told, same = set(drop), 0, 0
    for i in drop:
        near = sorted(d[n] for n in range(max(1, i - 5), min(len(d), i + 6)) if n not in gone)
        mid = near[len(near) // 2] if near else 0
        if mid > STILL:
            told += 1; same += d[i] < COPY_RATIO * mid
    return drop if told and same >= COPIES_MIN * told else []


def clean(path):
    """Undo the editor's export on `path` in place, in one encode. -> (tail [start, end] | None, copies dropped);
    (None, 0) = file untouched."""
    tail = find(path)
    drop = copies(path, tail and tail[0])
    if not tail and not drop:
        return None, 0
    vf = f"select='not({any_of(drop)})',setpts=STARTPTS+N/{FLOW_FPS}/TB,fps={FLOW_FPS}" if drop else ""
    tmp = os.path.splitext(path)[0] + ".cut.mp4"
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", *(["-t", f"{tail[0]:.3f}"] if tail else []), "-i", path,
                        *(["-vf", vf] if vf else []), "-c:v", "libx264", "-crf", "14",
                        "-preset", "medium", "-threads", "4", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", tmp],
                       capture_output=True, text=True)
    if p.returncode:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(p.stderr.strip()[-200:])
    os.replace(tmp, path)
    return tail, len(drop)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps({"tail": find(sys.argv[1]), "black_end": black_end(sys.argv[1]),
                      "copies": len(copies(sys.argv[1]))}))
