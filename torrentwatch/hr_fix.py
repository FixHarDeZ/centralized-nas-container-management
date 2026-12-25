"""Hit & Run auto-fix: ask on Telegram, re-add the .torrent, report when cleared.

A file goes stale on myhr.php when its Download Station task is gone — the tracker
stops seeing us and the 48h seed requirement never completes. Dropping the .torrent
back into the watch folder (already mounted at /downloads) makes DSM pick it up.

Nothing downloads without an explicit Telegram confirm: re-adding a task costs
bandwidth and may re-download the payload, so it is never automatic.
"""

import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import config
import db
import dsm
import hr
import hr_delete
import line_notify
import scraper
import telegram_notify

_PROMPT_TTL_H = 12.0  # a button older than this is stale — state has moved on
_MAX_PROMPTS_PER_ROUND = 3
_TZ = ZoneInfo(config.TZ)
_FIX_GRACE_H = 24.0  # DS should have picked the .torrent up long before this
# A DS task that exists but is still not seeding this long after the fix is wedged
# on the DS side (hash_checking that never ends, progress that never counts).
# Re-adding the .torrent cannot help while the task is there, so say so once instead.
_FIX_WEDGED_H = 120.0
_REASK = ("stalled", "expired", "failed")  # hr_fixes states scan_and_prompt may ask again


def _fmt(v) -> str:
    return "?" if v is None else f"{v:.1f}"


def _older_than(ts: str | None, hours: float) -> bool:
    try:
        return datetime.fromisoformat(ts) < datetime.now(_TZ) - timedelta(hours=hours)
    except (TypeError, ValueError):
        return False


def _detail_url(site_id: str) -> str:
    return f"{config.SITE_BASE_URL}/details.php?id={site_id}"


async def scan_and_prompt(rows: list[dict], settings: dict) -> int:
    """Ask about stale warned files. Returns how many prompts were sent."""
    if settings.get("hr_autofix_enabled", "0") != "1":
        return 0
    if not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID):
        return 0

    for expired in db.hr_fix_expire_pending(_PROMPT_TTL_H):
        print(f"[hr_fix] prompt expired for {expired}")

    stale_h = float(settings.get("hr_fix_stale_hours") or 24)
    sent = 0
    for row in hr.fix_candidates(rows, stale_h, limit=_MAX_PROMPTS_PER_ROUND * 2):
        prev = db.hr_fix_get(row["site_id"])
        # Only an attempt that went nowhere re-asks. Everything else is a decision
        # (skipped, or 🗑 from skipped → del_confirm/deleted — re-prompting there
        # would overwrite the delete target or re-download a file taken as a hit)
        # or still in flight (pending, fixed, wedged).
        if prev and prev["status"] not in _REASK:
            continue
        badge_line = f"{row['badges']}\n" if row.get("badges") else ""
        text = (
            f"🛠 H&R auto-fix?\n\n"
            f"🎬 {row['title'][:80]}\n"
            f"{badge_line}"
            f"⏳ seed {_fmt(row['seeded_h'])}/{_fmt(row['target_h'])} ชม."
            f" · ขาดอีก {_fmt(row['remaining_h'])} ชม.\n"
            f"📡 ระบบเห็นล่าสุด {_fmt(row['last_seen_h'])} ชม. ที่แล้ว (งานใน DS น่าจะหายไปแล้ว)\n"
            f"⌛ เหลือเวลา {_fmt(row['slack_h'])} ชม. (ครบกำหนด {row['deadline']})\n\n"
            f"โหลด .torrent ใส่ watch folder ให้ Download Station seed ต่อไหม?\n"
            f"⚠️ ถ้าไฟล์เดิมถูกลบไปแล้ว DS จะโหลดใหม่ทั้งไฟล์ก่อนถึงจะเริ่ม seed"
        )
        message_id = await telegram_notify.send_buttons(
            text,
            [[
                {"text": "✅ fix เลย", "callback_data": f"hrfix:y:{row['site_id']}"},
                {"text": "❌ ข้าม", "callback_data": f"hrfix:n:{row['site_id']}"},
            ]],
        )
        if message_id is None:
            continue
        db.hr_fix_add_pending(row["site_id"], row["title"], message_id)
        sent += 1
        if sent >= _MAX_PROMPTS_PER_ROUND:
            break
    if sent:
        print(f"[hr_fix] {sent} auto-fix prompt(s) sent")
    return sent


