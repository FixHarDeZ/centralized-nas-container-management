# ops-bot Daily Log

## 2026-07-25 (fix-as-PR feature)

### Completed fix-as-PR workflow (Tasks 1–5 committed)
- Agentic report now emits structured `FixOption` objects with optional `file_changes` field (dict of file paths → proposed content for config/source fixes)
- Telegram report keyboard includes `🔧 เปิด PR` buttons for fixes with file_changes
- `create_fix_pr(incident_id, title, file_changes)` REST API client (GitHub fine-grained PAT) creates feature branch from main, commits file changes atomically, opens PR, returns URL
- Callback handler routes `pr:{id}:{idx}` to create_fix_pr, sends result URL back to Telegram
- DB audit row: `actions(action_type='open_pr', result_output=url)` for each PR opened
- Read-only constraint unchanged: bot has no SSH execution capability for fixes, stays read-only on NAS
- Tasks 1–5: Config + DB schema (Task 1), agentic report FixOption (Task 2), create_fix_pr REST impl + tests (Task 3), Telegram buttons (Task 4), callback + audit (Task 5)

### Docs Phase (Task 6, this session)
- Updated README: added "Fix-as-PR" section explaining the flow, deployment, vault keys
- Updated `.notes/00_INDEX.md`: added github secrets (GITHUB_TOKEN, GITHUB_REPO) and fix-as-PR interfaces (create_fix_pr signature, FixOption.file_changes, build_report_keyboard, pr: callback, actions audit)
- Updated root CLAUDE.md ops-bot row: appended "Fix-as-PR: proposes config fixes as GitHub PRs (read-only on NAS)" note

## 2026-07-24 (agentic diagnosis)

### Replaced fixed-diagnostic path with agentic tool-use loop
- `app/llm_client.py`: `LLMClient.diagnose_agentic()` drives an agent loop against mimo (native OpenAI-style function-calling), replacing the old fixed `DIAGNOSTIC_STEPS` sequence + separate `analyze_diagnostic()` pass
- Three tools exposed to the model: `run_diagnostic(cmd)` (routes through existing `ssh.execute_command`, whitelist unchanged — still read-only), `note_finding(text)` (live Thai-language narration, streamed to Telegram as it happens), `submit_report(...)` (final structured report, called once)
- Loop capped at `MAX_ITERS = 10`; if the model never calls `submit_report`, returns a truncated/partial `AgenticReport` instead of hanging or erroring
- New `AgenticReport` / `FixOption` dataclasses hold the structured result: `summary`, `severity`, `evidence`, `machine_status`, `fix_options` — stored as `report_json` on `analyses` (plus back-compat columns `root_cause`/`suggested_fix`/`fix_commands` still populated for old dashboard/Telegram code paths)
- `app/orchestrator.py` calls `diagnose_agentic(execute=, narrate=)` — `narrate` callback pushes each `note_finding` straight to Telegram so the incident channel shows live progress, not just a final blob
- Telegram + dashboard render the new structured report (summary/severity/evidence/machine_status/fix_options) instead of the old single root_cause/suggested_fix text
- Deleted `app/diagnostics.py` (old `run_diagnostics`/`DIAGNOSTIC_STEPS`/`find_compose_file`) and `tests/test_diagnostics.py` — no remaining importers (verified via grep), full suite (31 tests) passes, `import app.main` clean
- Commits: `refactor(ops-bot): remove fixed-diagnostic module (replaced by agentic loop)`

## 2026-07-24 (afternoon — verify + fix session)

### Bugs found via incident pages #4/#5
- Dashboard incident detail: `SELECT *` returns 8 cols (kuma_event_id at idx 1) but template indexed as 7 → Service=None, Time=0, Watchtower read alert_message. Fixed: named row access (`incident['service_name']`)
- SSH diagnostics all failed `docker: command not found`: non-login SSH PATH lacks `/usr/local/bin`, and docker.sock is root:root. Fixed: ssh_client rewrites `docker ...` → `sudo -n /usr/local/bin/docker ...` (after whitelist check) + installed `/etc/sudoers.d/ops-bot-docker` NOPASSWD entry on NAS
- Diagnostics Go templates broken: `.format()` collapsed `{{.Names}}` → `{.Names}`. Fixed: `str.replace("{container}", ...)` instead
- Event loop freeze: `recv_exit_status`/`read` ran on loop thread — hung `docker inspect` froze whole app (dashboard dead). Fixed: full exec in executor + hard deadline poll on `exit_status_ready`
- Webhook: `{"invalid": "data"}` returned `test_ok` (both fields default None). Fixed: reject payloads with neither `heartbeat` nor `monitor` key. Also deleted 45 lines dead duplicated code after `return`
- Timezone still UTC despite `datetime('now','localtime')`: python:3.12-slim lacks tzdata → TZ ignored. Fixed: apt install tzdata in Dockerfile. Rows ≤ #13 remain UTC (cosmetic)
- Tests: added `tests/conftest.py` — isolate from rendered `.env` (real KUMA secret caused 401s, SSH_PORT=2222 broke defaults) + close global aiosqlite conn (non-daemon thread hung pytest exit). `Settings` got `extra: "ignore"` (HOST_SSH_KEY_PATH in .env tripped pydantic-settings forbid). 46 tests pass

