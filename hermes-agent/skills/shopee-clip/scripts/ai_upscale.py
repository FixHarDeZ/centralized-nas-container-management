#!/usr/bin/env python3
"""A raw Omni 360p clip (360x640) -> a sharper 720x1280, on the NAS, 0 credits, ~28 min for 8 s.

Fix renders in his own Google account, so Flow's `720p Upscaled` copy is out of IU's reach when he sends the 360p file. Picked
on his own clips (2026-12-15): half Real-ESRGAN x4v3, half today's lanczos + sharpening. The model alone paints the skin, small
models show no gain. It sharpens, it does not repair small print.

  ai_upscale.py start <raw360.mp4> <out.mp4>   # writes the plain 720p to <out> at once, then works in the background
  ai_upscale.py wait  <out.mp4> [--max 3600]   # returns when it is over (run it with background + notify_on_complete)
  ai_upscale.py state <out.mp4>                # one JSON line
  ai_upscale.py skip  <out.mp4>                # stop: the plain 720p stays

<out> is a usable clip from the first second: the AI file replaces it in one rename, only when it is whole. Any failure (killed, out
of memory, too slow) leaves the plain one. One clip is worked on at a time. The worker is the first process the kernel kills when the
container runs out of its 4 GB, and runs at the lowest priority. `clipjob.py ingest` starts it, `assemble-check` waits for it.
"""
import fcntl
import json
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(os.path.dirname(HERE), "models", "realesr-general-x4v3.onnx")
LOCK = os.environ.get("AI_UPSCALE_LOCK", "/opt/data/clips/ai-upscale.lock")
LOG = os.environ.get("AI_UPSCALE_LOG", "/opt/data/clips/logs/ai-upscale.log")
DEPS = ["--with", "onnxruntime==1.32.0", "--with", "numpy==2.5.5"]
SHARE = 0.5             # of the AI picture in the mix
THREADS = 4             # 8 is no faster on the NAS (4 cores)
S_PER_FRAME = 8.7       # NAS, a whole 192-frame clip 2026-12-15 (27.8 min); only the first estimate, then the clip's own pace
MAX_S = 60 * 60         # work time of one clip
STALE_S = 180           # no sign of life this long and no process = dead (a gateway restart kills the worker)
STUCK_S = 15 * 60       # no sign of life this long = dead even when the process id lives (a reused id, a hung worker)
OPEN = ("queued", "running")


def sidecar(dst):
    return dst + ".ai.json"


def read(dst):
    try:
        with open(sidecar(dst), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write(dst, **kw):
    st = {**(read(dst) or {}), **kw, "beat": time.time()}
    tmp = f"{sidecar(dst)}.{os.getpid()}.tmp"
    if st.get("state") not in OPEN and not st.get("ended"):
        st["ended"] = st["beat"]
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, sidecar(dst))
    return st


def alive(st):
    """Does the worker's process group still exist? On a busy NAS one frame of a nice-19 worker can take minutes."""
    try:
        os.killpg(st["pgid"], 0)
        return True
    except PermissionError:
        return True
    except (KeyError, TypeError, OSError):
        return False


def state(dst):
    """-> the job's state with `left_min`, a dead worker turned into `failed`. None = never started."""
    st = read(dst)
    quiet = time.time() - st["beat"] if st else 0
    if st and st["state"] in OPEN and quiet > STALE_S and (quiet > STUCK_S or not alive(st)):
        st = write(dst, state="failed", why="the worker died")
    if st and st["state"] in OPEN:
        pace = st.get("pace") or S_PER_FRAME
        st["left_min"] = max(1, round((st["frames"] - st.get("done", 0)) * pace / 60))
    return st


def frames_of(path):
    """(frames, fps as text) of a video."""
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=avg_frame_rate,nb_read_packets", "-of", "json", path], capture_output=True, text=True)
    s = (json.loads(p.stdout or "{}").get("streams") or [{}])[0]
    return int(s.get("nb_read_packets") or 0), s.get("avg_frame_rate") or "24/1"


def start(raw, dst):
    """Plain 720p at `dst` now, the AI one later. -> the state (`failed` = it could not start, the plain one stays)."""
    import shutil

    import clipjob
    if not clipjob.is_360(raw):
        raise SystemExit(f"{raw} is not a 360x640 file: nothing to scale")
    if os.path.abspath(raw) == os.path.abspath(dst):
        raise SystemExit("give the output its own name: the raw file is the source")
    skip(dst)
    shutil.copy2(raw, dst)
    clipjob.upscale_360(dst)
    return spawn(raw, dst)


def spawn(raw, dst):
    _drop(sidecar(dst))
    n, rate = frames_of(raw)
    write(dst, state="queued", raw=os.path.abspath(raw), frames=n, rate=rate, done=0, pid=None, pace=None, why=None,
          asked=time.time())
    try:
        if not os.path.exists(MODEL):
            raise OSError("model file missing")
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as out:
            p = subprocess.Popen(["nice", "-n", "19", "uv", "run", "-q", "--no-project", *DEPS, "python",
                                  os.path.abspath(__file__), "work", dst], stdin=subprocess.DEVNULL, stdout=out,
                                 stderr=subprocess.STDOUT, start_new_session=True, close_fds=True, cwd="/")
        write(dst, pgid=p.pid)
    except OSError as e:
        write(dst, state="failed", why=str(e)[:200])
    return state(dst)


