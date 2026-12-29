"""APScheduler jobs for TorrentWatch.

Fixed auto-scrape schedule (Asia/Bangkok):
  19:00–01:00  every 30 minutes  (minute 0,30; hour 19-23,0)
  01:00–06:00  paused
  06:00–19:00  every 60 minutes  (minute 0; hour 6-18)

Daily cleanup runs 03:00 (and once at startup to enforce retention after restarts).
"""

import asyncio
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import config
import db
import hr
import hr_fix
import line_notify
import scraper
import telegram_notify
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlite_backup import backup_db

_TZ = ZoneInfo(config.TZ)
_scheduler = BackgroundScheduler(timezone=config.TZ)

_last_scrape: str = ""
_next_scrape: str = ""
_scrape_status: str = "idle"
_scrape_progress: dict = {}  # {"source": label, "page": N, "found": N}


def _run_async(coro):
    try:
        # BackgroundScheduler runs in a thread without an event loop — use asyncio.run()
        loop = asyncio.get_running_loop()
        asyncio.run_coroutine_threadsafe(coro, loop).result(timeout=120)
    except RuntimeError:
        asyncio.run(coro)
    except Exception as e:
        print(f"[scheduler] async run error: {e}")


@contextmanager
def _record(job: str, trigger: str = "auto"):
    """Persist one job run, however it ends.

    Everything the dashboard used to show about runs lived in module globals that
    a deploy wipes, so the row goes to SQLite. The exception is caught here rather
    than re-raised because APScheduler jobs already swallow, and a failed run that
    leaves no row is exactly the one worth seeing.
    """
    started = datetime.now(_TZ)
    box: dict = {"trigger": trigger}
    error = ""
    try:
        yield box
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        print(f"[scheduler] {job} failed: {error}")
    error = error or str(box.pop("error", ""))
    db.add_run(
        job,
        started.strftime("%Y-%m-%d %H:%M:%S"),
        (datetime.now(_TZ) - started).total_seconds(),
        not error,
        box,
        error,
    )


async def _do_scrape(trigger: str = "auto"):
    with _record("scrape", trigger) as box:
        await _scrape_once(box)


