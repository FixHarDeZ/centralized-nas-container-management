# House rules for Shopee clips (all modes)

> Read once per session before the first order. Short rules here; the incidents and measurements behind them
> are in `references/house-rules-history.md`. Orders come only from Telegram; job state lives in `clipjob.py`.
> Script paths: `/opt/data/skills/shopee-clip/scripts/` (Flow helpers: `/opt/data/skills/flow-driver/scripts/`).
> Runtime data: `/opt/data/clips/logs/` (clip-log, delivery-log, perf-log), `/opt/data/clips/flow-state/<project-id>.json`
> (known edit ids, roster, last character), `/opt/data/clips/work/<job>` (job workdirs).

## Credits
- **Model = his board button (📝/🤖 x Omni 360p/Lite, Fix 2026-12-14); none named: 📝 Omni 360p, 🤖 Veo 3.1 Lite.** Squat phone case or a foldable's case in a hand = Lite only (storyboard.md). Lite: 10 credits per
  generation, no Length control, every render ~8 s (190 frames = 7.917 s). Lite: every shot 8 s, N = round(length / 8), each VO line fills 8 s (`vofit
  --seconds 8,8`), no `--seconds` on `new`. 50 credits/day = 5 Lite shots.
- **Omni 1.2 Flash:** 3–10 s, 720p 3 credits/s, 360p 1 credit/s (8 s = 24 / 8; `prompt-pack.md` → Omni 360p; 11–15 s bill
  double: never). Never its own question: an order word (`omni`, `lite`) → `new --model …`, later `clipjob.py model`. A refusal
  on one model → that shot on the other (`prompt-pack.md`).
- 📝: Fix sets the model in his Flow; `ingest` reads it off the file (7.917 s = Lite, whole seconds = Omni) and fixes
  the shot's model + estimate — a Lite file is 8 s by design, never a defect (post cuts its dead tail). Unproven on
  Lite (⚠️ on the board): chip + product ingredients together. Shot ≥2 never opens ON the start frame (same room,
  new framing) on either model (SSIM 0.10–0.51, 5 jobs): not a Lite defect.
- A regen that repeats the same defect = stop and ask (router step 10); a product Flow cannot hold (new game cover,
  rigid rack) is not fixed by rewording: offer 🎬/📦 or a post insert of the real photo.
- **The board's quota line = `clipjob.py credits` → `line`, verbatim** (main-account estimate + today's budget, Fix
  2026-12-18). Live read = `flow-driver/scripts/flow_credits.py --save` (`deliver` runs it after a 🤖 job) or Fix's
  figure → `credits --set N --src 'live read'|'Fix'` at once. Never launch Chrome pre-approval for it; never write
  "ต้องรอรอบโควต้า". 📝: Fix taps 💳/🆓 on the delivery (free = not counted); in words → `clipjob.py account <job>
  main|free`. Plan (6th 21:16 back to 1000, free 50/day from 21:16): `credits --plan K=V`. `deliver` sends what is left today itself: no spend figure in `--notes`.
- Never edit inside Flow (40 credits per edit). Never retry a failed submit with his credits without saying so.
- **Do not pre-run `verify-clip.py` before `deliver`** (`deliver` runs it). Your own copy of the final in Downloads no
  longer stops it (12-24); a "byte-identical" refusal now means a clip delivered or downloaded before: look at it.
- Credit approval is per product and per question, cost in the question text. Reported spend = the clip-log
  row's `credits` (every attempt), never shots × a rate.

## Running an order
- **After the order, run end to end without per-step confirmation** (Fix: "หลังผมสั่งครั้งแรกทำตั้งแต่ต้นจนจบได้เลยนะ").
  The standing gates still hold: storyboard approval, per-shot review, cost in any spending question
  (`references/run-mode-gates.md`).
- **The job row exists from intake** (`clipjob.py intake`, router step 0): a mimo refusal wipes the history
  (nual-loop-240w 2026-11-18 spent 46 min rebuilding from `session_search`). `note` each stage; save the board you sent as `<workdir>/board.txt`. A resumed session
  reads `status` (`stage`, `last`) and the workdir, never re-runs intake or re-asks Q1/Q2.
