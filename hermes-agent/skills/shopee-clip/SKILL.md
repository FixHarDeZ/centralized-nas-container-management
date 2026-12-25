---
name: shopee-clip
description: Use for EVERY Shopee clip order from Fix (ทำคลิป shopee, ทำคลิปจากลิงก์นี้, a product link or product photos with a clip request, gen ใหม่อีกคลิป). Also a clipjob button tap (✅/🔁 ช็อต, 🤖 ไอยูกด Flow แทน, 🏁 จบงาน, 💳/🆓). Reads the mode off the order, then routes to gameplay-clips or runs the Flow modes.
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
- **Source of truth is the repo** (`hermes-agent/skills/`); a change, or a style clip Fix sends:
  `references/reference-clip-and-skill-change.md`. Runtime data: `/opt/data/clips/` (workdirs in `work/<job>`).
- **A missed gate is fixed in code (`clipjob.py` + a test), not a paragraph here** (15 KB budget).
- File names are unique across the 3 clip skills (not here = flow-driver/gameplay-clips).

## Hard rules (every mode)
- No price, currency, discount or % anywhere: voiceover, subs, pills, cover, hashtags; คุ้ม / ถูก / ประหยัด /
  ราคาดี in a voiceover count too: say the spec or the use instead. A price-angle brief is no
  waiver (`references/run-mode-gates.md` → Price-angle brief).
- No link CTA anywhere (ลิงก์ / ใต้คลิป / `Link below!`, Fix 12-04): house-rules → No link CTA.
- 6-8 PRODUCT hashtags, no CJK (`templates/hashtags.md`); basket link = https Shopee. Both go out as ONE tap-to-copy message from `deliver`, never fenced code.
- EN pills ≤2 words. Flow must draw no on-screen text (the block in `references/presenter-post.md`).
- **Garment fit: never a body part or a sexy word** (Flow refuses): `templates/clip-prompt.md` → Garment fit.
- One heavy job at a time (whisper, render, ffmpeg; 12 GB NAS, gateway fenced at 4 GB).
- Reasons: `references/house-rules.md` (once a session).

## Questions to Fix: two per Flow job at most
Mode (only when `intake` prints "ask Q1") and the ONE board question (step 6). Length, model, who runs Flow, a cleaner
picture, an ASR note, "ทำต่อไหม" / "deliver ไหม" are settled in code: the gateway refuses such a `clarify` and prints the
command that answers it; run that and go on. Still his: a regen (credits), a wrong product, a script Flow changed, a sub
on a face.

## Flow of an order
0. `python3 S/clipjob.py status` lists open jobs — run it BEFORE inspecting any bare video from Fix
   (no caption = a returning shot until `status` says otherwise).
   Resume the job that message is about (a reply with a video, a ✅/🔁 tap, "ต่อ"), not from memory.
   After a context loss continue from the row's `last` + the workdir, never `session_search`.
   Duplicate check: `grep -i '"product": "[^"]*<most specific type noun>' /opt/data/clips/logs/clip-log.jsonl` (exit 1 =
   none, no `2>/dev/null`), then the BRAND the same way; a hit is confirmed with Fix before any spend
   (may ride on the ⚠️ line); not a duplicate: `references/run-mode-gates.md` → Duplicate order.
   Then: `clipjob.py intake <job> --product "…" --link <url> [--mode …]`, and
   `clipjob.py note <job> "<done; next>"` after the photo and the board (🎬: `new` only, no `intake`). `intake` reads his own
   order message and prints the mode and length it settles.
1. **Intake** (before any question that costs time). After step 0's `clipjob.py intake` (it makes the workdir):
   `uv run --with pillow python S/intake_images.py <first image> /opt/data/clips/work/<job>` (never the shared
   root `/opt/data/clips/work`), then one
   vision pass on the printed `sheet` key (`command-gotchas.md` → Intake sheet). The gateway already described each
   image: a single-image read only for a tile the sheet leaves unclear (at most 2). You need the product name and
   the basket link (a missing link is asked with Q1). Edge cases: `references/product-image-prep.md` → Intake sheet.
