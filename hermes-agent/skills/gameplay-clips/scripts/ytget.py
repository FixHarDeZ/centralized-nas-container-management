#!/usr/bin/env python3
"""ytget.py — every YouTube call of a 🎬 job (video, subtitles, metadata), with the retries in one place.

  python3 ytget.py get  <url> -o main.mp4 --job <job> [--height 1080] [--hd] [--sections "*0:00-12:00"]
  python3 ytget.py subs <url> -o subs     --job <job> [--lang en]
  (source_check.py uses `run()` for its metadata and searches)

Why: "Sign in to confirm you're not a bot" is a coin toss per REQUEST, not a block of the source. Measured on the NAS
2026-12-18: plain calls failed 2 of 6, `--js-runtimes node` 2 of 6, alternating with passes. Six 🎬 jobs since 12-16 took
one failed call for a dead end: the source was dropped, or Fix was asked (garmin-hrm200-1: 5 h 20 min; five tries a few
seconds apart then fetched both files). So: up to TRIES calls, pauses PAUSE, default client and android_vr in turn.
android_vr only has 360p: enough for windows.py. The result then says low=true: measure with it, and fetch again with
--hd before cutting.

But a bad hour exists: itdd 2026-12-19 was refused 24 of 24 over three `get` runs (~17 min), then a Dailymotion copy of the
same trailer came down on the first try in 40 s. So once a YouTube call ends blocked, every YouTube target gets only
TRIES_AFTER_BLOCK tries for BLOCK_S (any job; a YouTube call that works lifts it) and the next source is Steam, then Dailymotion.
A re-host of the official trailer on somebody else's channel is fine (Fix 2026-12-19).

Run `get` in the terminal with timeout 600; it stops itself before that. Prints one JSON line. exit 0 = have it, 3 = blocked
after every try (recorded: `clipjob.py wait` and ask-gate read it), 4 = this video is gone for us (age gate, private, region)
= take another official source, 2 = another error. Never cookies: a Google session does not go into this box.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time

LOG = os.environ.get("CLIP_YT_LOG", "/opt/data/clips/logs/yt-tries.jsonl")
WORK = os.environ.get("CLIPJOB_WORK", "/opt/data/clips/work")
TRIES = 8
PAUSE = (0, 5, 10, 20, 30, 45, 60, 75)      # seconds before try n: ~4 min of pauses, all in
DEADLINE_S = 480                            # no new try after this (the terminal's foreground cap is 600 s)
CALL_S = 420                                # one download
TRIES_AFTER_BLOCK = 2                       # one per client: enough to see that the bad hour is over
BLOCK_S = 3600
YT_RE = re.compile(r"youtube\.com|youtu\.be|youtube-nocookie\.com|^ytsearch", re.I)
BOT_RE = re.compile(r"not a bot|HTTP Error 429|Too Many Requests|HTTP Error 403", re.I)
GONE_RE = re.compile(r"confirm your age|age.restricted|private video|video (?:is )?(?:unavailable|not available)|has been removed|"
                     r"members.only|not available in your country|account (?:associated|has been) (?:with this video )?terminated", re.I)
CLIENTS = ((), ("--extractor-args", "youtube:player_client=android_vr"))


def outcome(rc, stderr, have):
    """ok / blocked (try again) / gone (another source) / error. A bot check names itself; it wins over 'unavailable'."""
    if have and not rc:
        return "ok"
    if BOT_RE.search(stderr or ""):
        return "blocked"
    if GONE_RE.search(stderr or ""):
        return "gone"
    return "error"


def record(row):
    """One line per finished call; clipjob reads it to tell 'retried and blocked' from 'failed once'."""
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def yt_blocked(now):
    """True when YouTube's last finished answer, at most BLOCK_S old, was a block (whatever the job: it is this box's IP).
    `subs` rows do not count: that endpoint answers 429 on good days too."""
    try:
        with open(LOG, encoding="utf-8") as f:
            lines = f.readlines()[-50:]
    except OSError:
        return False
    for ln in reversed(lines):
        try:
            r = json.loads(ln)
            at = datetime.datetime.strptime(r["at"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
            if r["kind"] != "subs" and YT_RE.search(r["target"]) and r["result"] in ("ok", "blocked"):
                return r["result"] == "blocked" and 0 <= now - at <= BLOCK_S
        except (ValueError, KeyError, TypeError):
            continue
    return False


def job_here():
    """The job whose workdir this runs in ('' = not inside one)."""
    rel = os.path.relpath(os.path.realpath(os.getcwd()), os.path.realpath(WORK))
    return "" if rel.startswith("..") or rel == "." else rel.split(os.sep)[0]


def call(args, timeout):
    """-> (rc, stdout, stderr). A hung call is an error, not a traceback."""
    try:
        r = subprocess.run(["uv", "tool", "run", "yt-dlp", "--no-warnings", *args], capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", f"yt-dlp timed out after {timeout} s"


def run(args, target, kind, job="", have=lambda out: bool(out.strip()), clients=CLIENTS, tries=TRIES, deadline=DEADLINE_S,
        call_s=CALL_S, sleep=time.sleep, clock=time.monotonic, wall=time.time):
    """yt-dlp <args> <target> until it works. -> {"result", "tries", "stdout", "error", "client"}; every finished call is
    logged. An unknown error gets two tries, a dead video one."""
    t0, errors, n = clock(), 0, 0
    if YT_RE.search(target) and yt_blocked(wall()):
        tries = min(tries, TRIES_AFTER_BLOCK)
        print(f"YouTube refused this box within the hour: {tries} tries only", file=sys.stderr)
    res = {"result": "error", "error": "", "stdout": "", "client": ""}
    while n < tries:
        pause = PAUSE[min(n, len(PAUSE) - 1)]
        if n and clock() - t0 + pause > deadline:
            break
        if pause:
            sleep(pause)
        extra = clients[n % len(clients)]
        n += 1
        left = max(30, deadline + 60 - (clock() - t0))
        rc, out, err = call([*extra, *args, target], min(call_s, left))
        res = {"result": outcome(rc, err, have(out)), "error": err.strip()[-300:], "stdout": out,
               "client": "android_vr" if extra else "default"}
        print(f"try {n}: {res['result']} ({res['client']})", file=sys.stderr)
        if res["result"] == "ok" or (res["result"] == "gone" and not extra):      # android_vr alone saying "gone" proves nothing
            break
        errors += res["result"] == "error"
        if errors >= 2:
            break
    res["tries"] = n
    record({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "job": job or job_here(), "kind": kind, "target": target, "result": res["result"],
            "tries": n, "secs": round(clock() - t0), "error": "" if res["result"] == "ok" else res["error"][-200:]})
    return res


NEXT = {
    "blocked": ("leave YouTube now (for the next hour it gets 2 tries a call). In this order: Steam's own trailer / the brand page's mp4, "
                "then the same official trailer on Dailymotion, any channel (`web_search \"<title>\" trailer dailymotion`, then ytget get "
                "<url>; footage-sourcing.md). None of them has it = `clipjob.py to-presenter {job} --why \"…\"`, no question to Fix"),
    "gone": "this upload cannot be fetched from here (age gate / private / region): another official upload or Steam, no retry",
    "error": "read `error`; a wrong option is yours to fix, anything else = another official source"}
EXIT = {"ok": 0, "blocked": 3, "gone": 4, "error": 2}


def probe(path):
    """(short side, has audio) of a file, (0, False) when it cannot be read."""
    try:
        p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", path],
                           capture_output=True, text=True, timeout=60)
        st = json.loads(p.stdout or "{}").get("streams") or []
        return (max((min(s.get("width") or 0, s.get("height") or 0) for s in st if s.get("codec_type") == "video"), default=0),
                any(s.get("codec_type") == "audio" for s in st))
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0, False


def get(a):
    part = os.path.splitext(a.out)[0] + ".part.mp4"
    args = ["-f", f"bv*[height<={a.height}]+ba/b[height<={a.height}]/b", "--merge-output-format", "mp4", "--force-overwrites", "-o", part]
    if a.sections:
        args += ["--download-sections", a.sections]
    res = run(args, a.url, "get", a.job, have=lambda _: os.path.exists(part) and os.path.getsize(part) > 0,
              clients=CLIENTS[:1] if a.hd else CLIENTS)
    out = {"result": res["result"], "tries": res["tries"]}
    if res["result"] == "ok":
        os.replace(part, a.out)
        side, audio = probe(a.out)
        low = 0 < side < 700 and a.height >= 720
        out.update(file=a.out, height=side, audio=audio, low=low,
                   next=("windows.py on it" if not low else f"{side}p is the best this box gets now: go on with it" if a.hd else
                         f"small copy ({side}p): measure it with windows.py now, then `ytget.py get … --hd` before the master encode") + ("" if audio else "; no audio stream: mux silence first (product-footage.md)"))
    return res, out


def subs(a):
    stem = os.path.abspath(a.out)
    found = lambda: sorted(f for f in os.listdir(os.path.dirname(stem))                               # noqa: E731
                           if f.startswith(os.path.basename(stem) + ".") and f.endswith(".vtt"))
    before = {f: os.path.getmtime(os.path.join(os.path.dirname(stem), f)) for f in found()}
    res = run(["--write-auto-subs", "--write-subs", "--sub-langs", a.lang, "--sub-format", "vtt", "--skip-download", "-o", a.out],
              a.url, "subs", a.job, tries=3, deadline=90, call_s=60,
              have=lambda _: any(before.get(f) != os.path.getmtime(os.path.join(os.path.dirname(stem), f)) for f in found()))
    if res["result"] == "error" and not res["error"]:
        return res, {"result": "none", "tries": res["tries"], "next": "this video has no subs: windows.py without --vtt (whisper)"}
    return res, {"result": res["result"], "tries": res["tries"],
                 **({"files": found()} if res["result"] == "ok" else
                    {"next": "no subs, and none needed: windows.py without --vtt (whisper), note \"no subs\""})}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("get"); g.add_argument("url"); g.add_argument("-o", "--out", required=True)
    g.add_argument("--job", default=""); g.add_argument("--height", type=int, default=1080)
    g.add_argument("--hd", action="store_true", help="never settle for the 360p client")
    g.add_argument("--sections", help='yt-dlp --download-sections, e.g. "*0:00-12:00"')
    s = sub.add_parser("subs"); s.add_argument("url"); s.add_argument("-o", "--out", required=True)
    s.add_argument("--job", default=""); s.add_argument("--lang", default="en")
    a = ap.parse_args(argv)
    res, out = (get if a.cmd == "get" else subs)(a)
    if out["result"] in NEXT and "next" not in out:
        out["next"] = NEXT[out["result"]].format(job=a.job or job_here() or "<job>")
    if out["result"] not in ("ok", "none"):
        out["error"] = res["error"]
    print(json.dumps(out, ensure_ascii=False))
    return EXIT.get(out["result"], 0)


if __name__ == "__main__":
    sys.exit(main())
