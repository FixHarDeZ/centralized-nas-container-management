# Storyboard template (Fix 2026-11-09, mandatory before any Flow generation)

Why: two 10 s takes of "hold it up / press / set down" read as filler (vacuum-bag clip). Fix wants every shot to SHOW the product working.

## Rules
- Arc: problem -> product doing its job (step by step) -> result. Every shot = ONE visible action where the product performs its function. "Holds it up to camera" alone is not a shot.
- **Draft from the closest prior job of the same mode, not from the template alone:** closed workdirs keep their
  `board.txt` (`ls /opt/data/clips/work/`, newest rows of `clip-log.jsonl`) — copy the structure and the
  already-settled lines (risk + fallback, quota figure with its read date, identity line) from the last delivered
  clip of the same category, then change only the product-specific parts. Shot files are never copied: they come
  from `clipjob.py shots` (`templates/clip-prompt.md` → Builder), which lays in the ON-SCREEN TEXT block itself.
- **Hand plan on every 🧑 / ✋ shot line (Fix 2026-12-01):** `— มือ: ซ้าย <ถือ…/ว่าง> / ขวา <…> · สินค้า <อยู่ไหนตอนจบ>`,
  with `→` between beats when a hand changes job. Walk it before the board goes out: two hands only, a hand that
  holds never also points or strokes, and at the close the product is held up to camera, worn or set on a named
  surface — never in no hand (no point-down ending since 2026-12-04). A product FIXED to a surface (wall-mounted
  shelf, mirror, wall rack) cannot be that lift: close on her hands RESTING on the mounted product — the wall is
  its named surface — one hand per item so the ledger stays walkable; never write a lift of something bolted up,
  and never a bare hands-at-her-sides ending. yuedpao-cardigan-2026's board had one cardigan per hand, then "ชี้แล้วลูบ
  กระดุม" (a third arm) and a point-down ending with the garments in no hand (they float); Fix caught it, the beats
  were rebuilt (both hangers in the left hand from beat 2, right hand free). **Order: write `board.txt` →
  `clipjob.py board <job> --check --mode <mode> [--recipe rc-N]` (validates only, stamps nothing; `--mode` matters only while the
  job has none — `intake --mode …` sets it there) → `clipjob.py board <job> --hook-id <id> [--recipe rc-N]` — the stamp goes BEFORE
  the send: a stamp refused after it leaves Fix holding a board that was never checked → send the board → `board --check` again with
  the SAME flags → ONE `clarify`.** A 🧑/✋
  shot line without `มือ:` is refused there, before Fix sees the board — and `มือ:` must sit ON the shot line
  itself (the same physical line as `1. [P …]`, the only one `BOARD_SHOT_RE` matches): a hand plan written as
  its own line underneath is invisible to the check and the row still refuses.  The shot prompt then carries the same plan
  as its Hands ledger (`templates/clip-prompt.md`), which `pack` / `reserve` check. The ledger row names the product in a
  `products = <item name>` field (`left = …; right = …; products = <item> in left hand`) in every beat: a row without it is
  refused by `shots`, and the word `label` in a spec is a refused style word (write `printed side` / `front side`). The ledger walks item by item: the
  product must be named in EVERY beat under the same item name until its close, so a beat that drops the item from the
  list (the item sits on a shelf, then appears in a hand with no transition) is refused even when the story is right.
  **The product is in her hand from the first frame; no หยิบขึ้นมา beat in a set full of its kind (Fix 2026-12-14).**
  `ยืนหน้าชั้นโน้ตบุ๊ก … แล้วหยิบเครื่องนี้ขึ้นมา` came back wrong on 3 of 4 takes (acer, msi ×2): the spot she lifted it from
  still had a laptop, or one popped up in her hand; the clean one (dell) got a bare counter by luck. Write `ถือ<สินค้า>ไว้ในมือตั้งแต่ต้นคลิป` + the recipe's beats (→ Recipe),
  `มือ: ซ้าย ถือ<สินค้า>` from beat 1 (the ledger then needs no resting place); the problem is her face and the พากย์,
  never an old one on the shelf. The shop itself may stay as the backdrop. A clip that needs the lift: `เคาน์เตอร์โล่ง มีเครื่องเดียว`. `board --check` refuses the line
  (`scripts/liftrule.py`), `shots` refuses the same beat in shots.json; `clip-prompt.md` → Lifting the product.
  **A product held in BOTH hands is never turned to its back on camera (Fix 2026-12-17).** acer-predator-atlas shot 2
  `พลิกด้านหลังเครื่องเกมโชว์ช่องระบายอากาศ`: Flow tumbled the two-grip handheld end over end and drew the back from the
  back photo upright ("หมุนไปด้านหลังตีลังกา แต่ด้านหลังโชว์เห็นไม่ตีลังกา"); 3 gens, and "turn it left to right, the top edge
  stays up" came back the same. One-hand turns (pliers, cutter, hinge, phone cases) passed. Write the front to the camera
  first frame to last, `→ เอียงโชว์เล็กน้อย →`; the back = its photo as a sticker in post over the พากย์ that names it
  (0 credits; say `ด้านหลัง = รูปสินค้าแปะตอนตัดต่อ` on the board), or leave it out. A shot that STARTS on the back does
  not help: its start frame is the front-facing last frame of the shot before. `board --check` / `shots` refuse the
  turn (`liftrule.py`, `FLIP_OK=1` only when Fix asks for it on camera).
  **A laptop is open from the first frame to the last (Fix 2026-12-14):** `ถือโน้ตบุ๊กที่เปิดฝาไว้แล้ว หันจอเข้ากล้อง ตั้งแต่เฟรมแรกจนจบ`, never เปิดฝา /
  ปิดฝา / ฝาหลัง as an action (Flow invents the back of the lid). `LID_OK=1` only with a photo of the closed lid.
