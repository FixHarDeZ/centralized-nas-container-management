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

`clipjob.py` holds the job state. Scripts: `/opt/data/skills/shopee-clip/scripts/` (S below).

## Ground rules for this skill
- **Source of truth is the repo** (`hermes-agent/skills/`); how a change is kept: `references/house-rules.md`
  → Skill sync. Runtime data: `/opt/data/clips/` (workdirs in `work/<job>`).
- **A missed gate is fixed in code (`clipjob.py` + a test), not another paragraph here** (15 KB budget, tested).
- File names are unique across the 3 clip skills (not here = flow-driver/gameplay-clips).

## Hard rules (every mode)
- No price, currency, discount or % anywhere: voiceover, subs, pills, cover, hashtags. A price-angle brief is no
  waiver (`references/run-mode-gates.md` → Price-angle brief).
- No link CTA anywhere (ลิงก์ / ใต้คลิป / `Link below!`, Fix 12-04): house-rules → No link CTA.
- Hashtags ≤150 chars, no CJK (`templates/hashtags.md`); basket link = https Shopee. Both go out as ONE tap-to-copy message from `deliver`, never fenced code.
- EN pills ≤2 words. Flow must draw no on-screen text (the block in `references/presenter-post.md`).
- One heavy job at a time (whisper, render, ffmpeg; 12 GB NAS, gateway fenced at 4 GB).
- Details + reasons: `references/house-rules.md` (read once per session).

## Flow of an order
0. `python3 S/clipjob.py status` lists open jobs — run it BEFORE inspecting any bare video from Fix
   (a caption-less clip is a returning shot until `status` says otherwise).
   Resume the job that message is about (a reply with a video, a ✅/🔁 tap, "ต่อ"), not from memory.
   After a context loss continue from the row's `last` + the workdir, never `session_search`.
   Duplicate check: `grep -i "<most specific type noun>" /opt/data/clips/logs/clip-log.jsonl` (exit 1 = none, no
   `2>/dev/null`), then the BRAND; a hit is confirmed with Fix before any spend (may ride on the ⚠️ line); not a
   duplicate: `references/run-mode-gates.md` → Duplicate order.
   Then at once: `clipjob.py intake <job> --product "…" --link <url> [--mode …]`, and
   `clipjob.py note <job> "<done; next>"` after Q1, the photo gate and the board (🎬: `new` here instead).
1. **Intake** (before any question that costs time). After step 0's `clipjob.py intake` (it makes the workdir):
   `uv run --with pillow python S/intake_images.py <first image> /opt/data/clips/work/<job>` (never the shared
   root `/opt/data/clips/work`), then one
   vision pass on the printed `sheet` key (`question=` only, `prompt=` is ignored; a guessed path burns a slot). The gateway already described each
   image: a single-image read only for a tile the sheet leaves unclear (at most 2). You need the product name and
   the basket link (a missing link is asked with Q1). Edge cases: `references/product-image-prep.md` → Intake sheet.
2. **Q1 — mode** (`clarify`, one question, buttons, max 4):
   `["🎬 footage จากวิดีโอทางการ (เกม/สินค้า, 0 เครดิต)", "🧑 presenter + graphic", "📦 graphic ล้วน (ภาพสินค้า ไม่มีคน)", "✋ มือ+สินค้า ลองใช้ให้ดู (ไม่เห็นหน้า)"]`.
   Kids' product used with a child: swap ✋ (🎬 for a non-game) for `"👩‍👧 แม่+ลูก (สินค้าเด็ก)"` (`references/kids-mode.md`).
   Never guess from the product type. **One mode word → skip Q1:** `gameplay`/`ฟุตเตจ`/`footage` = 🎬, `presenter`
   = 🧑; `+ graphic` = no mode. Cues for two modes → ask (`references/run-mode-gates.md` → Mode cues). Rigid product: add one line (Flow redrew its parts 3 of 3).
3. **Q2 — length, 🧑/📦/✋ only** (`clarify`): `["8 วิ (แนะนำ)", "16 วิ", "24 วิ", "32 วิ"]`
   (order says `omni`: 10/20/30/40 วิ). **🎬 skips Q2** (15–50 s from footage).
   **Model** (`house-rules.md` → Credits): Veo 3.1 Lite default = ~8 s shots, 10 cr each, N = round(length / 8);
   Omni 1.2 on Fix's pick = 3–10 s shots (`--seconds`), 3 cr/s. Clip = sum of shots.
   A mode/length named in the order is not asked.
4. **🎬 → `clipjob.py new <job> --mode gameplay --product "…" --link <url>`, then load skill
   `gameplay-clips` and follow it.** No shots; `note` at each stage (state across resets);
   ends with step 12's `deliver`. Any other product reads its
   `references/product-footage.md` first (official brand video of the exact model only, gated by
   `source_check.py`). A revision of a delivered clip: `clipjob.py reopen <job> --reason …`, then
   `deliver` again (logs REVISED). Stop reading here for 🎬.
