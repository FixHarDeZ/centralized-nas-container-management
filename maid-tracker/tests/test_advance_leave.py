"""LINE webhook advance leave: "พรุ่งนี้ลา" books tomorrow, not today."""

import importlib
import json
import tempfile
from datetime import date, datetime, timedelta

import pytest


@pytest.fixture
def app_env(monkeypatch):
    monkeypatch.setenv("DATA_DIR", tempfile.mkdtemp())
    monkeypatch.delenv("MAID_LINE_CHANNEL_SECRET", raising=False)
    import calc

    importlib.reload(calc)
    import main

    importlib.reload(main)
    sent = []
    monkeypatch.setattr(main.line_notify, "send_line", lambda msg, *a, **k: sent.append(msg))
    att_calls = []
    monkeypatch.setattr(
        main.line_notify, "notify_attendance", lambda **kw: att_calls.append(kw)
    )
    from fastapi.testclient import TestClient

    return TestClient(main.app), main, sent, att_calls


def _today(main):
    return datetime.now(main._TZ).date()


def _post(client, text):
    body = {"events": [{"type": "message", "message": {"type": "text", "text": text}}]}
    r = client.post("/webhook/line", content=json.dumps(body))
    assert r.status_code == 200


def _mk(client, **kw):
    payload = {"name": "A", "start_date": "2025-01-01", "monthly_salary": 12000, **kw}
    return client.post("/api/employees", json=payload).json()["id"]


def test_parse_target_date_tomorrow(app_env):
    main = app_env[1]

    t = date(2026, 11, 30)
    assert main._parse_target_date("พรุ่งนี้ลา", t) == date(2026, 12, 1)
    assert main._parse_target_date("off tomorrow", t) == date(2026, 12, 1)
    assert main._parse_target_date("เมื่อวานลา", t) == date(2026, 11, 29)
    assert main._parse_target_date("วันนี้ลา", t) == t


@pytest.mark.parametrize(
    "text", ["พรุ่งนี้ลา", "พรุ่งนี้ขอลานะคะ", "ขอหยุดพรุ่งนี้", "leave tomorrow"]
)
def test_tomorrow_leave_books_tomorrow(app_env, text):
    client, main, sent, att_calls = app_env
    eid = _mk(client, holiday_mode="monthly", monthly_leave_days=4)
    _post(client, text)
    tomorrow = _today(main) + timedelta(days=1)
    assert len(att_calls) == 1
    assert att_calls[0]["work_date"] == tomorrow.isoformat()
    assert att_calls[0]["status"] == "leave"
    assert att_calls[0]["balance_as_of"] == tomorrow
    assert any("ล่วงหน้า" in m for m in sent)
    # today untouched
    import sqlite3

    conn = sqlite3.connect(main.DB_PATH)
    rows = conn.execute(
        "SELECT work_date FROM attendance WHERE employee_id=?", (eid,)
    ).fetchall()
    conn.close()
    assert rows == [(tomorrow.isoformat(),)]


def test_tomorrow_half_day(app_env):
    client, _, _, att_calls = app_env
    _mk(client, holiday_mode="monthly", monthly_leave_days=4)
    _post(client, "พรุ่งนี้ลาครึ่งวัน")
    assert att_calls[0]["half_day"] is True


def test_tomorrow_compensatory_rejected(app_env):
    client, _, sent, att_calls = app_env
    _mk(client)
    _post(client, "พรุ่งนี้ทำงานวันอาทิตย์")
    assert att_calls == []
    assert any("ล่วงหน้าไม่ได้" in m for m in sent)


def test_tomorrow_sunday_mode_sunday_is_holiday(app_env, monkeypatch):
    client, main, sent, att_calls = app_env
    _mk(client)  # sunday mode
    saturday = date(2026, 11, 28)

    class FakeDT(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, tzinfo=tz)

    monkeypatch.setattr(main, "datetime", FakeDT)
    _post(client, "พรุ่งนี้ลา")
    assert att_calls == []
    assert any("วันอาทิตย์" in m and "พรุ่งนี้" in m for m in sent)
    assert saturday.weekday() == 5


def test_tomorrow_probation_rejected(app_env):
    client, _, sent, att_calls = app_env
    _mk(client, employment_status="probation", probation_daily_rate=400)
    _post(client, "พรุ่งนี้ลา")
    assert att_calls == []
    assert any("ทดลองงาน" in m for m in sent)