- **Every action Fix orders must appear in a shot line's own words** (who does it, with the product where): `board --check` refuses an ordered verb (ถอด, ใส่, วิ่ง …) that no shot line draws, and the same verb goes into that shot's `actions` in shots.json. Rewrite the shot; never add a separate note under the board.
- **Tool products with a spec number (torque, watts, volts, RPM) get the 🧊 `แทรก 3D` line** under ✂️ with its two spoken phrases as `board --check` prints it, or it refuses (Fix wants it without = his words «ไม่เอา 3D», the script reads them).
- **Copy `credits_line` and `shape_line` from `board --check` verbatim** into the board's 💳 and 🔎 lines; the check's `warning` names them when they are missing, and a retyped one is the wrong figure.
- **Hands-mode board (✋, rc-8) checklist — run it before `board --check`:** every shot line carries `— กล้อง: <move>` (the recipe's closed list, em-dash form); shot 1 carries `กราฟิก: headline "<คำ>"` on its own line segment; the hand verb for a held product is `holds` (`rests on` / `resting on` reads as a free hand and fails the ledger). Shot K's first beat hands row must equal shot K−1's last beat hands row word for word, or `shots` refuses it. A monitor, screen or other LCD product needs the `🧊 แทรก 3D` line under ✂️ (`scripts/insert3d.py`); `shots.json` also needs `pitch`, a `screen` line for any product with a display, and a per-shot `camera`. `size` takes a figure with a unit: a title that names one (27 นิ้ว) counts as the figure.
- **Write a hand that holds nothing as what it does** (`rests on her knee`, `rubs her neck`), never the bare word `free`.
- **Name the hand in every ledger row, not the person.** `products = <item> in right hand` passes; `in her hand` is refused because the gate cannot tell which hand is free. A beat that starts with the product lifted from a lap or the table still counts as its holding hand's first frame, so the ledger row for beat 1 names that hand, not a free one.
- **`size` and `vofit` inputs are checked before the board.** `clipjob.py size` refuses a phrase without a unit (`palm-sized` alone is refused); when the listing has no figure, `size <job> --unknown "<why>"` is the answer, and the spec's `size` words still describe it in hand/body terms, no digits. Run `vofit` on each line as written: a line the gate marks `too long` is rewritten inside the `fits` window, not sent.
- **`intake` says spec conflict: first see whether the two numbers belong to two parts** (RAM 32GB, graphics card 16GB). Then name the part with its number on the 🔎 line and keep it out of the VO and pills; ask Fix only
  when ONE part shows two numbers.
- **The 🧊 line is no question before the board:** paste it, he says no on the board if he does not want it (comset 12-28 waited for an answer nobody needed). 🧑: it lies over her voice, the clip keeps its length, so the two phrases on it stand word for word in the พากย์ of one shot (not first, not last).
- **Model name on the picture = model name in his order / link?** Compare them before the board. A different one (card `V308`, link `Mini`) goes on the ⚠️ line: found after the render it is a failed identity and a paid retake.
- Source the beats from the listing's own how-to / feature / before-after images (gathered by `intake_images.py`). They are storyboard material even when they cannot be attached as references.
- Pace submits ≥5 min apart (Fix 2026-11-09, quality over speed), so a 5-shot board adds ~20 min of wall clock. Say so in the board.
- Shot length (Fix 2026-12-09): **Veo 3.1 Lite (default) renders every shot ~8 s for 10 credits, no seconds
  control** — plan 8 s shots and fill each VO line to 8 s (`clipjob.py vofit … --seconds 8,8`; a short line leaves a
  silent tail or Flow pads it by repeating). A "20 วิ" order = 16 s ≈20 or 24 s ≈30 on the approval buttons.
  Omni 1.2 (every 📝 job at 360p, or an order word) = 3–10 s per shot sized to the speech
  (6–8 s normal; ~4 Thai syllables/s), 1 credit/s, `new --model omni --seconds 8,6` = 360p + a free upscale (`references/prompt-pack.md` → Omni 360p),
  never 11–15 s (double rate). Native 720p = `omni720`, 3 credits/s, only when Fix says 720p.
  **The shot lines add up to the seconds he ordered** (10 วิ = one 10 s Omni shot, ✋ 6+4): `board` refuses another total since 12-27 (two 10 วิ orders
  went out as 8 วิ boards); only an order naming Lite, or a squat case in a hand, takes the nearest multiple of 8.
  The clip length is the sum of the shots (post adds none): show that total on the board, and mark which option
  fits what is left in the account (`house-rules.md` → Credits).
- **Lite boards show what Lite renders (2026-12-10).** Veo 3.1 Lite drew every contact move wrong on 12-09/10 — plug
  it into a power strip + cable into the laptop (the cable came out of the strip), drive a screw into a shelf (wrong
  end, then flipped): 4 of 4 takes; the hold-and-show retakes passed, so the clip stopped matching the approved
  board. On a Lite board each shot line is hold / show / tilt / gesture / wear / simple use of the product ALONE
  (a brush scrubbing a floor rendered fine); a move that makes the product meet another object (เสียบ, ต่อสาย,
  ขันสกรู, ติดตั้ง, ประกอบ …) goes on the ⚠️ line as the Omni option: `ถ้าเลือก Omni: <ท่าใช้งาน>`.
  `board --check` refuses such a shot line (`--model omni` when the order named Omni; `LITE_ACTION_OK=1` = Fix
  asked for it on Lite) and `shots` / `pack` / `reserve` refuse the same verbs in a Lite shot's actions.
  The match reads only the action part of a shot line (before `— พากย์` / `กราฟิก` / `กล้อง`), so the camera move `ดันเข้า` and nouns (`ช่องเสียบ`, `ที่เสียบ`, `หัวเสียบ`) pass since 12-22 — **but only when the camera segment carries its `— กล้อง:` em-dash**: the split cuts at the first `— พากย์` / `— กราฟิก` / `— กล้อง` marker, so a `กล้อง:` glued bare at the line's start is never split off, the camera word stays inside the matched part and `ดันเข้า` is refused there — write it in the template's form, `… — กล้อง: <move>` after the other segments. A real refusal = rewrite the action;
  never reach for `LITE_ACTION_OK` to get a board past it.
  `board --check` also returns `model_advice`: `recommend: omni` (rigid product with a screen / fine parts, or a ref
  under 150k px like 156×650: Lite redrew both cuktech chargers as a phone slab) → the board question carries the drift
  risk on the 🤖 button's side. He taps 📝 (Omni 360p) or the order names Omni → the shot files take the ⚠️ use beat.
- **A 📦 shot line = stage + light + camera** (Fix 2026-12-19 «ขอแบบอลังกว่าเดิม»; `board` refuses a plain one): `สินค้าบนแท่นกลมเงา
  ฉากหลังไล่สี<A>-<B>สด แสงขอบสองสี ประกายลอย · กล้องพุ่งเข้า → โคจร 45° → มาโครที่ <จุดขาย> → จบเต็มเฟรม` (`references/product-mode.md`
  → The show).
- **Squat phone case (2026-12-18, Fix: "Omni 360p บังคับ graphic ล้วน Lite ถือได้").** A phone / tablet case whose ref
  measures w/h ≥ 0.65 (iPhone Duo, Fold) is hand-held (🧑 / ✋) on **Veo Lite only**, 8 s shots; its board question
  shows the two Lite buttons. Omni (360p and 720p) = a 📦 board, product only, no hand and no presenter in any Flow
  shot. caspace-duo: 5 hand-held Omni gens drew a tall phone (≈0.5 on a 0.73 case) with the fraction written, without
  the word `iPhone`, with a tight ref crop; the product-only gen passed. `board`, `new`, `model`, `pack` and `reserve`
  refuse hand-held Omni; `SQUAT_OK=1` = Fix asks for it after hearing this. No
  outline on the ref (an ad card) = the title decides: a case for a foldable (iPhone Duo, Z Fold / Flip …) is Lite too (Fix 12-28).
- **Omni: keep every per-shot second count inside what the Flow duration control can actually express** (buttons `4s/6s/8s/10s`, or a 1-s slider when the panel renders one — `flow-driver` → `flow-production-notes.md`). A board promising 7 s per shot while the  control offers only even seconds forces a mid-run re-split; when that happens the APPROVAL still binds the totals, so re-split to offered values keeping the same clip total and same total credits (7+6+7 → 8+6+6), and say so in one status line instead of re-asking.
- **An ODD ordered length no split can hit exactly (สั่ง 15 วิ, 2 shots) is the same fork shape, settled BEFORE
  the board:** put the nearest expressible totals on the approval buttons (`ผ่าน 8+8 = 16 วิ (≈48 เครดิต)`,
  `ผ่าน 8+6 = 14 วิ (≈42 เครดิต)`, `แก้ storyboard`, `ยกเลิก`) and say the mismatch in the question text — one
  tap approves AND picks, no extra ask. Size the final shot's line so it passes the length gate at the fork's
  SHORTER shot (≤11.5 chars/s there) while still filling the longer one ≥70 % speech: the quota-fork rule below
  sizes to the LONGER split to avoid underfill, an odd-length fork fails the OTHER way — a line sized only for
  the 8 s half is refused by `pack` when he taps the 6 s one.
- **In 📝 mode Fix sets the durations himself, so plan only what the duration buttons offer (4/6/8/10 s) unless
  this run has SEEN the 1-s slider work** — a board promising 3 s per shot comes back as three 4 s files, and then
  the clip length and the credits follow the FILES: sum the actual durations, and put the delta from the board's
  total (and the real credit figure, rate × file duration — the job row's `credits` are computed from the PLANNED
  seconds, so longer files make it under-report) in `deliver --notes`. Never re-cut the delivered clip down to the
  planned total, and never re-ask: his own render durations are the answer.
- Mix shot types:
  - `P` presenter to camera (hook, reaction, result) - character chip attached, Flow voiceover.
  - `H` hands close-up doing the action (no face, NO character chip - also avoids the prominent-person refusal).
  - `R` result / before-after (product in place, wide).
- **The order text's own selling points go on the FIRST board** — the counts, specs and compatibility Fix pasted with the link ("175เกมส์", "(PC/PS2)", "2.5 นิ้ว"): each one is in a พากย์ line or a shot, or the board says why not; price / promo words never. ps2-hdd-175 11-24: the first board left out 175 games and plugged the drive into a PS2 instead of a PC, and both came back as revision rounds.
- Hook line = the template's own form, e.g. `<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที`; 💳 line = `board --check`'s `credits_line`, copied verbatim (IU 2026-12-15: a retyped one gave Fix the wrong figure).
- Hook category = a heading of `templates/hooks.md`: `gadget` covers PCs / คอม / electronics AND hand tools / เครื่องมือช่าง (`pick-hook --category tool` or `computer` finds no id: use `gadget`).
  `pick-hook` can return the hook a job of the same product class used today: look at today's `clip-log.jsonl` rows before taking it.
- `clipjob.py size` takes figures with a unit only; a phrase ("as tall as a child's torso") = `--unknown`, and the phrase goes in the spec's `size` words.
- Voiceover line per shot must describe what is on screen in that shot. Count it: ~3.5-4.5 Thai syllables/s, **it fills the shot: 8 s = 76–92 chars, aim ~84 (Fix 2026-12-14: "บังคับบทพูดให้เต็ม 8 วิ"); `board --check` refuses a 🧑 line outside the window: short = add one true selling point from the listing, never filler.** H shots may carry no speech (music + SFX, our sub/pill only).
- **The voice field is `— พากย์: "…"`, on the shot line itself** (`board` refuses a 🧑 shot without it, or a Thai line under a name no check reads;
  `พูด:` is read as พากย์ since 12-25: five boards wrote it and every voice check passed unread). A silent shot says `— (ไม่มีเสียงพูด)`.
- **Big letters and last words are new on every clip** (`repeatrule.py`, 12-25: «สายแคมป์ต้องมี» on three clips in one day, «…ตัวนี้จบเลย» closing three
  voices). `board` compares the headline and the end of each พากย์ line with the last 10 clips: the same headline, a second `สาย…ต้อง…`, or 9 letters of the
  same close = refused, with the used headlines listed. Name what only this product does (`ขน 300 โลเที่ยวเดียว`). `REPEAT_OK=1` only when Fix wrote the line.
- **What Fix ordered her to do is on the shot line, and the product is in one place** (12-28): «วิ่งที่สวน» = `วิ่งเหยาะๆ ในสวน`, never standing there; an
  accessory is in her hand or on the rug, never both.
- **Shoes in a 🧑 clip are worn, or stand on the floor beside her foot** (`footrule.py`, shu-gummies 12-25, cancelled: «รองเท้าคู่ใหญ่มากเท่าตัวคนเลย»): every
  shot line says so (`สวมรองเท้าทั้งสองข้าง … ชี้ที่ส้น`), never `ระดับอก` / `ข้างแก้ม`, and no hand holds the shoe or its sole (she lifts her foot, 12-28). `FOOT_OK=1` only when Fix asks to see it held up.
- **Count each shot's พากย์ against the LENGTH gate before the board goes out**: `ก-๙` + Latin/digits inside the
  quotes, ≤11.5 per second on the final shot and ≤12/s elsewhere (`clipjob.py new` prints it as `vo_rate`; `pack`
  refuses past it). The gate fires only after Fix has approved, so a line over it can then be fixed only by
  editing the script he signed off on — measure first, send second. Measure the line AS WRITTEN FOR THE BOARD,
  before `send_status.py`: run `clipjob.py vofit "<line>" --seconds <n>` per shot — it is the counter `board --check`,
  `new` and `pack` all use, and a hand count with `len(re.findall(r'[ก-๙A-Za-z0-9]', line))` DISAGREES with it on the
  same string (Thai combining marks sit in that range), so a line that looks inside the window by regex can still come
  back `too long` — iterate candidates through `vofit` until it prints `verdict: ok`, never trust a hand count.
  `vofit`'s chars / seconds is also the rate for the ≤11.5 / ≤12 per-second rule. **That number counts CHARACTERS, not seconds of
  speech** — a Thai syllable averages ~2.9 of them, so `chars / 4` is NOT a duration: divide by ~2.9 first, then by
  the ~4 syllables/s rate (110 chars ≈ 38 syllables ≈ 9.5 s, which fills a 10 วิ shot). Sizing a shot from
  `chars / 4` reads every line ~3× too long and gets a line that already fills the shot cut down. An approved line still coming back over is
  trimmed, never re-drafted: cut function words and filler only, keep every selling point and the link line last,
  and put the trim in the job's `note` (a length-fit edit, not a new script).
- **The พากย์ lines printed on the board ARE the approved script** — the scene's `Audio` line (🧑) and the post TTS plan (📦) take them verbatim, with length-fit edits only: expanding the content contradicts the approved board and burns a TTS take just to learn it overshoots the shot.
- Plan the graphics v2 layer per shot: punch-in at the money moment, EN pill (<=2 words), product cutout, before/after card. **Count the pill's whitespace tokens while writing the board**: `&` is its own token, so `Tie & Go` = 3 and `post_presenter.py` refuses it — that gate fires only after the approved board is already running, so word pills ≤2 tokens from the start. **📦/✋ have no punch-in** — `graphics_layer.py` has no zoom effect — so for those modes the board plans a sticker (arrow/sparkle, `anim: pop`) at the money moment instead; never promise in an approved board what post cannot render.
- Flag risky actions (zips, valves, fine finger work, text on product) and name a fallback shot.
- **A board whose shot rows name DIFFERENT locations settles the set fork while the board is pending:** shots
  chain from the previous shot's last frame and Flow cannot repair a set seam across that chain — a second
  location renders as a morph at the cut. Put it on the board's ⚠️ line and raise it as one more question in the
  SAME approval `clarify` (same slot the count question uses): choices = the single sets the shots imply plus
  `2 ฉากตามบอร์ด (เสี่ยงภาพเบี้ยวตอนต่อเฟรม)`, defaulting to the single set the VO leans on — one tap then
  approves AND picks. Discovering the seam AFTER approval costs a second round trip for the same decision; if it
  was missed anyway, settle it in ONE clarify before any prompt is written — never silently rewrite the
  approved board. Whichever set wins, every shot prompt names that same set, and shot K's beat 1 starts exactly
  where shot K−1's END STATE left the product and the hands (that last frame IS shot K's start frame).
