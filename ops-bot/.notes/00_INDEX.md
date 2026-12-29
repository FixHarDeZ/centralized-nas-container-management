# ops-bot Stack Index

## Purpose
AI-powered incident response bot: receives Uptime Kuma alerts, auto-diagnoses via SSH, analyzes with LLM (mimo-v2.5-pro), notifies Telegram with fix suggestions.

## Architecture
Two containers: `ops-bot-nginx` (nginx:alpine) publishes host port 5070→80 and
reverse-proxies to `ops-bot`, which only `expose`s 8000 and is never published.
Basic auth (`nginx/.htpasswd`, apr1, from vault `stacks.ops_bot.dashboard.*`) on
every path **except** `location = /webhook/uptime-kuma` — Uptime Kuma's webhook
notification cannot send basic auth, so that path is guarded by
`KUMA_WEBHOOK_SECRET` (`?secret=`, constant-time compare) instead. Keep that
vault key non-empty: `_verify_secret()` allows everyone when it is blank.

The FastAPI app itself has:
- Webhook endpoint for Uptime Kuma alerts
- SSH client (Paramiko) for NAS diagnostics
- LLM client (OpenAI SDK → mimo-v2.5-pro) driving an **agentic diagnosis loop** (native mimo function-calling) — replaced the old fixed `DIAGNOSTIC_STEPS` path (`app/diagnostics.py` removed 2026-07-24)
- Telegram Bot for notifications + live findings narration + InlineKeyboard fix confirmation
- SQLite for incident/diagnostic/analysis/action history
- Web dashboard for viewing past incidents (structured report render)

## Tech Stack
Python 3.12, FastAPI, Paramiko, OpenAI SDK, python-telegram-bot, aiosqlite, Jinja2, uvicorn

## Key Interfaces
- `get_config() -> Settings` (pydantic-settings, env from .env)
- `init_db() -> None`, `get_db() -> aiosqlite.Connection`
- `SSHClient.execute_command(command) -> SSHResult` (with command whitelist)
- `LLMClient.diagnose_agentic(service_name, execute, narrate) -> AgenticReport` — agent tool-use loop (mimo native function-calling), `MAX_ITERS = 10` cap, replaces old `analyze_diagnostic`/`LLMAnalysis`
  - Tools: `run_diagnostic(cmd)` (via `execute` → `ssh.execute_command`, whitelist enforced, read-only), `note_finding(text)` (→ `narrate` callback, live Telegram narration), `submit_report(...)` (final structured report, called once)
  - `AgenticReport` / `FixOption` dataclasses: `summary`, `severity`, `evidence`, `machine_status`, `fix_options` — stored as `analyses.report_json` (JSON), back-compat `root_cause`/`suggested_fix`/`fix_commands` columns still populated
  - If cap reached without `submit_report`: returns truncated/partial report instead of hanging
- `is_watchtower_update(container_name) -> bool`
- `handle_incident(service_name, container_name, status, alert_message) -> int`
- `execute_fix(incident_id, action_type) -> tuple[bool, str]`
- `POST /webhook/uptime-kuma` — Uptime Kuma webhook endpoint
- `start_telegram_polling()` / `stop_telegram_polling()` — Telegram command polling lifecycle
- `GET /dashboard` — searchable incident history, severity filters, 25/page, historical summary cards
- `GET /dashboard/incident/{id}` — incident detail with diagnostics, analysis, actions

## Implementation Status
- [x] Task 1: Project Scaffolding + Config + DB (commit: a480f4d)
- [x] Task 2: SSH Client (commit: bd20402)
- [x] Task 3: LLM Client (commit: 6a0d477)
- [x] Task 4: Diagnostics Engine (commit: f46aebd)
- [x] Task 5: Watchtower Grace Period (commit: e6d3cd4)
- [x] Task 6: Telegram Bot (commit: 3e8f73e)
- [x] Task 7: Orchestrator (commit: 517c4cf)
- [x] Task 8: Webhook + Commands (commit: 327dad8)
- [x] Task 9: Dashboard (commit: 38b7b20)
- [x] Task 10: README + Deploy Prep (2026-07-24)
- [x] Agentic diagnosis: replaced fixed `DIAGNOSTIC_STEPS` with tool-use loop; `app/diagnostics.py` deleted (2026-07-24, commit: ef5da19)

## Deployment Fixes (2026-07-24)
- SSH key mount: `HOST_SSH_KEY_PATH` env var for volume mount, pydantic uses default `/app/data/ssh/id_ed25519`
- Uptime Kuma webhook: Optional models for null fields (test + Docker Container monitor)
- LLM: strip markdown code block wrapping before JSON parse
- Telegram: retry without Markdown on 400, no crash
- Container mapping: expanded `SERVICE_CONTAINER_MAP` for all services