- **A shot Fix sends back with a defect range named on it is repaired, not re-asked and not re-genned:**
  freeze-cover the range (same audio, same length, 0 credits), then `ready` the repaired file — recipe in
  `references/presenter-rules.md` → *A shot that comes back with a defect Fix names on it*.
  A defect in the SOUND (a phrase spoken twice) is a CUT, not a freeze; after `reopen` `ready` refuses — same file →
  *A repeat IN THE VOICEOVER*.
- **Long commands and interrupted turns** (foreground `timeout` ≤ 600, polling a promoted job, inspect before re-running): `references/long-commands.md`.
- **Pass `workdir` (`/opt/data`) to every terminal call**, also from `execute_code`: a stale cwd of a cleaned
  workdir fails before the script runs (`bash: cd: … No such file or directory`, exit 126).
- **Tell Fix early when something blocks.** At most ONE silent retry; a second failure (refusal, Failed card, login wall,
  dead picker) gets a short status at that moment: what failed, what you tried, what is next, whether credits moved.
  Also send one line at each long silent stage (Chrome up, post-production start) — `python3 S/send_status.py "<line>"`
  sends it without ending the run (do not hand-roll the Bot API call each time).
- **Poll through to delivery in the same turn.** Do not end on "still generating" when you could keep watching.
- **First `unusual activity` card → stop driving Flow** (clipjob falls back to the prompt pack; `flow-browser-env.md` →
  Manual mode). No retry, no cookie clearing.
- **Fix cannot inspect the Flow UI.** Verify from the DOM and read-backs and report results as text; never ask him to look.
- **A queue of clips:** start clip N+1's submit before composing clip N's delivery (clipjob paces submits across jobs).
  Compute clip N+1's hook and character only after clip N's log row is written, and frame-check every clip on its own.
- **A new ORDER while another job is open:** `intake` it at once (survives a context loss) and do what its `next` says.
  The open job is yours to work on → the order queues: note `gated until <job> delivered`, finish the open job first.
  The open job waits on Fix (📝 prompt out) or the AI upscale → the order STARTS NOW, two clips at most
  (`command-gotchas.md` → Two clips at once). `intake` sends Fix the 📥 line itself: send no second one.
  **When that job delivers, start the queued one in the same turn** (`next: START …`): he ordered it already.
- **`note` is refused after `deliver`** (`REFUSED: job <x> is delivered`): put a wrap-up in a `send_status.py` line.
- **Called off (`เลิกทำ` / `หยุด` / `พอแล้ว`):** `clipjob.py cancel`, no clip-log row. There is no cancel control in Flow:
  a queued render may still finish server-side, so say so. Record the abort (edit ids opened, the reason) in the
  flow-state file, close Chrome (`flow-driver` `flow_chrome.py down`), and
  report spend honestly ("unreadable" is not 0).

## Talking to Fix
- **An unanswered, timed-out or cancelled question = the zero-spend option**, re-asked at most once per silence.
  A reply that carries images or prose but no chosen option is input, not an answer: use the material, re-ask once,
  hold at zero spend. New input (re-sent order, prose) re-opens the SAME ask once (the board question, zero
  spend till a tap; prose never approves) — no new intake/job, nothing already answered.
  **The answered questions of a partly answered clarify are his answers:** `note` each at once (driver, model,
  count/spec pick) so a timeout or resume never re-asks them; only the unanswered one is re-asked, once.
  A FLAG question follows the same rule (after the one re-ask times out, run `deliver` with
  `--ack "<flag>=zero-spend default (clarify timed out)"`) — the ack value must state it is the timeout default,
  never pretend Fix chose it.
- **A short "ok" / "ได้" to your own go/no-go question is a yes.** Do not re-ask.
- **No free spot for a sub/pill/graphic: put it in. Never ask, never offer a regen** (Fix 2026-12-15).
- **Reference images with no order are input, not a job.** Ask once (new clip / use in an open job / just keep). Ad-style
  images (headline text, staged lifestyle shots) are storyboard input only; apply that default and say so in one line.
