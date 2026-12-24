#!/usr/bin/env python3
"""The ring of squares: a picture opens from one point over the one before it.

Two users: insert3d.py (the 3D insert opens from the product, Fix 2026-12-24 «ใส่วงแหวนตอนเข้าท่อน 3D ได้เลย») and product_build.py, ✋ / 📦
(Fix 2026-12-24 «ใส่วงแหวนกับคลิปอื่นช่วงกดปุ่มเห็นผลด้วยเลย»). There the press and its result sit in ONE Flow take (hanze-uv35: finger on the
panel, purple light), so nothing is cut: from the press on, the picture outside the ring stays as it was and the live take shows
inside it. Same frames, same length, same sound.

  python3 ring.py find shot1_raw.mp4      the press -> visible result of a shot, by vision (2 free calls, cached beside it), or "event": false

The idea and the numbers are `Front` in cinetic's fx.py (MIT, assets/insert3d/LICENSE-cinetic.txt). The mask is 45x80 cells: plain Python.
"""
import base64
import json
import math
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SECS, CELL, INK = 0.53, 16, "0x5BD6FF"
SOFT, WIDTH, JITTER = 0.02, 0.03, 0.06
W, H = 720, 1280


class Stop(Exception):
    pass


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, **{"timeout": 90, **kw})     # ffmpeg takes a "q" on stdin as quit
    if r.returncode:
        raise Stop(f"{os.path.basename(cmd[0])} failed ({r.returncode}): {r.stderr.decode(errors='replace').strip()[-300:]}")
    return r.stdout


def masks(at, n):
    """n frames of (cover, rim), each 45x80 bytes: cover = where the new picture already shows, rim = the coloured edge.
    Frame 0 is all old, frame n-1 all new."""
    cols, rows, rnd = W // CELL, H // CELL, random.Random(7)
    order = [math.hypot((x + .5) * CELL - at[0], (y + .5) * CELL - at[1]) for y in range(rows) for x in range(cols)]
    lo, span = min(order), max(order) - min(order)
    order = [((v - lo) / span + rnd.uniform(0, 2 * JITTER)) / (1 + 2 * JITTER) for v in order]

    def smooth(x):
        x = min(1.0, max(0.0, x))
        return round(255 * x * x * (3 - 2 * x))
    out = []
    for i in range(n):
        t = i / (n - 1)
        if t in (0, 1):
            out.append((bytes([255 * int(t)]) * len(order), bytes(len(order))))
            continue
        edge = (1 + 2 * WIDTH) * t - WIDTH
        out.append((bytes(smooth(.5 + (edge - v) / SOFT) for v in order), bytes(smooth(1 - abs(edge - v) / WIDTH) for v in order)))
    return out


def mask_files(d, frames, fps):
    """The masks as two raw grey files in `d` -> their ffmpeg inputs."""
    args = []
    for k, name in enumerate(("cover", "rim")):
        path = os.path.join(d, f"ring_{name}.gray")
        with open(path, "wb") as f:
            f.write(b"".join(x[k] for x in frames))
        args += ["-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W // CELL}x{H // CELL}", "-r", str(fps), "-i", path]
    return args


def graph(old, new, cover, rim, out, m, fps):
    """Filter text: m frames of `new` opening over m frames of `old` (labels, both 720x1280 yuv420p at `fps`)."""
    big = f"scale={W}:{H}:flags=neighbor,format=gray"
    return (f"[{cover}]{big}[r_c];[{rim}]{big}[r_r];[{new}][r_c]alphamerge[r_n];[{old}][r_n]overlay=format=yuv420[r_a];"
            f"color=c={INK}:s={W}x{H}:r={fps},trim=end_frame={m},format=yuv420p[r_k];[r_k][r_r]alphamerge[r_i];[r_a][r_i]overlay=format=yuv420,"
            f"setsar=1,format=yuv420p,setpts=N/({fps})/TB[{out}]")


