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

2026-12-17: twice (screw-extractor 12-16 09:02, insta360 12-17 07:40, both right after a heavy start) the hook ran past
Hermes' 30 s cap although its subprocess timeout is 4-8 s. Hermes fails a ``pre_tool_call`` timeout CLOSED: every
tool was refused for ~1 min and the turn gate spent its nudges on it. Each gate now runs on a worker with a hard wall
clock (WALL_S): past it the call runs (fail open) and the hook still returns in time. A gate over SLOW_S is logged
with its time. The turn gate waits out such a block (``retry``) instead of nudging into it.

2026-12-19: Fix: "ปุ่ม 💳/🆓 ให้บันทึกทันที". Two taps were lost because only an LLM turn stored them (tplink: /new 4 s later;
dahua: sent while a turn ran). ``pre_gateway_dispatch`` now gives a 💳 / 🆓 tap to ``clipjob.py account-tap``, which stores it and
answers him; the message is dropped (``skip``) only when both happened, so any failure goes to IU as before. Hermes does
not call that hook for a message sent while a turn runs, so every Telegram turn end (and clip_heartbeat.py, every 5 min)
runs ``clipjob.py account-sweep``, which reads such taps back from state.db.
"""
import asyncio
import concurrent.futures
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
WALL_S = 5.0               # the hook's own deadline for tool-gate (vision / ask: their timeout + 1); Hermes' cap is 30
SLOW_S = 2.0               # tool-gate takes ~0.35 s idle: anything over this is logged
_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="clip-gate")
TAP_WALL_S = 10.0          # Hermes puts no cap on pre_gateway_dispatch: past this IU gets the tap
SWEEP_DELAY_S = 2.0        # the turn's last rows reach state.db first
TAPS = ("💳 บัญชีหลัก · ", "🆓 บัญชีฟรี · ")
WORK_TOOLS = ("terminal", "execute_code", "write_file", "patch")
log = logging.getLogger("hermes_plugins.clip_vision_gate")
_cache = {"mtime": None, "open": False}


def register(ctx):
    ctx.register_hook("pre_tool_call", _pre_tool_call)
    ctx.register_hook("on_session_end", lambda **kw: (_sweep_taps(**kw), _on_turn_end(ctx, **kw))[1])
    ctx.register_hook("pre_gateway_dispatch", _on_message)


async def _on_message(event=None, **_kwargs):
    """A 💳 / 🆓 tap is stored and answered here, with no LLM turn. Every other message returns at once. This runs before
    the gateway's auth: clipjob refuses a chat or a sender that is not Fix's."""
    try:
        text = (getattr(event, "text", None) or "").strip()
        if not text.startswith(TAPS):
            return None
        src = event.source
        if getattr(src.platform, "value", src.platform) != "telegram":
            return None
        cmd = ("account-tap", "--text", text, "--chat", str(src.chat_id), "--user", str(src.user_id))
        res = await asyncio.wait_for(asyncio.get_running_loop().run_in_executor(_POOL, lambda: _clipjob(*cmd)), TAP_WALL_S)
        if res.get("told"):
            log.info("account tap: %s = %s stored", res.get("job"), res.get("account"))
            return {"action": "skip", "reason": "clip account tap stored"}
        log.warning("account tap: not finished, IU gets it: %s", res)
    except Exception:  # fail open (the wall clock too): IU runs `decide` on it
        log.warning("account tap failed, IU gets it", exc_info=True)
    return None


def _sweep_taps(platform="", **_kwargs):
    """After every Telegram turn, open job or not (an account tap is for a finished one); never blocks the turn's end."""
    try:
        if platform == "telegram":
            threading.Thread(target=_sweep_now, args=(), name="clip-tap-sweep", daemon=True).start()
    except Exception:  # fail open: the turn gate runs after this
        log.warning("account sweep not started", exc_info=True)
    return None


def _sweep_now():
    try:
        time.sleep(SWEEP_DELAY_S)
        res = _clipjob("account-sweep")
        if res.get("swept") or res.get("error"):
            log.info("account sweep: %s", res)
    except Exception:  # fail open: the 5-minute cron sweeps too
        log.warning("account sweep failed", exc_info=True)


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
    """One gate question under a hard wall clock: a stalled spawn or a pipe held open can never hold the hook."""
    t0, wall = time.monotonic(), (WALL_S if timeout <= TOOL_TIMEOUT_S else timeout + 1)
    fut = _POOL.submit(_ask_now, cmd, timeout)
    try:
        return fut.result(timeout=wall)
    except concurrent.futures.TimeoutError:
        log.warning("gate %s over its %.0f s wall clock: the call runs (fail open)", cmd[0], wall)
        return None
    finally:
        took = time.monotonic() - t0
        if took > SLOW_S:
            log.warning("gate %s took %.1f s", cmd[0], took)


def _ask_now(cmd, timeout):
    r = subprocess.run([sys.executable, SCRIPT, *cmd], capture_output=True, text=True, timeout=timeout,
                       start_new_session=True)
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
        if tool_name in ("cronjob_manage", "cronjob"):     # the clip system's crons outlive every job (review 12-22)
            res = _ask(["cron-gate", "--args", json.dumps(args or {}, ensure_ascii=False)], TIMEOUT_S)
            log.info("cron gate: session=%s %s", session_id, "refused: " + res["message"][:200] if res else "allowed")
            return res
        if tool_name in WORK_TOOLS:
            t0 = time.monotonic()
            hit = _job_open()
            if time.monotonic() - t0 > SLOW_S:
                log.warning("gate: reading the jobs dir took %.1f s", time.monotonic() - t0)
            if hit:
                return _ask(["tool-gate", "--tool", tool_name], TOOL_TIMEOUT_S)
    except Exception as e:  # fail open
        print(f"clip-vision-gate: {e}", file=sys.stderr)
    return None


def _session_key():
    """The chat's route key; only readable on the turn's own thread."""
    from gateway.session_context import bound_session_key
    return bound_session_key()


def _waited_on(key):
    """A background command of this chat that will wake the agent itself when it ends (Flow's Chrome never does). Not
    `clipjob.py ai-wait`: turn-gate sees that one itself, and a second order may be IU's move while the AI runs."""
    from terminal_backends.process_registry import process_registry
    for p in process_registry.list_sessions(session_key=key):
        s = process_registry.get(p["session_id"]) if p.get("status") == "running" else None
        if s is not None and s.notify_on_complete and "remote-debugging-port" not in s.command and " ai-wait " not in s.command:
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
        if res.get("retry"):                     # the turn ended on Hermes' plugin-timeout block: wait it out, once
            log.info("turn gate: session=%s %s; asking again in %s s", session_id, res.get("why"), res["retry"])
            time.sleep(float(res["retry"]))
            if _waited_on(key):
                return
            res = _clipjob("turn-gate", "--session", session_id, "--no-retry")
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