2. **Q1 — mode, only when `intake` says so** (`clarify`, buttons, max 4):
   `["🎬 footage จากวิดีโอทางการ (เกม/สินค้า, 0 เครดิต)", "🧑 presenter + graphic", "🎬+🧑 ทั้งสองแบบ (2 คลิป)", "✋ มือ+สินค้า ลองใช้ให้ดู (ไม่เห็นหน้า)"]`
   (📦 = ✏️ Other). 🎬+🧑 → `clipjob.py twin <job>` (an order naming both: `intake` did it).
   Kids' product with a child: `"👩‍👧 แม่+ลูก (สินค้าเด็ก)"` for 🎬, 📦 for 🎬+🧑 (`references/kids-mode.md`).
   Never guess from the product type (`references/run-mode-gates.md` → Mode cues).
3. **Length and model are never asked.** Length = the order's, else 8 s. Model = his board tap; not named: 📝 = Omni 360p,
   🤖 = Veo 3.1 Lite (~8 s shots, N = round(length / 8)); one his order names = `new --model …`, first button.
   Costs: `house-rules.md` → Credits; `prompt-pack.md` → Omni 360p.
4. **🎬 → `clipjob.py new <job> --mode gameplay --product "…" --link <url>`, then load skill
   `gameplay-clips` and follow it.** No shots; `note` at each stage;
   ends with step 12's `deliver`. Any other product reads its
   `references/product-footage.md` first (official brand video of the exact model only, gated by
   `source_check.py`). A revision of a delivered clip: `clipjob.py reopen <job> --reason …`, then
   `deliver` again. Stop reading here for 🎬.
5. **Photo — the best picture there is, never a stop.** Pick it, then
   `clipjob.py photo <job> --use <img>`: it paints out price boxes, writes `ref1.jpg`, prints the board's 📎 line (ad card /
   small) + 🔎 line = the outline Flow gets: compare it (`command-gotchas.md` → Shape).
   Ask him only when NO picture shows the product or its type/model/printed brand differs from the listing name (both as
   buttons; `--none "<why>"` first). «ใช้รูปนี้» = settled. No picture came: `references/no-photo-sourcing.md` first. Only an ad card = drift risk on ⚠️.
   Box/case crops, packshots, cutouts (a sticker needs one; none = no sticker): `references/product-image-prep.md`.
   More refs: `<workdir>/ref2.jpg …`.
   **Real size:** `clipjob.py size <job> "<listing size>"` or `--unknown "<why>"` (BODY only, no tape/cable length; one figure = unknown).
6. **Storyboard** (`templates/storyboard.md`): N shots (Lite 8 s, Omni ≤10) shot 1 opens on `😣 ปัญหาลูกค้า` (`S/perf.py pick-hook --category <cat>`, hooks.md), last shot ends on the product.
   🧑/✋: `clipjob.py pick-recipe <job>` (story, camera, cut: `templates/storyboard.md` → Recipe).
   Shots after the first chain from the previous shot's last frame, with the continuity block repeated.
   Wait for approval (standing; "don't ask me" never waives it): `clipjob.py board <job> --check` (fix what it
   refuses/warns, paste `photo_line`, `shape_line`, `credits_line`) → `board <job> --hook-id <id>`, same flags, BEFORE the send → send it alone
   (`S/send_status.py`) → `--check` again **with the same `--recipe`** (a bare re-check refuses `no recipe`) → ONE `clarify` = `approval_question` verbatim
   (`command-gotchas.md` → Board order, Order sequence).
   Stamp the opener ACTUALLY on the board (one-way; `templates/storyboard.md`).
   - 🧑: `clipjob.py pick-character` (female pool, not by hand). **`new` fixes the character for good:** name it
     BEFORE the board; a swap = a new job (`<job>-2`) + board; Flow refused the face: `face-refused`. `new` refuses others without
     `CLIPJOB_CHAR_OK=1`. Gender-only order (ตัวละครผู้ชาย, never a clarify) + look line: `templates/storyboard.md` →
     Character pick. She speaks the Thai VO inside Flow.
   - 🧑 + child: cast + category in `references/kids-mode.md`.
   - 📦: no person, no hands: hero shots, macro, texture, lifestyle set. The prompt says **no speech** (VO is
     added in post); write the VO script into the storyboard.
   - ✋: every 📦 step from here on (no speech, VO in post), but hands use the product in frame and no
     face ever shows. Read `references/hands-mode.md` first; step 10 needs `clipjob.py scan` before `ready`.