async def _scrape_once(box: dict):
    global _last_scrape, _scrape_status, _scrape_progress

    _scrape_status = "running"
    now = datetime.now(_TZ)
    _last_scrape = now.strftime("%Y-%m-%d %H:%M")
    today = now.strftime("%Y-%m-%d")

    settings = db.get_settings()
    seed_min = int(settings.get("seed_min", 5))
    leech_min = int(settings.get("leech_min", 10))
    completed_min = int(settings.get("completed_min", 20))
    filter_mode = settings.get("filter_mode", "and")
    scrape_sticky_val = settings.get("scrape_sticky", "0")
    skip_sticky = scrape_sticky_val != "1"
    line_notify_enabled = settings.get("line_notify_keyword_enabled", "0") == "1"
    telegram_notify_enabled = (
        settings.get("telegram_notify_keyword_enabled", "0") == "1"
    )
    notify_sticky_enabled = settings.get("notify_sticky_enabled", "0") == "1"
    auto_dl = settings.get("auto_download_nas", "0") == "1"
    nas_dir = Path(config.NAS_DOWNLOADS_DIR)
    print(
        f"[scheduler] scrape_sticky={scrape_sticky_val!r} → skip_sticky={skip_sticky}",
    )
    if notify_sticky_enabled and skip_sticky:
        print(
            "[scheduler] warning: notify_sticky_enabled=1 but scrape_sticky=0 — sticky entries are not scraped, no sticky notifications will fire",
        )

    sources = db.get_enabled_sources()
    total_found = 0
    total_new = 0
    source_errors = 0
    problems: list[str] = []
    free_today = 0  # pre-filter count of today's non-sticky rows that are 100% free
    rows_today = (
        0  # pre-filter count of all today's non-sticky rows (sitewide-free signal)
    )

    try:
        # Re-login each cycle to recover from stale connections after long idle periods
        if not await scraper.relogin():
            # Carry the reason: "relogin failed" alone sent us to docker logs every time.
            why = scraper.last_login_error() or "unknown"
            print(f"[scheduler] relogin failed — scrape aborted ({why})")
            box["error"] = f"relogin failed — scrape aborted ({why})"
            return

        for i, source in enumerate(sources):
            source_id = source["id"]
            source_url = source["url"]
            keywords = db.get_keywords_for_source(source_id)
            source_display = (
                (source.get("label") or "").strip()
                or urlparse(source_url).path.split("/")[-1]
                or source_url
            )
            source_total = len(sources)
            source_idx = i + 1

            _scrape_progress = {
                "source": source_display,
                "source_idx": source_idx,
                "source_total": source_total,
                "page": 0,
                "found": 0,
            }

            try:
                (
                    entries,
                    seen_sticky_ids,
                    src_total,
                    src_free,
                ) = await scraper.scrape_source(
                    source_url,
                    seed_min,
                    leech_min,
                    keywords,
                    filter_mode,
                    on_page=lambda pg, n, _lbl=source_display, _idx=source_idx, _tot=source_total: (
                        _update_progress(_lbl, _idx, _tot, pg, total_found + n)
                    ),
                    skip_sticky=skip_sticky,
                    completed_min=completed_min,
                )
                rows_today += src_total
                free_today += src_free
            except Exception as e:
                print(f"[scheduler] scrape error {source_url}: {e}")
                entries, seen_sticky_ids = [], set()
                source_errors += 1
                problems.append(f"{source_display}: {e}")

            new_keyword_matches: list[dict] = []
            for entry in entries:
                try:
                    is_new, torrent_id = db.upsert_torrent(
                        source_id,
                        entry["site_id"],
                        entry,
                    )
                    if is_new:
                        total_new += 1
                    if is_new and entry.get("keyword_match"):
                        new_keyword_matches.append({**entry, "id": torrent_id})
                except Exception as e:
                    print(
                        f"[scheduler] upsert error {source_url} site_id={entry.get('site_id')}: {e}",
                    )

            try:
                if not skip_sticky:
                    print(
                        f"[scheduler] calling sync_stickies — seen_sticky_ids={seen_sticky_ids}",
                    )
                    db.sync_stickies(source_id, seen_sticky_ids, today)
            except Exception as e:
                print(f"[scheduler] sync_stickies error {source_url}: {e}")

            total_found += len(entries)

            # Push LINE notification for newly-found keyword-matched torrents only
            try:
                if line_notify_enabled and new_keyword_matches:
                    await line_notify.notify_keyword_matches(
                        source_url,
                        new_keyword_matches,
                    )
            except Exception as e:
                print(f"[scheduler] LINE notify error {source_url}: {e}")

            # Push Telegram notification for newly-found keyword-matched torrents only
            try:
                if telegram_notify_enabled and new_keyword_matches:
                    await telegram_notify.notify_keyword_matches(
                        source_url,
                        new_keyword_matches,
                    )
            except Exception as e:
                print(f"[scheduler] Telegram notify error {source_url}: {e}")

            # Notify for sticky entries not yet notified (includes entries already in DB
            # before notify was enabled, and entries just promoted by sync_stickies)
            try:
                if notify_sticky_enabled:
                    unnotified = db.get_unnotified_stickies(source_id)
                    if unnotified:
                        line_on = bool(config.LINE_ACCESS_TOKEN and config.LINE_USER_ID)
                        tg_on = bool(
                            config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID,
                        )
                        if line_on:
                            await line_notify.notify_sticky_new(source_url, unnotified)
                        if tg_on:
                            await telegram_notify.notify_sticky_new(
                                source_url,
                                unnotified,
                            )
                        db.mark_stickies_notified([e["id"] for e in unnotified])
                        print(
                            f"[scheduler] sticky notify sent for {len(unnotified)} entries",
                        )
            except Exception as e:
                print(f"[scheduler] sticky notify error {source_url}: {e}")

            # Auto-download new keyword matches directly to NAS watch folder
            if auto_dl and new_keyword_matches:
                if nas_dir.exists():
                    for match in new_keyword_matches:
                        try:
                            data = await scraper.fetch_torrent_bytes(
                                match["torrent_url"],
                                match.get("detail_url", ""),
                            )
                            if data:
                                dest = nas_dir / db.torrent_filename(match["title"])
                                dest.write_bytes(data)
                                db.mark_downloaded_nas(match["id"])
                                print(f"[scheduler] auto-dl: {match['title'][:50]}")
                        except Exception as e:
                            print(
                                f"[scheduler] auto-dl error {match['title'][:30]}: {e}",
                            )
                else:
                    print("[scheduler] auto-dl: /downloads not mounted, skipping")

        if problems:
            box["error"] = " | ".join(problems)
        try:
            await _alert_scrape_health(problems)
        except Exception as e:
            print(f"[scheduler] scrape health notify error: {e}")

        # Sitewide free event: notify once/day when every torrent today is 100% free
        try:
            await _maybe_notify_all_free(today, rows_today, free_today)
        except Exception as e:
            print(f"[scheduler] all-free notify error: {e}")

    finally:
        _scrape_status = "idle"
        _scrape_progress = {}
        box.update(
            sources=len(sources),
            found=total_found,
            new=total_new,
            source_errors=source_errors,
            rows_today=rows_today,
            free_today=free_today,
        )
        print(
            f"[scheduler] scrape done — {total_found} entries across {len(sources)} sources",
        )


