# Prompt pack (📝): Fix runs Flow, IU does everything else

Use this when Fix taps 📝 on the board, or when 🤖 falls back. Evidence for preferring it: one 2026-11-09 run passed
when Fix submitted the same prompt and reference from his own browser. The bot-driven submits were
flagged `unusual activity`. That is one run and the cause is unconfirmed, so 📝 is the safe default,
not proof that 🤖 cannot work.

## What `clipjob.py pack <job>` sends
1. One header message: product, which shots are left, how to use the pack, and the fallback reason if any.
2. Every reference photo (`--ref` from `new`) as a Telegram photo, so Fix can save it and attach it in
   Flow → Ingredients.
3. For each shot K that needs generating (pending or regen_approved), one message:
   `[ช็อต K · <job>] ช็อต K/N · 9:16 · 10 วิ`, then the prompt in a `<pre>` block (tap to copy on the phone).
   When shot K−1 already has a file, its last frame goes out first as the start-frame photo — 🧑: the newest
   earlier last frame that shows her face; when none does, a line tells Fix to attach no start frame.
   The command's JSON prints ONLY these prompt messages in `packed` — the header, reference photos and
   character portrait are sent by the same run and are not echoed, so a bare pack with a 3-entry `packed`
   list is complete; do not re-run it (that re-spams the chat) just because the output names no photos.
4. Last, the 🤖 offer (Fix 2026-11-23): start shot + ≈credits of the shots left, with the reply-keyboard button
   `🤖 ไอยูกด Flow แทน · <job>`. ingest's start-frame message and ready's gate note carry the same button while a
   a shot is left; none after a `fallback` (auto stays locked once Flow failed).

## `pack` dies mid-send (network reset, timeout)
`pack` calls `save(j)` only after EVERY send returns — header, reference photos, each prompt, then the 🤖 offer.
A send that raises therefore leaves the job looking untouched (`status` still `pending`, no `pack_msg`) while Fix
ALREADY has the header, the refs and the prompt in his chat. Recover with `clipjob.py pack <job> --no-send`: it
records `state: packed` and the log line while sending nothing, and re-validates the shot files on the way.
Never re-run a bare `pack` after a mid-run failure — every message goes out a second time and the chat is spammed.
Only the message that actually failed is missing (usually the 🤖 offer): cover it with one status line instead,
and put the failure in the job's `note` so the next session knows why no offer button is in the chat.

## Fix changes his mind: 🤖 takeover
- His tap arrives as text → `clipjob.py decide --text "<text>"` only. It switches the job to auto (packed shots
  back to `pending`), tells Fix the shots + ≈credits, and prints `next`: `ready` first for a file he already sent
  (still his review — no vision), then flow-driver from the named shot. Typed (`ไอยูทำให้เลย เปลี่ยนใจ`) =
  `clipjob.py production <job> auto`, same effect, no message.
- From then on it is a 🤖 job: per-shot review (router step 10) for every shot YOU render. A file Fix sends
  for ANY shot not yet in review, reserved or submitted in your Flow included: `ingest` it at once, then `ready`
  (his review, no vision). His file wins; your attempt stays on record with its credits.