- Rigid product (rack, shelf, cabinet, device) in 🧑/✋ and Fix named the mode in the order (router Q1 skipped): put the Q1 warning on the board's ⚠️ line — Flow redrew its parts/size in 3 of 3 such jobs (2026-11-10/11/14); the risk does not disappear with the question.
- **The order asks to SHOW two variants in one 10 วิ ("โชว์ทั้งแบบ A และ B ใน 10 วิ"): one shot, not two.** Two
  gens double the submit risk and need a second on-screen price read; instead WEAR one variant and HOLD the other
  up (on a hanger / folded), attach BOTH refs as ingredients (chipcheck verifies each), and lock both in the
  prompt's structure block — exact piece counts for each, "never merge them, never add a third garment" — so one
  idcheck verifies both. Split 2×5 s only if Fix insists both be worn, and read that duration's credit line from
  Settings before putting the number on a board.
  **More than two colours ("ใส่สีเบจแล้วอีก 2 สีถือไว้"): the same one-shot shape — wear the hero colour, then
  count the FREE hands, not the colours.** Keep one hand free for the closing lift, so with two
  colours left to show BOTH go in the other hand (stacked, or draped one over that forearm); give every held colour a fixed place and KEEP it there for every beat — a hand
  that changes which garment it holds mid-clip is how two loose items merge or drop. **When Fix names colours
  you hold no photo of (a board revision swapping the colourways), fetch the brand's official renders instead of
  shipping prompt-only colours** (`references/product-image-prep.md` → official brand renders): a recolour in the
  prompt leaves `idcheck` nothing to compare against. Attach every colour's ref, lock the total as an exact count
  ("THREE garments: one worn, two held — never a fourth, never two merged"), and write the board's ⚠️ สำรอง as
  ONE conditional sentence OUTSIDE the beat rows (`if the pair cannot stay side by side, she drapes one over her
  LEFT forearm`), because `handsrule.py` parses only the `Beat N hands:` rows and conditional prose can never
  break the ledger.