async def _alert_scrape_health(problems: list[str]):
    """One Telegram message per outage: on the first failing run, re-armed by a clean one."""
    if not problems:
        if db.get_meta("scrape_failing") == "1":
            db.set_meta("scrape_failing", "")
        return
    if db.get_meta("scrape_failing") == "1":
        return
    await telegram_notify.notify_scrape_failed(problems)
    db.set_meta("scrape_failing", "1")


async def _maybe_notify_all_free(today: str, rows_today: int, free_today: int):
    """Push LINE+Telegram once per day when EVERY today row on the site is 100% free-leech.
    Uses pre-filter scrape counts (not the DB's filtered subset) so the signal reflects a
    genuine sitewide freeleech event, not the high-seed/freeleech bias of stored torrents.
    """
    if rows_today <= 0 or free_today != rows_today:
        return
    if db.get_meta("free_all_notified_date") == today:
        return  # already notified today
    await line_notify.notify_all_free(rows_today)
    await telegram_notify.notify_all_free(rows_today)
    db.set_meta("free_all_notified_date", today)
    print(f"[scheduler] all-free notify sent ({rows_today} today rows all 100% free)")


async def check_hr(force: bool = False) -> dict:
    """Run the H&R check and log it. See _check_hr_once for what it actually does."""
    if not force and db.get_settings().get("hr_notify_enabled", "0") != "1":
        # Turned off is not a run — logging it twice a day would bury the real ones.
        return {"ok": False, "error": "hr_notify_enabled=0"}
    result = {"ok": False, "error": "unknown"}
    with _record("hr", "manual" if force else "auto") as box:
        result = await _check_hr_once(force)
        box.update({k: v for k, v in result.items() if k != "ok"})
        if not result.get("ok"):
            box["error"] = result.get("error", "")
    return result


async def _check_hr_once(force: bool = False) -> dict:
    """Fetch myhr.php, push LINE+Telegram when files are close to a H&R violation.

    De-duped on the actionable set (hr.digest) so the same at-risk files don't
    generate an identical push every day. force=True skips both the enable flag
    and the dedup — used by the manual API trigger.
    """
    settings = db.get_settings()
    if not force and settings.get("hr_notify_enabled", "0") != "1":
        return {"ok": False, "error": "hr_notify_enabled=0"}

    # Same as _do_scrape: the cron job runs in its own event loop, so the client
    # built in the app loop is dead here — relogin rebuilds it.
    await scraper.relogin()
    html = await scraper.fetch_hr_html()
    if not html:
        return {"ok": False, "error": "fetch myhr.php failed"}

    rows = db.attach_badges(hr.parse_hr(html))
    # No rows is either "everything cleared" or "could not read the page". Treating
    # both as the latter sat on ten cleared files for a week (2026-12-18 → 25).
    empty = not rows and hr.is_empty_page(html)
    if not rows and not empty:
        print(f"[scheduler] H&R: myhr.php has no rows and is not recognisably empty ({len(html)} chars)")
        return {"ok": False, "error": hr.UNREADABLE}
    summary = hr.summarize(rows, float(settings.get("hr_slack_hours") or 24))
    # Both phases run before the dedup early-return below: the at-risk set stays
    # identical for days, so anything behind the digest check would never fire.
    await hr_fix.check_cleared(rows, settings)
    await hr_fix.check_vanished(rows, settings, page_empty=empty)
    await hr_fix.scan_and_prompt(rows, settings)

    fingerprint = hr.digest(summary)
    result = {
        "ok": True,
        "total": len(rows),
        "risky": len(summary["risky"]),
        "hits": summary["hit_count"],
        "seeding": summary["seeding_count"],
        "sent": False,
    }

    if not summary["risky"] and not summary["hits"]:
        db.set_meta("hr_last_digest", "")
        return result
    if not force and db.get_meta("hr_last_digest") == fingerprint:
        print(f"[scheduler] H&R unchanged ({fingerprint}) — no push")
        return result

    body = hr.format_message(summary)
    if config.LINE_ACCESS_TOKEN and config.LINE_USER_ID:
        await line_notify.notify_hr(body)
    if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
        await telegram_notify.notify_hr(body)
    db.set_meta("hr_last_digest", fingerprint)
    result["sent"] = True
    print(
        f"[scheduler] H&R push sent — {result['risky']} risky, {result['hits']}/{hr.HR_CAP} violations",
    )
    return result


