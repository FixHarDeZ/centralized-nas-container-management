"""Hermes plugin: the Shopee clip gates (vision budget + 🎬 time box + 🧑/📦/✋ post box).

Fix 2026-12-05: wallshelf-304 spent 1 h 53 min and 14 vision reads on one question; the job's budget of 6 was a
printed warning only. Before every ``vision_analyze`` this shim asks the repo-owned skill script
``clipjob.py vision-gate`` (synced with the skills, so the rules ship with ``make hermes-skills``) and blocks the
call when it answers ``{"block": "..."}``.

2026-12-06: immziv-xbox-pad ran 401 min, ~250 past the 🎬 time box, because the box only rode note/stage output.
Before a working call (terminal / execute_code / write_file / patch) on an open 🎬 job the shim asks
``clipjob.py tool-gate``: past the box it blocks ONE call with the wrap-up order (again every 60 work minutes).
2026-12-08: hyundai-keem-pump spent 107 min of a 162-min post on self-made pixel probes after the clip was ready,
so the same gate now runs on every open job: clipjob also boxes a Flow-mode post (POST_BOX_MIN after the last
approval). A cheap in-process check (is any job open? cached on the jobs dir mtime) keeps every other call free of
a subprocess. Every other tool returns at once. Any error or timeout lets the call run (fail open). Installed by hand
into /opt/data/plugins/ + config ``plugins.enabled`` (hermes-agent/plugins/README).
"""
import glob
import json
import os
import subprocess
import sys

SCRIPT = os.environ.get("CLIP_VISION_GATE_SCRIPT", "/opt/data/skills/shopee-clip/scripts/clipjob.py")
JOBS = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")
TIMEOUT_S = 8
TOOL_TIMEOUT_S = 4
WORK_TOOLS = ("terminal", "execute_code", "write_file", "patch")
_cache = {"mtime": None, "open": False}


def register(ctx):
    ctx.register_hook("pre_tool_call", _pre_tool_call)


def _job_open():
    """True when any job is open (🎬 time box or a Flow-mode post box; clipjob decides). Saves are tmp + os.replace, so the dir mtime moves on every save."""
    try:
        m = os.stat(JOBS).st_mtime
    except OSError:
        return False
    if m != _cache["mtime"]:
        hit = False
        for f in glob.glob(os.path.join(JOBS, "*.json")):
            try:
                with open(f, encoding="utf-8") as fh:
                    j = json.load(fh)
                if j.get("status") == "open" and j.get("mode"):
                    hit = True
                    break
            except (OSError, ValueError, AttributeError):
                continue
        _cache.update(mtime=m, open=hit)
    return _cache["open"]


def _ask(cmd, timeout):
    r = subprocess.run([sys.executable, SCRIPT, *cmd], capture_output=True, text=True, timeout=timeout)
    res = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    if r.returncode or res.get("error") or not res:   # a broken gate must be told apart from "allow"
        print(f"clip-vision-gate: gate broken rc={r.returncode} error={res.get('error')!r} "
              f"stderr={r.stderr.strip()[-200:]!r}", file=sys.stderr)
    if res.get("block"):
        return {"action": "block", "message": res["block"]}
    return None


def _pre_tool_call(tool_name=None, args=None, session_id="", tool_call_id="", **_kwargs):
    try:
        if tool_name == "vision_analyze":
            url = str((args or {}).get("image_url") or "") if isinstance(args, dict) else ""
            return _ask(["vision-gate", "--session", session_id or "", "--call", tool_call_id or "", "--url", url],
                        TIMEOUT_S)
        if tool_name in WORK_TOOLS and _job_open():
            return _ask(["tool-gate", "--tool", tool_name], TOOL_TIMEOUT_S)
    except Exception as e:  # fail open
        print(f"clip-vision-gate: {e}", file=sys.stderr)
    return None
