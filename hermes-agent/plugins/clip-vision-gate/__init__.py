"""Hermes plugin: the Shopee clip vision gate.

Fix 2026-12-05: wallshelf-304 spent 1 h 53 min and 14 vision reads on one question; the job's budget of 6 was a
printed warning only. Before every ``vision_analyze`` this shim asks the repo-owned skill script
``clipjob.py vision-gate`` (synced with the skills, so the rules ship with ``make hermes-skills``) and blocks the
call when it answers ``{"block": "..."}``. Every other tool returns at once. Any error or timeout lets the call
run (fail open). Installed by hand into /opt/data/plugins/ + config ``plugins.enabled`` (hermes-agent/plugins/README).
"""
import json
import os
import subprocess
import sys

SCRIPT = os.environ.get("CLIP_VISION_GATE_SCRIPT", "/opt/data/skills/shopee-clip/scripts/clipjob.py")
TIMEOUT_S = 8


def register(ctx):
    ctx.register_hook("pre_tool_call", _pre_tool_call)


def _pre_tool_call(tool_name=None, args=None, session_id="", tool_call_id="", **_kwargs):
    if tool_name != "vision_analyze":
        return None
    try:
        url = str((args or {}).get("image_url") or "") if isinstance(args, dict) else ""
        r = subprocess.run([sys.executable, SCRIPT, "vision-gate", "--session", session_id or "",
                            "--call", tool_call_id or "", "--url", url],
                           capture_output=True, text=True, timeout=TIMEOUT_S)
        msg = json.loads(r.stdout.strip().splitlines()[-1]).get("block") if r.stdout.strip() else None
        if msg:
            return {"action": "block", "message": msg}
    except Exception as e:  # fail open
        print(f"clip-vision-gate: {e}", file=sys.stderr)
    return None