async def apply_fix(site_id: str) -> tuple[bool, str]:
    """Re-check the row, then write its .torrent into the watch folder."""
    await scraper.relogin()
    html = await scraper.fetch_hr_html()
    if not html:
        return False, "ดึง myhr.php ไม่สำเร็จ"

    row = next((r for r in hr.parse_hr(html) if r["site_id"] == site_id), None)
    if row is None:
        return False, "ไม่เจอรายการนี้ใน myhr.php แล้ว"
    if row.get("seeding_now"):
        return False, "ตอนนี้ระบบเห็น client กำลัง seed อยู่แล้ว ไม่ต้อง fix"
    if hr.is_cleared(row):
        return False, "seed ครบแล้ว ไม่ต้อง fix"

    data = await scraper.fetch_torrent_bytes("", _detail_url(site_id))
    if not data:
        return False, "โหลดไฟล์ .torrent ไม่สำเร็จ"

    dest = Path(config.NAS_DOWNLOADS_DIR) / db.torrent_filename(row["title"])
    try:
        dest.write_bytes(data)
    except OSError as e:
        # An escaping OSError left the row 'pending', so the poller re-asked and
        # re-failed every cycle with nothing said in Telegram. Report it instead.
        return False, f"เขียนไฟล์ลง watch folder ไม่สำเร็จ: {e}"
    return True, f"{dest.name} ({len(data):,} bytes)"


async def check_cleared(rows: list[dict], settings: dict | None = None) -> int:
    """Notify LINE+Telegram for fixed files that have now seeded their full 48h.

    Only rows still present on the page count — parse_hr returns [] when the table
    is missing, and a disappearing row is not proof of success.
    """
    if not rows:
        return 0
    by_id = {r["site_id"]: r for r in rows}
    tasks = _UNASKED  # fetched once, and only when something looks stalled
    done = 0
    for fix in db.hr_fix_by_status("fixed"):
        row = by_id.get(fix["site_id"])
        if row is None:
            continue
        if not hr.is_cleared(row):
            # DS never picked it up (watch folder off, task errored). Left as
            # "fixed" the row would never be re-prompted and would drift to hit.
            if not row.get("seeding_now"):
                if tasks is _UNASKED:
                    tasks = await ds_tasks()
                if tasks is None:
                    continue  # cannot tell — ask again next round
                names = db.hr_title_variants(fix["site_id"], fix["title"], row["title"])
                task = dsm.find_task(tasks, names, [db.torrent_filename(n) for n in names])
                if task:
                    # The task is there, just not seeding yet: the payload was gone,
                    # so DS is re-downloading it first. Re-prompting would drop the
                    # same .torrent in again and start a second copy of that download.
                    if not _older_than(fix["decided_at"], _FIX_WEDGED_H):
                        # DS may already be sitting on a finished payload without
                        # knowing it (dead progress counter — see dsm.nudge_task), and
                        # then it never seeds and the H&R clock runs out in silence.
                        # Not gated on the grace window: a hash check is cheap, and the
                        # reason grace exists (do not call it stalled too early) has
                        # nothing to do with asking DS to look at the file again.
                        await nudge_task(task["id"])
                        continue
                    # Days on and still not seeding: DS itself is stuck. Left as
                    # "fixed" this row would never clear, never re-prompt and never
                    # say anything — only a human can unstick Download Station.
                    db.hr_fix_set_status(fix["site_id"], "wedged", "task ค้างใน Download Station ไม่ขยับ")
                    print(f"[hr_fix] {fix['site_id']} wedged in Download Station")
                    if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
                        await telegram_notify.notify_hr(
                            f"⚠️ task ค้างใน Download Station\n\n"
                            f"🎬 {fix['title'][:80]}\n"
                            f"หย่อน .torrent ไปแล้ว {_FIX_WEDGED_H:.0f} ชม. แต่ยังไม่เริ่ม seed —"
                            f" ต้องเข้าไปดู/ลบ task ใน Download Station เอง"
                        )
                    continue
                if not _older_than(fix["decided_at"], _FIX_GRACE_H):
                    continue  # DS may not have swept the watch folder yet
                db.hr_fix_set_status(fix["site_id"], "stalled", "ไม่มี task ใน Download Station หลัง fix 24 ชม.")
                print(f"[hr_fix] {fix['site_id']} stalled — will re-prompt")
                if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
                    await telegram_notify.notify_hr(
                        f"⚠️ fix ไม่ติด — Download Station ไม่มี task นี้หลังผ่านไป 24 ชม.\n\n"
                        f"🎬 {fix['title'][:80]}\n"
                        f"จะถามใหม่ในรอบถัดไป"
                    )
            continue
        body = (
            f"✅ พ้น Hit & Run แล้ว\n\n"
            f"🎬 {row['title'][:80]}\n"
            f"⏳ seed {_fmt(row['seeded_h'])}/{_fmt(row['target_h'])} ชม. ครบตามกำหนด"
        )
        if config.LINE_ACCESS_TOKEN and config.LINE_USER_ID:
            await line_notify.notify_hr(body)
        if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
            await telegram_notify.notify_hr(body)
        db.hr_fix_set_status(fix["site_id"], "cleared", "seed ครบ 48 ชม. ตามกำหนด")
        if hr_delete.enabled(settings or {}):
            await hr_delete.prompt_delete(fix["site_id"], fix["title"])
        done += 1
    if done:
        print(f"[hr_fix] {done} file(s) cleared H&R")
    return done


_CLEAR_TOLERANCE_H = 2.0  # how far short a last sighting may be and still count as done