# Both H&R jobs relogin(), which swaps the module-global scraper client. APScheduler
# runs them in a thread pool, so a report scheduled at 09:00 and the 09:10 check can
# overlap and aclose() the client the other is mid-request on. Held only around the
# sync job wrappers (each owns its own event loop) — never inside the coroutine, where
# a manual force call would block the app's loop.
_hr_lock = threading.Lock()


def _hr_job():
    try:
        with _hr_lock:
            _run_async(check_hr())
    except Exception as e:
        print(f"[scheduler] H&R check error: {e}")


async def send_hr_report(force: bool = False) -> dict:
    """Push the daily full-status H&R report to Telegram.

    Read-only on purpose: no check_cleared/check_vanished/scan_and_prompt here. Those
    fire permanent-delete prompts and re-snapshot hr_seen, and the user picks this hour
    expecting a report, not a delete question. hr_check (09:10/21:10) stays the only
    job with side effects. Independent of hr_notify_enabled — that flag gates the risk
    alert, and someone who wants only the daily report would otherwise get nothing.
    """
    if not force and db.get_settings().get("hr_report_enabled", "0") != "1":
        return {"ok": False, "error": "hr_report_enabled=0"}
    result = {"ok": False, "error": "unknown"}
    with _record("hr_report", "manual" if force else "auto") as box:
        await scraper.relogin()  # cron job runs in its own loop — see _check_hr_once
        html = await scraper.fetch_hr_html()
        if not html:
            box["error"] = "fetch myhr.php failed"
            return {"ok": False, "error": box["error"]}
        settings = db.get_settings()
        rows = db.attach_badges(hr.parse_hr(html))
        if not rows and not hr.is_empty_page(html):
            # "0 รายการ" would read as all clear — say the page could not be read.
            await telegram_notify.notify_hr(f"⚠️ รายงาน H&R: {hr.UNREADABLE}\nเช็คเองที่ {scraper.HR_URL}")
            box["error"] = hr.UNREADABLE
            return {"ok": False, "error": box["error"]}
        summary = hr.summarize(rows, float(settings.get("hr_slack_hours") or 24))
        await telegram_notify.notify_hr(hr.format_report(summary))
        result = {
            "ok": True,
            "total": len(rows),
            "risky": len(summary["risky"]),
            "hits": summary["hit_count"],
        }
        box.update({k: v for k, v in result.items() if k != "ok"})
    return result


def _hr_report_job():
    try:
        with _hr_lock:
            _run_async(send_hr_report())
    except Exception as e:
        print(f"[scheduler] H&R report error: {e}")


def _parse_hhmm(value: str) -> tuple[int, int]:
    """"HH:MM" -> (hour, minute). Junk falls back to 09:00 instead of raising —
    this runs inside the settings PUT, where a crash would leave no job at all."""
    try:
        hh, mm = value.split(":")
        hour, minute = int(hh), int(mm)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute
    except (ValueError, AttributeError):
        pass
    return 9, 0


def reload_hr_report_job():
    """(Re)schedule the daily H&R report from DB settings — off = no job at all."""
    settings = db.get_settings()
    if settings.get("hr_report_enabled", "0") != "1":
        if _scheduler.get_job("hr_report"):
            _scheduler.remove_job("hr_report")
        print("[scheduler] H&R daily report off")
        return
    hour, minute = _parse_hhmm(settings.get("hr_report_time", "09:00"))
    _scheduler.add_job(
        _hr_report_job,
        CronTrigger(hour=hour, minute=minute, timezone=config.TZ),
        id="hr_report",
        replace_existing=True,
    )
    print(f"[scheduler] H&R daily report set — {hour:02d}:{minute:02d}")


def _update_progress(
    source_label: str,
    source_idx: int,
    source_total: int,
    page: int,
    found: int,
):
    global _scrape_progress
    _scrape_progress = {
        "source": source_label,
        "source_idx": source_idx,
        "source_total": source_total,
        "page": page,
        "found": found,
    }


def _scrape_job():
    _run_async(_do_scrape())


def _cleanup_job():
    with _record("cleanup") as box:
        settings = db.get_settings()
        days = int(settings.get("retention_days", 7))
        deleted = db.cleanup_old_records(days=days)
        # The run log rides the same retention knob — no second cron for one DELETE.
        runs_deleted = db.cleanup_old_runs(days=max(days, 14))
        box.update(days=days, deleted=deleted, runs_deleted=runs_deleted)
        print(
            f"[scheduler] weekly cleanup — deleted {deleted} old records (>{days} days)",
        )


