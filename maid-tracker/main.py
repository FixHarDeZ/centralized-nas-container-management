import base64
import calendar
import csv
import glob
import hashlib
import hmac
import io
import json
import math
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import line_notify
import reminder_i18n
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from calc import (
    anchor_of as _anchor_of,
    compute_leave_deduction,
    compute_monthly_leave_balance,
    compute_probation_resign,
    compute_probation_tally,
    compute_probation_unpaid,
    compute_resign_summary,
    default_status,
    probation_worked_fraction,
    working_days_in_month,
)
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from keywords import (
    BALANCE_KEYWORDS,
    COMP_KEYWORDS,
    HALF_DAY_KEYWORDS,
    LEAVE_KEYWORDS,
    PAYMENT_BOTH_KEYWORDS,
    PAYMENT_KEYWORDS,
    PAYMENT_PERIOD1_KEYWORDS,
    PAYMENT_PERIOD2_KEYWORDS,
    TOMORROW_KEYWORDS,
    YESTERDAY_KEYWORDS,
)
from pydantic import BaseModel
from sqlite_backup import backup_db

_scheduler = BackgroundScheduler(timezone=os.environ.get("TZ", "Asia/Bangkok"))
_TZ = ZoneInfo(os.environ.get("TZ", "Asia/Bangkok"))

_MONTHLY_REPORT_TIME = os.environ.get("MONTHLY_REPORT_TIME", "20:00")
_report_h, _report_m = _MONTHLY_REPORT_TIME.split(":")

_BACKUP_DIR = os.environ.get("MAID_BACKUP_DIR", "/data/backups")
_BACKUP_RETENTION_DAYS = int(os.environ.get("MAID_BACKUP_RETENTION_DAYS", "30"))


def _backup_db() -> str | None:
    """Daily SQLite backup via shared sqlite_backup module."""
    return backup_db(
        DB_PATH,
        _BACKUP_DIR,
        prefix="maid",
        retention_days=_BACKUP_RETENTION_DAYS,
        tz=_TZ.key,
    )


def _promote_pending():
    """Flip probation→active once the scheduled monthly start date has arrived.
    A passed maid stays in probation (daily pay) through the tail of the pass month;
    this promotes them on/after their monthly_start_date (always a 1st).
    The NOT NULL guard keeps not-yet-passed maids (NULL anchor) in probation.
    """
    conn = get_db()
    conn.execute(
        "UPDATE employees SET employment_status='active' "
        "WHERE employment_status='probation' AND monthly_start_date IS NOT NULL "
        "AND monthly_start_date <= ?",
        (date.today().isoformat(),),
    )
    conn.commit()
    conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fire every minute so each reminder's send_time can be matched exactly
    _scheduler.add_job(_check_reminders, CronTrigger(minute="*"), id="check_reminders")
    # Fire once — at the configured time on the last calendar day of each month
    _scheduler.add_job(
        _send_monthly_report,
        CronTrigger(day="last", hour=int(_report_h), minute=int(_report_m)),
        id="monthly_report",
    )
    # Daily SQLite backup at 03:00 local time
    _scheduler.add_job(_backup_db, CronTrigger(hour=3, minute=0), id="daily_backup")
    _promote_pending()  # heal any promotion missed while the app was down
    _scheduler.add_job(_promote_pending, CronTrigger(hour=0, minute=10), id="promote_probation")
    _scheduler.start()
    yield
    _scheduler.shutdown(wait=False)


app = FastAPI(title="Maid Tracker", lifespan=lifespan)

DATA_DIR = os.environ.get("DATA_DIR", "/data")
DB_PATH = os.path.join(DATA_DIR, "maid_tracker.db")

_SLIP_DIR = os.path.join(DATA_DIR, "slips")
_DOC_DIR = os.path.join(DATA_DIR, "documents")
os.makedirs(_SLIP_DIR, exist_ok=True)
os.makedirs(_DOC_DIR, exist_ok=True)

_ALLOWED_UPLOAD = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
_MAX_UPLOAD = 10 * 1024 * 1024  # 10MB
_UPLOAD_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def _save_upload(file: "UploadFile", dest_dir: str, basename: str) -> str:
    if file.content_type not in _ALLOWED_UPLOAD:
        raise HTTPException(400, f"Unsupported type: {file.content_type}")
    data = file.file.read()
    if len(data) > _MAX_UPLOAD:
        raise HTTPException(400, "File too large (max 10MB)")
    fname = f"{basename}{_UPLOAD_EXT[file.content_type]}"
    path = os.path.join(dest_dir, fname)
    with open(path, "wb") as f:
        f.write(data)
    return fname  # store relative filename in DB


def _finish_slip_upload(conn, emp_id: int, fname: str, already_paid: bool, label: str):
    """Shared tail for slip-upload routes: fetch name, close, push slip image if already paid."""
    emp_row = conn.execute(
        "SELECT name, notify_language FROM employees WHERE id=?",
        (emp_id,),
    ).fetchone()
    emp_name = emp_row["name"] if emp_row else ""
    language = (emp_row["notify_language"] if emp_row else None) or "th"
    conn.commit()
    conn.close()
    if already_paid:
        line_notify.notify_slip_image(
            emp_name=emp_name, slip_fname=fname, label=label, language=language
        )
    return {"slip_path": fname}


@app.get("/api/slips/public/{token}/{fname}")
def serve_slip_public(token: str, fname: str):
    """Public (no basic-auth) slip route for LINE image messages. HMAC-token validated."""
    secret = _MAID_LINE_CHANNEL_SECRET or "x"
    expected = hmac.new(secret.encode(), fname.encode(), hashlib.sha256).hexdigest()[
        :16
    ]
    if not hmac.compare_digest(token, expected):
        raise HTTPException(403, "Forbidden")
    path = os.path.join(_SLIP_DIR, os.path.basename(fname))
    if not os.path.exists(path):
        raise HTTPException(404, "Not found")
    return FileResponse(path)


@app.get("/api/slips/{fname}")
def serve_slip(fname: str):
    path = os.path.join(_SLIP_DIR, os.path.basename(fname))
    if not os.path.exists(path):
        raise HTTPException(404, "Not found")
    return FileResponse(path)


@app.get("/api/documents/{fname}")
def serve_document(fname: str):
    path = os.path.join(_DOC_DIR, os.path.basename(fname))
    if not os.path.exists(path):
        raise HTTPException(404, "Not found")
    return FileResponse(path)


_MAID_LINE_CHANNEL_SECRET = os.environ.get("MAID_LINE_CHANNEL_SECRET", "")

# ---------- HTTP Basic Auth ----------
# Set NGINX_BASIC_AUTH_USER + NGINX_BASIC_AUTH_PASS in .env to enable.
# If both are empty, auth is disabled (open access — safe inside LAN/VPN).
_BASIC_USER = os.environ.get("NGINX_BASIC_AUTH_USER", "").strip()
_BASIC_PASS = os.environ.get("NGINX_BASIC_AUTH_PASS", "").strip()

_AUTH_SKIP_PATHS = {"/webhook/line"}
_SESSION_MAX_AGE = 7 * 24 * 3600  # 7 days
_sessions: dict[str, float] = {}  # token → expiry timestamp


def _validate_basic(auth_header: str) -> bool:
    if not auth_header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth_header[6:]).decode()
        user, _, pw = decoded.partition(":")
        return hmac.compare_digest(
            user.encode(),
            _BASIC_USER.encode(),
        ) and hmac.compare_digest(pw.encode(), _BASIC_PASS.encode())
    except Exception:
        return False


@app.middleware("http")
async def basic_auth_middleware(request: Request, call_next):
    if not _BASIC_USER or request.url.path in _AUTH_SKIP_PATHS:
        return await call_next(request)

    now = time.time()

    # 1. Valid session cookie → pass through immediately
    token = request.cookies.get("maid_session")
    if token:
        expiry = _sessions.get(token)
        if expiry and expiry > now:
            return await call_next(request)
        _sessions.pop(token, None)  # expired — remove

    # 2. Valid Basic Auth → issue session cookie and pass through
    if _validate_basic(request.headers.get("Authorization", "")):
        new_token = secrets.token_hex(32)
        _sessions[new_token] = now + _SESSION_MAX_AGE
        response = await call_next(request)
        response.set_cookie(
            "maid_session",
            new_token,
            max_age=_SESSION_MAX_AGE,
            httponly=True,
            samesite="lax",
        )
        return response

    return Response(
        status_code=401,
        content="Authentication required",
        headers={"WWW-Authenticate": 'Basic realm="Maid Tracker"'},
    )


def _parse_target_date(text: str, today: date) -> date:
    """Return the attendance date the message refers to. Default: today."""
    if any(kw in text for kw in YESTERDAY_KEYWORDS):
        return today - timedelta(days=1)
    if any(kw in text for kw in TOMORROW_KEYWORDS):
        return today + timedelta(days=1)
    return today