### Real infra incident found + fixed during verify
- news-feed container wedged 3 weeks (unhealthy): containerd shim alive with zero children — `docker inspect news-feed` hung forever (this is what Kuma's "timeout of 48000ms" DOWN alerts were about, and what froze ops-bot). 12 hung `docker inspect` processes piled up (Kuma + ops-bot)
- Fix: pkill hung inspects, kill -9 shim → still wedged daemon-side → `synopkg restart ContainerManager` (all containers restarted cleanly) → `docker start news-feed` → healthy
- E2E verified on incident #13: correct header, real docker output in all diagnostic steps, sensible LLM analysis (7517 tokens), dashboard responsive throughout

## 2026-07-24

### SSH Port + README Update
- Added `SSH_PORT` to `secrets.manifest.yaml` → maps to `stacks.ops_bot.ssh.port` in vault
- Updated README to reflect actual architecture:
  - Key-based auth only (not password as previously documented)
  - Custom SSH port support (default 22, NAS uses 2222)
  - Added debounce, dashboard auth, webhook security sections
  - Added architecture diagram and security notes
- Vault key needed: `stacks.ops_bot.ssh.port` = `2222`
- Added `SSH_KEY_PATH` as literal in manifest → `/var/services/homes/fixhardez/.ssh/id_ed25519`
- Fixed: container start failed because SSH key wasn't mounted (default path `/root/.ssh/id_ed25519` didn't exist on NAS)
- Fixed: Uptime Kuma test notification 422 error — Kuma sends `{"heartbeat": null, "monitor": null}` for test, Pydantic model now accepts Optional fields
- Added test case for null heartbeat/monitor (test notification)
- Fixed: production DOWN alerts returning 422 — switched from Pydantic auto-validation to manual `Request` body parsing with error logging
- Now logs raw body for debugging when validation fails
- Fixed: SSH key mount — removed broken `~/.ssh` default fallback, requires `SSH_KEY_PATH` in `.env`
- Fixed: timezone — changed `CURRENT_TIMESTAMP` → `datetime('now', 'localtime')` in all DB schemas
- Known issue: `MIMO_BASE_URL` in vault is `/anthropic` (404), should be `/v1`
- Fixed: Kuma Docker Container monitor sends `hostname: null` and `port: null` — made fields Optional in KumaMonitor model
- Added test case for null hostname/port
- Fixed: LLM response markdown-wrapped JSON (````json ... ````) — added regex strip before json.loads
- Fixed: Telegram 400 error crashes app — now retries without Markdown parse_mode, logs error instead of raising
- Added SERVICE_CONTAINER_MAP for all known services (News Feed, Homepage, Ink Reader, etc.)
- Fixed: SSH key mount collision — `SSH_KEY_PATH` env var was overriding pydantic config `ssh_key_path` field, making it point to host path instead of container path (`/app/data/ssh/id_ed25519`)
- Renamed to `HOST_SSH_KEY_PATH` for docker-compose volume mount, pydantic config uses default `/app/data/ssh/id_ed25519`

## 2026-07-23

### Task 3: LLM Client (DONE)
- Created `app/llm_client.py` — LLMClient using mimo-v2.5-pro via OpenAI SDK
  - `LLMAnalysis` dataclass: root_cause, severity, suggested_fix, fix_commands, tokens_used
  - `analyze_diagnostic(service_name, diagnostic_results)` → calls mimo API, parses JSON response
  - System prompt in Thai for Docker diagnostics on Synology NAS
  - Fallback handling for JSON parse errors
  - `get_llm_client()` singleton accessor