# Statuses that have not yet passed the "cleared" gate. Anything else (cleared,
# del_*, deleted) has already been offered for deletion and must not be re-asked.
_PRE_CLEAR = ("pending", "fixed", "stalled", "wedged", "failed", "skipped", "expired")

_UNASKED = object()  # "have not called DS yet", which None (= DS unreachable) cannot say


async def nudge_task(task_id: str) -> bool:
    """Pause+resume one task so DS re-checks it. False when DS could not be asked."""
    try:
        async with dsm.Dsm() as d:
            await d.nudge_task(task_id)
        print(f"[hr_fix] nudged Download Station task {task_id}")
        return True
    except dsm.DsmError as e:
        print(f"[hr_fix] nudge {task_id} ไม่สำเร็จ: {e}")
        return False


async def ds_tasks() -> list[dict] | None:
    """Every Download Station task, or None when DS could not be reached."""
    try:
        async with dsm.Dsm() as d:
            return await d.list_tasks()
    except dsm.DsmError as e:
        print(f"[hr_fix] ถาม Download Station ไม่สำเร็จ: {e}")
        return None


async def check_vanished(
    rows: list[dict], settings: dict | None = None, page_empty: bool = False
) -> int:
    """Handle rows that dropped off myhr.php, then re-snapshot the page.

    check_cleared only ever sees a file that is still listed at 48/48, which the
    twice-a-day read almost never catches — bearbit removes the row as soon as the
    obligation is met. This closes that gap for every listed file, not just the
    auto-fixed ones, using the last sighting as proof (hr.was_cleared).

    `page_empty` = the caller verified the page really lists nothing (hr.is_empty_page).
    """
    if not rows and not page_empty:
        # parse_hr returns [] for a failed fetch too — that is not 20 files clearing.
        return 0
    settings = settings or {}
    present = {r["site_id"] for r in rows if r["site_id"]}
    tasks = _UNASKED  # fetched once, and only if something actually needs DS
    done = 0
    released: list[dict] = []  # gone from the page without a full seed on record
    for snap in db.hr_seen_vanished(present):
        site_id = snap["site_id"]
        fix = db.hr_fix_get(site_id)
        # myhr.php shows the current name; DS holds the one from download time, and an
        # uploader can rename a row in between. Match on every name we know.
        names = db.hr_title_variants(site_id, snap["title"], fix["title"] if fix else "")
        seed_line = f"⏳ seed {_fmt(snap['seeded_h'])}/{_fmt(snap['target_h'])} ชม. แล้วหลุดจากหน้า myhr"
        if not hr.was_cleared(snap, _CLEAR_TOLERANCE_H):
            # bearbit drops rows that still read 10-12h short (seen 13-15/09 on three
            # auto-fixed files, DS then showed 320h+ seeded), and the snapshot alone
            # cannot tell. DS's own seed clock can. A `hit` row stays abandoned.
            seed_h = None
            if snap["state"] != "hit" and dsm.configured():
                if tasks is _UNASKED:
                    tasks = await ds_tasks()
                seed_h = _ds_seed_h(tasks, names)
            target = snap["target_h"] or _ORPHAN_TARGET_H
            if tasks is None:
                # DS down is not "DS has no such task" — ask again next round.
                print(f"[hr_fix] {site_id} ถาม Download Station ไม่ได้ — เก็บ snapshot ไว้รอบหน้า")
                continue
            if seed_h is None:
                # Short and still gone is normal since the 2026-12-18 rules: bearbit
                # waives a file with 10+ other seeders, or one uploaded back 1x. Say
                # so, but do not record it `cleared` — a row that comes back must
                # still be able to get an auto-fix prompt. A `hit` stays silent.
                if snap["state"] != "hit" and (not fix or fix["status"] in _PRE_CLEAR):
                    released.append(snap)
                db.hr_seen_forget(site_id)
                print(
                    f"[hr_fix] {site_id} หายจากหน้า myhr แต่ครั้งสุดท้ายยังขาด "
                    f"{_fmt(snap['remaining_h'])} ชม. ({snap['state']}) — ไม่ถือว่าครบ"
                )
                continue
            if seed_h < target:
                # Still seeding on DS — keep the snapshot and ask DS again next round,
                # otherwise the file is lost the moment it finishes.
                print(f"[hr_fix] {site_id} หายจากหน้า myhr, DS seed {_fmt(seed_h)}/{_fmt(target)} ชม. — รอรอบหน้า")
                continue
            seed_line = f"⏳ Download Station seed แล้ว {_fmt(seed_h)} ชม. (หลุดจากหน้า myhr)"

        # "cleared" stays retriable: the row only survives in hr_seen when a previous
        # round marked it cleared but could not send the prompt.
        if fix and fix["status"] not in _PRE_CLEAR + ("cleared",):
            db.hr_seen_forget(site_id)
            continue
        title = snap["title"] or (fix["title"] if fix else site_id)
        if hr_delete.enabled(settings) and tasks is _UNASKED:
            tasks = await ds_tasks()
        if await _close_cleared(site_id, title, names, fix, seed_line, settings, tasks):
            db.hr_seen_forget(site_id)
            done += 1
    await _notify_released(released)
    done += await _sweep_orphans(present, settings, tasks)
    db.hr_seen_snapshot(rows)
    if done:
        print(f"[hr_fix] {done} file(s) cleared H&R by dropping off the page")
    return done


