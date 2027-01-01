# Run mode: when "don't ask me" still keeps the gates

Read when a user says to run a clip end to end without questions, or when the only reference
images are ads, review screenshots or crops.

## Autonomy vs gates
- "Don't ask me every step" removes PER-STEP confirmations. It does not remove the standing gates:
  storyboard approval before any generation, the multi-scene review (every raw scene shown
  before stitching), and the credit cost in any question that spends credits.
- For a multi-scene clip, the scene review is the gate. Unless the user explicitly waives it for
  THIS clip, send each raw scene for review and stop before stitching. If the user waives it,
  record the waiver in the state file and in the delivery, then run without the wait.
- If it is unclear whether a waiver was given, ask ONE question with the choice written as
  buttons: waive the scene review or keep it. Do not guess, and do not treat "keep going" as a waiver.

- **Two jobs at once: a 📝 approval for job B while job A is mid-run = `new` + `pack B` NOW (two calls), then back to A.** Fix renders B's shots in Flow while A's post runs. ps2-hdd-175-pres 11-24: approved 11:50, packed 13:09 after the ✋ job delivered — 78 min with Fix holding an approved board and nothing to render.
- **Post box: 60 work-min after the last approved shot** (hyundai-keem-pump 12-08: 306 min, 107 of them a self-made head probe). Past it, `clipjob.py` output carries a `timebox` key and the clip-vision-gate plugin blocks ONE tool call with the same text: no new probes or scripts the references do not ask for — finish the documented steps (report, sheet, cover, deliver), a doubt goes into `deliver --notes` with its frame time or ONE line to Fix. Fix waits (clarify) and open shots do not count.

