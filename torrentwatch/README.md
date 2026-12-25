# TorrentWatch

**EN** | [ไทย](#ภาษาไทย)

A daily torrent monitor that scrapes [bearbit.org](https://bearbit.org) on a schedule, paginates through all of today's uploads, filters by seed/leech thresholds and keywords, and surfaces them via a mobile-friendly dark-themed web UI. Runs as a Docker container on Synology NAS.

![TorrentWatch screenshot](../screenshots/torrentwatch.png)

---

## Features

- **Multi-source** — add multiple listing URLs (e.g. `viewbrsb.php`, `viewno18sbx.php`); each has its own keyword list and custom display label
- **Multi-page scraping** — paginates `?page=0,1,2,...` until it hits an item from a previous day, so all of today's uploads are captured
- **Sticky/pinned support** — optional toggle to include bearbit pinned entries; sticky state syncs with bearbit each scrape (unpinned entries auto-removed from Today view)
- **Seed/leech threshold** with **AND/OR** mode toggle (configurable; seed ≠ 0 always enforced)
- **Per-source keywords** — keyword-matched torrents bypass the threshold
- **Cover image, file size, file count, upload time** displayed per card; sticky entries show a 📌 badge
- **FREE / UPLOAD multiplier / uploader** — the listing's ฟรี, คูณ and ผู้ปล่อยไฟล์ columns are stored per torrent; cards show `FREE 100%` and `UPLOAD 6X` badges matching the site's own wording
- **Sort by** seed count, leech count, or upload time
- **Filter buttons with live counts** — ทั้งหมด / Keyword / Sticky with per-bucket counts
- **Clickable title** — opens the bearbit detail page through a backend proxy that bypasses bearbit's anti-hotlink Referer check
- **Two download modes**:
  - **Browser** — proxies the `.torrent` to your browser (preserves Thai filename via RFC 5987)
  - **NAS** — saves directly to `/downloads` (Synology watch folder mount)
- **History tab** — browse any past date (read-only, frozen data)
- **H&R tab** — two views: **กำลัง seed** (live) and **ประวัติ**. Live shows per-file seed status pulled from `myhr.php` (โหลดจบเมื่อ / ความคืบหน้า seed / เหลืออีก / ระบบเห็นล่าสุด / สถานะ), with uploader + FREE + multiplier badges borrowed from the listing scrape, a `ดึงข้อมูลเมื่อ` stamp, and four sort modes (deadline slack / remaining seed / last announce / download-done)
- **Run Detail tab** — every scrape / H&R check / cleanup / backup run persisted to SQLite with duration, counts and error, plus the H&R actions still waiting on a Telegram button press
- **Fixed auto-scrape schedule** (Asia/Bangkok): 19:00–01:00 every 30 min · 01:00–06:00 paused · 06:00–19:00 every 60 min
- **Live progress** — header badge shows source/page/count in real-time during scrape; auto-refreshes the list when done
- **LINE notification** — push to LINE when new keyword-matched torrents are found (configure via Settings UI)
- **Telegram notification** — push to Telegram Bot when new keyword-matched torrents are found; built-in Chat ID discovery helper in Settings UI
- **Sticky notification** — push to LINE + Telegram when a new sticky/pinned torrent is first discovered; toggle in Settings UI
- **Hit & Run monitor** — reads bearbit `myhr.php` every 6h (03:10 / 09:10 / 15:10 / 21:10) and pushes LINE + Telegram when a downloaded file is about to miss its 48h seed requirement; see [Hit & Run monitor](#hit--run-monitor)
- **HTTP Basic Auth** — web UI protected via `NGINX_BASIC_AUTH_USER` / `NGINX_BASIC_AUTH_PASS`
- **Weekly cleanup** — deletes records older than 7 days every Sunday at 03:00

## Stack

| Component | Detail |
|---|---|
| Runtime | Python 3.12 · FastAPI · Uvicorn |
| Database | SQLite (WAL mode) — persisted in named volume `torrentwatch_data` |
| Scraper | httpx async session + BeautifulSoup4 · login + Referer handling |
| Scheduler | APScheduler `BackgroundScheduler` |
| Host port | `5059` → container `8000` |
| Reverse proxy | Synology RP `https://…:15059` → `http://localhost:5059` |

## Setup

### 1. bearbit.org Account

You need an active account on bearbit.org. Credentials are stored only in the root `.env` — never committed.

### 2. Environment Variables

Add to the root `.env`:

```env
TORRENTWATCH_SITE_USERNAME=your_bearbit_username
TORRENTWATCH_SITE_PASSWORD=your_bearbit_password

# Comma-separated initial listing URLs (seeds the DB on first start; edit via Settings UI after)
TORRENTWATCH_DEFAULT_URLS=https://bearbit.org/viewbrsb.php

# Host path to Synology watch folder (mounted to /downloads inside container)
NAS_TORRENT_PATH=/var/services/homes/<NAS_USER>/Torrents_Watch

# HTTP Basic Auth — shared with homepage (leave empty to disable auth)
NGINX_BASIC_AUTH_USER=your_username
NGINX_BASIC_AUTH_PASS=your_password

# LINE notification (optional) — get token from LINE Developers Console
TORRENTWATCH_LINE_ACCESS_TOKEN=your_line_channel_access_token
TORRENTWATCH_LINE_USER_ID=your_line_user_id

# Telegram notification (optional) — get token from @BotFather
TORRENTWATCH_TELEGRAM_BOT_TOKEN=your_bot_token
TORRENTWATCH_TELEGRAM_CHAT_ID=your_chat_id   # use "ค้นหา Chat ID" button in Settings UI
```

### 3. NAS Watch Folder

The "→ NAS" download button writes `.torrent` files directly to the root of the mounted watch folder (`/downloads`). The mount is configured in `docker-compose.yml`:

```yaml
volumes:
  - torrentwatch_data:/data
  - ${NAS_TORRENT_PATH}:/downloads
```

The host path `NAS_TORRENT_PATH` must already exist on the NAS before starting the container.

### 4. Deploy

```bash
scripts/deploy.sh   # upload files and restart torrentwatch
```

Register in Synology Container Manager → Project → Create → path `/volume2/docker/torrentwatch`.

### 5. Synology Reverse Proxy

DSM → Control Panel → Login Portal → Advanced → Reverse Proxy → Create:

| Field | Value |
|---|---|
| Source Protocol | HTTPS |
| Source Port | `15059` |
| Destination Protocol | HTTP |
| Destination Hostname | `localhost` |
| Destination Port | `5059` |

Router must forward external port `15059 → NAS`.

> Ports 5060 and 5061 are blocked by browsers (SIP protocol) — use 15059 or higher.

## Settings (Web UI)

| Setting | Default | Description |
|---|---|---|
| Seed min | `10` | Minimum seeds for a torrent to pass |
| Leech min | `10` | Minimum leeches for a torrent to pass |
| Completed min | `20` | Minimum completed/snatches (`0` = disabled in AND mode) |
| Filter mode | `OR` | `AND` = all thresholds must meet · `OR` = any one is enough |
| รวม sticky/pinned | on | Include bearbit pinned entries; syncs removals automatically |
| Auto-download to NAS | off | Auto-save keyword-matched `.torrent` to `/downloads` |
| เก็บประวัติ | `7` days | Retention period; older records deleted on Sunday 03:00 |
| LINE notification | off | Push to LINE when new keyword-matched torrents are found |
| Telegram notification | off | Push to Telegram Bot when new keyword-matched torrents are found |
| H&R Notify | off | Push the Hit & Run risk digest to LINE + Telegram (every 6h, HH:10) |
| H&R เตือนเมื่อเหลือ | `24` h | Alert a file once its remaining leeway (slack) drops below this |
| H&R Auto-fix | off | Ask on Telegram before re-adding a stale H&R file to the watch folder |
| ถือว่าหลุดเมื่อไม่เห็นเกิน | `24` h | Tracker hasn't seen our client for this long = the DS task is gone |
| ถามลบไฟล์หลังพ้น H&R | off | Offer to delete a cleared torrent from Download Station + disk (double confirm) |

**Auto-scrape schedule** is fixed (not configurable):

| Time window | Interval |
|---|---|
| 19:00 – 01:00 | Every 30 minutes |
| 01:00 – 06:00 | Paused |
| 06:00 – 19:00 | Every 60 minutes |

## API Reference

| Method · Path | Purpose |
|---|---|
| `GET /api/torrents?source_id=…&sort=seeds\|leeches\|date&filter=all\|keyword` | Today's torrents for a source |
| `GET /api/history/dates?source_id=…` | Available history dates |
| `GET /api/history?source_id=…&date=YYYY-MM-DD` | Read-only past day |
| `GET /api/detail/{torrent_id}` | **Proxied** detail page (bypasses bearbit anti-hotlink) |
| `GET /api/download/local/{id}` | Stream `.torrent` to browser (RFC 5987 Thai filename) |
| `POST /api/download/nas/{id}` | Save `.torrent` into the NAS watch folder |
| `GET /api/sources` · `POST` · `DELETE` · `PATCH` | Source CRUD |
| `GET /api/keywords?source_id=…` · `POST` · `DELETE` | Per-source keyword CRUD |
| `GET /api/settings` · `PUT` | Read/update settings (rebuilds scrape job on interval/time change) |
| `POST /api/scrape` | Manual scrape trigger |
| `GET /api/runs?limit=&job=` | Job run history + counters + recent H&R actions (Run Detail tab) |
| `GET /api/status` | Scraper + scheduler state, including live `scrape_progress` |
| `POST /api/line/test` | Send a test LINE message to verify configuration |
| `POST /api/telegram/test` | Send a test Telegram message to verify configuration |
| `GET /api/telegram/get-chat-id` | Call `getUpdates` to discover your Telegram chat ID |
| `GET /api/hr` | Live `myhr.php` snapshot — parsed rows + at-risk split + `fetched_at` (scrape time, Bangkok) |
| `GET /api/hr/history?limit=` | Every `hr_fixes` row newest first — what the bot decided per file and why (`note`) |
| `POST /api/hr/notify` | Force-send the H&R digest now (ignores enable flag + dedup) |
| `GET /api/debug/html?source_id=…` | Raw scraped HTML — for selector tuning |
| `GET /api/debug/login-page` | Raw bearbit login page |
| `POST /api/debug/relogin` | Force re-login |
| `GET /api/debug/download-test/{id}` | Probe download URL without saving |
| `DELETE /api/debug/clear-all/{source_id}` | Wipe all torrent data for a source |
| `DELETE /api/debug/clear-today/{source_id}` | Wipe today's data only |

## Anti-hotlink Bypass

Bearbit blocks any request whose `Referer` header isn't a bearbit URL — both for `.torrent` downloads and detail pages. TorrentWatch handles this transparently:

- **Scraper** sends `Referer: https://bearbit.org/...` on every backend request
- **Title click** opens `/api/detail/{id}` — the backend fetches the bearbit detail page with a proper Referer, then serves the HTML through our domain (with `<base href="https://bearbit.org/">` injected so images/CSS still resolve)

## Hit & Run monitor

Bearbit requires every downloaded file to seed **48.0 hours**. The clock per file is
download-done → 24h ผ่อนผัน (`pause`) → เตือน (`warn`) → ผิด (`hit`) once 168h have
passed. **22 pending violations lock downloading** (this account: class 18 + 4 member bonus).

`hr.py` parses `myhr.php` and computes, per file:

```
deadline = finished_at + 168h
slack    = (deadline - now) - remaining_seed_hours
```

`slack` is the leeway left: negative means the deadline can no longer be met even
if the client starts announcing right now. Files in `ok` (still seeding) are never
alerted; `warn`/`pause` are alerted only once slack drops under the configured
threshold — otherwise a dozen rows sit in `warn` for five days and the push becomes
noise. Repeat pushes are suppressed by hashing the actionable set into
`hr_last_digest` (meta table), so a message only arrives when the set changes.

The message includes `ระบบเห็นล่าสุด` (last announce) per file — the direct read on
whether the BitTorrent client is announcing at all.

`myhr.php` carries no uploader/free/multiplier columns, so `db.attach_badges()`
joins each row to the listing scrape on `site_id` and appends a
`👤 uploader · 🆓 FREE 100% · ⚡ UPLOAD 6X` line to the digest, the auto-fix prompt
and the H&R tab. Files never seen by a scrape simply have no badge line.

> ⚠️ `myhr.php` is served as **windows-874** while httpx reports `encoding=utf-8`,
> so `resp.text` is mojibake. `scraper.fetch_hr_html()` decodes `resp.content` with
> **`cp874`** (Python has no `windows-874` codec name).

Self-check: `python hr.py` parses a synthetic cp874 page covering all four badge
states and asserts the risk split.


### Daily report (Telegram)

`hr_report_enabled` + `hr_report_time` (`HH:MM`, settings UI) push a **full status
report** of every myhr.php row to Telegram once a day — worst state first, 25 rows max
(Telegram caps a message at 4096 chars). It is the inverse of the risk digest above:
that one stays silent when nothing is wrong, this one always says something, so a day
with no message reads as a broken reader rather than as good news.

The report job is **read-only** — no `check_cleared` / `check_vanished` /
`scan_and_prompt`. Those fire permanent-delete prompts and re-snapshot `hr_seen`, and
the user picks this hour expecting a report, not a delete question; `hr_check`
(every 6h at HH:10) stays the only H&R job with side effects. It is also independent of
`hr_notify_enabled` — that flag gates the risk alert only, so turning the report on
alone is enough.

`reload_hr_report_job()` runs from `PUT /api/settings` (next to `reload_scrape_job()`)
and from `start()`; toggling off removes the job outright. A malformed time falls back
to 09:00 rather than raising — a `CronTrigger` blowing up inside the settings PUT
would 500 the save and leave no job at all.

### Auto-fix (Telegram confirm)

When `hr_autofix_enabled` is on, every H&R round looks for **stale warned files**:
state `warn`, still savable (`remaining_h > 0`), and the tracker has not seen our
client for more than `hr_fix_stale_hours` — which means the Download Station task is
gone, so the seed clock will never advance on its own.

Those files are **not** re-added automatically. The bot sends a Telegram message with
`✅ fix เลย` / `❌ ข้าม` buttons (max 3 per round). On confirm it re-checks the row live,
downloads the `.torrent` through the ad-gate, and writes it into `/downloads` — which is
the DSM watch folder, so Download Station picks it up and resumes seeding.

`❌ ข้าม` is not final: the edited message keeps `↩️ เปลี่ยนใจ fix เลย` (fix still works
on a skipped row) and `🗑 ดูไฟล์ก่อนลบ`, which enters the two-step delete flow below.
With no DS task left, it reads `info.name` from a fresh `.torrent` and looks only at
`<DS default_destination>/<name>`. If the file is there, it offers a file-only delete
and warns that H&R is not cleared yet. If not, it says so and the row stays `skipped`.

Rows showing `กำลังนับอยู่` are announcing right now and are never candidates
(`seeding_now`, parsed as its own field so it can't be confused with an unparseable cell).

Once a fixed file reaches `seeded_h >= target_h`, the next round pushes a
**พ้น Hit & Run** notice to LINE **and** Telegram.

### Rows that vanish from myhr.php

bearbit drops a row from the page as soon as its 48h is served, and the page is only
read twice a day — so the `48.0/48.0` sighting that `check_cleared()` waits for is
almost never sampled. Every round therefore snapshots each listed row into `hr_seen`
(seeded/target/remaining/state), and `check_vanished()` judges disappearances against
the last snapshot:

* still owed, minus the hours elapsed since that sighting, **≤ 2h** and not `hit` → treated as cleared
* further behind, no DS task to vouch for it, not `hit` → one Telegram message per round
  listing the files as **ไม่อยู่ในรายการ H&R แล้ว**. Since the site rules of 2026-12-18
  this is a normal way out: a file with 10+ other seeders, or one uploaded back 1x, is
  waived before its hours are served. It is not recorded as `cleared` and never offered
  for deletion, so a row that comes back can still get an auto-fix prompt
* `hit` → logged and dropped

The file keeps seeding after the last sighting, so `was_cleared()` credits the elapsed
time against what it still owed — a flat tolerance cannot, and silently wrote off
everything between 2h and a full 12h round short. The 2h that remains is parse skew.
A missing or unreadable `seen_at` credits nothing and falls back to that flat 2h, and
the credit is capped at one round (13h): a failed fetch returns before the re-snapshot,
so an older `seen_at` means the reader was broken, not that the file kept seeding —
uncapped it would clear every vanished row, `state` included, since a row that went
`hit` during the outage still reads `warn` in the stale snapshot.
`parse_hr` returns `[]` both for a page with nothing left to seed and for one it could
not read. `hr.is_empty_page()` tells them apart: the heading above the table and the
section below it must both be there, with no torrent link on the page. A verified empty
page clears its snapshots like any other round; anything else changes nothing and the run
is logged as failed. (Until 2026-12-25 both were ignored, so files that all cleared
together were only announced once the next download put a row back on the page.)

This path covers **all** listed files, not just auto-fixed ones: a file that seeds to
completion on its own gets a `cleared` row in `hr_fixes` (`hr_fix_add_cleared`) so it
can reach the delete prompt below. The LINE/Telegram **พ้น Hit & Run** notice is only
sent for files the user actually auto-fixed — the rest would be a dozen pushes a day.

The snapshot is only forgotten once the file has been dealt with. If Telegram refuses
the delete prompt the row stays in `hr_seen` at status `cleared`, which the next round
retries — dropping it there would silently recreate the bug this whole path fixes.

Before asking, the round checks Download Station for the file — torrents grabbed on a
phone or another client are seeded outside this NAS, so there is no task and no payload
of ours to remove. Three outcomes, and only the first is a prompt:

| Download Station | Result |
| --- | --- |
| task found | delete prompt as usual |
| task absent | `cleared` + a Telegram notice "delete it on that client", no prompt |
| unreachable | nothing decided, snapshot kept, retried next round |

Every branch writes a `note`, including the two that decide nothing — the history view
below reads it, and `hr_fix_set_status()` blanks the previous note when not given one.

### History view (ประวัติ tab)

`GET /api/hr/history` returns `hr_fixes` newest first, split in the UI into **รอพี่กดใน
Telegram** (`pending`, `del_asked`, `del_confirm`) and **จบแล้ว**. Each row shows the
status label plus its note, which is what separates "waiting for a delete confirm" from
"informational only — the file lives on a phone". The 7-day cleanup only touches
`torrents` and `runs`, so this history is not pruned.

A snapshot with no title is treated like the unreachable case: with nothing to match on,
a miss proves nothing, so the row is kept rather than written off.

Matching a row to its DS task always goes through every name the torrent is known by —
`db.hr_title_variants()` (the caller's titles plus the newest `torrents` row for that
`site_id`), fed as a list to `dsm.find_task()`. myhr.php shows whatever the uploader
currently calls the row and they do rename them, while Download Station still holds the
name from download time in both the task title and the `uri` we wrote. Matching on the
current name alone reported "no task in Download Station — downloaded on another client"
for a task that was seeding right there. `check_vanished`, `check_cleared` and
`hr_delete._resolve` must all use the same list: a row that matches in one but not the
other dead-ends at `del_failed`, which is terminal.

The unreachable case must not fall through to a prompt: it would resolve to
`del_failed`, which is terminal, and a file that really is in DS would never be offered
again. Note this guard is **delete-only** — `hr.fix_candidates()` treats the same
"no client seen" signal as its auto-fix trigger, and must keep doing so.

A `fixed` row that Download Station never picked up (no DS task 24h after the confirm)
flips to `stalled`, so the next round asks again instead of letting the file drift
silently into a violation. "No DS task" is checked against `list_tasks()`, never against
the clock alone: a payload that was deleted has to be re-downloaded in full before it can
seed, which easily outlasts 24h, and re-prompting would drop the same `.torrent` in again.

When the DS task *is* there but still not seeding, every round nudges it instead —
`dsm.nudge_task()` pauses and resumes the task, which forces a hash check. Download
Station's live progress counter can die (it did NAS-wide after the 2026-08-19 OOM
outage): bytes keep landing on disk while `size_downloaded` stays frozen at 0 and a task
that is really complete never flips to seeding. The counter is only recomputed on a hash
check, so the nudge is the only thing that unsticks it — a 2.1GB task went from
"4 MB, downloading" to "seeding" in one pause/resume. The nudge is deliberately *not*
gated on the 24h grace window: a hash check is cheap next to missing an H&R deadline.

Some tasks cannot be unstuck: a torrent whose *internal* folder or file name exceeds 255
bytes (Thai costs 3 bytes per character) can never be written on ext4/btrfs —
`/volume1/@download/transmissiond.log` shows `ERR open-files.cc:183 Couldn't open ...`
and the task sits in `hash_checking` forever with no payload directory. After
`_FIX_WEDGED_H` (120h) of a task that exists but never seeds, the row flips to `wedged`
and Telegram says so once; only a human can delete that task.

State lives in the `hr_fixes` table
(`pending|fixed|stalled|wedged|skipped|expired|cleared|failed|del_asked|del_confirm|deleted|del_task_only|del_skipped|del_failed`);
unanswered prompts expire after 12h so a stale button can never trigger a download.
Button presses arrive over a `getUpdates` long-poll started in the app lifespan —
callbacks from any chat other than `TORRENTWATCH_TELEGRAM_CHAT_ID` are rejected.

⚠️ The scan and the cleared-check run **before** the `hr_last_digest` early-return in
`check_hr()`: the at-risk set is unchanged for days at a time, so anything behind the
dedup would never run in production.

### Post-H&R cleanup (two confirmations)

With `hr_delete_enabled` on, a torrent that just cleared H&R gets one more Telegram
question: delete it? Removal is permanent — `SYNO.FileStation.Delete` does **not** route
through `#recycle` — so the flow is two hops:

    cleared → del_asked → del_confirm → deleted
                                      ↘ del_task_only  (task gone, file kept)

The first button deletes nothing. It logs in to DSM, finds the Download Station task
(matching `uri` against the filename auto-fix wrote, falling back to the torrent title),
resolves the payload with `SYNO.FileStation.List getinfo`, and shows the **real path**
and size back. Only the second button deletes, task first and then the files.

The second step offers **ลบเฉพาะ task (เก็บไฟล์)** next to the full delete. DS `delete`
runs with `force_complete=false` and never touches the payload, so dropping the task
alone stops the seeding and leaves the file where it is — the answer for a file worth
keeping locally.

If the path does not resolve, the file half is abandoned but the task half is not: the
confirm still goes out, with task-only as the **only** button. A multi-file torrent with
no wrapper folder writes straight into `destination`, and deleting `destination` would
take unrelated files with it, so the path is never guessed — but the leftover task is
still safe to remove. That covers a `getinfo` that *raises* too, not only one that comes
back empty — a DSM timeout mid-resolve is the same "task in hand, file unknown" state,
and dead-ending it at `del_failed` would bury the row for good, since every later pass
treats that status as handled. `del_failed` is only for a task that is gone, a login
failure, or a delete that DSM rejected.

DS reports a failed task delete *inside* `data` (`[{"error": 544, "id": ...}]`) with
`success: true` at the top level, so `delete_task` reads the per-id rows itself.
Without that, task-only removal would report "ลบ task แล้ว" and write a terminal
`del_task_only` for a task still sitting in Download Station. A missing id is what
produces 544 in practice, and by then the task being gone is what both callers wanted
anyway — but 544 also reads as a generic removal failure, so `delete_task` re-lists and
only raises if the id is still there. That keeps the full delete reaching `delete_path`
when the task was removed from the DS UI while the confirm button sat unread.

Every terminal press rewrites the message it came from (which also drops its buttons)
**and** pushes a fresh message. `editMessageText` makes no sound on a phone, so an edit
alone read as "nothing happened"; and leaving stage 1 unedited left a live
"ขอดูก่อนลบ" prompt sitting above an already-deleted file.

The second button re-stats the path before touching anything and refuses if the real
path or size moved since the confirmation was shown — a button can sit unread in
Telegram for weeks, and nothing expires `del_confirm`. A FileStation "no such file"
(408) on the payload counts as success: Download Station may already have taken it
out with the task.

DSM credentials come from `TORRENTWATCH_DSM_*`; login happens per operation and is
never retried in a loop, because repeated DSM login failures get the container IP
auto-blocked. Every httpx failure inside `dsm.py` is re-raised as `DsmError`, so a
timeout mid-delete surfaces as `del_failed` instead of being swallowed by the
callback poller.

## Run Detail tab

Every job execution writes one row to the `runs` table: job, start time, duration,
ok/failed, a JSON summary and the error if it failed. The scheduler's own
`last_scrape` / `scrape_status` are module globals that a redeploy wipes, which is
exactly why this lives in SQLite instead.

What each job records:

| Job | Summary fields |
|---|---|
| `scrape` | `sources`, `found`, `new`, `source_errors`, `rows_today`, `free_today`, `trigger` |
| `hr` | `total`, `risky`, `hits`, `seeding`, `sent`, `trigger` |
| `cleanup` | `days`, `deleted`, `runs_deleted` |
| `backup` | `file`, `retention_days` |

An H&R check is only logged when it actually runs — with `hr_notify_enabled` off the
cron returns early and writes nothing, so the disabled state doesn't bury real runs.

The tab also lists recent `hr_fixes` rows, with the ones still owed a Telegram button
press (`pending`, `del_asked`, `del_confirm`) pulled into their own block at the top.
That is the only place outside Telegram scrollback where a forgotten prompt is visible.

Retention rides the existing `retention_days` setting (floor of 14 days), trimmed by
the same 03:00 cleanup job — no second cron for one `DELETE`.

## Session handling

Each scrape cycle starts with `scraper.relogin()`. APScheduler runs its jobs in a
separate event loop from the app, so the pooled connections of the long-lived
`httpx.AsyncClient` are dead there — the failure surfaces as
`RuntimeError: unable to perform operation on <TCPTransport closed=True ...>` and used
to abort the whole round (`relogin failed — scrape aborted`, 0s, nothing scraped).

`relogin()` now throws the client away on a first failure, builds a fresh one and tries
once more — whether the first attempt hits a corpse depends on whether a keepalive
connection from the app loop is still pooled when the job starts, which is why the
failures were intermittent. The reason for a failure is kept in
`scraper.last_login_error()` and printed into the run row, so the Run Detail tab says
*why* instead of only *that* it failed.

## Scraper Selectors

If bearbit changes its HTML layout, update the `SELECTOR_*` and `COL_*` constants at the top of `scraper.py` — no other code changes needed. The `/api/debug/html` endpoint dumps the raw HTML for inspection.

---

## ภาษาไทย

[EN](#torrentwatch)

TorrentWatch เป็น app สำหรับ monitor torrent ใหม่จาก bearbit.org อัตโนมัติ ไล่ scrape ทีละหน้าจน list ของวันนี้หมด filter ตาม seed/leech และ keyword แล้วแสดงผ่าน web UI บนมือถือ — รันเป็น Docker container บน Synology NAS

![TorrentWatch screenshot](../screenshots/torrentwatch.png)

---

## คุณสมบัติ

- รองรับหลาย source URL (`viewbrsb.php`, `viewno18sbx.php`, ฯลฯ) แต่ละ source มี keyword list และชื่อที่กำหนดเองได้
- **Multi-page scraping** — ไล่ `?page=0,1,2,...` จนกว่าจะเจอ torrent ที่ไม่ใช่วันนี้แล้วหยุด
- **Sticky/pinned** — เปิด toggle เพื่อรวมรายการ pinned ของ bearbit; sync อัตโนมัติ (ถ้า bearbit เอาออก ก็หายจาก Today view ด้วย)
- เงื่อนไข seed/leech แบบ **AND** (ทั้งคู่) หรือ **OR** (อย่างใดอย่างหนึ่ง)
- Keyword ต่อ source — ถ้า title match จะข้าม threshold ได้
- การ์ดแสดง: รูปปก, ขนาด, จำนวนไฟล์, เวลา upload, badge 📌 สำหรับ sticky
- ปุ่ม filter แสดงจำนวน torrent แต่ละ bucket (ทั้งหมด / Keyword / Sticky)
- เรียงตาม seed / leech / เวลา upload
- กดชื่อ → เปิดหน้า detail ผ่าน backend proxy (bypass anti-hotlink ของ bearbit)
- ดาวน์โหลด: **Browser** (proxy ผ่าน backend, ชื่อไทยใช้ RFC 5987) หรือ **NAS** (เขียนตรงเข้า `/downloads`)
- History tab — ดูย้อนหลังได้
- Auto scrape ตารางเวลาคงที่: 19:00–01:00 ทุก 30 นาที · 01:00–06:00 หยุด · 06:00–19:00 ทุก 1 ชม.
- Header badge แสดง progress live: source / page / จำนวน items ระหว่าง scrape
- HTTP Basic Auth — ป้องกัน UI ด้วย `NGINX_BASIC_AUTH_USER` / `NGINX_BASIC_AUTH_PASS`
- **LINE notification** — push แจ้งเตือนเมื่อพบ keyword match ใหม่ (ตั้งค่าผ่าน Settings UI)
- **Telegram notification** — push แจ้งเตือนเมื่อพบ keyword match ใหม่ มี helper ค้นหา Chat ID ใน Settings UI
- ลบข้อมูลเก่าอัตโนมัติทุก Sunday 03:00 (เกิน 7 วัน)

## การตั้งค่า

### 1. Account bearbit.org

ต้องมี account บน bearbit.org credential เก็บใน `.env` ที่ root — ไม่ commit

### 2. Environment Variables

เพิ่มใน `.env`:

```env
TORRENTWATCH_SITE_USERNAME=your_bearbit_username
TORRENTWATCH_SITE_PASSWORD=your_bearbit_password
TORRENTWATCH_DEFAULT_URLS=https://bearbit.org/viewbrsb.php
NAS_TORRENT_PATH=/var/services/homes/<NAS_USER>/Torrents_Watch

# HTTP Basic Auth — ใช้ร่วมกับ homepage (ว่างเปล่า = ไม่มี auth)
NGINX_BASIC_AUTH_USER=your_username
NGINX_BASIC_AUTH_PASS=your_password

# LINE notification (optional)
TORRENTWATCH_LINE_ACCESS_TOKEN=your_line_channel_access_token
TORRENTWATCH_LINE_USER_ID=your_line_user_id

# Telegram notification (optional)
TORRENTWATCH_TELEGRAM_BOT_TOKEN=your_bot_token
TORRENTWATCH_TELEGRAM_CHAT_ID=your_chat_id   # หาได้จากปุ่ม "ค้นหา Chat ID" ใน Settings
```

### 3. Deploy

```bash
scripts/deploy.sh   # อัปโหลดไฟล์และ restart torrentwatch
```

Register ใน Synology Container Manager → Project → Create → path `/volume2/docker/torrentwatch`

### 4. เข้าใช้งาน

- LAN: `http://192.168.x.x:5059`
- External: `https://<NAS_HOST>:15059` (ผ่าน Synology Reverse Proxy)