_RELEASED_MAX = 20  # titles per message — Telegram rejects anything past 4096 chars


async def _notify_released(snaps: list[dict]):
    """One message for every file the site stopped holding us to this round."""
    if not snaps or not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID):
        return
    lines = [
        f"🎬 {(s['title'] or s['site_id'])[:80]}\n"
        f"    เห็นล่าสุด seed {_fmt(s['seeded_h'])}/{_fmt(s['target_h'])} ชม."
        for s in snaps[:_RELEASED_MAX]
    ]
    if len(snaps) > _RELEASED_MAX:
        lines.append(f"…และอีก {len(snaps) - _RELEASED_MAX} ไฟล์")
    await telegram_notify.notify_hr(
        f"✅ ไม่อยู่ในรายการ H&R แล้ว {len(snaps)} ไฟล์\n"
        f"(เว็บยกเว้นให้ หรือครบด้วยทางอื่น เช่นปล่อยคืนครบ 1 เท่า)\n\n" + "\n".join(lines)
    )


# Target to hold an orphan to: its snapshot (and so its own target) is gone, and
# 48h is the largest bearbit target seen.
_ORPHAN_TARGET_H = 48.0


def _ds_seed_h(tasks: list[dict] | None, names: list[str]) -> float | None:
    """Hours DS has seeded the matching task, None when there is no evidence."""
    if not tasks or not names:
        return None
    task = dsm.find_task(tasks, names, [db.torrent_filename(n) for n in names])
    elapsed = (((task or {}).get("additional") or {}).get("detail") or {}).get("seedelapsed")
    return elapsed / 3600 if isinstance(elapsed, (int, float)) else None


async def _sweep_orphans(present: set[str], settings: dict, tasks) -> int:
    """Close auto-fixed rows whose snapshot was already forgotten.

    Before DS seed time counted as proof, a fixed row that vanished short was
    forgotten and sat at `fixed` forever — never offered for deletion. `cleared`
    rides along so an orphan whose prompt failed to send gets asked again. Only a DS
    task seeded past the target counts; everything else stays silent (most of
    these tasks are long gone, and a notice per row would flood the chat).
    """
    if not hr_delete.enabled(settings):
        return 0
    seen = {s["site_id"] for s in db.hr_seen_vanished(set())}
    orphans = [
        f for st in ("fixed", "stalled", "cleared") for f in db.hr_fix_by_status(st)
        if f["site_id"] not in present and f["site_id"] not in seen
    ]
    if not orphans:
        return 0
    if tasks is _UNASKED:
        tasks = await ds_tasks()
    done = 0
    for fix in orphans:
        site_id = fix["site_id"]
        names = db.hr_title_variants(site_id, fix["title"])
        seed_h = _ds_seed_h(tasks, names)
        if seed_h is None or seed_h < _ORPHAN_TARGET_H:
            continue
        seed_line = f"⏳ Download Station seed แล้ว {_fmt(seed_h)} ชม. (หลุดจากหน้า myhr)"
        if await _close_cleared(site_id, fix["title"], names, fix, seed_line, settings, tasks):
            done += 1
    return done


