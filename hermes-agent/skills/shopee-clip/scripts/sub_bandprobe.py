#!/usr/bin/env python3
"""Settle a sub_linecheck bands mismatch from pixels — no vision, no OCR.

Usage:
  uv run --with numpy --with pillow python sub_bandprobe.py <video> <t> [<t> ...]

For each mid-time: crop the sub band (y580-920), mask the subtitle FILL colour
(pastel yellow with yellow dominance), print the sustained lit-row clusters
(>=10 rows) and every zero-ink row in the band. Two base-glyph clusters split
by zero-ink rows = two lines (so `bands=1 want=2` is a false fail); one
sustained cluster = one line. Pass a PASSING event's mid-time in the same run:
same band structure there = the FAIL event is a false fail.
"""
import io
import subprocess
import sys

import numpy as np
from PIL import Image

CROP = "crop=720:340:0:580"  # sub band y580-920 of a 1280-tall frame


def ranges(nums):
    """[700,701,...,723,757,758] -> '700-723,757-758'"""
    out = []
    for n in nums:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ",".join(f"{a}-{b}" if a != b else str(a) for a, b in out)


def probe(video, t):
    png = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(t), "-i", video, "-vf", CROP,
         "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True, check=True).stdout
    im = np.array(Image.open(io.BytesIO(png)).convert("RGB")).astype(int)
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    mask = ((abs(r - 255) < 40) & (abs(g - 214) < 40) & (abs(b - 102) < 40)
            & ((g - b) > 70) & ((r - b) > 90))
    lit = mask.sum(axis=1) > 4
    clusters, start, gap = [], None, 0
    for i, v in enumerate(lit):
        if v:
            if start is None:
                start = i
            gap = 0
        elif start is not None:
            gap += 1
            if gap > 4:  # sub_linecheck's bands() merges gaps <= 4 px
                clusters.append((start, i - gap))
                start = None
    if start is not None:
        clusters.append((start, len(lit) - 1))
    sustained = [(a, z) for a, z in clusters if z - a >= 10]
    zeros = [i + 580 for i, v in enumerate(lit) if not v]
    print(f"t={t}: clusters={clusters} sustained={sustained}")
    print(f"  zero-ink rows abs-y: {ranges(zeros)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for ts in sys.argv[2:]:
        probe(sys.argv[1], float(ts))
