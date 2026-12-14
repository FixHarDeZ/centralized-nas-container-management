#!/usr/bin/env python3
"""The ad card an editing app adds after Fix's own Flow render — found and cut from the job's copy, 0 vision.

Fix runs Omni 360p himself and scales it up on the phone in CapCut, which appends ~2 s: black, its white logo in the
middle, no sound (cear-wipes 2026-12-14: an 8 s clip came back as 10.0 s, black 8.00-9.96 s, silent from 8.00 s).
He asked that the card is always removed. The file's length decides its model and credits, so the card has to go
before anything reads the file: it was logged as a 10 s Omni render, 30 credits for an 8-credit spend.

The card comes in two shapes: silence to the end (cear-wipes), or an audio track that simply stops with the clip
(cear-leather-car 2026-12-14: sound 8.02 s, picture 10.0 s; silencedetect sees nothing there and the card went through).

A tail is cut only when the picture is dark AND the sound is gone from the same moment to the very end of the file.
A clip that only fades out, or only goes quiet, stays as it is.

  python3 adtail.py <video>        # one JSON line: {"tail": [start, end] | null, "black_end": s | null}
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

BLACK_RE = re.compile(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)")
QUIET_RE = re.compile(r"silence_start:\s*(-?[\d.]+)")
QUIET_END_RE = re.compile(r"silence_end:\s*([\d.]+)")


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


def cut(path):
    """Remove the tail from `path` in place. -> [start, end] of what went, or None (file untouched)."""
    tail = find(path)
    if not tail:
        return None
    tmp = os.path.splitext(path)[0] + ".cut.mp4"
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-t", f"{tail[0]:.3f}", "-c:v", "libx264", "-crf", "14",
                        "-preset", "medium", "-threads", "4", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", tmp],
                       capture_output=True, text=True)
    if p.returncode:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(p.stderr.strip()[-200:])
    os.replace(tmp, path)
    return tail


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps({"tail": find(sys.argv[1]), "black_end": black_end(sys.argv[1])}))