- No link line or link gesture in any shot (Fix 2026-12-04): the last shot ends on the product and a short closer.
- No price, no unverified claims (%, seconds, certifications) in any line.
- **CJK title (JP/CN import):** the product's OWN title is the usual CJK-gate trigger — habit puts it in the
  board's พากย์ line and the 🔎 cover line. It enters neither: Thai TTS garbles a non-Thai title (the brand-name
  rule already keeps an uncertain reading out of VO), and CJK never goes into any outbound line — describe the
  cover in Thai prose (`ชื่อเกมภาษาญี่ปุ่นสีเงิน` plus the Latin subtitle when the box prints one) and write the VO
  without the title (the wordmark is on the box in frame).

## Recipe (🧑 / ✋, Fix 2026-12-21 «ไม่ใช่แค่ถือสินค้าพูดเฉยๆ», IU picks, never a question)
25 boards in a row (12-17..12-21) were one static shot of "holds it, looks unsure, turns it to the camera, smiles". The
product rules above stay; the story, the camera and the acting change, one recipe per board (`scripts/recipe.py`):
1. `clipjob.py pick-recipe <job>` (pass `--mode hands|presenter` while the job row is still mode-less — intake
   records the mode only at `new`, and the bare call refuses) → the least recently used recipe for the mode, never one of the last 3 boards, never rc-0 (the classic: only when Fix names it
   with ✏️), never rc-6 on a family board; ✋ = always rc-8 (Fix 2026-12-23, `hands-mode.md` → Standing recipe). Its card
   gives `board_line` (paste as is), `beats` (the shape of the shot lines), `camera`, `cut`.