- `takeover: false` + `why` = nothing changed (closed job, already auto, fallback, no shot left): end the turn.
- **A 🤖 takeover that cannot finish in the same turn** (Chrome, chips and settings not ready, a shot left half-reserved): `flow_chrome.py down`, `clipjob.py trouble <job> --step <attach|settings|chrome> --reason "<what Flow showed>"`, `clipjob.py production <job> prompt` (refused without a failed step or Fix's words), then a bare `pack <job>`. The reserved shot goes back to `pending` and the bare pack sends it with the header, refs and character. A reservation left open blocks the next `reserve`.
- **The first 🤖 step is the setup, not the render.** Opening the project, switching to Omni 360p and attaching the ref and character chips take several browser calls: plan the whole run before `flow_chrome.py up`. Long is no reason for 📝: he gave it to you.

## Fix changes his mind: he runs Flow himself (🤖 → 📝)
"ขอเปลี่ยนเป็นส่ง prompt มาเดี๋ยวผม gen เอง", "ขอ prompt", "credit ไม่พอ" on a 🤖 job, at ANY state, a render already sent included:
1. `clipjob.py production <job> prompt`: every shot without his file goes back to pending; your attempt and its
   credits stay on record.
2. He asked for a change ("ให้เปิดจอไว้"): edit shots.json (a changed scene: that board line too), then
   `clipjob.py shots <job> --spec <workdir>/shots.json`.
3. `clipjob.py pack <job>`, then wait for his clip: reply or bare mp4 → `ingest` → `ready`, as below.

Never answer with `MEDIA:…/shot1.txt`, a hand-edited copy of it (`shot1_open.txt`) or pasted prompt text: no copy
block, no reference photos, no character, no `[ช็อต K · job]` tag to reply to, and no gate read it
(acer-butterbear-al14 12-14: two bare .txt files, then his clip was refused; Fix: "ขอ prompt ก็ไม่ได้ส่งมาเป็น pattern เดิมที่มีปุ่ม copy
ให้ และรอรับคลิปที่ผมไป gen เอง"). An edit after the pack = shots.json → `shots` → `pack --shot K`, the same way.

`pack <job> --shot K` resends a single shot. Use it after a 🔁 tap, or when Fix asks for one prompt again.
`--shot` also sends every reference photo Fix does not hold yet: one whose picture changed since the last pack (`photo --use` rewrote `ref1.jpg`), and a new one named with `--ref <file>` (a re-crop such as the bare product without the ad card), which joins the job's refs. Never make a new ref file without `--ref`: a photo he never receives cannot be attached, so the render ignores it (cuktech-bp01-1216: "รูปพัดลมล้วนไม่มา"). The output row lists `refs_sent`.
**A job's FIRST pack must be a bare `pack <job>`** (no `--shot`): the flag suppresses the header AND the
reference photos along with the other shots, so a first pack run with `--shot 1` leaves Fix with a prompt and
nothing to attach in Ingredients (a job never packed whole has no record of what he holds).

## Taking the files back
- **Tries:** the pack asks Fix to write how many gens the file took (`รอบ 3`) in its caption: pass the caption
  verbatim, `ingest … --caption "<his caption>"` (or `--tries N`); no count = unknown, never 1. `tries` refuses a shot with no ingested file, so the count is recorded only after its file arrives. Fix never captions
  (0/5, 12-10): the 📝 'รับแล้ว' note carries `🔢 1/2/3/4+ รอบ` buttons (removed and restored 12-12 on Fix's word);
  a tap → `clipjob.py tries <job> --tap "<text>"`, Fix saying a count → `clipjob.py tries <job> N`. `clipjob.py genrate
  [--since D]` = gens per approved shot by model (🤖 attempts + 📝 tries) — the Lite vs Omni measure (2026-12-10).
  The tap is only a count: no shot changes state, nothing is packed again, he is not asked for a file. When he does re-gen a 📝 shot
  he runs the same prompt and sends the new file: `ingest` puts it in place of the approved one.
- **`ingest` refuses the quote** (cut tag, other job): read K and the job off the `[ช็อต K · job]` tag and rerun with `--shot K`, one-shot jobs too. No tag = ask, never guess.
- **A prompt changed after `pack`** = `clipjob.py pack <job> --shot K`; plain `pack` refuses a packed shot.
- **`ready --raw` takes the path `ingest` printed** (`<workdir>/shotK_a1.mp4`), never the cache path Fix sent:
  `assemble-check` echoes what `ready` recorded, so a cache path hands back the file BEFORE any repair you do to it.
- **Confirm the bytes before you ingest.** A reply that names a video but saved no file is not a submission:
  check the disk (`find /opt/data -name '*.mp4' -newermt '-15 minutes'`), and when nothing is there ask Fix to
  resend it as a file replying to that prompt — the shot stays `packed`, never `submitted`, and never answer a
  video reply as if nothing arrived. A reply whose metadata carries a saved path IS the file: ingest it from
  that path.
- Hermes passes the replied-to message text to you. Read it, find `[ช็อต K · job]`, and run
  `clipjob.py ingest <job> <file> --reply-text "<that text>"`. The tag, not the message id or the file name,
  maps the file to its shot.
- **A quote the gateway delivers cut mid-prompt is still the WHOLE quote — pass it exactly as received.** `ingest`
  parses only the `[ช็อต K · job]` tag out of `--reply-text`; nothing of the prompt body is compared, so a quote
  truncated anywhere ingests fine, and what the refusal catches is you TRIMMING or paraphrasing it.
  Do not rebuild the prompt body from `prompt_messages()` to "complete" a short quote — the tag is all that is
  read, and a rebuilt body can drift from what he actually replied to. A quote carrying no tag, or a tag naming
  another job, is unusable → ask the shot and rerun with `--shot K`.
- A video with no reply context means ask which shot it is (buttons `ช็อต 1 … ช็อต N`), then run `--shot K`.
  Never guess from the order or the file name: a wrong guess puts a good shot in the wrong slot.
  **Exception: a job with ONE shot has exactly one slot** — ingest the bare video with `--shot 1` and ask
  nothing; with N>1 the ask stands, because only then can a guess land in the wrong slot.
- The same bytes can arrive twice — a bare send, then the identical mp4 again as a reply to the prompt.
  `md5sum` both before ingesting: equal hashes mean one render, so ingest only the copy carrying the
  `[ช็อต K · job]` tag and drop the other. Do not start a frame review on a bare video either — the
  status/reply context decides the slot, the file name never does.
- **Fix's file IS his review (Fix 2026-11-22: "gen prompt แล้วผม reply กลับ ถือว่ารีวิวแล้ว ตีผ่านหมด ไม่ต้องให้ผม
  confirm").** Right after `ingest`: `clipjob.py ready <job> K --raw <file>` — no `--frame`/`--identity`, no
  `idcheck`, no `scan`, no vision call. It runs only the file gates (ffprobe; 🧑 the repeated-line cut and the
  link-line check) plus the pixel check (`prodcheck.py`, 0 vision: a product band that changes colour inside
  the shot), approves the shot and sends NO ✅/🔁 keyboard; a message goes to Fix only when one of them found
  something (ℹ️, no buttons — kiiz/cal-d 2026-11-25 shipped box drift with no product read at all). When every shot is approved, go straight to post.
  One exception (his go 2027-01-01): a ✋ file with a person's face or head in it is NOT approved; he gets the seconds with ✅/🔁 and you wait for the tap.
- **No gen is longer than the board he passed** (hanse-uv-10 01-01: `new --shots 2 --seconds 10` = 10 s EACH, 20 credits for a 10-credit board). `new` refuses other
  `--seconds` than the board's lines, `pack` / `reserve` refuse a shot over its line. Another length = he typed it, or a new board went to him
  (`clipjob.py board`): the lengths are kept at the stamp, an edit of board.txt afterwards opens nothing.
- **`ready` approves even when the text he sent names a defect** (`--frame` does not stop it; shio-uncle-boss 12-28 «ช็อต 1 มือเกินตอนแรก»). Read his message first:
  a defect or a redo word = `decide --text "🔁 …"`, never `ready`. A shot approved by mistake: `clipjob.py decide JOB K regen`. Never hand-edit the job JSON.
  **🔁 on his own file** works in `submitted` and `approved` alike (since 12-29): `decide JOB K regen`, tell him the shot is not used and what to change, `pack JOB --shot K`, then `ingest` his
  next file. A second `ingest` without that `regen` is still refused: a file that comes twice must not replace a shot by itself. Start no post before the new file is in.
- **A question about a voice or a picture carries the file:** «ฟังเสียงพากย์ vo.mp3 ในโฟลเดอร์งาน» went to his phone twice with nothing to play («ส่งมาให้ผมฟังหน่อย», 12-28). A garbled ASR alone is no question.
- A finding (hand count, face, a cut, a time) is told to him only after a vision read of that frame. A frame attached to a message is no read: without one say the check
  has not run yet. A finding that was never read is taken back in the next message.
- Run `ingest` as `terminal(background=true, notify=true, timeout=1800)`: the terminal tool refuses a shell `&`, a foreground call blocks the turn.
- A new file for an already-approved shot (Fix re-gens on his own) replaces it: `ingest` it the same way.
- `ready` notes anything below 720×1280 or a low bitrate on HIS file: Telegram re-encoded a "video" send (a 🤖 download
  from Flow is never checked for bitrate). Tell Fix once to
  send shots as a **file** (📎 → File); a file keeps Flow's original 720p.
- The Bot API download cap is 20 MB. A 10 s 720p shot is far below it. A bigger file fails to download,
  so ask Fix to export at 720p.
- Fix may finish the shots in any order. `ingest` accepts any shot that has been packed. The header asks him
  to gen them IN ORDER with the start-frame photo `ingest` sends back (onesuper-basket 2026-11-22: two shots
  made in parallel drew a 2-compartment and a 3-compartment basket). `start_frame_sent: null` = none went out: before he gens shot K≥2, `clipjob.py startframe <job> K` and
  send him the image it prints; `pack` alone sends the prompt and the product photos only, and the shot can open in another room.
- Fix changes the plan before any file (6+4 s failed → one 10 s scene): `clipjob.py reshape <job> --shots 1
  --seconds 10`, then the Switch / reshape steps — retime beats in `shots.json`, re-run `shots`, re-fit the
  VO line, `pack` again; delete the extra shot files (gotg-encore-s2 was cancelled and reopened instead).

## Fix's second Flow account (saved characters are per account)
A saved character exists only in the Google account/project that made it; the other account's Characters list
does not have it. `pack` therefore also sends the character's portrait when
`/opt/data/clips/characters/<name>.jpg` exists, and the header tells Fix to attach it as an Ingredient there.
The portraits come from the main account: one crop per roster name from the Characters page (0 credits), saved
under exactly the roster name. No portrait on disk = say so in the header message's follow-up and ask Fix which
account he is on; never swap in another character silently. A face attached as a plain image holds less well
than a saved character (unmeasured here): for a multi-shot 🧑 clip keep all shots on ONE account, and chain
from the previous shot's last frame as usual. The model line in the header (`Veo 3.1 Lite · 720p · x1`, or
Omni 1.2 Flash, 720p or 360p, when Fix picked it) is what Fix sets in either account; a job mixing models names it per shot. Do NOT follow a pack with a settings restatement: the header carries the model
line and every shot message carries `9:16 · <model> · <N> วิ · <credits>`, so a follow-up line earns its place only with what the pack
does not say — the ≥5 min gap between submits, the per-shot credit estimate, a quota line he asked for.

## Credits
Fix's own submits spend his Flow credits like 🤖. `ingest` reads the model off his file (Lite = 7.917 s → 10;
Omni = whole seconds → 3/s, at 360p 1/s) and records that estimate with `credits_est`, so the clip-log row has a number (it was
`null` on six 📝 jobs of 11-19..22). A different real figure from Fix: `ingest --credits N`.
Credits short after his 🤖 tap ("Credit ไม่พอ"): `production <job> prompt` + `pack`; his figure beats the board's.

## Omni 360p = the default of every 📝 job (Fix 2026-12-14)
Fix runs Omni at 360p when he generates himself. `new` / `production … prompt` sets it by itself
(1 credit/s: 8 s = 8) unless his order or his board button named another; 🤖 defaults to Lite. It follows beats better than Lite and keeps
face, hair and Thai speech; small print comes out wrong (a bezel logo read "ANAS") and a thin rod the prompt had not
named was lost. An upscale sharpens a wrong detail, it does not repair it.
- **CapCut is out of the flow** (Fix: "capcut เลิกใช้ใน flow เราไปเลยนะ"): never name it, offer it or ask for it. Measured on three clips, its
  export lost about half of the fine detail and showed frames twice. The 720p file comes from Flow's free `720p Upscaled` download
  (same frame of advice-a298: far sharper than `ingest`'s own scaling), else he sends the 360p file as it is and `ingest` scales it (next bullet).
- **AI upscale of his raw 360p file** (Fix 2026-12-15, `scripts/ai_upscale.py`, 0 credits, ~28–48 min per 8 s clip, several shots one after
  another). `ingest` puts a plain 720p in place at once, starts the AI in the background and tells Fix the minutes itself; the same
  file turns sharper in place when it is done. Go on with `ready` and the next shot's start frame. Every shot approved → `clipjob.py ai-wait <job>` with
  `terminal(background=true, notify_on_complete=true, persist_on_release=true)`, end the turn, and it wakes you: `assemble-check`, post, deliver in that turn.
  "เอาเร็ว" / "ด่วน" in his caption = never started; said later = `clipjob.py ai-skip <job>` and go on with the plain file. A failure does the
  same by itself (`assemble-check` prints a NOTE): no second try, no question to him. It sharpens faces, hair and edges, it does not
  repair small print. A 720p file and a 🤖 shot never use it.
- A file that went through an editing app anyway is repaired without a word: `ingest` cuts a dark silent ad card at the end (`ad_cut`) and
  drops repeated frames (`copies_cut`, back to 24 fps) before it reads model, seconds and credits (`scripts/adtail.py`); `ready` refuses a take that
  still ends on the card, `deliver` a black tail. A card it missed: cut the file at the last real frame with ffmpeg, `ingest` that, note the job.
- Name every thin part (rod, strap, hook) in the prompt's structure block.
- 📝: the pack tells Fix to set `360p`. A raw 360x640 (`ingest` scales it) and Flow's `720p Upscaled` are both taken. On the phone that choice shows
  only in an account with Gemini AI Pro (Fix 2026-12-15).
- 🤖: IU sets 360p and saves Flow's free `720p Upscaled` copy herself (0 credits): `submitted` prints the
  command; `flow-driver` → `references/flow-browser-env.md` → Omni 360p.
- An upscaled file has Omni's size and length, so only the shot's plan says it was 360p: he says he used another model →
  `clipjob.py model <job> omni720|lite --shot K` before `ingest`, or the credit estimate is wrong. Never ask which he used.

## Flow refuses a generation (`สร้างไม่สำเร็จ`)
- **Before the model or the wording, read the ARTIFACT you sent: `cat <workdir>/shot<K>.txt`.** A prompt Fix reports as
  `รันไม่ผ่าน` is usually a broken file, not a policy hit: a `shots.json` field written as a bare STRING instead of a list is
  joined one CHARACTER per line into the prompt, and the model will not run that (`shotbuild.load_spec` normalises the field
  now, but a file written before the fix — or by hand — still carries it). Fix the spec → `shots` → `pack <job> --shot K`,
  which sends a NEW message: name that id and tell him the older prompts are not to be used, because every earlier copy stays
  in his chat and he runs the one nearest the top.
- **Read the error dialog yourself with a vision call before telling Fix anything about credits.** The gateway's
  auto-description of a Thai screenshot inverted `คุณจะได้รับเครดิตคืน` into "will NOT receive a refund" once,
  and the wrong number then went out as a status line that had to be retracted. A policy refusal
  (`การสร้างนี้อาจละเมิดนโยบายของเรา`) IS refunded: it costs nothing, and the answer is never "budget N extra credits".
- Lite stays on the menu for this very case (Fix 2026-12-15: removed for an hour, put back: "ลืมนึกถึงกรณี gen ไม่ได้ติดนโยบาย").
- **First move = the model, not the prompt: ask Fix to switch that shot to the OTHER model** (Lite ↔ Omni 1.2;
  Settings → model; same prompt, same chips; the cost of the switch in the question), then back for the next shot —
  Flow keeps the last model per project. Record it: `clipjob.py model <job> omni|lite --shot K` (+ `pack --shot K`
  when the header must change); his file's length corrects it anyway at `ingest`. ps2-hdd-175-pres shot 2
  (2026-11-24): every retry refused on Omni 1.2 (80 min), Omni 1.1 rendered first time (1.1 left Flow 12-05).
- **Refused on BOTH models = the model is not the variable — the trigger is in what you attached OR
  what the prompt SAYS.** Attachments first: a person portrait attached as an Ingredient rather than a Character
  chip is the usual image-side culprit — drop it, describe the presenter in the prompt with the gender stated
  explicitly, rewrite, then `clipjob.py pack <job> --shot K` (prompt only: refs and character portrait are not
  re-sent). When every attachment is clean the trigger is TEXT-level, and Flow's safety filter reads the Thai
  script as eagerly as the English prompt: strip the cues that name the risky act or its setting (alcohol venue,
  drinking, "worried about driving home", lips-on-device contact) from BOTH languages in ONE pass, keeping the
  scene's intent, every selling point, the shot length and the beat structure — the scene survives as intent,
  only the trigger words go. Then re-pack and tell Fix which words changed and why: the board's approved VO is
  his sign-off, so a changed line is stated before he resubmits, never edited silently. Refusals are refunded
  (0 credits), so a failed rewrite buys one round-trip, not a spend: ask Fix to paste the dialog's exact wording
  instead of guessing a second cause.
- Refused on 1.1 too: ONE change per round — the single structural difference from a shot of the clip that passed
  (most often the action that forces Flow to render an IP-bearing asset: real game covers, brand art), edit only
  that, `pack --shot K`, and tell Fix which words changed and why. Testing without the start frame =
  `pack --shot K --no-start-frame` (it refuses while the prompt still asks for one); a plain re-pack says to attach
  the frame again (pack prints a `warn` for it), so that round would not test what you think it tests.

## Deliver acks (moved from the router, 2026-11-22)
Since 2026-12-14 post settles ASR noise itself (`scripts/voiceflags.py`): a word Whisper misheard, an interpolated time, a
number spelled out = a line in the report's `notes`, no flag; a line Flow never said loses its sub. What is left as a flag is
his: a spoken price or link, a mostly different script, a sub over a face. `deliver` refuses while such a flag is open. Tell him
each flag with its frame time; he picks "ส่งแบบนี้" or regen. As-is = `--ack "<flag text>=<his call>"`, ONE `--ack` per flag: they append
and each splits on its first `=`, so `|`-joining two flags in one `--ack` leaves the second undecided and the
refusal repeats. Flags matching `auto-added` (an old report's auto pill) are informational — `deliver` skips them, so
never spend a question on one. Each ack's KEY is matched as a SUBSTRING of the flag text, not as a paraphrase: a
key naming the phrase two flags share acks both in one `--ack`, while a key that appears in no flag changes
nothing and the refusal repeats.
**Who settled it (12-20):** the log says who: his call goes in with HIS words (`<flag>=ส่งเลย`, looked up in the chat), yours as
`<flag>=IU evidence: <what you measured>`, a question nobody answered as `zero-spend default (clarify timed out)`.

## Switch / reshape (moved from the router, 2026-12-02)
- Fix switches to 🤖 after `pack`: tap `🤖 ไอยูกด Flow แทน · <job>` → `clipjob.py decide --text "<text>"`, typed →
  `clipjob.py production <job> auto`; then flow-driver from the shot it names (never after `fallback`).
- Fix asks for the prompt on a 🤖 job: `production <job> prompt` + `pack` (he runs Flow himself, above).
- Fix changes the shot plan before anything rendered (6+4 s → one 10 s): `clipjob.py reshape <job> --shots N
  [--seconds …]`, retime the beat labels in `shots.json`'s `actions` to the new duration, re-run
  `clipjob.py shots <job> --spec <workdir>/shots.json` (never hand-edit `shot<K>.txt` — the gates run there),
  `pack` again — never cancel and reopen. A LENGTH change re-fits the approved VO line to the new window too
  (vofit `fits` for 🧑, product-mode.md's char budget for 📦): trim filler only, make the identical cut in
  `board.txt` and the VO plan, note it in the job, and quote the NEW credit cost from reshape's output in the
  status line — his board tap priced the old length.
- Ingest details: with one shot waiting `--shot K` is the answer, not a
  guess. `ready` before `ingest` refuses with `ready needs --raw FILE and --frame …` — the ingested attempt is what
  makes `fix_reviewed` true and lets `ready` skip `--frame`.
- `intake_images.py` writes into the JOB workdir `intake` created; given `/opt/data/clips/work` itself it scatters
  `imgN.jpg` + `intake_sheet.jpg` across the shared root, where they read as stray job files.