7. **Prompts → files.** Write `<workdir>/shots.json` (schema: `scripts/shotbuild.py`); after `new` below,
   `clipjob.py shots <job> --spec <workdir>/shots.json` writes every `shot<K>.txt` with the fixed blocks + runs the pack
   gates (a gate line = fix the spec, rerun) — never copy an old job's files. Fit VO first: `clipjob.py vofit "<line>"… --seconds 8,8`; every 🧑 line inside `fits` (8 s = 76–92 chars); `board --check` refuses outside it. A board's ⚠️ line carries its สำรอง — write THAT beat, not the risky one
   (`templates/clip-prompt.md`). **Character / น้อง… names only inside the
   quoted voiceover** (Flow paints them; `pack`/`reserve` refuse). Hands ledger: one product name, the same string in every beat, each holder named. Order voice (dialect/persona) binds even if the board's VO omits it. Then:
   `clipjob.py new <job> --mode presenter|product|hands --product "…" --link <url> --shots N [--model omni --seconds 8,6] [--ref <workdir>/ref1.jpg [--ref …]] [--character <name>]` (🧑 only; fills in the intake job).
   Credits: `clipjob.py cost <job>`; a later switch = `clipjob.py model`; later `--product` / plan `product` = the `--ref` path you passed.
8. **Who runs Flow = his tap on the board.** `new` reads it, sets production + model and prints `next`; do that now.
   No driver in his answer = 📝 (zero spend). He changes his mind: `clipjob.py production <job> prompt|auto`.
   "ขอ prompt" / "gen เอง" mid-🤖 = `production <job> prompt` + `pack`, NEVER a .txt.
   Credits short / 📝→🤖 / new plan: `references/prompt-pack.md` → Credits, Switch / reshape.
9. **Shots.**
   - 📝 (he runs Omni 360p, sends that file): `clipjob.py pack <job>` sends the reference photos and one tagged prompt per shot. Then wait.
     Each video from Fix: reply to a prompt → `clipjob.py ingest <job> <file> --reply-text "<replied-to text>" --caption "<his caption>"`
     (quote as received, even cut); no tag in the quote or no reply → `--shot K` (several waiting: ask which, buttons).
     `ingest` sharpens 360p itself (AI, 28–48 min); he says "เอาเร็ว" → `clipjob.py ai-skip <job>`. Never send him to another app.
     **Fix's file IS his review:** `ingest` FIRST, then `clipjob.py ready <job> K --raw <file>`, NO
     vision/idcheck/scan (approved at once); a new file replaces an approved shot. `--raw` = the path `ingest` printed, never
     Fix's cache path. A `🔢 N รอบ · ช็อต K · <job>` tap → `clipjob.py tries <job> --tap "<text>"`. Rules: `references/prompt-pack.md`.
   - 🤖: load skill `flow-driver` and follow it. It calls `reserve`/`submitted`/`submit-failed`/`trouble`.
     Shot K≥2 starts on `clipjob.py startframe <job> K`: do its `next`; `reserve` refuses without that chip.
     🤖 file (yours, or Fix sends the mp4): `shotK_raw.mp4` → step 10, never `ingest`.
     Exhaust the driver's retries before `"FALLBACK": true` (flow-driver `references/pitfalls.md` → Upload retry). On FALLBACK: close Chrome, one line to Fix (reason, credits, shots left), `pack`, go on as 📝.
     A paid failed shot gets its own 🔁 from `submit-failed`; wait for the tap.
