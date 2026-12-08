"""Antigravity CLI (`agy`) account metadata: plan quota, AI credits, sign-in.

Read through the installed CLI's headless commands, never a model turn:

    agy usage --json                       → command.data.groups[].buckets[]
    agy -p /credits --output-format json   → command.data.remaining_credits

Both take well under a second and ~130 MB while they run (measured on 1.5.25),
so a short cache is enough; the page polls every 20 s.

On a Google account the CLI spends the plan's quota — per model group, a
5-hour and a weekly window, each reported as `remaining_fraction`. AI credits
are a separate top-up balance, spent only once a group's quota is gone and
only when `useG1Credits` is on. A GEMINI_API_KEY login has neither: `usage`
exits 2 and the chip says so.
"""
from datetime import datetime
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

AGY = os.environ.get('AGY_COMMAND', 'agy')
TIMEOUT = 15
QUOTA_TTL, QUOTA_FORCE_TTL = 60, 15
CREDITS_TTL = 600
WINDOWS = {'5h': 'five_hour', 'weekly': 'seven_day'}
# The agy status line (agy-statusline.sh) reads credits from here: they are
# not part of the JSON the CLI hands a statusLine command.
CREDITS_FILE = Path(os.environ.get(
    'AGY_CREDITS_FILE', str(Path.home() / '.gemini/antigravity-cli/desk-credits.json')))

_lock = threading.Lock()
_usage = {'at': float('-inf'), 'ok': False, 'groups': [], 'reason': None}
_credits = {'at': float('-inf'), 'value': None}


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _run(args):
    """(exit code, parsed JSON or None, stderr). Never raises."""
    try:
        result = subprocess.run([AGY, *args], capture_output=True, text=True, timeout=TIMEOUT,
                                stdin=subprocess.DEVNULL, cwd=str(Path.home()))
    except (OSError, subprocess.SubprocessError):
        return None, None, ''
    try:
        data = json.loads(result.stdout)
    except ValueError:
        data = None
    return result.returncode, data if isinstance(data, dict) else None, result.stderr or ''


def _reset(value):
    # A window nobody has touched yet reports 1970-01-01T00:00:00Z; that is
    # "no reset scheduled", not a reset 56 years ago.
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00')).timestamp()
    except (ValueError, OverflowError):
        return None
    return stamp if stamp > 0 else None


def parse_usage(data):
    """`agy usage --json` → [{'name', 'five_hour', 'seven_day'}] (used %, like the other chips)."""
    command = data.get('command') if isinstance(data, dict) else None
    groups = ((command or {}).get('data') or {}).get('groups')
    out = []
    for group in groups if isinstance(groups, list) else []:
        if not isinstance(group, dict) or not isinstance(group.get('buckets'), list):
            continue
        item = {'name': str(group.get('name') or '')[:80]}
        for bucket in group['buckets']:
            if not isinstance(bucket, dict) or bucket.get('disabled'):
                continue
            key = WINDOWS.get(bucket.get('window'))
            left = bucket.get('remaining_fraction')
            if not key or not _number(left) or not 0 <= left <= 1:
                continue
            item[key] = {'pct': round((1 - left) * 100, 4), 'resets_at': _reset(bucket.get('reset_time'))}
        if len(item) > 1:
            out.append(item)
    return out


def parse_credits(data):
    command = data.get('command') if isinstance(data, dict) else None
    value = ((command or {}).get('data') or {}).get('remaining_credits')
    return value if _number(value) and value >= 0 else None


def _save_credits(value):
    temporary = None
    try:
        CREDITS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile('w', dir=CREDITS_FILE.parent, prefix='.desk-credits-',
                                         delete=False) as output:
            temporary = output.name
            json.dump({'remaining_credits': value, 'observed_at': time.time()}, output)
        os.replace(temporary, CREDITS_FILE)
    except OSError:
        if temporary:
            try:
                os.unlink(temporary)
            except OSError:
                pass


def _refresh(force):
    now = time.monotonic()
    if now - _usage['at'] >= (QUOTA_FORCE_TTL if force else QUOTA_TTL):
        _usage['at'] = now
        code, data, err = _run(['usage', '--json'])
        groups = parse_usage(data) if code == 0 else []
        _usage['ok'] = bool(groups)
        if groups:
            _usage['groups'], _usage['observed_at'], _usage['reason'] = groups, time.time(), None
        elif code is not None and 'sign in' in err.lower():
            # Signed out: the old numbers belong to a session that is gone.
            _usage['groups'], _usage['reason'] = [], 'signin_required'
        elif code == 2:
            _usage['groups'], _usage['reason'] = [], 'no_account_quota'   # API-key login
        else:
            _usage['reason'] = None
    if _usage['reason'] is None and now - _credits['at'] >= (QUOTA_FORCE_TTL if force else CREDITS_TTL):
        _credits['at'] = now
        code, data, _ = _run(['-p', '/credits', '--output-format', 'json'])
        value = parse_credits(data) if code == 0 else None
        if value is not None:
            _credits['value'] = value
            _save_credits(value)


def status(force=False):
    """Chip payload, same shape as the Claude/Codex ones plus `credits` and `groups`."""
    with _lock:
        _refresh(force)
        out = {'provider': 'agy', 'status': 'ok' if _usage['ok'] else 'unavailable'}
        if _usage['reason']:
            out['reason'] = _usage['reason']
        groups = _usage['groups']
        if groups:
            observed = _usage.get('observed_at', time.time())
            age = max(0, int(time.time() - observed))
            # The chip has two rows; it shows the group closest to its limit
            # (the Gemini group unless the Claude/GPT one is used harder).
            # Every group goes along for the tooltip.
            worst = max(groups, key=lambda g: max(g.get(k, {}).get('pct', 0) for k in WINDOWS.values()))
            out['group'] = worst['name']
            for key in WINDOWS.values():
                if key in worst:
                    out[key] = dict(worst[key], observed_at=observed, age=age)
            out['groups'] = groups
        if _credits['value'] is not None and not _usage['reason']:
            out['credits'] = _credits['value']
        return out


def auth_status():
    """signed_in / signed_out / unknown, from the same cached usage probe."""
    with _lock:
        # While signed out, look again sooner: the button should turn green
        # shortly after the code is pasted, not a minute later.
        _refresh(_usage['reason'] == 'signin_required')
        if _usage['ok'] or _usage['reason'] == 'no_account_quota':
            return {'status': 'signed_in'}
        if _usage['reason'] == 'signin_required':
            return {'status': 'signed_out'}
        return {'status': 'unknown'}