- **Turn gate: once the board is approved and the model picked, the job runs to the review or the delivery without
  another "ต่อ" from Fix** (Fix 12-14: "หลัง confirm model แล้วควรไปถึงจนทำคลิปจนจบได้เลย"; acer-butterbear-al14 stopped
  4 times before its first render). Never end a turn with "พิมพ์ต่อ", "รอบถัดไป" or a plan of what comes next: do the next
  step. When a turn ends while the job is still your move, the system queues `[SYSTEM: clip-continue n/3 · <job>] …` as
  the next turn. It is a gate, not Fix: do the step it names, do not answer it, and never count it as his approval,
  his words or an answer to a question. Three on one unchanged state (ten in a job's life) and it stops and tells Fix.
  Yours = a shot pending / reserved / submitted, or every shot approved and nothing delivered. His = a shot in review,
  packed or failed, a `clarify` that timed out, his own "หยุดก่อน", or a `clipjob.py wait <job> "<what only he can
  give>"`. That `wait` is for a real question only (a photo, a fact, a choice); a turn budget, a render still running
  or "ทำต่อรอบหน้า" is not one and does not hold the gate, and "ทำต่อไหม" while it is your move is refused with the step to
  do. Chrome down on :9222 after the board is normal, not a stop: `flow_chrome.py up` and go on (12-15: 3 jobs stopped there).
  Fix taking the gen over in words ("ส่ง prompt มาเดี๋ยวผม gen เอง") is your move too: `production <job> prompt` + `pack`
  (`prompt-pack.md`), and so is a shot<K>.txt edited after its pack (`pack --shot K`).

## Price-angle brief (moved from the router, 2026-12-04)
An order whose brief pushes a price angle ("เน้นว่าไม่ถึง 1000 บาท") is NOT a waiver of the no-price rule — ask
once with buttons before the board; never silently break the rule, and never silently drop the selling point he
asked for.

## Board stamp
- **Order of calls:** `board.txt` → `board --check` → paste its `credits_line` into the 💳 line verbatim (a `warning` says when it is not) →
  stamp (same flags) → send → `--check` again → clarify (`command-gotchas.md` → Board order) → his tap → `new` (refuses until his answer is stamped) → `size` → `shots.json` → `shots` (refuses without `size`) → driver.
- **An order length Flow has no button for (9 s):** Omni offers 4/6/8/10 s, Lite ~8 s. Plan the nearest one `board --check` accepts, and the same
  N stands in the board header, the shot line `[P N วิ]`, `vofit --seconds N` and the `approval_question`: they differ = fix the board, not the question.
- **Partial revision** (one concrete edit named, the rest of the clarify timed out): apply it, re-send + re-stamp the
  board, ask approval once; never wait for a fuller edit order that may not come. A question a `note` already
  answers is left out of the re-ask.
- Run `clipjob.py board <job> --hook-id <id>` right before the board message goes out (refused = nothing was sent) — every board sent, a revised board too (the newest stamp counts). `<id>` = the hook on THAT board
  (`hooks.md` id, or `custom-<slug>-N` for Fix's own line); every stamped id counts as used in `perf.py pick-hook`.
- Flow `new` refuses when the job has no intake/board record, and when `state.db` holds no reply from Fix AFTER
  the stamp (his message, or an answered `clarify`). A last answer meaning แก้/ยกเลิก/เลิกทำ/พักงาน/ไม่ผ่าน is
  refused too. An unreadable db is recorded as `board.unverified`, not refused.
- **An answer belongs to the job its question named**, by slug, title or two words of its name, also when that job was delivered a minute ago (12-26 15:49:
  «ทำแทรก 3D ด้วย» about samsung-odyssey-g3 read as the go for tixx-carpet-17000). Words after a board that hold no go are no `new`: the turn gate says so.
- **Mode change (🧑 → ✋, 🎬 → ✋, 🧑 → 📦):** `clipjob.py remode <job> <mode> --fix "<his words>"`, before anything is rendered. Same slug, queue place, photo and
  size; the old board and prompts move to `before-<mode>/`; the new board goes out and his tap on it is the one approval. The 📝 prompt he already has is void: one
  line. No fresh slug, no `cancel` (nextool-gemini-s30e 12-26: two more approvals, and the old `packed` job stood in front of three orders). A rendered shot = a
  second clip with its own `intake`.
- **An approval `clarify` that timed out is not approval, and a later bare "ต่อ" is not approval of the board either:**
  ask the same approval again and wait for the pick before `new`. (After the approval "ต่อ" means go on: Turn gate.)
- The board's 💳 and 📊 figures are copied from `board <job> --check --mode <m>` (`credits_line`), never worked out by hand: paste the line as printed, then run the check again.
- A message Fix sent BEFORE the stamp is not an approval, whatever it says: it was queued while the intake turn
  ran (plaid 11-23: "ไอยูทำใน flow ให้เลยนะ" typed before the board existed, replayed after it, 60 cr spent on a
  board he never saw). Ask the clarify and wait.
- **The `clarify` came back `cancelled`, then Fix replies to that same question and names a choice («ผมกดเอง», hanse-uv-10 2027-01-01):** that reply is the answer. `board --check`, then `new`; no second board, no second question.
- **Stamped late — the stamp went out AFTER Fix already answered the approval clarify** (you sent the board,
  asked, got the tap, and only then ran `board`): `new` refuses with `no reply from Fix since the board went out at
  <time>` although his approval is real, because the gate can only see replies newer than the stamp. Do NOT re-run
  `board` (it moves the stamp even later, still after his answer) and never hand-edit the job JSON. Recovery = ONE
  short confirmation clarify — a single line naming the board and the credit total with ผ่าน / แก้ / ยกเลิก buttons;
  his answer lands after the stamp and `new` passes. That is the allowed second ask of the same approval, not a new
  question, and it costs zero while unanswered. Prevention: `board` belongs in the same breath as the send, before
  the approval clarify is even composed.

## Reference images that are not product shots
- A review screenshot or ad crop is not a clean product photo. Vision-check it before attaching:
  - Is the product installed in the position the shot needs (for example, on the microwave)?
    If the crop shows the part lying on cardboard, the generated product will be guessed, not copied.
  - Does it contain price, rating, UI chrome, a person or hands? Any of those disqualifies the crop.
- When the crop shows the product in a different state from the shot, say so on the board's ⚠️ line; his approval covers it.
- Text, a logo or a price on the picture is no reason to stop (`clipjob.py photo`, `product-image-prep.md` top). Only a missing
  or wrong product is: never fill it with a guessed one.

## Close-out with no clip (router step 12b)
Fix orders the skip ("ข้ามทุก step ส่ง hashtag + ปักตะกร้า จบงาน") while
   `status` shows no shot file: `deliver` cannot run, so never stage or imply a clip. Run
   `S/send_copy_buttons.py "<tags>" "<link>" [chat_id] "<label>"` directly — tags per `templates/hashtags.md`
   gates, link must be https (exit 0 = both buttons echoed = verified) — then
   `clipjob.py cancel <job> --reason "<his order>; no clip produced, 0 credits"`. One message reports:
   buttons message_id, that no clip exists, `spent_shots`, and that prompts/refs stay in the workdir for a
   re-order. His explicit skip waives the pipeline, not the honesty gates — do not re-ask for the videos.

## Talking to Fix: detail
- His 🏁 tap goes in whole: `clipjob.py decide --text "🏁 จบงาน · <job>"`; without the job name it is refused.
- **An open `FLAG` (never a `notes` line: those are settled) needs his call: one `clarify` carrying the flag with its frame time and the probe verdict, then
  end the turn and wait** — never pass `--ack` while that clarify is live. When it times out, re-ask ONCE as ONE
  merged question (every pending flag plus any other open decision, ≤4 buttons; `house-rules.md` → Talking to
  Fix). If that re-ask also times out, run `deliver` with one `--ack "<flag>=zero-spend default (clarify timed
  out)"` per flag, the ack stating it is the timeout default and never that he chose — then ship: the
  zero-spend default is the rule, and he can still order a 0-credit correction afterwards. Stalling past the
  second timeout is the failure, not the ack.
- **Pre-flight with `deliver` before asking anything.** It validates the whole package in one output — flags, hashtags, gfx, cover file, shot approval, verify — and a refusal sends NOTHING: clear the mechanical refusals yourself, then put only the remaining flags into ONE clarify. A clean pass ships the clip, so pre-flight only when that is the intent; asking before it buys a second stall for the next blocker.
- The senders parse no flags — `S/send_status.py "<line>"` posts its FIRST argument verbatim as the message body (a flag-only argument is refused since 12-22; the other senders still post it). Read the script's docstring instead of running it to ask what it does.

## Duplicate order — the same product arriving again
A `clip-log.jsonl` row for that product does not say WHICH case this message is. Settle it before any spend.
**Not a duplicate** (no ask): the same game on another platform/edition/mode (reuse sources); a same-brand
sibling SKU (a 📌 board line names the same-day sibling — grep the BRAND too, the noun grep misses it); another
brand/model of the same type (note it).
0. **A grep hit is not yet a duplicate:** print each hit WITH context (`grep -io ".\{0,15\}<word>.\{0,15\}"`)
   and read it — a type word sits inside unrelated words (`บรา` inside `แถบราคา`, a price phrase), so only a hit
   whose surrounding TEXT names the product type counts. Grep the MOST SPECIFIC noun the title gives
   (สเวตเตอร์, not เสื้อ): a category noun returns every apparel row in the log, and you read hits that are
   plainly other products.
1. **Confirm the earlier one actually landed:** a `delivery-log.jsonl` row with `ok: true` for that job AND
   `status` showing no open job. A delivered row WITH an open job means a shot is coming back, not a new order.
2. **Prove which of this order's photos are the same ones:** `sha256sum` EVERY image he sent this time (an
   order can arrive across several messages) against the old workdir's `img*.jpg`. An exact match = he re-sent
   the SAME order, so that photo is not new material (skip the photo gate for it) — and the split decides which
   question to ask. A MIXED batch (some matched, some new) is normal: the matched ones go in as `imgN` without
   re-gating, only the unmatched ones run the photo gate — assuming the whole batch is a re-send drops fresh
   material ungated, re-gating the duplicates burns the 2-check budget on pixels that already passed. ONE
   `clarify`, three buttons:
   `ทำคลิปใหม่อีกชุด (หมดเครดิต)` / `ส่งแพ็กเกจเดิมซ้ำ (hashtag + ปักตะกร้า)` / `แก้ไขคลิปเดิม`.
   **When the ORDER text already settles the case, skip those buttons** — SKILL.md lets the duplicate
   confirmation ride on the ⚠️ line. A message that spells out new creative (mode, scene, hook direction) can
   only be ใหม่; re-send phrasing (`ขอคลิป … ปักตะกร้า`, `สรุปอีกรอบ`) is 12c, never ใหม่. For those, write the
   duplicate onto the board's ⚠️ line (`ซ้ำสินค้า: เคยส่ง <product> เมื่อ <date> — ออเดอร์นี้คือคลิปใหม่
   กดผ่าน = ยืนยัน`) and let the approval tap confirm it before any spend (🎬 has no board: put the same line in
   `deliver --notes` instead — at 0 credits there is no tap to wait for). Keep the three buttons for a
   genuinely ambiguous message (bare product link, photos with no verb): asking them when the order already
   says ทำคลิป spends a round-trip on a question he answered.
3. **On ใหม่:** `intake <job>-2 …` — a fresh job, never reopen the delivered one — then copy the old workdir's
   clean photos in as the NEXT `imgN.jpg` numbers: they are his own photos of the same product and carry the
   colourways and angles one attached image lacks, and the photo gate already passed them once (re-check only
   what you crop new). Copy **only the old photos whose sha256 did NOT already arrive in this batch** — a
   matched photo is already in as its `imgN`, and copying it again duplicates the same pixels under two numbers
   (the intake sheet then shows one product twice and the drop/gate counts drift).
   **Order: run `intake_images.py` FIRST, then copy the old photos as the next `imgN`, then REBUILD
   `intake_sheet.jpg` before the one vision call.** That script names and tiles only the files it scanned under
   `native-inputs`, so photos copied in afterwards never reach its sheet and the photo gate would judge only the
   new half of the batch. Rebuild with PIL over the workdir's `img*.jpg` (sorted by number, 480×520 tiles,
   `IMAGE <n>` label) back into the SAME `intake_sheet.jpg` filename the intake printed — the vision call must
   still read the printed key — so ONE read judges every candidate, old and new together.
   A different link in the new order is not a
   different product: take the link HE sent this time and say which link you used.

## Re-send of an already-delivered package
12c. **Re-send of an already-delivered package** (`ขอคลิป hashtag และปักตะกร้า`, `สรุปอีกรอบ`): resolve WHICH
   clip first — the newest `clip-log.jsonl` row only when one job landed today; with several, scroll recent
   sessions (`session_search`) for the one the last summary named, never guess among the day's jobs. Read the
   job's `delivery.sent` (`clip`/`copy_buttons`/`cover`) to see what already went out, then re-run
   `S/send_copy_buttons.py "<tags>" "<link>" 8663614341 "<product>"` directly — tags from the clip-log row,
   `link` from the job JSON; exit 0 with both buttons echoed = verified. Attach `<workdir>/final.mp4` only when
   he asks for the คลิป itself (cleanup already deleted the Downloads copy). The recap comes from the
   clip-log row — gates passed once, no re-check — and the day's other clips are offered in one line, not
   dumped.

## Rework of a delivered clip from a new file (2026-12-14, three clips)
Only when Fix asks for it. Find the job by a frame (product + presenter; unclear = ask which, before any work), take the VO line from its
`shots.json` (`vo`) and its `ref1.jpg`, run `presenter-single-scene-post.md` steps 2–4 on the file as `scene1_raw.mp4`. A raw 360x640 file first: `S/ai_upscale.py start <raw360> W/scene1_raw.mp4`,
one line to Fix (~28 min, "เอาเร็ว" = `… skip W/scene1_raw.mp4`), then `… wait W/scene1_raw.mp4` in the background with notify_on_complete (a failure leaves the plain 720p:
go on). `send_clip.py` refuses a file under 540p, Shopee does too. His sharper option: the clip again from Flow as `720p Upscaled`.
No graphic fits (pill DROPPED, headline gives `events=0`) = send it and say so. Deliver with `send_clip.py`, one-line caption: no job row is open.

## One clip in two halves: presenter, then hands
An order that splits its seconds ("20 วิ แบ่ง presenter 10 วิ และคลิปมือ 10 วิ") makes `intake` report a mode conflict. Ask once: one clip in two halves, or two clips. One clip =
1. `remode <job> presenter --fix "<his answer>"`: one 🧑 job, one board, `[P 10 วิ]` + `[H 10 วิ]`, both with a พากย์ she speaks in Flow (one voice; `product_build` would change it halfway).
2. The 🧊 insert lies over the presenter half, so the hands half keeps its full demo. Say on the board which half pays for it.
3. Shot 1's push-in seldom loses her face, so shot 2 starts on a frame that shows her. Its first action is `(0-1 วิ) start exactly on the attached last-frame image … the camera pushes in fast until the
   frame holds only the console and her two hands`; the close-up beats follow. Attach start frame + product + character. Tell Fix her face shows for under a second.
4. A back or side photo is a cut-out over the sentence that names it, never a turn on camera. `gfx` finds no wall in a close-up: crop the photo to its content, add it to gfx.json `image_stickers`
   (`cut: flood`) between the sub and the band, then `graphics_layer.py --check`.

## Mode cues (router Q1, IU live edit 2026-12-10)
Two cues that point to different modes — a footage word AND a presenter/character cue, e.g. "gameplay + graphic"
with "ตัวละครผู้หญิง Present" — make the order ambiguous: ask Q1, never skip it. Pick the mode by what the order asks
the viewer to see; a product with no game footage cannot be a 🎬 clip just because the order uses the word.
