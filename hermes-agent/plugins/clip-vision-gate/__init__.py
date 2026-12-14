"""Hermes plugin: the Shopee clip gates (vision budget + 🎬 time box + 🧑/📦/✋ post box + turn gate + question gate).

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

2026-12-14: acer-butterbear-al14 stopped 4 times between the approved board and the first render, each time with "type
ต่อ and I will continue". When a Telegram turn ends normally while a job is open, ``on_session_end`` asks
``clipjob.py turn-gate`` TURN_DELAY_S later (Fix may be typing) and, on ``continue``, queues that text as the session's
next turn with ``ctx.inject_message`` (config ``plugins.entries.clip-vision-gate.allow_gateway_injection: true``).
``clipjob.py turn-count`` counts it first (uncounted = not sent, so the cap always holds), ``turn-tell`` sends Fix one
line after. One log line per turn end says what was decided.

2026-12-14 (2): Fix: "ด่านตรวจให้ confirm หลายรอบเกินไปงานไม่ flow". Before a ``clarify`` the shim asks ``clipjob.py ask-gate``; a
question his order, the board or a check already settled is refused with the command that answers it.
"""
import glob
import json
import logging
import os
import subprocess
import sys
import threading
import time

SCRIPT = os.environ.get("CLIP_VISION_GATE_SCRIPT", "/opt/data/skills/shopee-clip/scripts/clipjob.py")
JOBS = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")
TIMEOUT_S = 8
TOOL_TIMEOUT_S = 4
TURN_TIMEOUT_S = 20
TURN_DELAY_S = float(os.environ.get("CLIP_TURN_DELAY_S", "12"))
WORK_TOOLS = ("terminal", "execute_code", "write_file", "patch")
log = logging.getLogger("hermes_plugins.clip_vision_gate")
_cache = {"mtime": None, "open": False}


def register(ctx):
    ctx.register_hook("pre_tool_call", _pre_tool_call)
    ctx.register_hook("on_session_end", lambda **kw: _on_turn_end(ctx, **kw))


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
        if tool_name == "clarify":
            res = _ask(["ask-gate", "--session", session_id or "", "--args", json.dumps(args or {}, ensure_ascii=False)],
                       TIMEOUT_S)
            log.info("ask gate: session=%s %s", session_id, "refused: " + res["message"][:300] if res else "asked")
            return res
        if tool_name in WORK_TOOLS and _job_open():
            return _ask(["tool-gate", "--tool", tool_name], TOOL_TIMEOUT_S)
    except Exception as e:  # fail open
        print(f"clip-vision-gate: {e}", file=sys.stderr)
    return None


def _session_key():
    """The chat's route key; only readable on the turn's own thread."""
    from gateway.session_context import bound_session_key
    return bound_session_key()


def _waited_on(key):
    """A background command of this chat that will wake the agent itself when it ends (Flow's Chrome never does)."""
    from terminal_backends.process_registry import process_registry
    for p in process_registry.list_sessions(session_key=key):
        s = process_registry.get(p["session_id"]) if p.get("status") == "running" else None
        if s is not None and s.notify_on_complete and "remote-debugging-port" not in s.command:
            return p["command"][:80]
    return None


def _clipjob(*cmd):
    r = subprocess.run([sys.executable, SCRIPT, *cmd], capture_output=True, text=True, timeout=TURN_TIMEOUT_S)
    if r.returncode or not r.stdout.strip():
        return {"allow": True, "error": f"rc={r.returncode} {r.stderr.strip()[-200:]}"}
    return json.loads(r.stdout.strip().splitlines()[-1])


def _on_turn_end(ctx, session_id="", completed=False, failed=False, interrupted=False, turn_exit_reason="",
                 platform="", **_kwargs):
    """Never blocks the turn's end: the question is asked from a thread, after a pause."""
    try:
        # a turn that used up its tool calls is completed=False and still a plain stop (ps2-hdd-175, 2026-11-24)
        done = completed or str(turn_exit_reason or "").startswith("max_iterations_reached(")
        if not _job_open() or ctx.in_delegated_child() or ctx.fork_origin():
            return None
        if (platform or "") != "telegram" or not done or failed or interrupted:
            log.info("turn gate: session=%s not asked: platform=%s completed=%s failed=%s interrupted=%s reason=%s",
                     session_id, platform, completed, failed, interrupted, turn_exit_reason)
            return None
        key = _session_key()
        if not key:
            log.warning("turn gate: no session key on session=%s, the turn ends as it is", session_id)
            return None
        threading.Thread(target=_continue, args=(ctx, session_id, key), name="clip-turn-gate", daemon=True).start()
    except Exception:  # fail open
        log.warning("turn gate failed", exc_info=True)
    return None


def _continue(ctx, session_id, key):
    try:
        time.sleep(TURN_DELAY_S)
        busy = _waited_on(key)
        if busy:
            log.info("turn gate: session=%s waits on a background command: %s", session_id, busy)
            return
        res = _clipjob("turn-gate", "--session", session_id)
        if not (res.get("continue") or res.get("capped")):
            log.info("turn gate: session=%s ends: %s", session_id, res.get("why") or res.get("error") or res)
            return
        text = res.pop("continue", None)
        verdict = json.dumps(res, ensure_ascii=False)
        counted = _clipjob("turn-count", "--verdict", verdict)
        if not counted.get("counted"):
            log.warning("turn gate: not counted, so not sent: %s", counted.get("error"))
            return
        if text and not ctx.inject_message(text, session_key=key):
            log.warning("turn gate: injection refused for %s (allow_gateway_injection?)", res.get("job"))
            return
        log.info("turn gate: session=%s %s job=%s n=%s", session_id, "continues" if text else "capped",
                 counted["counted"], counted.get("n"))
        told = _clipjob("turn-tell", "--verdict", verdict)
        if told.get("error"):
            log.warning("turn gate: line to Fix not sent: %s", told["error"])
    except Exception:  # fail open
        log.warning("turn gate failed", exc_info=True)
