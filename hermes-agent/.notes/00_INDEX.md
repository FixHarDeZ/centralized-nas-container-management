# hermes-agent Stack — Index

**สร้าง:** 2026-05-24  
**Port:** 5063 (external Nginx basic auth) → 9119 (dashboard internal)  
**Status:** **2026-12-18 (2) 🛠 LIVE `da4b4dc8` (no restart, no open job, gate 905 passed): Fix «ตอนหาคลิปมาได้แล้วถ้าช่วงคลีนมากกว่า 5 วิสามารถทำได้เลยไม่ต้องมาถาม confirm» → 🎬 sum of unique clean seconds over 5 and under 15 = build the short clip at that length, no question** (`windows.py` last line USABLE ≥15 / SHORT >5 / STOP ≤5; `askgate` kind `short` refuses a clarify quoting >5 clean s unless his order named a length; docs: SKILL.md Length, gameplay-pitfalls §Footage, product-footage, footage-sourcing; sourcing loop ≤3 sources unchanged; <10 s clip = length in deliver --notes). `gameplay-clips/SKILL.md` = 30719 / 30720 B budget: next rule there must move text to references. Watch: first SHORT build, first `short` refusal. Still open: proposals 1/2/4 + proposal 3 (≤5 s / blocked → presenter). Before that: **2026-12-18 🔎 review 12-17 13:55 → 12-18 07:32 (7 jobs, read-only, live still `a916e79b`, no open job): YouTube `not a bot` on the video download is per-request random (NAS repro 2/6 blocked, `--js-runtimes node` no help); since 12-16 it hit 6 🎬 jobs, each one failed call never retried → source dropped or Fix asked; garmin-hrm200-1 waited 5 h 20 min on a 01:35 clarify (a retry got both files at 06:53, then 0.0 s clean anyway). Proposals NOT built: `ytget.py` retry wrapper, `wait` refusal until retried + ask only after `windows.py`, (asked Fix) product film blocked → presenter board without asking, `size --unknown` refused when the title has a size. Next: Fix picks.** Before that: **2026-12-17 (6) 🛠 LIVE `a916e79b` (no restart, no open job): a phone/tablet case spec must state its outline as a fraction in words** (`shotbuild.outline_problems` in `shots`; caspace iPhone Duo case gen 1 too tall = one re-gen; replay: all 5 device-case jobs would be refused, PC-case/ซอง titles pass). Watch: first refusal. **Closed 12-17 ~20:00: live = repo, no open job; next = `/hermes-clip-review`.** Before that: **2026-12-17 (5) 🛠 LIVE `a14cc561` (no restart, container 900 passed, no open job): a product held in both hands is never turned to its back on camera** (`liftrule.flip_why`/`flip_board_why` in `shots` + `board --check`, `FLIP_OK=1`; acer-predator-atlas: Flow tumbled the handheld and pasted the back photo upright, ~3 gens; one-hand turns pass; back = photo sticker in post; replay 56 jobs → only acer refused). Watch: first refusal. Before that: **2026-12-17 (4) ✅ LIVE `e91bc629` (no restart, no open job): Fix: no Lite button on a board with a shot over 8 s (2 buttons 📝/🤖 Omni; 8 s boards keep 4); Haiku as the main model is ON PURPOSE (21/27 sessions) — not a review finding.** Before that: **2026-12-17 (3) 🔧 LIVE `52d04a69` (no restart, container 889 passed, no open job): 3 of the (2) fixes corrected after a replay on the real jobs (+ a size range must reach the longest side: balance bike seat 32-40 cm no longer = min 32; both tool headlines replayed = `left out`)** — headline vision also runs when the hue covers < half the ref or boxes < half the frames (adjwrench/hammer hue = the blue grip only; real vision call boxed both tools under the headline); monitor titles with only `220Hz`/`IPS`/`2K` count as screens (asus/lenovo 27" → 59.8); heartbeat no-tile at 22 min and a note only (5 id-less shots rendered in 10-20 min; no "ลองใหม่" = no double spend). Watch: daily_log 12-17 (3). Before that: **2026-12-17 (2) 🛠 LIVE `ea236493` (synced ~15:25, container 888 passed, plugin clip-vision-gate 0.6.0, gateway restarted 15:30, no open job): all 7 proposals of the 12-17 🔎 built, one commit each.** Board question prices the board's real seconds (Lite kept, reads `Lite ช็อตละ 8 วิ` on a longer board; `new` opens it on Omni 360p); `pack --shot` re-sends changed refs + `pack --ref IMG`; plugin gates under a hard wall clock (5 s) + turn gate waits out Hermes' timeout block (`retry`); vision product boxes for no-hue refs + `graphics_layer --check` refuses a headline on the product + `deliver` refuses notes that call a drawn headline skipped; bitrate flag only on Telegram files; `size` reads a screen's diagonal (→ width) and keeps an S–XL range (`min_cm`); `flow-driver/scripts/flow_settings.py --seconds N` (checked live 8→10→8, 0 cr) + heartbeat no-tile line (no `edit-id` 12 min after a 🤖 submit). Asked Fix: drop Lite on >8 s boards? Haiku on purpose? Watch list: daily_log 12-17 (2). Earlier: **2026-12-17 🔎 review 12-15 13:00 → 12-17 12:28 (35 jobs, 26 Flow + 6 🎬 delivered, 3 cancelled; Fix approved every Flow shot first look). **LIVE `9375a1c7`** (synced 13:58, container 874 passed, no open job, no restart): IU's 12 live edits + `motion_scan.py` ported into references (routers reset to budget), docs only.** Findings: board question always prices n × 8 s (4 orders of 9–10 s; pliers takeover, adjwrench ran Omni 720p 30 cr); `pack --shot` never re-sends changed refs (cuktech); plugin `pre_tool_call` 30 s timeout fails CLOSED for ~1 min (screw 12-16 09:03, insta360 12-17 07:41); headline shipped on the product while notes said skipped (adjwrench, hammer); IU `sed`-edited `MIN_KBPS` live on samsung-g31h then restored; scale gate reads a monitor's diagonal / an S–XL range as the size (≥2 false flags); classy-denim 16 cr (lost 🤖 render); 21/27 sessions on Haiku (asked Fix). 7 proposals NOT built (daily_log 12-17 🔎). Watch items closed: AI upscale 7/7 (24–30 min), 🤖 360p+Flow upscale 10/10, heavy-log `chrome`, pill/sub notes, turn gate at board tap. Still open: FORCED sticker, `wait` refusal, Chrome >35 min. Next: Fix picks proposals. Review mark 12-17 13:55, NAS scratch removed. Earlier: **2026-12-16 LIVE `48f1eb99` (no restart, container 874 passed): one launcher for Flow's Chrome, `flow-driver/scripts/flow_chrome.py up|down|status`.** Chrome was never OOM-killed; the surprise death = a start from `execute_code`, killed with its idle kernel (~35 min). `up` = PPID 1, no tokens in its env; `down` also stops leftover `browser_harness.daemon`; `heavylock` runs `down --for-post` before every post build (kept only while a 🤖 shot renders). Obscura rejected (no video, no downloads, fake identity vs reCAPTCHA). Checked on the NAS: up / reuse / down clean. Watch: `chrome` in the next heavy-log `start` row, IU's first own `up`, a Chrome older than 35 min. A fresh `up` keeps only the project tab (10 restored ones closed on the first run), a running Chrome keeps its tabs. Closed 12-16 ~00:45: live = repo, no open job. **2026-12-15 (6) LIVE `b86e475f` (no restart, container 845 passed): after the board tap the job runs on by itself.** The turn gate no longer trips on Hermes' `session_meta` row (it hid every first-turn stop), Chrome down on :9222 = start it, `clipjob.py wait` refuses "ทำต่อไหม" while it is IU's move. Watch: next 🤖 board tap in `agent.log` (the gate has not fired live since the fix). **Closed 2026-12-15 ~13:25: live = repo, nothing waits for a sync; `yuedpao-xmas-tee-2` was still open at the review step; next = `/hermes-clip-review`.** Closed by Fix: Shopee takes the 720p files; phone Flow has `720p Upscaled` only with Gemini AI Pro. Earlier: **2026-12-15 (5) LIVE `e663b4f1` (no open job, no restart, container 835 passed): Veo Lite was taken off the menu at 11:20 and put back ~12:00 on Fix's word, as it was before: 4 buttons 📝/🤖 x Omni 360p / Lite, 🤖 default Lite, 📝 default Omni 360p, Lite contact-move gates on.** Why it stays: the only other model when Omni is refused on policy. IU's live edits of 12-15 stay ported. Do not propose removing Lite again. **Closed 2026-12-15 ~12:35: live = repo, nothing waits for a sync; next = `/hermes-clip-review`, the Watch items of (3) below are still open.** **2026-12-15 (3) LIVE `bc1ef3af` (synced 07:03, container 835 passed, no open job, no restart): AI upscaler for Fix's raw 360p files (live smoke 30 frames 3.9 min, 7.7 s/frame, 501 MB, nice 19 / oom 1000) + no free spot for a graphic / pill / sub = put it in, never ask Fix or offer a regen (autogfx `forced_sticker`, product_build + family-sub flags → notes, house rule).** Watch: first 📝 360p job's AI run, first `FORCED sticker`. **Closed 2026-12-15 ~07:15, no open job, nothing waits for a sync.** **2026-12-14 (14)-(16) live skills `ed95724e`, nothing waits for a sync; `send_clip.py` refuses a file under 540p (Shopee does too) and `post_presenter.py` scales a raw 360p scene itself; CapCut is out of the flow (pack asks for Flow's free `720p Upscaled`, else the raw 360p); `ingest` also drops frames an export shows twice (`adtail.clean`, `copies_cut`); `flow_upscale.py` brings the clip tab to the front (hidden tab = menu never opens).** **2026-12-14 (10) 🛠 live `0d2a930a`, plugin clip-vision-gate 0.5.0, restarted 20:58, no open job: all 7 proposals of (8)/(9) built.** A Flow job asks Fix once (board = approve + 📝/🤖); mode/length from his order, model follows who runs Flow (📝 Omni 360p, 🤖 Lite), photo never stops a job, ASR notes settled in code, `ingest` cuts the CapCut ad, cover hero from a raw shot, settled `clarify` refused by the plugin (`scripts/askgate.py`). **(11) live `ea416a6b`: board = 4 buttons (📝/🤖 x Omni 360p/Lite), change typed behind ✏️ Other; first real job `cear-leather-car` ran on one board tap, 21:06 order → 21:26 delivered; its CapCut card was missed (sound track stops early), fixed.** **(12) live `8fa5499f`: `board` refuses a 🧑 line outside 76–92 chars per 8 s and a face that is not the clip's; 🤖 Omni 360p prints its own free 720p upscale step; `ad_cut` proven on `shopee-i7-14700`.** Next = `/hermes-clip-review` from the 20:15 mark; watch board rewrites, the 4 buttons, a typed change, first 🤖 360p job. Before that: **(8) 🔎 review 13:51 → 20:10.** Fix's standing 📝 way: Omni 360p → CapCut 720p → the ad tail is cut (by hand that day; in `ingest` since (10)). Fix: too many confirm gates, photo gate blocks him. Measured 12-01 → 12-14: 182 clarify calls, 616 min; voice/sub flags 20 of 21 answers = "ส่งเลย"; ad card as reference worked 2/2; he runs 360p on every clip. 7 proposals → built in (10). Before that: **Closed 2026-12-14, live `d6bb58cc`, no open job.** **2026-12-14 (7) 🛠 Omni 360p built + live (`d6bb58cc`):** `--model omni360` per job / shot, 1 cr/s (8 s = 8, Lite 10, Omni 720p 24) + Flow's free 720p upscale (`flow-driver/scripts/flow_upscale.py`); the board's model question has 3 buttons, (แนะนำ) on 360p for plain products, Lite for keys / screens / labels, Omni 720p for rigid ones, unanswered = Lite. Same-day credit balance bug fixed (line = 761, panel read 12-14). Not seen yet: a real 360p job, the upscale wait on a fresh clip, clothes / bags at 360p (daily_log 12-14 (5)-(7)). Earlier closed 2026-12-14 at `b7f6079a`, no open job, review mark 12-14 13:51, watch list at the end of daily_log 12-14 (4). 2026-12-14 (4) 🛠 — **Fix can take a 🤖 job over mid-run** (`production JOB prompt` + `pack`; `ingest` takes his file for a shot in IU's Flow) + **laptop lid rule** (open from first to last frame, `LID_OK=1`), **LIVE 12-14 12:52, `b7f6079a`**, together with (3); first real auto-continue / hand-over still to be seen. Old clips / covers are NOT redone (Fix 12-14); Omni-for-laptops open, judge on the first open-lid laptop clip. Earlier 2026-12-14 (3) 🛠 — **turn gate** (`turngate.py` + plugin clip-vision-gate 0.4.0 `on_session_end`: an approved 🧑/📦/✋ job continues by itself, no "ต่อ"), fallback Gemini → mimo → Haiku last, `tool_use_enforcement: true`, `clarify_timeout: 1800` — live 12-14 12:52. Earlier 2026-12-14 🛠 — **lift rule** (`scripts/liftrule.py`: no หยิบขึ้น off a spot with more of the same product in the set; board + shots.json; 3 of 4 laptop takes left a laptop behind) built, live 12-14 12:52. Same state: cover gate etc. built + tested (cover gate in `deliver`, whole-face posters with inset slots, blind `partcheck.py` in `idcheck` + `--parts-ok`, thickness ≠ size, chest height refused), live 12-14 12:52. Earlier 2026-12-13 🔎 — review 12-12 → 12-13 + Fix's cover complaint **confirmed: 11/75 covers since 12-06 are not the poster** (7 old `make_cover.py`, 3 bare frames, 1 box art; all from sessions that never opened `poster-cover.md`; `deliver` has no cover gate); 10 posters cut the presenter's head at the eyes; idcheck passed a wrong phone (standout take 1); `parse_size` reads "บาง 1.0 มม." as the size (3/3 phone cases → 92-135× noise); 5/5 hand-held prompts say "chest height" = the sub band. Proven: look_check + male chip (7/7 match), 🔢 taps. Proposals: daily_log 12-13; live still `b0666f3`; `rayban-rw4011` was open at review. Earlier 2026-12-12 (2) 🛠 — **Closed 12-12, live `b0666f3`** (= repo, no open job, scratch removed, review mark set). Pending: first job under `look_check` / male chip+look / 🔢 tap / `--held` re-read; proposal chipcheck-before-🤖-submit not built; aiiz/airnub regen offered, no answer. Proposals 1-4 + character mismatch built, first live `bc5714d` (no open job at sync; container 596 passed) (daily_log 12-12 (2)): `rendered_model` ~8 s on a Lite plan = Lite (5 📝 job JSONs corrected to 10 cr, backups `jobs-bak-20261212`, clip-log untouched); 🔢 tries buttons removed then **restored on Fix's word** (same day); scale jump = level held 3 frames; 🧑 subs: `autogfx boxes --held` vision re-read on a hue leak + `subclear` counts a held 0.3-0.5 box under her face (toolbag 2/3 moved, polo/backpack unchanged); `look_check` — 🧑 prompt must carry the recorded look from `characters/female.txt` (NEW, 16 women) / `male.txt` (ภูมิ rewritten); men get chip + look again (keem "ไม่แนบ chip" lesson retired in pick output + flow-state note). Unproven: male chip on Lite, aiiz chip attach (no chipcheck gate before 🤖 submit = next proposal); aiiz/airnub regen offered. Earlier 2026-12-12 🔎🛠 — Fix's two orders built + **live `9184d63`** (follow-up: SW-2 titles = game, 0/142 game rows gated) (no open job at sync; container 591 passed): copy buttons `hashtags → hook → link → comment`; product hooks problem-first — hooks.md Pain-point opener + six slot shapes per category (new ids `*-7..12`, old lines retired), `hookrule.py` at board stamp/--check (needs `😣 ปัญหาลูกค้า:` line, refuses personal-use claims + retired stock openers; `CLIPJOB_HOOK_OK=1`). Review 12-11→12-12 (9 Flow jobs): 📝 ingest misreads Lite as Omni (Lite now 192 frames = 8.000 s → 24 cr logged ×5), 🧑 subs over the held product (3 zentor), scale jump notes 2/2 noise, 0 🔢 taps. Proposals 1-4 NOT built (daily_log 12-12). Watch: first board with 😣 line / first hookrule refusal. Earlier 2026-12-11 (2) 🛠 — the 5 proposals built, **live `b4983d1`** (no open job at sync): `clipjob.py size` (real_size on the job; `shots` refuses without it) + shots.json `size` in words → `REAL SIZE` line every shot + tiers named; `scalecheck.py` scale gate in `ready` (🤖 >1.7× fails, 📝 note; hinge live smoke 2.18× — threshold unproven); `board --check` `model_question`, omni advice binding at board stamp + `new --model`; ✋/📦 bed speech → bed muted; 📝 tries = 🔢 1/2/3/4+ buttons → `clipjob.py tries --tap`. Watch first of each. Earlier 2026-12-11 🔎 — review 12-10 pm → 12-11 + Fix "size สินค้าไม่ตรงของจริงตั้งแต่ใช้ Veo": measured (`scale.py`, estimates) Lite small rigid products visibly oversized (hinge ≈1.4× = the one known size; ta1208, ad653) + grow in-shot, Omni vde plausible; no shot spec carries real size; `model_advice` omni ignored 3/4 (ta1208/ad653 got no model question); shinchan ✋ shipped Flow's Chinese speech (bed not checked). 2 IU live edits ported (router at 15,360) . New Claude Code skill **`.claude/skills/hermes-clip-review`** = the daily review in one command. 2026-12-10 (2) 🛠 — Lite proposals built, **live `624f532`**: `literule.py` contact-beat gate (Lite shots in shots/pack/reserve, Lite board shot lines; `LITE_ACTION_OK=1`, `board --model omni`), `board --check` → `model_advice` (rigid screen/fine parts or ref < 150k px → (แนะนำ) Omni), writer notes out of fixed prompt blocks + attached line once + negation warning (>6) + Positive wording doc, `ingest --caption` tries + `clipjob genrate`. Watch: first gated board, first ✋ on Lite, Fix's `รอบ N` captions. **Closed 12-10** (repo `b751643` pushed, live = repo skills, no open job, scratch on NAS removed). 2026-12-10 🔎 — Veo Lite review: failures = board's risky interaction beats (plug+cable, screwing) written despite ⚠️ สำรอง; hold-and-show takes pass; Lite identity drift on rigid/screen products; prompts ~5 k chars / ~35 negations + writer notes leak. 4 proposals offered (Lite action gate, prompt hygiene, Omni offer for rigid, count 📝 tries). 6 IU live edits ported, **live `bc351e2`**. 2026-12-09 (2) 🛠 — review proposals built, **live `88cd230`**: family subs move off every face, post cuts a scene's dead tail >1.5 s (`tail_trim`), headlines clear the chin/neck, ✋/📦 subs move off the product (+ `sub_rects` to the graphics check); start-frame non-continuity is both models (not Lite); create-go credits fixed 20; `create-go-16table` delivered on the new post (1 Lite shot, 10 cr logged right, no tail to cut). Closed 12-09, no open job. Pending: one-line sub >520 px (gen_vo ass wrap) offered to Fix; watch first real tail cut / family face move / ✋ sub move. 2026-12-09 🎞 — **Veo 3.1 Lite = default Flow model, live `80f12fc`**: 10 cr/gen, every shot ~8 s (190 frames), `new --model omni` / board model question / `clipjob.py model` for Omni 1.2 (3 cr/s), `ingest` reads the model off Fix's file, `°` spec unit; 5 IU live edits ported. Review of 9 jobs: speed fixes hold (17-41 min), family cast 2/2 drawn; proposals built in (2). 2026-12-08 (7) ⏱ — **4 speed fixes live (`545bcfb`)**: 60-min post box (plugin 0.3.0), presenter_fx `PUNCH OK|INFO|CUT`, `clipjob.py shots` (shot builder), `clipjob.py vofit`. 2026-12-08 (5) 👩‍👧 — **Mother + child cast live (`c4db553`)**: 🧑 + `--cast family --kid "<age look>"`, category `kids`, multi-face pills/subs; first family order = Flow feasibility trial (`references/kids-mode.md`). 2026-12-08 (3) 🔌 — **Antigravity live as 2nd fallback**: agy 1.5.26 on the volume (`/opt/data/.local/bin`, signed in as hermes, data-sharing opt-in unticked) + plugin `antigravity-subscription-directsdk` 1.0.35 → `fallback_providers` = Claude Haiku → `antigravity…/gemini-4-neon` (TEMP free-tier gemini removed; key kept for TTS). Verified text/tool/image (image via mimo aux vision) + `fallback check --live`; no gateway restart (provider plugins hot-discovered). Watch first real rescue. Closed 12-08 (`3979369` pushed). (4) bench: keep neon/low (hydrogen faster, carbon slow, Claude-in-agy burns quota ~14 %/run of 5h + one protocol fail). Pending 12-08 (2) sync DONE: **live = `cd138e0`**, post_presenter fit() proven on 2 scratch jobs, male.txt `name | look`. Earlier 2026-12-08 (2) 🛠 — Fix: build all 6 review proposals → **`bc497e8` pushed, NOT live** (511 local tests): pill head-per-shot + cut-off-face gate (pillclear/post_presenter), graphics_layer face gate (presenter only, 0/9 false positives, no real positive) + headline≠sub (2 real hits: disc, sprayer), product_build `shows` gate (cut_segs path only), male LRU pick + `name | look`, 12 live edits ported + condensed, test leak fixed. **Sync waits for `hyundai-keem-pump` (OPEN since 10:35)** → re-pull, re-post check on yuedpao/disc scratch copies, sync, then rewrite male.txt (daily_log 12-08 (2) Pending). Review correction: sprayer `Cordless` sits on his collar, not his face. Earlier 2026-12-08 🔎 review of 11 jobs (yuedpao ❌ pill on eyes, disc pill on chin, amazfit ring off-screen ~half, men repeat, คิม never used). Live still `9a9d19a`. Earlier 2026-12-06 (2) 🛠 — Fix: build all 6 review proposals → `fd19e8d` + `9a9d19a` pushed (503 local tests), **live skills = `9a9d19a`** (520 container tests; synced after anitech-smf7200 delivered+closed 21:59, no live edit after 20:11), **plugin `clip-vision-gate` 0.2.0** installed + gateway restarted 22:01. New: 🎬 `tool-gate` (one blocked working call past the box, again +60 work-min; replay immziv = 13:11 vs old 16:01; e2e 0.6 s), endcard glyph/logo-only, segplan same-footage refuse, ocr `STILL`, VO repeat gate (15 takes, only oppo's original trips), 📝 `postsheet --ref/--every` + `deliver --identity` REQUIRED on prompt jobs with refs (**next 📝 deliver = one expected refusal**), product_build pills off faces (Haar misses occluded faces), `pick-character --male`. Repairs: oppo-watch-5 re-delivered `-rev` 22:04 (AMOLED off the eyes, 0 credits) + auto-closed, **no open job at session close**; **deli-cs36 (Flow regen shot 1 ~30 cr) + immziv (hook pft-8 claim → pft-3/pft-4 + new take) wait on Fix**. Watch: first live tool-gate block / repeat trip / pill move / `--male` pick. Next sync: `ARGS=-n`, diff DRIFT vs `9a9d19a`. Earlier 2026-12-06 🔎 — review of 14 jobs: 13 delivered; shipped defects oppo VO twice + pills on eyes, deli drill drift, immziv 🎬 401 min; 16 IU live edits ported `3e35909`.

---

## Architecture

Two containers in the stack:
- **hermes-gateway** — from `hermes-agent` image, runs `hermes gateway run`; connects Telegram + Discord, processes messages
- **hermes-dashboard** — from `hermes-agent` image, runs `hermes dashboard`; exposes `5063:9119` with built-in basic auth

Auth is injected via `scripts/inject-dashboard-auth.sh` wrapper (reads `DASHBOARD_PASSWORD_HASH` from vault-seeded env var).

Persistent volume: `hermes_agent_data:/opt/data` — config, sessions, memories, skills, logs

---

## Configuration

| File | Location | Purpose |
|------|----------|---------|
| `config.yaml` | `/opt/data/config.yaml` (volume) | Model, provider, gateway settings |
| `.env` | `hermes-agent/.env` | API keys + bot tokens |
| `nginx/nginx.conf` | `hermes-agent/nginx/nginx.conf` | Basic auth reverse proxy to dashboard |
| `nginx/.htpasswd` | `hermes-agent/nginx/.htpasswd` | APR1 credentials file (gitignored, must exist before deploy) |

### Dashboard Auth (v2026.7.1+)

Hermes v2026.7.1 requires auth providers when binding to non-loopback addresses. The `--insecure` flag no longer bypasses this. Solution: `scripts/inject-dashboard-auth.sh` wrapper reads env vars and injects `dashboard.basic_auth` into `config.yaml` before s6 starts.

| Vault Key | Env Var | Purpose |
|-----------|---------|---------|
| `stacks.hermes_agent.dashboard.basic_auth_user` | `DASHBOARD_BASIC_AUTH_USER` | Username (default: `fixhardez`) |
| `stacks.hermes_agent.dashboard.password_hash` | `DASHBOARD_PASSWORD_HASH` | scrypt hash for hermes dashboard auth |
| `stacks.hermes_agent.dashboard.basic_auth_password` | — | Plaintext password (vault only, not in .env) |

Login credentials: see vault (`stacks.hermes_agent.dashboard.*`)

### Critical: HERMES_HOME

`HERMES_HOME=/opt/data` must be set in docker-compose.yml environment for both containers.  
Without it, hermes falls back to `~/.hermes` (ephemeral, not the volume) and loses config on restart.

### Model + Tune Config (config.yaml)

Live `/opt/data/config.yaml` is generated by hermes (full schema dump, ~13.8 KB). The repo's `config.yaml.example` documents the minimal **overrides** we apply on top — model selection plus the 2026-06-02 token tune.

`model:` is a mapping pointing to provider details:

```yaml
model:
  default: "mimo-v2.5-pro"     # current production; locked by user choice
  provider: "xiaomi"
  base_url: ""
```

Post-2026-06-02 token tune (verified keys in `hermes-v2026.5.16-schema.md`):

```yaml
session_reset:
  mode: both
  idle_minutes: 180            # 15 until 2026-11-16: a clip job crosses many Fix replies, every reset re-read the router

agent:
  max_turns: 20                # was 60 — cap iteration runaway
  api_max_retries: 1           # was 3 — faster failover
  image_input_mode: text       # was auto — pre-analyze images, kill vision tokens

memory:
  memory_enabled: false        # was true — 1-week trial; primary cache fix
  user_profile_enabled: false  # was true — same mechanism

compression:
  threshold: 0.80              # was 0.50 — delay context rewrite

delegation:
  max_concurrent_children: 2   # was 10 — 2026-11-05: each subagent call spawns a claude node process
                               # (subscription plugin) + heavy tool work; 3-way fan-out hung the NAS
```

Set via `hermes config set <key> <value>` in the container — hot-reloaded (cache keyed on file mtime/size).
Backup before the 2026-11-05 change: `/opt/data/config.yaml.bak-20261105`.

Live backup: `/opt/data/config.yaml.bak-20260602` (volume-persistent).
Verification window: 2026-06-02 → 2026-06-05.
Tracker: `docs/superpowers/specs/2026-06-02-hermes-token-tuning-verification.md`.

---

## .env Variables

| Variable | Purpose |
|----------|---------|
| OPENROUTER_API_KEY | OpenRouter LLM access |
| TELEGRAM_BOT_TOKEN | Telegram bot token (JaFixHermesBot) |
| TELEGRAM_ALLOWED_USERS | Comma-separated allowed Telegram user IDs |
| DISCORD_BOT_TOKEN | Discord (empty = disabled) |
| HERMES_UID | Container user UID (1000) |
| HERMES_GID | Container group GID (100) |
| DASHBOARD_BASIC_AUTH_USER | Dashboard auth username (default: fixhardez) |
| DASHBOARD_PASSWORD_HASH | scrypt hash for dashboard auth (from vault) |
| SECRETARY_TELEGRAM_BOT_TOKEN / _CHAT_ID | Secretary bot (n8n credential "Secretary Bot") — vault `stacks.secretary.telegram.*`; `clipjob.py` copies each delivered clip there. Both unset = feature off |

---

## Known Gotchas

- **`HERMES_HOME` must be in docker-compose env** — entrypoint sets it locally but doesn't export to child `hermes` binary; falls back to `~/.hermes` (ephemeral) without explicit env
- **`model:` must be a mapping** — setting `model: <slug>` as scalar + indented sub-keys (default, provider) is invalid YAML; causes "No models provided" HTTP 400 from OpenRouter
- **Session reset key is `session_reset.idle_minutes`** — NOT `session.reset_on_idle_minutes` (a guess that hermes silently ignores). Default 1440 (24h) means sessions persist all day unless overridden. See `hermes-v2026.5.16-schema.md` for full key list.
- **Memory keys are `memory.memory_enabled` + `memory.user_profile_enabled`** — both inject mutable content into system prompt every turn, destroying upstream prefix cache when on. Off for 1-week trial through 2026-06-09.
- **`docker compose restart` can leave orphan s6-log lock** on the volume → next start crash-loops with `s6-log: fatal: unable to lock /opt/data/logs/gateways/default/lock: Resource busy`. Fix: full stack `down` + `up -d` releases the lock.
- **Telegram logs success at INFO level** — only failures appear as WARNING/ERROR in docker logs; silence = success
- **Discord error is expected** — `ERROR: No bot token configured` is normal if Discord not used
- **`.htpasswd` permissions matter** — keep `nginx/.htpasswd` readable by nginx worker (`644`); deploy script already normalizes this on NAS
- **uv-managed Python must live outside `/root`** — v2026.8.18 needs Python 3.11 while the Debian 13 base ships 3.13, so `uv sync` downloads its own interpreter. uv's default install dir is under `/root` (mode 0700), which the non-root `hermes` user can't traverse → `exec .venv/bin/python: Permission denied`, exit 126 crash loop on both containers. Fixed with `ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python` + `chmod -R a+rX /opt/uv-python`
- **`deploy.sh` needs `-y` when non-interactive** — its `Upload now? [y/N]` prompt reads nothing, skips the upload, and still exits 0; the next `--build` then rebuilds the stale remote Dockerfile entirely from cache (same image sha) and looks like the fix didn't work
- **v2026.7.1+ requires auth providers** for non-loopback dashboard binds — `--insecure` no longer bypasses. Fixed via `inject-dashboard-auth.sh` wrapper + vault-seeded env vars
- **DSM RP `:15063` needs the WebSocket custom header** — Chat tab (`/api/pty`, `/api/ws`, `/api/events`) is all WebSocket; entry without `Upgrade`/`Connection` = endless "Chat connection interrupted. Reconnecting..." while HTTP pages work. Also raise RP read timeout above 60 s. Verify: WS handshake via RP must give 403 (app gate), not 401 (plain GET)
- **Dockerfile must set `HERMES_TUI_DIR=/opt/hermes/ui-tui` (+ `HERMES_NODE=/usr/local/bin/node`)** — without it the Chat tab terminal checks bundle freshness with PM's Node in `/opt/data/tools` (newer than the image's node 22), decides the bundle is stale, runs `npm ci` in `/opt/hermes` as uid 1000 → EACCES → `/api/pty` dies right after `pty accepted`, reconnect every ~3 s. Upstream Dockerfile sets the same var; re-check upstream's `ENV` block on every `HERMES_REF` bump
- **hermes-gateway must stay memory-fenced (`mem_limit` + `memswap_limit` equal, 4g)** — every tool process (`claude -p` children, ffmpeg, faster-whisper) lives in its cgroup. 2026-11-05 a 3-task async delegation swap-thrashed the whole 12 GB NAS: no oom-kill in kern.log, ping/TCP alive but SSH banner + nginx dead, power cycle needed. Early warning in `agent.log`: `kanban dispatch: system memory pressure is elevated/critical`. `mem_limit` alone is not enough (overflow goes to swap). DSM cgroup v1 honours memsw — verify via `/sys/fs/cgroup/memory/docker/<id>/memory.memsw.limit_in_bytes`
- **Node version follows upstream `engines`** — tag `.npmrc` has `engine-strict=true`; v0.22.7 needs node ≥26 (`node_source` pinned to upstream `pm/lock.json` node). Node 25+ images have **no corepack** (only npm). `update-hermes.sh` preflights `engines.node`; check bundled npm vs `engines.npm` by hand
- **v0.23.1+ builds with pnpm, not npm**: `engines.npm` refuses npm; the root preinstall accepts only the pnpm pinned in `pm/lock.json`. Our Dockerfile stages it via upstream's `pm` one-liner, then `scripts/build/node-deps.mjs` → `tui.mjs`/`web.mjs` (products replace `ui-tui/` and `hermes_cli/web_dist`). `update-hermes.sh` preflights a package-manager mismatch. Test-build a new tag through a throwaway compose project (`docker build` on DSM is the legacy builder, no `COPY --chmod`)
- **v0.23.1 core ignores `session_reset`** (only /new or /reset end a conversation). Our idle-15 policy lives on through the catalog plugin `hermes-session-reset-policy` (keep it enabled after rebuilds; the volume keeps it in `/opt/data/plugins/`)
- **venv interpreter = pm-pinned Python** (`/opt/hermes-python` → `/opt/pm-build/tools/python-<pin>`): uv's own download (python-build-standalone) links SQLite **statically**, and 3.14.4 carried 3.50.4 with the WAL-reset bug, so a rebuilt libsqlite3.so (upstream's approach for Debian python) would not reach it. The build refuses SQLite <3.51.3. Re-check `pm/lock.json` python on every bump
- **Old sessions store model per-session** — sessions created before config fix have empty model; new sessions use config