- **Answer repeated image sends once per batch**: one short line per image (usable or not, what is still missing).
- Once an order is clear, never repeat a question across several image messages.
- **Every outbound Thai message passes the CJK/full-width gate** (a stray pair in Thai reads as corruption). `send_status.py` / `send_photo.py` refuse such a line (exit 3, nothing sent; emoji pass) — send through
  them, never a scratch sender (they also stamp the time `clip_heartbeat` reads); a `clarify` is typed
  straight into the tool call: run `send_status.py --check "<string>"` on EVERY string you type — each
  `question`, each choice, and `deliver`'s `--caption` / `--post-hook` / `--comment` / `--notes` — then type that
  exact string (a check covers only what it was pointed at). It catches CJK/full-width only: proofread for Latin
  spliced inside a Thai word (`graฟิก`) and any stray alphabet (Cyrillic/Greek pass the CJK scan: grep for
  non-Thai/Latin/digit/emoji in the message AND the finished `shot<K>.txt`), then correct a garbled line in the very next message.
  **A multi-line board goes out from its file:** `<workdir>/board.txt` → `send_status.py --check "$(cat <file>)"`,
  then send the SAME `"$(cat <file>)"`. Never send a flagged line, never quote the characters when correcting —
  describe the word ("พิมพ์ผิด 1 คำเป็นอักขระแปลก ๆ ที่บรรทัดนั้น"); never leave the corrupted line as the last word.
  Usual trigger: a JP/CN title on the board (`templates/storyboard.md` → CJK title).

## Vision budget
**Every `vision_analyze` counts** (timed out or errored too); `post_presenter`'s own locator read on a hue-less
ref (`product located by vision`) costs one more in post. Settle edges/positions with pixel probes, OCR and DOM
reads; reserve reads for idcheck, plate gate, post frame sheet, cover. Per job (other workdirs, queue wait excluded).
**Photo-gate cap = 3 reads before the board** (intake sheet + ONE candidate sheet + ≤1 locator); one identity
read may follow the approval: `product-image-prep.md` → Photo-gate cap.
**A plugin BLOCKS the call at budget + 2 and at the 3rd RE-read since Fix's last message** (same picture again,
or a `cache/scratch/` crop).
Blocked = decide, or send Fix ONE line asking the exact fact and end the turn (his reply resets the count).
**A physical fact a photo leaves open (fold direction, which side opens, part count) is Fix's to answer: ask
after two reads.** Fix asked for another look → `clipjob.py vision-more <job> --fix "<his words>"` (+3). Chip identity is `flow-driver/scripts/chip_read.py` (pixels, 0 vision; Fix 2026-11-23).
Frames you pull yourself and a timed-out sheet: `frame-check.md` → Own frame reads.
**Past the budget, decide from substitutes and `note` which** (`frame-check.md` → Past the vision budget).

## Style standard (every clip)
- Female presenter, cute tone, no hard sell; modern Thai teen slang (ปัง, เริ่ด, ของมันต้องมี, ดี๊ดี, คุ้มเว่อร์), not cringe.
  Prompt wording for the presenter: `references/presenter-rules.md` → Presenter prompt style.
- Caption pills are ours (post-production, EN/คำยืม ≤2 words); **Flow renders no on-screen text at all**.
- Short but interesting (Fix: "คลิปไม่ต้องยาวแต่น่าสนใจ"). Structure: short hook → 1–2 selling points → a short closer (no link line).
- Vertical 9:16, Thai voiceover, sound on. No shop name or wordmark on screen, and never ask Fix for one (2026-10-26).
- **Speak a brand name in the VO only when its Thai reading is certain** (else the product type). Two reads naming
  different brands = illegible mark: keep it out of VO and pills; judge identity by shape, colour and counts.