def get_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_emp(conn, emp_id: int) -> dict:
    """Fetch employee row as dict, or close conn and raise 404."""
    row = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Employee not found")
    return dict(row)


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            nationality TEXT DEFAULT 'ไทย',
            phone TEXT,
            line_id TEXT,
            facebook TEXT,
            start_date TEXT NOT NULL,
            monthly_salary REAL NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            work_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('work','leave','holiday','compensatory')),
            note TEXT,
            UNIQUE(employee_id, work_date),
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        CREATE TABLE IF NOT EXISTS salary_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            period INTEGER NOT NULL CHECK(period IN (1, 2)),
            paid_at TEXT,
            UNIQUE(employee_id, year, month, period),
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            message TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,
            schedule_type TEXT NOT NULL,
            schedule_value TEXT NOT NULL,
            send_time TEXT NOT NULL DEFAULT '07:00',
            last_sent_date TEXT,
            created_at TEXT NOT NULL
        );
    """)
    # Migrate: add columns if they don't exist yet
    for col, definition in [
        ("end_date", "TEXT"),
        ("resign_note", "TEXT"),
        ("birth_date", "TEXT"),
    ]:
        try:
            c.execute(f"ALTER TABLE employees ADD COLUMN {col} {definition}")
        except Exception:
            pass
    try:
        c.execute("ALTER TABLE attendance ADD COLUMN half_day INTEGER DEFAULT 0")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE employees ADD COLUMN max_leave_carry REAL")
    except Exception:
        pass
    try:
        c.execute(
            "ALTER TABLE salary_payments ADD COLUMN leave_deduction_days REAL DEFAULT 0",
        )
    except Exception:
        pass
    # Holiday mode migration
    try:
        c.execute("ALTER TABLE employees ADD COLUMN holiday_mode TEXT DEFAULT 'sunday'")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE employees ADD COLUMN monthly_leave_days REAL DEFAULT 0")
    except Exception:
        pass
    # Probation mode migration
    for col, definition in [
        ("employment_status", "TEXT DEFAULT 'active'"),
        ("probation_daily_rate", "REAL"),
        ("monthly_start_date", "TEXT"),
        ("payment_method", "TEXT DEFAULT 'cash'"),
        ("notify_language", "TEXT DEFAULT 'th'"),
        ("payment_schedule", "TEXT DEFAULT 'biweekly'"),
        ("bank_name", "TEXT"),
        ("bank_account", "TEXT"),
        ("bank_account_name", "TEXT"),
    ]:
        try:
            c.execute(f"ALTER TABLE employees ADD COLUMN {col} {definition}")
        except Exception:
            pass
    # First month leave days (probation → active transition)
    try:
        c.execute("ALTER TABLE employees ADD COLUMN first_month_leave_days REAL DEFAULT 0")
    except Exception:
        pass
    # Slip path on monthly payments
    try:
        c.execute("ALTER TABLE salary_payments ADD COLUMN slip_path TEXT")
    except Exception:
        pass
    # Payer on monthly payments (daily_payments + employee_documents are altered
    # below, after their CREATE — those tables may not exist yet on a fresh DB).
    try:
        c.execute("ALTER TABLE salary_payments ADD COLUMN paid_by TEXT")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE salary_payments ADD COLUMN amount REAL")
    except sqlite3.OperationalError:
        pass
    # New tables
    c.executescript("""
        CREATE TABLE IF NOT EXISTS daily_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            work_date TEXT NOT NULL,
            amount REAL NOT NULL,
            paid_at TEXT,
            slip_path TEXT,
            UNIQUE(employee_id, work_date),
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        CREATE TABLE IF NOT EXISTS employee_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            doc_type TEXT NOT NULL,
            file_path TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        CREATE TABLE IF NOT EXISTS special_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            paid_on TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            reason TEXT NOT NULL,
            paid_by TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(employee_id) REFERENCES employees(id)
        );
        CREATE INDEX IF NOT EXISTS idx_special_payments_employee_date
            ON special_payments(employee_id, paid_on);
    """)
    # Payer on daily payments + custom label on 'other' documents (post-CREATE).
    try:
        c.execute("ALTER TABLE daily_payments ADD COLUMN paid_by TEXT")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE employee_documents ADD COLUMN doc_label TEXT")
    except Exception:
        pass
    try:
        c.execute("ALTER TABLE reminders ADD COLUMN message_i18n TEXT")
    except Exception:
        pass
    conn.commit()
    conn.close()


init_db()


def _seed_default_reminders():
    """Insert default reminders on first run (only if the table is empty)."""
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM reminders").fetchone()[0]
    if count == 0:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO reminders (name, message, enabled, schedule_type, schedule_value, send_time, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                "เปลี่ยนผ้าปูที่นอน",
                "🛏️ วันนี้เปลี่ยนผ้าปูที่นอนด้วยนะคะ",
                1,
                "month_day_digit",
                "0",
                "07:00",
                now_str,
            ),
        )
        conn.execute(
            "INSERT INTO reminders (name, message, enabled, schedule_type, schedule_value, send_time, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                "ล้างห้องน้ำ",
                "🚿 วันนี้ล้างห้องน้ำด้วยนะคะ",
                1,
                "weekday",
                "0,3",
                "07:00",
                now_str,
            ),
        )
        conn.commit()
    conn.close()


_seed_default_reminders()


def _should_fire_today(r: dict, today: date) -> bool:
    stype = r["schedule_type"]
    sval = r["schedule_value"]
    if stype == "month_day_digit":
        digits = [d.strip() for d in sval.split(",") if d.strip()]
        return any(str(today.day).endswith(d) for d in digits)
    if stype == "weekday":
        days = [int(d.strip()) for d in sval.split(",") if d.strip()]
        return today.weekday() in days
    return False


def _active_notify_langs():
    """Distinct non-Thai notify languages among currently-employed staff."""
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT notify_language FROM employees "
        "WHERE end_date IS NULL AND notify_language IS NOT NULL "
        "AND notify_language != 'th'",
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def _check_reminders():
    tz = _TZ
    now = datetime.now(tz)
    today_str = now.strftime("%Y-%m-%d")
    current_hm = now.strftime("%H:%M")
    today = now.date()

    conn = get_db()
    rows = conn.execute("SELECT * FROM reminders WHERE enabled=1").fetchall()
    conn.close()

    for row in rows:
        r = dict(row)
        if r["send_time"] != current_hm:
            continue
        if r.get("last_sent_date") == today_str:
            continue
        if not _should_fire_today(r, today):
            continue

        mi18n = r.get("message_i18n")
        if not mi18n:
            tr = reminder_i18n.lookup(r["message"])
            if tr:
                mi18n = json.dumps(tr, ensure_ascii=False)
                c2 = get_db()
                c2.execute(
                    "UPDATE reminders SET message_i18n=? WHERE id=?",
                    (mi18n, r["id"]),
                )
                c2.commit()
                c2.close()

        line_notify.notify_reminder(
            r["name"], r["message"],
            message_i18n=mi18n,
            active_langs=_active_notify_langs(),
        )

        conn = get_db()
        conn.execute(
            "UPDATE reminders SET last_sent_date=? WHERE id=?",
            (today_str, r["id"]),
        )
        conn.commit()
        conn.close()


_monthly_report_last_sent: str = ""  # guard against double-fire within the same minute


def _send_monthly_report():
    """Triggered by CronTrigger on the last day of each month at MONTHLY_REPORT_TIME."""
    global _monthly_report_last_sent

    tz = _TZ
    month_key = datetime.now(tz).strftime("%Y-%m")
    if _monthly_report_last_sent == month_key:
        return

    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, start_date, monthly_salary, employment_status, "
        "probation_daily_rate, monthly_start_date, notify_language FROM employees "
        "WHERE end_date IS NULL OR end_date=''",
    ).fetchall()
    conn.close()

    line_notify.notify_monthly_report([dict(r) for r in rows])
    _monthly_report_last_sent = month_key


# ---------- Pydantic models ----------


def _age_from_birth(bd: str | None) -> int | None:
    """Years from birth_date to today; None if unparseable or in the future."""
    try:
        b = date.fromisoformat(bd)
    except (ValueError, TypeError):
        return None
    t = date.today()
    age = t.year - b.year - ((t.month, t.day) < (b.month, b.day))
    return age if age >= 0 else None


class EmployeeCreate(BaseModel):
    name: str
    age: int | None = None
    birth_date: str | None = None  # YYYY-MM-DD; when set, age is derived on read
    nationality: str = "ไทย"
    phone: str | None = None
    line_id: str | None = None
    facebook: str | None = None
    start_date: str
    monthly_salary: float
    max_leave_carry: float | None = (
        None  # max leave-debt days (sunday) / max accumulated days (monthly)
    )
    holiday_mode: str = "sunday"  # 'sunday' | 'monthly'
    monthly_leave_days: float = 0.0  # leave days credited per month (monthly mode only)
    employment_status: str = "active"  # 'probation' | 'active'
    probation_daily_rate: float | None = None
    payment_method: str = "cash"  # 'cash' | 'transfer'
    bank_name: str | None = None  # transfer only
    bank_account: str | None = None  # transfer only
    bank_account_name: str | None = None  # transfer only
    notify_language: str = "th"  # 'th'|'my'|'en'|'lo'|'km' — appended translation
    payment_schedule: str = "biweekly"  # 'biweekly' (15th+end) | 'monthly' (single lump at end)


class AttendanceUpdate(BaseModel):
    work_date: str
    status: str
    note: str | None = None
    half_day: bool = False


class ResignRequest(BaseModel):
    end_date: str
    resign_note: str | None = None


class ReminderCreate(BaseModel):
    name: str
    message: str
    enabled: bool = True
    schedule_type: str  # 'month_day_digit' | 'weekday'
    schedule_value: str  # digits: "0" or "0,5" | weekdays: "0,3" (0=Mon…6=Sun)
    send_time: str = "07:00"


class SpecialPaymentInput(BaseModel):
    paid_on: str
    amount: float
    reason: str
    paid_by: str | None = None


def _validate_special_payment(payment: SpecialPaymentInput) -> tuple[str, float, str, str | None]:
    try:
        paid_on = date.fromisoformat(payment.paid_on).isoformat()
    except ValueError:
        raise HTTPException(400, "Invalid payment date") from None
    if len(payment.paid_on) != 10 or paid_on != payment.paid_on:
        raise HTTPException(400, "Invalid payment date")
    if not math.isfinite(payment.amount) or payment.amount <= 0 or round(payment.amount, 2) <= 0:
        raise HTTPException(400, "Amount must be greater than zero")
    reason = payment.reason.strip()
    if not reason or len(reason) > 200:
        raise HTTPException(400, "Reason must be 1-200 characters")
    payer = (payment.paid_by or "").strip() or None
    if payer and len(payer) > 40:
        raise HTTPException(400, "Payer must be at most 40 characters")
    return paid_on, round(payment.amount, 2), reason, payer


# ---------- Employee endpoints ----------


@app.get("/api/employees")
def list_employees():
    conn = get_db()
    rows = conn.execute("SELECT * FROM employees ORDER BY name").fetchall()
    conn.close()
    today = date.today()
    result = []
    for row in rows:
        emp = dict(row)
        if emp.get("birth_date"):
            emp["age"] = _age_from_birth(emp["birth_date"])
        start = date.fromisoformat(emp["start_date"])
        end = date.fromisoformat(emp["end_date"]) if emp.get("end_date") else today
        emp["total_days_employed"] = (end - start).days + 1
        result.append(emp)
    return result


@app.post("/api/employees", status_code=201)
def create_employee(emp: EmployeeCreate):
    conn = get_db()
    c = conn.cursor()
    c.execute(
        "INSERT INTO employees (name,age,birth_date,nationality,phone,line_id,facebook,start_date,monthly_salary,"
        "max_leave_carry,holiday_mode,monthly_leave_days,employment_status,probation_daily_rate,payment_method,bank_name,bank_account,bank_account_name,notify_language,payment_schedule) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            emp.name,
            emp.age,
            emp.birth_date,
            emp.nationality,
            emp.phone,
            emp.line_id,
            emp.facebook,
            emp.start_date,
            emp.monthly_salary,
            emp.max_leave_carry,
            emp.holiday_mode,
            emp.monthly_leave_days,
            emp.employment_status,
            emp.probation_daily_rate,
            emp.payment_method,
            emp.bank_name,
            emp.bank_account,
            emp.bank_account_name,
            emp.notify_language,
            emp.payment_schedule,
        ),
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id}


@app.get("/api/employees/{emp_id}")
def get_employee(emp_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM employees WHERE id=?", (emp_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Employee not found")
    emp = dict(row)
    if emp.get("birth_date"):
        emp["age"] = _age_from_birth(emp["birth_date"])
    start = date.fromisoformat(emp["start_date"])
    today = date.today()
    end = date.fromisoformat(emp["end_date"]) if emp.get("end_date") else today
    emp["total_days_employed"] = (end - start).days + 1
    return emp


@app.put("/api/employees/{emp_id}")
def update_employee(emp_id: int, emp: EmployeeCreate):
    conn = get_db()
    c = conn.cursor()
    c.execute(
        "UPDATE employees SET name=?,age=?,birth_date=?,nationality=?,phone=?,line_id=?,facebook=?,start_date=?,monthly_salary=?,"
        "max_leave_carry=?,holiday_mode=?,monthly_leave_days=?,probation_daily_rate=?,payment_method=?,bank_name=?,bank_account=?,bank_account_name=?,notify_language=?,payment_schedule=? WHERE id=?",
        (
            emp.name,
            emp.age,
            emp.birth_date,
            emp.nationality,
            emp.phone,
            emp.line_id,
            emp.facebook,
            emp.start_date,
            emp.monthly_salary,
            emp.max_leave_carry,
            emp.holiday_mode,
            emp.monthly_leave_days,
            emp.probation_daily_rate,
            emp.payment_method,
            emp.bank_name,
            emp.bank_account,
            emp.bank_account_name,
            emp.notify_language,
            emp.payment_schedule,
            emp_id,
        ),
    )
    if c.rowcount == 0:
        conn.close()
        raise HTTPException(404, "Employee not found")
    conn.commit()
    conn.close()
    return {"message": "updated"}


class PassProbationRequest(BaseModel):
    pass_date: str  # YYYY-MM-DD


@app.post("/api/employees/{emp_id}/pass-probation")
def pass_probation(emp_id: int, req: PassProbationRequest):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    if emp["employment_status"] != "probation":
        conn.close()
        raise HTTPException(400, "Employee is not in probation")
    if req.pass_date < emp["start_date"]:
        conn.close()
        raise HTTPException(400, "pass_date before start_date")
    # Monthly pay starts on the 1st: the whole pass-month stays daily, the monthly
    # lump begins the 1st of the next month (or this month if passed on the 1st).
    pd = date.fromisoformat(req.pass_date)
    if pd.day == 1:
        anchor = pd
    elif pd.month == 12:
        anchor = date(pd.year + 1, 1, 1)
    else:
        anchor = date(pd.year, pd.month + 1, 1)
    # Transition month is now always a full month → credit full monthly_leave_days.
    conn.execute(
        "UPDATE employees SET monthly_start_date=?, first_month_leave_days=? WHERE id=?",
        (anchor.isoformat(), emp["monthly_leave_days"] or 0.0, emp_id),
    )
    conn.commit()
    conn.close()
    # Flip to active now if the anchor is already here (passed on the 1st / backdated).
    _promote_pending()
    # Congratulate via LINE (Thai + maid's own language) with next-month benefits.
    line_notify.notify_pass_probation(
        emp_name=emp["name"],
        pass_date=req.pass_date,
        monthly_start_date=anchor,
        monthly_salary=emp["monthly_salary"],
        payment_schedule=emp.get("payment_schedule") or "biweekly",
        holiday_mode=emp.get("holiday_mode") or "sunday",
        monthly_leave_days=emp.get("monthly_leave_days") or 0.0,
        language=emp.get("notify_language") or "th",
    )
    return {"message": "passed", "monthly_start_date": anchor.isoformat()}


@app.delete("/api/employees/{emp_id}/pass-probation")
def undo_pass_probation(emp_id: int):
    conn = get_db()
    conn.execute(
        "UPDATE employees SET employment_status='probation', monthly_start_date=NULL WHERE id=?",
        (emp_id,),
    )
    conn.commit()
    conn.close()
    return {"message": "reverted"}


@app.delete("/api/employees/{emp_id}")
def delete_employee(emp_id: int):
    conn = get_db()

    # Remove uploaded files from disk before deleting DB rows.
    for row in conn.execute(
        "SELECT file_path FROM employee_documents WHERE employee_id=?",
        (emp_id,),
    ).fetchall():
        if row["file_path"]:
            fpath = os.path.join(_DOC_DIR, os.path.basename(row["file_path"]))
            if os.path.exists(fpath):
                os.remove(fpath)
    for table in ("daily_payments", "salary_payments"):
        for row in conn.execute(
            f"SELECT slip_path FROM {table} WHERE employee_id=? AND slip_path IS NOT NULL",
            (emp_id,),
        ).fetchall():
            if row["slip_path"]:
                fpath = os.path.join(_SLIP_DIR, os.path.basename(row["slip_path"]))
                if os.path.exists(fpath):
                    os.remove(fpath)

    conn.execute("DELETE FROM attendance WHERE employee_id=?", (emp_id,))
    conn.execute("DELETE FROM salary_payments WHERE employee_id=?", (emp_id,))
    conn.execute("DELETE FROM daily_payments WHERE employee_id=?", (emp_id,))
    conn.execute("DELETE FROM special_payments WHERE employee_id=?", (emp_id,))
    conn.execute("DELETE FROM employee_documents WHERE employee_id=?", (emp_id,))
    conn.execute("DELETE FROM employees WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()
    return {"message": "deleted"}


# ---------- Resign endpoints ----------


@app.post("/api/employees/{emp_id}/resign")
def resign_employee(emp_id: int, req: ResignRequest):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    conn.execute(
        "UPDATE employees SET end_date=?, resign_note=? WHERE id=?",
        (req.end_date, req.resign_note, emp_id),
    )
    conn.commit()
    conn.close()

    anchor = _anchor_of(emp)
    line_notify.notify_resign(
        emp_id=emp_id,
        emp_name=emp["name"],
        end_date_str=req.end_date,
        resign_note=req.resign_note,
        start_date=date.fromisoformat(emp["start_date"]),
        monthly_salary=emp["monthly_salary"],
        employment_status=emp.get("employment_status"),
        probation_daily_rate=emp.get("probation_daily_rate") or 0.0,
        language=emp.get("notify_language", "th"),
        holiday_mode=emp.get("holiday_mode", "sunday"),
        monthly_leave_days=emp.get("monthly_leave_days") or 0.0,
        max_leave_carry=emp.get("max_leave_carry"),
        monthly_start_date=anchor,
        first_month_leave_days=emp.get("first_month_leave_days") or 0.0,
    )

    return {"message": "resigned"}


@app.delete("/api/employees/{emp_id}/resign")
def cancel_resign(emp_id: int):
    conn = get_db()
    # Fetch employee name before clearing resign data
    emp = conn.execute(
        "SELECT name, notify_language FROM employees WHERE id=?", (emp_id,)
    ).fetchone()
    emp_name = emp["name"] if emp else None
    language = (emp["notify_language"] if emp else None) or "th"
    conn.execute(
        "UPDATE employees SET end_date=NULL, resign_note=NULL WHERE id=?",
        (emp_id,),
    )
    conn.commit()
    conn.close()

    if emp_name:
        line_notify.notify_cancel_resign(emp_name=emp_name, language=language)

    return {"message": "cancelled"}


@app.get("/api/employees/{emp_id}/resign-summary")
def get_resign_summary(emp_id: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    if not emp.get("end_date"):
        conn.close()
        raise HTTPException(400, "ยังไม่ได้แจ้งลาออก")

    start_date = date.fromisoformat(emp["start_date"])
    anchor = _anchor_of(emp)
    end_date = date.fromisoformat(emp["end_date"])
    conn.close()

    if emp.get("employment_status") == "probation":
        s = compute_probation_resign(
            emp_id,
            start_date,
            end_date,
            emp.get("probation_daily_rate") or 0.0,
        )
        return {
            "end_date": emp["end_date"],
            "resign_note": emp.get("resign_note"),
            "monthly_salary": emp["monthly_salary"],
            "daily_rate": s["daily_rate"],
            "working_days_in_month": working_days_in_month(
                end_date.year,
                end_date.month,
            ),
            "billable_days": s["total_days"],
            "base_salary": s["base_salary"],
            "total_compensatory_days": 0,
            "total_leave_days": 0,
            "cumulative_balance": 0,
            "balance_amount": s["balance_amount"],
            "final_amount": s["final_amount"],
            "probation": True,
        }

    s = compute_resign_summary(
        emp_id,
        anchor,
        end_date,
        emp["monthly_salary"],
        holiday_mode=emp.get("holiday_mode", "sunday"),
        monthly_leave_days=emp.get("monthly_leave_days") or 0.0,
        max_leave_carry=emp.get("max_leave_carry"),
        monthly_start_date=anchor,
        first_month_leave_days=emp.get("first_month_leave_days") or 0.0,
    )

    return {
        "end_date": emp["end_date"],
        "resign_note": emp.get("resign_note"),
        "monthly_salary": emp["monthly_salary"],
        "daily_rate": s["daily_rate"],
        "working_days_in_month": working_days_in_month(end_date.year, end_date.month),
        "billable_days": round(s["base_salary"] / s["daily_rate"])
        if s["daily_rate"]
        else 0,
        "base_salary": s["base_salary"],
        "total_compensatory_days": s["total_comp"],
        "total_leave_days": s["total_leave"],
        "cumulative_balance": s["cumulative_balance"],
        "balance_amount": s["balance_amount"],
        "final_amount": s["final_amount"],
    }


# ---------- Attendance endpoints ----------


@app.get("/api/employees/{emp_id}/attendance")
def get_attendance(emp_id: int, year: int, month: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    start_date = date.fromisoformat(emp["start_date"])
    holiday_mode = emp.get("holiday_mode") or "sunday"
    is_probation = emp.get("employment_status") == "probation"
    today = date.today()

    rows = conn.execute(
        "SELECT work_date, status, note, half_day FROM attendance WHERE employee_id=? AND work_date LIKE ?",
        (emp_id, f"{year}-{month:02d}-%"),
    ).fetchall()
    conn.close()

    saved = {r["work_date"]: dict(r) for r in rows}

    _, n = calendar.monthrange(year, month)
    result = []
    for day in range(1, n + 1):
        d = date(year, month, day)
        ds = d.isoformat()
        if d < start_date:
            result.append(
                {
                    "date": ds,
                    "status": "before_start",
                    "note": None,
                    "half_day": False,
                    "is_future": False,
                },
            )
            continue
        is_future = d > today
        if ds in saved:
            r = saved[ds]
            result.append(
                {
                    "date": ds,
                    "status": r["status"],
                    "note": r["note"],
                    "half_day": bool(r["half_day"]),
                    "is_future": is_future,
                },
            )
        else:
            # Probation: every day present by default (paid daily); mark absences only.
            default = "work" if is_probation else default_status(d, holiday_mode)
            result.append(
                {
                    "date": ds,
                    "status": default,
                    "note": None,
                    "half_day": False,
                    "is_future": is_future,
                },
            )
    return result


@app.post("/api/employees/{emp_id}/attendance")
def upsert_attendance(emp_id: int, att: AttendanceUpdate):
    if att.status not in ("work", "leave", "holiday", "compensatory"):
        raise HTTPException(400, "Invalid status")
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    # Probation: 'leave' is repurposed as "ขาด/absent" (unpaid that day). Comp/holiday N/A.
    if emp.get("employment_status") == "probation" and att.status in (
        "compensatory",
        "holiday",
    ):
        conn.close()
        raise HTTPException(400, "Compensatory/holiday not applicable during probation")
    holiday_mode = emp["holiday_mode"] or "sunday"
    # Monthly mode: reject compensatory / holiday — those concepts don't apply
    if holiday_mode == "monthly" and att.status in ("compensatory", "holiday"):
        conn.close()
        raise HTTPException(
            400,
            "Compensatory/holiday status not applicable in monthly-leave mode",
        )

    # Capture previous record before overwriting (needed for cancel detection)
    prev = conn.execute(
        "SELECT status, half_day FROM attendance WHERE employee_id=? AND work_date=?",
        (emp_id, att.work_date),
    ).fetchone()
    prev_status = prev["status"] if prev else None
    prev_half_day = bool(prev["half_day"]) if prev else False

    conn.execute(
        "INSERT INTO attendance (employee_id, work_date, status, note, half_day) VALUES (?,?,?,?,?) "
        "ON CONFLICT(employee_id, work_date) DO UPDATE SET status=excluded.status, note=excluded.note, half_day=excluded.half_day",
        (emp_id, att.work_date, att.status, att.note, int(att.half_day)),
    )
    conn.commit()
    conn.close()

    start_date = date.fromisoformat(emp["start_date"])
    monthly_salary = emp["monthly_salary"]

    # Probation uses daily pay — skip monthly-framed LINE leave/cancel notifications.
    if emp.get("employment_status") == "probation":
        return {"message": "saved"}

    if att.status in ("leave", "compensatory"):
        # New leave/comp recorded
        line_notify.notify_attendance(
            emp_id=emp_id,
            emp_name=emp["name"],
            work_date=att.work_date,
            status=att.status,
            half_day=att.half_day,
            start_date=start_date,
            monthly_salary=monthly_salary,
            language=emp.get("notify_language", "th"),
        )
    elif att.status in ("work", "holiday") and prev_status in ("leave", "compensatory"):
        # Cancelled a previously recorded leave or compensatory day
        line_notify.notify_cancel_attendance(
            emp_id=emp_id,
            emp_name=emp["name"],
            work_date=att.work_date,
            prev_status=prev_status,
            prev_half_day=prev_half_day,
            start_date=start_date,
            monthly_salary=monthly_salary,
            language=emp.get("notify_language", "th"),
        )

    return {"message": "saved"}


@app.delete("/api/employees/{emp_id}/attendance/{work_date}")
def delete_attendance(emp_id: int, work_date: str):
    """Remove an attendance record (used to un-mark a probation work day)."""
    conn = get_db()
    conn.execute(
        "DELETE FROM attendance WHERE employee_id=? AND work_date=?",
        (emp_id, work_date),
    )
    # Drop any unpaid daily-payment placeholder for that day; keep paid rows for the record
    conn.execute(
        "DELETE FROM daily_payments WHERE employee_id=? AND work_date=? AND paid_at IS NULL",
        (emp_id, work_date),
    )
    conn.commit()
    conn.close()
    return {"message": "deleted"}


@app.get("/api/employees/{emp_id}/leave-balance")
def get_leave_balance(emp_id: int):
    """Monthly-mode: return current accumulated leave balance."""
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    conn.close()
    if (emp.get("holiday_mode") or "sunday") != "monthly":
        raise HTTPException(400, "leave-balance only applies to monthly holiday mode")
    start_date = date.fromisoformat(emp["start_date"])
    anchor = _anchor_of(emp)
    lb = compute_monthly_leave_balance(
        emp_id,
        anchor,
        emp.get("monthly_leave_days") or 0.0,
        emp.get("max_leave_carry"),
        monthly_start_date=anchor,
        first_month_leave_days=emp.get("first_month_leave_days") or 0.0,
    )
    return lb


@app.get("/api/employees/{emp_id}/leaves")
def get_leaves(emp_id: int):
    conn = get_db()
    emp = conn.execute("SELECT id FROM employees WHERE id=?", (emp_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee not found")
    rows = conn.execute(
        "SELECT work_date, note FROM attendance WHERE employee_id=? AND status='leave' ORDER BY work_date DESC",
        (emp_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------- Payment endpoints ----------


@app.get("/api/employees/{emp_id}/payments")
def get_payments(emp_id: int, year: int, month: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)

    start_date = date.fromisoformat(emp["start_date"])
    # Still in probation → no monthly periods at all (pay is daily via daily-payments)
    if emp.get("employment_status") == "probation":
        conn.close()
        return []
    anchor = _anchor_of(emp)
    end_date = date.fromisoformat(emp["end_date"]) if emp.get("end_date") else None

    _, n = calendar.monthrange(year, month)
    last_day = date(year, month, n)
    mid_day = date(year, month, 15)

    # Paid status for this month
    paid_rows = conn.execute(
        "SELECT period, paid_at, slip_path, paid_by, amount FROM salary_payments WHERE employee_id=? AND year=? AND month=?",
        (emp_id, year, month),
    ).fetchall()
    paid_map = {r["period"]: r["paid_at"] for r in paid_rows}
    slip_map = {r["period"]: r["slip_path"] for r in paid_rows}
    payer_map = {r["period"]: r["paid_by"] for r in paid_rows}
    amount_map = {r["period"]: r["amount"] for r in paid_rows}
    conn.close()

    schedule = emp.get("payment_schedule") or "biweekly"
    result = []

    # Period 1 (15th) — skip for 'monthly' schedule, or if started after 15th / resigned before 15th
    if schedule == "biweekly" and anchor <= mid_day and (end_date is None or end_date >= mid_day):
        p1_amount, _, _ = _compute_period_amount(emp, year, month, 1)
        result.append(
            {
                "period": 1,
                "due_date": mid_day.isoformat(),
                "amount": amount_map.get(1) if paid_map.get(1) and amount_map.get(1) is not None else p1_amount,
                "leave_deduction_days": 0.0,
                "deduction_amount": 0.0,
                "paid": bool(paid_map.get(1)),
                "paid_at": paid_map.get(1),
                "slip_path": slip_map.get(1),
                "paid_by": payer_map.get(1),
            },
        )

    # Period 2 (last day or resignation date if resigned this month)
    period2_due = last_day
    if end_date and end_date.year == year and end_date.month == month:
        period2_due = end_date

    if anchor <= last_day and (end_date is None or end_date >= date(year, month, 1)):
        p2_amount, p2_ded_days, p2_ded_amount = _compute_period_amount(
            emp, year, month, 2,
        )
        result.append(
            {
                "period": 2,
                "due_date": period2_due.isoformat(),
                "amount": amount_map.get(2) if paid_map.get(2) and amount_map.get(2) is not None else p2_amount,
                "leave_deduction_days": round(p2_ded_days, 2),
                "deduction_amount": round(p2_ded_amount, 2),
                "paid": bool(paid_map.get(2)),
                "paid_at": paid_map.get(2),
                "slip_path": slip_map.get(2),
                "paid_by": payer_map.get(2),
            },
        )

    return result


@app.post("/api/employees/{emp_id}/payments/{period}/slip")
def upload_period_slip(
    emp_id: int,
    period: int,
    year: int,
    month: int,
    file: UploadFile = File(...),
):
    if period not in (1, 2):
        raise HTTPException(400, "Invalid period")
    fname = _save_upload(file, _SLIP_DIR, f"slip_{emp_id}_{year}{month:02d}_p{period}")
    conn = get_db()
    conn.execute(
        "INSERT INTO salary_payments (employee_id, year, month, period, slip_path) VALUES (?,?,?,?,?) "
        "ON CONFLICT(employee_id, year, month, period) DO UPDATE SET slip_path=excluded.slip_path",
        (emp_id, year, month, period, fname),
    )
    row = conn.execute(
        "SELECT paid_at FROM salary_payments WHERE employee_id=? AND year=? AND month=? AND period=?",
        (emp_id, year, month, period),
    ).fetchone()
    already_paid = bool(row and row["paid_at"])
    month_name = line_notify.THAI_MONTHS[month]
    period_label = f"รอบที่ {period} ({'วันที่ 15' if period == 1 else 'สิ้นเดือน'})"
    return _finish_slip_upload(
        conn,
        emp_id,
        fname,
        already_paid,
        f"{month_name} {year} {period_label}",
    )


@app.post("/api/employees/{emp_id}/daily-payments/{work_date}/slip")
def upload_daily_slip(emp_id: int, work_date: str, file: UploadFile = File(...)):
    fname = _save_upload(file, _SLIP_DIR, f"slip_{emp_id}_daily_{work_date}")
    conn = get_db()
    cur = conn.execute(
        "UPDATE daily_payments SET slip_path=? WHERE employee_id=? AND work_date=?",
        (fname, emp_id, work_date),
    )
    if cur.rowcount == 0:
        conn.execute(
            "INSERT INTO daily_payments (employee_id, work_date, amount, slip_path) VALUES (?,?,0,?)",
            (emp_id, work_date, fname),
        )
    row = conn.execute(
        "SELECT paid_at FROM daily_payments WHERE employee_id=? AND work_date=?",
        (emp_id, work_date),
    ).fetchone()
    already_paid = bool(row and row["paid_at"])
    return _finish_slip_upload(conn, emp_id, fname, already_paid, f"วันที่ {work_date}")


@app.post("/api/employees/{emp_id}/documents")
def upload_documents(
    emp_id: int,
    doc_type: str = Form(...),
    doc_label: str = Form(""),
    files: list[UploadFile] = File(...),
):
    # doc_type stays an enum so it's safe to embed in the saved filename.
    if doc_type not in ("id_card", "passport", "other"):
        raise HTTPException(400, "Invalid doc_type")
    # Free-text label only meaningful for 'other'; display-only, never in a path.
    label = (doc_label or "").strip()[:80] if doc_type == "other" else None
    conn = get_db()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    saved = []
    for i, file in enumerate(files):
        fname = _save_upload(
            file,
            _DOC_DIR,
            f"doc_{emp_id}_{doc_type}_{int(datetime.now().timestamp())}_{i}",
        )
        conn.execute(
            "INSERT INTO employee_documents (employee_id, doc_type, doc_label, file_path, uploaded_at) VALUES (?,?,?,?,?)",
            (emp_id, doc_type, label, fname, now),
        )
        saved.append(fname)
    conn.commit()
    conn.close()
    return {"saved": saved}


@app.get("/api/employees/{emp_id}/documents")
def list_documents(emp_id: int):
    conn = get_db()
    rows = conn.execute(
        "SELECT id, doc_type, doc_label, file_path, uploaded_at FROM employee_documents WHERE employee_id=? ORDER BY uploaded_at",
        (emp_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.delete("/api/employees/{emp_id}/documents/{doc_id}")
def delete_document(emp_id: int, doc_id: int):
    conn = get_db()
    row = conn.execute(
        "SELECT file_path FROM employee_documents WHERE id=? AND employee_id=?",
        (doc_id, emp_id),
    ).fetchone()
    if row:
        fpath = os.path.join(_DOC_DIR, os.path.basename(row["file_path"]))
        if os.path.exists(fpath):
            os.remove(fpath)
        conn.execute("DELETE FROM employee_documents WHERE id=?", (doc_id,))
        conn.commit()
    conn.close()
    return {"message": "deleted"}


@app.post("/api/employees/{emp_id}/payments/{period}/toggle")
def toggle_payment(emp_id: int, period: int, year: int, month: int, paid_by: str = ""):
    if period not in (1, 2):
        raise HTTPException(400, "Invalid period")
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    start_date = date.fromisoformat(emp["start_date"])

    existing = conn.execute(
        "SELECT paid_at, slip_path FROM salary_payments WHERE employee_id=? AND year=? AND month=? AND period=?",
        (emp_id, year, month, period),
    ).fetchone()
    slip_fname = existing["slip_path"] if existing else None

    amount, toggle_deduction_days, toggle_deduction_amount = _compute_period_amount(
        emp,
        year,
        month,
        period,
    )

    payer = (paid_by or "").strip()[:40] or None
    if existing and existing["paid_at"]:
        conn.execute(
            "UPDATE salary_payments SET paid_at=NULL, leave_deduction_days=0, paid_by=NULL, amount=NULL "
            "WHERE employee_id=? AND year=? AND month=? AND period=?",
            (emp_id, year, month, period),
        )
        paid_at = None
    else:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn.execute(
            "INSERT INTO salary_payments (employee_id, year, month, period, paid_at, leave_deduction_days, paid_by, amount) "
            "VALUES (?,?,?,?,?,?,?,?) "
            "ON CONFLICT(employee_id, year, month, period) DO UPDATE SET "
            "paid_at=excluded.paid_at, leave_deduction_days=excluded.leave_deduction_days, "
            "paid_by=excluded.paid_by, amount=excluded.amount",
            (emp_id, year, month, period, now, round(toggle_deduction_days, 2), payer, round(amount, 2)),
        )
        paid_at = now

    conn.commit()
    conn.close()

    if paid_at:
        line_notify.notify_payment(
            emp_id=emp_id,
            emp_name=emp["name"],
            year=year,
            month=month,
            period=period,
            amount=round(amount, 2),
            paid_at=paid_at,
            start_date=start_date,
            monthly_salary=emp["monthly_salary"],
            deduction_days=toggle_deduction_days,
            deduction_amount=toggle_deduction_amount,
            paid_by=payer,
            slip_fname=slip_fname,
            language=emp.get("notify_language", "th"),
        )

    return {"paid": bool(paid_at), "paid_at": paid_at}


@app.get("/api/employees/{emp_id}/special-payments")
def list_special_payments(emp_id: int):
    conn = get_db()
    _fetch_emp(conn, emp_id)
    rows = conn.execute(
        "SELECT id, paid_on, amount, reason, paid_by FROM special_payments "
        "WHERE employee_id=? ORDER BY paid_on DESC, id DESC", (emp_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/api/employees/{emp_id}/special-payments", status_code=201)
def create_special_payment(emp_id: int, payment: SpecialPaymentInput):
    values = _validate_special_payment(payment)
    conn = get_db()
    _fetch_emp(conn, emp_id)
    cursor = conn.execute(
        "INSERT INTO special_payments (employee_id, paid_on, amount, reason, paid_by) "
        "VALUES (?,?,?,?,?)", (emp_id, *values),
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"id": new_id}


@app.put("/api/employees/{emp_id}/special-payments/{payment_id}")
def update_special_payment(emp_id: int, payment_id: int, payment: SpecialPaymentInput):
    values = _validate_special_payment(payment)
    conn = get_db()
    _fetch_emp(conn, emp_id)
    cursor = conn.execute(
        "UPDATE special_payments SET paid_on=?, amount=?, reason=?, paid_by=? "
        "WHERE id=? AND employee_id=?", (*values, payment_id, emp_id),
    )
    if not cursor.rowcount:
        conn.close()
        raise HTTPException(404, "Special payment not found")
    conn.commit()
    conn.close()
    return {"id": payment_id}


@app.delete("/api/employees/{emp_id}/special-payments/{payment_id}")
def delete_special_payment(emp_id: int, payment_id: int):
    conn = get_db()
    _fetch_emp(conn, emp_id)
    cursor = conn.execute(
        "DELETE FROM special_payments WHERE id=? AND employee_id=?", (payment_id, emp_id),
    )
    if not cursor.rowcount:
        conn.close()
        raise HTTPException(404, "Special payment not found")
    conn.commit()
    conn.close()
    return {"message": "deleted"}


@app.get("/api/employees/{emp_id}/payment-history")
def get_payment_history(emp_id: int):
    """Paid-only ledger grouped by the salary/work month or special payment date."""
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    salary_rows = conn.execute(
        "SELECT year, month, period, paid_at, paid_by, amount FROM salary_payments "
        "WHERE employee_id=? AND paid_at IS NOT NULL ORDER BY year DESC, month DESC, period DESC",
        (emp_id,),
    ).fetchall()
    daily_rows = conn.execute(
        "SELECT work_date, amount, paid_at, paid_by FROM daily_payments "
        "WHERE employee_id=? AND paid_at IS NOT NULL ORDER BY work_date DESC", (emp_id,),
    ).fetchall()
    special_rows = conn.execute(
        "SELECT id, paid_on, amount, reason, paid_by FROM special_payments "
        "WHERE employee_id=? ORDER BY paid_on DESC, id DESC", (emp_id,),
    ).fetchall()
    conn.close()

    months: dict[tuple[int, int], dict] = {}
    totals = {"salary": 0.0, "daily": 0.0, "special": 0.0, "all": 0.0}

    def add(year: int, month: int, item: dict):
        key = (year, month)
        group = months.setdefault(key, {
            "year": year, "month": month,
            "salary": 0.0, "daily": 0.0, "special": 0.0, "total": 0.0,
            "items": [],
        })
        amount = item["amount"]
        kind = item["type"]
        group[kind] = round(group[kind] + amount, 2)
        group["total"] = round(group["total"] + amount, 2)
        group["items"].append(item)
        totals[kind] = round(totals[kind] + amount, 2)
        totals["all"] = round(totals["all"] + amount, 2)

    for row in salary_rows:
        estimated = row["amount"] is None
        amount = (_compute_period_amount(emp, row["year"], row["month"], row["period"])[0]
                  if estimated else row["amount"])
        add(row["year"], row["month"], {
            "type": "salary", "period": row["period"], "amount": round(amount, 2),
            "paid_at": row["paid_at"], "paid_by": row["paid_by"], "estimated": estimated,
        })
    for row in daily_rows:
        day = date.fromisoformat(row["work_date"])
        add(day.year, day.month, {
            "type": "daily", "work_date": row["work_date"], "amount": round(row["amount"], 2),
            "paid_at": row["paid_at"], "paid_by": row["paid_by"],
        })
    for row in special_rows:
        day = date.fromisoformat(row["paid_on"])
        add(day.year, day.month, {
            "type": "special", "id": row["id"], "paid_on": row["paid_on"],
            "amount": round(row["amount"], 2), "reason": row["reason"],
            "paid_by": row["paid_by"],
        })
    return {"totals": totals, "months": [months[key] for key in sorted(months, reverse=True)]}


@app.get("/api/employees/{emp_id}/daily-payments")
def get_daily_payments(emp_id: int, year: int, month: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    rate = emp.get("probation_daily_rate") or 0
    start_date = date.fromisoformat(emp["start_date"])
    today = date.today()
    _, n = calendar.monthrange(year, month)
    win_start = max(date(year, month, 1), start_date)
    win_end = min(date(year, month, n), today)
    # cap: probation days only — strictly before monthly_start_date (if passed)
    cap = emp.get("monthly_start_date")
    if cap:
        win_end = min(win_end, date.fromisoformat(cap) - timedelta(days=1))
    att = {
        r["work_date"]: {"status": r["status"], "half_day": bool(r["half_day"])}
        for r in conn.execute(
            "SELECT work_date, status, half_day FROM attendance WHERE employee_id=? AND work_date LIKE ?",
            (emp_id, f"{year}-{month:02d}-%"),
        ).fetchall()
    }
    paid = {
        r["work_date"]: dict(r)
        for r in conn.execute(
            "SELECT work_date, amount, paid_at, slip_path, paid_by FROM daily_payments WHERE employee_id=? AND work_date LIKE ?",
            (emp_id, f"{year}-{month:02d}-%"),
        ).fetchall()
    }
    conn.close()
    out = []
    d = win_start
    while d <= win_end:
        ds = d.isoformat()
        frac = probation_worked_fraction(
            att.get(ds),
        )  # default present; 'leave' = absent
        if frac > 0:
            p = paid.get(ds)
            out.append(
                {
                    "work_date": ds,
                    "fraction": frac,
                    "amount": round(
                        (p["amount"] if (p and p["paid_at"]) else rate * frac),
                        2,
                    ),
                    "paid": bool(p and p["paid_at"]),
                    "paid_at": p["paid_at"] if p else None,
                    "slip_path": p["slip_path"] if p else None,
                    "paid_by": p["paid_by"] if p else None,
                },
            )
        d += timedelta(days=1)
    return out


@app.post("/api/employees/{emp_id}/daily-payments/{work_date}/toggle")
def toggle_daily_payment(
    emp_id: int, work_date: str, paid_by: str = "", amount: float | None = None
):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    # Guard: cannot toggle daily-payment on/after monthly_start_date (those days = monthly salary)
    cap = emp.get("monthly_start_date")
    if cap and work_date >= cap:
        conn.close()
        raise HTTPException(400, "Date is in monthly-salary period, not probation")
    # Default model: every day present unless marked absent ('leave').
    arow = conn.execute(
        "SELECT status, half_day FROM attendance WHERE employee_id=? AND work_date=?",
        (emp_id, work_date),
    ).fetchone()
    frac = probation_worked_fraction(dict(arow) if arow else None)
    if frac <= 0:
        conn.close()
        raise HTTPException(400, "Day is marked absent")
    existing = conn.execute(
        "SELECT id, paid_at FROM daily_payments WHERE employee_id=? AND work_date=?",
        (emp_id, work_date),
    ).fetchone()
    payer = (paid_by or "").strip()[:40] or None
    if existing and existing["paid_at"]:
        conn.execute(
            "UPDATE daily_payments SET paid_at=NULL, paid_by=NULL WHERE id=?",
            (existing["id"],),
        )
        paid_at = None
        amount = 0.0
    else:
        if amount is not None:
            if amount <= 0:
                conn.close()
                raise HTTPException(400, "amount must be greater than 0")
            amount = round(amount, 2)
        else:
            amount = round((emp.get("probation_daily_rate") or 0) * frac, 2)
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn.execute(
            "INSERT INTO daily_payments (employee_id, work_date, amount, paid_at, paid_by) VALUES (?,?,?,?,?) "
            "ON CONFLICT(employee_id, work_date) DO UPDATE SET amount=excluded.amount, paid_at=excluded.paid_at, paid_by=excluded.paid_by",
            (emp_id, work_date, amount, now, payer),
        )
        paid_at = now

    slip_fname = None
    if paid_at:
        dp_row = conn.execute(
            "SELECT slip_path FROM daily_payments WHERE employee_id=? AND work_date=?",
            (emp_id, work_date),
        ).fetchone()
        slip_fname = dp_row["slip_path"] if dp_row else None

    conn.commit()
    conn.close()

    if paid_at:
        line_notify.notify_daily_payment(
            emp_name=emp["name"],
            work_date=work_date,
            amount=amount,
            paid_at=paid_at,
            paid_by=payer,
            slip_fname=slip_fname,
            language=emp.get("notify_language", "th"),
        )

    return {"paid": bool(paid_at), "paid_at": paid_at}


@app.post("/api/employees/{emp_id}/daily-payments/{work_date}/amount")
def set_daily_amount(emp_id: int, work_date: str, amount: float):
    """Correct the amount of an already-paid probation day (in place, stays paid)."""
    if amount <= 0:
        raise HTTPException(400, "amount must be greater than 0")
    conn = get_db()
    row = conn.execute(
        "SELECT id, paid_at FROM daily_payments WHERE employee_id=? AND work_date=?",
        (emp_id, work_date),
    ).fetchone()
    if not row or not row["paid_at"]:
        conn.close()
        raise HTTPException(400, "Day is not marked paid")
    conn.execute(
        "UPDATE daily_payments SET amount=? WHERE id=?",
        (round(amount, 2), row["id"]),
    )
    conn.commit()
    conn.close()
    return {"amount": round(amount, 2)}


@app.post("/api/employees/{emp_id}/daily-payments/pay-all")
def pay_all_daily_payments(emp_id: int, paid_by: str = ""):
    """Mark every outstanding probation day as paid in one shot.

    Covers the whole daily-pay window (start_date → today, capped before
    monthly_start_date / end_date), not just the month on screen. Days already
    paid — even with an overridden amount — are left untouched.
    """
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    cap = emp.get("monthly_start_date")
    if emp.get("employment_status") != "probation" and not cap:
        conn.close()
        raise HTTPException(400, "Employee has no daily-pay period")
    rate = emp.get("probation_daily_rate") or 0
    start_date = date.fromisoformat(emp["start_date"])
    win_end = date.today()
    if cap:
        win_end = min(win_end, date.fromisoformat(cap) - timedelta(days=1))
    if emp.get("end_date"):
        win_end = min(win_end, date.fromisoformat(emp["end_date"]))

    att = {
        r["work_date"]: {"status": r["status"], "half_day": bool(r["half_day"])}
        for r in conn.execute(
            "SELECT work_date, status, half_day FROM attendance WHERE employee_id=?",
            (emp_id,),
        ).fetchall()
    }
    already_paid = {
        r["work_date"]
        for r in conn.execute(
            "SELECT work_date FROM daily_payments WHERE employee_id=? AND paid_at IS NOT NULL",
            (emp_id,),
        ).fetchall()
    }

    payer = (paid_by or "").strip()[:40] or None
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    days = 0.0
    total = 0.0
    d = start_date
    while d <= win_end:
        ds = d.isoformat()
        frac = probation_worked_fraction(att.get(ds))
        if frac > 0 and ds not in already_paid:
            amount = round(rate * frac, 2)
            conn.execute(
                "INSERT INTO daily_payments (employee_id, work_date, amount, paid_at, paid_by) VALUES (?,?,?,?,?) "
                "ON CONFLICT(employee_id, work_date) DO UPDATE SET amount=excluded.amount, paid_at=excluded.paid_at, paid_by=excluded.paid_by",
                (emp_id, ds, amount, now, payer),
            )
            days += frac
            total += amount
        d += timedelta(days=1)
    conn.commit()
    conn.close()

    total = round(total, 2)
    if days > 0:
        line_notify.notify_daily_pay_all(
            emp_name=emp["name"],
            days=days,
            total=total,
            paid_at=now,
            paid_by=payer,
            language=emp.get("notify_language") or "th",
        )
    return {"paid_days": days, "total": total}


# ---------- Summary endpoints ----------


@app.get("/api/employees/{emp_id}/summary")
def get_summary(emp_id: int, year: int, month: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    start_date = date.fromisoformat(emp["start_date"])
    anchor = _anchor_of(emp)
    holiday_mode = emp.get("holiday_mode") or "sunday"
    today = date.today()

    # A month entirely before the monthly anchor was paid daily (probation framing),
    # even after the maid was promoted to active — keep daily framing when looking back.
    _, _n_g = calendar.monthrange(year, month)
    anchor_set = emp.get("monthly_start_date")
    month_all_daily = bool(anchor_set) and date(year, month, _n_g) < date.fromisoformat(anchor_set)

    # ── Probation: daily pay only — no holiday/leave/monthly salary ──
    if emp.get("employment_status") == "probation" or month_all_daily:
        rate = emp.get("probation_daily_rate") or 0.0
        _, n_p = calendar.monthrange(year, month)
        m_start = max(date(year, month, 1), start_date)
        m_end = min(date(year, month, n_p), today)
        tally = (
            compute_probation_tally(emp_id, m_start, rate, up_to=m_end)
            if m_end >= m_start
            else {"total_days": 0.0, "amount": 0.0}
        )
        paid_rows = conn.execute(
            "SELECT work_date, amount FROM daily_payments "
            "WHERE employee_id=? AND work_date LIKE ? AND paid_at IS NOT NULL",
            (emp_id, f"{year}-{month:02d}-%"),
        ).fetchall()
        paid_by_day = {r["work_date"]: r["amount"] for r in paid_rows}
        paid_amount = round(sum(paid_by_day.values()), 2)
        # Per-day unpaid: each day's tip (overpayment) does NOT reduce other days' unpaid
        att_rows = conn.execute(
            "SELECT work_date, status, half_day FROM attendance "
            "WHERE employee_id=? AND work_date >= ? AND work_date <= ?",
            (emp_id, m_start.isoformat(), m_end.isoformat()),
        ).fetchall()
        conn.close()
        att_map = {
            r["work_date"]: {"status": r["status"], "half_day": bool(r["half_day"])}
            for r in att_rows
        }
        unpaid_amount = 0.0
        d = m_start
        while d <= m_end:
            day_rate = rate * probation_worked_fraction(att_map.get(d.isoformat()))
            day_paid = paid_by_day.get(d.isoformat(), 0.0)
            unpaid_amount += max(0, day_rate - day_paid)
            d += timedelta(days=1)
        unpaid_amount = round(unpaid_amount, 2)
        return {
            "year": year,
            "month": month,
            "employee_name": emp["name"],
            "employment_status": "probation",
            "holiday_mode": holiday_mode,
            "monthly_salary": emp["monthly_salary"],
            "probation_daily_rate": round(rate, 2),
            "working_days_in_month": working_days_in_month(year, month),
            "daily_rate": round(rate, 2),
            "base_salary": tally["amount"],
            "work_days": tally["total_days"],
            "leave_days": 0,
            "holiday_days": 0,
            "compensatory_days": 0,
            "balance": 0,
            "carryover_balance": 0,
            "cumulative_balance": 0,
            "leave_deduction_days": 0.0,
            "deduction_amount": 0.0,
            "money_owed": 0,
            "money_credit": 0,
            "actual_pay": paid_amount + unpaid_amount,
            "total_earned": paid_amount + unpaid_amount,
            "total_paid": paid_amount,
            "total_unpaid": unpaid_amount,
        }

    all_rows = conn.execute(
        "SELECT work_date, status, half_day FROM attendance WHERE employee_id=? AND work_date <= ?",
        (emp_id, f"{year}-{month:02d}-31"),
    ).fetchall()
    conn.close()

    saved_all = {
        r["work_date"]: {"status": r["status"], "half_day": bool(r["half_day"])}
        for r in all_rows
    }

    _, n = calendar.monthrange(year, month)
    saved = {k: v for k, v in saved_all.items() if k.startswith(f"{year}-{month:02d}-")}
    counts = {"work": 0.0, "leave": 0.0, "holiday": 0.0, "compensatory": 0.0}

    for day in range(1, n + 1):
        d = date(year, month, day)
        if d < start_date or d > today:
            continue
        ds = d.isoformat()
        rec = saved.get(
            ds,
            {"status": default_status(d, holiday_mode), "half_day": False},
        )
        inc = 0.5 if rec["half_day"] else 1
        counts[rec["status"]] = counts.get(rec["status"], 0) + inc

    wd_month = working_days_in_month(year, month)
    dr = emp["monthly_salary"] / wd_month if wd_month else 0

    # Prorated salary for first partial month (all days paid, holidays included)
    if anchor.year == year and anchor.month == month:
        billable = n - anchor.day + 1
        base_salary = dr * billable
    else:
        base_salary = emp["monthly_salary"]

    max_carry = emp.get("max_leave_carry")

    # ── Monthly mode ──────────────────────────────────────────
    if holiday_mode == "monthly":
        monthly_leave_days = emp.get("monthly_leave_days") or 0.0
        # Balance up through end of this month (or today, whichever earlier)
        up_to_date = min(date(year, month, n), today)
        first_month_leave_days = emp.get("first_month_leave_days") or 0.0
        lb = compute_monthly_leave_balance(
            emp_id,
            anchor,
            monthly_leave_days,
            max_leave_carry=max_carry,
            up_to=up_to_date,
            monthly_start_date=anchor,
            first_month_leave_days=first_month_leave_days,
        )
        # Balance at start of this month (for carryover display)
        prev_end = date(year, month, 1) - timedelta(days=1)
        if prev_end >= anchor:
            lb_prev = compute_monthly_leave_balance(
                emp_id,
                anchor,
                monthly_leave_days,
                max_leave_carry=max_carry,
                up_to=prev_end,
                monthly_start_date=anchor,
                first_month_leave_days=first_month_leave_days,
            )
            carryover_balance = lb_prev["balance"]
        else:
            carryover_balance = 0.0

        accrued_this_month = lb["total_accrued"] - (
            lb_prev["total_accrued"] if prev_end >= anchor else 0.0
        )
        leave_balance = lb["balance"]
        deduction_days = abs(leave_balance) if leave_balance < 0 else 0.0
        deduction_amount = round(deduction_days * dr, 2)
        actual_pay = base_salary - deduction_amount

        return {
            "year": year,
            "month": month,
            "employee_name": emp["name"],
            "holiday_mode": "monthly",
            "monthly_leave_days": monthly_leave_days,
            "monthly_salary": emp["monthly_salary"],
            "max_leave_carry": max_carry,
            "daily_rate": round(dr, 2),
            "working_days_in_month": wd_month,
            "base_salary": round(base_salary, 2),
            "work_days": counts["work"],
            "leave_days": counts["leave"],
            "holiday_days": 0,
            "compensatory_days": 0,
            "accrued_this_month": round(accrued_this_month, 2),
            "carryover_balance": round(carryover_balance, 2),
            "leave_balance": round(leave_balance, 2),
            "can_accrue_more": lb["can_accrue_more"],
            "balance": round(leave_balance, 2),
            "cumulative_balance": round(leave_balance, 2),
            "leave_deduction_days": round(deduction_days, 2),
            "deduction_amount": round(deduction_amount, 2),
            "money_owed": round(deduction_amount, 2),
            "money_credit": 0,
            "actual_pay": round(actual_pay, 2),
        }

    # ── Sunday mode ───────────────────────────────────────────
    # Carryover: cumulative balance from months before this one
    carryover_balance = 0.0
    if anchor < date(year, month, 1):
        c_comp = c_leave = 0.0
        d = anchor
        cutoff = date(year, month, 1)
        while d < cutoff and d <= today:
            rec = saved_all.get(
                d.isoformat(),
                {"status": default_status(d, "sunday"), "half_day": False},
            )
            inc = 0.5 if rec["half_day"] else 1
            if rec["status"] == "compensatory":
                c_comp += inc
            elif rec["status"] == "leave":
                c_leave += inc
            d += timedelta(days=1)
        carryover_balance = c_comp - c_leave

    balance = counts["compensatory"] - counts["leave"]
    cumulative_balance = carryover_balance + balance

    deduction_days = 0.0
    deduction_amount = 0.0
    if max_carry is not None and max_carry >= 0:
        ded = compute_leave_deduction(
            emp_id,
            year,
            month,
            max_carry,
            emp["monthly_salary"],
            anchor,
        )
        deduction_days = ded["deduction_days"]
        deduction_amount = ded["deduction_amount"]

    actual_pay = base_salary - deduction_amount

    return {
        "year": year,
        "month": month,
        "employee_name": emp["name"],
        "holiday_mode": "sunday",
        "monthly_salary": emp["monthly_salary"],
        "max_leave_carry": max_carry,
        "daily_rate": round(dr, 2),
        "working_days_in_month": wd_month,
        "base_salary": round(base_salary, 2),
        "work_days": counts["work"],
        "leave_days": counts["leave"],
        "holiday_days": counts["holiday"],
        "compensatory_days": counts["compensatory"],
        "balance": balance,
        "carryover_balance": carryover_balance,
        "cumulative_balance": cumulative_balance,
        "leave_deduction_days": round(deduction_days, 2),
        "deduction_amount": round(deduction_amount, 2),
        "money_owed": round(deduction_amount, 2),
        "money_credit": 0,
        "actual_pay": round(actual_pay, 2),
    }


@app.get("/api/employees/{emp_id}/overall")
def get_overall(emp_id: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    start_date = date.fromisoformat(emp["start_date"])
    anchor = _anchor_of(emp)
    today = date.today()
    end = date.fromisoformat(emp["end_date"]) if emp.get("end_date") else today

    # ── Probation: daily pay only — no holiday/leave/monthly salary ──
    if emp.get("employment_status") == "probation":
        rate = emp.get("probation_daily_rate") or 0.0
        tally = compute_probation_tally(emp_id, start_date, rate, up_to=end)
        conn.close()
        u = compute_probation_unpaid(emp_id, start_date, rate, up_to=end)
        paid_amount = u["total_paid"]
        unpaid_amount = u["total_unpaid"]
        return {
            "start_date": emp["start_date"],
            "employment_status": "probation",
            "holiday_mode": emp.get("holiday_mode") or "sunday",
            "probation_daily_rate": round(rate, 2),
            "total_days_employed": (end - start_date).days + 1,
            "total_work_days": tally["total_days"],
            "total_leave_days": 0,
            "total_holiday_days": 0,
            "total_compensatory_days": 0,
            "overall_balance": 0,
            "daily_rate": round(rate, 2),
            "balance_amount": 0,
            "total_earned": paid_amount + unpaid_amount,
            "total_paid": paid_amount,
            "total_unpaid": unpaid_amount,
        }

    rows = conn.execute(
        "SELECT work_date, status, half_day FROM attendance WHERE employee_id=?",
        (emp_id,),
    ).fetchall()
    conn.close()

    holiday_mode = emp.get("holiday_mode") or "sunday"
    saved = {
        r["work_date"]: {"status": r["status"], "half_day": bool(r["half_day"])}
        for r in rows
    }
    counts = {"work": 0.0, "leave": 0.0, "holiday": 0.0, "compensatory": 0.0}

    d = start_date
    while d <= end:
        ds = d.isoformat()
        rec = saved.get(
            ds,
            {"status": default_status(d, holiday_mode), "half_day": False},
        )
        inc = 0.5 if rec["half_day"] else 1
        counts[rec["status"]] = counts.get(rec["status"], 0) + inc
        d += timedelta(days=1)

    total_days = (end - start_date).days + 1

    # Daily rate preview using current month's working days
    wd_month = working_days_in_month(today.year, today.month)
    dr = emp["monthly_salary"] / wd_month if wd_month else 0

    if holiday_mode == "monthly":
        lb = compute_monthly_leave_balance(
            emp_id,
            anchor,
            emp.get("monthly_leave_days") or 0.0,
            emp.get("max_leave_carry"),
            up_to=end,
            monthly_start_date=anchor,
            first_month_leave_days=emp.get("first_month_leave_days") or 0.0,
        )
        return {
            "start_date": emp["start_date"],
            "holiday_mode": "monthly",
            "monthly_leave_days": emp.get("monthly_leave_days") or 0.0,
            "total_days_employed": total_days,
            "total_work_days": counts["work"],
            "total_leave_days": lb["total_used"],
            "total_holiday_days": 0,
            "total_compensatory_days": 0,
            "overall_balance": lb["balance"],
            "leave_balance": lb["balance"],
            "total_accrued": lb["total_accrued"],
            "can_accrue_more": lb["can_accrue_more"],
            "daily_rate": round(dr, 2),
            "balance_amount": round(lb["balance"] * dr, 2),
        }

    balance = counts["compensatory"] - counts["leave"]
    balance_amount = round(balance * dr, 2)

    return {
        "start_date": emp["start_date"],
        "holiday_mode": "sunday",
        "total_days_employed": total_days,
        "total_work_days": counts["work"],
        "total_leave_days": counts["leave"],
        "total_holiday_days": counts["holiday"],
        "total_compensatory_days": counts["compensatory"],
        "overall_balance": balance,
        "daily_rate": round(dr, 2),
        "balance_amount": balance_amount,
    }


# ---------- Reminder endpoints ----------


@app.get("/api/reminders")
def list_reminders():
    conn = get_db()
    rows = conn.execute("SELECT * FROM reminders ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/reminders", status_code=201)
def create_reminder(rem: ReminderCreate):
    if rem.schedule_type not in ("month_day_digit", "weekday"):
        raise HTTPException(400, "Invalid schedule_type")
    conn = get_db()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tr = reminder_i18n.lookup(rem.message)
    i18n_json = json.dumps(tr, ensure_ascii=False) if tr else None
    c.execute(
        "INSERT INTO reminders (name, message, enabled, schedule_type, schedule_value, send_time, created_at, message_i18n) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (
            rem.name,
            rem.message,
            int(rem.enabled),
            rem.schedule_type,
            rem.schedule_value,
            rem.send_time,
            now_str,
            i18n_json,
        ),
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return {"id": new_id}


@app.put("/api/reminders/{rem_id}")
def update_reminder(rem_id: int, rem: ReminderCreate):
    if rem.schedule_type not in ("month_day_digit", "weekday"):
        raise HTTPException(400, "Invalid schedule_type")
    conn = get_db()
    c = conn.cursor()
    tr = reminder_i18n.lookup(rem.message)
    i18n_json = json.dumps(tr, ensure_ascii=False) if tr else None
    c.execute(
        "UPDATE reminders SET name=?, message=?, enabled=?, "
        "schedule_type=?, schedule_value=?, send_time=?, message_i18n=? WHERE id=?",
        (
            rem.name,
            rem.message,
            int(rem.enabled),
            rem.schedule_type,
            rem.schedule_value,
            rem.send_time,
            i18n_json,
            rem_id,
        ),
    )
    if c.rowcount == 0:
        conn.close()
        raise HTTPException(404, "Reminder not found")
    conn.commit()
    conn.close()
    return {"message": "updated"}


@app.post("/api/reminders/{rem_id}/toggle")
def toggle_reminder(rem_id: int):
    conn = get_db()
    row = conn.execute("SELECT enabled FROM reminders WHERE id=?", (rem_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Reminder not found")
    new_enabled = 1 - row["enabled"]
    conn.execute("UPDATE reminders SET enabled=? WHERE id=?", (new_enabled, rem_id))
    conn.commit()
    conn.close()
    return {"enabled": bool(new_enabled)}


@app.delete("/api/reminders/{rem_id}")
def delete_reminder(rem_id: int):
    conn = get_db()
    conn.execute("DELETE FROM reminders WHERE id=?", (rem_id,))
    conn.commit()
    conn.close()
    return {"message": "deleted"}


@app.post("/api/reminders/{rem_id}/test")
def test_reminder(rem_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM reminders WHERE id=?", (rem_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Reminder not found")
    r = dict(row)
    mi18n = r.get("message_i18n")
    if not mi18n:
        tr = reminder_i18n.lookup(r["message"])
        if tr:
            mi18n = json.dumps(tr, ensure_ascii=False)
            conn.execute(
                "UPDATE reminders SET message_i18n=? WHERE id=?",
                (mi18n, r["id"]),
            )
            conn.commit()
    conn.close()
    line_notify.notify_reminder(
        r["name"], r["message"],
        message_i18n=mi18n,
        active_langs=_active_notify_langs(),
    )
    return {"message": "sent"}


# ---------- LINE Webhook ----------


def _compute_period_amount(
    emp: dict,
    year: int,
    month: int,
    period: int,
) -> tuple[float, float, float]:
    """Return (net_amount, deduction_days, deduction_amount) for the given period.
    Respects payment_schedule, first-month proration and max_leave_carry
    deduction for period 2. Single source for get_payments / toggle / webhook.
    """
    wd_month = working_days_in_month(year, month)
    dr = emp["monthly_salary"] / wd_month if wd_month else 0
    half_salary = emp["monthly_salary"] / 2
    anchor = _anchor_of(emp)
    _, n = calendar.monthrange(year, month)

    if anchor.year == year and anchor.month == month:
        billable = n - anchor.day + 1  # all days paid, holidays included
        base_salary = dr * billable
    else:
        base_salary = emp["monthly_salary"]

    if period == 1:
        return round(half_salary, 2), 0.0, 0.0

    mid_day = date(year, month, 15)
    first_month_after15 = (
        anchor.year == year and anchor.month == month and anchor > mid_day
    )
    schedule = emp.get("payment_schedule") or "biweekly"
    # 'monthly' schedule = one lump at month end; a first month starting after
    # the 15th also pays everything in period 2 (period 1 was skipped).
    if schedule == "monthly" or first_month_after15:
        gross = base_salary
    else:
        gross = base_salary - half_salary
    deduction_days, deduction_amount = 0.0, 0.0
    max_carry = emp.get("max_leave_carry")
    if max_carry is not None and max_carry >= 0:
        ded = compute_leave_deduction(
            emp["id"],
            year,
            month,
            max_carry,
            emp["monthly_salary"],
            anchor,
        )
        deduction_days = ded["deduction_days"]
        deduction_amount = ded["deduction_amount"]
    return round(gross - deduction_amount, 2), deduction_days, deduction_amount


def _resolve_employee(text: str) -> dict | None:
    """Find the active employee to record attendance for.
    - 1 active employee  → return that employee automatically
    - Multiple           → try to find a name mention in text; if ambiguous send a clarification message
    Returns None and handles the LINE message internally when it cannot resolve.
    """
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM employees WHERE end_date IS NULL OR end_date=''",
    ).fetchall()
    conn.close()

    active = [dict(r) for r in rows]

    if not active:
        line_notify.send_line("⚠️ ไม่พบข้อมูลพนักงานที่ active ในระบบ")
        return None

    if len(active) == 1:
        return active[0]

    # Multiple active employees — try to match by name mentioned in the message
    matched = [e for e in active if e["name"] in text]
    if len(matched) == 1:
        return matched[0]

    names = ", ".join(e["name"] for e in active)
    line_notify.send_line(
        f"⚠️ มีพนักงาน {len(active)} คน ({names})\n"
        f"กรุณาระบุชื่อในข้อความด้วยนะคะ เช่น '[ชื่อ]ขอลาวันนี้'",
    )
    return None


@app.post("/webhook/line")
async def line_webhook(request: Request):
    """Receives LINE Messaging API webhook events.
    Anyone in the LINE group can trigger attendance recording:
      - Leave:        "วันนี้ขอลานะคะ", "ขอหยุดวันนี้", ...
      - Compensatory: "วันนี้ทำชดเชย", "ทำงานวันอาทิตย์", ...
    Add "ครึ่งวัน" in the message for a half-day entry.

    Required env: MAID_LINE_CHANNEL_SECRET (for signature verification)
    Optional:     leave blank to skip verification (dev/testing only)
    """
    body = await request.body()

    # Verify LINE signature (HMAC-SHA256)
    if _MAID_LINE_CHANNEL_SECRET:
        signature = request.headers.get("X-Line-Signature", "")
        computed = base64.b64encode(
            hmac.new(_MAID_LINE_CHANNEL_SECRET.encode(), body, hashlib.sha256).digest(),
        ).decode()
        if not hmac.compare_digest(computed, signature):
            raise HTTPException(400, "Invalid LINE signature")

    try:
        data = json.loads(body)
    except Exception:
        raise HTTPException(400, "Invalid JSON")

    tz = _TZ
    today = datetime.now(tz).date()

    for event in data.get("events", []):
        if event.get("type") != "message":
            continue
        msg = event.get("message", {})
        if msg.get("type") != "text":
            continue

        text = msg.get("text", "").strip()

        is_leave = any(kw in text for kw in LEAVE_KEYWORDS)
        is_comp = any(kw in text for kw in COMP_KEYWORDS)
        is_balance = any(kw in text for kw in BALANCE_KEYWORDS)
        is_payment = any(kw in text for kw in PAYMENT_KEYWORDS)

        if not is_leave and not is_comp and not is_balance and not is_payment:
            continue

        # Balance query — resolve employee and reply with current balance
        if is_balance and not is_leave and not is_comp and not is_payment:
            emp = _resolve_employee(text)
            if emp is None:
                continue
            line_notify.notify_balance_query(
                emp_id=emp["id"],
                emp_name=emp["name"],
                start_date=date.fromisoformat(emp["start_date"]),
                monthly_salary=emp["monthly_salary"],
                employment_status=emp.get("employment_status", "monthly"),
                probation_daily_rate=emp.get("probation_daily_rate", 0.0),
                language=emp.get("notify_language", "th"),
            )
            continue

        # Salary payment recording
        if is_payment and not is_leave and not is_comp:
            emp = _resolve_employee(text)
            if emp is None:
                continue

            # Determine which period(s) to mark as paid
            has_p1 = any(kw in text for kw in PAYMENT_PERIOD1_KEYWORDS)
            has_p2 = any(kw in text for kw in PAYMENT_PERIOD2_KEYWORDS)
            has_both = any(kw in text for kw in PAYMENT_BOTH_KEYWORDS)

            last_day_of_month = calendar.monthrange(today.year, today.month)[1]

            if has_both:
                target_periods = [1, 2]
            elif has_p1 and not has_p2:
                target_periods = [1]
            elif has_p2 and not has_p1:
                target_periods = [2]
            # Auto-detect from date — confident zones only; ask otherwise
            # Days 13–18: around 15th  →  Period 1
            # Days 24–last: near end of month  →  Period 2
            # Other days: genuinely unclear
            elif 13 <= today.day <= 18:
                target_periods = [1]
            elif today.day >= last_day_of_month - 6:
                target_periods = [2]
            else:
                line_notify.send_line(
                    f"❓ วันที่ {today.day} ระบบไม่แน่ใจว่าจ่ายรอบไหนนะคะ\n"
                    f"กรุณาระบุเพิ่มเติมด้วยนะคะ เช่น:\n"
                    f'• "จ่ายแล้ว กลางเดือน" → รอบ 1 (วันที่ 15)\n'
                    f'• "จ่ายแล้ว ปลายเดือน" → รอบ 2 (สิ้นเดือน)\n'
                    f'• "จ่ายแล้ว ทั้งเดือน" → ทั้งสองรอบ',
                )
                continue

            # Acknowledge before writing
            period_th = {1: "กลางเดือน (รอบ 1)", 2: "ปลายเดือน (รอบ 2)"}
            if len(target_periods) == 2:
                period_label = "ทั้งสองรอบ"
            else:
                period_label = period_th[target_periods[0]]
            line_notify.send_line(
                f"💰 กำลังบันทึกจ่ายเงินเดือน{period_label} ให้ {emp['name']} นะคะ...",
            )

            conn = get_db()
            start_date_emp = date.fromisoformat(emp["start_date"])
            paid_at = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S")

            for period in target_periods:
                existing = conn.execute(
                    "SELECT paid_at FROM salary_payments "
                    "WHERE employee_id=? AND year=? AND month=? AND period=?",
                    (emp["id"], today.year, today.month, period),
                ).fetchone()

                if existing and existing["paid_at"]:
                    conn.close()
                    line_notify.send_line(
                        f"ℹ️ {emp['name']} รอบ {period} เดือนนี้บันทึกว่าจ่ายแล้วก่อนหน้านี้นะคะ "
                        f"(จ่ายเมื่อ {existing['paid_at']})",
                    )
                    continue

                amount, ded_days, ded_amount = _compute_period_amount(
                    emp, today.year, today.month, period,
                )

                if existing:
                    conn.execute(
                        "UPDATE salary_payments SET paid_at=?, amount=? "
                        "WHERE employee_id=? AND year=? AND month=? AND period=?",
                        (paid_at, round(amount, 2), emp["id"], today.year, today.month, period),
                    )
                else:
                    conn.execute(
                        "INSERT INTO salary_payments (employee_id, year, month, period, paid_at, amount) "
                        "VALUES (?,?,?,?,?,?)",
                        (emp["id"], today.year, today.month, period, paid_at, round(amount, 2)),
                    )
                conn.commit()
                # Save deduction info alongside the payment record
                conn.execute(
                    "UPDATE salary_payments SET leave_deduction_days=? "
                    "WHERE employee_id=? AND year=? AND month=? AND period=?",
                    (round(ded_days, 2), emp["id"], today.year, today.month, period),
                )
                conn.commit()
                line_notify.notify_payment(
                    emp_id=emp["id"],
                    emp_name=emp["name"],
                    year=today.year,
                    month=today.month,
                    period=period,
                    amount=amount,
                    paid_at=paid_at,
                    start_date=start_date_emp,
                    monthly_salary=emp["monthly_salary"],
                    deduction_days=ded_days,
                    deduction_amount=ded_amount,
                    language=emp.get("notify_language", "th"),
                )

            conn.close()
            continue

        # Leave takes precedence if both somehow match
        status = "leave" if is_leave else "compensatory"
        is_half_day = any(kw in text for kw in HALF_DAY_KEYWORDS)

        emp = _resolve_employee(text)
        if emp is None:
            continue

        target_date = _parse_target_date(text, today)
        target_date_str = target_date.isoformat()
        is_yesterday = target_date < today
        is_tomorrow = target_date > today
        if is_yesterday:
            date_label = f"วันที่ {target_date_str}"
        elif is_tomorrow:
            date_label = f"พรุ่งนี้ (วันที่ {target_date_str}) "
        else:
            date_label = "วันนี้"

        if is_tomorrow and status == "compensatory":
            line_notify.send_line(
                f"ℹ️ บันทึกชดเชยล่วงหน้าไม่ได้นะคะ {emp['name']}\n"
                f"กรุณาแจ้งชดเชยในวันที่มาทำงานจริงค่ะ",
            )
            continue

        if emp.get("employment_status") == "probation":
            line_notify.send_line(
                f"⏳ {emp['name']} ยังอยู่ช่วงทดลองงาน (probation) นะคะ\n"
                f"ยังเปิดใช้การลา/ชดเชยไม่ได้ค่ะ",
            )
            continue

        emp_holiday_mode = emp.get("holiday_mode") or "sunday"

        if emp_holiday_mode == "monthly":
            # Monthly mode: compensatory concept does not exist
            if status == "compensatory":
                line_notify.send_line(
                    f"ℹ️ {emp['name']} ใช้รูปแบบ 'เดือนละ {emp.get('monthly_leave_days', 0)} วัน' นะคะ\n"
                    f"ไม่มีวันชดเชยในโหมดนี้ค่ะ",
                )
                continue
            # Leave on any day is fine in monthly mode — fall through to record it
        else:
            # Leave on Sunday is redundant — it's already a holiday
            if status == "leave" and target_date.weekday() == 6:
                line_notify.send_line(
                    f"📅 {date_label}วันอาทิตย์ เป็นวันหยุดอยู่แล้วนะคะ {emp['name']} 😊\n"
                    f"ไม่ต้องลงวันลาค่ะ วันหยุดอยู่แล้ว",
                )
                continue

            # Compensatory only applies on Sunday (the designated day off)
            if status == "compensatory" and target_date.weekday() != 6:
                line_notify.send_line(
                    f"📅 {date_label}เป็นวันทำงานปกตินะคะ {emp['name']} 😊\n"
                    f"การบันทึกชดเชยใช้ได้เฉพาะวันอาทิตย์ที่มาทำงานเท่านั้นค่ะ",
                )
                continue

        # Check for duplicate record on target date with the same status
        conn = get_db()
        prev = conn.execute(
            "SELECT status, half_day FROM attendance WHERE employee_id=? AND work_date=?",
            (emp["id"], target_date_str),
        ).fetchone()

        if prev and prev["status"] == status:
            conn.close()
            STATUS_LABEL = {"leave": "ลา", "compensatory": "ชดเชย"}
            half_label = " (ครึ่งวัน)" if bool(prev["half_day"]) else " (เต็มวัน)"
            line_notify.send_line(
                f"✅ บันทึกแล้วนะคะ — {emp['name']}\n"
                f"📅 {target_date_str}: {STATUS_LABEL[status]}{half_label} (บันทึกไว้แล้วก่อนหน้านี้)",
            )
            continue

        # Acknowledge intent before writing — lets the group know action is in progress
        STATUS_ACK = {"leave": "ลา", "compensatory": "ชดเชย"}
        half_ack = "ครึ่งวัน" if is_half_day else "เต็มวัน"
        if is_yesterday:
            date_ack = f" (วันที่ {target_date_str})"
        elif is_tomorrow:
            date_ack = f"ล่วงหน้า พรุ่งนี้ (วันที่ {target_date_str})"
        else:
            date_ack = ""
        line_notify.send_line(
            f"📝 รับทราบค่ะ — {emp['name']}\n"
            f"🔄 กำลังบันทึก{STATUS_ACK[status]}{half_ack}{date_ack}ในระบบให้นะคะ...",
        )

        NOTE = {"leave": "แจ้งลาผ่าน LINE", "compensatory": "แจ้งชดเชยผ่าน LINE"}
        conn.execute(
            "INSERT INTO attendance (employee_id, work_date, status, note, half_day) VALUES (?,?,?,?,?) "
            "ON CONFLICT(employee_id, work_date) DO UPDATE SET status=excluded.status, note=excluded.note, half_day=excluded.half_day",
            (emp["id"], target_date_str, status, NOTE[status], int(is_half_day)),
        )
        conn.commit()
        conn.close()

        start_date = date.fromisoformat(emp["start_date"])
        line_notify.notify_attendance(
            emp_id=emp["id"],
            emp_name=emp["name"],
            work_date=target_date_str,
            status=status,
            half_day=is_half_day,
            start_date=start_date,
            monthly_salary=emp["monthly_salary"],
            language=emp.get("notify_language", "th"),
            # Advance leave: balance must include the day just booked
            balance_as_of=target_date if is_tomorrow else None,
        )

    return {"status": "ok"}


# ---------- Export ----------


@app.get("/api/employees/{emp_id}/export/attendance")
def export_attendance(emp_id: int):
    conn = get_db()
    emp = _fetch_emp(conn, emp_id)
    start_date = date.fromisoformat(emp["start_date"])
    holiday_mode = emp.get("holiday_mode") or "sunday"
    end_date = (
        date.fromisoformat(emp["end_date"]) if emp.get("end_date") else date.today()
    )

    att_rows = conn.execute(
        "SELECT work_date, status, half_day, note FROM attendance WHERE employee_id=? ORDER BY work_date",
        (emp_id,),
    ).fetchall()
    conn.close()

    saved = {r["work_date"]: dict(r) for r in att_rows}

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "status", "half_day", "note"])

    d = start_date
    while d <= end_date:
        ds = d.isoformat()
        rec = saved.get(ds)
        if rec:
            status = rec["status"]
            half_day = "true" if rec["half_day"] else "false"
            note = rec["note"] or ""
        else:
            status = default_status(d, holiday_mode)
            half_day = "false"
            note = ""
        writer.writerow([ds, status, half_day, note])
        d += timedelta(days=1)

    output.seek(0)
    filename = f"attendance_{emp['name']}_{date.today().isoformat()}.csv"
    encoded = quote(filename, safe="")
    return StreamingResponse(
        iter([output.getvalue().encode("utf-8-sig")]),
        media_type="text/csv; charset=utf-8-sig",
        headers={
            "Content-Disposition": f"attachment; filename=\"attendance.csv\"; filename*=UTF-8''{encoded}",
        },
    )


@app.get("/api/employees/{emp_id}/payslip/{year}/{month}")
def export_payslip(emp_id: int, year: int, month: int):
    """Return a Thai-language payslip CSV for the given employee/month.

    Reuses get_summary() so the figures match the dashboard exactly.
    """
    s = get_summary(emp_id, year, month)

    thai_months = [
        "",
        "มกราคม",
        "กุมภาพันธ์",
        "มีนาคม",
        "เมษายน",
        "พฤษภาคม",
        "มิถุนายน",
        "กรกฎาคม",
        "สิงหาคม",
        "กันยายน",
        "ตุลาคม",
        "พฤศจิกายน",
        "ธันวาคม",
    ]

    # ── Probation: daily-pay payslip (no monthly salary framing) ──
    if s.get("employment_status") == "probation":
        output = io.StringIO()
        w = csv.writer(output)
        w.writerow(["ใบรับเงินรายวัน (ทดลองงาน)"])
        w.writerow([])
        w.writerow(["ลูกจ้าง", s["employee_name"]])
        w.writerow(["เดือน", f"{thai_months[month]} {year + 543}"])
        w.writerow(["สถานะ", "ทดลองงาน (จ่ายรายวัน)"])
        w.writerow([])
        w.writerow(["รายการ", "จำนวน"])
        w.writerow(["อัตราต่อวัน (บาท)", f"{s['daily_rate']:.2f}"])
        w.writerow(["วันทำงานจริง", s["work_days"]])
        w.writerow(["ยอดสะสมทั้งเดือน (บาท)", f"{s['total_earned']:.2f}"])
        w.writerow(["จ่ายแล้ว (บาท)", f"{s['total_paid']:.2f}"])
        w.writerow(["ค้างจ่าย (บาท)", f"{s['total_unpaid']:.2f}"])
        filename = f"payslip_{s['employee_name']}_{year}-{month:02d}.csv"
        encoded = quote(filename, safe="")
        return StreamingResponse(
            iter([output.getvalue().encode("utf-8-sig")]),
            media_type="text/csv; charset=utf-8-sig",
            headers={
                "Content-Disposition": f"attachment; filename=\"payslip.csv\"; filename*=UTF-8''{encoded}",
            },
        )

    output = io.StringIO()
    w = csv.writer(output)
    w.writerow(["ใบรับเงินเดือน (Payslip)"])
    w.writerow([])
    w.writerow(["ลูกจ้าง", s["employee_name"]])
    w.writerow(["เดือน", f"{thai_months[month]} {year + 543}"])
    w.writerow(["โหมดวันหยุด", s["holiday_mode"]])
    w.writerow([])
    w.writerow(["รายการ", "จำนวน"])
    w.writerow(["เงินเดือนต่อเดือน (บาท)", f"{s['monthly_salary']:.2f}"])
    w.writerow(["จำนวนวันในเดือน (รวมวันหยุด)", s["working_days_in_month"]])
    w.writerow(["อัตราต่อวัน (บาท)", f"{s['daily_rate']:.2f}"])
    w.writerow(["เงินเดือนพื้นฐาน (บาท)", f"{s['base_salary']:.2f}"])
    w.writerow([])
    w.writerow(["วันทำงานจริง", s["work_days"]])
    w.writerow(["วันลา", s["leave_days"]])
    if s["holiday_mode"] == "sunday":
        w.writerow(["วันหยุดประจำสัปดาห์", s["holiday_days"]])
        w.writerow(["วันชดเชย (ทำงานวันหยุด)", s["compensatory_days"]])
    w.writerow([])
    w.writerow(["ยอดวันลาคงเหลือเดือนนี้", s.get("balance", 0)])
    w.writerow(["ยอดสะสมยกมา", s.get("carryover_balance", 0)])
    w.writerow(["ยอดสะสมรวม", s.get("cumulative_balance", 0)])
    w.writerow([])
    w.writerow(["หักลา (จำนวนวัน)", s["leave_deduction_days"]])
    w.writerow(["หักลา (บาท)", f"{s['deduction_amount']:.2f}"])
    w.writerow([])
    w.writerow(["เงินสุทธิที่ได้รับ (บาท)", f"{s['actual_pay']:.2f}"])

    filename = f"payslip_{s['employee_name']}_{year}-{month:02d}.csv"
    encoded = quote(filename, safe="")
    return StreamingResponse(
        iter([output.getvalue().encode("utf-8-sig")]),
        media_type="text/csv; charset=utf-8-sig",
        headers={
            "Content-Disposition": f"attachment; filename=\"payslip.csv\"; filename*=UTF-8''{encoded}",
        },
    )


@app.post("/api/admin/backup")
def trigger_backup():
    """Manual on-demand backup trigger. Returns the path of the new gz file."""
    path = _backup_db()
    if not path:
        raise HTTPException(500, "Backup failed; check container logs")
    return {"path": path, "size_bytes": os.path.getsize(path)}


@app.get("/api/admin/backups")
def list_backups():
    """List available backup files with size + mtime."""
    if not os.path.isdir(_BACKUP_DIR):
        return {"backups": []}
    items = []
    for f in sorted(glob.glob(os.path.join(_BACKUP_DIR, "maid-*.db.gz"))):
        try:
            items.append(
                {
                    "filename": os.path.basename(f),
                    "size_bytes": os.path.getsize(f),
                    "mtime": datetime.fromtimestamp(
                        os.path.getmtime(f),
                        _TZ,
                    ).isoformat(),
                },
            )
        except OSError:
            pass
    return {"backups": items, "retention_days": _BACKUP_RETENTION_DAYS}


# ---------- Static + SPA fallback ----------

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    return FileResponse("static/index.html")
