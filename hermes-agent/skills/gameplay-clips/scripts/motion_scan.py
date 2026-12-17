#!/usr/bin/env python3
"""Per-step luma + frame-difference probe for ONE footage source.

Run:  uv run --with pillow python motion_scan.py SRC [DUR] [--step 0.5]

Why it exists: windows.py prints motion/luma only for the windows it ACCEPTS, so a
source it refused (a device date covering the whole runtime, a whole-file text span,
a STOP line) comes back with no numbers at all - and a contact-sheet read mislabels
static vs moving (it has called a moving frame STATIC and a frozen frame MOVING on the
same sheet). This prints exactly what hand-built window bounds need:

  luma   mean of the frame, downscaled grayscale - windows.py treats < 25 as dark
  motion mean |delta| between the previous frame and this one at the chosen step
         0.0-0.1 = frozen (a held frame / a still card), ~3+ = real movement

It then prints the moving spans (motion at or above --floor) so a window can be cut
from pixels instead of guessed. Stdlib + Pillow only (the sandbox has no numpy).
"""
import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageStat

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("dur", nargs="?", type=float,
                help="seconds to scan; default = ffprobe of the whole file")
ap.add_argument("--step", type=float, default=0.5, help="sample interval, s")
ap.add_argument("--floor", type=float, default=1.0,
                help="mean |delta| at or above this counts as moving")
ap.add_argument("--w", type=int, default=160, help="probe width, px")
args = ap.parse_args()

if not os.path.exists(args.src):
    sys.exit("no such file: " + args.src)

dur = args.dur
if dur is None:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", args.src], capture_output=True, text=True)
    try:
        dur = float(out.stdout.strip())
    except ValueError:
        sys.exit("cannot read duration - pass DUR explicitly")

n = int(dur / args.step) + 1
frames, times, tmp = [], [], tempfile.mkdtemp(prefix="motion_scan_")
for i in range(n):
    t = min(i * args.step, max(0.0, dur - 0.04))
    png = os.path.join(tmp, "%05d.png" % i)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % t, "-i", args.src,
                    "-frames:v", "1", png], check=True)
    im = Image.open(png).convert("L")
    frames.append(im.resize((args.w, max(1, int(im.height * args.w / im.width)))))
    times.append(t)

lumas = [ImageStat.Stat(f).mean[0] for f in frames]
motion = [0.0] + [ImageStat.Stat(ImageChops.difference(a, b)).mean[0]
                  for a, b in zip(frames, frames[1:])]
print("src=%s dur=%.1fs step=%.2fs samples=%d" % (args.src, dur, args.step, n))
print("luma min=%.1f mean=%.1f   motion max=%.2f" %
      (min(lumas), sum(lumas) / len(lumas), max(motion)))
for i, t in enumerate(times):
    print("  %6.2f  luma=%6.1f  motion=%6.2f%s" %
          (t, lumas[i], motion[i], "" if motion[i] >= args.floor else "  (frozen)"))

spans, start = [], None
for i, m in enumerate(motion):
    if m >= args.floor and start is None:
        start = times[i]
    elif m < args.floor and start is not None:
        spans.append((start, times[i]))
        start = None
if start is not None:
    spans.append((start, times[-1]))
print("moving spans: " + (", ".join("%.2f-%.2f" % s for s in spans) or "none"))
