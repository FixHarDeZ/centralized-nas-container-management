"""Antigravity (`agy`) provider: quota + credits chip, sign-in, settings, status line.

Fixtures are real CLI 1.5.25 output (account email scrubbed); the CLI itself
is replaced by a script, so nothing here needs a Google account.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

import antigravity
import agy_settings
import upload
from .test_codex import api  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / 'fixtures'


@pytest.fixture
def fake_agy(tmp_path, monkeypatch):
    """A stand-in `agy` driven by files: mode 'ok', 'signed_out' or 'api_key'."""
    mode = tmp_path / 'mode'
    mode.write_text('ok')
    calls = tmp_path / 'calls'
    binary = tmp_path / 'agy'
    binary.write_text(f'#!{sys.executable}\n' + f'''
import sys
from pathlib import Path
open({str(calls)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')
mode = Path({str(mode)!r}).read_text()
if mode == 'signed_out':
    sys.stderr.write('Error: Please sign in to view account usage. Launch the CLI without arguments to sign in.\\n')
    sys.exit(1)
if mode == 'api_key':
    sys.exit(2)
name = 'agy_usage.json' if sys.argv[1] == 'usage' else 'agy_credits.json'
print(Path({str(FIXTURES)!r}, name).read_text())
''')
    binary.chmod(0o755)
    monkeypatch.setattr(antigravity, 'AGY', str(binary))
    monkeypatch.setattr(antigravity, 'CREDITS_FILE', tmp_path / 'desk-credits.json')
    monkeypatch.setattr(antigravity, '_usage', {'at': float('-inf'), 'ok': False, 'groups': [], 'reason': None})
    monkeypatch.setattr(antigravity, '_credits', {'at': float('-inf'), 'value': None})

    class Fake:
        def set(self, value):
            mode.write_text(value)
            antigravity._usage['at'] = float('-inf')

        def calls(self):
            return calls.read_text().splitlines() if calls.exists() else []
    return Fake()


def test_usage_fixture_becomes_used_percent_per_group():
    groups = antigravity.parse_usage(json.loads((FIXTURES / 'agy_usage.json').read_text()))
    assert [g['name'] for g in groups] == ['Gemini Models', 'Claude and GPT models']
    gemini, third = groups
    assert gemini['five_hour']['pct'] == pytest.approx(1.0067, abs=0.001)
    assert gemini['seven_day']['resets_at'] == pytest.approx(1797305841)   # 2026-12-15T03:37:21Z
    # Untouched windows report 1970-01-01: no reset, not one 56 years ago.
    assert third['five_hour'] == {'pct': 0, 'resets_at': None}


def test_garbage_usage_is_ignored():
    for data in (None, {}, {'command': {'data': {'groups': 'x'}}},
                 {'command': {'data': {'groups': [{'name': 'g', 'buckets': [
                     {'window': '5h', 'remaining_fraction': 2},
                     {'window': 'daily', 'remaining_fraction': 0.5},
                     {'window': '5h', 'remaining_fraction': True}]}]}}}):
        assert antigravity.parse_usage(data) == []
    assert antigravity.parse_credits({'command': {'data': {'remaining_credits': -1}}}) is None
    assert antigravity.parse_credits(json.loads((FIXTURES / 'agy_credits.json').read_text())) == 0


def test_status_api_carries_quota_credits_and_saves_credits_for_the_status_line(fake_agy, api):
    status, body = api(upload.Handler, 'GET', '/api/status?provider=agy')
    assert status == 200
    data = json.loads(body)
    assert data['provider'] == 'agy' and data['status'] == 'ok'
    assert data['group'] == 'Gemini Models'
    assert round(data['five_hour']['pct']) == 1 and round(data['seven_day']['pct']) == 1
    assert data['credits'] == 0
    assert [g['name'] for g in data['groups']] == ['Gemini Models', 'Claude and GPT models']
    saved = json.loads(antigravity.CREDITS_FILE.read_text())
    assert saved['remaining_credits'] == 0
    assert fake_agy.calls() == ['usage --json', '-p /credits --output-format json']
    # Cached: a second poll inside the TTL spawns nothing.
    api(upload.Handler, 'GET', '/api/status?provider=agy')
    assert len(fake_agy.calls()) == 2
    assert json.loads(api(upload.Handler, 'GET', '/api/auth?provider=agy')[1]) == {'status': 'signed_in'}


def test_chip_follows_the_group_closest_to_its_limit(fake_agy, monkeypatch):
    data = json.loads((FIXTURES / 'agy_usage.json').read_text())
    data['command']['data']['groups'][1]['buckets'][0]['remaining_fraction'] = 0.2
    monkeypatch.setattr(antigravity, '_run', lambda args: (0, data if args[0] == 'usage' else None, ''))
    out = antigravity.status()
    assert out['group'] == 'Claude and GPT models'
    assert round(out['seven_day']['pct']) == 80


def test_signed_out_clears_numbers_and_reports_sign_in(fake_agy, api):
    api(upload.Handler, 'GET', '/api/status?provider=agy')
    fake_agy.set('signed_out')
    data = json.loads(api(upload.Handler, 'GET', '/api/status?provider=agy&refresh=1')[1])
    assert data['status'] == 'unavailable' and data['reason'] == 'signin_required'
    assert 'five_hour' not in data and 'credits' not in data
    assert json.loads(api(upload.Handler, 'GET', '/api/auth?provider=agy')[1]) == {'status': 'signed_out'}


def test_api_key_login_has_no_plan_quota(fake_agy):
    fake_agy.set('api_key')
    out = antigravity.status()
    assert out['reason'] == 'no_account_quota'
    assert antigravity.auth_status() == {'status': 'signed_in'}


def test_login_new_and_resume_type_agy(monkeypatch, api):
    calls = []
    monkeypatch.setattr(upload, 'type_into_pane', lambda line, target: (calls.append(line) or 200, 'ok'))
    assert api(upload.Handler, 'POST', '/api/login?provider=agy')[0] == 200
    assert api(upload.Handler, 'POST', '/api/new?provider=agy')[0] == 200
    assert calls == ['agy', 'agy']
    status, _ = api(upload.Handler, 'POST', '/api/resume?provider=agy', {'id': '0199a213-81c0-7800-8aa1-bbab2a035a53'})
    assert status == 200 and calls[-1] == 'agy --conversation 0199a213-81c0-7800-8aa1-bbab2a035a53'
    assert api(upload.Handler, 'POST', '/api/resume?provider=agy', {'id': '0199a213; rm -rf /'})[0] == 400
    assert api(upload.Handler, 'GET', '/api/status?provider=gemini')[0] == 400


def test_settings_merge_trusts_work_and_keeps_the_desks_own_choices(tmp_path, monkeypatch):
    path = tmp_path / 'settings.json'
    monkeypatch.setenv('AGY_SETTINGS_FILE', str(path))
    assert agy_settings.main(['/work']) == 0
    data = json.loads(path.read_text())
    assert data == {'trustedWorkspaces': ['/work'],
                    'statusLine': {'type': 'command', 'command': '/opt/ai-deck/agy-statusline.sh'}}
    path.write_text(json.dumps({'trustedWorkspaces': ['/home/claude'], 'useG1Credits': True,
                                'statusLine': {'type': 'command', 'command': 'mine.sh'}}))
    agy_settings.main(['/work'])
    agy_settings.main(['/work'])
    data = json.loads(path.read_text())
    assert data['trustedWorkspaces'] == ['/home/claude', '/work']
    assert data['statusLine']['command'] == 'mine.sh' and data['useG1Credits'] is True
    path.write_text('{not json')
    agy_settings.main(['/work'])
    assert path.read_text() == '{not json'


def run_statusline(payload, credits=None, tmp_path=None):
    env = dict(os.environ, AGY_CREDITS_FILE=str(tmp_path / 'none.json'))
    if credits is not None:
        (tmp_path / 'cr.json').write_text(json.dumps({'remaining_credits': credits}))
        env['AGY_CREDITS_FILE'] = str(tmp_path / 'cr.json')
    result = subprocess.run(['bash', str(ROOT / 'agy-statusline.sh')], input=json.dumps(payload),
                            capture_output=True, text=True, env=env, timeout=10)
    assert result.returncode == 0
    return re.sub(r'\x1b\[[0-9;]*m', '', result.stdout).splitlines()


def test_status_line_shows_quota_and_credits(tmp_path):
    payload = json.loads((FIXTURES / 'agy_statusline.json').read_text())
    lines = run_statusline(payload, credits=42, tmp_path=tmp_path)
    assert lines[0] == 'Gemini 4 Neon (High) · ctx 0%'
    assert lines[1] == '5h 1% ↻4h50m · wk 1% ↻6d · cr 42'
    # A Claude model reads the 3p group; untouched windows show no reset.
    payload['model']['display_name'] = 'Claude Opus 5.5'
    payload['quota']['3p-5h'].update(remaining_fraction=0.03, reset_time='2026-12-08T09:00:00Z',
                                     reset_in_seconds=3700)
    lines = run_statusline(payload, tmp_path=tmp_path)
    assert lines[1] == '5h 97% ↻1h1m · wk 0%'
    assert run_statusline({}, tmp_path=tmp_path) == ['agy']