async def _close_cleared(site_id, title, names, fix, seed_line, settings, tasks) -> bool:
    """Mark a row cleared and offer deletion. False = keep it to retry next round."""
    told_cleared = bool(fix and fix["status"] in ("fixed", "stalled"))
    if told_cleared:
        # The user pressed a button for this one, so close the loop on it.
        body = f"✅ พ้น Hit & Run แล้ว\n\n🎬 {title[:80]}\n{seed_line}"
        if config.LINE_ACCESS_TOKEN and config.LINE_USER_ID:
            await line_notify.notify_hr(body)
        if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
            await telegram_notify.notify_hr(body)
    if fix:
        # Always write a note: the default blank wipes the old one, and the history
        # page then shows a row with no reason at all.
        db.hr_fix_set_status(site_id, "cleared", "seed ครบ หลุดจากหน้า myhr แล้ว")
    else:
        db.hr_fix_add_cleared(site_id, title)
    if not hr_delete.enabled(settings):
        return True
    if tasks is None or tasks is _UNASKED:
        # DS could not be asked. Deciding now would either send a prompt that
        # dead-ends at del_failed (terminal — the file is then lost for good)
        # or write off a file that is really there. Keep the snapshot instead.
        db.hr_fix_set_status(site_id, "cleared", "ถาม Download Station ไม่ได้ — รอรอบหน้า")
        print(f"[hr_fix] {site_id} ถาม Download Station ไม่ได้ — เก็บ snapshot ไว้รอบหน้า")
        return False
    if dsm.find_task(tasks, names, [db.torrent_filename(n) for n in names]) is None:
        if not names:
            # No real title to match on, so a miss proves nothing. Writing the
            # file off here would lose it exactly the way check_cleared did.
            db.hr_fix_set_status(site_id, "cleared", "ไม่มีชื่อเรื่องให้เทียบกับ DS — รอรอบหน้า")
            print(f"[hr_fix] {site_id} ไม่มีชื่อเรื่องให้เทียบกับ DS — เก็บ snapshot ไว้รอบหน้า")
            return False
        # Downloaded outside this NAS (phone, another client), so there is no
        # task and no payload of ours to remove — tell the user to do it there.
        # Delete-only: hr.fix_candidates reads the same "no client" signal as
        # its auto-fix trigger.
        db.hr_fix_set_status(site_id, "cleared", "ไม่มี task ใน Download Station — แจ้งให้ลบที่ client อื่น")
        if config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID:
            # An auto-fixed row was already told it cleared a few lines up; only
            # the "not ours to delete" half is news to it.
            head = "" if told_cleared else f"✅ พ้น Hit & Run แล้ว\n\n🎬 {title[:80]}\n{seed_line}\n"
            await telegram_notify.notify_hr(
                f"{head}"
                f"📱 ไม่มี task ใน Download Station — โหลดจาก client อื่น (เช่นมือถือ)\n"
                f"ลบจาก client นั้นได้เลย"
            )
        print(f"[hr_fix] {site_id} ไม่มี task ใน DS (โหลดจากที่อื่น) — แจ้งให้ลบเอง")
        return True
    if not await hr_delete.prompt_delete(site_id, title):
        # Telegram refused the send. Keep the snapshot so the next round asks
        # again — dropping it here would lose the file the way check_cleared did.
        print(f"[hr_fix] {site_id} ส่งคำถามลบไม่สำเร็จ — เก็บ snapshot ไว้ลองใหม่รอบหน้า")
        return False
    return True


def skipped_buttons(site_id: str) -> list[list[dict]]:
    """What a skipped prompt keeps: undo to fix, or go find the file and delete it."""
    return [
        [{"text": "↩️ เปลี่ยนใจ fix เลย", "callback_data": f"hrfix:y:{site_id}"}],
        [{"text": "🗑 ดูไฟล์ก่อนลบ", "callback_data": f"hrdel:ask:{site_id}"}],
    ]


async def _handle_callback(cb: dict):
    data = cb.get("data") or ""
    cb_id = cb.get("id") or ""
    message = cb.get("message") or {}
    chat_id = str((message.get("chat") or {}).get("id") or "")
    message_id = message.get("message_id")

    # This flow writes files to the NAS — only the configured chat may drive it.
    if chat_id != str(config.TELEGRAM_CHAT_ID):
        await telegram_notify.answer_callback(cb_id, "ไม่ได้รับอนุญาต")
        print(f"[hr_fix] callback from unexpected chat {chat_id} ignored")
        return
    if data.startswith("hrdel:"):
        _, action, site_id = data.split(":", 2)
        await hr_delete.handle_callback(action, site_id, cb_id, message_id)
        return
    if not data.startswith("hrfix:"):
        await telegram_notify.answer_callback(cb_id)
        return

    _, action, site_id = data.split(":", 2)
    fix = db.hr_fix_get(site_id)
    # `skipped` stays open to ✅: the skip button sits right next to fix, and a
    # mis-tap used to be final. apply_fix re-reads myhr.php, so a late change of
    # mind on a row that has since cleared or dropped off is refused there.
    allowed = ("pending", "skipped") if action == "y" else ("pending",)
    if fix is None or fix["status"] not in allowed:
        state = fix["status"] if fix else "ไม่พบ"
        await telegram_notify.answer_callback(cb_id, f"ปุ่มนี้ใช้ไปแล้ว ({state})")
        return

    if action == "n":
        db.hr_fix_set_status(site_id, "skipped")
        await telegram_notify.answer_callback(cb_id, "ข้ามแล้ว")
        if message_id:
            await telegram_notify.edit_message(
                message_id,
                f"❌ ข้าม — {fix['title'][:80]}\n\nกดผิด? เปลี่ยนใจได้จากปุ่มด้านล่าง",
                skipped_buttons(site_id),
            )
        return

    await telegram_notify.answer_callback(cb_id, "กำลังโหลด .torrent ...")
    ok, detail = await apply_fix(site_id)
    db.hr_fix_set_status(site_id, "fixed" if ok else "failed", detail)
    icon = "✅" if ok else "⚠️"
    head = "ส่งเข้า watch folder แล้ว" if ok else "fix ไม่สำเร็จ"
    if message_id:
        await telegram_notify.edit_message(
            message_id,
            f"{icon} {head} — {fix['title'][:80]}\n{detail}",
        )
    print(f"[hr_fix] apply {site_id}: ok={ok} {detail}")