2. Every shot line: `— กล้อง: <move> [→ <move>]` from the closed list (`นิ่ง` `ดันเข้า` `ถอยออก` `เดินตาม` `แพนตาม`
   `สไลด์ข้าง` `มุมต่ำ` `มุมสูง` `มือถือ` `ถอยเร็ว` `ดันเร็ว`); at least one shot moves; never an orbit (it shows the back: the flip rule);
   walking stays inside the SET. ✋ = no `เดินตาม` / `มุมต่ำ` (no face).
3. One `✂️ ตัดต่อ: <trick> @<วินาที>` line: the post trick (punch zoom, feature sticker, number pills) and when it lands.
4. `board --check --recipe rc-N` and the stamp with the same flag; `shots.json` copies each shot's กล้อง: into `"camera"`
   (`shots` refuses a missing one; it becomes the prompt's Camera line).
5. Write the recipe's beats, not rc-0's ลังเล → โชว์ → ยิ้ม under another name (`board --check` refuses it). Lite rules
   still hold: rc-3 "ใช้งานจริง" on Lite = the product used alone, no contact move. The ✏️ answer that changes the recipe =
   a new board in his recipe (`RECIPE_OK=1` when he picked one of the last 3).
6. **rc-9 «รีวิวถ่ายเอง» (Fix 2026-12-30, 🧑 only) = when his words ask for that look** («รีวิวถ่ายเอง», the older «รีวิวบ้านๆ», «แนว UGC», «แบบมือถือถ่าย»): `pick-recipe`
   gives it by itself, and `board --check` refuses it without his word / another recipe against it. It says nothing about the cast: the presenter is the normal roll, only «ตัวละครบ้านๆ» asks for a บ้านๆ face;
   both together are fine. The board still goes to him. What it changes:
   - The product is in use in her hand from frame 1 (no picking it up off a table: the lift rule) and she talks from the first second; one beat = one
     thing the listing sells, shown being used; the close is an invitation, no order.
   - `Set:` a real place of its use with that place's natural light, two or three plain props by name (`shots` refuses a studio / showroom set).
   - The ✂️ line is the rc-9 wording exactly (`ตัดต่อ: โพสต์เบาๆ: ซับ + headline 1 อัน + pill จุดขาย 1-2 อัน`): `board --check` refuses any ✂️ line that names a punch zoom (`ซูม`) or sticker, so a board copied from an ad-look recipe fails here.
   - A single 10 วิ ordered on rc-9 = one 10 s Omni shot, its พากย์ inside the 95–115-char window (`vofit`), not a 6+4 split.
     Every `กล้อง:` starts with `มือถือ`. `shots` swaps in the home-review style card by itself (`templates/style-card.md`).
   - พากย์ = a friend telling a friend what it does. Never "ใช้มาแล้ว … ดีจริง": she is no customer (`scripts/hookrule.py`).
   - ✂️ = subs + ONE short Thai headline (`กราฟิก: headline "…"` on its shot line, the graphic every Flow clip must have) + one or two pills. No punch
     zoom, no sticker: `autogfx.py` leaves both out by itself on an rc-9 board, `deliver` refuses them.

## Running an approved board
- Each shot is its own independent generation (Settings: Video, Ingredients, 9:16, 720p, the shot's seconds, x1). Shot 2 onward starts from the previous shot's last frame (router step 6; `clipjob.py pack` sends that frame and `reserve` enforces the order). Repeat one continuity block (presenter look, backdrop, lighting) verbatim in every shot prompt.
- Chips per shot type: `H` = product crops only. `P`/`R` = product crops plus the character. Re-attach before each submit, because the box clears its chips on submit.
- A 4 s 720p shot rendered in about 40-120 s. Overlap the work: submit shot N+1, then QC shot N and send it for review. Do not chain past a shot that carries a defect you found yourself.
- Pace the submits. Firing the next one the moment each render lands tripped `unusual activity` by the fifth shot (`references/flow-browser-env.md`), so leave a gap between submits rather than a back-to-back burst.
- **Plan the last shot as the expendable one.** It is last in the queue, so it is the shot most likely to hit a rate-limited `Failed` card. If it fails after the one retry, offer two choices. (1) Wait 30 min or more, relaunch Chrome and retry once (credit cost in the text). (2) Ship the shots you have (0 credits). Fix chose (2).
- In the post plan, mark every speechless `H` shot `"silent": true` (`references/presenter-post.md`). Otherwise the script tries to align an empty voiceover and crashes.
- An `H` shot that lands on skin (blush on a cheek, cream on a hand) renders a stranger's face part because it has no character chip. "Cheek and jaw only, eyes out of frame" was ignored and the eye and brow showed. When the shot must stay faceless, frame it on the product plus fingertip. When it needs skin, make it a `P`/`R` shot with the character chip, so the face at least matches the presenter.
- For a R/result shot the voiceover lists, write each on-screen touch or prop state into the prompt as its own numbered action (open the compact, touch the cheek, then the eyelid, then the lips). A single sentence that bundles them lets the model skip some of them.
- **Product-identity checklist (one line per board, under the shots):** the parts a viewer could count or
  measure: tiers/drawers/doors/wheels, colour, proportions against a person (height ≈ waist / chest / head).
  Take those numbers from ONE vision read of the ref BEFORE the board goes out — the 🔎 line is what Fix signs
  off and what `count:` tests, so a count guessed from the gateway's one-line description lands on an APPROVED
  board and can then be fixed only by a revision round (`templates/clip-prompt.md` → Physical counts).
  **Fold into that SAME call everything else the photo can settle** — the element locator (boxes as FRACTIONS of
  the frame), free-standing vs wall-mounted vs leaning, and the cleanliness verdict. Going back for a second read
  of the same photo to collect what the first did not ask is how the job's vision budget runs out before post
  starts, and the later reads then disagree with the ones already paid for — which is what turns a countable
  part into a number you must ask Fix about.
  Every shot prompt carries those counts as exact numbers, and every per-shot frame verdict answers each item;
  one miss = `--frame flag:<item>`. Rigid products drifted on both 🧑 jobs that had none (2026-11-10/11).
  **When the source photos disagree on a count** (a size-dependent button count that differs between colourways),
  lock no number: the prompt says the count follows each reference for that colourway and the board's 🔎 line
  states that it is not locked. A count the photos contradict is a conflicting spec — omit it until Fix picks —
  and a number locked anyway gets flagged by the very frame check meant to confirm it.
  **Ask him for it on the approval `clarify`, not as its own question:** the values the reads returned go on the approve
  buttons (`ยึดรูปอ้างอิง` = not locked), and silence = the lock-no-number rule above.
  Whichever value he picks is what goes in the prompt's identity lock and what `count:` tests; the 🔎 line still
  states which read it came from, so a wrong pick is his to correct on the board rather than a silent invention.
- **Lock the product's structure in every P/R prompt.** Flow fills a "shelf in a wardrobe" scene from its own prior and drifts the attached product (a single black unit came back as a wood wardrobe with two black tiers, one empty). Name the tier count and say "ONE single unit, no other shelving, no extra tiers, no wooden shelves in frame". The product must stay fully visible and un-occluded by clothes or the presenter in the frame check, or the shot is a defect and goes back for re-gen.

## Format sent to Fix (Telegram text, then STOP and wait)
```
🎬 Storyboard: <product> · <N> วิ · presenter <character>
🎨 สูตร: <recipe name> (rc-N)
แหล่งไอเดีย: รูป 2 (ก่อน-หลัง), รูป 7 (วิธีใช้ 4 ขั้น)

1. [P 4 วิ] <action> — พากย์: "..." — มือ: ซ้าย ถือ<…> / ขวา ว่าง→ชี้จุดเด่น · สินค้า มือซ้ายจนจบ — กราฟิก: pill "..." — กล้อง: มุมสูง → ดันเข้า
2. [H 4 วิ] <action> — (ไม่มีเสียงพูด) — มือ: ซ้าย <…> / ขวา <…> · สินค้า <…> — กราฟิก: zoom ... — กล้อง: สไลด์ข้าง
✂️ ตัดต่อ: ซูมกระแทกตอนเห็นผลลัพธ์ @5 · สติกเกอร์ฟีเจอร์ @6.5
3. ...

📊 สรุป: <N> ช็อต · รวม <T> วิ
- ช็อต 1: <s> วิ ≈ <c> เครดิต
- ช็อต 2: <s> วิ ≈ <c> เครดิต
- ...
💳 เครดิตรวม ≈ <sum> (ถ้าต้อง gen ช็อตเสี่ยงใหม่ 1 ครั้ง +<c>) · <`clipjob.py credits` → line, verbatim> · <พอ / ไม่พอต้องรอรอบรีเซ็ต>
🔁 กด gen ทั้งหมด <N> ครั้ง (≥5 ครั้ง = ต้องเว้นระยะ ใช้เวลานานขึ้น)
⚠️ ช็อตเสี่ยง: <n> (<why>) สำรอง: <alt>
📌 แบรนด์เดียวกันวันนี้: <สินค้าพี่น้องจาก clip-log> (คนละ SKU — ไม่ใช่ของซ้ำ)   ← เฉพาะเมื่อมี (router step 0 brand grep)
🔎 เช็คสินค้า: <ชั้น/ลิ้นชัก/ล้อ N> · <สี> · <สูงประมาณ เอว/อก/หัว>
😣 ปัญหาลูกค้า: <ปัญหาของคนซื้อที่สินค้านี้ตอบ — hook ช็อต 1 เปิดด้วยเรื่องนี้>   ← ทุกบอร์ดสินค้า (hooks.md → Pain-point opener; ไม่มี = board refuses)
🎨 เฉดสี (เทียบรูป shades.jpg): 01=<name> · 02=<name> · …   ← เฉพาะสินค้าเซตหลายเฉด (`shades.py board`)
```
**A multi-shade SET (เซต 7 สี / 7 เฉด / numbered 01-07)**: before the board, `shades.py scan <set photo> --n N` → paste its 🎨 line
above and send `shades.jpg` right after the board message (photo + the same line), so Fix checks colour against number on the
phone; a correction (`02 ไม่ใช่ wine เป็นน้ำตาลเข้ม`) → `shades.py set shades.json 02="deep chocolate brown"` before pack.
`board --check` refuses a set without both (`SHADES_OK=1` = a colour choice of one item, not a set — say so in delivery).
**กราฟิก: promise only what `autogfx` places** (`presenter-graphics.md` top): `pill "<EN ≤2 words>"`, `zoom <beat> (หน้า/สินค้า)`, `สติกเกอร์สินค้า` (cut-out; never write a TIME on this promise — `autogfx gfx` picks the window from where free
wall exists, not from the beat you had in mind, so a board that says "ท้ายช็อต" ships a mid-clip sticker and turns
into a delivery note; write `สติกเกอร์สินค้า (ถ้ามีที่วาง)` and let the tool place it), `headline "<คำ>"`, and `sticker sparkle/heart` — the vector sticker is the one element with NO flag: `autogfx.py gfx` places it itself, one per ~2.6 s window with the kind cycling sparkle → star → heart, so a Fix ask for 「อีโมจิ/น่ารัก ๆ/ sparkle」 goes on the board as a sticker promise and lands without a flag. Emoji themselves go in the Thai caption at `deliver`, never in the Flow prompt (the ON-SCREEN TEXT block bans emoji there, so Flow would draw them) and never in the Thai subs. Each may be left out when it does not fit the real frames; the board says "ถ้ามีที่วาง" once, not per item.
**Shot count, seconds per shot, per-shot credits and the total are MANDATORY lines (Fix 2026-11-09).** Credits: Veo 3.1 Lite = 10 per shot (`clipjob.py cost --shots N`); Omni 1.2 Flash 360p = 1 per second (`cost --model omni --seconds 8,6`; native 720p = `omni720`, 3 per second, only when Fix says 720p, sized to the speech, never above 10 s). Mark every figure `≈`. Before each submit read the Settings panel `Generating will use N credits`; if it differs from the board, tell Fix before generating.
Then ONE `clarify` = `approval_question` from `clipjob.py board <job> --check`, word for word (its 💳 line = what is left of today's credits, or how far over; the gate sends back a question without it): `["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈X เครดิต)", "ผ่าน + ฟิกกดเอง 📝 (Lite ≈Y เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈X เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Lite ≈Y เครดิต)"]` (Hermes shows 4 choices at most: he revises or cancels by typing behind ✏️ Other, the question says so). `new` sets driver + model from the tap. Unanswered = zero spend, no generation. The model is never a separate question and `model_advice: omni` blocks nothing: the drift risk of Lite is in the question text. A tap on an Omni button = its shot files take the board's ⚠️ use beat; a Lite button = the hold-and-show beat stays, also in 📝.
The board itself goes out FIRST as its own message (`S/send_status.py`, posts its first argument verbatim); the `clarify` carries only the buttons (router step 6) — a board stuffed into a question text is a wall of text on the phone. When the source images show two colourways, make the approval buttons carry the colour choice, so the same tap approves the board and resolves the colour. **The button cap is 4 and two asks can compete for it:** the quota length fork needs both split buttons because it decides the credits, so with three or more colourways there is no button left for colour — name the default colourway in the board body (what the ad's hero shows) with the route to change it (`บอกใน แก้ storyboard`) and keep the fork on the buttons. **A small or ad-card picture is no fork:** its `📎` line (`clipjob.py photo`) sits in the board body and his approval covers it. **Same shape for a quota length fork:** when the ordered length and what the account has left disagree (a 20 วิ board = 60 credits against a balance that cannot cover it), put BOTH splits in the buttons — `["ผ่าน 10+10 = 20 วิ (≈60 เครดิต)", "ผ่าน 8+8 = 16 วิ (≈48 เครดิต)", "แก้ storyboard", "ยกเลิก"]`, 4 buttons max — one tap then approves AND picks the split, while the board still states which option fits today's quota and that a regen may wait for the reset. **Size the fork's VO to the LONGER split and mark the shot lines `8–10 วิ`:** write each shot's พากย์ at ~30 syllables (≈7–7.5 s of speech) so the SAME approved script fills a 10 s shot at ≥70 % and still fits an 8 s one — a line sized only for 8 s underfills the 10 s tap, and Flow pads a short script by repeating the last phrase (`references/presenter-post.md` → Looped voiceover). If he taps the longer split and the line still runs short, ONE neutral length-fit clause may be added before `pack` (no new claims) and is noted in the job — that is a length-fit edit, not a script change.
**A change he typed (✏️ Other) IS the edit:** make it, re-send the board, ask again; `new` refuses a typed answer with no approval in it. **Only a bare `แก้`:** ONE open `clarify` with NO buttons — "พิมพ์มาเลยว่าแก้อะไร (บทพากย์ส่งบรรทัดมาได้เลย · โครง/ความยาว · ผู้บรรยาย · กราฟิก)" — never a menu first: ps2-hdd-175 11-24 asked a 4-button menu and then a free-text question on each of three rounds, two hops where one does. Revise, re-send the board as its own message, then ask approval again — one revision round, then a non-answer = zero spend. A revised board is a board: re-measure every line that changed against the length gate before it goes out, and stamp the re-send with `clipjob.py board <job> --hook-id <id>` again (EVERY board sent). **A voiceover/hook change is HIS text: ask Fix to send his line instead of drafting alternatives** (he writes his own script; offer drafts only if he asks for options), and check his line against the syllable budget for the chosen length before the board goes out again. **A DIRECTION is not a line:** when he writes `hook ประมาณว่า <แนว>` instead of a full sentence, draft exactly ONE line that keeps his key wording, check it against the syllable budget, and put it on the next board — his approval tap on that board is his sign-off on the wording; do not bounce a direction back asking him to write the sentence himself.
**A fork the board itself carries (colourway, quota split) replaces the text on the approve buttons and keeps 📝 / 🤖 on
each**, 4 buttons max. A timeout = ONE re-ask of the same question, then zero spend.

## Example: vacuum bag 20 s
1. [P 4s] presenter points at an overflowing pile of blankets, tired face - "ผ้าห่มเยอะจนตู้ปิดไม่ลงใช่ไหม?"
2. [H 4s] hands stuff a folded blanket into the clear bag
3. [H 4s] fingers run the zip slider closed (risky: zip detail)
4. [H 4s] hands press the bag, it visibly deflates, air out at the white valve - punch-in + pill `No Pump`
5. [R/P 4s] flat bags stacked neatly in the wardrobe, presenter smiles - before/after card

## Character pick (🧑)
- **Each `pick-character` run is a fresh roll** (`pick-character <job>`): run it once and keep that name for the board,
  `new --character` and the look line in `shots.json`; a second run leaves the board with a face the job no longer uses.
- **The look line in shots.json's `presenter` = the RECORDED look**, never re-described from the portrait:
  `pick-character` prints it as `look` (`characters/female.txt` for women, `male.txt` for men: `name | face, hair`).
  Write `The presenter is the attached character chip — <look>, wearing <outfit>`; `shots`/`pack`/`reserve` refuse
  a 🧑 prompt without the look word-for-word (aiiz-jacket 2026-12-12: "long dark straight hair" for พลอย's wavy
  shoulder-length hair drew a stranger, Fix: "ตัวละครไม่ตรง เป็นใครก็ไม่รู้"). `look` null = describe the
  portrait's face + hair in one line, append it to that file, use it (`CLIPJOB_LOOK_OK=1` only when Fix OKs
  another face).
- **«ตัวละครบ้านๆ» (that word, or the face's name) = `clipjob.py pick-character <job>` gives น้องชัย / น้องศรี** (Fix 2026-12-28)
  from `characters/folk.txt`, never in the normal roll and never offered. «รีวิวถ่ายเอง» / «รีวิวบ้านๆ» is the look (rc-9): refused for these faces. Plain clothes, a lived-in set.
- **A kids' product used with a child = mother + child** (`references/kids-mode.md`): the mother is this pick, the
  child is one `--kid` look line (no chip, no photo); name both on the board.
- **Pick once per job:** a second run returns another name. `new --character` and the portrait lookup take the
  name on the approved board.
- **Same-day repeat (any gender):** settle outfit + setting against that character's OTHER clip from today: grep
  `/opt/data/clips/logs/clip-log.jsonl` for `"character": "<pick>"` rows dated today, read that job's `shot*.txt`,
  and take a DIFFERENT outfit colour/type AND a DIFFERENT setting — the `repeat_of` rule in the male section below
  applies to every face (the same shirt in the same shop twice reads as one clip run twice).
- **`clipjob.py pick-character <job>` picks the face** (Fix 2026-12-05: every 12-04 job wrote its own python for it, and
  the flow-state note calls น้องบีม "MALE" while her portrait is a woman). It reads the FULL clip-log (never
  flow-state's `last_character_used`, never a filtered grep), drops `characters/male.txt` names (a male only when
  Fix names him), names without a portrait, every face used today and the newest clip's (only the newest when
  fewer than 5 remain), then rolls. Name the pick on the board; `new --character` refuses anything else unless
  `CLIPJOB_CHAR_OK=1` (Fix named the person). A NEW male character goes into `characters/male.txt` the day he is
  created. A roster name with no portrait on disk: export that tile (`flow-driver` `templates/character-prompt.md`
  → Export an EXISTING character) rather than creating a character — one fetch beats create → rename → export.
- **When Fix's order names the character's OUTFIT or work setting that is NOT the product (ชุดช่าง / ชุดทำงาน /
  ฉากไซต์งาน), create a new character whose PORTRAIT wears it** — Flow reproduces the chip's wardrobe, so a
  prompt-line outfit override loses to the chip; reuse a roster character only when he names the person, not the
  clothes. **When the named outfit IS the product** (a clothing clip: "ใส่สีน้ำตาล", wear the cardigan), create
  nothing: roll a roster face and put the override in the prompt as its own line — `she wears THIS <garment> as
  the product INSTEAD OF her usual <chip outfit>` — and require the frame verdict to name the garment she
  actually wears (wrong colour/style = `--frame flag:` -> regen, never a silent pass): that line is the only place
  a chip-wardrobe loss can show up. The create flow and its
  click/page pitfalls: `flow-driver` `templates/character-prompt.md`.
- **A male presenter = his chip + his look, like a woman (2026-12-12):** attach his Characters tile and open every
  shot `The presenter is a MAN, the attached character chip — <look>, wearing <outfit>`. The old prompt-only rule
  (keem-herm-loud 11-27: a refusal on both Omni versions cleared once the chip was dropped; clip-log notes still
  say "ไม่แนบ chip (บทเรียนงานคีม)") is RETIRED: airnub-screwdriver 12-12 ran ภูมิ prompt-only and Flow drew a
  stranger. A refusal now follows `flow-driver` `references/pitfalls.md` (swap the chip, then drop it and tell
  Fix in the delivery); a missing tile = prompt + look only, said on the board. **An order that names only the GENDER (ตัวละครผู้ชาย) counts as
  the ask, never a clarify: `clipjob.py pick-character <job>` picks the man, by rotation (the one whose last
  clip is oldest; never shipped = first) — not by look fit — and `new` accepts THAT man only (6 h, no
  `CLIPJOB_CHAR_OK`; 12-07: pick น้องคิม, shipped ภูมิ, so คิม never ran while three men ran twice).**
  `CLIPJOB_CHAR_OK=1` stays for a person Fix NAMED. **His recorded look is the pick's `look`** (`characters/male.txt`
  = `name | face, hair, build`): copy it word-for-word into every shot; the OUTFIT and setting are written per clip
  from the product (the same man shipped an olive work shirt on tools and a cream tee on a lifestyle clip), and an
  inherited style parenthetical (`(a farm-work look)`) is a setting cue to rewrite, not a constant. `look` null =
  no line on file yet: describe his portrait's face / hair / build in one line (`characters/<name>.jpg`), use it,
  and append it to `male.txt` as `name | look` — never switch men for it. **`repeat_of` = he already ran today**
  (4 men, 6 tool orders on 12-07: วิน shipped the same navy mechanic shirt in the same workshop twice): a DIFFERENT
  outfit colour/type and a DIFFERENT setting than those jobs' `shot*.txt`, named on the board.
- **Write the prompt's presenter line from that character's recorded look, never her NAME and never a generic
  "young Thai woman"** (`references/house-rules-history.md`). Looks: `characters/female.txt` / `male.txt` (the gate reads these;
  `flow-steps.md` step 2 prose = outfits/backdrops only). `pack`/`reserve` refuse a name in the prompt
  outside the quoted voiceover.

## Quota line
(Moved from house-rules → Credits for its size budget, 2026-11-27.)
- **When Chrome is up later anyway and the live read differs from the board's dated figure, send the live number
  as a status line BEFORE the submit** — a stale quota line is what makes the "ยังพอไหม" answer wrong, and the
  board's own number stays as the record of when it was read.
- **The last-read figure is `clipjob.py credits`** (one file; replaces the grep across jobs / clip-log / boards):
  quote its `line` verbatim — after a passed reset it says the new balance is unread. Every live read and every
  figure Fix gives → `clipjob.py credits --set N --src 'live read'|'Fix' [--reset YYYY-MM-DD]` the same turn.