def frames_in(path):
    return int(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", path]))


def sheet(video, first, n, dst):
    pick = "+".join(f"eq(n,{first + round(n * x)})" for x in (0.15, 0.35, 0.6, 0.85))
    sh(["ffmpeg", "-y", "-v", "error", "-i", video, "-vf", f"select='{pick}',scale=360:-2,tile=4x1", "-frames:v", "1", "-fps_mode", "vfr", dst])


# ---------------------------------------------------------------- a press and its result inside one take
def press(video, t, at, out):
    """`video` with the ring opening at second t from `at`: outside it the last frame before the result, inside it the take going on.
    Frame count and sound stay the same."""
    rate, dur = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate:format=duration", "-of", "csv=p=0",
                    video]).decode().split()
    a, b = (rate.strip(",").split("/") + ["1"])[:2]
    fps, total = f"{a}/{b}", frames_in(video)
    n, s = round(SECS * int(a) / int(b)), int(round(t * int(a) / int(b), 3))
    if s < 1 or s + n > total - 2:
        raise Stop(f"the press at {t:.2f} s is too near the edge of the shot ({float(dur):.1f} s)")
    d, tmp = os.path.dirname(out), out + ".tmp.mp4"
    sh(["ffmpeg", "-y", "-v", "error", "-i", video, *mask_files(d, masks(at, n), fps), "-filter_complex",
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p,split=4[p0][p1][p2][p3];"
        f"[p0]trim=end_frame={s},setpts=N/({fps})/TB[pre];[p1]trim=start_frame={s}:end_frame={s + n},setpts=N/({fps})/TB[new];"
        f"[p2]trim=start_frame={s}:end_frame={s + 1},setpts=N/({fps})/TB,loop=loop={n - 1}:size=1:start=0,setpts=N/({fps})/TB[old];"
        f"[p3]trim=start_frame={s + n},setpts=N/({fps})/TB[rest];" + graph("old", "new", "1:v", "2:v", "mid", n, fps) +
        ";[pre][mid][rest]concat=n=3:v=1:a=0[v]", "-map", "[v]", "-map", "0:a?", "-r", fps, "-c:v", "libx264", "-preset", "fast", "-crf", "13",
        "-threads", "3", "-c:a", "copy", tmp])
    if (got := frames_in(tmp)) != total:
        raise Stop(f"the ring came out {got} frames, the shot has {total}")
    sheet(tmp, s, n, os.path.join(d, "ring.jpg"))
    os.replace(tmp, out)
    return out


ASK = """{n} frames of one product video, in time order. Look for ONE event: a finger presses / flips / taps / turns a button, switch, lever or remote of \
the product, and right after that the product visibly switches on or changes (a light comes on, a screen lights up, water starts). First say in one short \
sentence each what is lit / running in the first frame, in the middle frame and in the last frame. Then a last line of JSON: {{"event": true|false, \
"before": <number of the last frame still off>, "after": <number of the first frame clearly on>, "kind": "light"|"screen"|"water"|"other", \
"what": "<what changed>"}}. event is false when nothing visibly changes after a press, when it was already on from the first frame, or when only the \
camera or the hands move."""
ASK_WHEN = """{n} frames of one product video, very close in time. {what}. Answer with one line of JSON only: {{"on": <number of the first frame where \
that has started>, "finger": [x, y] of the fingertip on the button (0-1000 of the frame's width and height) in the last frame where it touches it, or null}}"""
KINDS = ("light", "screen", "water")     # a frother that starts to spin looks the same on both sides of the ring
PRESS_RE = re.compile(r"\b(?:press(?:es|ing)?|taps?|flips?|toggles?|switch(?:es)?\s+(?:it\s+)?on|turns?\s+(?:it\s+)?on|lever)\b|กดปุ่ม|แตะปุ่ม|เปิดสวิตช์|เปิดเครื่อง", re.I)
FRAMES, FIND_S = 12, 75