---

## Shopee clip skills — repo-owned since 2026-11-10

**Gates added 2026-11-19 (`dcbd9b2`)**: `clipjob.py intake` right after the duplicate check (status rows: `stage`, `last`); `idcheck JOB K --raw F` sheet required before `ready … --identity match|drift:<what>` for every Flow shot with refs; start frame = newest earlier last frame with her face (`facecheck.py`: Haar + skin ≥0.35 + ≥150 px; `startframe JOB K` for 🤖). mimo `content_filter` refusals wipe the next turn's history (Hermes core, not traced).

**Poster cover (2026-11-17)**: the posting cover of every clip (all modes) is built by
`shopee-clip/scripts/make_poster_cover.py <spec.json> --out cover.jpg` — recipe `references/poster-cover.md`
(hero = raw shot frame / trailer frame, text from listing + VO, vision check of the result). Needs Raqm → run in the
container. `make_cover.py` is kept for frame scoring only. Not enforced by `clipjob.py deliver`. **Detail slots (2026-11-18):** a `circle` must be square-ish and not upscaled (exit 1 names it), `"shape": "card"` shows a case/pack whole; listing detail photos first.

**Secretary copy (2026-11-17, `63d9eab`)**: after `clipjob.py deliver`, a detached `clipjob.py mirror <job> --auto`
re-uploads the clip (finals copy; a Telegram `file_id` is per bot) + the copy-buttons message + the posting cover (`ปกคลิป`, kept `finals/<label>_cover.*`; added later the same day) as the Secretary bot
(`TG_TOKEN_ENV=SECRETARY_TELEGRAM_BOT_TOKEN`, token never on argv). State in `delivery.mirror`
(`pending/ok/failed/skipped`), log `logs/mirror.log`, ledger rows carry `via` and `check_delivery.py` skips them.
A failure never blocks Fix's delivery; it notifies Fix and `clipjob.py mirror <job>` resends. **Creds come from the gateway process when missing** (`adopt_gateway_env`, `d2eaf38`): Hermes' `execute_code` scrubs secret-looking env names + TZ, and a deliver from there silently skipped the copy (d-branner 2026-11-17, resent by hand). No creds = `delivery.mirror.state: off` + `why`, still resendable. Jobs delivered before
the feature have no `delivery.mirror` (`mirror` refuses them).