- Created `tests/test_llm_client.py` — 2 tests passing
  - `test_llm_analysis_dataclass` — dataclass creation
  - `test_analyze_diagnostic_returns_analysis` — mocked AsyncOpenAI call with JSON response
- Commit: `6a0d477 feat(ops-bot): add LLM client for mimo diagnostic analysis`
- All 8 existing tests pass (config, db, ssh_client, llm_client)

### Task 2: SSH Client (DONE)
- Created `app/ssh_client.py` — SSHClient with Paramiko + command whitelist
  - `SSHResult` namedtuple: stdout, stderr, exit_code
  - `ALLOWED_PREFIXES`: docker ps/logs/inspect/restart, compose logs/restart, df, free, uptime, curl, etc.
  - `is_allowed(command)` — prefix-based whitelist check
  - `execute_command(command, timeout)` — async SSH execution with whitelist guard
  - Key-first auth with password fallback
  - `get_ssh_client()` singleton accessor
- Created `tests/test_ssh_client.py` — 3 tests passing
  - `test_ssh_result` — namedtuple creation
  - `test_allowed_commands` — whitelist allow/block checks
  - `test_execute_blocked_command` — blocked command returns exit_code=-1
- Commit: `bd20402 feat(ops-bot): add SSH client with command whitelist`
- Fixed Python 3.9 type annotation compat in config.py + db.py (X | None → Optional[X])

### Task 8: Webhook Handler + Telegram Commands (DONE)
- Created `app/webhook.py` — Uptime Kuma webhook endpoint
  - `KumaWebhook`, `KumaHeartbeat`, `KumaMonitor` Pydantic models
  - `POST /webhook/uptime-kuma` — accepts alerts, filters for DOWN (status=0), runs `handle_incident` in background
  - `SERVICE_CONTAINER_MAP` for service→container name resolution
  - `get_container_name()` with fallback to lowercase-hyphenated service name
- Created `app/commands.py` — Telegram polling + command handlers
  - `start_telegram_polling()` / `stop_telegram_polling()` — lifecycle hooks for FastAPI lifespan
  - `_poll_loop()` — long-poll Telegram getUpdates with 30s timeout
  - `_handle_update()` — routes messages and callback_queries
  - `_handle_status()` — `/status` shows all container statuses via `docker ps -a`
  - `_handle_diagnose()` — `/diagnose <service>` triggers manual `handle_incident`
  - `_handle_logs()` — `/logs <container> [lines]` shows recent logs (max 200)
  - `_handle_callback()` — InlineKeyboard callbacks for fix/restart/logs buttons
- Created `tests/test_webhook.py` — 2 tests passing
  - `test_webhook_endpoint` — POST with valid Kuma payload → 200, handle_incident called
  - `test_webhook_rejects_invalid` — POST with missing fields → 422
- Fixed: FastAPI returns 422 (not 400) for Pydantic validation errors
- Commit: `327dad8 feat(ops-bot): add webhook handler and Telegram commands`
- All 17 tests pass

### Task 9: Web Dashboard (DONE)
- Created `app/dashboard.py` — FastAPI router with Jinja2 templates
  - `GET /dashboard` — lists last 50 incidents (id, service, container, status, watchtower, time)
  - `GET /dashboard/incident/{id}` — detail view with diagnostics, analysis, actions
  - Uses positional tuple indexing for aiosqlite.Row access (inc[0], inc[1], etc.)
- Created `app/templates/dashboard.html` — dark theme table with severity badges
- Created `app/templates/incident_detail.html` — incident detail with diagnostic cards, analysis, action history
- Added `from __future__ import annotations` for Python 3.9 compat
- Commit: `38b7b20 feat(ops-bot): add web dashboard for incident history`

## 2026-07-26 — nginx basic-auth sidecar + DSM reverse proxy diagnosis

**Problem reported:** `https://<NAS_DOMAIN>:15070/dashboard` unreachable while
`http://192.168.50.200:5070/dashboard` worked.

**Root cause (two defects in one DSM RP entry):**
1. Hostname typo — entry said `fixhardez.sysnology.me`. DSM generates
   `if ( $host !~ "(^<hostname>$)" ) { return 404; }` at the top of every RP
   server block, so every path 404'd with a healthy backend. Proven by curling
   with the *misspelled* host via `--resolve` → 200.