- Per-run artifacts: `templates/style-card.md` block in every prompt; hook by category, least recently used
  (`perf.py pick-hook`, never the same `hook_id` for a category within 5 rows); 6-8 product hashtags per
  `templates/hashtags.md` (the code adds the five fixed ones and fills to 150).
  Picking rules (category id, subject swap, placeholders): `templates/hooks.md` → Picking.
- Presenter build = graphics v2 (default since 2026-11-07): `presenter_fx.py` → `post_presenter.py` →
  `graphics_layer.py --report report.json` (`references/presenter-graphics.md`). Product stills are cut-out stickers
  beside the presenter, never full-screen cards that hide her.
- Style reference: Shopee Video `sv.shopee.co.th/share-video/KUNZuOMsCgCKQAICAAAAAA==`.

## Character pick (🧑)
`clipjob.py pick-character <job>` (women with a portrait; a man when he orders one; minus today's faces + the
newest); `new` refuses others unless `CLIPJOB_CHAR_OK=1` (Fix named the person). Looks: `templates/storyboard.md`.

## Storyboard gate (Flow modes)
- No Flow generation before Fix approves the board (`templates/storyboard.md`). Reason: two 10 s "hold / press / set down"
  takes read as filler; every shot must show the product working.
- Shots chain (shot K+1 starts from shot K's last frame) and are submitted ≥5 min apart (Fix: "นานหน่อยแต่คุณภาพดี").
  🧑: a last frame without her face (a hands-only close-up) is never a start frame — `clipjob.py startframe` /
  `ingest` / `pack` take the newest earlier shot whose last frame shows her (facecheck.py, Haar), or none (character
  chip + refs only; uneed-pb-1 2026-11-18 got a new woman three gens running).
- The frame check asks of every shot: did the planned action happen? did the product keep its shape and size? No = defect.
  The product half is code-gated: `ready` refuses a Flow shot with refs until `clipjob.py idcheck` made the
  refs + 6-frame sheet of THAT file and `--identity match|drift:<what>` records the verdict (aukey-pby92
  2026-11-18: the powerbank morphed between 2 s and 5 s; a 3-frame check with no reference passed it to Fix).

## Skill sync
- Source of truth = the repo (`hermes-agent/skills/`); every sync overwrites the three skills and refuses while an
  in-place edit is not pulled. Keep a change: edit the clone, commit, push, then `bash hermes-agent/skills/sync.sh`
  in `/opt/data/centralized-nas-container-management` (tests first), or ask Fix for `make hermes-skills`. A
  RUNTIME-only fix dies at the next sync: port it, or say so in the delivery.
- Tests are pytest-only (`python3 test_<x>.py` tests nothing): `uv run --with pytest --with pillow [--with
  pythainlp] python -m pytest <skill>/scripts/test_<x>.py -q`, then read the `N passed` line.

## No link CTA (Fix 2026-12-04)
- No ลิงก์ / ใต้คลิป / คำอธิบาย / พิกัด / ตะกร้า / "ไปดูรายละเอียด" line, no `Link below!` pill, no point-down pose
  or arrow. End on the product held to camera + a short closer. The basket link goes out only as the 🛒 button.
  Gated: `pack`/`reserve` (VO + gesture), `ready` (ASR), post_presenter/build_v5/product_build, `deliver` (on-screen
  text). `CTA_OK=1` = Fix asked for one, or the hit is no link (a basket product, บลิ้งค์): say so in the delivery.

## HARD RULE — never mention price
- **ห้ามพูดถึงราคา/ตัวเลขเงินเด็ดขาด** (no "2,390", no "ราคาดี๊ดี", no Baht figures, spoken OR on screen). Fix:
  "ไม่อยากให้พูดถึงราคาเลย" (2026-09-27).
- **Input images too:** never attach a photo that carries its own price/promo text; say which ones you dropped.
- **Shipping is not a price:** "ส่งฟรี" may appear on screen only when Fix's brief supplies it; Baht figures, discount %,
  cashback amounts and crossed-out prices stay out.
- **Dates are not a price:** a pre-order/release date may appear — but 🎬 has its own rule: no countdowns and no dates in
  the voiceover (`gameplay-clips` → Voiceover rule).

## Claims, specs and references (always on)
- **No size, dimension, capacity or load numbers**, spoken or on screen, unless Fix's brief supplies them for this clip.
  Drop them even when a photo prints them (they go on the job: `clipjob.py size`). Conflicting specs across listing,
  ad and label are omitted until Fix picks one.
- **Angles are specs** (`°`/`องศา`, scanned by `speccheck` since 2026-12-09): a conflict = a `🚫` board line with both
  values and "บอกได้ถ้าจะให้ใช้ค่าไหน"; the approval buttons never pick a spec.
- **A second value of the same unit that exists ONLY in Fix's title (100W/240W, 500GB/1TB) is a variant list, not a
  conflicting spec:** the value the product's own label prints is label-backed and may be used (pill/VO under the
  rules above); the other value never enters VO, pills, subs or cover, and the board states which value you kept and
  why. A value printed on the product that disagrees with the title IS the conflict rule above — omit until he picks.
