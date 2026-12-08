## 2026-12-08 — Antigravity (`agy`) provider, terminal-only + quota/credits chip (local; NOT committed / NOT deployed)
- Request: support Antigravity per its SDK doc; show credits in ai-deck status line. Chose the **CLI `agy`**, not the Python SDK (`pip google-antigravity` = `GEMINI_API_KEY`/Vertex = API billing, not the plan). CLI on Google OAuth spends **plan quota** (Google AI Pro: per group Gemini / "Claude and GPT", 5h + weekly `remaining_fraction`); **AI credits** = separate top-up (`remaining_credits`, this account 0), used only after quota runs out with `useG1Credits`.
- Probed live: linux tarball runs in `ai-deck:latest` (1.5.25, 318 MB); signed-out `agy usage` exit 1 "Please sign in"; login = menu → Google URL (agy hard-wraps it, 1-space indent) → paste code; no D-Bus → "file-based token storage" (path under home not yet seen — check after first real login). `agy usage --json` 0.4 s/135 MB; `-p /credits` 0.07 s. statusLine stdin has `quota` + `plan_tier`, **no credits field**. Escape + `/exit` quits agy (Quit button OK).
- Code: Dockerfile `AGY_RELEASE`+`AGY_SHA512` → `/usr/local/bin/agy` (root-owned + `AGY_CLI_DISABLE_AUTO_UPDATE=1` — env name from agy's own log line); `desk_latest.py` Antigravity pin from installer manifest (1.5.26 already out, kept tested 1.5.25). `antigravity.py` (usage 60 s / credits 10 min cache, epoch reset → null, worst group on chip, credits → `~/.gemini/antigravity-cli/desk-credits.json`). `agy-statusline.sh` (model·ctx / 5h·wk·cr). `agy_settings.py` merges trustedWorkspaces `/work` (`/workspaces` in coding) + statusLine (keeps desk's own). upload.py provider `agy` (status/auth/login types `agy`/new; sessions [] ; resume 400). UI: provider Antigravity, Chat toggle hidden + forced terminal, no `chat/*` calls, sign-in panel rejoins Google link (allowlist accounts.google.com + redirect antigravity.google/oauth-callback), chip `cr N` column. alias `agy`/`g`. Forced terminal view does not overwrite the stored Chat preference (harness check, mutation-verified).
- Verify: ai-deck suite **386 passed** (+9 `test_antigravity.py`, +`agy_harness.html`, mutation-checked); root 82 passed; Dockerfile RUN step run as-is in throwaway NAS container (sha OK, 1.5.25). Image not built; smoke script gained agy checks (not run).
- Security: Google OAuth scope includes `cloud-platform`; token is a plain file in the shared home, readable by every agent (permission prompts off) = full GCP access for that account. Told user.
- Pending: commit/push + deploy (user call, desk idle) → sign in `agy` on each worker (document + `ai-deck-code` homes separate; all desk users share one Google login in the document home) → confirm token file path under /home/claude. Uncommitted Claude 2.1.336 / Codex 0.174.0 / SKILLS_REF bumps (pre-existing) ride along. Chat backend for agy (`--output-format stream-json`) = later phase if wanted.

## 2026-11-23 (2) — Sign-in link → Secretary Telegram via n8n (local; NOT committed/deployed; vault not edited)
- `login_link.py`: after `/api/login` (claude, desks in `DESK_LOGIN_NOTIFY`=fixhardez) polls pane 20 s, POSTs new link to n8n `/webhook/desk-login` with `X-Desk-Token`. n8n workflow `Desk_Login_Link.json` (inactive) re-validates + sends via `Secretary Bot` to chat 8663614341; executions not saved. Bot token never in ai-deck. URL rule now in 3 places (app.js, login_link.py, n8n Code) — change all together. Pending: vault `stacks.ai_desk.login_link_token`, uncomment manifests (ai-deck + n8n), `make secrets`, deploy n8n + import/activate, deploy ai-deck, smoke.

## 2026-11-23 — Sign-in panel silent again: short `?z-` link (local; NOT committed / NOT deployed)
- Claude Code 2.1.330 prints `https://claude.ai/oauth/authorize?z-<token>` (no client_id/state/code_challenge). `findClaudeLoginURL` now also accepts query `^\?z-[A-Za-z0-9_-]{16,}$` (same host allowlist + path). Harness covers short form + malformed. Suite 366 passed. Pending: commit/push + deploy (user call). Next format change → check live pane first: `tmux capture-pane -p -J -t fixhardez -S -200` in `ai-deck` as `claude`.