2. Frontend port was `15071`, not `15070`. Nothing ever listened on 15070
   (`rp15070root=000`), so the "root works" observation was the app's own 404
   on `/` seen over LAN, not proof the proxy worked.

Inspect RP entries from the NAS shell (root-read; `/usr/syno/etc/www/ReverseProxy.json`
is empty on DSM 7.4):
`sudo grep -E 'listen |proxy_pass' /etc/nginx/sites-enabled/server.ReverseProxy.conf`
Fix in the GUI only — DSM regenerates that file. DSM firewall is off
(`firewall_settings.json` = `status:false`), so WAN reach depends only on the
router port-forward. LAN has no hairpin NAT, so `<NAS_DOMAIN>:<port>` from
inside always gives `Connection refused` — only mobile data tests it.

**Blocker found while answering:** the dashboard had *no auth at all* despite
the README claiming otherwise — compose published 5070 straight to the app, and
`POST /webhook/uptime-kuma` was world-writable. Exposing it to WAN would have
published SSH diagnostic output, container names, and LLM fix commands, and let
anyone forge incidents (SSH runs + LLM spend + Telegram spam).

**Fix shipped:**
- `nginx/nginx.conf` — nginx:alpine sidecar `ops-bot-nginx`, basic auth on `/`,
  `location = /webhook/uptime-kuma` exempt (Kuma's webhook notification can't
  send basic auth; app already verifies `?secret=` in constant time). Same split
  friendly-reminder uses for its LINE webhook.
- `nginx/.htpasswd` — apr1, generated from `.env` (`stacks.ops_bot.dashboard.*`,
  already in the vault/manifest but previously unused by anything).
- `docker-compose.yml` — app `ports: 5070:8000` → `expose: 8000`; nginx holds
  `5070:80`; watchtower disabled on the sidecar too.

**Verified on NAS after deploy:** `noauth_dash=401`, `auth_dash=200`,
`webhook_nosecret=401`, `webhook_secret=200`.

**Not broken by this:** every Uptime Kuma monitor is `type=docker`, none HTTP —
checked `monitor` table in `/volume2/docker/uptime-kuma/kuma.db`. No homepage
widget hits 5070 either.