- **Claims come from the product's own label or a source Fix confirms, never from ad copy.** Efficacy, medical
  ("99.9%", a hospital seal), child-safety, durability, load-bearing and award claims stay out of voiceover, pills and
  subs. Crop claim text out of attached art; when label and ad disagree, follow the label and keep the number out.
- **คำของฟิกก็ผ่านเกต label:** attribute ที่ label ขัด ("แผ่นล็อตใหม่" แต่เป็นโค้ดในกล่อง) → เปลี่ยนแค่คำนั้น
  คงเจตนา แล้วบอกใน delivery — ห้ามพูดคำที่ label ปฏิเสธ ห้ามเปลี่ยนเงียบ.
- **A brand that imitates a known trademark (DEWALIT / DeWalt) = ask Fix before the board.** Detail: `command-gotchas.md`.
- **Shopee listing links usually hit a login wall.** Build the brief from Fix's text and images; never take price, stock
  or spec from an unreadable listing.
- **A product-only photo beats an ad screenshot.** Vision-check every image for price, QR,
  watermark, claim text and the product's full silhouette; crop only inside clean product area. A reference under
  ~1000 px is a drift risk: `clipjob.py photo` writes the 📎 board line, no question (router step 5); an ad card is used when
  nothing better exists.
- **An image with a real child or other person is not a salvage source.** If the product touches or sits beside a body,
  crop to the product alone; no such crop in any picture = `clipjob.py photo <job> --none`, ask for a product-only
  photo: Flow refuses person-bearing references, and a child's pixels must not reach the model.

## Encoding (delivery)
- Every delivered clip is High / yuv420p / L4.0 with faststart; a multi-scene stitch must set
  `-pix_fmt yuv420p -profile:v high -level 4.0` on the output (Facebook Reels rejects `High 4:4:4 Predictive`).
  `verify-clip.py` checks this and `clipjob.py deliver` runs it; a 4:4:4 reading = re-encode, never deliver.

## Status lines (long silent stretches)
- **A long silent stretch also needs a line.** Post, the 🤖 browser drive, the per-shot frame review and the final
  QC (verify-clip → sub_linecheck → frame sheet → cover) run 15+ min with nothing to ask, and one vision call that
  times out is 7 min alone — so the line goes out BEFORE the reads: one short line per stage ("Chrome ขึ้นแล้ว →
  กำลังแปะ chip", "ช็อต 2 มาแล้ว → กำลังสแกน/รีวิว"). The `clip_heartbeat` cron (⏳ after 15 silent min) is a backstop only.
- **The line for a stage goes out when the stage STARTS, not when it ends — every mode, 🎬 included.** 0 credits
  still means 20–40 min of sourcing, OCR, gates and post with nothing to ask. Keep ≤ ~5 min between two lines:
  he reads the gap, not the progress, and a silent first stage pulls "ยังทำอยู่เนาะ / ทำไมเงียบไป" out of him while
  the run is in fact healthy.