async def poll_loop():
    """Long-poll Telegram for button presses. Started from the app lifespan."""
    if not (config.TELEGRAM_BOT_TOKEN and config.TELEGRAM_CHAT_ID):
        print("[hr_fix] telegram not configured — poller off")
        return
    telegram_notify.POLLER_ACTIVE = True
    print("[hr_fix] telegram callback poller started")
    while True:
        try:
            offset = int(db.get_meta("tg_last_update_id") or 0)
            updates = await telegram_notify.poll_callbacks(offset + 1 if offset else 0)
            for u in updates:
                db.set_meta("tg_last_update_id", str(u["update_id"]))
                if "callback_query" in u:
                    await _handle_callback(u["callback_query"])
        except asyncio.CancelledError:
            telegram_notify.POLLER_ACTIVE = False
            raise
        except Exception as e:
            print(f"[hr_fix] poll error: {e}")
            await asyncio.sleep(15)


if __name__ == "__main__":
    # check_vanished against a temp DB, with Telegram/LINE stubbed out. Covers the
    # branching that has no other coverage: the empty-page guard, the ≤2h tolerance,
    # the hit exclusion, and the retry a failed Telegram send has to leave behind.
    import tempfile

    # config is already imported by the time this runs, so DATA_DIR is settled —
    # point the connection helper at a throwaway file instead.
    config.DB_PATH = tempfile.mkdtemp() + "/selfcheck.db"
    db.init_db()

    _prompts: list[str] = []
    _notices: list[str] = []

    async def _fake_buttons(text, kb):
        _prompts.append(text)
        return 1

    async def _fake_notify(body):
        _notices.append(body)

    async def _dead_buttons(text, kb):
        return None

    _ds: list[dict] | None = [
        {"id": "1", "title": "x", "additional": {"detail": {"uri": "หนัง 1.torrent"}}},
        {"id": "2", "title": "x", "additional": {"detail": {"uri": "หนัง 9.torrent"}}},
        {"id": "3", "title": "x", "additional": {"detail": {"uri": "หนัง 5.torrent"}}},
    ]

    async def _fake_tasks():
        return _ds

    telegram_notify.send_buttons = _fake_buttons
    telegram_notify.notify_hr = _fake_notify
    line_notify.notify_hr = _fake_notify
    hr_delete.enabled = lambda s: True
    ds_tasks = _fake_tasks

    _nudged: list[str] = []

    async def _fake_nudge(task_id):
        _nudged.append(task_id)
        return True

    nudge_task = _fake_nudge
    config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID = "t", "c"
    config.LINE_ACCESS_TOKEN, config.LINE_USER_ID = "", ""

    def _row(site_id, remaining, state="ok"):
        return {
            "site_id": site_id,
            "title": f"หนัง {site_id}",
            "seeded_h": 48.0 - remaining,
            "target_h": 48.0,
            "remaining_h": remaining,
            "state": state,
        }

    async def _selfcheck():
        global _ds
        page = [_row("1", 1.5), _row("2", 20.0), _row("3", 0.0), _row("4", 5.0, "hit")]
        assert await check_vanished(page, {}) == 0  # first pass only snapshots
        assert _prompts == []
        assert await check_vanished([], {}) == 0  # failed fetch is not "all cleared"
        assert _prompts == []

        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert len(_prompts) == 1 and "หนัง 1" in _prompts[0]
        assert db.hr_fix_get("1")["status"] == "del_asked"
        assert db.hr_fix_get("2") is None and db.hr_fix_get("4") is None
        # no "cleared" push for a file that skipped auto-fix; the one that left 20h
        # short is reported as released, the hit is not
        assert len(_notices) == 1 and "หนัง 2" in _notices[0] and "หนัง 4" not in _notices[0]
        _notices.clear()

        db.hr_fix_add_pending("9", "หนัง 9", 5)
        db.hr_fix_set_status("9", "fixed", "x.torrent")
        await check_vanished([_row("9", 0.5), _row("3", 0.0)], {})
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("9")["status"] == "del_asked"
        assert len(_notices) == 1 and "พ้น Hit & Run" in _notices[0]

        db.hr_seen_snapshot([_row("7", 0.0)])
        db.hr_fix_add_cleared("7", "หนัง 7")
        db.hr_fix_set_status("7", "deleted", "ok")
        _before = len(_prompts)
        assert await check_vanished([_row("3", 0.0)], {}) == 0
        assert len(_prompts) == _before

        telegram_notify.send_buttons = _dead_buttons
        db.hr_seen_snapshot([_row("5", 0.0)])
        assert await check_vanished([_row("3", 0.0)], {}) == 0
        assert db.hr_fix_get("5")["status"] == "cleared"  # snapshot kept for a retry
        telegram_notify.send_buttons = _fake_buttons
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("5")["status"] == "del_asked"
        assert await check_vanished([_row("3", 0.0)], {}) == 0  # snapshot dropped now

        # downloaded elsewhere (phone): no DS task, so say so instead of offering a delete
        db.hr_seen_snapshot([_row("6", 0.0)])
        _before, _before_n = len(_prompts), len(_notices)
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("6")["status"] == "cleared"
        assert len(_prompts) == _before
        assert len(_notices) == _before_n + 1 and "client อื่น" in _notices[-1]
        assert await check_vanished([_row("3", 0.0)], {}) == 0  # forgotten, not re-checked

        # DS unreachable: decide nothing, keep the snapshot for the next round
        _ds = None
        db.hr_seen_snapshot([_row("8", 0.0)])
        assert await check_vanished([_row("3", 0.0)], {}) == 0
        assert db.hr_fix_get("8")["status"] == "cleared"  # cleared is true; delete is not decided
        _ds = [{"id": "9", "title": "x", "additional": {"detail": {"uri": "หนัง 8.torrent"}}}]
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("8")["status"] == "del_asked"

        # auto-fixed + no DS task: one "cleared" push, then only the missing half
        db.hr_fix_add_pending("11", "หนัง 11", 5)
        db.hr_fix_set_status("11", "fixed", "x.torrent")
        db.hr_seen_snapshot([_row("11", 0.0)])
        _before_n = len(_notices)
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert len(_notices) == _before_n + 2
        assert "seed ครบ" not in _notices[-1] and "client อื่น" in _notices[-1]

        # no title to match on: a DS miss proves nothing, so keep the snapshot
        _blank = _row("10", 0.0) | {"title": ""}
        db.hr_seen_snapshot([_blank])
        assert await check_vanished([_row("3", 0.0)], {}) == 0
        assert [s["site_id"] for s in db.hr_seen_vanished({"3"})] == ["10"]

        # a fixed row is only "stalled" when DS has no task for it — a task that is
        # still re-downloading the deleted payload must never be re-prompted
        _ds = [{"id": "d", "title": "x", "additional": {"detail": {"uri": "หนัง 20.torrent"}}}]
        for sid in ("20", "21"):
            db.hr_fix_add_pending(sid, f"หนัง {sid}", int(sid))
            db.hr_fix_set_status(sid, "fixed", "x.torrent")
        globals()["_older_than"] = lambda ts, h: False  # still inside the grace window
        await check_cleared([_row("20", 10.0), _row("21", 10.0)], {})
        assert db.hr_fix_get("20")["status"] == "fixed"
        assert db.hr_fix_get("21")["status"] == "fixed"  # too early to call it stalled
        # ...but a DS task never waits on the grace window for its hash check
        assert _nudged == ["d"]

        globals()["_older_than"] = lambda ts, h: h < _FIX_WEDGED_H  # past grace, not wedged yet
        await check_cleared([_row("20", 10.0), _row("21", 10.0)], {})
        assert db.hr_fix_get("20")["status"] == "fixed"
        assert db.hr_fix_get("21")["status"] == "stalled"
        assert _nudged == ["d", "d"]  # the one DS still has gets a hash check, not a re-prompt

        # ...but a task that is still not seeding days later is wedged in DS, and
        # only a human can clear that — say it once instead of staying silent forever
        globals()["_older_than"] = lambda ts, h: True
        _before_n = len(_notices)
        await check_cleared([_row("20", 10.0)], {})
        assert db.hr_fix_get("20")["status"] == "wedged"
        assert len(_notices) == _before_n + 1 and "ค้างใน Download Station" in _notices[-1]

        # vanished while myhr still read short: DS's own seed clock decides
        db.hr_seen_forget("10")  # the blank-title row above would count in every round
        dsm.configured = lambda: True
        _seeded = lambda sid, h: {  # noqa: E731
            "id": f"s{sid}", "title": "x",
            "additional": {"detail": {"uri": f"หนัง {sid}.torrent", "seedelapsed": int(h * 3600)}},
        }
        _ds = [_seeded("30", 300), _seeded("31", 5), _seeded("32", 300)]
        db.hr_fix_add_pending("30", "หนัง 30", 5)
        db.hr_fix_set_status("30", "fixed", "x.torrent")
        db.hr_seen_snapshot([_row("30", 12.0), _row("31", 12.0), _row("32", 12.0, "hit")])
        _before = len(_prompts)
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("30")["status"] == "del_asked"  # long seeded on DS
        assert "Download Station seed" in _notices[-1]
        assert db.hr_fix_get("31") is None  # still short on DS...
        assert "31" in [s["site_id"] for s in db.hr_seen_vanished({"3"})]  # ...so kept
        assert db.hr_fix_get("32") is None  # hit stays abandoned
        _ds = [_seeded("31", 60)]
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("31")["status"] == "del_asked"
        assert len(_prompts) == _before + 2

        # 2026-12-18 replay: the page went empty with ten files 11h short, six hours
        # after the last sighting, none of them in DS
        for s in db.hr_seen_vanished(set()):
            db.hr_seen_forget(s["site_id"])
        _batch = [_row(str(sid), 11.0) for sid in range(70, 80)]
        db.hr_seen_snapshot(_batch)
        with db._conn() as c:
            c.execute(
                "UPDATE hr_seen SET seen_at=?",
                ((datetime.now(_TZ) - timedelta(hours=6)).isoformat(timespec="seconds"),),
            )
        _before, _before_n = len(_prompts), len(_notices)
        await check_vanished([], {})  # unverified page: decide nothing
        assert len(_notices) == _before_n and len(db.hr_seen_vanished(set())) == 10
        _ds = None
        await check_vanished([], {}, page_empty=True)  # DS down: keep them too
        assert len(_notices) == _before_n and len(db.hr_seen_vanished(set())) == 10
        _ds = []
        await check_vanished([], {}, page_empty=True)
        assert len(_notices) == _before_n + 1 and "10 ไฟล์" in _notices[-1], _notices[-1]
        assert all(f"หนัง {sid}" in _notices[-1] for sid in range(70, 80))
        assert len(_prompts) == _before and db.hr_fix_get("70") is None
        await check_vanished([], {}, page_empty=True)  # said once
        assert len(_notices) == _before_n + 1 and db.hr_seen_vanished(set()) == []

        # orphan: fixed row whose snapshot was already forgotten
        for sid in ("40", "41", "42"):
            db.hr_fix_add_pending(sid, f"หนัง {sid}", 5)
            db.hr_fix_set_status(sid, "fixed", "x.torrent")
        _ds = [_seeded("40", 300), _seeded("41", 10)]  # 42: task long gone
        _before_n = len(_notices)
        assert await check_vanished([_row("3", 0.0)], {}) == 1
        assert db.hr_fix_get("40")["status"] == "del_asked"
        assert db.hr_fix_get("41")["status"] == "fixed"  # not proven yet
        assert db.hr_fix_get("42")["status"] == "fixed"  # silent, no "client อื่น" flood
        assert len(_notices) == _before_n + 1
        assert await check_vanished([_row("3", 0.0)], {}) == 0  # not asked twice

        # ❌ keeps a way back: the edited prompt carries ↩️ fix + 🗑, and ✅ still
        # works on a skipped row (a mis-tap used to be final, 2026-11-22)
        config.TELEGRAM_CHAT_ID = config.TELEGRAM_CHAT_ID or "1"
        _kb: list = []

        async def _fake_edit(mid, text, buttons=None):
            _kb.append(buttons)

        async def _fake_answer(cb_id, text=""):
            pass

        _applied: list[str] = []

        async def _fake_apply(site_id):
            _applied.append(site_id)
            return True, "x.torrent"

        telegram_notify.edit_message = _fake_edit
        telegram_notify.answer_callback = _fake_answer
        globals()["apply_fix"] = _fake_apply
        _cb = lambda data: {"id": "c", "data": data, "message": {  # noqa: E731
            "message_id": 9, "chat": {"id": config.TELEGRAM_CHAT_ID}}}
        db.hr_fix_add_pending("50", "หนัง 50", 9)
        await _handle_callback(_cb("hrfix:n:50"))
        assert db.hr_fix_get("50")["status"] == "skipped"
        _datas = [b["callback_data"] for row in _kb[-1] for b in row]
        assert _datas == ["hrfix:y:50", "hrdel:ask:50"], _datas
        await _handle_callback(_cb("hrfix:n:50"))  # ❌ again on a skipped row = no-op
        assert db.hr_fix_get("50")["status"] == "skipped"
        await _handle_callback(_cb("hrfix:y:50"))
        assert _applied == ["50"] and db.hr_fix_get("50")["status"] == "fixed"

        # the next round must not re-prompt a row the user already decided on via 🗑
        # (del_confirm would lose its target, deleted would re-download a taken hit),
        # but an attempt that went nowhere is still asked again
        config.TELEGRAM_BOT_TOKEN = config.TELEGRAM_BOT_TOKEN or "t"
        _stale = lambda sid: {**_row(sid, 20.0, "warn"), "last_seen_h": 30.0,  # noqa: E731
                              "slack_h": 50.0, "deadline": "x", "badges": ""}
        for sid, st in (("60", "del_confirm"), ("61", "deleted"), ("62", "skipped"), ("63", "expired")):
            db.hr_fix_add_pending(sid, f"หนัง {sid}", 9)
            db.hr_fix_set_status(sid, st, '{"from": "skipped"}' if st == "del_confirm" else "")
        _before = len(_prompts)
        sent = await scan_and_prompt([_stale(s) for s in ("60", "61", "62", "63")], {"hr_autofix_enabled": "1"})
        assert sent == 1 and len(_prompts) == _before + 1 and "หนัง 63" in _prompts[-1], (sent, _prompts[-1:])
        assert [db.hr_fix_get(s)["status"] for s in ("60", "61", "62")] == ["del_confirm", "deleted", "skipped"]

        print(f"hr_fix self-check OK: {len(_prompts)} prompt(s), {len(_notices)} notice(s)")

    asyncio.run(_selfcheck())