5. **Photo gate (🧑/📦/✋; 🎬 product needs one clean photo for the sticker)** — `references/product-image-prep.md`
   (box/case: `scripts/box_crop.py` first; packshots, crops, cutouts). Clean = no price, promo,
   rating, UI, person or hands; a styled room is fine. Ad graphics are storyboard input only.
   **Crop budget: 2 vision checks**, all candidates on ONE sheet; every candidate clean AS IS = no question,
   `note` it and go to the board. Sheet build, the ask, no-clean-photo: `product-image-prep.md` → Photo gate.
   Under ~1000 px = drift risk on the board (product-filling lifestyle photo excepted: `product-image-prep.md`).
   References: `<workdir>/ref1.jpg …`; a photo passing AS IS is COPIED to `ref1.jpg` (post reads `refN.jpg` only).
   **Real size:** `clipjob.py size <job> "<listing size>"` or `--unknown "<why>"` (`shots` needs it).
6. **Storyboard** from `templates/storyboard.md`: N shots (Lite 8 s each; Omni from the speech, ≤10), the hook in shot 1 (`S/perf.py pick-hook --category <cat>`), the last shot ends on the product.
   Shots after the first chain from the previous shot's last frame, with the continuity block repeated.
   Wait for approval (standing gate; "don't ask me" does not waive it). Send the board as its own message (`S/send_status.py`), `clipjob.py board <job> --hook-id <id>` (EVERY board sent) BEFORE the approval `clarify`, then approval + Q3 + model
   (`board --check`'s `model_question` options, (แนะนำ) where it puts it) in ONE `clarify`; a question
   a `note` already answers is not asked (`references/run-mode-gates.md` → Board stamp, partial revision).
   Stamp the opener ACTUALLY on the board (one-way; `templates/storyboard.md`).
   - 🧑: `clipjob.py pick-character` (female pool, not by hand); `new --character` refuses any other face unless
     `CLIPJOB_CHAR_OK=1`. A gender-only order (ตัวละครผู้ชาย) = `templates/storyboard.md` → Character pick, never a
     clarify. She speaks the Thai VO inside Flow. Look line: storyboard → Character pick.
   - 🧑 kids' product used with a child: mother + child cast, category `kids` (`references/kids-mode.md`).
   - 📦: no person, no hands: hero shots, macro, texture, lifestyle set. The prompt says **no speech** (VO is
     added in post); write the VO script into the storyboard.
   - ✋: every 📦 step from here on (no speech, VO in post), but hands use the product in frame and no
     face ever shows. Read `references/hands-mode.md` first; step 10 needs `clipjob.py scan` before `ready`.
7. **Prompts → files.** Write `<workdir>/shots.json` (schema: `scripts/shotbuild.py`); after `new` below,
   `clipjob.py shots <job> --spec <workdir>/shots.json` writes every `shot<K>.txt` with the fixed blocks + runs the pack
   gates — never copy an old job's files. Fit VO first: `clipjob.py vofit "<line>"… --seconds 8,8`; every line inside the `fits` range `board --check` prints (over max = refused: cut words BEFORE the board). A board's ⚠️ line carries its สำรอง — write THAT beat, not the risky one
   (`templates/clip-prompt.md`). **Character / น้อง… names only inside the
   quoted voiceover** (Flow paints them; `pack`/`reserve` refuse). Order voice (dialect/persona) binds even if the board's VO omits it (`templates/clip-prompt.md`). Then:
   `clipjob.py new <job> --mode presenter|product|hands --product "…" --link <url> --shots N [--model omni --seconds 8,6] [--ref <workdir>/ref1.jpg [--ref …]] [--character <name>]` (🧑 only; fills in the intake job).
   Credits: `clipjob.py cost --shots N` (Omni:
   `--model omni --seconds 8,6`); a later switch = `clipjob.py model`; later `--product` / plan `product` = the `--ref` path you passed. workdir = `/opt/data/clips/work/<job>`
8. **Q3 — who drives Flow** (`clarify`, one question, cost in the text):
   `["📝 เตรียม prompt ทีละช็อตให้ (ฟิกกดใน Flow เอง)", "🤖 ให้ไอยูลองทำใน Flow ให้เลย (≈<cost> เครดิต ถ้าติดจะสลับเป็นโหมด prompt ให้เอง)"]`.
   Unanswered / timed out = 📝 (zero spend), for ANY question that would spend credits. An order that says
   ให้ไอยูทำ/กดใน Flow เอง = auto, skip Q3 (cost still on the board). Record: `clipjob.py production <job>
   prompt|auto` right after `new` (refused at `intake`; never `fallback` for this — it locks out `auto`).
   `still at intake: …` = run `new` first (wrong order, never re-ask Fix).
   Credits short after his tap: `references/prompt-pack.md` → Credits.
   Fix switches to 🤖 after `pack`, or changes the shot plan: `references/prompt-pack.md` → Switch / reshape.
9. **Shots.**
   - 📝: `clipjob.py pack <job>` sends the reference photos and one tagged prompt per shot. Then wait.
     Each video from Fix: reply to a prompt → `clipjob.py ingest <job> <file> --reply-text "<replied-to text>" --caption "<his caption>"`
     (quote as received, even cut); no reply → ask which shot (buttons) → `--shot K` (one waiting: no ask).
     **Fix's file IS his review:** `ingest` FIRST, then `clipjob.py ready <job> K --raw <file>`, NO
     vision/idcheck/scan (approved at once); a new file replaces an approved shot. `--raw` = the path `ingest` printed, never
     Fix's cache path. A `🔢 N รอบ · ช็อต K · <job>` tap → `clipjob.py tries <job> --tap "<text>"`. Rules: `references/prompt-pack.md`.
   - 🤖: load skill `flow-driver` and follow it. It calls `reserve`/`submitted`/`submit-failed`/`trouble`.
     Start frame of shot K≥2 = `clipjob.py startframe <job> K` (🧑 skips a last frame without her face;
     `file` null = character chip + refs only). 📝 gets the same pick from `ingest`/`pack`.
     🤖 download fails, Fix sends the mp4: `shotK_raw.mp4` → step 10 `ready` (no `ingest`).
     Fix chose 🤖 → exhaust the driver's retries before `"FALLBACK": true` (flow-driver `references/pitfalls.md` → Upload retry). On FALLBACK: close Chrome, one line to Fix (reason, credits, shots left), `pack`, go on as 📝.
     A paid failed shot gets its own 🔁 from `submit-failed`; wait for the tap.
10. **Per-shot review (🤖 only — 📝 ended at step 9):** `references/frame-check.md` → 🤖 per-shot review
    (idcheck → `ready --frame/--identity` → ✅/🔁; never hand-edit the job JSON).
11. **Post-production (graphics always).** `clipjob.py assemble-check <job>` prints the approved files in order — copy exactly those (a leftover `shotK_raw.mp4` may be a rejected take).
    - 🧑: `references/presenter-rules.md` + `references/presenter-graphics.md`:
      `autogfx.py fx` → `presenter_fx` → `post_presenter` → `autogfx.py gfx` → `graphics_layer --report … --check`,
      then render. `autogfx` measures every coordinate (never by hand).
    - 📦/✋: `references/product-mode.md`: `product_build.py` (gameplay VO recipe), then
      `graphics_layer --report <workdir>/report.json`.
    - Read `report.json` and every `FLAG:` line, then ONE sheet `S/postsheet.py --out <sheet>.jpg` with every burned
      element at `--at <start+0.3>=<label>` (`references/frame-check.md`), then the cover
      (`references/poster-cover.md`).
12. **Deliver — one command, nothing else sends the final clip:**
    `clipjob.py deliver <job> --final <final.mp4> --report <report.json> --gfx <gfx.json> --hashtags "<tags>" --cover <cover.jpg> --caption "<short Thai caption>" --post-hook "<new line>" --comment "<new line>" --hook-id <id> --category <cat> [--identity match|drift:<what>@<s>] [--notes "…"] [--ack "<flag>=<Fix's call>"]`
    It refuses on any failed gate or a report flag Fix has not decided (one he passed: put it in `--notes`).
    `--identity` is required with refs; 📝 = one `postsheet.py --ref` read (`references/frame-check.md` → Product identity).
    `--post-hook` / `--comment`: `templates/hooks.md` → Post hook / Comment (a rephrasing is refused).
    Undecided flag: ask with its frame time; as-is = `--ack "<flag>=<his call>"` each (`references/prompt-pack.md`
    → Deliver acks). Never edit `report.json`. Run in `terminal` (`timeout 560`); failed send = rerun (`references/long-commands.md`).
    No extra MEDIA/hashtag text. Last message has 🏁: no cleanup, end the turn (🤖: close
    Chrome first). A 🏁 tap → only `clipjob.py decide --text "<text>"`; no tap = it closes itself in 5 min.
12b. **Close-out with no clip** (Fix orders the skip, `status` shows no shot file): `references/run-mode-gates.md`
   → Close-out. Never stage or imply a clip.
12c. **Re-send of a delivered package** (`ขอคลิป hashtag และปักตะกร้า`): `references/run-mode-gates.md` → Re-send.
13. Fix calls it off (`เลิกทำ` / `หยุด` / `พอแล้ว`, or `ไม่ผ่าน` + `ยกเลิก`) → `clipjob.py cancel <job> --reason …`,
    close Chrome, report `spent_shots`. `ไม่ผ่าน` alone = a failed shot review (✅/🔁), never a cancel.

**Vision budget per job** = **6 + 1 per auto shot** (🎬 = 8); blocked past budget + 2 or at a 3rd re-read since
Fix's message → ask Fix one line, end the turn (house-rules).

## Talking to Fix
- One status line when something blocks, sent then. Credit cost goes inside any question that spends
  credits. "ok/ได้" to your own go/no-go question = yes.
- **A long silent stretch needs a line** at each stage transition (post, 🤖 drive, frame review):
  `references/house-rules.md` → Status lines.
- Phone reader: buttons over typing, no walls of text, never ask him to check a UI.
- **A real `FLAG` needs his call: ask once with `clarify`, then end the turn and wait** (no re-ask, no `--ack` for him;
  bundle flags into a pending clarify: `references/presenter-post.md` → Run gate).
- `S/send_status.py` posts its FIRST argument as is (no flags, never `--help`).