def vision(text, images, timeout):
    import urllib.request

    import autogfx
    parts = [{"type": "text", "text": text}]
    for i, b in enumerate(images):
        parts += [{"type": "text", "text": f"frame {i}"},
                  {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(b).decode()}}]
    body = {"model": autogfx.VISION_MODEL, "messages": [{"role": "user", "content": parts}], "temperature": 0, "thinking": {"type": "disabled"}}
    req = urllib.request.Request(autogfx.VISION_URL, json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + autogfx.vision_key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def last_json(text):
    try:
        return json.loads(re.findall(r"\{[^{}]*\}", (text or "").replace("\n", " "))[-1])
    except (IndexError, ValueError):
        raise Stop(f"no JSON in the vision answer: {(text or '')[-120:]!r}") from None


def grab(video, t):
    return sh(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=300:-2", "-f", "image2", "-c:v", "mjpeg", "-q:v", "4", "-"])


def find(video, call=None):
    """-> {"event": True, "t", "at", "what"} or {"event": False, "why"}. t = the last frame before the result shows. A sure answer is cached."""
    call, path = call or vision, os.path.splitext(video)[0] + ".press.json"
    size, began = os.path.getsize(video), time.time()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            seen = json.load(f)
        if seen.get("size") == size:
            return seen
    left = lambda: max(5, FIND_S - (time.time() - began))
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]))
    ts = [dur * (i + .5) / FRAMES for i in range(FRAMES)]
    a = last_json(call(ASK.format(n=FRAMES), [grab(video, t) for t in ts], left()))
    what, b, c = str(a.get("what") or "")[:120], a.get("before"), a.get("after")
    if a.get("event") is not True or a.get("kind") not in KINDS:
        got = {"event": False, "why": what or "no press with a visible result"}
    elif not all(type(x) is int and 0 <= x < FRAMES for x in (b, c)) or b >= c:
        raise Stop(f"the vision answer has no usable frames ({b} -> {c})")
    else:
        us = [ts[b] + (ts[c] - ts[b]) * i / (FRAMES - 1) for i in range(FRAMES)]
        w = last_json(call(ASK_WHEN.format(n=FRAMES, what=what), [grab(video, t) for t in us], left()))
        on, tip = w.get("on"), w.get("finger")
        if type(on) is not int or not 1 <= on < FRAMES:
            got = {"event": False, "why": f"{what}: the moment it starts is not clear"}
        elif not (isinstance(tip, list) and len(tip) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in tip)):
            got = {"event": False, "why": f"{what}: no fingertip on the button"}
        else:
            got = {"event": True, "t": round(us[on - 1], 3), "at": [round(tip[0] * W / 1000), round(tip[1] * H / 1000)], "what": what}
    got["size"] = size
    with open(path, "w", encoding="utf-8") as f:
        json.dump(got, f, ensure_ascii=False)
    return got


def prompt_of(shot):
    """shot1_raw.mp4 -> the text of shot1.txt beside it, '' when there is none."""
    m = re.match(r"(shot\d+)", os.path.basename(shot))
    path = os.path.join(os.path.dirname(shot), m.group(1) + ".txt") if m else ""
    if not path or not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def plan_ring(shots, want, wd):
    """The ring of a ✋ / 📦 build -> ({"shot": index, "t", "at", "what", "file"} | None, note). `want` = plan.json "ring": None = look for a
    press with a visible result in every shot whose prompt has one, first hit wins; {"shot": 1, "t": s, "at": [x, y]} = that one; False = none.
    Never raises: the clip does not wait for its ring."""
    if want is False:
        return None, ""
    why = ""
    try:
        if want:
            k = int(want["shot"]) - 1
            if not 0 <= k < len(shots):
                raise Stop(f"\"ring\" names shot {k + 1}, the plan has {len(shots)}")
            hits = [(k, {"t": float(want["t"]), "at": [float(v) for v in want["at"]][:2], "what": want.get("what", "")})]
        else:
            hits = []
            for k, s in enumerate(shots):
                if PRESS_RE.search(prompt_of(s)):
                    try:
                        if (got := find(s))["event"]:
                            hits = [(k, got)]
                            break
                    except (Stop, OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as e:
                        why = f"ring: shot {k + 1} not read ({str(e)[:140]}), built without it"
        for k, h in hits:
            out = os.path.join(wd, f"shot{k + 1}_ring.mp4")
            press(shots[k], h["t"], h["at"], out)
            return {"shot": k, "t": h["t"], "at": h["at"], "what": h["what"], "file": out}, ""
    except (Stop, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        why = f"ring: not drawn ({str(e)[:160]}), built without it"
    return None, why


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "find":
        sys.exit(__doc__)
    print(json.dumps(find(os.path.abspath(sys.argv[2])), ensure_ascii=False))