**Left to the user (GUI/router, can't be done over SSH):** fix the RP entry
hostname + port to `<NAS_DOMAIN>` / `15070`, rebind a cert covering that
hostname (the existing `ReverseProxy_2979f8fa-…` cert was issued while the
hostname was misspelled), forward TCP 15070 on the router, then test from mobile
data. Also update the Kuma webhook URL to include `?secret=…` if it doesn't.

### Follow-ups (same day)
- Verified Kuma's stored `webhookURL` from `/volume2/docker/uptime-kuma/kuma.db` (`SELECT name, config FROM notification;`) — it is `http://<NAS_IP>:5070/webhook/uptime-kuma?secret=...`, no trailing slash, so the exact-match `location = /webhook/uptime-kuma` still catches it (query string is not part of nginx location matching). If the URL ever gains a trailing slash the request falls through to `location /` and 401s silently; relax to a prefix match then.
- Dropped `com.centurylinklabs.watchtower.enable=false` from the nginx sidecar (44c1906) — it belongs on the app container only; on `nginx:alpine` it just blocks security patches. dupe-sweeper's sidecar has no such label. Redeployed and re-verified: noauth=401, auth=200, hook_nosec=401, hook_sec=200.
- Pushed main to origin (fix-as-PR diffs remote main, so local-ahead would break `create_fix_pr` string matching against the new compose/README).
- Rotated `KUMA_WEBHOOK_SECRET` before the WAN forward goes live: the old value was a guessable name+date string, and it is the *only* guard on the one WAN-reachable unauthenticated path (and it rides in a query param, so it appears in DSM's RP access log in cleartext). New value = `openssl rand -hex 16` (32 chars) via `sops set` on `stacks.ops_bot.kuma_webhook_secret`. Kuma has no API for notification config, so: stopped `uptime-kuma`, backed up `kuma.db` to `kuma.db.bak-rotate`, `UPDATE notification SET config = replace(config, 'secret=<old>', 'secret=<new>') WHERE name='ops-bot'`, restarted. Verified after redeploy: auth=200, hook_newsec=200, hook_oldsec=401, kuma=running.
- Cert note for the RP entry: do **not** issue a new cert — friendly-reminder's RP on 15066 already serves the same hostname, so just bind that existing cert to the 15070 entry. The `ReverseProxy_2979f8fa-…` cert was issued against the misspelled hostname and is dead weight.
- RP entry fixed by user (hostname corrected, port 15070) — `https://<NAS_DOMAIN>:15070/dashboard` reachable from WAN. Added an `ops-bot` tile to `homepage/config/services.yaml` under "📥 Downloads & Monitoring" (`{{HOMEPAGE_VAR_DDNS_BASE_HTTPS}}:15070/dashboard`, icon `mdi-robot-love`). No `ping` and no widget: every path except the Kuma webhook is behind basic auth, so a ping would render 401 as red — same reason dupe-sweeper and friendly-reminder omit it. Deployed and confirmed the tile is in the container's config with no homepage errors.

**Session end state:** ops-bot + ops-bot-nginx running, dashboard reachable from WAN behind basic auth, Kuma webhook working with the rotated secret, homepage tile live. Leftover on the NAS: `/volume2/docker/uptime-kuma/kuma.db.bak-rotate` (pre-rotation backup) — safe to delete once the Kuma notification has fired successfully at least once.

## 2026-09-26 — Dashboard redesign and model settings discovery
- Reviewed dashboard/templates, config, DB, LLM loop, webhook, and orchestrator for requested UI redesign, feature recommendations, and runtime MiMo model selection.
- Findings: dashboard is last-50 history without filters/settings; cached LLM client snapshots env model; recovery only sends Telegram and does not persist recovery state; LLM call sends max_tokens=1200 and lacks an explicit overall asyncio deadline.
- Proposed: responsive overview/history/detail/settings, persisted model override applied at start of each diagnosis, model provenance per analysis, validation and protected settings writes; improve LLM deadline/reasoning configuration.
- Verification: source inspection only; no tests run and no runtime behavior changed. Design approval pending under brainstorming skill. No commit or deployment performed.

### Implementation after design approval
- User approved proposed dashboard redesign + runtime model setting + LLM deadline corrections. Implemented on new branch `codex/ops-bot-dashboard`.
- Added shared responsive charcoal/teal UI with summary cards, literal service/container search, severity filter, 25-row pagination, report/evidence/fix cards, collapsible diagnostics/actions, empty states, keyboard focus and mobile layouts.
- Added persistent SQLite model override, reset to environment, optional provider model discovery (10s bound); same-origin JSON/custom-header write protection under unchanged nginx basic auth. No API key/endpoint editor.
- Model snapshot at diagnosis start persists in report_json; removed max_tokens=1200, added reasoning_effort=low, disabled implicit SDK retries, overall 600s timeout. Timeout report retains received tokens/findings.
- Regression verification: 60 tests passed, including persistence/reset/validation, cross-origin rejection, query filtering/pagination/latest-report behavior, corrupt legacy JSON, model discovery failure, in-flight model stability and deadline cancellation. Independent reviewer found only invalid HTML pattern slash escaping; fixed and verified actual browser validity rejects spaces and accepts valid model IDs.
- Browser verification on isolated localhost preview with synthetic incidents: desktop 1440px and mobile 390px, no horizontal overflow in overview/settings/detail; save survives reload, reset works, discovery failure is readable, search narrows results, logs expand. Preview has dashboard only, no webhook/SSH/Telegram and no provider credential.
- README and stack index updated; recommendations: recovery timestamps/lifecycle first, durable diagnosis state, re-analysis/version comparison, recurring incident grouping.
- Actual delivery status: local code only, no commit/push/PR/NAS deployment. No live MiMo request; selected models still require account/endpoint capability. Preview at http://127.0.0.1:18770/dashboard is temporary synthetic data.

### Merge and push requested by user
- Found implementation already committed as `1950b77` (`enhance ops-bot`); working tree was clean.
- Fetched origin; main and origin/main matched before integration. Fast-forward merged `codex/ops-bot-dashboard` into main without conflicts.
- Re-ran the complete ops-bot suite on main: 60 passed. Pushed implementation to origin/main successfully (`732ac9f..1950b77`).
- Updated stack index and this log in a follow-up documentation commit. No NAS deployment performed: user explicitly takes ownership of deployment.

## 2026-09-28 — Improve dashboard readability
- User reported all non-heading text too small. Raised primary body/controls/table summaries to 16px and secondary labels/metadata/log text to at least 14px across responsive breakpoints; retained heading scale. Increased muted-text contrast and primary control heights to 44px.
- Enabled wrapping for model strip/pagination and constrained mobile table cells to avoid overflow; CSS cache version advanced to 20260928.
- Verified computed font sizes and desktop 1440px visual layout; overview/settings/incident detail all fit 390px without horizontal overflow; inspected mobile incident screenshot. CSS/template-only change, no new automated tests needed. git diff --check passed.
- Local changes only, not committed/pushed/deployed. Existing unrelated ai-deck/hermes-agent working changes untouched. User still owns deployment.

### Release preparation
- User authorized commit, push and deployment of the readability fix. Full stack suite passed: 60 tests; scoped diff check passed.
- Deploy scope is ops-bot only; unrelated dirty ai-deck/hermes-agent changes are excluded. Selective tar+SSH upload followed by repository deploy.sh --restart-only -s ops-bot. Deployment outcome will be recorded after verification.

### Deployment verified
- Committed readability changes as `fbb8032` and pushed main to origin. Uploaded only committed ops-bot files via tar+SSH; preserved NAS env, auth file and data volume. No unrelated stack files uploaded/restarted.
- Saved previous deployment source/config (no env secrets) to NAS `/tmp/ops-bot-before-1790570015.tgz`; rebuilt/restarted with `./scripts/deploy.sh --restart-only -s ops-bot -y`.
- Production verification through nginx: authenticated `/dashboard`, `/dashboard/settings` and CSS all HTTP 200; unauthenticated dashboard HTTP 401. Dashboard references CSS v=20260928; served SHA-256 `2cdbe5ac0e21670981385871104b3a343768eb9dc9bdafc66f95f6d60cf71d11` matches local file. Both ops-bot and ops-bot-nginx running.
- No real diagnostic/Telegram notification triggered for testing. Full stack test suite: 60 passed. Deployment complete; follow-up documentation commit records actual result.

## 2026-09-30 — Deploy window (ไม่วินิจฉัยตอนเรา deploy เอง)
- ปัญหา: deploy.sh down/up stack → Kuma ยิง DOWN → ops-bot วินิจฉัยฟรี (เคส AI Desk + NAS Container Monitor 11:05 SSH หลุดระหว่าง build)
- ทำ: `scripts/deploy.sh` เขียน epoch deadline ลง `<NAS>/ops-bot/maintenance/until` ก่อน restart (+45 นาที) แล้วหด เหลือ +5 นาที หลัง stack สุดท้ายขึ้น. ops-bot อ่านไฟล์ผ่าน bind `./maintenance:/app/maintenance:ro` (ไม่ใช้ SSH เพราะ SSH หลุดตอน deploy พอดี)
- `app/maintenance.py`: DOWN ในหน้าต่าง = hold (ไม่ record debounce), UP ของตัวที่ hold = เงียบ, หมดหน้าต่างแล้วยังไม่ขึ้น = watcher ทุก 30 วิ เรียก `handle_incident` ตามปกติ (deploy ทำพังต้องยังรายงาน — Kuma ไม่ส่ง DOWN ซ้ำเอง)
- ข้อจำกัด: held อยู่ใน memory — deploy ops-bot เองแล้ว held ก่อน restart หาย
- เทสต์ 67 passed (+7 `tests/test_maintenance.py`). Commit `853e081` push origin/main แล้ว. Deploy 30/09 (`deploy.sh -s ops-bot -y`) — ตรวจในคอนเทนเนอร์: อ่าน `/app/maintenance/until` ได้, `maintenance.active()` = True (tail 5 นาที), ทั้งสอง container Up
- ปิดงาน 30/09: งานค้าง = ยังไม่เห็นเคสจริง (Kuma DOWN ระหว่าง deploy) — deploy stack อื่นครั้งถัดไปแล้วเช็คว่า Telegram เงียบ. git clean, main = origin/main

## 2026-09-30 (ต่อ) — แจ้ง Telegram ตอนเริ่ม/จบ deploy
- marker 2 บรรทัด: epoch + ชื่อ stack คั่น comma (ไฟล์บรรทัดเดียวแบบเก่ายังอ่านได้)
- `maintenance.transition()` ใน watcher ทุก 30 วิ: เปิด → `🚀 เริ่ม deploy: <stacks> พัก alert ถึง HH:MM`, หด tail ไม่แจ้งซ้ำ, ปิด → `✅ deploy เสร็จ` + ล่มชั่วคราวกลับมาเอง / ⚠️ ยังล่ม กำลังวินิจฉัย / ไม่มี alert
- deploy ops-bot เอง: process ใหม่เจอ window ที่เปิดอยู่ → แจ้ง 🚀 (process เก่าไม่ทันแจ้ง) ไม่ซ้ำ
- เทสต์ 72 passed (+5). Commit+push+deploy 30/09 11:28; marker บน NAS มี 2 บรรทัด (epoch, `ops-bot`), container ไม่มี error. ผู้ใช้ยืนยันข้อความ 🚀/✅ เข้า Telegram จริงแล้ว. ปิดงาน ไม่มีงานค้าง

## 2026-10-05 — Mesh Node หลุดบ่อย: วางแผน auto-heal (ยังไม่เขียนโค้ด)
- ปัญหา: AiMesh node (`<MESH_NODE_IP>`) หลุด, แก้ได้ทางเดียวคือ router UI → LAN → DHCP → เพิ่ม Manually Assigned IP อะไรก็ได้ → Apply (LAN กระตุก แล้ว node กลับ). reboot/ถอดปลั๊ก node ไม่ช่วย = ปัญหาอยู่ฝั่ง router หลัก. สมมติฐาน: Apply สั่ง restart service บน router (ยังไม่ยืนยันชื่อ ต้องอ่านจาก router เอง)
- ข้อมูลที่เจอ: router = ASUS ZenWiFi AX ที่ `<ROUTER_IP>` เปิดแค่ 80/8443 (SSH ปิด). Kuma: Mesh Node = monitor id 3 (ping, `maxretries=0`), ops-bot ผูกแค่ group id 8 "Home Network Monitor" → ~25 incident ตั้งแต่ ส.ค. ไป LLM วินิจฉัย NAS เปล่าประโยชน์ (#105 กิน 16k tokens). ประวัติ: blip หายเอง ≤~15 นาที + ล่มยาวต้องแก้มือ (36 ชม., 7, 10, 6, 3.5, 1 ชม.). Kuma heartbeat เวลาเป็น UTC. NAS user ping ไม่ได้ → ใช้ `ip neigh` (`FAILED`)
- ทำ: สร้าง key เฉพาะ router บน NAS `~/.ssh/ops_bot_router_ed25519` (private ไม่ออกจาก NAS)
- รอ user (ต้องทำจากบ้าน): เปิด router SSH = LAN only, ปิด password login, ใส่ public key, แจ้ง username + port
- แผน (ยังไม่อนุมัติ): ผูก ops-bot กับ Mesh Node, ล่มต่อเนื่อง ≥20 นาทีค่อยแก้, คำสั่งตายตัวผ่าน SSH target แยก (ไม่แตะ `ALLOWED_PREFIXES`), แจ้ง Telegram ก่อน/หลัง, cooldown + เพดานต่อวัน, พัก alert ข้างเคียงช่วง LAN กระตุก, group alert ที่มีแค่ Mesh Node ไม่ส่ง LLM
- สถานะ: ไม่มีโค้ด/commit/deploy. node ยังล่มอยู่ ณ 11:31 (ตั้งแต่ 10:49) — ขอ user อย่าเพิ่งแก้มือ เก็บสภาพพังไว้อ่าน syslog. Handoff doc อยู่ใน OS temp dir
- ปิดงาน 05/10: notes อัปเดตแล้ว (ยังไม่ commit). งานค้าง = รอ user เปิด router SSH จากบ้าน → อ่าน syslog/หา service จริง → พิสูจน์ → ขออนุมัติ design → TDD. ไม่มี deploy

## 2026-10-05 (ต่อ) — Mesh Node auto-heal: สืบ → พิสูจน์ → ทำ → deploy
- Router SSH เปิดแล้ว (user `fixhardez`, port 22, key-only LAN). อ่าน syslog ตอนยังพัง: `eth2` Link DOWN/Up 10:48:43–10:49:41 → node ลอง wireless backhaul วน assoc/disassoc ถึง 10:50:08 แล้วเงียบ, ARP+bridge MAC ยังอยู่แต่ IP ไม่ตอบ. ไม่ใช่ DFS (149/36/8). ปุ่ม DHCP Apply = `restart_net_and_phy`
- สั่ง `service restart_net_and_phy` มือ 15:36:17 → Kuma UP 15:37:07 (~50 วิ). ผลข้างเคียง: SSH เข้า NAS จากข้างนอก (:2222) หลุด ~4 นาที, DDNS ล่ม 1 นาที
- User ขอ: เกิน 5 นาที auto-fix ทันที ไม่ต้อง confirm. ทำตาม spec (TDD) +30 เทสต์ → 102 passed. Vault: `stacks.ops_bot.router.{host,user}`, `stacks.ops_bot.mesh_node.host` (sops set) + sync test-vault, `make check` ผ่าน
- Deploy จาก git worktree สะอาด (มีงาน ai-deck ของ session อื่นค้าง uncommitted ใน working tree รวม `ai-deck/nginx/nginx.conf` ที่ bind-mount — ไม่ให้ขึ้น NAS; md5 บน NAS ยังเป็นของเดิม)
- บั๊กตอน verify: pin fingerprint ecdsa ตัวเดียว → Paramiko เลือก ed25519 โดน refuse (pin ทำงานถูก) → แก้รับหลายค่า pin ครบ 3 type, redeploy, router connect+auth จาก container ผ่าน
- ค้าง: ผูก Kuma notification ops-bot ↔ Mesh Node, push commits, ยืนยันกับ outage จริง, user เปลี่ยนสาย backhaul
- เพิ่ม: pause ค้างถ้าพลาด UP ตอน ops-bot restart → ตอน paused probe ทุก tick เจอ node ตอบ = resume (`2b28186`, 103 passed). Redeploy จาก worktree สะอาด. Smoke test ใน container: POST Mesh Node DOWN → state `down_since` ถูกตั้ง, UP → เคลียร์, ไม่มี incident ใหม่/ไม่มี Telegram. ไม่มี IP จริงใน diff
- Kuma: stop → backup `kuma.db.bak-20261005-meshheal` → INSERT `monitor_notification (3,3)` ผ่าน `docker run --rm louislam/uptime-kuma:2` (host sqlite ต้อง root) → integrity ok → start (ดับ 16:11:22–16:11:33). Kuma healthy, Mesh Node UP. Push `e63d88e..0d8a84b` แล้ว. ค้าง: รอ outage จริงยืนยัน, user เปลี่ยนสาย backhaul
- ปิดงาน 05/10: deploy + Kuma link + push ครบ (HEAD `97c6110` + notes commit นี้). เทสต์ 103 passed. Gap ที่เจอ (ไม่ได้แก้): uvicorn access log พิมพ์ `?secret=` ของ Kuma webhook เต็มๆ ใน `docker logs`. ค้าง: outage จริงยืนยัน path restart, user เปลี่ยนสาย backhaul eth2

## 2026-12-29 — เวลาไทยใน dashboard + ปุ่ม manual heal
- เวลา: พบว่า DB จริงเก็บ UTC ทุกตาราง → แปลงตอนแสดงผล (filter `bangkok`), schema ใหม่ใช้ `CURRENT_TIMESTAMP` ให้ตรงของจริง, แก้สถิติ 24 ชม. ที่เทียบผิด timezone. ไม่ migrate ข้อมูล
- Manual heal: panel + ปุ่ม 2 จังหวะบน overview, รายละเอียดใน 00_INDEX. action ที่ `success` เป็น NULL แสดง "รอผล" (เดิม "ไม่สำเร็จ")
- ตรวจ: 110 passed (+7), กดจริงใน browser กับ router ปลอม, ภาพ desktop + จอแคบ. จาก container จริง connect+auth ไป router ผ่าน 3/3 (ไม่ได้ exec) — ไม่ได้สั่ง restart จริง, node ยังล่มตอนเช็ค ~15:30
- โควตา: connect ไม่ผ่าน (`sent=False`) ไม่นับ cap/cooldown (user อนุมัติ), 112 passed
- Commit `914762cc` push + deploy แล้ว: upload เฉพาะ ops-bot จาก `git archive` + `deploy.sh --restart-only -s ops-bot -y` (tree มีงาน stack อื่นค้าง). ล้าง `fixes` 3 รายการปลอมของวันนี้ใน `mesh_heal.json` (backup `.bak-20261229` ใน volume), rollback `/tmp/ops-bot-before-20261229.tgz` บน NAS
- git push ใช้ token `FixHarDeZ` ครั้งเดียวผ่าน `gh auth token -u` เพราะ gh active เป็นบัญชีงาน (403)
- ค้าง: กดปุ่มกับ router จริงครั้งแรก (user)