## NAS Prerequisite (installed 2026-07-24)
- `/etc/sudoers.d/ops-bot-docker` (mode 440): `fixhardez ALL=(root) NOPASSWD: /usr/local/bin/docker`
- Reason: non-login SSH PATH lacks `/usr/local/bin`; `docker.sock` is root:root
- ssh_client rewrites `docker ...` → `sudo -n /usr/local/bin/docker ...` after whitelist check

## Verified Working (2026-07-24)
- End-to-end: Kuma webhook → SSH diagnostics (real docker output) → LLM analysis → dashboard (incident #13)
- `MIMO_BASE_URL` fixed to `/v1` in vault
- Timezone: DB เก็บ **UTC ทุกแถว** (ตารางจริงใช้ `CURRENT_TIMESTAMP`; schema แบบ `localtime` เดิมไม่เคยมีผลเพราะ `IF NOT EXISTS`) — แสดงผลผ่าน Jinja filter `bangkok` ใน `app/dashboard.py`

## External Access (2026-07-26)
DSM Control Panel → Login Portal → Advanced → Reverse Proxy: `<NAS_DOMAIN>:15070`
(HTTPS) → `localhost:5070` (HTTP). DSM firewall is off, so WAN reach needs only
the router forward for TCP 15070. Gotchas: DSM prepends
`if ( $host !~ "(^<hostname>$)" ) { return 404; }` to each generated block, so a
hostname typo 404s every path and `curl https://localhost:15070/...` proves
nothing — test with `--resolve <NAS_DOMAIN>:15070:127.0.0.1`. LAN has no hairpin
NAT, so from inside the house the domain always gives `Connection refused`.
Status: **live and verified from WAN** (2026-07-26) — the entry originally had
two defects, a `sysnology` hostname typo and frontend port 15071 instead of
15070; both fixed in the GUI by the user. Cert is shared with the 15066
(friendly-reminder) entry. A tile now exists in `homepage/config/services.yaml`
(no `ping` key — basic auth returns 401, which homepage would render as down).
Inventory of live RP entries:
`sudo grep -E 'listen |proxy_pass' /etc/nginx/sites-enabled/server.ReverseProxy.conf`
(never hand-edit — DSM regenerates it).

## Known Gotchas
- nginx `location = /webhook/uptime-kuma` is an **exact** match. Kuma's stored `webhookURL` (in `kuma.db`, `notification.config` JSON) has no trailing slash, so it hits. A trailing slash or any path drift falls through to `location /`, gets basic auth, and 401s **silently** — Kuma just logs a failed notification and incidents stop arriving. Relax to a prefix match if that URL ever changes.
- `KUMA_WEBHOOK_SECRET` rides in a query param, so it lands in DSM's reverse-proxy access log in cleartext. Rotate it (`sops set` on `stacks.ops_bot.kuma_webhook_secret`, `make secrets`, redeploy) **and** update Kuma's notification config in the same pass, or the webhook 401s. Kuma has no API for this: stop the container, `sqlite3 ... UPDATE notification SET config = replace(...)`, start it.
- SSH exec has hard timeout (poll `exit_status_ready`, default 30s) — a wedged container's `docker inspect` can hang forever daemon-side; without the timeout it froze the whole event loop (recv_exit_status used to run on loop thread)
- Diagnostics templates use `str.replace("{container}", ...)`, NOT `.format()` — `.format()` collapsed docker Go templates `{{.Names}}` → `{.Names}`
- `Settings` needs `extra: "ignore"` — pydantic-settings forbids unknown keys in `.env` (`HOST_SSH_KEY_PATH`) otherwise
- Dashboard incident detail template uses named row access (`incident['service_name']`) — `SELECT *` positional indexing was off-by-one (kuma_event_id at index 1)
- tests/conftest.py isolates tests from rendered `.env` + closes global aiosqlite connection (non-daemon thread otherwise hangs pytest exit)

## Secrets
Via `secrets.manifest.yaml`:
- `MIMO_API_KEY`, `MIMO_BASE_URL`
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
- `SSH_HOST`, `SSH_USER`, `SSH_PORT` (default 22, NAS uses 2222)
- `KUMA_WEBHOOK_SECRET`
- `DASHBOARD_BASIC_AUTH_USER`, `DASHBOARD_BASIC_AUTH_PASSWORD`
- `GITHUB_TOKEN` (fine-grained PAT, `contents:write` + `pull_requests:write`, this repo only)
- `GITHUB_REPO` (e.g., `FixHarDeZ/centralized-nas-container-management`)

## Fix-as-PR Interfaces
- `create_fix_pr(incident_id, title, file_changes) -> (ok: bool, url_or_err: str)` — GitHub REST API client, creates branch from main, commits file changes, opens PR, returns PR URL or error message
- `FixOption` dataclass: now includes `file_changes` field — a **list** of `{path, find, replace}` dicts (repo-relative path, exact string to find, replacement) for config/source fixes; empty for advisory/runtime-only options
- `build_report_keyboard(report, incident_id)` — builds Telegram InlineKeyboard with:
  - `🔍 Logs` button → `/logs` command (callback: `logs:{incident_id}`)
  - `🔧 เปิด PR` buttons for each FixOption with `file_changes` → (callback: `pr:{incident_id}:{fix_idx}`)
- Callback routing in `app/commands.py`:
  - `logs:{id}` → `/logs` handler
  - `pr:{id}:{idx}` → calls `create_fix_pr(incident_id, title, file_changes)` and sends result URL to Telegram
- DB schema: `actions` table tracks `action_type='open_pr'` with `result_output` = PR URL or error

## Current work — 2026-09-26
Implementation commit `1950b77` (`enhance ops-bot`) fast-forward merged into `main` and pushed to `origin/main` on 2026-09-26. NOT deployed; user will deploy:
- Responsive charcoal/teal shared UI (`base.html`, local `static/dashboard.css`/`.js`), overview/history/detail/settings. Literal service/container search, latest-analysis severity filter, 25/page; historical summary totals are NOT live outage counts. Recovery remains Telegram-only.
- `app/model_settings.py`: SQLite `settings(key,value)` stores `mimo_model` override; fallback/reset to env default. Schema initialization adds table to existing installations. `model_settings()` returns model/default/source; `save_model(str | None)` validates and saves/resets.
- `GET /dashboard/settings`, JSON `POST /dashboard/settings` (same-host Origin + Content-Type application/json + X-Ops-Settings:1), `GET /dashboard/api/models` (explicit provider discovery, 10s timeout, sanitized errors). Existing nginx basic auth covers these routes; app port remains internal. No CORS allowlist.
- Each `diagnose_agentic` snapshots model from DB once; report.model_used persists in report_json. Entire agent/tool loop bounded by 600s asyncio.wait_for; cap stays 10; SDK retries off, reasoning_effort=low, no max_tokens. Timeout preserves already-received tokens/findings.
- Old reports retain fallback rendering; absent model shown as unknown; invalid JSON handled; missing incident returns 404.
- Verified 60 tests, independent review and browser save/reload/reset/error flow plus desktop 1440px/mobile 390px checks. No live provider analysis or NAS deployment tested. Provider/account must support selected ID + function calling + low reasoning; saving only validates syntax.
- Follow-ups prioritized in README: persistent recovery/lifecycle, durable job state/restart recovery, re-analysis/version comparison, recurring incident grouping.
 See daily_log.md for findings.

## Readability update — 2026-09-28
Local CSS/template follow-up: main body and controls 16px, secondary text minimum 14px (including mobile), stronger muted-text contrast, larger touch targets, wrapping fixes. Heading scale unchanged. CSS URL version 20260928. Desktop 1440px/mobile 390px checked across overview/settings/detail; no mobile horizontal overflow. Released as `fbb8032` on main and pushed to origin. Deployed to NAS on 2026-09-28 using selective committed-stack tar+SSH upload then deploy.sh --restart-only -s ops-bot. Both containers running; authenticated dashboard/settings/CSS 200, unauthenticated dashboard 401; served CSS SHA-256 matches local and dashboard references v=20260928. 60 tests passed. Rollback files: NAS `/tmp/ops-bot-before-1790570015.tgz`.

## Deploy window — 2026-09-30
`scripts/deploy.sh` → `ops-bot/maintenance/until` (epoch, 45m ระหว่าง restart → 5m tail). `app/maintenance.py` hold DOWN / เงียบ UP ที่ hold / หมดหน้าต่างยังล่ม = diagnose. Config `MAINTENANCE_FILE` (default `/app/maintenance/until`). Held อยู่ใน memory. Commit `853e081` pushed + deployed 30/09 verified in-container. Marker บรรทัด 2 = stacks; watcher แจ้ง Telegram 🚀 ตอนเปิด / ✅ ตอนปิด (สรุป alert ที่พักไว้) ผ่าน `transition()`. Deployed + ยืนยันใน Telegram จริงแล้ว 30/09 ไม่มีงานค้าง.

## Mesh Node auto-heal — 2026-10-05
`app/mesh_heal.py` + `app/router_client.py`. Kuma DOWN ของ `Mesh Node` ≥5 นาที → probe TCP node:80 จาก container (ARP/bridge หลอก: ตอนพังยังเห็นครบ) → Telegram 🔧 ก่อน → SSH router `service restart_net_and_phy` (= ปุ่ม Apply หน้า DHCP, อ่านจาก `/www/Advanced_DHCP_Content.asp`) ไม่มีปุ่ม confirm. รอ Kuma UP 5 นาที → ✅ / ไม่มา = retry 1 → 🆘 pause จนกว่า UP. cooldown 30 นาที, 3 ครั้ง/24 ชม. rolling, `maintenance.quiet()` hold DOWN อื่น 3 นาที. State `/app/data/mesh_heal.json`. Incident `Mesh Node` status `healed`/`gave_up` + action `router_restart`. Mesh Node + group ที่มีแค่ Mesh Node ข้าม LLM/deploy hold/debounce (branch อยู่บนสุดใน webhook). Config `ROUTER_SSH_*` + `MESH_*` (vault `stacks.ops_bot.router.{host,user}`, `stacks.ops_bot.mesh_node.host`; literal port, fingerprints, `HOST_ROUTER_KEY_PATH`). ปิดเองถ้าไม่มี `MESH_NODE_HOST`/`ROUTER_SSH_HOST`.
- Router: ZenWiFi XT8 V2 fw 3.0.0.4.388, SSH LAN-only key-only user `fixhardez` port 22. **Pin ต้องครบทุก key type** (ed25519/ecdsa/rsa) — Paramiko เลือก ed25519, OpenSSH เลือก ecdsa.
- ต้นเหตุ: สาย backhaul ที่ router `eth2` flap → node ค้างครึ่งทาง. หลักฐาน NAS `~/router-evidence-2026-10-05/`. ประวัติ Kuma: 129 outage, 23 ครั้ง >5 นาที.
- Spec `docs/superpowers/specs/2026-10-05-ops-bot-mesh-heal-design.md`. Commits `90b8752`, `8bb53c6`, `2b28186` (pushed 05/10). Deployed 05/10, verified in-container: router connect+auth ok, probe ok (ฝั่ง healthy), webhook DOWN→UP smoke test ok. Paused + node ตอบ = resume เอง (กัน UP หาย).
- Kuma: ผูก notification `ops-bot` (id 3) ↔ monitor Mesh Node (id 3) แล้ว 05/10 16:11 ผ่าน sqlite (stop Kuma 11 วิ, backup `/volume2/docker/uptime-kuma/kuma.db.bak-20261005-meshheal`).
- Gap: uvicorn access log พิมพ์ `?secret=` ของ Kuma webhook ใน `docker logs` (มีมาก่อน ยังไม่แก้).
- **ค้าง**: ยืนยัน probe ฝั่งพังกับ outage จริงรอบหน้า; เปลี่ยนสาย/พอร์ต backhaul (user).

## Manual mesh heal + เวลาไทย — 2026-12-29
- Dashboard panel Mesh Node (โชว์เมื่อ `mesh_heal.enabled()`): ปุ่มกด 2 จังหวะ → `POST /dashboard/api/mesh/heal` (202/409/403), `GET /dashboard/api/mesh` = สถานะ. `mesh_heal.manual_heal()` ข้าม pause/cap/cooldown/threshold, ไม่กินโควตา `fixes`, action `router_restart_manual`; node ตอบอยู่ = ไม่สั่ง; กดตอน paused แล้วไม่กลับ = paused ต่อ ไม่ auto-retry. `_lock` คุม tick/on_up/manual.
- เวลาในเว็บ = GMT+7 ทุกจุด, สถิติ 24 ชม. แก้แล้ว (เดิมนับแค่ ~17 ชม.).
- โควตา: `RouterResult.sent=False` (connect ไม่ผ่าน) ไม่นับ cap/cooldown และไม่ให้เครดิต restart ถ้า node กลับเอง; ยังจำกัด 2 ครั้ง/outage. ที่มา: 29/12 ทั้ง 3 ครั้งไม่ถึง router (No existing session / host key mismatch / timed out) แต่บอทบอก "restart ครบ 3 ครั้ง". Host key ที่ไม่รู้จัก `wpEXRw…` โผล่ครั้งเดียวที่ IP router 10:57 — ห้าม pin.
- สถานะ: 112 passed, commit `914762cc` push + deploy 29/12. **ค้าง**: ปุ่มยังไม่เคยกดกับ router จริง.