## 2026-11-11 — Claude sign-in panel silent on phone (`2b58256` pushed; live via user's desk-latest deploy — closed)
- User: on Android Chrome, Copy did not give a selectable link for Claude sign-in. Live tmux pane (`fixhardez`) showed Claude Code now prints `https://claude.com/cai/oauth/authorize?...`; `findClaudeLoginURL` allowlisted exact `claude.com/ai/oauth/authorize` → panel (Open/Copy/readonly URL, `076884f`, deployed since 10-28) never appeared; user fell back to header ⧉ Copy, which needs xterm selection (useless on phone).
- Fix `ui/app.js`: host-exact allowlist (`claude.com`, `claude.ai`, `console.anthropic.com`, `platform.claude.com`) + path `^(/[a-z]+)?/oauth/authorize$`; still rejects userinfo/port and needs `client_id`+`state`+`code_challenge`. Harness `tests/claude_login_harness.html` now uses `/cai/` (red before fix); tmux fixture stays `/ai/` → both paths covered.
- Verify: `claude_login_harness` red→green; full ai-deck suite **366 passed**.
- **Went live anyway** 11/11 ~08:55: user ran `make desk-latest` (`82b0f40`, Claude Code 2.1.322) + deploy; deploy.sh tars the working tree → uncommitted regex fix is in `ai-deck-nginx` `/usr/share/nginx/html/app.js`. User signed in on phone right after (chat/options went 569 B fallback → full list 09:07). Fix still uncommitted.
- **"No Fable 5.2" (same day)**: not a version issue. Model list = installed CLI `initialize` (`agent_options._claude_models`, 60 s cache). Signed out → 4-alias fallback (569 B). First minute after sign-in CLI still mapped `fable`→5.1 (1333 B, the user's screenshot); from 09:08:48 `fable`→`claude-fable-5-2` "Fable 5.2" + separate Fable 5.1 row (1426 B). Page's "Could not refresh models" = one failed refresh; reload the tab fixes it. Not root-caused why that refresh failed.
- Closed 11/11 (user: "จบงาน", no commit asked). Committed + pushed `2b58256` on user request; live nginx `app.js` = this commit. `refs/deploy/ai-deck` still the pre-commit deploy ref (deploy.sh sets it; live content matches `2b58256`). No open work. Code paste back: ⎘ Paste button (`clipboard.readText`) or long-press in terminal. No real Android login tested.

## 2026-10-28 — Naming, health, idle agents, pins, prune, phone UI (pushed + deployed, closed)
- **Rename** `c83a737`: `image: ai-deck:latest` / `ai-deck-code:latest`, `container_name: ai-deck-code` (= service name, nginx DNS unchanged). Cause was Compose default `<project>-<service>[-1]`. No script/runner profile/Kuma monitor used old names (Kuma 34 watches `ai-deck`).
- **Idle chat agents** `a42cfb7` + `d0fdada`: `chat.AGENTS` never closed a Claude child. Housekeeping thread parks idle >`CHAT_IDLE_MINUTES` (30); `send()` resumes `--resume <session_id>`. `last_used` stamped at turn end (first version counted from send → long turn parked ~1 min after answer; advisor caught it). Only the current child's exit emits `busy off`/`gone` — fixes old race where model-change restart ended the new turn.
- **Healthchecks** `23d9e44`: `healthcheck.py` (ai-deck + ai-deck-code) GETs upload `/api/health` (new, before `_provider()`), chat `/chat/health`, every ttyd port in `DESK_USERS`. nginx `/nginx-health` (no auth) + `depends_on: ai-deck: service_healthy`. Kuma docker monitor reads `State.Health` (checked source in container: unhealthy → DOWN). Live probe pre-deploy: chat + all ttyd OK; upload 404/401 only because route not deployed.
- **Digest pins** `4b1d88f`: node/debian/nginx `FROM …@sha256` = digests NAS had cached (node/debian from 2026-08-25; deploy never pulls). `desk_latest.py` bumps them from Docker Hub (node/debian behind 2 at time). `DESK_PINS` += `nginx/Dockerfile`. Root test `tests/test_desk_latest.py`. Unverified: whether BuildKit reuses cache built from `FROM x` when Dockerfile says `FROM x@sha256` — first deploy may rebuild cold.
- **Attachment retention** `89aa5c0`: `chat_attachments.prune()` hourly, `CHAT_ATTACHMENT_DAYS` (30), lstat every level, never follows links. Repo caches left alone on purpose (58 MB; cache under a live worktree = data loss).
- **NAS prune** (done live): `docker image prune -f` (485 dangling, 2.75 GB) + `builder prune --filter until=720h` (3.25 GB). `/volume2` 45%→44%. The "124 GB reclaimable" was mostly layers shared with build cache — cache now shows 141 GB, all used within 30 days. Tagged rollbacks untouched (`*:pre-coding-20260923`, `claude-desk-*`, shorts rollback).
- **Phone UI** `35c675e` + `20e0cdf`: markdown (headings/lists/bold/tables/rules, DOM only), blank line = short gap; send/attach same height as input; jump pill hidden on welcome; key bar fits 390px; one control row + ⚙ Model/Effort + hide controls while typing + starter ✎ corner (user chose all four). Signed-in 390×844: log starts at 149px (was 268). `tests/chat_render_harness.html`. Suite **366 passed**, root 68.
- Gotchas: headless Chrome screenshots of demo chat flaky (one-frame) — DOM correct; use a same-origin iframe page for 390px shots (Mac clamps window ≥500px). Another session works in the same tree (ink-reader) — never `git stash`, wait out `index.lock`.
- **Deployed** (user said "จบงาน deploy commit push"): `deploy.sh -s ai-deck -y` 296 s, exit 0, build-first order worked. Digest-pinned `FROM` lines were **CACHED** (no cold build). Containers `ai-deck` (`ai-deck:latest`), `ai-deck-code` (`ai-deck-code:latest`), `ai-deck-nginx` — all `(healthy)`; nginx started after `ai-deck  Healthy`. In-container `healthcheck.py` ok on both; `/nginx-health` ok, `/health` ready, `/` 401 (auth still on); nginx → `ai-deck-code:7683/chat/health` + `:7682/api/health` ok. Claude Code 2.1.312. UI files (md-li, chat-settings) in nginx image. Kuma monitor 34 heartbeat msg changed to `healthy`. Old images `ai-deck-ai-deck`/`ai-deck-ai-deck-code` removed; rollback tags kept. `refs/deploy/ai-deck` = `1d3ba94` (set by deploy.sh; no ai-deck diff to HEAD). `work/CLAUDE.md` from 10-27 now baked.
- Not verified live: real phone (iOS keyboard `kb-open` hide), idle parking after 30 min, attachment prune firing hourly (first run 1 min after start). No open work in scope.

## 2026-10-25 — desk-latest Error 255 recovered (`8fb5457` pushed, 2.1.310 live)
- Closed 2026-10-25: all work pushed (`8fb5457` pins, `d737070` deploy.sh, notes). ai-deck live on 2.1.310. Pending: nothing in scope; first real deploy with new build-first order not yet run; NAS swap still full (2047/2047 MB).

- `make desk-latest` failed `Error 255` = ssh dropped mid-build (NAS swap full). `deploy.sh` does `down` before `up --build` → ai-deck had zero containers. Rebuilt on NAS under `nohup`; all 3 containers up, both report `2.1.310 (Claude Code)`, `nginx -t` ok. Pins commit `8fb5457` pushed, `refs/deploy/ai-deck` updated.
- deploy.sh reorder done `d737070` (build → down → up; `--down-first` = old order).

## 2026-10-09 — Chat context chip + "looks frozen" fixes (commit `b29cace` pushed + deployed)

- **Context chip** `#chat-ctx` on chat bar: `ctx 84k/200k · 42%`, warn ≥60%, hot ≥80%. Claude = last main-thread `assistant.usage` (input+cache_read+cache_creation, skip `parent_tool_use_id`); **`result.usage` sums every call in the turn** (probe: 69.7k vs 30.9k real) — old per-turn `ctx` meter was inflated, now uses same number. Window = `result.modelUsage[main model].contextWindow` (cached in `chat.WINDOWS`). Codex: rollout `token_count.last_token_usage.input_tokens` + `model_context_window` (`turn.completed` = thread running total, 19.1M). MiMo: last step input, no window. Resume: `last_context()` reads transcript tail 1 MB (skips `isSidechain`). Carried in `turn`/`reset`/snapshot/`/chat/state` as `context`+`window`.
- **Pills stuck as running after reload** (user screenshot 11:13 turn, transcript `c052a604…`): two bugs. (1) `transcript()` `readline(64KB)` skipped oversized records = image `tool_result` (81K/500K/838K) → finishes lost → later pills open. Now `_clipped()` recovers `tool_done` from line head (`tool_use_id` precedes content); real session 11 tools/8 done → 11/11. (2) `paintHistory` fed tools through `onChatEvent` → held during resync → all pills drawn after all bubbles (log ended on a tool, not the answer); plus `/chat/state` + resync both painted. Now `applyChatEvent` + `paintGeneration` (bumped in `clearLog`) drops stale reads. Mutation-checked: both old behaviours fail the new harness test.
- **Live indicator**: typing dots + elapsed clock (from when page saw busy) shown after `say_end`, under running tools (pill lands above via `add()`), restored on SSE reopen; running pill dot pulses; `settlePills()` on turn/gone/idle history paint.
- Harness flake fixed: `chat_resync_harness` fixture used single-thread `TCPServer` backlog 5 → "no _chat" under full run (pre-existing, 6 errors on baseline). Now `BrowserServer` threaded backlog 64.
- Verify: full suite **349 passed** (twice ≥345 earlier); screenshots light/dark + busy state checked headless.
- ⚠️ Found on NAS: user's 3 sends 11:41–11:44 all failed `OAuth token revoked` → Claude needs re-login on desk.
- Delivered: `b29cace` pushed, `deploy.sh -s ai-deck -y` (62s). Live: chat.py/app.js/style.css SHA match in `ai-deck` + nginx; real session `c052a604…` parses 11 tools/11 done, ctx 54075 in-container. Browser not checked live. Pending on user: re-login Claude (OAuth revoked).

## 2026-10-06 — Mobile Claude sign-in link (commit `076884f` pushed to main; NOT deployed — user deploys)

- User requested an Android Chrome fix and explicitly deferred deployment because ai-desk is in use. `ui/index.html` / `app.js` / `style.css` now offer native **Open Claude sign-in**, **Copy link**, and a readonly selectable URL above Terminal. Clipboard denial/missing API falls back to selecting the full link, with manual-copy guidance.
- Extract only allowlisted Claude OAuth authorization URLs from completed logical xterm lines after ANSI parsing; join soft wraps, including tmux's alternate screen. Partial websocket chunks cannot expose a truncated URL. No new backend endpoint or account action.
- Successful auth clears the URL; socket reconnect restores it from the pending terminal redraw. A refused login retry keeps the active link. An accepted replacement clears the old link while preserving a new URL that arrived before the POST response. No OAuth URL is saved to browser storage.
- Verification: full ai-deck suite **342 passed**; all 9 Chromium UI harnesses passed. Regression uses the real client at 390px with Android UA and 1280px; covers copy/selection, native touch target, wrapping/chunks, auth success, busy retry, reconnect, a short alternate screen, and synthetic OAuth fixtures captured from isolated tmux initial/reattach output. JavaScript syntax and diff checks passed; independent review approved. No physical Android or real-account login performed.
- Delivery: user authorized commit + push only. Feature commit `076884f3f0a30703ca68355f98cc9b044592f6df` is pushed to `origin/main`; no feature-branch merge was needed because the checkout was already main. Fresh pre-commit UI/preferences suite: **29 passed**. No production probe, restart, or deployment. Git delivery complete; pending user deployment and real Android login smoke. Prior `de45cb8` upload change remains recorded below as undeployed. This delivery-memory update changes documentation only.

## 2026-10-05 — Drawer + chat paperclip upload: extension in header (commit `de45cb8` pushed; NOT deployed — user deploys in a downtime window)

- User asked: strip extension before upload to `in/`, restore on server, invisible to the user. `ui/app.js` `uploadTarget()` → PUT/DELETE `upload/in/<stem>` + `X-Upload-Ext: <.ext>`; `upload.py` `_route()` validates `EXT` (`.` + 1–15, no dot/slash/backslash/control), joins raw then `safe_name` once (no double decode). No header = old behaviour.
- Found real bug on the way: `location /upload/` (plain prefix) loses to `~* \.(js|css|svg|png|webmanifest)$` → PUT/DELETE of those into `in/` = 405 from nginx static. Proven with nginx:alpine before/after. Fixed `location ^~ /upload/`. Prod nginx log since last restart had no 405 (only 247 lines) — not proof either way.
- Coding-chat paperclip same scheme (user asked): `chat_attachments.receive` `_EXT` + join raw then unquote once; response/id carry real name. Splitter is one function `window.DeskUploadTarget` in `ui/attachments.js`, used by drawer (`app.js`) and paperclip. Both send `Content-Type: application/octet-stream`.
- Tests `tests/test_upload_ext.py` (16) + 10 in `test_chat_attachments.py` + harness check; full ai-deck suite 341 passed.

## 2026-10-02 — Local bundle task groups (deployed 9146e5a; guide docs/TASK_GROUP_GUIDE.md)

- Several bundle tasks in one chat: members `git worktree move`d to `worktrees/<owner>/<group-id>/<slug>/` (real dirs — ripgrep skips symlinked dirs). Member record +`group`; group record `source=group`/`url=group:<name>`/`members`, no `branch`, cwd for chat/terminal, holds CLAUDE.md+AGENTS.md. `POST /projects/group`; group status per repo; delete group = ungroup (never deletes work); member delete drops from group. `desk-sync group up|down|status NAME`, state `~/.config/desk-sync/groups/<name>`. UI: Local bundle → Group local tasks. Chat history from before grouping stays with old cwd. Live smoke passed; Grep tool across group not yet proven live. `desk-sync down` exits 3 on nothing-to-export.

## 2026-10-02 — Local bundle sync closed

- Delivered: `f9acdc0` (feature) + `161588a` (email-only author fix) pushed to main and deployed with `scripts/deploy.sh -s ai-deck -y`; containers verified running new code + nginx routes. Live round trip through `:15072` passed (304 MB bundle, 39 s). Smoke task, cache and temp files removed.
- Docs: Thai user guide `docs/LOCAL_BUNDLE_SETUP.md` (setup, daily use, web-only path, troubleshooting) linked from README; `cc27dbd` pushed (docs only, no deploy).
- Answered user question: company IT may see usage via endpoint agents/DLP, full-tunnel VPN, or TLS inspection; NAS side only household coding users + model providers see the code.
- No open work. Working tree clean before this memory commit.

## 2026-10-01 — Local bundle sync (local; not committed/deployed)

- User wanted to develop VPN-only repositories (Mac can clone, NAS cannot) through ai-deck, like the document in/out flow. Chose git bundle + `scripts/desk-sync`. Spec/plan: `docs/superpowers/specs|plans/2026-10-01-local-bundle-sync*.md`.
- `WorkspaceStore.import_bundle/update_bundle/export_bundle`; GitHub `create()` now shares `_start_task()`. Bundle records add `source: bundle`, `url: local:<slug>`, `base_sha`; `_read` accepts exactly that extra key set. Bundle refs land in `refs/remotes/origin/*` so status/delete/rebase work unchanged. Verify first; non-branch refs rejected; upload deleted always; missing prerequisites → 409 "send a full bundle".
- **Gotcha:** per-task author uses `extensions.worktreeConfig`; on a *bare* cache, `core.bare=true` in shared config then applies to every worktree (`fatal: this operation must be run in a work tree`). `_enable_worktree_config` moves `core.bare` into the cache's `config.worktree`. Also `git bundle verify -q` hides the prerequisite message — run without `-q`, and pass absolute paths (with `-C` relative paths resolve against the cache).
- API: `PUT /projects/bundle?slug=|workspace=` (stream, 300 MiB, 201/200), `GET /projects/export?workspace=[&force=1]` (file deleted after send); `chat.Handler.do_PUT` tries `workspace_api.handle` first; `_json_body` gained a status. nginx `^~ /code/projects/bundle` (300m, no request buffering) + `/export` (no buffering). `GET /projects` items default `source: github`.
- UI: Projects → GitHub | Local bundle toggle; bundle task shows Download changes (409 dirty → "Download commits only") / Upload update, hides push + deploy tab; credential-name warnings shown after navigation via sessionStorage.
- `scripts/desk-sync` up/down/status: Keychain password → temp netrc; state `.git/desk-sync`. macOS bash 3.2 traps hit: `$var…` (UTF-8 after var name) and empty `"${args[@]}"` under `set -u`.
- Review fixes: first import bundles `--branches HEAD` (base follows checked-out branch); export writes a uuid temp file (concurrent downloads), name only in Content-Disposition; `desk-sync down` refuses to overwrite local commits on `desk/<id>` and fast-forwards if checked out.
- Tests: new `test_workspace_bundles.py`, `test_desk_sync.py` (real handler behind fake nginx), `bundle_harness.html`; full ai-deck suite passed; bundle store tests pass on bookworm git 2.39; nginx -t passed; root suite 63 passed. Initially uncommitted.
- **Deployed** `f9acdc0` + name fix. Live smoke via DSM RP `:15072`: git.git 304 MB full bundle import in 39 s (no 90 s timeout / RP limit hit); desk commit → `desk-sync down` fetched it. Found + fixed: email without name → worker has no global user.name → commit refused; name now defaults to email local part. Smoke task, its 300 MB repo cache and temp files removed. Note: deleting a task keeps the `local:<slug>` repo cache (by design, same as GitHub).

## 2026-09-29 — Coding attachments deployed / closed

- User authorized commit, push, deployment and closure. Feature commit `f54ac72cb7cec1e501b940902055aff4c9b339e3` pushed to main. Runner job `327465ec11ed4f3b90b47f4292cd73fb` succeeded through profile `nas-ai-deck`; independent `/health` returned ready with that exact revision.
- Verified production SHA-256 matches for `ui/index.html`, `ui/app.js`, `ui/attachments.js`, `ui/style.css`, plus `chat.py` and `chat_attachments.py` in both document and coding containers. Coding container was `ai-deck-ai-deck-code-1` until 2026-10-28; now `container_name: ai-deck-code` (= service name).
- Authenticated live PNG upload into an existing owned repository workspace succeeded through nginx. Verified the saved bytes inside the coding container, then removed exactly that test file and its generated upload directory. No model turn, login, or Git change inside the coding workspace was initiated.
- Validation: prior full suite 271 passed; fresh pre-commit attachment/UI/packaging suite 38 passed, diff check clean. Disposable Linux/nginx smoke and nginx configuration checks passed in implementation verification.
- Closed: picker, drag/drop and image paste are deployed; user can refresh Coding Chat and use the paperclip or Cmd+V/Ctrl+V. README and both stack memory files updated. This closing record is documentation only; runtime remains `f54ac72`. No implementation/deployment work remains in the requested scope.

## 2026-09-29 — Coding chat file and clipboard attachments (local)

- Implemented the user-approved fix: Coding Chat has a paperclip picker, file drop and clipboard-image paste, image thumbnails, removable pending items, uploading/ready/error states and upload retry. Maximum 10 files per message, 20 MiB each; attachment-only messages are supported. HTTP/network send failures preserve text and files; failed model-turn retry includes original attachment IDs. New-chat transport failure also preserves pending files.
- New `chat_attachments.py` receives streamed `PUT /chat/attachments/<name>` uploads and validates attachment IDs for `/chat/send`. Each operation resolves the authenticated workspace. Flat UTF-8 filenames and descriptor-based no-follow directory traversal reject path/symlink escapes. Incomplete uploads are removed; same-name uploads get separate random directories. Provider prompts include validated absolute paths for native file/image tools.
- Storage: `/workspaces/attachments/<owner>/<workspace>/<upload-id>/<filename>` in persistent code-workspaces, outside Git worktrees. Upload never stages/commits files. Removing a pending chip does not delete the stored file; pending lists are page-local and clear on refresh/provider/workspace/new-chat changes. Documents uploader remains unchanged. Retention/file-browser/native inline image protocol are outside this change.
- nginx coding-chat route uses `^~` to keep .png and other extensions out of the static route, a 20m body limit, streaming uploads and the existing authenticated owner header. Dockerfile packages the new module. README and `docs/CHAT_ATTACHMENTS.md` describe usage and limits.
- Verification: initial 21 API regressions failed before implementation; Chromium attachment regression failed before controls existed. Final full ai-deck suite: 271 passed (existing HTTP-test connection-reset diagnostics, no test failures). JS/Python syntax and git diff checks passed. Actual nginx:alpine config validation passed. Disposable Docker nginx → Linux Python handler smoke passed with PNG, Thai/space/percent/#/? filenames, persisted bytes, validated agent prompt paths and client owner-header overwrite. Disposable smoke containers/network removed. No real model turn or production probe was performed.
- Delivery authorized by user: commit, push, deploy and close. Fresh attachment/UI/packaging suite: 38 passed; diff check passed. Preparing feature commit; deployment and final closing record follow after live verification. Prior full suite: 271 passed.

## 2026-09-29 — Coding chat attachments investigation

- User reported inability to attach local files or clipboard images in GitHub coding Chat. Source confirms composer sends only text/model/effort; no image paste or attachment handling. Coding mode explicitly hides Files; existing uploader targets document /work/in, not the selected Git worktree.
- Current workaround: place a file in the actual coding worktree via Terminal (for example download from a trusted accessible URL), then reference its path in Chat. Documents uploads are not shared with coding. Local clipboard/file attachment needs a workspace-scoped upload endpoint and composer picker/drop/paste support; terminal clipboard limitation does not prevent implementing browser Chat upload.
- Investigation only: no runtime code changes, tests, commit, push or deployment. Proposed attachment feature remains unimplemented; production was not probed in this session.

## 2026-09-29 — Default model label fix delivered / closed

- Fix commit `13b1f88` is pushed. Deployed latest main `156fc66b447cc86385ba50ec9186ca780ece4270` through runner job `d3396700693d42d89be2514bdc4d0280` (succeeded); intervening changes did not modify ai-deck.
- Independent health returned ready with the exact deployed revision; running container's agent_options.py SHA-256 matches tested source. Live `/chat/options?provider=claude` labels: `Default (Opus 5.5)`, `Opus 5.5`, `Fable 5.1`, `Sonnet 5`, `Haiku 4.5`. No duplicated Default wrapper. Fallback `Default (recommended)` covered by regression.
- Fresh metadata/preferences suite: 29 passed. Diff check passed. No model turn or login initiated. Both stack memory files updated; no implementation/deployment work remains. This closing memory commit is documentation only.

## 2026-09-28 — Default model label duplication

- Fixed screenshot-reported `Default (Default (recommended))`: CLI displayName was wrapped a second time when resolvedModel was absent. Preserve the CLI label in that case (fallback `Default`); keep `Default (Sonnet 5)` when a resolved version is available. Model IDs and effort choices unchanged.
- Regression reproduced before fix (3 failed, 1 passed); metadata/preferences suite now 29 passed, diff check clean. Follow-up to the authorized Claude rollout; preparing commit/push/deploy.

## 2026-09-28 — Claude sign-in deployed

- User authorized commit, push and deployment. Feature commit `bb38a2a` pushed to main; another task advanced main to `fbb8032` (ops-bot only, ai-deck unchanged). First runner job correctly rejected the stale tip before deployment.
- Runner job `81aa0a25b89d467b8e16ef420df31d68` succeeded deploying `fbb8032b36165d16e81c55f3cbd91d0839406e81`, restarting ai-deck via its configured profile. Independent `/health` returned ready with that exact revision. Deployed `agent_options.py`, `upload.py`, `ui/app.js`, and `ui/index.html` SHA-256 matched local tested files.
- Live document worker `GET /api/auth?provider=claude` returned `signed_out`; user can now click Sign in to Claude and complete authentication in Terminal. No login was initiated on the user's behalf. MiMo unchanged. Tests remain 239 passed from implementation verification.
- This delivery-memory update is documentation only; deployed runtime remains `fbb8032`. No remaining implementation/deployment work; user authentication is the remaining account action. Unrelated working-tree edits preserved.

## 2026-09-28 — Claude Chat sign-in button

- Added Claude to the existing Chat authentication button: signed in, signed out, and unknown/retry states. MiMo intentionally unchanged per user (API key, no sign-in button).
- `GET /api/auth?provider=claude` reads `claude auth status --json` with the same environment as Chat (legacy setup-token cleared), closed stdin and a 5-second timeout. Only explicit boolean login state is returned; diagnostics/account details are never exposed. Failed/malformed checks remain unknown.
- `POST /api/login?provider=claude` starts `claude auth login` through the existing idle-terminal guard. UI waits for terminal readiness; user completes the displayed login flow. Existing 30-second/focus/visibility refresh updates the button. Document and coding worker homes remain separate.
- Verification: new API and Chromium regressions failed before implementation; final full ai-deck suite 239 passed. JavaScript syntax and git diff checks passed. Existing non-failing HTTP connection-reset diagnostic appeared. No live account login or NAS test performed.
- README updated. Delivery: local changes only, no commit/push/deploy. Remaining: deploy and verify real Claude login on NAS. Unrelated hermes-agent compose edit preserved.

## 2026-09-24 — Chat provider reconnect status

- User confirmed deploying the preceding Claude model/quota fix; current source baseline is `efcb809`. The new issue was prolonged `reconnecting` when switching Chat providers, especially Claude → Codex.
- Diagnosis: provider selection reloads the page, which eagerly attached ttyd even in Chat; the shared header reflected only the Terminal WebSocket, not the Chat SSE connection. Read-only NAS probes returned Codex state in 0.01s, model options in 0.20s and quota in 1.13s during this check; these are sampled backend times, not a full browser-switch benchmark.
- Fix: header connection state follows the active Chat/SSE or Terminal/WebSocket view. Chat loads without opening a hidden terminal; Terminal attaches on demand. Hidden terminal reconnects cannot overwrite Chat status or steal composer focus. A pending token fetch is shared across repeated view toggles. Start/Login first opens Terminal and waits (bounded to 10s) for output before sending its tmux command.
- Chromium regression uses the real app outside demo mode with delayed/unavailable metadata and terminal transport; verifies Claude → Codex → Claude page entries, stream error/recovery, on-demand terminal, rapid view toggles, hidden-terminal failures and Start readiness. Regression failed before each relevant fix and passes afterward. No live model turn sent.
- Delivery: this follow-up is not committed or deployed. README updated. Final verification: 214 ai-deck tests passed, including all six Chromium UI harnesses; JavaScript syntax and diff checks passed. The existing non-failing HTTP test connection-reset diagnostic appeared again.

## 2026-09-24 — Claude model versions and quota refresh (local; not deployed)

- User requested model version labels in Chat and repair of the Claude web quota bar (Codex already worked). NAS diagnosis: CLI 2.1.281; existing Claude observations ~4 days old. Environment setup-token took precedence over saved login, exposes inference-only scope, `get_usage` returned `rate_limits_available:false`; direct usage endpoint with that token returned 403. No token values recorded.
- User explicitly chose the saved Claude login for both Chat and quota. `claude_metadata.py` reads initialize/get_usage via native control requests with no model turn, no session persistence, hooks/MCP disabled, bounded timeout/output. Chat and both entrypoints clear the legacy token override. Vault entry is retained, not modified.
- Model labels and effort choices come from installed CLI metadata, including Default's resolved version; support returned `[1m]` model IDs. Version-unavailable fallback preserves aliases. Live document-worker metadata: Default/Opus 5.5, Sonnet 5, Haiku 4.5, Fable 5.1.
- Claude quota now actively refreshes (60-second cache, 15-second forced-refresh cooldown), normalizes native 0–100 percentages and ISO resets, and retains per-window stream/terminal observations. Missing profile/login gets an explicit sign-in message; failures never invent zero or refresh old timestamps. Codex behavior retained.
- Verification: regression tests failed before implementation; full ai-deck suite 213 passed (non-failing pre-existing HTTP connection-reset diagnostic). After final fallback/UI adjustments, targeted metadata/quota/preferences + all five Chromium UI harnesses: 27 passed. JS/shell syntax and git diff checks passed. New metadata code executed in memory against actual NAS CLI, temporary quota file only: status ok, 5h 7%, week 6%, both age 0. No model turn was sent.
- README and coding walkthrough updated. Document home has working saved login; coding worker has no saved Claude credentials and needs `claude auth login` in its own Terminal. Do not copy credentials across homes automatically.
- Delivery: no commit, push, image rebuild, production file replacement, restart or deployment. CLI may refresh its own saved OAuth credentials during metadata reads. Remaining delivery: deploy this code; coding-worker first login when needed. Existing unrelated memory/.codex changes preserved.

## 2026-09-23 — GitHub repo dropdown (uncommitted, not deployed)

- Projects dialog มี select `#project-repo` เหนือ Repository URL: list จาก `GET /code/projects/repositories` → `workspaces.github_repositories()` (`gh auth token` เช็ค login, `gh api --paginate user/repos?sort=pushed`, กรองเฉพาะ URL ที่ `create()` รับ, cap 500). ไม่ได้ login = `signed_in:false` + dropdown ซ่อน; gh fail = 502 UI เงียบ พิมพ์ URL เองได้ตามเดิม.
- **Delete task** (Current task, กด 2 ครั้ง) → `DELETE /code/projects?workspace=<id>[&force=1]` → `WorkspaceStore.delete()`: `worktree remove --force` + `branch -D desk/<id>` + ลบ metadata + `/workspaces/attachments/<owner>/<id>`. ไม่ force = 409 ถ้ามีไฟล์ค้าง (`status --porcelain`) หรือ commit ที่ไม่มี remote-tracking ref ไหนมี (`rev-list HEAD --not --remotes`) แล้ว UI เปลี่ยนเป็น **Delete anyway**. squash merge + ลบ branch บน GitHub = ดูเหมือน unpushed ต้อง force. ไม่แตะ cache `repositories/` และ branch บน GitHub. chat transcript ของ workspace ไม่ถูกลบ. `chat.py` มี `do_DELETE` แล้ว (เฉพาะ `/projects`). Deployed 29/09 (`1ddfb22`, notes `c8dcf18`); ยังไม่เคยลบ task จริงบน prod.
- gh login เป็นของ coding worker home เดียว → ทุก desk user เห็น list เดียวกัน.
- Tests: ai-deck 207 passed (+3). **ยังไม่ verify จริง**: container `ai-deck-code` ไม่รันบน NAS (dialog โชว์ "Coding service is unavailable") — ต้อง deploy พร้อม `coding` profile ก่อน.
- ค้าง: commit + deploy + ทดสอบ dropdown บน NAS หลัง `gh auth login`.

## 2026-09-23 — Terminal bottom row clipping fixed locally

- Reproduced in real Chromium: at 1697×833 and 14px font the terminal screen extended 8px below its container. FitAddon treats the parent computed height/width as usable content, but global border-box included terminal padding.
- Set only `#terminal` to `box-sizing: content-box`, so fitting uses the actual content area while retaining existing responsive padding and resize behavior.
- Added browser regression that fills the terminal to its final row and checks bottom/right bounds across desktop/mobile/short viewports and 13/14/18px fonts. Failed before the fix, passed afterward. All five UI harnesses passed; complete ai-deck suite: 204 passed, 1 warning (test HTTP thread connection reset / bad file descriptor). `git diff --check` passed.
- Updated stack daily log and index. No commit, push or NAS deployment in this task; production remains unchanged. Deployment is the remaining delivery step.

## 2026-09-23 — ปิดงานตามคำสั่งผู้ใช้

- งาน GitHub coding workspace, Mac deploy runner และ redesign ส่วน Workspace / Projects & deploy เสร็จแล้ว ไม่มีงาน implementation ค้างในขอบเขตนี้
- ตรวจ NAS ตอนปิดงาน: `/health` ตอบ `ready` และ revision `5332adabb7a498f4f83197b1dda6ec7892e4607e` ตรงกับ UI ที่ deploy แล้ว ชุดทดสอบและ live asset verification ผ่านตามรายการบันทึกก่อนหน้า; ไม่มี code change เพิ่มจึงไม่รันทดสอบซ้ำ
- Source/layout commit `5332ada` และ rollout-memory commit `99a6ce0` push ขึ้น main แล้ว ก่อนเพิ่มบันทึกปิดงาน working tree สะอาด บันทึกนี้เป็น documentation-only และไม่ต้อง deploy runtime ซ้ำ
- เงื่อนไขใช้งานคงเดิม: GitHub sign-in/Git author สำหรับ push, Codex sign-in ใน coding home หากเลือกใช้, Mac ต้อง awake/online สำหรับ deploy; profile `nas-ai-deck` deploy เฉพาะ ai-deck ส่วนสิทธิ์ profile ของแต่ละบัญชียังคงเดิม
- อัปเดตทั้ง `.notes/daily_log.md` และ `.notes/00_INDEX.md` ตามกฎปิดงาน ไม่เขียน memory ลง root `.notes/`

## 2026-09-23 — Compact Projects / Deploy redesign delivered

- Redesigned the Documents/workspace selector as a compact single-row toolbar. Modal now explicitly centers with `margin:auto`, uses a 560px desktop width and responsive phone layout, and inherits the existing theme palette.
- Split Project and Deploy into accessible keyboard-operated tabs. Project panel separates current task, collapsible new-repository form and compact GitHub terminal/setup help. Deploy form uses a distinct primary action and a compact status notice; deployment is disabled when no profile is available.
- Existing clone, task shortcuts and deploy request semantics retained. Restored coding starter `<small>` styles after independent review caught a selector mismatch. Updated Thai walkthrough labels/navigation.
- Verification: complete ai-deck tests passed, including real Chromium mobile/desktop dialog bounds/centering, tab keyboard navigation, empty-profile handling and existing diff/prefill/deploy checks. JS syntax and diff checks passed. Desktop/light, mobile/light and desktop/dark screenshots visually inspected. Independent review completed and finding corrected.
- Commit `5332adabb7a498f4f83197b1dda6ec7892e4607e` pushed and deployed on NAS through Mac job `6ddf17a9b6924078bc0b761ef691bd3f` (**succeeded**). /health matched the exact revision; live index.html, workspaces.css and workspaces.js SHA-256 hashes matched tested local assets.
- No deployment-account permissions changed. Accounts with no configured profile still see the explanatory message in the Deploy tab. Final memory commit is documentation-only; deployed runtime remains `5332ada`.

## 2026-09-23 — Delivered: GitHub coding + Mac deployment

- Implementation and fixes pushed to `origin/main`: `febae58` (feature), `de9490b` (integration with current main), `2250f06` (terminal identity), `a03bcea` (normal Git fetch tracking refs).
- NAS is deployed at `a03bcea2e284e2e6d92f886d4e70a5b1d1805f23`. Real Mac runner job `ab3c895ed715446e8f4aa3957853e4fe` finished **succeeded**; independent health check matched that exact SHA. Prior rollout jobs also succeeded, then live workflow checks identified and fixed the two issues below before delivery.
- Live terminal now receives authenticated nginx owner rather than the fixed port roster name. This handles dashboard `desk` on default roster port `fixhardez`. nginx rejects unsupported owner characters and discards extra client args; real Docker/nginx regression checks covered owner mismatch, forged extra argument, and invalid configured username.
- Bare repo caches now persist `remote.origin.fetch=+refs/heads/*:refs/remotes/origin/*`, so ordinary `git fetch origin main` updates `origin/main`. Regression test failed before the fix and passed afterward. Existing example cache was migrated; its clean task branch was fast-forwarded using the same fetch commands shown in the guide.
- Final verification: complete ai-deck suite passed after Git fix; repository suite passed after integration/identity fix; `make check`, syntax/diff checks, targeted static checks, independent reviews, Docker/browser checks passed. Real NAS authenticated dashboard, /health revision, /deploy/profiles through TLS SSH tunnel, GitHub project clone/status, workspace chat route and websocket terminal cwd all passed. Coding worker verified without deployment environment or runner socket.
- Ready example under login `desk`: workspace `59068453adcb49dc9b8a6e065a6ddbd4`, branch `desk/59068453adcb49dc9b8a6e065a6ddbd4`, repository `FixHarDeZ/centralized-nas-container-management`; clean at deployed revision. Other logins create their own task.
- First-use user actions: GitHub device sign-in + Git author for pushing; Codex sign-in in coding home if using Codex. No real GitHub push was attempted with coding-worker credentials; worker Git operations/push were tested with fixtures, source delivery was pushed from the trusted workstation, and production deployment was exercised through the actual runner.
- Current deployment profile `nas-ai-deck` deploys ai-deck only and accepts the latest GitHub main SHA. Add an operator-managed profile + health check for another stack. Mac must stay awake/online with the user logged in. Team isolation is logical, not a hostile-user sandbox; worker has no Docker socket.
- Rollback source/config archive retained under NAS target `.ai-deck-rollbacks/20260923-coding/`; image tags `ai-deck:pre-coding-20260923` and `ai-deck-nginx:pre-coding-20260923` retained. No volumes deleted. Temporary local UI server and merged feature worktree cleaned up.
- Read `docs/CODING_WALKTHROUGH.md` for the complete Thai workflow and `docs/CODING_DEPLOY.md` for runner/tunnel operations. This closing memory/plan update is documentation only; runtime remains the verified `a03bcea` revision.

## 2026-09-23 — GitHub coding workspaces and Mac deploy runner

- Added opt-in `ai-deck-code` worker with owner-scoped GitHub caches, persistent per-task worktrees/branches, workspace-bound chat/history and terminal sessions, Git status/diff, test/commit prompt shortcuts, and exact-SHA deployment UI.
- Document backend bridges authenticated deployment requests to an independent Mac runner. Runner validates allowed user/profile + current remote main tip, uses a clean checkout, serializes jobs, renders SOPS on the trusted Mac, and verifies the deployed SHA through `/health`.
- Mac LaunchAgents `local.ai-deck.deploy-runner` and `local.ai-deck.deploy-tunnel` installed. Runner listens only on loopback TLS 8792; outgoing SSH exposes `/work/.runner/runner.sock` to document container. Health returns through Mac loopback 18793. Coding worker has no SSH deploy key, age key, runner token, or document share.
- NAS SSH config backed up as `/etc/ssh/sshd_config.ai-deck-backup-20260921`, validated with sshd -t and reloaded. Scoped deploy-account forwarding permits only health TCP destination and remote Unix forwarding; no TCP reverse listener. Setgid socket directory + root:users 0660 socket required on Synology.
- Verified complete stack and repository test suites, coding/document/nginx image builds, non-root worker startup, two task terminal cwd isolation, restart persistence, nginx coding-off/on routes, browser mobile/desktop checks, and live NAS container → SSH socket → TLS Mac profiles request. Independent reviews found no remaining actionable issues.
- Deployment profile `nas-ai-deck` targets only ai-deck on repository main. GitHub device login and Codex coding-home login remain one-time user actions; public clone needs neither. Trusted-team logical isolation only; no Docker daemon in coding worker.
- Usage: `docs/CODING_WALKTHROUGH.md`; operations: `docs/CODING_DEPLOY.md`. Mac must be awake, online and user logged in.
- At this checkpoint code is tested locally; commit/push and NAS application rollout are pending. A subsequent entry records actual delivery result.

## 2026-09-20 — Editable starter prompts

- Added **Edit prompt** to all three welcome cards. Save per-card templates in `localStorage` (`ai-deck.starter-prompts.v1`), shared by Claude/Codex in this browser. No cross-device sync. Selecting a card fills the composer; never sends automatically.
- Accessible modal supports Save, Cancel/Escape and Restore default (save to apply). Rejects blank/oversized prompts; storage failure keeps edits visible. Prompt text stays literal, existing composer draft is preserved while editing.
- Verification: 144 stack tests passed; browser checks cover persistence across reload/provider change, cancel/reset, storage failure, literal text and mobile layout. JavaScript syntax/diff checks and nginx image build passed; desktop/mobile screenshots inspected. Independent review found no concrete correctness issues.
- No deployment. Git delivery follows this entry; unrelated `secrets/vault.sops.yaml` remains excluded.

## Git delivery — 2026-09-20

- Implementation commit `0f1d3c1` pushed to `origin/main`; remote HEAD verified with `git ls-remote`.
- Fresh pre-commit verification: 143 stack tests + 49 relevant repository tests = 192 passed, zero failures/errors/skips. Staged diff checked; no runtime credentials or unrelated vault change included.
- No deployment performed. The web-quota fix still requires a separately authorized NAS deployment.
- `secrets/vault.sops.yaml` remains modified locally from unrelated work and was intentionally left uncommitted.

## ปิดงาน — 2026-09-20

- งานแก้โควตาหน้าเว็บเสร็จในเครื่อง; ผลล่าสุด 143 tests ผ่าน ชุดแก้นี้ยังไม่ได้ deploy/commit/push โดยผู้ช่วย รายละเอียดและขอบเขตอยู่ด้านล่าง
- ขั้นถัดไปเมื่อผู้ใช้สั่ง: deploy ชุดแก้แล้วตรวจตัวเลขของ Claude/Codex บนหน้าเว็บจริง
- กฎปิดงานถาวรอยู่ใน root `CLAUDE.md` และ `AGENTS.md`: เมื่อบอก “จบงาน” ต้องอัปเดต `.notes/daily_log.md` และ `.notes/00_INDEX.md` ของ stack ที่ทำงานเสมอก่อนตอบปิดงาน ไม่ต้องให้ผู้ใช้ย้ำ

## 2026-09-20 — Web quota follow-up fixed locally; not deployed

- User clarified the broken status bar is the web header: Claude percentages stay frozen even during web Chat, and Codex has no header quota.
- Read-only NAS diagnosis: `ai-deck` already running; Claude `desk-status.json` age 325160 seconds (~3d18h). `/api/status?provider=codex` returned the same Claude data, while UI hid it. Terminal-only status snapshots were never updated by web Chat.
- Fix: `chat.py` consumes native Claude `rate_limit_event.rate_limit_info.unifiedWindows` (verified in installed CLI 2.1.276), persists per-window observations in `.claude/desk-chat-status.json`, and emits `quota` SSE events. `/api/status?provider=claude` merges each window's newest Chat/Terminal observation without refreshing stale siblings.
- Codex uses CLI app-server `account/rateLimits/read`, not Claude's file. Read-only live metadata returned 40%/5h and 45%/week at diagnosis; those are observations, not current guarantees. Cache 30s, forced refresh cooldown 3s; no model turn or credentials exposed. Provider UI/API paths and completion notifications stay separate.
- UI refreshes while visible, on return, after turns and on click. Missing/failed data shows Quota pending/unavailable; >20-minute or reset-expired observations show `— stale`, with old reading in tooltip. No invented reset-to-zero. Mobile header clipping fixed and regression-tested.
- Validation: 143 stack tests, browser quota/provider/staleness/390px checks; native arm64 image builds and credential-free offline quota API smoke. Sources/docs in README. Independent read-only code review found no concrete correctness issues. No live model turn, NAS write, restart or deployment performed for this fix. Previous rename work remains documented below.

## 2026-09-20 — AI Deck update (local; not deployed)

- Directory/project/main service/container `ai-deck`; nginx `ai-deck-nginx`; scripts `/opt/ai-deck`. Deploy registry, maintenance scripts, active docs and Homepage updated. Read [MIGRATION.md](../MIGRATION.md) before first deployment.
- Preserve external home `claude-desk_claude_desk_home` (`AI_DECK_HOME_VOLUME` override after inspecting NAS), `CLAUDE_WORK_DIR`, vault `stacks.claude_desk.*`, Unix home, port 5072, DSM proxy and browser preference/draft keys. Startup migrates only stack-owned old hook/status-line commands; repeated starts do not duplicate them.
- `GET /api/auth?provider=codex`: redacted signed_in/signed_out/unknown from `codex login status`, 5-second timeout. UI disables login when signed in, offers status retry when unknown, and rechecks on focus/visibility/every 30 seconds while visible. Resolves the previously ambiguous login button.
- `GET /chat/options?provider=...`: Codex CLI model/list with local cache fallback and 60-second cache; Claude CLI aliases. Response also carries `versions` (`claude`/`codex`/`mimo --version`, probed once per process); Agent dropdown labels show them (`Claude 2.1.287`; deployed 2f61adf 2026-10-02). `POST /chat/send` validates model/effort and passes CLI argv. Changed settings restart idle Claude with the existing session ID. Busy turns are preserved. Browser preferences are separate per provider and apply to the next message.
- Validation: 135 stack tests + 49 related repository tests, no failures/errors/skips. Real Chrome desktop/mobile controls, native arm64 images, offline startup/auth/model-catalog smoke, nginx config, Compose rendering and doc-drift checks passed. Independent review found no concrete correctness issues. No live login, paid turn, NAS deployment or native amd64 build.
- Screenshots: `screenshots/ai-deck-desktop.png`, `screenshots/ai-deck-mobile.png`. Plan: `docs/superpowers/plans/2026-09-19-ai-deck.md`. This entry supersedes naming/login information in the historical entries below.

## 2026-09-19 — Verification result

124/124 tests passed; native Docker build, credential-free container startup,
and nginx config/download HTTP checks passed. Fixed BuildKit-created directory
permissions that prevented uid 1000 from reading startup config. Native amd64 NAS
build/login still pending: Mac's QEMU cross-build aborts in Claude/Bun. Nothing
deployed. Current UI screenshots are in `screenshots/ai-desk-*.png`.

## 2026-09-18 — AI Deck / Codex update (local, not deployed)

- Visible name: **AI Deck**; stack/container/volume names and ports unchanged.
- Claude/Codex selector, ChatGPT device sign-in, revised light/dark workspace UI.
- Chat agents keyed by authenticated user + provider; files/accounts/history lists still shared.
- `codex_backend.py`: Codex exec JSONL, resume/history, errors and process-group cancellation.
- `mimo_backend.py` (2026-09-26, commits `d271445`+`f758b65`, pushed + deployed; UI not yet checked on phone): MiMoCode in Chat. `mimo run --format json -s <ses> -- <text>` per turn, stdin DEVNULL; model error = `error` event with exit 0; history from `~/.local/share/mimocode/mimocode.db` read-only filtered by directory/top-level/non-imported-Claude; `ses_` id regex (shell-typed resume `mimo -s`); model menu read from `mimocode.jsonc` (v2.5-pro/v2.5/v2.6-pro/v2.6-flash), effort low/medium/high → `--variant` (wire-verified; Default = pinned low), quota chip = local monthly token estimate (`tokens_since`, limit env `MIMO_MONTHLY_TOKEN_LIMIT` default 4.1B; real quota only via console cookie ~24h, rejected); Claude quota refreshes expired saved login via `claude auth status` then retries (unproven — verify after an idle night; status 2026-09-26: pushed `6132d53`, NAS runs `a5f975c`); hidden in coding workspaces (no mimo key there).
- Codex CLI 0.155.0 pinned in Dockerfile and supported by `make desk-latest`; Compose amd64 explicit.
- Startup links common skills into `~/.agents/skills` and generates `/work/AGENTS.md`.
- Unique upload temp files; incomplete uploads do not replace originals. Downloads limited to in/out, no symlinks.
- [Review and remaining improvements](ai-desk-review.md); README has sign-in/use steps.
- Workstation: 23 imported Codex skills validated; 48 shared skills retained; no auth profiles copied.

# ai-deck — Index

**Port:** 5072 (nginx, LAN) / 15072 (DSM reverse proxy, HTTPS)
**Status:** live. Reachable at `https://<domain>:15072` and used from the phone (confirmed 2026-09-16 — the RP WebSocket question is settled). Two agents on the desk: `claude` and `mimo` (MiMoCode); `ask` for one-shot questions. Reaching it by raw IP returns DSM's 404 — RP rules match on hostname, and DSM refuses an IP in the hostname field.

---

## What it is

Claude Code reached from a phone browser, for generating pptx/docx/xlsx — not for coding. Design decisions were grilled in one session (2026-09-15); the outcome is the table in root `CLAUDE.md` and `README.md` here.

## Skills

Two sets in `~/.claude/skills` on the desk, both symlinks made by `entrypoint.sh` on every start:

- `/opt/skills/skills/{pptx,docx,xlsx,pdf}` — official, cloned at build (`ARG SKILLS_REF`), bumped by `make desk-latest`.
- `/opt/user-skills/*` — the workstation's own, listed in `skills.list` (31), copied by `make desk-skills` into `ai-deck/skills/` (git-tracked, 2.6 MB) and baked in as the Dockerfile's last `COPY`. Not a bind: measured on the deployed desk, a `./skills` bind is 0700 to uid 1000 through the DSM share ACL and `chmod` on the NAS does not stick — the mount exists and the skills are invisible.

Allowlist, not a mirror: `notebooklm/` alone is 196 MB and carries a live Google session (`data/auth_info.json` + a logged-in Chrome profile), so `scripts/desk_skills.py` refuses any skill holding a credential-shaped file, and `tests/test_skills.py` re-checks the copy. Browser-driven skills, vault/SSH-key skills, and coding-flow skills are out by design; plugin skills (`~/.claude/plugins`) are a different mechanism and not covered.

**Tracker config for `to-prd`/`to-spec`/`to-issues`/`to-tickets`/`triage`** lives in `work/CLAUDE.md` (section "Issue tracker and triage labels", 2026-10-27) instead of `/setup-matt-pocock-skills`, which is not vendored: local md files flat in `out/` (drawer shows top-level files only), `**Status:**`/`**Type:**` lines with canonical label names, edited in place.

Changing a skill means a rebuild, but a cheap one — the `COPY` sits after apt/npm/pip and the `anthropics/skills` clone, so only it and the sanity check re-run. `archify visual-check` cannot run here — no system Chrome in the image.

## Architecture

- `ai-deck` container: Debian bookworm-slim + Node 22 + `@anthropic-ai/claude-code@ARG CLAUDE_VERSION` + LibreOffice `*-nogui` + skills from `anthropics/skills@ARG SKILLS_REF`. One ttyd per person (roster `DESK_USERS=<user>:<port>` in compose): PID 1 = `ttyd -W -m 2 -P 30 tmux new -A -s fixhardez` on 7681, a respawn-looped second on 7684 for `Pookzii`; nginx picks by `$remote_user`. uid 1000. `expose: 7681, 7684`.
- `ai-deck-nginx`: `5072:80`, basic auth everywhere, serves `ui/`, proxies `/ws` + `/token` to ttyd, `/upload/` to upload.py (7682, `client_max_body_size 300m`), `autoindex_format json` on `/files/in/` and `/files/out/` (share mounted ro; `/files/` root itself 404).
- `upload.py` in the desk: stdlib `ThreadingHTTPServer`. `PUT /upload/in/<name>` (.part + `os.replace`; `out/` → 403; drawer sends name minus last extension + `X-Upload-Ext`, joined raw then unquoted once by `safe_name`; nginx `location ^~ /upload/` — plain prefix lost to the static regex → 405 on `.png/.js/.css/.svg`), `DELETE /upload/<dir>/<name>` one file, `DELETE /upload/<dir>/` clears the folder and answers with the count. Only `in`/`out` route; names are one flat segment (no `..`, slashes, dot-files, >200 chars). `WORK_DIR` env (default `/work`) makes it runnable outside the container for tests. Respawned by a loop in entrypoint if it dies; ttyd stays PID 1.
- Same process also serves `/api/`: `GET /api/status` (the rate-limit numbers `statusline.sh` last wrote, plus their `age`), `GET /api/sessions` (newest 30 transcripts in `~/.claude/projects/-work` + `pane_current_command`), `POST /api/resume {"id":<uuid>}` and `POST /api/new`. The two POSTs drive `tmux send-keys`, **not** the page's websocket — keys on the socket land wherever the pane's focus is, which is normally Claude Code's prompt box, so `claude --resume <uuid>` would be typed as a message to read. They refuse with `409 busy:<program>` unless the pane reports a shell; a live Claude Code reports `claude`, not `node`. The id is uuid-matched before it can reach a shell. **`POST /api/quit` is the way back out of that refusal** (a `Quit` button in the sheet): without it `New session` left Claude Code in the pane and every later visit was refused until someone typed in the terminal. Sends **`Escape` then `/exit`** and waits for a shell (~0.9s) — **Ctrl-C twice is what Claude Code prints on screen and was measured not to work through `send-keys`**, while Escape + `/exit` works both idle and mid-turn; a pane that ignores it answers `409 busy:<program>` rather than being assumed dead. Session titles prefer a `summary` record, else the first user message that is not `<`-wrapped bookkeeping (replayed slash commands, tool results); reading is capped at 256 KB/file with `readline(64 KB)`, because one transcript here is 4.6 MB and a single `file-history-snapshot` record can be megabytes.
- "Claude finished" notification: a `Stop` hook (`done-hook.sh`) writes `~/.claude/desk-done.json` and `/api/status` carries it, because the end of a turn is not readable off the websocket (terminal bytes, not events). The toggle lives in the sessions sheet since Safari only grants permission inside a tap; nothing fires while the page is visible, and the first poll after a reload only sets the clock. **Only works while the page is running — iOS suspends a backgrounded PWA, so a locked phone gets nothing.** Telegram from the same hook would survive that but needs a new bot token in the vault; declined for now. **Hooks are the one part of `claude-settings.json` that reaches an existing desk** — `entrypoint.sh` keys them by command string per event rather than `setdefault` (verified: the `Stop` entry landed in a volume that already had `PreToolUse`).
- `chat.py` in the desk (port 7683, nginx `/chat/`): a **second view**, driving a **second Claude Code** over `--input-format stream-json --output-format stream-json` — a documented protocol, not the terminal's screen (ADR 0013). SSE (`GET /chat/events`) + `POST /chat/send|stop|new` + `GET /chat/state`; stdlib only. Translates the agent's events into the few the page renders (text deltas, tool pills, end of turn) so the browser bundle never learns the protocol. **Content blocks carry an `index` and a tool block emits its own start/stop** — without tracking which indexes are text, a tool's stop closed the bubble a text block was still filling and the answer arrived split in two. **Stop is a `control_request` `{"subtype":"interrupt"}`, not a signal**: answered in ~1s, the child survives it. An interrupt returns an *error* result; `terminal_reason` is the only thing telling it from a real failure — `aborted_tools` mid-tool, `aborted_streaming` mid-text, so the `aborted` prefix is the test. The agent spawns on the first message, not at boot (2 GB cap), and carries `--dangerously-skip-permissions` itself because that flag lives in the shell alias. No transcript is kept. **Two agents can be in `/work` at once now** — deliberately not prevented, since `pane_current_command` reads `claude` whenever a session is merely open; the chat header says so instead. Tests use a fake agent speaking the same protocol (`CHAT_COMMAND`), so the suite costs no quota. **`total_cost_usd` is the session running total, not the turn's** (measured 0.0607 → 0.0701 → 0.1049 across three turns), so a turn is charged the difference; `usage` *is* per turn. `POST /chat/new {"id"}` reopens a past conversation with `--resume`, and because **`--resume` replays nothing**, the earlier messages come from `GET /chat/history?id=` reading the transcript jsonl — the same read repaints after a reload, keyed off `session_id` in `/chat/state`, so no transcript is held in memory. **Repainting happens only in the `reset` event handler**, never also in the caller, or the POST reply and the SSE event both paint and the history doubles. The sessions sheet acts on whichever view it was opened over: in chat it never touches tmux, so the "terminal is busy" rule must not apply there (it greyed out every row for the ordinary case of `claude` open in the other view).
- Memory with the chat agent up: container 214 MiB of the 2 GiB cap (the chat child's own RSS is ~250 MB, which double-counts shared pages — the cgroup number is the one that matters). Room for it alongside the terminal's.
- The page opens on **chat** unless `terminal` was the last view chosen (`ai-deck.view` in localStorage).
- SSE needs `proxy_buffering off` **and** `proxy_read_timeout 86400s` **and** a `: ping` every 20s — a stream carrying nothing else looks idle to nginx and to DSM's reverse proxy. Verified from outside the house: held open past 100s through `:15072`, five heartbeats, no disconnect. Container-local passes even when the RP path would not.
- `statusline.sh` additionally writes `~/.claude/desk-status.json` (temp + `mv`; rewritten only on change, otherwise touched) — Claude Code hands the rate-limit numbers to the status line and nowhere else, and the phone layout drops those rows to fit 24 columns, so the header chip is the only place a small screen can see them. `used_percentage` is 0–100; the `utilization` in stream-json is 0–1 — different surfaces, different scales. The chip is two rows (`5h 72% ↻2h6m` / `wk 58% ↻6h16m`); the countdown is computed in the page from `resets_at` so it keeps falling between polls and while the desk is idle, in the same format as `fmt_reset` (`2d` / `2h6m` / `14m`). Under 430px the brand text and the `live` label are hidden to make room — measured at a true 390px in an iframe, since headless Chrome on macOS clamps a window to ~500px. **A render with no limits in it must not be written** (`select(.five_hour != null or .seven_day != null)`): Claude Code has none until the session's first API response, so every `claude` that starts emits one, and writing it destroyed the last reading and blanked the chip exactly when the desk was opened.
- **Nothing in the container can update itself** — both agents are npm globals owned by root, the container is uid 1000 (`touch /usr/local/lib/node_modules` → Permission denied), and a self-update would be lost on the next deploy anyway; watchtower cannot help a locally built image. `make desk-latest` (`scripts/desk_latest.py`, `ARGS=-n` to only report) reads npm's `latest` dist-tag for both agents plus `anthropics/skills@main` and rewrites the pins (a pin may repeat per compose service — desk + coding worker — values must match, all are rewritten). **Since 2026-10-01 the Makefile target then auto-runs `deploy.sh -s ai-deck -y`, commits only `ai-deck/Dockerfile` + `ai-deck/docker-compose.yml`, and `git push`** (chained `&&`: failed deploy = no commit; `ARGS=-n` or no pin diff = skip). **`MIMO_CODE_VERSION` lives in the `Dockerfile`, not compose** — compose only passes `CLAUDE_VERSION` and `SKILLS_REF`. Not `@latest` in the Dockerfile: the `npm install -g` layer is cached by command string, so without a cache-bust arg a rebuild silently reinstalls the old version, and a TUI-breaking release would leave no way to roll back from a phone.
- `ui/` assets are served `no-cache` (only `vendor/` and `fonts/` keep `max-age=604800`): the previous blanket week-long cache meant a deployed UI fix never reached the home-screen PWA, which reads as "still broken".
- Three copy paths, one handler: xterm selection at a shell, tmux buffer from Claude Code (`set-clipboard on`), and MiMoCode's own DCS-wrapped OSC 52 (`allow-passthrough on` — off by default in tmux 3.3, and the copy vanishes silently without it). MiMoCode copies on mouse-up, no key.
- Clipboard out of the desk needs both halves: `set-clipboard on` (tmux.conf) so tmux forwards Claude Code's `load-buffer -w` as OSC 52, and `term.parser.registerOscHandler(52, ...)` in `ui/app.js` because xterm.js does not handle OSC 52 itself. tmux 3.3a sends the empty-kind form `ESC]52;;<b64>`. Inside Claude Code `term.getSelection()` is always empty — mouse tracking means the terminal never owns the selection.
- `ui/`: own page (xterm.js vendored) that speaks ttyd's ws protocol. Key bar for the keys iOS lacks. Files drawer over `/files/`. PWA.
- `mimo` = MiMoCode (`@mimo-ai/cli`, `ARG MIMO_CODE_VERSION`), the agent harness on our mimo endpoint. Config `mimocode.jsonc` ships in the image and `entrypoint.sh` substitutes the key into `~/.config/mimocode/mimocode.jsonc` on every start (the only path it reads). Comments must be `//` — an unknown key fails schema validation and kills every session. `reasoningEffort: low` verified on the wire for this fork, `disabled_providers: ["xiaomi"]` hides the uncredentialed built-in catalog (`only_configured_models` alone does not — it scopes our own provider); it ignores `limit.output` and sends `max_tokens: 128000` itself. Permissions skipped by `MIMOCODE_DANGEROUSLY_SKIP_PERMISSIONS=1` in the alias (the flag form lands before the subcommand and only prints help), which also clears `CLAUDE_CODE_OAUTH_TOKEN` (its first-run auth offers to import Claude Code credentials). In this stack, not a `mimo-desk` of its own: a second desk (or a second tmux window) already runs it side by side, so a split would only duplicate nginx, `.htpasswd`, a DSM RP entry and the share.
- `ask.py` → `/usr/local/bin/ask` in the image (named `ask`, since `mimo` is MiMoCode's binary): one prompt, one answer on stdout (stdlib urllib, no `openai` package). argv and/or stdin; seconds counter on stderr; no `max_tokens`, `reasoning_effort=low`, `MIMO_ASK_TIMEOUT_SECONDS` (300) deadline, no streaming, no retry. **Not an agent** — mimo driving Claude Code's loop was probed 2026-09-15 and rejected on latency (~28s for a context-free tool call; the endpoint does support `tool_calls` and `max_tokens`), not on capability.

## File map

| File | Role |
|---|---|
| `workspaces.py` bundle methods / `workspace_api.py` `_bundle_route` | Local bundle: `import_bundle`/`update_bundle`/`export_bundle`; `PUT /projects/bundle`, `GET /projects/export` |
| `../scripts/desk-sync` | Mac CLI up/down/status (Keychain password, state `.git/desk-sync`) |
| `tests/test_workspace_bundles.py`, `tests/test_desk_sync.py`, `tests/bundle_harness.html` | bundle store/API, desk-sync end-to-end behind fake nginx, browser UI |
| `Dockerfile` | image; pins CLAUDE_VERSION / SKILLS_REF / TTYD_VERSION(+sha256) / **MIMO_CODE_VERSION (only here — compose does not pass it)** / RTK_VERSION(+sha256); build-time asserts soffice/claude/pptxgenjs/python libs. Bump with `make desk-latest` from the repo root |
| `entrypoint.sh` | mkdir in/out, symlink skills into home volume, copy `work/CLAUDE.md`, merge `claude-settings.json` hooks into `~/.claude/settings.json`, append prompt to `~/.bashrc`, spawn one ttyd per `DESK_USERS` entry (first one exec'd as PID 1) |
| `chat.py` | the chat view's backend: SSE + POST, drives a second Claude Code over stream-json (ADR 0013); `CHAT_COMMAND`/`CHAT_CWD`/`CHAT_PORT` make it runnable outside the container |
| `ui/stream.js` | how an answer fills in: deltas into the last paragraph's text node, one commit per frame, an `IntersectionObserver` for "is the reader at the bottom". Separate from `app.js` so `tests/stream_harness.html` can drive it in headless Chrome with no agent behind it |
| `upload.py` | PUT/DELETE/clear receiver behind the drawer (see architecture); `/api/` drives the caller's tmux session via `X-Desk-User` → `target_for()`; `WORK_DIR=/tmp/x python3 upload.py` to exercise it locally |
| `claude-settings.json` | Claude Code settings template: `PreToolUse Bash → rtk hook claude` (rtk binary pinned in Dockerfile `RTK_VERSION`/`RTK_SHA256`) + `statusLine` → `/opt/ai-deck/statusline.sh`; `_`-prefixed keys are comments and are skipped by the merge |
| `done-hook.sh` | `Stop` hook → `~/.claude/desk-done.json` (epoch + session id), so the page can notify when a turn ends; jq + date only, always exits 0 |
| `statusline.sh` | status line vendored from the workstation (`~/.claude/statusline-script.sh`) minus the Jira segment and the perl `dwidth` helper; sizes itself from `COLUMNS` each render (bar = cols − 43, cap 36; < 8 → phone layout: no bars, no budget breakdown, 24 cols; ` ⚠ wall -17m` dropped when its ~12 extra cells do not fit). `STATUSLINE_BAR_W` overrides, compose does not set it |
| `tmux.conf` | `escape-time 10`, `status off`, `mouse off`, `window-size latest` (two clients per desk must not clamp the wide one), login shell in /work |
| `profile.sh` | `/etc/profile.d`: alias `claude` → `--dangerously-skip-permissions`, `r` = `--continue`, banner |
| `docker-compose.yml` | two built services; `claude_desk_home` volume; `${CLAUDE_WORK_DIR}` bind (desk `/work`, nginx `/files` ro); `DESK_USERS` roster; `mem_limit: 3g` (two Claude Code TUIs + chat.py's child); watchtower off on both |
| `nginx/nginx.conf` | see architecture; `map $remote_user $desk_port` + `resolver 127.0.0.11` route /ws and /token per person, `X-Desk-User` on /api/; `.htpasswd` gitignored |
| `nginx/Dockerfile` | `nginx:alpine` + `COPY ui/` — dir binds from the project dir are ACL-blocked for the worker uid |
| `.dockerignore` | keeps `.env`/`.htpasswd`/notes out of both build contexts |
| `secrets.manifest.yaml` | `CLAUDE_CODE_OAUTH_TOKEN`, `DASHBOARD_BASIC_AUTH_*`, literal `CLAUDE_WORK_DIR` |
| `ui/index.html` `style.css` `app.js` | the page; `?demo=1&mobile=1[&drawer=in|out][&theme=dark|light]` = design preview with no server |
| `ui/vendor/` | xterm 5.3.0, fit 0.8.0, web-links 0.9.0 (unpkg), `LICENSE.ttyd-wrapper` |
| `ui/fonts/` | Inter 4.1 Regular/SemiBold, JetBrains Mono 2.304 Regular/Bold (woff2) |
| `work/CLAUDE.md` | rules Claude sees inside `/work` (in/ read-only, out/ naming, render-and-look for decks) |

## .env

| Var | Source |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | `stacks.claude_desk.oauth_token` — **placeholder `REPLACE_ME_run_claude_setup-token` until the user runs `claude setup-token`** |
| `DASHBOARD_BASIC_AUTH_USER` / `_PASSWORD` | `stacks.claude_desk.dashboard.*` (user `desk`, 28-char random) → `nginx/.htpasswd` |
| `CLAUDE_WORK_DIR` | literal `/volume2/claude-work` |

## Gotchas

- **Bare cache + `extensions.worktreeConfig`:** `core.bare=true` in the shared config then applies to every task worktree (`must be run in a work tree`). `_enable_worktree_config` moves it into the cache's `config.worktree`. Verified on bookworm git 2.39 and Apple git 2.50.
- **Bundles:** `git bundle verify -q` hides the "lacks these prerequisite commits" text (needed for 409); `-C <cache>` makes relative bundle paths resolve against the cache. First import needs `HEAD` in the bundle (`--branches HEAD`) or the base falls back to main/master.
- **Do not `compose up` before the DSM shared folder `claude-work` exists** — docker creates a plain root dir at the bind path and DSM then refuses to create a share of that name.
- **Verified in this container (2026-09-15):** a tmux pane forced to `-x 47`, an isolated `HOME` with a dumping `statusLine`, and the child saw `COLUMNS=47`/`LINES=30`. The stdin JSON has no width field at all (`context_window cost cwd effort exceeds_200k_tokens fast_mode model output_style scratchpad_dir session_id thinking transcript_path version workspace`), so `COLUMNS` is the only route. Probing needs `hasCompletedOnboarding`, `bypassPermissionsModeAccepted` and a trusted project in `$HOME/.claude.json` or claude exits at a prompt before rendering anything.
- **`tput cols`/`stty` see nothing from a status-line script** — Claude Code captures the output instead of attaching a terminal — but it exports `COLUMNS` (and `LINES`) before each run ([docs](https://code.claude.com/docs/en/statusline)). That is the only way to size rows, and it must be read per render: the first cut pinned `STATUSLINE_BAR_W=0` in compose for the phone and the bars then vanished on a laptop too.
- **A named volume is seeded from the image only while it is empty.** `/home/claude` is `claude_desk_home`, so anything COPYed under it in the Dockerfile appears on a fresh volume and never on an existing deploy. Files that must reach a running desk go to `/opt/ai-deck/` and are referenced by path (`statusline.sh`) or copied by `entrypoint.sh` (`work/CLAUDE.md`, skills symlinks).
- **The settings merge is one-way, by design.** `cur.setdefault(k, v)` means a template key lands once; editing `claude-settings.json` afterwards does *not* change a desk that already has that key (hooks are keyed by command string and do get added). To change a value on a live desk, edit `~/.claude/settings.json` there or delete the key first. Hence the script body lives in the image and the settings key is only a stable path.
- Claude Code refuses `--dangerously-skip-permissions` as root → `user: 1000:100` + `useradd -u 1000 -g 100` in the image.
- **Synology share ACL, not mode bits, decides access.** `claude-work` came as `drwxrwxrwx+` with ACL entries only for `group:administrators` and one user → uid 1000 *and* uid 1026 (share owner, admin via supplementary gid 101 over SSH) both got `Permission denied` inside a container (`mkdir: cannot create directory '/work'` — looks like a missing mount, is an ACL traverse denial). Fixed once with `synoacltool -add /volume2/claude-work group:users:allow:rwxpdDaARWc--:fd--` (sudo password needed; `sudo -n` only covers docker) and the container runs with gid 100. Re-do the ACL if the share is ever recreated.
- **Never bind-mount a directory from `/volume2/docker/<stack>` into a non-root process.** The project tree carries the `docker` share's ACL; uid 1000 got `Permission denied` on `./work`, and nginx's worker served 403 for the whole `./ui` bind. File binds are fine (read by root before privilege drop). Bake dirs into the image instead.
- **`tar | ssh` upload lands every file as 0700.** Anything COPYed into an image and read by a non-root uid needs `COPY --chmod=0644` (tmux.conf was silently ignored → status bar on, escape-time 500) or a `RUN chmod -R a+rX` (nginx html dir served 403). Bind-mounted single files are read as root, which is why other stacks never hit this.
- **DSM Reverse Proxy: "WebSocket" lives under the rule's *Custom Header* tab (Create → WebSocket)**, not the General tab. Without it the generated block has no `Upgrade`/`Connection` headers and `/ws` returns a DSM 404 page while `/` and `/token` work. Check with `sudo grep -A30 'listen 15072' /etc/nginx/sites-enabled/server.ReverseProxy.conf` — look for `proxy_set_header Upgrade`. The block also has `proxy_read_timeout 60`; ttyd's `-P 30` ping keeps the socket alive through it.
- **Clearing a folder is permanent.** The share has a recycle bin, but DSM implements that in the file services — `os.unlink` from a container never touches `#recycle`. Hence the two-tap arm on the Clear button.
- **`[hidden]` does nothing on an element the stylesheet gives a `display`.** `.clear-btn` is `display: inline-flex`, which outranks the UA's `[hidden] { display: none }`, so the button stayed on screen for an empty folder until an explicit `.clear-btn[hidden] { display: none }` was added. Any future `hidden` toggle in this page needs the same.
- **The old traversal test proved nginx, not the app**: nginx decodes `%2F` and resolves `..` before matching locations, so `/upload/..%2Fetc%2Fx` became `/etc/x`, missed `location /upload/` and got 405 from `location /` — the request never reached `upload.py`. Test the app on 7682 directly (`WORK_DIR=… python3 upload.py` locally, or `docker exec ai-deck curl 127.0.0.1:7682/...`). Done for the current routing: 13 cases including `..%2F`, `..%5C`, dot-files, extra path segments, unknown folder, and clear-skips-dirs.
- **Theme lives in two places that must agree**: CSS `[data-theme="dark"|"light"]` blocks in `style.css` and the `THEMES` table in `app.js`. xterm paints from its own palette, so a CSS-only change leaves the terminal on the old colours. After swapping it, `term.refresh(0, term.rows - 1)` is required — a bare `term.options.theme = ...` only affects rows written afterwards (verified: without it, rows drawn under light stay dark-on-dark).
- Light mode inverts the ANSI "bright" end: `brightWhite` is the **darkest** colour there, because programs use bright for emphasis and `#fff` on white is invisible.
- **Headless Chrome reports `prefers-color-scheme: light`**, so screenshots need an explicit `?theme=dark` now that the page follows the system — otherwise the "dark" screenshots come out light.
- `PS1` cannot be set from `/etc/profile.d` — Debian's skel `~/.bashrc` overrides it later; entrypoint appends the prompt to `~/.bashrc` once.
- `claude` in the shell is an alias; `command claude` for the bare binary.
- ttyd ≥ 1.7 is read-only without `-W`.
- The ws URL in `app.js` is built relative to the page path, so the page works under a subpath too.
- Headless Chrome on macOS clamps window width to ~500 px — a 390 px screenshot is a crop, not a layout bug. Verify phone layout on the phone.
- `?demo=1` short-circuits `sendInput` to echo locally; never ship a page with that default on.
- Test suite: `tests/test_manifest_schema.py` needs `jsonschema` in the venv (missing on this Mac) — `pytest --ignore` it; 39 others pass. The stack's own tests are `python3 -m pytest ai-deck/tests -q` (23) — `conftest.py` puts the stack root on `sys.path` because `upload.py` is not in a package.

- **Headless Chrome runs one frame and stops.** A chained `requestAnimationFrame` never gets past the first step there, which is why `tests/stream_harness.html` drives frames from a timer and why `app.js` passes `stream.js` a timer in demo mode. The live page always uses real frames.
- **A replay and the live stream overlap by design.** `chat.py` subscribes a reconnecting page *before* it replays, so some events arrive twice; the page drops anything with a `seq` it has already applied. Removing that dedup duplicates a bubble on every reconnect.
- **A page that has applied nothing is new, not behind.** `since(0)` returns a snapshot rather than the ring: replaying from the first event would redraw every past turn of the process on top of the transcript the page reads.
- **The snapshot must carry only what the transcript lacks** — the half-said answer and the tools still running. Claude Code writes a message when it completes, so anything finished is already in the file and sending it again draws it twice.

## Verification status

- [x] Local bundle (2026-10-01): ai-deck suite 304+ passed, bundle store tests pass on bookworm git, nginx -t ok, root suite 63 passed. [x] NAS round trip via :15072 with 304 MB bundle (39 s).
- [x] `make check` exit 0, `make secrets` wrote `.env`, `.htpasswd` generated
- [x] `docker compose config` valid; `nginx -t` only fails on upstream DNS outside compose
- [x] UI mockup screenshots: `screenshots/ai-deck-{phone,files,desktop}.png`
- [x] image builds on NAS (after moving `ENV NODE_PATH` above the build assert)
- [x] shared folder `claude-work` on volume2 + ACL for `group:users`; token in vault
- [x] DSM RP 15072 reaches nginx (401 → 200 with auth, `/files/` JSON) — **websocket 404 until the Custom Header → WebSocket entry is added**
- [x] `claude -p` inside the container authenticates with the vault token (`DESK_OK`)
- [x] ttyd session via raw ws client on the NAS spawns tmux `main`, banner + shell in `/work`
- [x] upload path on the NAS: 3 MB PUT → byte-identical in `in/`, traversal name → 400, `/files/in/` JSON lists it, GET returns it, DELETE → 204
- [ ] end-to-end from phone: key bar, `claude` interactive, drawer upload/download, status line fits without wrapping

## Change log
- **2026-09-17** — chat: the answer is no longer rebuilt per token (`ui/stream.js`), the stream is numbered and a page that dropped it catches up (replay ≤4000 events, snapshot past that), a reloaded page asks from zero, jump-to-latest, ✓/✕ on tool pills, `:focus-visible` + `prefers-reduced-motion`, composer drafts, and a failure says its `terminal_reason` and offers the message back. Harvested from `.notes/relay-spec-harvest.md` §A1–A8

- **2026-09-16** — chat view: second Claude Code over stream-json behind SSE (`chat.py`, ADR 0013)
- **2026-10-01** — `make desk-latest` now deploys + commits + pushes; bumped Claude Code 2.1.286 / Codex 0.159.3 (deployed, `17ba5e3`, Makefile `3239bd0`)
- **2026-09-24** — `make desk-latest` fixed for the duplicated `CLAUDE_VERSION` pin; Projects dialog base branch defaults to `main` (uncommitted, not deployed; pins still old)
- **2026-09-16** — `make desk-latest` bumps the pins from upstream (Claude Code → 2.1.273); fixed a limitless status-line render blanking the rate-limit chip
- **2026-09-16** — sessions sheet (`/api/sessions` + `/api/resume` via `tmux send-keys`), a rate-limit chip in the header (`statusline.sh` → `desk-status.json` → `/api/status`), and an in-page "Claude finished" notification (`Stop` hook → `desk-done.json`); first tests for the stack at `ai-deck/tests/`
- **2026-09-15** — status line sizes itself from `COLUMNS` per render (fix: pinned env gave a laptop the phone layout)
- **2026-09-15** — status line vendored from the workstation (`statusline.sh`)
- **2026-09-15** — Clear in/ and Clear out/ in the drawer; file API becomes `/upload/<dir>/[name]`
- **2026-09-15** — dark/light theme toggle (header sun/moon, follows the system until first tap)
- **2026-09-15** — drawer gets in/ tab with upload (+delete) and ⬇ on out/; `upload.py` + `/upload/` + `/files/{in,out}/`
- **2026-09-15** — rtk 0.49.0 added (binary + settings merge in entrypoint); Headroom deliberately not added (2 GB ML install, would be a proxy sidecar — see daily_log)
- **2026-09-15** — stack created (Dockerfile, compose, nginx, UI, docs, vault keys, deploy.sh `ALL_STACKS`, homepage tile, root README/CLAUDE.md rows)

- **`COMPOSE_PROFILES: coding` เป็น literal ใน `secrets.manifest.yaml`** (23/09) — ไม่มี = `deploy.sh` ทิ้ง coding worker แล้ว Open Terminal (`?coding=1`) วน reconnect ไม่จบ. ห้ามลบ.
