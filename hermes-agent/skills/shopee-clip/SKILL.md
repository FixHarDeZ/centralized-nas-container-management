---
name: shopee-clip
description: Use for EVERY Shopee clip order from Fix (ทำคลิป shopee, ทำคลิปจากลิงก์นี้, a product link or product photos with a clip request, gen ใหม่อีกคลิป). Also a clipjob button tap (✅/🔁 ช็อต, 🤖 ไอยูกด Flow แทน, 🏁 จบงาน). Asks the mode first, then routes to gameplay-clips or runs the Flow modes.
version: 2.0.0
author: Hermes (IU) + Fix
license: MIT
metadata:
  hermes:
    tags: [video, shopee, google-flow, affiliate, router]
    related_skills: [gameplay-clips, flow-driver]
---
# Shopee clip — router (Telegram only)

Fix orders every clip in Telegram. This skill asks the questions, runs intake, and hands off by mode.
`clipjob.py` holds the job state. Scripts: `/opt/data/skills/shopee-clip/scripts/` (S below).

## Ground rules for this skill
- **Source of truth is the repo** (`hermes-agent/skills/`); how a change is kept: `references/house-rules.md`
  → Skill sync. Runtime data: `/opt/data/clips/` (workdirs in `work/<job>`).
- **A missed gate is fixed in code, not in prose.** If you skipped a rule, add the check to `clipjob.py`
  (with a test) instead of adding another paragraph here. 15 KB budget, enforced by a test.
- File names are unique across the 3 clip skills: one not in this skill lives in flow-driver/gameplay-clips.

## Hard rules (every mode)
- No price, currency, discount or % anywhere: voiceover, subs, pills, cover, hashtags.
- CTA words (ลิงก์ / ใต้คลิป / ตะกร้า) only in the last shot or beat.
- Hashtags ≤150 chars, no CJK (`templates/hashtags.md`); basket link = https Shopee. Both go out as ONE tap-to-copy message (`deliver` runs `send_copy_buttons.py`), never fenced code.
- EN pills ≤2 words. Flow must draw no on-screen text (the block in `references/presenter-post.md`).
- One heavy job at a time (whisper, render, ffmpeg; 12 GB NAS, gateway fenced at 4 GB).
- Details + reasons: `references/house-rules.md` (read once per session before the first order).