10. **Per-shot review (🤖 only — 📝 ended at step 9):** `references/frame-check.md` → 🤖 per-shot review
    (idcheck → `ready` → ✅/🔁; never hand-edit the job JSON).
11. **Post-production (graphics always).** `clipjob.py assemble-check <job>` prints the approved files in order: copy exactly those. AI still running = do what it prints.
    - 🧑 one scene: `references/presenter-single-scene-post.md`, the whole chain. More: `references/presenter-rules.md` + `references/presenter-graphics.md`:
      `autogfx.py fx` → `presenter_fx` → `post_presenter` → `autogfx.py gfx` → `graphics_layer --report … --check`,
      then render. `autogfx` measures every coordinate (never by hand).
    - 📦/✋: `references/product-mode.md`: `product_build.py` (gameplay VO recipe), then
      `graphics_layer --report <workdir>/report.json`.
    - Read `report.json` + every `FLAG:`, then ONE sheet `S/postsheet.py --out <s>.jpg` with every burned
      element at `--at <start+0.3>=<label>` (`references/frame-check.md`), then the cover:
      `S/hero_pick.py <raw shot>` + `S/make_poster_cover.py` (`references/poster-cover.md`; a hero cut from the finished clip is refused).
12. **Deliver — one command, nothing else sends the final clip:**
    `clipjob.py deliver <job> --final <final.mp4> --report <report.json> --gfx <gfx.json> --hashtags "<tags>" --cover <cover.jpg> --caption "<Thai caption>" --post-hook "<new line>" --comment "<new line>" --hook-id <id> --category <cat> [--identity match|drift:<what>@<s>] [--notes "…"] [--ack "<flag>=<Fix's call>"]`
    It refuses on a failed gate, black tail or open report flag; `notes` ask nothing. Never copy the final into Downloads first.
    `--identity` is required with refs; 📝 = one `postsheet.py --ref` read (`references/frame-check.md` → Product identity).
    `--post-hook` / `--comment`: `templates/hooks.md` → Post hook / Comment (no rephrasing).
    Open flag: ask once with its frame time; as-is = `--ack "<flag>=<his call>"` (`references/prompt-pack.md` → Deliver acks). Never edit `report.json`; run in `terminal` (`timeout 560`); failed send = rerun (`references/long-commands.md`, `command-gotchas.md`).
    No extra MEDIA/hashtag text. Last message has 🏁: no cleanup, end turn (🤖: Chrome down). A 🏁/💳/🆓 tap → only `clipjob.py decide --text "<text>"`; no tap = it closes itself in 5 min.
12b. **Close-out with no clip** (Fix orders the skip) or 12c. **re-send of a delivered
   package** (`ขอคลิป hashtag และปักตะกร้า`): `references/run-mode-gates.md` → Close-out / Re-send.
13. Fix calls it off (`เลิกทำ` / `หยุด` / `พอแล้ว`, or `ไม่ผ่าน` + `ยกเลิก`) → `clipjob.py cancel <job> --reason …`,
    close Chrome, report `spent_shots`. `ไม่ผ่าน` alone = a failed shot review (✅/🔁), never a cancel.

**Vision budget per job** = **6 + 1 per auto shot** (🎬 = 8); blocked past budget + 2 or at a 3rd re-read since
Fix's message → ask Fix one line, end the turn (house-rules).

## Talking to Fix
- One status line when something blocks. Credit cost goes inside any question that spends it. "ok/ได้" to your own go/no-go question = yes.
- **A long silent stretch needs a line** at each stage (post, 🤖 drive, frame review):
  `references/house-rules.md` → Status lines.
- Phone reader: buttons, short text; never ask him to check a UI.
- **An open `FLAG` needs his call: ask once with `clarify`, then end the turn and wait** (no re-ask, no `--ack` for him;
  bundle flags into a pending clarify: `references/presenter-post.md` → Run gate).