`hermes-agent/skills/{shopee-clip,flow-driver,gameplay-clips}` → `make hermes-skills` (pull clone in container
+ `skills/sync.sh`: copy tracked files, `hermes curator pin`). **Not locked**: `hermes curator lock`'s terminal
heuristic refused a legit pipeline command and stalled a real clip (2026-11-10). **Live edits come first (2026-11-15)**: a plain sync refuses (exit 3) while a live file has an in-place edit that
was not pulled; `--pull` records hashes in `<skill>/.pulled` so the next sync passes. `DRIFT_OK=1` = old capture to
`/opt/data/clips/skill-drift/<ts>/` then overwrite. **To keep them:
`make hermes-skills ARGS=--pull`** (copies live drift into Hermes' clone, changes nothing live) → review, commit,
push → sync. Hermes also ports its own edits (it pushed `ff2a98f` itself on 2026-11-12). `sync.sh` refuses a dirty
clone and is test-gated (`DOC_BUDGETS`: router ≤15 KB, house-rules ≤20 KB, gameplay SKILL ≤30 KB, flow-driver ≤8 KB). **Face/cut-out (2026-12-02):** `pillclear.face_boxes` returns 5-value boxes (5th = eye-verified); `head_box` trusts verified ones first. `presenter_fx.cutout_png` flood drops islands outside the product bbox and seeds from a plain light border (`border_bg`). **Thai sub breaks (2026-12-03, `bf1aa1e`):** `post_presenter` refuses to run without pythainlp (the old command lacked it → per-character splits shipped on 7 clips 11-29..12-03); `split_thai` only cuts where `safe_break` allows; `sub_linecheck` FAILs a break inside a cluster. `pilltime` re-reads a skipped opening without the prompt (`f2dd053`); `windows.py --vtt` reads rolling auto-caption word tags itself (`9fdfca8`) and always writes `<stem>_speech.vtt` = the plan's `vtt` (never raw captions, `37e5444`). Later 12-03: day+month words → digits in subs (`e52062f`), endcard corner logos top or bottom (`e53b83c`), product sticker cropped to the product + `cut_aspect` for placement, thin products to h 300 (`292ea48`), `auto_ok` for a Latin word heard in Thai between matched phrases (`5801f39`). Worn-garment subs: no geometric fix (framing is the lever). Session closed 12-03: live `5801f39`, 0 drift; pending Fix: vest sub re-render offer, worn-garment framing rule.
Runtime data: `/opt/data/clips/jobs` (clipjob state), `/opt/data/clips/logs` (clip-log, delivery-log, perf-log),
`/opt/data/clips/flow-state` (Flow project roster/edit ids), `/opt/data/clips/work/<job>` (durable job workdir —
scratch is pruned ~24 h). Old skill archived at `/opt/data/skills-archive/flow-shopee-clips`.
Flow (since 2026-12-14 (10)): his order names mode + length (`orderread.py`; mode asked only when it does not; modes 🎬 footage from official videos /
🧑 presenter+graphic / 📦 graphic ล้วน / ✋; no length = 8 s, 🎬 picks 15–50 s from the footage) → `clipjob.py photo` (never stops the job) → storyboard →
**one question, 4 buttons: approve + 📝 he / 🤖 IU runs Flow x Omni 360p / Lite; a change or cancel is typed behind ✏️ Other** → prompts → `ingest` (scales 360p; silent guard: editor's ad card + repeated frames) → `ready/decide` per shot → post
(graphics always) → `clipjob.py deliver` (only send path; clip + ONE copy-button message + cover). **🎬 also runs
through clipjob since 2026-11-12**: `new --mode gameplay`, `note` per stage, `deliver` (no report needed;
`--style footage` for brand films), `reopen` for a revision (REVISED row).
clipjob rules (2026-11-12): `reserve K` refuses while K-1 is in review with a failed gate; 🔁 on K drops K+1's unsent
reservation or flags a rendered K+1 (`chain_stale`, Fix picks keep/regen; assemble/deliver wait); `submitted` needs no
id, `edit-id` records the real one; a failed paid shot sends its own 🔁 button; `ready --resend`; `reserve --wait`
sleeps ≤150 s (terminal tool timeout 180 s) then exit 4.
Added later on 2026-11-12: 🎬 skips Q2 and picks 15–50 s from the usable footage; photo-gate crop budget = 2 vision
checks (candidates on one sheet, then ask Fix); `post_presenter.py` keeps one whisper model in RAM (peak 1.95 GB);
`heavylock.py` = one heavy script at a time (exit 75 `BUSY`), `/opt/data/clips/logs/heavy-log.jsonl` has seconds +
peak MB per run (start with no end = killed); `clipjob deliver` reports ⏱ time per stage (`timing` in job + clip-log).
Added 2026-11-15: one shot = 3–10 s (`new --seconds 8,6`, default 10), model `Omni 1.2 Flash`, `clipjob.py cost`; **since 2026-12-09 the default is Veo 3.1 Lite (8 s shots, 10 cr; Omni = `--model omni`)**; character portraits for the second account live in `/opt/data/clips/characters/<name>.jpg` (per-account rosters; `flow-driver/templates/character-prompt.md`).
Added 2026-11-13 (modes): Q1 now offers 🎬 / 🧑 / 📦 / ✋. `clipjob.py new --mode hands` = Flow mode with refs, no character, no repeats/CTA gate, graphics mandatory; shots say "no speech", VO in post (`product_build.py`); rules in `shopee-clip/references/hands-mode.md`. Neither ✋ nor 📦 has run a real clip yet. Same day: Hermes' 9 in-place doc edits + `send_status.py` (one-line Telegram status mid-run) + `freerect.py` (free-rect map fallback for `layout_probe`) ported into the repo.

Added 2026-11-13: `clipjob.py wait <job> "…"` before a turn-ending message (gap → `wait_fix_min`, 🎬 too); `shopee-clip/scripts/vprep.py` → `.v.jpg` for every vision call, one `vision_analyze` per tool batch; `gameplay-clips/scripts/sub_bandprofile.py` (Hermes' own) decides a `sub_linecheck` bands=1 want=2 FAIL; live `agent.max_turns: 250` (backup `config.yaml.bak-20261113`) because a 🎬 job needs 200–290 tool turns.
**Open: Flow grid Download on desktop does nothing (Fix sends the mp4 meanwhile); `command_allowlist` has `overwrite project env/config file` (Fix keeps it, 2026-11-12); vision `reasoning_effort: low` untested;** unverified on a real order: `/250` in the turn log, `wait` in use, vision time with `.v.jpg`; 8 `vision_analyze` 420 s timeouts on 11-12/13 (cause not proven); confirm the vision model change in `agent.log` (no
"model not found on xiaomi"); six OOM kills of 11-11 untraced; ideas not started: fewer LLM rounds in prep (helper
scripts), perf-log feedback check, 4 s test shot for rigid products in 🧑, sync stops on drift, budget for
`product-image-prep.md` (44 KB); bao-jin-rack 1.5 h post never investigated.
Long docs moved to references: `house-rules-history.md`, `gameplay-pitfalls.md`, `cover-sticker.md`,
`flow-production-notes.md`. Tests: `uv run --with pytest --with numpy --with pillow pytest -q tests/test_hermes_skills.py hermes-agent/skills/shopee-clip/scripts hermes-agent/skills/gameplay-clips/scripts`.
Plans: `docs/superpowers/plans/2026-11-10-shopee-clip-modes.md`, `…/2026-11-11-shopee-clip-hardening.md`.
Delivered so far: bao-jin-rack 🧑 (11-10), Ratatan 🎬 + rev (11-11); two 🧑 jobs cancelled for product drift.
edge-tts from NAS intermittently `NoAudioReceived` (2026-11-10) — Gemini Leda is the default VO anyway.

## Webhook platform — OFF since 2026-11-10

n8n Clip Intake → Hermes `clip` route never carried real traffic (only 10 setup/test POSTs on 2026-10-27).
Switched off: `clip` removed from `/opt/data/webhook_subscriptions.json` (backup `.bak-20261110`),
`platforms.webhook.enabled: false` in `/opt/data/config.yaml` (backup `config.yaml.bak-20261110`), port
8644 no longer published (compose), homepage nginx `/webhooks/` proxy removed, n8n `Clip Intake (Hermes)`
deactivated. Verified: LAN 8644 refused, `/webhooks/clip` → 401 (homepage basic auth), `clip-request` not
registered, `presenter-shots` still registered, Telegram reconnected. Re-enabling = undo all five.
`CLIP_INTAKE_TOKEN` stays — Presenter Shots uses the same `X-Clip-Token`.
`/opt/data/n8n-bridge/` (poller from 2026-10-27) is dead code, left in place.

⚠️ This box holds the NAS SSH key (NOPASSWD sudo docker), the vault age key and a clone with every stack's
`.env`. Never reopen an outside → Hermes session path without an authenticated caller.

## Change Log

| วันที่ | เรื่อง |
|--------|--------|
| 2026-12-09 | Veo 3.1 Lite default (10 cr, ~8 s, no seconds), Omni 1.2 per job/shot (`--model`, `clipjob.py model`), ingest model detection, `°` spec unit, 5 IU live edits (`bd8579b`, `80f12fc`, live). Review 9 jobs → proposals built same day (`e30e60b`..`e199203`, live): family sub face mover, dead-tail cut, headline neck zone, ✋ sub product mover, create-go credits 20. |
| 2026-12-08 | Mother + child cast for kids' products: `new --cast family --kid`, child gates, multi-face post, `kids` hook/hashtag category, `references/kids-mode.md` (`fcb35cc`+`c4db553`, live). Unproven: Flow drawing a child. |
| 2026-12-08 | Check of 11 jobs 12-07/12-08 (read-only): pill on eyes (yuedpao), overlays on faces 2/11 (sprayer later found to be a mis-read), amazfit film product off-screen, male rotation skips น้องคิม; test leak blocks the next real sync. Nothing changed live. |
| 2026-12-08 (2) | Built all 6 proposals, `bc497e8` (pushed, not live): pill head-per-shot + cut-off-face gate, graphics face gate (presenter) + headline≠sub, product_build `shows` gate, male LRU pick with a recorded look, 12 live edits ported. Sync waits for the open job. |
| 2026-12-08 (3) | Pending sync done (live `cd138e0`, fit() proven on 2 scratch jobs, male.txt `name | look`). Antigravity: agy 1.5.26 (volume) + catalog plugin `antigravity-subscription-directsdk` 1.0.35, signed in → 2nd fallback `gemini-4-neon` replacing TEMP gemini; no restart (hot discovery). |
| 2026-12-08 (7) | hyundai-keem-pump took 306 min (285 = model output; 107 min self-made head probe) → post box 60 work-min + plugin 0.3.0, presenter_fx PUNCH verdict, `shotbuild.py` + `clipjob shots`, `clipjob vofit` (`d0c95c6`+`545bcfb`, live).
| 2026-12-05 | Fallback → Claude Haiku (DirectSDK, ai-deck token); proposals 1-4: vision gate plugin, `credits` file, `pick-character` + male.txt, pack `--shot` hint (`0b6ebd2`, `f80925a`, `f3673fb`; push pending). |
| 2026-12-02 | Proposals built: 🎬 time box 150 min (clipjob + heartbeat), revision keeps first timing, pilltime.py + postsheet.py for 🧑 post, windows.py SPLIT + segplan warning (`45011a4`, `1e0b6b8`, `2f166a2`, `cb29e70`, `2f41225`, live synced). |
| 2026-12-02 | Check of 10 jobs (12-01/12-02): pillclear eye-verified head box (sub over apothecary's eyes), cutout drops badge islands + cuts light-grey studio bg, blank set signs in clip-prompt, windows `--min` 1.0; IU's edits ported (`10e6e5b`, `faef5f1`, live synced). |
| 2026-11-25 | `reels.py` + `clipjob.py reel`: delivered clip → draft FB Reel (caption + hashtags + is_ai_generated); basket added by Fix in-app (`a6658e9`, dormant until vault token). |
| 2026-11-25 | Pills slide beside the presenter's head (head box + 40→30 pt in band), CTA → autogfx headline when no room (`7ad72bb`); yuedpao live edits ported (`ca2a9d9`). |
| 2026-11-25 | Live synced `a4672e9` (prodcheck, photo cap, plate gate, segplan multi-table, number subs live); yuedpao plate TRIAL backfilled as used. |
| 2026-11-25 | 7 proposals built: prodcheck pixel drift gate, photo-gate cap, box_crop badges/border, plate gate, intake lookback, segplan multi-table + windows --song, number subs, .venv untracked (`9963564`). |
| 2026-11-25 | Check of 6 jobs: cal-d-protein box colour drift shipped (vision idcheck MATCH), photo gate 3 h on a badge, gta6 phantom +3 h `started`; 9 live edits ported, photo-gate STOP made concrete (`7be59bb`, `496b651`, synced). |
| 2026-11-22 | Tunes 1-7 + 📝 reply = review (auto-approve), name/portrait gates, end-card gates, identity kinds, credits_est, reshape, one-call cover check; 22 live edits ported (`88ce4e0`, `930b2b9`, `5fb7c31`). |
| 2026-11-22 | Check of 18 clip jobs 11-19pm→11-22 (read-only): Thai name drawn by Flow, compartment drift shipped, end-card crop, gate wording, vision load; 22 live edits unpulled. |
| 2026-11-18 | Poster cover slots: no-upscale + square-circle gates, `card` shape, border trim, listing detail photos first, blind per-slot check (`f5a7b4c`); Hermes' 7 live edits ported (`0687642`). |
| 2026-11-18 | `windows.py` footage-window table (lego-hp 6.5 h by hand → 4 min), VO pause gate one per 5 s (`vo_gates.py`), clarify waits in `wait_fix_min`, Hermes' 6 live edits ported (`b17f73d`, `46366df`, `b40cf8d`). |
| 2026-11-17 | Secretary copy no longer lost when Hermes delivers from `execute_code` (scrubbed env): clipjob adopts `SECRETARY_*`/`TZ` from the gateway environ; d-branner copy resent (`d2eaf38`). |
| 2026-11-17 | Gemini VO split cuts at real line pauses (`vo_split.py`, `ba9faee`): the old quietest-point snap cut mid-word and `gap_after` opened a 0.5 s hole (ดรา\|ก้อน on dragonddogma2, Switch\|2 on splatoon). `GATE WARN … INSIDE a word` = Gemini ran two lines together → join those phrases. |
| 2026-11-17 | Gameplay layout A: `build_v5.py` `window_h` 720 = 1:1 footage window y 190-910 from the original trailer (`win_x`, `wide` per seg), default for new plans in `look-v5.md`; cover sticker y 1060 (`765efdc`). Fix approved the mock (`fe9d1ed`). |
| 2026-11-17 | `ctarule.py`: final shot's link line must be last (`reserve`/`pack` refuse; `CTA_ORDER_OK=1`), CTA pill tied to the spoken link line, subtitle split keeps brand names whole + plan `keep_words` (`4befc47`). |
| 2026-11-17 | Delivered clip + hashtags + basket link copied to the Secretary bot chat (`63d9eab`, env deployed + live send verified); Hermes' 11-16 night live edits ported (`7740ede`). Checked the 4 clips of 11-17. |
| 2026-11-16 | Checked 3 clips after the tune (all clean). `pillclear.py` + holding-height prompt rule + frame-check question (`431d111`); Hermes' 6 live edits ported (`d5d0222`). |
| 2026-11-16 | 🏁 จบงาน button + 5-min auto close (`clipjob.py close`, `88d12e1`); triage skill live edit; flow-driver live edits ported (`1d5f603`); cover kept + OSError guards (`d7993c1`). |
| 2026-11-16 | `autogfx.py` (measured fx/gfx coordinates), finals kept 7 days, `reasoning_effort: low`, `idle_minutes: 180`, `wait_fix_min` union (`29f749d`). |
| 2026-11-16 | Checked 7 clips of 11-15/16. Text-free style card, start frame on `ingest`, cleanup cwd rule (`77789bc`), Hermes' live edits pulled (`c6ebf75`, `17499c8`). Time per clip is LLM reasoning, not tools. |
| 2026-11-15 | Omni 1.2 Flash readiness (`--seconds`, `cost`, credit docs), character portrait in the pack for the second Flow account, Hermes' 11-14 live edits ported, router back under 15 KB. |
| 2026-11-13 | Checked muramasa + xenoblade 🎬 (268 / 545 min). `agent.max_turns` 100 → 250 (live), `clipjob wait`, `vprep.py`, one-vision-per-batch rule, Hermes' drift ported + `sub_bandprofile.py`. |
| 2026-11-13 | ✋ `hands` clip mode: `clipjob.py` FLOW_MODES, `hands-mode.md`, router Q1 button. Unproven on a real order. |
| 2026-11-12 | Stage timing in clipjob (`timing` in job + clip-log, ⏱ line on delivery) and `heavylock.py` (one heavy script at a time, `logs/heavy-log.jsonl` with peak MB per run). |
| 2026-11-12 | First real order checked (blackmores 137 min, เตรียม 4, no OOM). clip-log `credits` no longer counts a refunded failed card (`billed_credits`). Vision model setting found ineffective, open. |
| 2026-11-12 | Post OOM fix (one whisper model in RAM, `3d90a33`); photo-gate crop budget = 2 vision checks; live `auxiliary.vision.provider: xiaomi` + `model: mimo-v2.6-flash` (verified; `model` alone is ignored under `provider: auto`) (built-in xiaomi default `mimo-v2.5` is retired; re-check after a HERMES_REF bump). |
| 2026-11-12 | 🎬 length flexible 15–50 s from the footage, no Q2 (Fix's named length still wins). |
| 2026-11-12 | Clip skills hardening (review 11-11 items 1–5): clipjob chain/edit-id/resend/gameplay deliver, `sync.sh --pull`, gameplay SKILL 76→27 KB, house-rules 36→9 KB, size budgets (`3b9b3c7`, `8229ca7`, `f3c2959`). |
| 2026-11-10 | Session closed (3): skills unlocked, VITURE 🎬 job awaiting "ทำต่อ". |
| 2026-11-10 | Skill lock removed (false-positive block stalled the VITURE 🎬 clip); sync.sh captures in-place drift instead (`74367f4`). |
| 2026-11-10 | Session closed: v0.23.1 + SQLite fix live; open = real model reply after /new, Chat tab, acceptance clips, drop rollback image after a few clean days. |
| 2026-11-10 | SQLite WAL-reset fix: venv on pm-pinned Python 3.14.9 / SQLite 3.53.1 (`0d3ec6c`, deployed). |
| 2026-11-10 | Bump v0.22.7 → v0.23.1: Dockerfile ported to pnpm (`9a7e3b3`), deployed `0bb3b82`; session resets restored via `hermes-session-reset-policy`; SQLite WAL warning open. |
| 2026-11-10 | 🎬 footage mode extended to brand product films (`source_check.py` gate, `pft-N` hooks); VITURE Pro 2 official films verified downloadable. |
| 2026-11-10 | Shopee clip skills rebuilt + repo-owned + locked (`c0d4a57`, `3a2ad0a`): mode-first router, local clipjob, prompt-pack fallback, 📦 product_build. Acceptance pending. |
| 2026-12-03 | Shopee clip check of 7 jobs: Thai sub mid-word breaks (pythainlp missing) fixed + gated, pilltime opening re-read, windows.py rolling-caption word spans + speech VTT for build_v5; IU edits ported; then Fix's go: day digits, endcard top corners, sticker crop, auto-ok; live `5801f39`. |
| 2026-11-10 | Webhook platform off (route `clip`, port 8644, homepage `/webhooks/`, n8n Clip Intake inactive) — unused since 10-27 tests. |
| 2026-11-10 | Shopee clip flow review: Presenter Shots (n8n) never called on real runs (passive store, agent-optional); SKILL.md 109 KB; proposed mode-first Telegram flow + prompt-pack fallback. Advice only, nothing changed. |
| 2026-11-05 | `delegation.max_concurrent_children` 10 → 2 (volume config, hot-reload). Plugin `claude-subscription-directsdk-experimental` spawns one `claude` node process (~200 MB) per API call — contributing factor in the hang. Open: move subagents/vision off the plugin if pressure persists. |
| 2026-11-05 | Bump v0.22.5 → v0.22.7: node 22 → 26.12.1, drop corepack, profile.d PATH fix, engines preflight in `update-hermes.sh`. Deployed `7d10c55`. |
| 2026-11-05 | NAS-wide hang (swap thrash from 3-way hermes delegation, no OOM kill) → gateway 4g / dashboard 1g mem+swap fence, now persisted via compose (deployed). |
| 2026-10-27 | n8n → Hermes webhook push path (route `clip`, port 8644). Claude review: n8n intake was unauthenticated → token gate added on the n8n side. |
| 2026-10-21 | Chat tab reconnect loop: (1) DSM RP `:15063` missing WebSocket headers (fixed in DSM UI); (2) Dockerfile missing `HERMES_TUI_DIR`/`HERMES_NODE` → TUI rebuild attempt EACCES (fixed + deployed). |
| 2026-10-09 | `scripts/update-hermes.sh <tag>` now commits the `HERMES_REF` bump to `main` and pushes after deploy (guards: must be on `main`, not behind origin, compose file has no non-`HERMES_REF` changes). Runs from any cwd. (`803c63b`) Pending: uncommitted `HERMES_REF: v0.21.6` bump in compose — verify tag before running script. |
| 2026-08-19 | Bump to `v2026.8.18`; fix exit-126 crash loop by moving the uv-managed CPython 3.11 out of `/root` via `UV_PYTHON_INSTALL_DIR=/opt/uv-python` |
| 2026-07-02 | Fix dashboard crash loop on v2026.7.1: added `scripts/inject-dashboard-auth.sh` + `DASHBOARD_PASSWORD_HASH` env var via vault. Credentials in vault only. |
| 2026-06-02 | Approach A token tune: session_reset.idle_minutes 1440→15, agent.max_turns →20, agent.api_max_retries →1, image_input_mode →text, memory disabled (1-week trial), compression.threshold →0.80. Spec: `docs/superpowers/specs/2026-06-02-hermes-token-tuning-design.md`. Schema: `hermes-v2026.5.16-schema.md`. |
| 2026-05-30 | Pinned `HERMES_REF=v2026.5.16` to dodge s6-overlay migration that broke entrypoint after that tag |
| 2026-05-25 | Add `nginx:alpine` basic-auth sidecar on port 5063, dashboard moved to internal `9119` only |
| 2026-05-24 | สร้าง stack, deploy, new Telegram bot JaFixHermesBot |
| 2026-05-24 | Fix model config: add HERMES_HOME to compose env, fix YAML structure, set qwen/qwen3.6-plus |
