# hermes-agent Stack — Index

**สร้าง:** 2026-05-24  
**Port:** 5063 (external Nginx basic auth) → 9119 (dashboard internal)  
**Status:** 2026-11-30 ✅ — **LIVE synced `8ebf16a`** (13:4x, no restart; clone clean) + Hermes config `fallback_providers: [gemini/gemini-2.5-flash]` live (backup `config.yaml.bak-20261130`; free-tier GEMINI_API_KEY; turn-scoped). Built from the 11-30 check (Fix: "ทำตามที่แนะ"): HUD TRIAL adopted for publisher/platform channels + windows.py TIMER_RE; board gate ignores questions / new orders / Hermes background rows; `textsweep.py` ⚠️ text gate at `ready` (0 vision, ~17 s/shot); one reply keyboard for every open shot; footage CTA must show the product; windows.py parts for sources > 7 min; heartbeat quiet from job start; regressions fixed (subclear crash, spec kept through `new`, gateway wrappers stripped, intake spec scan order, linecheck moved subs). NOT shipped: product locator for black/white/grey refs (SIFT unreliable on Flow renders). IU live edits ported twice (17 + 5 merged). Watch next: text-gate false positives, board question refusals, keyboard, spec.at = board time, parts.json, Gemini fallback in agent.log. Lead: detect_repeats misses doubled phrases (deli-trash-can ×2, Fix by ear). Waiting on Fix: 1-vision product boxes y/n. Earlier 2026-11-30 🔎 — check of 15 jobs (onikuma IG UI, rs3 kiosk timer shipped). Earlier 2026-11-27 (closed) ✅ — all pushed, live synced `4a32f6a` (clone clean), no open job, no deploy, no restart pending. Waiting on Fix: keem 800A vs photo 300A (listing variant), wo-long date keep/drop, HUD TRIAL verdict, character-change status line (not built) + older proposals. Watch next: queue START (unproven live), `spec_conflict` at intake, sub/cut-out `moved off the product`, `--hud-ok`. Detail 2026-11-27 (6) ✅ — **LIVE synced `4a32f6a`** (no restart; `01263f9` + fix: Thai-glued numbers, `--ok` needs a Fix reply naming the number, cut-out avoids moved subs). Product-box avoidance needs a colourful ref (black/copper/chrome = "not located", old behaviour + note). Built Fix's 1+2: (1) spec-number gate `speccheck.py` — intake_images OCRs the photos (turned ±30/45/90°) vs the title's number+unit, conflict → `spec_conflict` at intake, `board` records, `pack`/`reserve`/`deliver` refuse the number (VO, caption, post hook, pills, subs, gfx, cover OCR) until `clipjob.py spec <job> --ok <token>` after Fix replies (live check on keem's photo: 800A vs 300A, 10.8 s); (2) held-product avoidance — autogfx hue box (muted colours OK, skin-like hues strict, black/white = not located) keeps the cut-out + headlines off it, `subclear.py` moves each sub off it (decker replay 80→37 %, 77→38 %), `report.json` `sub_rects` read by autogfx/graphics_layer. **Watch next 🧑 order:** `spec_conflict` at intake when the title has a number; post notes `moved off the product`. Earlier 2026-11-27 (5) 🔎 — checked keem / airnub / decker (🧑 10 s each, delivered): keem says 800A while Fix's photo prints 300A (IU saw it, never told Fix); airnub driver drifts to pistol-grip from ~2.5 s (Fix ✅); decker sticker sits on the held drill + headline/subs over it. 3/3 = our text over the held product → proposals: spec-number gate, product-box avoidance, status line on a character change (daily_log 11-27 (5)). Flow ≈44 credits until 29 พ.ย. 14:42. Earlier 2026-11-27 (4) ✅ — **LIVE synced `a62d553`** 16:3x (355 container tests, no restart: skills only). Fix on Fate: **(a) = real gameplay with HUD beats a short clean cut, from the next 🎬 order; Fate itself is NOT recut.** Built `windows.py --hud-ok` (short small strings ≤3 words / ≤14 chars / <6 % frame height, not dates = `hud`, never dirty; dialogue lines, banners/popups ≥6 %, big glyphs, dates + date reveal stay text). Replay on the TGS 2026 Saber capture (`youtu.be/6eSsDugfVlk`, 292 s): default STOP 1.2 s, `--hud-ok` USABLE 21.5 s in 8 battle windows. footage-sourcing §2 TRIAL: trailers STOP + a gameplay capture exists → build from it with `--hud-ok` without asking, clean trailer still first, delivery says `ใช้ gameplay จริง มี HUD ตามที่ฟิกเลือก (TRIAL)`; frame check accepts HUD under `hud_ok`. **Watch next 🎬 that runs short:** `--hud-ok` used, no clarify, the TRIAL line in the delivery → Fix adopts/drops. Also ported 5 live edits from airnub-screwdriver + decker-cordless-drill (both delivered/closed, not reviewed; first jobs on the new clipjob) `edccdef`; house-rules quota paragraphs → storyboard.md → Quota line (budget). Earlier 2026-11-27 (3) ✅ — **LIVE synced `97ed244`** 12:54 + ONE gateway restart (startup notification 12:55:13; fresh-process `t("gateway.busy.interrupting_head")` = "📥 รับคิวแล้วค่ะ", so the 11-26 locales overlay is live too). Live now: queue START after deliver/🏁, per-job vision + timing (`+รอคิว`), windows.py big glyph + date reveal. `--pull` gave 9 files: frame-check / house-rules / footage-sourcing = the snapshot already merged; presenter-graphics + storyboard 3-way vs the snapshot; 4 untouched files taken as-is (flow-driver character creation). IU's router edits broke the size gate (shopee-clip SKILL 16454 > 15360, flow-driver SKILL 8539 > 8192) → text moved to product-image-prep / prompt-pack / clipjob `new` refusal / character-prompt pointer (`97ed244`, 335 local + 354 container tests). keem-herm-loud-800a delivered 12:37, auto-closed 12:42 (not reviewed). **Watch next:** a queued order starts by itself after delivery; a queued job's vision count starts at the gate; first 🎬 windows.py run prints `date reveal` lines. Waiting on Fix: wo-long date keep/drop, proposals (daily_log 11-27). Earlier 2026-11-27 🛠 — check of 8 jobs (11-26 → 11-27) + fixes `6e693c9` / `d9764ef` (pushed, 335 tests), live since (3). Built: (1) `clipjob.queue_next`: deliver / 🏁 close `next` = START the queued order, never ask (wo-long sat 38 min until Fix typed ต่อ); (2) `queue_gate`: a queued job's vision + timing start at the job ahead's delivery, calls on another job's workdir never count, timing shows `+รอคิว` (barrel-pants skipped its frame sheet at a false 10/7; wo-long believed 8/8 with 2 of its own); (3) windows.py: big single glyph = text + 10 s date-reveal lead-in = text (Fate shipped giant "2"/"02"/"JA" date fragments); (4) 11 live doc edits ported, live "vision counter is per-SESSION" workaround replaced. Go-live: done in (3). Waiting on Fix: Fate recut (trailer alone = 8.4 s clean now → HUD gameplay ~20 s or a short cut), wo-long's on-screen date keep/drop, proposals (subs over a held product, tiny lower headline, windows.py visible-region OCR, core image prompt asks for Chinese, fashion post hooks restate the VO, a job parked on Fix counts as 'ahead'). Earlier 2026-11-26 (3) (closed) ✅ — all pushed (`c2969e6` + `83a1dbc` CJK fallback + notes), tree clean, no deploy. "รับคิวแล้ว" **NOT live** (live still `aa8170a`, no `/opt/data/locales/`; yuedpao-sleep open at close). Next session first: with no open job + ~5 min agent quiet → `make hermes-skills ARGS=--pull` → port → `make hermes-skills` → warn Fix (restart posts a startup notification) → `docker restart hermes-gateway` (i18n overlay is cached per process) → verify fresh-process `t()`. Gateway home = `/opt/data` (no profiles/). Gateway busy ack (English "⚡ Interrupting current task…") → Thai "📥 รับคิวแล้วค่ะ" for every mid-turn path via `hermes-agent/locales/en.yaml`; `clipjob.py intake` behind an open job sends "📥 รับคิวแล้วค่ะ · คิวที่ N ต่อจาก <job>" (no reply_markup) + `queued_behind`; heartbeat skips a queued job. Correction: mid-turn messages are NOT queued unseen — live `busy_input_mode: interrupt` stops the turn (photos) or redirects it (plain text). Waiting on Fix: FB Page token in vault, veto on 9 game hooks, other-category hook rewrite y/n, Reel description = post hook y/n. Watch next delivery: first 3-button copy message + `post_hook`; first order sent mid-turn after the restart. Earlier 2026-11-26 (closed) ✅ — all pushed (close `6bb87c8`), live synced `aa8170a`. Detail 2026-11-26 (2) 🛠 — 🪝 post-hook copy button (`deliver --post-hook`, required, novelty-gated vs hooks.md lines + earlier post hooks) + metroid live edits ported (`064d205`, pushed, 322 tests) — **live synced `aa8170a`** after village-shade closed (its board = first `--hook-id`, game-5); first 3-button copy message = next delivery. Offered: heartbeat "รับคิวแล้ว" for links sent mid-turn. Earlier 2026-11-26 🛠 — Fix: presenter hooks repeat → game hooks rewritten (9, each on a game-only fact, เบื่อ/จำเจ banned) + `perf.py pick-hook` family-only window counting every boarded hook + `clipjob.py board --hook-id` required (`f6d48e9`, pushed, 309 tests) — **live synced `fddb96d`** 07:4x after metroid closed (hook picking rules moved to hooks.md for the doc budgets); watch the next 🧑 game board for `--hook-id` + a game-specific hook. Earlier 2026-11-25 (3) 🛠 — presenter pills slide beside her head (`7ad72bb`, pushed, replay-verified on yuedpao; CTA with no side room → `report.json` `headlines` → autogfx) — **live synced `f8a726c`** 23:00 after grand-bazaar-ps5 closed (330 container tests); watch next 🧑 order for `pill_slots` notes. FB Reels: Fix = Page + Shopee Affiliates works + ไอยูอัปร่าง/Fix ปักตะกร้า → `reels.py` + `clipjob.py reel` (`a6658e9`, dormant) — waiting on Fix's Page token in vault `stacks.hermes_agent.facebook.*`, then test draft. Earlier 2026-11-25 (2) 🛠 — Fix: "ทำทั้งหมด": 7 proposals built `9963564` (pushed, 291 tests): `prodcheck.py` pixel drift check in idcheck/📝 ready (`--pixel-ok`), heartbeat photo-gate cap 30 min, `box_crop` border fix + `badges`/`--paint-badge`, `clipjob plate` + reserve gate, intake clock 20-min lookback, segplan multi-table + windows `--song`/`--ocr-step`, number subs (digits + count/unit glue), `.venv/` untracked. Review fixes `292fb95` (prodcheck per-object tracks, segplan `--audio` + block bed, build_v5 master-only gap check) + metroid live edits ported by 3-way merge `719ed9a`. **Live synced `a4672e9`** 20:46 after yuedpao-rushbag closed (no drift, 314 container tests; live prod_check smoke on cal-d = change ΔE 35, 15 s). yuedpao-rushbag = first scene-plate TRIAL run (plate used, 65 min, 30 cr); plate verdict backfilled so the gate stops asking — Fix decides adopt/remove. Earlier 2026-11-25 🔎 — checked 6 jobs (11-24 pm → 11-25, all delivered); **both 🧑 clips shipped box drift** (cal-d-protein colours, idcheck vision said MATCH; kiiz cartoon/top band, Fix-approved 📝); slow = cal-d photo gate 3 h of hand pixel probes on an "x2" badge (never asked Fix) + gta6 footage 2.7 h (segplan one table, build_v5 source reads, lyrics as speech) + gta6 `started` from a cancelled order (+3 h phantom). 9 live edits ported `7be59bb` + `496b651` (photo gate: both checks spent / measured pass not clean → clarify Fix), pushed, **live synced `496b651`** (285 tests). Fix: keep or drop the live badge paint recipe. Plate TRIAL skipped silently on cal-d. 7 proposals waiting for Fix (daily_log 11-25). Clone: `.venv/` tracked in git re-dirties on every sync. Earlier: 2026-11-24 (closed) ✅ — session closed, all pushed, live synced `85b1b76`, no open job, no deploy. Waiting on Fix: Flow project back to Omni 1.2; 0-credit rebuild of ps2-hdd-175-pres (y/n); 3 open items (max-iterations with two jobs, Chinese image pre-analysis, close-up pills). Watch next order: plate TRIAL, number subs, box_crop panels, refusal → 1.1, pack `warn`. Detail of the day: **live synced `85b1b76`** (285 container tests; pack `warn` + per-run Omni 1.2 check added after `3071842`); NAS clone stash@{0} = 11-24 pm live edits (ported). Review of ps2-hdd-175 (✋ 🤖) + ps2-hdd-175-pres (🧑 📝), both delivered: (1) subs mistimed numbers in both — `thainum.py` (numbers as spoken + Whisper split-digit merge) in `post_presenter.norm` and `vo_split.estimate_bounds` (`a9b9822`; -pres re-run: 0 flags, เลือกได้ 6.20–7.20 / numbers 7.24–10.30; ✋ take re-cuts 3.50/4.97/9.39 unaided); (2) Omni 1.2 refused -pres shot 2 4× (refunded), Omni 1.1 rendered it — refusal order = model switch first (`3071842` pitfalls + prompt-pack), `pack --no-start-frame`, `ingest --credits`; real -pres spend 27 not 36 (shot 2 = 9 on 1.1; clipjob refuses notes on delivered jobs, row not edited); (3) `box_crop.py` panels (gutter XY-cut) for collages; (4) board: one open revision question, order-text selling points; second job's 📝 packed at once. Plate TRIAL armed for next 🤖 🧑/✋ order (`6f330c5`). Not built: max-iterations stop at 12:20 (two jobs in one session), gateway image pre-analysis comes back in Chinese, pills dropped on close-up presenter. Earlier 2026-11-24 (2) 🛠 — proposals 1-4 built + pushed (`06d77c1` autogfx --punch-at/--product-sticker/--headline, `a7fffe4`+`1d00cc6` clip_heartbeat, `2e720d3` cover_check.py, `3a15767` scene-plate experiment doc); **heartbeat cron LIVE** (every 5m, no-agent, `/opt/data/scripts/clip_heartbeat.py`); skills were not synced then ( live `08394cc`; container gate 274 passed on HEAD) — stash the clone's 3 pulled files, `--pull`, then `make hermes-skills`. Nano Banana plate: Fix read Image tab = **0 credits**, no A/B — **TRIAL on the next 🤖 🧑/✋ order** (`6f330c5`: flow-driver SKILL pointer + scene-plate.md; remove the pointer or adopt into router step 9 after Fix's verdict). Earlier 2026-11-24: huawei-watchfit5 checked (post 109 min = graphics the board promised but autogfx cannot place; 73 min silent, Fix "ค้างไหม"); 3 live edits ported + CJK gate moved into `send_status.py` (`41cc172`, pushed, 214 tests) — **not synced** (ps2-hdd-175 open; live still `08394cc`, so `ff12f1c` waits too; stash the 3 pulled files in the NAS clone, `--pull` first). Nano Banana plate idea: not built, credit cost unverified, product must stay the real photo. Proposals in daily_log 11-24. Earlier: 2026-11-23 (3) 🔎 — check of pepita/chihuahua/tinzshop-zelda/ps5 (all delivered, CTA heard, board gate held); 8 live edits ported + `## Board stamp` in run-mode-gates (`08394cc`, synced, 209 tests); vision latency = reasoning tokens (Hermes prefix 324–395 s vs `thinking` disabled 17–21 s, `reasoning_effort: low` ignored); 6 proposals waiting for Fix (daily_log 11-23 (3)); vault xiaomi key is dead, Hermes runs on `/opt/data/.env` key. Earlier: 2026-11-23 (2) (closed) ✅ — all pushed (`4aca3cc`+close), tree clean, no open job, no deploy; 🤖 takeover button + tunes 1-3, commits `f6a5e18` (7 live edits ported), `8671e1e` (📝 pack → `🤖 ไอยูกด Flow แทน · <job>` reply button; tap = `clipjob.py decide --text` → auto, packed→pending; kept on start-frame/gate notes; none after fallback; live edit `pending-work-triage` line 16 routes the tap, backup `SKILL.md.bak-20261123`), `2ec4755` + `d1289aa` (**board gate**: `clipjob.py board` stamp before the approval clarify, Flow `new` needs a Fix reply after it in state.db, revise/cancel answers refused; **VO rate gate** 12 Thai c/s, 11.5 final shot, `VO_DENSE_OK`; **`flow-driver/scripts/chipcheck.py`** pixel chip identity, 0 vision, exit 0/1/3/4), pushed. Live synced `fd9be45` (209 container tests) after genme-fly-duck-tee closed; `fd9be45` also ports 3 genme live edits. NAS clone has 2 stashes of already-ported live edits. Watch next orders: `board` before the clarify, `new` refusals, vo_rate refusals, chipcheck exits + vision count, 🤖 tap. Open: plaid spent 60 cr on an unanswered board (now gated); genme CTA skipped (12.2 c/s, before the gate). Earlier: 2026-11-23 (closed) ✅ — check of wellux (🧑) + oblivion (🎬) then tunes 1-7: commits `484c504` (6 live edits ported), `edd3849`, `9b8f78d`; end-card `crop` key + `endcard_crop.py`, rect OCR, white-flash gate, whisper in windows.py, `box_crop.py`, clipjob vision count + `stage`. Earlier: 2026-11-22 (closed) ✅ — all pushed (`8cafddd`+close), tree clean, no open job, no deploy; check of 18 jobs (11-19pm→11-22) then tunes 1-7 + Fix's rule, live synced `5fb7c31` (173 tests), pushed, no deploy. **📝 = Fix's reply is his review**: `ready JOB K --raw F` approves at once (no vision/idcheck/✅🔁). Gates added: Thai name in prompt refused, presenter needs a portrait, 🎬 end card `wide` from the full frame (build_v5) + edge-OCR at deliver (`endcard_check.py`), `--identity count:/presenter:`, 📝 credits estimated (`credits_est`), `reshape` before any render, cover = one `check_sheet` vision call, vision budget per job. Watch next orders: 📝 shots approved without a tap, no name in prompts, end-card gate, cover calls ≤2. Open: mario/gta6 CTA without product, น้องเอิร์ธ portrait. Earlier: 2026-11-19 (closed) ✅ — all pushed, live synced `dcbd9b2`, no open job, no deploy. checked the 11-18/19 jobs (5 delivered, 3 🧑 cancelled ≈144 cr), then tunes 1-3: **`clipjob idcheck` + `ready --identity`** (ref vs 6 frames, code-gated), **face-aware start frame** (`facecheck.py` Haar+skin, `startframe` cmd; 🧑 skips a hands-only last frame), **`clipjob intake`** (job row from the first minute; mimo `content_filter` → next turn `history=0`, 12× since 11-12), **windows.py EOF grab fix** + long-command rule (foreground ≤600 s, no `pgrep -f`). Commits `5de6c1e` (9 live edits), `059aea8`, `dcbd9b2`; pushed, live synced `dcbd9b2`, no deploy. Watch next order: intake at step 1, idcheck used, DRIFT in review. Open (Fix): real Flow credit plan (house-rules 50/day looks stale), flexible products (cables) in 🧑, 🎬 product must appear in CTA footage (zelda showed Joy-Con). Earlier: 2026-11-18 (2, closed) ✅ — all pushed, live synced `0687642`, no open job, no deploy. 5 delivered covers rebuilt + resent (D2, GT6, Lego HP → Fix + Secretary; D.Branner, Nikos → Secretary only; v1 kept as `finals/<job>_cover.v1.jpg`). **poster cover detail slots** (`f5a7b4c`, synced `0687642`): Fix's 3 covers had mush/meaningless/cut-off circles (720p frame crops upscaled, a golf-map circle with no map, case art squared). `make_poster_cover.py` now refuses upscaled slots + non-square circles, adds `"shape": "card"` (whole picture), trims padding, bigger 1–2 slots; recipe: listing detail photo first + blind per-slot vision check. v2 covers rebuilt and resent. Hermes' 7 live edits ported (`0687642`). Watch next order: listing photos in slots, `card` for case art. Earlier: **footage windows by script** (`gameplay-clips/scripts/windows.py`, `b40cf8d`, synced): lego-hp 🎬 took 535 min because Hermes joined VTT/whisper/OCR/luma/VAD/vision maps in its head for 6.5 h (100–200k chars reasoning a turn); the script does it in ~4 min (real trailer: 43.7 s / 9 windows, matches the hand pick) + one labelled sheet for one vision call; SKILL step 4 makes it the default, ≤3 sources then ask Fix. **VO pause gate scales** (`vo_gates.gap_need`: 1 gap >0.25 s per 5 s; the fixed 4 made a 10 s 📦 clip ask Fix twice, 21 min). **clarify waits count in `wait_fix_min`** (`clipjob.clarify_spans` reads `state.db`). First real 📦 order (nikos-bath-toy, 101 min) delivered clean. All pushed, live synced `b40cf8d`, no deploy. Watch next 🎬: windows.py used, footage-stage minutes. Earlier status: 2026-11-17 (closed) ✅ — all pushed (`3a5f91c`), live synced `d2eaf38`, no open job; watch next orders for `pauses used` ≥0.15 s and the Secretary copy from `execute_code` delivers. **Secretary copy fixed for execute_code delivers** (`d2eaf38`, synced; d-branner resent) + **gameplay VO no longer pauses mid-word** (`vo_split.py`, `ba9faee`, synced; cuts the whole Gemini take at real line pauses; verified on 3 shipped takes; delivered clips not re-rendered). Before that: **poster cover for every clip** (`make_poster_cover.py`, `references/poster-cover.md`, `5072539`, synced, 11 tests; Fix approved, not enforced by `deliver`, unproven on a real order) + **Secretary copy now carries the cover** (`08c6158`, live send verified). Earlier status: 2026-11-16 (late) ✅ — **pills off the face + product above the sub band** (`431d111`, synced, 98 tests): `post_presenter.py` runs `pillclear.py` (skin share under the pill; a pill on a close-up face moves inside its scene or is dropped, `NOTE:` lines in `report.json` `notes`, never blocks deliver, `NO_PILL_CLEAR=1` off); `clip-prompt.md` holding-height line (beside her cheek, never chest height = sub band y 700–835) + `frame-check.md` question. Checked dettol / venita / mhwilds of 11-16: all delivered clean; after the tune 212–408 reasoning tokens per call (was ~1.9k), post 9–13 min (hatari 169), `autogfx` used; 🏁 button works (tap 8 s, auto close 5 min), but a post-turn skill-patch pass can hold a tap for 9 min. **Session closed 2026-11-16 late; all pushed, no open job.** Open: hook card skipped on a busy room (Fix decides), a moved pill on a real order, start frame on 📝 still unproven, Hermes `MEMORY.md` over its limit (2289/2200). Earlier that evening — **🏁 จบงาน button**: `clipjob.py deliver` ends on a `🏁 จบงาน · <job>` reply button and a detached sleeper runs `clipjob.py close` 5 min later (tap → `decide --text`; job-scoped junk only, revision set + cover + workdir kept; `reopen`/re-deliver void the timer; overdue closes swept by any clipjob call). Router/gameplay: no cleanup after deliver. Live edit `pending-work-triage` routes 🏁 + typed จบงาน to `clipjob close`. Synced `d7993c1`, 92 tests, pushed. Unproven on a real order (first: `venita-sunscreen`). **Session closed 2026-11-16 evening; all pushed (`9d03a19`+).** Open for Fix: end Hermes session at close? older workdir / global sweep? Earlier 2026-11-16 — checked the 7 clips of 11-15/16, then tuned (Fix: "ทำตามแนะนำ"). Live, synced at the `autogfx` fix commit after `29f749d` (84 tests in the container): **`scripts/autogfx.py`** drafts `fx<N>.json` + `gfx.json` from measurements (face boxes, hook card, punch, stickers; ~20 s a call; an element with no measured place is skipped, never guessed) — router step 11 and `presenter-graphics.md` point at it; `clipjob.py deliver` keeps final + cover 7 days in `/opt/data/clips/finals/`; `ingest` sends shot K's last frame as shot K+1's start frame (📝); text-free Flow style card / clip-prompt / styles presets; cleanup runs from outside the deleted workdir; `wait_fix_min` = union of waits. Config (backup `/opt/data/config.yaml.bak-20261116`): `agent.reasoning_effort` medium → **low**, `session_reset.idle_minutes` 15 → **180**. **Session closed 2026-11-16; all commits pushed (`da34f10`) after Fix re-ran `gh auth login` + `gh auth setup-git`.** Measured: 720p = 3 cr/s (Flow panel `6 Sec … 18 credits`), Flow offers 4/6/8/10 s. Portraits: 12 files in `/opt/data/clips/characters/`, checked. **Verify on the next 🧑 order:** Flow draws no pills with the new card; the start-frame photo arrives and shot 2 keeps the room; `autogfx` is used and post time drops (hatari post = 169 min); reasoning tokens per API call vs ~1.9k before, and the frame gate still flags real defects on `low`; `finals/` holds the clip. Still open: `.v.jpg` + one-vision-per-batch ignored (33 of 190 calls, 32 parallel); a ✅ tap that lands mid-turn is replayed after the turn; 📝 jobs log `credits: null`. Earlier: sync refuses unpulled live edits, tuning starts with `--pull`; ✋ `hands` mode + `clipjob.py scan`; `agent.max_turns: 250`; `HERMES_REF=v0.23.1`; webhook OFF; vision = `provider: xiaomi` + `mimo-v2.6-flash`; main model `mimo-v2.6-flash`; rollback image `hermes-agent:v0.22.7-rollback`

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
clone and is test-gated (`DOC_BUDGETS`: router ≤15 KB, house-rules ≤20 KB, gameplay SKILL ≤30 KB, flow-driver ≤8 KB).
Runtime data: `/opt/data/clips/jobs` (clipjob state), `/opt/data/clips/logs` (clip-log, delivery-log, perf-log),
`/opt/data/clips/flow-state` (Flow project roster/edit ids), `/opt/data/clips/work/<job>` (durable job workdir —
scratch is pruned ~24 h). Old skill archived at `/opt/data/skills-archive/flow-shopee-clips`.
Flow: Q1 mode (🎬 footage from official videos — games + brand product films / 🧑 presenter+graphic / 📦 graphic ล้วน;
rigid products get a drift warning) → Q2 length for 🧑/📦 (N = length/10 s shots; 🎬 skips Q2 and picks 15–50 s from the usable footage, Fix 2026-11-12) → photo gate → storyboard (+ product-identity
checklist) → Q3 📝 prompt pack / 🤖 auto (auto falls back to 📝 itself) → `clipjob.py ready/decide` per shot → post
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
Added 2026-11-15: one shot = 3–10 s (`new --seconds 8,6`, default 10), model `Omni 1.2 Flash`, `clipjob.py cost`; character portraits for the second account live in `/opt/data/clips/characters/<name>.jpg` (per-account rosters; `flow-driver/templates/character-prompt.md`).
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