## Flow of an order
0. `python3 S/clipjob.py status` lists open jobs — run it BEFORE inspecting any bare video from Fix
   (a clip with no caption is a shot coming back until `status` says otherwise, not a new order).
   Resume the job that message is about (a reply with a video, a ✅/🔁 tap, "ต่อ"), never from memory.
   Rows carry `stage` + `last`: after a context loss (refusal, reset, bare "ต่อ") continue from `last` + the
   workdir, never from `session_search`.
   Duplicate check: `grep -i "<product type word, not the brand>" /opt/data/clips/logs/clip-log.jsonl`; exit 1 = none, never `2>/dev/null`. Exit 0 is not yet a duplicate — print each hit WITH context
   (`grep -io ".\{0,15\}<word>.\{0,15\}"`) and read it first: a type word sits inside unrelated words
   (`บรา` inside `แถบราคา`, a price phrase), so only a hit whose surrounding TEXT names the product type counts. A duplicate is confirmed with Fix before any spend (it may ride on the
   board's ⚠️ line) — how to prove it and the three buttons: `references/run-mode-gates.md` → Duplicate order.
   Same game, other platform/edition/mode (🎬 vs 🧑) = no dup: new job (reuse the old sources).
   Then at once: `clipjob.py intake <job> --product "…" --link <url> [--mode …]`, and
   `clipjob.py note <job> "<done; next>"` after Q1, the photo gate and the board (🎬: `new` here instead).
1. **Intake** (before any question that costs time). Run
   `uv run --with pillow python S/intake_images.py <first image> /opt/data/clips/work/<job>` (the JOB workdir
   `intake` made — never the shared root), then do
   one vision pass on the sheet (`question=` only; `prompt=` is ignored). Take the sheet path from the JSON
   line the script prints (`sheet` key): it is `<workdir>/intake_sheet.jpg`, not a guessed `sheet.jpg` — a wrong
   path fails the vision call, and a failed call still burns the job's vision budget. The gateway already described each
   image: a single-image read only for a tile the sheet leaves unclear (at most 2). You need the product name and
   the basket link (a missing link is asked with Q1). Edge cases: `references/product-image-prep.md` → Intake sheet.
2. **Q1 — mode** (`clarify`, one question, buttons):
   `["🎬 footage จากวิดีโอทางการ (เกม/สินค้า, 0 เครดิต)", "🧑 presenter + graphic", "📦 graphic ล้วน (ภาพสินค้า ไม่มีคน)", "✋ มือ+สินค้า ลองใช้ให้ดู (ไม่เห็นหน้า)"]`.
   Do not guess from the product type. **Vocabulary in the order already names the mode → skip Q1:**
   `gameplay` / `ฟุตเตจ` / `footage` = 🎬, and `+ graphic` is not a mode — graphics are made in post in every
   mode. Rigid product (rack, shelf, device): add one line, Flow redrew its parts in 3 of 3 🧑/✋ jobs.
3. **Q2 — length, 🧑/📦/✋ only** (`clarify`, one question): `["10 วิ (แนะนำ)", "20 วิ", "30 วิ", "40 วิ"]`.
   **🎬 skips Q2** (gameplay-clips picks 15–50 s; a length Fix names wins).
   One shot = one Flow generation of 3–10 s, never 11–15 (3 credits/s; `house-rules.md` → Credits). N = ceil(length / 10); size each shot to its speech (`--seconds`); clip = sum of shots.
   A mode/length already named in the order is not asked again.
4. **🎬 → `clipjob.py new <job> --mode gameplay --product "…" --link <url>`, then load skill
   `gameplay-clips` and follow it.** No shots; it holds the state across resets (`note` at each stage)
   and ends with step 12's `deliver` (`--report` optional). Any other product reads its
   `references/product-footage.md` first (official brand video of the exact model only, gated by
   `source_check.py`). A revision of a delivered clip: `clipjob.py reopen <job> --reason …`, then
   `deliver` again (it logs a REVISED row). Stop reading here for 🎬.
5. **Photo gate (🧑/📦/✋; 🎬 product needs one clean photo for the sticker)** — `references/product-image-prep.md`
   (box/case: `scripts/box_crop.py` first; packshots, crops, cutouts). Clean = no price, promo,
   rating, UI, person or hands; a styled room is fine. Ad graphics are storyboard input only.
   **Crop budget: 2 vision checks**, all candidates on ONE sheet; every candidate clean AS IS = no question,
   `note` it and go to the board. Sheet build, the ask, no-clean-photo: `product-image-prep.md` → Photo gate.
   Under ~1000 px = drift risk on the board. References: `<workdir>/ref1.jpg …` (a crop); a photo passing AS IS
   is `--ref <workdir>/img1.jpg`.
6. **Storyboard** from `templates/storyboard.md`: N shots (seconds each from the speech, ≤10), the hook in shot 1 (`S/perf.py pick-hook --category <cat>`), CTA in the last shot.
   Shots after the first chain from the previous shot's last frame, with the continuity block repeated.
   Send it and wait for approval. This is a standing gate; "don't ask me" does not waive it
   (`references/run-mode-gates.md`). Send the board as its own message (`S/send_status.py`), `clipjob.py board <job> --hook-id <id>` (EVERY board sent) BEFORE the approval `clarify`, then approval + Q3 as TWO questions in ONE `clarify`
   (`references/run-mode-gates.md` → Board stamp).
   - 🧑: random pick from the roster, never the same face twice in a row, name the pick
     (`references/house-rules.md`); `new --character <name>` refuses a name with no portrait in
     `/opt/data/clips/characters/`. The Thai voiceover is spoken by the presenter inside Flow.
   - 📦: no person, no hands: hero shots, macro, texture, lifestyle set. The prompt says **no speech** (VO is
     added in post); write the VO script into the storyboard.
   - ✋: every 📦 step from here on (no speech, VO in post), but hands use the product in frame and no
     face ever shows. Read `references/hands-mode.md` first; step 10 needs `clipjob.py scan` before `ready`.
7. **Prompts → files.** Write `<workdir>/shot<K>.txt` for every shot. Build them from
   `templates/clip-prompt.md` + `templates/style-card.md` + the board's hook line,
   plus the no-on-screen-text block. A board's ⚠️ line carries its สำรอง — write THAT beat, not the risky one
   (`templates/clip-prompt.md`). **Never write the character's
   name (or any น้อง… name) outside the quoted voiceover** — Flow paints it on screen; `pack`/`reserve` refuse it. Then:
   `clipjob.py new <job> --mode presenter|product|hands --product "…" --link <url> --shots N [--seconds 8,6] [--ref <workdir>/ref1.jpg [--ref …]] [--character <name>]` (🧑 only; fills in the intake job). Credits (board, Q3): `clipjob.py cost --seconds 8,6` — standalone, because
   `cost <job>` before `new` reads an empty shot plan and prints 0. The ref is whatever path you pass: `intake`
   names it `img1.jpg`, so every downstream `--product` and plan.json `product` repeats THAT path, not the
   `ref1.jpg` the examples show. workdir = `/opt/data/clips/work/<job>`
8. **Q3 — who drives Flow** (`clarify`, one question, cost in the text):
   `["📝 เตรียม prompt ทีละช็อตให้ (ฟิกกดใน Flow เอง)", "🤖 ให้ไอยูลองทำใน Flow ให้เลย (≈<cost> เครดิต ถ้าติดจะสลับเป็นโหมด prompt ให้เอง)"]`.
   Unanswered / timed out = 📝 (zero spend), for ANY question that would spend credits. An order that says
   ให้ไอยูทำ/กดใน Flow เอง = auto, skip Q3 (cost still on the board). Record: `clipjob.py production <job>
   prompt|auto` right after `new` (refused at `intake`; never `fallback` for this — it locks out `auto`).
   Credits short after his tap ("Credit ไม่พอ"): `production <job> prompt` + `pack`; his figure beats the board's.
   Fix switches to 🤖 after `pack`, or changes the shot plan: `references/prompt-pack.md` → Switch / reshape.
9. **Shots.**
   - 📝: `clipjob.py pack <job>` sends the reference photos and one tagged prompt per shot. Then wait.
     Each video from Fix: reply to a prompt → `clipjob.py ingest <job> <file> --reply-text "<replied-to text>"`
     (pass the quote exactly as received — `ingest` parses only the `[ช็อต K · job]` tag, so a quote the
     gateway cut mid-prompt is still fine as-is; rebuilding/paraphrasing the body is what fails, and text with
     no tag = `not a reply to a shot prompt`); none → ask which shot (buttons),
     `--shot K` (one shot waiting = that K, no ask).
     **Fix's file IS his review:** `ingest` FIRST, then `clipjob.py ready <job> K --raw <file>`, NO
     vision/idcheck/scan (approved at
     once, no ✅/🔁); a new file replaces an approved shot. Full rules: `references/prompt-pack.md`.
   - 🤖: load skill `flow-driver` and follow it. It calls `reserve`/`submitted`/`submit-failed`/`trouble`.
     Start frame of shot K≥2 = `clipjob.py startframe <job> K` (🧑 skips a last frame without her face;
     `file` null = character chip + refs only). 📝 gets the same pick from `ingest`/`pack`.
     🤖 download fails and Fix sends the mp4: save as `shotK_raw.mp4`, step 10's `ready` (no `ingest`).
     `"FALLBACK": true` printed: close Chrome, one line to Fix (reason, credits, shots left), `pack`, go on as 📝.
     A paid failed shot gets its own 🔁 from `submit-failed`; wait for the tap.
10. **Per-shot review (🤖 only — 📝 ended at step 9).** `references/frame-check.md` first. `clipjob.py idcheck
    <job> K --raw <file>` → ONE vision call on its sheet: its `ask_vision` + the frame-check questions (Flow
    text, sub band, scale, planned action). Then `clipjob.py ready <job> K --raw <file> --frame pass|flag:<what>
    --identity match|drift:<part>|count:<2 vs 3 …>|presenter:<face/hair>`. `count:` = a part count differs (post cannot fix it; 🔁 goes first). ready runs ffprobe + (🧑)
    the repeats/CTA gates and sends ✅/🔁; a failed send → `ready <job> K --resend`.
    `decide --text` = button text only; his typed order → `clipjob.py decide <job> K approve|regen`. Never hand-edit the job JSON. On 🔁 regenerate via flow-driver;
    a regen that repeats the defect = stop: name it, credits spent, zero-credit options, wait for Fix.
    A 🔁 on shot K also asks Fix keep/regen for an already rendered shot K+1 (its start frame is gone); wait
    for that tap too. Shot 2 may render while shot 1 is reviewed only when shot 1 passed every gate.
11. **Post-production (graphics always).** `clipjob.py assemble-check <job>` prints the approved files in order — copy exactly those paths into the workdir (a leftover `shotK_raw.mp4` may be a rejected take).
    - 🧑: `references/presenter-rules.md` + `references/presenter-graphics.md`:
      `autogfx.py fx` → `presenter_fx` → `post_presenter` → `autogfx.py gfx` → `graphics_layer --report … --check`,
      then render. `autogfx` MEASURES every coordinate: never work one out by hand.
    - 📦/✋: `references/product-mode.md`: `product_build.py` (gameplay VO recipe), then
      `graphics_layer --report <workdir>/report.json`.
    - Read `report.json` and every `FLAG:` line, then a frame sheet `S/postsheet.py` (`references/frame-check.md`)
      and the cover: `references/poster-cover.md`.
12. **Deliver — one command, nothing else sends the final clip:**
    `clipjob.py deliver <job> --final <final.mp4> --report <report.json> --gfx <gfx.json> --hashtags "<tags>" --cover <cover.jpg> --caption "<short Thai caption>" --post-hook "<new line>" --comment "<new line>" --hook-id <id> --category <cat> [--notes "…"] [--ack "<flag>=<Fix's call>"]`
    It refuses on unapproved shots, empty graphics, bad hashtags, a repeated post hook/comment, a failed verify-clip,
    a cut 🎬 end-card title, or a report flag Fix has not decided (one he passed is not — put it in `--notes`).
    `--post-hook` / `--comment` (hooks.md → Post hook / Comment): another selling point than any hooks.md line
    or the spoken hook — the bigram match refuses rephrasings.
    Undecided flag: ask with its frame time; as-is = one `--ack "<flag>=<his
    call>"` per flag (`references/prompt-pack.md` → Deliver acks). Never edit `report.json`. A failed send =
    rerun it. No extra MEDIA/hashtag text. Last message has 🏁: no cleanup, end the turn (🤖: close
    Chrome first). A 🏁 tap → only `clipjob.py decide --text "<text>"`; no tap = it closes itself in 5 min.
12b. **Close-out with no clip** (Fix orders the skip, `status` shows no shot file): `references/run-mode-gates.md`
   → Close-out. Never stage or imply a clip.
12c. **Re-send of an already-delivered package** (`ขอคลิป hashtag และปักตะกร้า`, `สรุปอีกรอบ`): resolve WHICH
   clip first — `references/run-mode-gates.md` → Re-send.
13. Fix calls it off (`เลิกทำ` / `หยุด` / `พอแล้ว`, or `ไม่ผ่าน` + `ยกเลิก`) → `clipjob.py cancel <job> --reason …`,
    close Chrome, report `spent_shots`. `ไม่ผ่าน` alone = a failed shot review (✅/🔁), never a cancel.

**Vision budget per job** = **6 + 1 per auto shot** (🎬 = 8; split: house-rules):
`note`/`status` print `vision N/budget`; past it: decide + `note`. Chips = 0 vision →
`references/house-rules.md` → Vision budget.

## Talking to Fix
- One status line when something blocks, sent then, not at the end. Credit cost goes inside any question
  that spends credits. Short "ok/ได้" to your own go/no-go question = yes.
- **A long silent stretch also needs a line** (post, 🤖 browser drive, per-shot frame review): one short
  line at each stage transition — `references/house-rules.md` → Status lines.
- He reads on the phone: buttons over typing, no walls of text, never ask him to check a UI.
- **A real `FLAG` needs his call: ask once with `clarify`, then end the turn and wait** (no re-ask, no `--ack` for him;
  bundle flags into a pending clarify: `references/presenter-post.md` → Run gate).
- Senders parse no flags: `S/send_status.py` posts its FIRST argument as is (never `--help`).