def skip(dst, why="skipped"):
    """Stop the work on `dst`. -> True when something was running."""
    st = state(dst)
    if not st or st["state"] not in OPEN:
        return False
    write(dst, state="skipped", why=why)
    try:
        os.killpg(st["pgid"], signal.SIGTERM)
    except (KeyError, TypeError, OSError):
        pass
    time.sleep(0.3)
    write(dst, state="skipped", why=why)         # a line the worker wrote while it was being stopped must not win
    _drop(part(dst))
    return True


def part(dst):
    return dst + ".ai.part.mp4"


def _drop(path):
    if os.path.exists(path):
        os.remove(path)


def wait(dst, max_s=3600):
    end = time.time() + max_s
    while True:
        st = state(dst)
        if not st or st["state"] not in OPEN or time.time() > end:
            return st
        time.sleep(5)


def encoder(raw, rate, out):
    """ffmpeg: AI frames (1440x2560) on stdin + the raw file -> the mix at 720x1280 with the raw file's sound."""
    fc = ("[0]scale=720:1280:flags=lanczos,format=gbrp[a];"
          f"[1]fps={rate},scale=720:1280:flags=lanczos,unsharp=5:5:0.6,format=gbrp[b];"
          f"[a][b]blend=all_expr='A*{SHARE}+B*{1 - SHARE}':shortest=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]")
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1440x2560", "-r", rate,
                             "-i", "-", "-i", raw, "-filter_complex", fc, "-map", "[v]", "-map", "1:a?", "-c:v", "libx264",
                             "-crf", "14", "-preset", "medium", "-threads", "2", "-c:a", "copy", out], stdin=subprocess.PIPE)


def model():
    """-> f(360x640 rgb uint8 array) -> 1440x2560 rgb uint8 array."""
    import numpy as np
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = THREADS
    s = ort.InferenceSession(MODEL, so, providers=["CPUExecutionProvider"])
    name = s.get_inputs()[0].name

    def run(x):
        y = s.run(None, {name: (x.transpose(2, 0, 1)[None] / 255).astype(np.float32)})[0][0]
        return (y.clip(0, 1) * 255 + 0.5).astype(np.uint8).transpose(1, 2, 0)
    return run


def work(dst, net=None):
    """The background half. Every way out other than `done` leaves `dst` as it was."""
    import numpy as np
    try:
        with open("/proc/self/oom_score_adj", "w") as f:
            f.write("1000")
    except OSError:
        pass
    st, lock = read(dst), open(LOCK, "w")
    while True:                                  # one clip at a time; waiting is a sign of life too
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if read(dst)["state"] != "queued":
                return
            write(dst)
            time.sleep(10)
    if read(dst)["state"] != "queued":           # skipped, or given up on while it waited: never touch the clip after that
        return
    raw, out, t0 = st["raw"], part(dst), time.time()
    dec = enc = None
    try:
        write(dst, state="running", pid=os.getpid())
        net = net or model()
        dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", raw, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE)
        enc, done = encoder(raw, st["rate"], out), 0
        while len(buf := dec.stdout.read(360 * 640 * 3)) == 360 * 640 * 3:
            if read(dst)["state"] != "running" or not os.path.exists(dst):
                raise RuntimeError("stopped")
            if time.time() - t0 > MAX_S:
                raise RuntimeError(f"over {MAX_S // 60} min at frame {done} of {st['frames']}")
            enc.stdin.write(net(np.frombuffer(buf, np.uint8).reshape(640, 360, 3)).tobytes())
            done += 1
            write(dst, done=done, pace=round((time.time() - t0) / done, 2))
        enc.stdin.close()
        if enc.wait() or done != st["frames"] or frames_of(out)[0] != done:
            raise RuntimeError(f"{done} of {st['frames']} frames, {frames_of(out)[0]} written")
        if read(dst)["state"] != "running":
            raise RuntimeError("stopped")
        os.replace(out, dst)
        import resource
        write(dst, state="done", took_min=round((time.time() - t0) / 60, 1),
              peak_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))
    except Exception as e:                       # noqa: BLE001 - whatever it was, the plain clip stays and the job goes on
        if read(dst)["state"] in OPEN:
            write(dst, state="failed", why=f"{type(e).__name__}: {e}"[:200])
    finally:
        for p in (dec, enc):
            if p and p.poll() is None:
                p.kill()
        _drop(out)
        lock.close()


def main(a):
    if len(a) < 2 or a[0] not in ("start", "wait", "state", "skip", "work"):
        raise SystemExit(__doc__)
    a[1] = os.path.abspath(a[1])                 # the worker runs from /
    if a[0] == "start":
        st = start(a[1], os.path.abspath(a[2]))
    elif a[0] == "wait":
        st = wait(a[1], float(a[a.index("--max") + 1]) if "--max" in a else 3600)
    elif a[0] == "skip":
        skip(a[1]); st = state(a[1])
    elif a[0] == "work":
        return work(a[1])
    else:
        st = state(a[1])
    print(json.dumps(st, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