def _minute_pattern(interval: int) -> str:
    """Convert an interval (minutes) to a cron minute expression."""
    patterns = {15: "0,15,30,45", 20: "0,20,40", 30: "0,30", 60: "0"}
    return patterns.get(interval, "0,30")


def reload_scrape_job():
    """Set up scrape jobs using intervals from DB settings."""
    settings = db.get_settings()
    night_interval = int(settings.get("scrape_interval_night", 30))
    day_interval = int(settings.get("scrape_interval_day", 60))
    night_minutes = _minute_pattern(night_interval)
    day_minutes = _minute_pattern(day_interval)

    # Night window: 19:00–01:00
    _scheduler.add_job(
        _scrape_job,
        CronTrigger(hour="19,20,21,22,23,0", minute=night_minutes, timezone=config.TZ),
        id="scrape_night",
        replace_existing=True,
    )
    # Day window: 06:00–19:00
    _scheduler.add_job(
        _scrape_job,
        CronTrigger(
            hour="6,7,8,9,10,11,12,13,14,15,16,17,18",
            minute=day_minutes,
            timezone=config.TZ,
        ),
        id="scrape_day",
        replace_existing=True,
    )
    # End-of-day sweep: catch last-minute uploads before midnight rollover
    _scheduler.add_job(
        _scrape_job,
        CronTrigger(hour=23, minute=58, timezone=config.TZ),
        id="scrape_eod",
        replace_existing=True,
    )
    print(
        f"[scheduler] scrape jobs set — night (19:00-01:00 / {night_interval}min), day (06:00-19:00 / {day_interval}min), end-of-day (23:58)",
    )
    if _scheduler.running:
        _update_next()


def _backup_job():
    with _record("backup") as box:
        backup_dir = "/data/backups"
        retention = 30
        path = backup_db(
            config.DB_PATH,
            backup_dir,
            prefix="torrent",
            retention_days=retention,
        )
        if path:
            box.update(file=Path(path).name, retention_days=retention)
            print(f"[scheduler] backup: {path}")
        else:
            box["error"] = "backup failed or nothing to backup"
            print("[scheduler] backup: failed or nothing to backup")


def start():
    reload_scrape_job()
    _scheduler.add_job(
        _cleanup_job,
        CronTrigger(hour=3, minute=0, timezone=config.TZ),
        id="cleanup",
        replace_existing=True,
    )
    _scheduler.add_job(
        _backup_job,
        CronTrigger(hour=3, minute=0, timezone=config.TZ),
        id="backup",
        replace_existing=True,
    )
    # H&R check every 6h (03:10/09:10/15:10/21:10). Twice a day left a file that went
    # stale right after a round waiting up to 12h for its auto-fix prompt, and only 3
    # prompts go out per round. The digest dedup keeps the extra rounds silent unless
    # the at-risk set actually changed.
    _scheduler.add_job(
        _hr_job,
        CronTrigger(hour="3,9,15,21", minute=10, timezone=config.TZ),
        id="hr_check",
        replace_existing=True,
    )
    reload_hr_report_job()
    _scheduler.start()
    _update_next()
    # Enforce retention immediately on startup — restarts can otherwise skip the daily 03:00 slot.
    try:
        _cleanup_job()
    except Exception as e:
        print(f"[scheduler] startup cleanup error: {e}")
    print("[scheduler] started")


def stop():
    _scheduler.shutdown(wait=False)


def _update_next():
    global _next_scrape
    try:
        earliest = None
        for job_id in ("scrape_night", "scrape_day", "scrape_eod"):
            job = _scheduler.get_job(job_id)
            if not job:
                continue
            nrt = getattr(job, "next_run_time", None)
            if nrt and (earliest is None or nrt < earliest):
                earliest = nrt
        if earliest:
            _next_scrape = earliest.strftime("%Y-%m-%d %H:%M")
    except Exception:
        pass


def status() -> dict:
    _update_next()
    return {
        "last_scrape": _last_scrape,
        "next_scrape": _next_scrape,
        "scrape_status": _scrape_status,
        "scraper_ready": scraper.is_ready(),
        "scrape_progress": _scrape_progress,
        "line_configured": bool(config.LINE_ACCESS_TOKEN and config.LINE_USER_ID),
        "telegram_configured": bool(
            config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID,
        ),
    }


async def trigger_now():
    """Manual scrape trigger from API."""
    await _do_scrape("manual")
