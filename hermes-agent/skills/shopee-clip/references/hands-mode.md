# ✋ hands: hands + product, try-it-and-explain, no face

Fix 2026-11-13: the faceless demo other affiliate channels run (only hands and the product on screen, the
product is tried while a voice explains). `clipjob.py new --mode hands`; clip-log `style` = `hands`.

**It is the 📦 pipeline with hands in frame.** Follow `product-mode.md` for the voiceover, the build
(`product_build.py`) and the graphics. Only the differences are listed here.

## Standing recipe: rc-8 จ่อ ถอย ดัน แล้วตัดฉับ (Fix 2026-12-23 «ชอบครับ บันทึกได้เลย»)
`pick-recipe` returns it for every ✋ job; another recipe only when Fix names one (`RECIPE_OK=1`). Model on
`work/corsair-cx750-hands` (board, shots.json) while it exists. 10 s = Omni 6+4 (`new --model omni`: without `--seconds` it takes the 6 and 4 of the board).
The board's headline is drawn word for word (`deliver` refuses other words, presenter-graphics.md).
- **Shot 1:** (0-1.5 s) the product fills the frame from frame 1, both hands on its sides → (1.5-4 s) snappy pull-back,
  high angle, the hands set it down in a richly dressed set → (4-6 s) snappy push-in to the selling point, one finger
  beside it.
- **Shot 2 (hand-sized product):** the cut is made in post, never written as `hard cut`. Same set, both hands already hold it, a small tilt.
  No turn to the back. Shot 2's first beat must match shot 1's last frame: if shot 1 ends with the product on the table, shot 2 cannot open on it lying there and say `both hands already hold` (`shots` refuses that mismatch). Keep the hold through the cut, or write a lift as its first action.
- **Product in a holding hand on every beat:** a row that says `right = points …` with `products = … in right hand` is a floating product. Put the product in the hand
  that holds it, and name the pointing hand on its own row.
- **rc-8 board checklist (what `board --check` refuses):** shot 1's camera is written exactly `กล้อง: ถอยเร็ว → ดันเร็ว`; the board carries a `😣 ปัญหาลูกค้า:` line, and the พากย์ (added in post, Flow itself stays silent) opens on it; a 3D ask line (`🧊❓…`) goes under a ✂️ line when the listing gives no torque/voltage figure.
- **Shot 2 (big product: ≥45 cm, or countertop- / microwave-sized, waist-high, standing on the floor):** nobody can tilt it, and shot 2 starts from shot 1's last
  frame. So its first `hands` row and first action hold only what that frame shows: a hand keeps shot 1's last words (`the left hand is still
  on …`), a hand that is not in the frame is `none`. Look at the frame `startframe` makes and rerun `shots` when it differs from the plan
  (hanze-uv35 ended with no hand, its row had two). Never `both hands already hold …` there. The camera does the move; one hand may slide / open / point in a later beat. `shots` checks it.
  Why (12-25): rolling-cart-4tier ended shot 1 with a hand on the rim, shot 2 said `both hands already hold the top handles`; Flow kept the
  hand on the rim and drew a new one on the handle, three hands for 2.8 of 4 s. Not yet proven on a render.
- **Every item named in a beat needs a place in that beat's ledger, including items inside or on the product.** A lid, a rack's contents, or bottles in a cabinet each need `in left` / `in right` / `both` / `on <surface>` in every beat where the action names them. A lid that a hand closes must be `in left` on that row, and a free hand cannot hold it (`handsrule` refuses `… has no place`, or `… but that hand is free`). Write the surface as `on the lower rack`, not a bare `inside`.
- **Board shot lines for ✋ are checked literally:** the headline line is `กราฟิก: headline "<ไทย>"` on its own line (the refusal names the rc-8 rule), and each shot line carries `มือ: ซ้าย <…> / ขวา <…> · สินค้า <อยู่ไหน>` before its พากย์.
  Write them into the first draft, not after a refusal:
  `1. [P 6 วิ] จ่อ: <set + product on the surface> · มือ: ซ้าย <…> / ขวา <…> · สินค้า <อยู่ไหน> — พากย์: "<line>" — กล้อง: ถอยเร็ว → ดันเร็ว`, then
  `2. [P 4 วิ] ฉากเดิม ตัดฉับ: มือ: … · สินค้า … — พากย์: "<line>" — กล้อง: ดันเร็ว` with `กราฟิก: headline "<ไทยสั้น>"` under it.
- **A `left =` / `right =` row speaks of that one hand.** `left = … with both hands already up` + a right row = three hands, and Flow drew three
  (hanze-uv35 12-25). Refused.
- **The set is dressed for the product** (RGB desk + tools for PC parts, a full counter for kitchen things), never a bare
  table; another set and props than the last ✋ clip.
- **Wide with hands is allowed in this pull-back only:** high angle, `both hands enter from the BOTTOM edge, only hands and
  forearms are visible`. `scan` still reads every tile for a person.
- **In code since 12-23:** `board` wants the headline's words (`headline "<ไทย>"` on a shot line), a dressed set and one unlike the
  last 3 ✋ boards; `shots` wants shot 2 to open as above; `deliver` wants the Thai headline in gfx.json.
- Post: `product_build` cuts hard by itself (`xfade` 0.04). One big Thai headline in the shot whose board line has it, from its first second (`autogfx gfx --headline`,
  then raise `size` in gfx.json as far as `--check` passes), pills one by one, stickers off the product.
- VO: phrase 1 over the pull-back, phrase 2 so that it runs across the cut; `gap_after` ≤ ~1 s (1.6 s read as a hole).
  A sub over ~30 chars gets a `\N` at a phrase break, else it leaves the 60-580 safe zone.
- Open: ambient sound. Flow spoke the pitch on the first run; the pitch left the ✋/📦 prompts the same day, not yet
  seen on a render.

## Shots (Flow)
- Framing: wrists down only. POV (the user's own eye line) or top-down over a table. One pair of hands,
  the same skin tone, sleeves and nails in every shot (write them into the continuity block).
- **The camera is too close for a body to fit** (one exception: the rc-8 pull-back above). Every beat with a hand is a close-up or top-down within
  arm's length: the frame holds the hand, the part of the product it touches and nothing wider. Write the
  camera into each beat ("extreme close-up, camera 30 cm from the tray", "top-down, only the table top in
  frame") and add "both hands enter from the BOTTOM edge of the frame, nothing enters from the left or right
  edge". Asking only for "no face" in a wide shot failed: the first ✋ job (aimi-rack, 2026-11-13) got a
  woman's face in profile at the left edge for under 1 s, both forearms and a shoulder.
- **A product too big for a close-up (floor rack, shelf, cabinet) is shown whole only in beats with NO
  person at all** (an empty establishing or result shot). Hands appear only in the close-up beats. Never
  write "the rack kept whole in frame" on a beat that also has hands.
- **No face, no head, no body, no mirror or screen reflection of a person**, in any frame. No action says `looks at the camera`, `smiles` or `speaks`: those words come from a 🧑 spec and Flow draws the whole woman
  (hanse-uv-10, bimosonic-10 2027-01-01: a face in nearly every second). Write what the hands do. `shots`, `pack` and `reserve` refuse such words (also `her face`, `the presenter`, a filled `presenter` field) since 01-01 (7). Never start a ✋ spec from a 🧑 job's shots.json. No character
  chip is attached (`--character` is not used).
- **A face in the file that comes back stops the shot** (Opus reads a frame per 0.5 s; a sliver of hair at the edge counts). 📝: `ready` answers `pass: false`, Fix has the
  seconds and ✅/🔁: end the turn, never approve it yourself. A new file from him without a tap = his 🔁, `ingest` takes it. 🤖: gate `person` fails.
- **She speaks: her own voice stays** (Fix 2027-01-01, bimosonic-10 + hanse-uv-10: «ทำไมไม่ใช้เสียงจากต้นฉบับ เสียงพูดเลยไม่ตรงปาก»). When Fix passes a ✋ shot with a face that talks,
  `ready` has stored her words and seconds (`talks` on the shot), and `product_build.py` and `deliver` refuse a voice-over on that job. Build it with `post_presenter.py`:
  1. Cut each `shotK_a1.mp4` with its sound (`-c:a aac`), her shot from its start until ≥0.2 s after her last word, even when that is longer than the board's seconds; the other shot gives the rest of the ordered length.
  2. `post/plan.json`: her shot `"script": "<what she says>"` (the Thai words with right spelling, not the ASR's), every other shot `"silent": true`, `"trim": 0, "tail_trim": false, "xfade": 0.04, "seam_whoosh": false`.
  3. No TTS anywhere in the clip, not in the silent seconds either: a second voice before hers is the same fault. The silent seconds carry the board's headline and pill words (`autogfx.py gfx --headline`, one per stretch).
  4. Transcribe the final: her line once, complete, at the same seconds as in the raw file.
  `VOICE_OVER_OK=1` only when Fix asked for a voice over her.
- Every prompt carries the 📦 audio line (**no speech, no voiceover, no music, natural ambient sound
  only**) and the no-on-screen-text block from `presenter-post.md`. The voice is added in post; Flow may still draw
  a woman who talks: She speaks, above.
- The reference photo is the Ingredient on every shot. Shots after the first chain from the previous
  shot's last frame, as in 🧑/📦, and their prompt repeats the continuity block: the SAME room, wall, floor
  and light, and the same load state of the product (what stands on which tier). A beat that needs another
  state (empty rack for a drainage demo) is written as an action inside the shot (the hand lifts the items
  off), never as a new scene. In aimi-rack shot 2 came back as another room with the rack empty.
  **A chained ✋ shot carries TWO chips: `clipjob.py startframe`'s last frame AND the product ref** — there is
  no character chip to drop, so the 🧑 rule ("start frame can be the ONLY chip") does not apply, and the
  pre-submit gate expects `chips == 2`. Verify both with one flow-driver `chip_read.py --out <file>` run, the file `reserve --chips` reads.
- **A hand that only points or touches is not a holder.** `products = <item> in right hand` while the right hand points is a floating product and `shots` refuses it: the product goes in the hand that holds it (`products = <item> in left hand`), the pointing hand is named on its own row.
- **Every ✋ prompt carries the Hands ledger** (`templates/clip-prompt.md`, `pack`/`reserve` refuse without it):
  `HANDS AND LIMBS` with "exactly TWO hands, one person's", one `Beat N hands:` row per action; a beat with no
  person = `left = none; right = none`, every product `on <surface>`.
- Props carry no label: "plain unbranded bottles, no text on any prop". Flow printed the product's brand
  name on a skincare tube.

## Storyboard = a demo, not an unboxing
- Beats show the product being USED: pick it up, switch it on, press/pour/wipe/attach, show the result.
  Shot 1 opens on the action already happening (the hook), the last beat lifts the product to camera (no
  point-down CTA since 2026-12-04).
- **One simple action per beat, slow, with the product kept whole in frame.** Flow redraws a rigid product
  when it is rotated, opened or partly covered. Prefer the hand touching or pointing beside the product
  over gripping across it; never cover the logo or the part the beat is about.
- **Avoid attach-and-flip between two similar-shaped devices (e.g. magnetic power bank + phone).** Flow
  reverses the mating face (leaving the magnetic ring facing outward) and morphs the two devices into
  each other when flipped. Keep the devices visually separated side-by-side or already mounted from
  frame 1, and avoid steep mid-shot tilts that cause Flow to drop surface patterns or rings.
- The size cue is shots.json `size` (enforced; the product against the hand: "fits in one palm", "taller than
  the hand"). Scale drift is the common fault of this style (zentor 12-11: the box grew ~20 % when lifted).
- A rigid product (rack, shelf, device) has the same redraw risk as 🧑 (2 of 2 jobs, 2026-11-10/11): say it in
  the storyboard message so Fix can still switch to 📦 or 🎬 at zero spend.

## 10 s hands post (VO, build, cover)
- **Gemini speaks ~10–13 ch/s on a ✋ post VO, faster than the board's vofit rate (~9.7).** Board lines that pass `vofit` can land at vo_end ~10 s on a 10 s clip. Size the post script to the window (vo_end 7.0–8.4) by its char count, not by the board line: ~66 Thai chars total in 2–3 phrases was the fit. Expect one fresh take; then re-time with `--from-take` (0 requests) by raising the first `gap_after` or trimming the last one.
- **The opener gate reads the board's hook back from the VO.** `product_build` refuses when the board's opening phrase (😣 line, or the first board line's พากย์) is absent from the first VO phrase. Keep the board's exact hook as phrase 1, even when it makes the script longer, and cut elsewhere.
- **A Gemini whole-script take can silently drop a phrase.** The run prints `phrases=N`: when N is below the plan's count, the take is unusable (a 5-phrase plan came back as 3, insert phrases missing). Check N before ASR; on a drop, switch that plan to `engine: edge` (Thai voice `th-TH-PremwadeeNeural`) and re-run, which keeps every phrase.
- **Gate chain that the 10 s post needs, in order:** `gen_vo_natural` needs `--with numpy --with faster-whisper` on every run; `autogfx.py gfx` needs `--with "opencv-python-headless<4.11"` (newer cv2 has no face cascade and exits 1 with that message); `cover_check.py` needs `--with rapidocr-onnxruntime`.
- **Insert with a mainboard:** `insert.json` needs `facts.slots` (count the memory slots on `ref1.jpg`, 2 or 4) and `facts.colour`, or `make` refuses. Its `steps` are 0-based phrase indices of the whole VO, and `make` writes `plan_3d.json` with `tail` set from the shipped length, so rerun `product_build` after adjusting `tail` only.
- **Re-time before re-take:** a VO that ends 0.1–0.5 s late is fixed by `--from-take` with a smaller `gap_after` on the phrases before the last. Use the ASR check (`asr_th.py`) on the re-timed file, since its timings shift.
0. **Verified 10 s run (6+4 s):** plan `vo_plan.json` with 3 phrases (gaps 0.55, 0.55, 0.30) gave vo_end 7.65 s, tail 2.35 → v_dur 10.03, flags 0. Copy `vo.mp3`/`subs.ass`/`subs.timeline.json` to `vo_src.mp3`/`subs_src.ass`/`subs_src.timeline.json` before the build. The headline belongs in shot 1 with its board line (at 7.8-9.8 it came when people had left: 7 of 13 ✋ clips, 12-28). Cover: `hero_pick.py shotK_raw.mp4 --times 1.5,2.5,3.5` gave a usable hero; `cover_check.py` needed no vision for a hero-only cover. `deliver` appends extra hashtags on its own, so keep the list short.
1. **Each VO phrase must start inside the shot that shows its words** (the build's `LEAD` gate allows about 1 s early). On a 6+4 clip, the phrase that belongs to shot 2 needs its start at or after ~5 s: size the `gap_after` of the phrase before it so it lands there, then re-time with `--from-take` (0 requests) before building. A phrase said over the previous shot gets refused.
   **VO = 3 short phrases, not 4.** On a 10 s ✋ clip (two Omni shots, 6+4 s) 4 phrases ran `vo_end` 12.1 s, over DUR−1.6; 3 phrases of ~27 chars with gaps 0.55 landed 7.8 s. Window: `DUR−3 … DUR−1.6` (7.0–8.4 s) and `vo_end ≤ footage − 1 s`. Re-time with `gen_vo_natural.py vo_plan.json --from-take take.wav` (0 requests) before any new take.
   Gen: `uv run --with edge-tts --with faster-whisper --with numpy python <gameplay-clips>/scripts/gen_vo_natural.py vo_plan.json --take-out take.wav`. Check words with `<gameplay-clips>/scripts/asr_th.py vo.mp3` (not under shopee-clip).
2. **Build with prebuilt keys:** copy the outputs to distinct names (`vo_src.mp3`, `subs_src.ass`, `subs_src.timeline.json`) and each approved shot to `shotK_raw.mp4`. Plan: `{"shots": [...], "vo_mp3": "vo_src.mp3", "vo_ass": "subs_src.ass", "tail": DUR − vo_end, "xfade": 0.04, "pills": []}`. `v_dur` on stdout must equal DUR.
3. **Headline:** `autogfx.py gfx out.mp4 --report report.json --out gfx.json --headline "<board words>@T0-T1"` (`report.json` comes from the build; it knows where each shot is, so `gfx` looks in the board's shot first, beside the product and in smaller letters too, and `deliver` refuses another shot). Then `graphics_layer.py out.mp4 gfx.json final.mp4 --report report.json --check`, then the same command without `--check`.
4. **Cover:** `hero_pick.py <approved shotK_a1.mp4> --times …` (the sharpened approved file; `todo` refuses a `_raw` hero), then `make_poster_cover.py cover_spec.json --out cover.jpg`. `cover_check.py` needs `--with rapidocr-onnxruntime`.
5. **Audio:** `ffmpeg -hide_banner -i final.mp4 -af volumedetect -vn -f null -` (without `-v error`: volumedetect prints at info level). max_volume must stay below −3 dB.
6. **Deliver notes:** when `gfx.json` draws the board headline, `--notes` must not say it is missing (deliver refuses). Name a gap only when it is real, e.g. no sticker because the only picture is an ad card. **Never pass `--style` on a ✋ job** (deliver refuses: `--style` is for 🎬 jobs only); the clip-log style is set by the mode.
7. **3D insert on a fan / desk-fan / floor-fan board:** the gate adds a 🧊 line (5–6 s, 2 พากย์ phrases). Ask Fix whether to include it before the board; the clip length grows by that many seconds. Each insert phrase must be ≤ ~22 Thai characters (`insert3d.md` → Order of work 2); write the 🧊 phrases short on the board, because a long approved phrase forces a re-approval.
   Sequence: `insert3d.py offer JOB --write`, write `insert.json` (`after_shot`, `steps`, `facts`: fan = `inch`, `blades`, `colour`), `insert3d.py make plan.json insert.json` (needs a `plan.json` with the shot list first), then build `plan_3d.json`.
   When the shots after the insert end before the voice, `make` lays the rest of the shot before it at the end of `plan_3d.json` (`shotK_b.mp4`): leave it there, without it the last frame stands still.
   **Order for ✋ with an insert:** the VO take and its timings (`vo_plan.json` → `gen_vo_natural.py`, ASR check) come BEFORE `make`, because `make` needs the phrase times; the `make` output is then built into `plan_3d.json`. Doing `make` before the VO wastes a render.
   A build that comes out much shorter than planned (tixx-stand-fan-16 12-26: 6.7 of 16 s, shots lost at the one-frame cut) is fixed in the script since 12-27, and a wrong
   length is a FLAG. No re-encoding of shots by hand.
8. **Mode switch on an existing job:** `clipjob.py remode <job> hands --fix "<his words>"`, in place (`run-mode-gates.md`). No `<job>-hands` slug.
9. **Photo gate order:** `photo --use <img>` refuses with "no picture on the job yet" until `intake_images.py <image> <workdir>` has written `img1.jpg` into the workdir. Run that first. A `photo --none` entry does not block a later `--use` once the picture is in.

## Ad-card ref on a ✋ job (common when the listing has only a banner photo)
- `idcheck`'s pixel verdict `no-match` is expected for an ad-card ref. Judge identity from the vision read of the sheet, not from the pixel score.
- **Letters on his picture read as another model number** (0/G, 6/G, 8/B; a turned ROG logo became "Z270", 12-31): the number on the board comes from the order
  title, the picture is used as it is, and nothing about "another model" goes on the board or to Fix (`command-gotchas.md` → His picture).
- **Motherboards count as PC parts for the 🧊 3D gate** (`insert3d` scene `mainboard`): the line adds 5–6 s, so a 10 วิ
  order becomes ~16 s on the board; the `board --check` output carries the approval total.
- `scan` sheets pick up upper-arm sleeves at the tile edges that the full-res frame shows as forearms only. Confirm at full res (1.5–4 s window) before flagging; when the vision gate blocks the third read of one picture, send the flag through `ready --frame flag:limbs:<times>` and let Fix's review decide.

## Pre-`new` gates for a ✋ order (run in this order; each refusal names the fix)
- **Board first, then `new`:** `shots` refuses with "still at intake" until `new` has run, and `new` runs only after Fix's board tap. Do the storyboard, `board --check` → stamp → send → one clarify, and wait.
- **A storyboard change after the tap restarts the approval.** Rewrite shots.json, `shots`, board.txt (`write_file` needs a full read first), `board --check`, stamp, send, and a fresh clarify. The earlier approval does not carry over to the new beats.
- **Copy `credits_line` from the `board --check` JSON verbatim** into board.txt (the 💳 / Flow-balance lines). A hand-written credits line drifts from the file the gate reads.
- **Listing with no dimensions (weight only, e.g. 500 กรัม):** `clipjob.py size <job> --unknown "listing gives only the weight, no dimensions"`; the `size` words in shots.json still say it against the hand.
- **Hands shots carry no `vo` key.** The voiceover is added in post; `shots` refuses a `vo` inside a ✋ shot. VO length on a ✋ board is NOT checked with `vofit` (it measures 🧑 speech and rates every ✋ line short or long). Size it by the `## 10 s hands post` window (vo_end 7.0–8.4 s, about 60–66 Thai chars in 3 phrases) and re-time with `--from-take`.
- **`set` must open with 3+ named things from the product's world** (e.g. a bowl of rice, chopsticks, a pot of broth, green onions), then the surface. A bare "clean … counter" opening is refused.
- **Avoid the word `label`** in any spec line; write `printed text` or `front side`. `shots` refuses the word as a style word.
- **Shot 2's first action says `already holds`** (the gate looks for `already … hold / held / in` and no lift or pick-up verb): `the right hand already holds the <product> between its fingertips …, then <the action>`.
  `keeps pinching` and `moves it over` are refused.
- **Use the verb `holds` for every grip in a ledger row and action.** `cradles`, `supports` and `rests on` are not read as holding, so the product is reported as floating in a hand that looks busy. Write `holds the <part> from underneath`, not `cradles`.
- **A regrip at a shot's start needs a grip shot 1 can show.** If shot 1 ends holding the sides, a shot 2 that must hold the bottom has to get that grip inside shot 1's last beat; otherwise Flow draws a new hand. Prefer keeping the grip shot 1 ends with.
- **Shot 1 must end in the state shot 2 opens on.** If shot 1 ends with the product set down, shot 2 cannot open with `both hands already hold`; keep both hands holding the product through shot 1's pull-back and push-in so shot 2 can open on it held. A shot 2 that opens with a lift from a bowl or table is refused as a pick-up from the table (the gate reads any lift as the product lying there), so if the product must be set down, write shot 2 as a lift from its first frame with the hand row showing the grip.
- **Multi-part product (a device plus a remote or accessory):** `handsrule` tracks each item name across beats. An item that leaves a hand in beat N must reappear in beat N+1's ledger row, and a beat where it is set down needs `products = <item> on the <surface>` with the article (`on TV stand` failed where `on the TV stand` passed). Put the item in the action text of every beat that names it, or the gate reports it as lost.
- **`shots` refuses until the size is known:** run `clipjob.py size <job> --unknown "<why>"` before writing shots.json, or `shots` answers "no real size on the job".
- **Hook category for food:** `perf.py pick-hook --category food` (ids `food-N` in hooks.md). Put the id on the board stamp and in the deliver row.

## ✋ order run sequence (commands in order; each step's output names the next)
1. `clipjob.py intake <job> --product … --link … --mode hands` → `intake_images.py <img> <workdir>` → `photo <job> --use <workdir>/img1.jpg`.
2. `photo --shape "<outline of ONE piece>"` (use one piece even when the picture shows several; words only, no digits: `photo` refuses numerals because Flow paints them, so write "สองปุ่ม" not "2 ปุ่ม"). Its JSON returns `th: ""`: write the 🔎 line yourself in Thai (`🔎 ทรงจากรูปจริง: …`) and copy its 📎 line verbatim.
3. `size <job> --unknown "<why>"` when the listing has no dimensions.
4. Write `shots.json` and `board.txt` in the job workdir (`board` takes no `--file`; it reads `board.txt` there).
5. `board <job> --check --mode hands --recipe rc-8` → paste its `credits_line` and `shape_line` verbatim into board.txt (the check warns `does not quote credits_line` / asks for `shape_line` until they are there; copy the 🔎 line from `shape_line`, never from memory) → re-run `--check` until `warning` is gone → `board <job> --hook-id <id> --mode hands --recipe rc-8` (stamp) → `send_status.py "$(cat board.txt)"` → `--check` again → one `clarify` with `approval_question` as printed.
   - **3D insert gate on GPU / fan / monitor / PC-part products:** `--check` refuses until a `🧊 แทรก 3D 5-6 วิ: …` line sits under the ✂️ line; copy the `board_line` from its `insert3d` block verbatim. That line adds 5–6 s on top of the ordered length (a 10 วิ order → ~16 s clip). Put the total on the board so Fix's approval covers it.
6. After the tap: `new <job> --mode hands … --shots N --model omni --ref <workdir>/ref1.jpg` (no `--recipe`: `new` rejects it, the recipe rides on the stamp). `--seconds` stays out: `new` reads the board. `--seconds 10` on a 6+4 board made both shots 10 s, 20 credits for a 10-credit board (hanse-uv-10 and bimosonic-10, 2027-01-01). Then `shots <job> --spec <workdir>/shots.json`, then `pack <job>` (📝) or `reserve` (🤖).
- ✋ board VO is sized by the post window, not by `vofit` (see the VO-length bullet in the shots list above).
- **A ✋ review Fix passes with a noted drift** (idcheck drift on a listing photo that is an ad card): record it with `ready <job> K --raw <file> --frame pass --identity drift:<what>` so the approval carries the caveat into deliver's `--identity` line. The drift note is for Fix's review, not a reason to regen on its own.
- **Shot 1 hand plan:** a row "both hands hold the product" with no side named invites a third hand from the bottom edge (shio-uncle-boss 12-28). Write each hand's side
  ("one hand on each side of the product") and "no other hand or arm in frame" in the 0–1.5 s beat.
- **`shots --spec` keeps a submitted or approved shot untouched** (`kept`): a changed beat for a shot already rendered needs the 🔁 first.

## Voice on a ✋ board
- The board's shot lines carry the real `— พากย์: "…"` text, not `(ไม่มีเสียงพูด)`. The Flow prompt stays silent and the voice is laid in post,
  so a board without พากย์ approves a clip with no voice; Fix then has to ask for one (an extra round trip).
- `board` refuses a ✋ board without one voice line unless his order says so («ไม่ต้องพากย์», «ไม่มีเสียง»; 12-30, 9 silent boards in four days). Write `(ไม่มีเสียงพูด)` on every shot only then. Otherwise write the VO lines on the board, and check the length
  with the window in `## 10 s hands post` before sending.

## Board send and stamp order (✋ and every mode)
- Stamp before the send: `board <job> --hook-id <id> --mode hands --recipe rc-8`. Then add `photo_line`, `shape_line` and `credits_line` to board.txt verbatim (`board --check` warns until they are there).
- Send the whole board as one message: `python3 send_status.py "$(cat board.txt)"` works for multi-line text, despite the one-line docstring; `--help` is refused as a line for Fix.
- Each ✋ board VO line must carry a true selling point from the listing; never pad with filler to reach a length.

## Frame check, per shot (in addition to `frame-check.md`)
**🤖: `clipjob.py scan <job> K --raw <file>` first; `ready` refuses a ✋ shot without it** (📝: Fix's reply is
his review — no scan, see `prompt-pack.md`). It writes
`shotK_scan1.jpg …` (one frame every 0.5 s, 10 tiles per sheet, tile n of sheet m = second
`((m−1)·10 + n − 1)/2`).

**Order the reads: identity FIRST.** Run the side-by-side below (`hstack` ref vs a CLEAN frame of the shot,
never one with a hand over the part) before the sheet pass: one call, and a structural mismatch with the
reference kills the shot whatever the
sheets show, so Fix gets that finding the moment it surfaces — never behind a dozen later reads. Structural
reads that disagree between frames of ONE clip (hook count 2 vs 3, split vs full-width shelves) are
themselves the drift signal: settle them on that hstack, not on more sheet reads.

Read EVERY sheet, one `vision_analyze` per sheet, with the question the command
prints, and look at the tile edges: three sampled frames missed a face that was on screen for under a second.

**Budget: one ✋ 🤖 shot legitimately costs 3 vision calls** — `idcheck`'s sheet plus one read per `scan` sheet are mandatory gates, on top of intake / photo gate / post frame sheet / cover. That is by design, not an overrun: when clipjob warns `vision N/budget`, `note` it and keep reading the sheets. Never skip a gate to stay under the number.
Any one of these is `--frame flag:<what>`:
- an arm shown above the forearm, a shoulder, hair or clothing of a body;
- text or a brand name drawn on a prop;
- the room or the product's load state differs from the previous shot;
- a face, head, hair, shoulder, torso or a second person leaks in, even for one tile (a bare foot or knee
  at the floor edge is a NOTE, not a flag: report it with its time);
- wrong finger count, fused or extra fingers, a hand passing through the product;
- product scale against the hand differs from the reference or from the previous shot;
- product shape, colour, logo or parts differ from the reference photo;
- the planned action did not happen (the hand only hovers), or the product is switched to another state
  with no action (state teleport).

**A vision gate blocks a third read of the same picture.** After two reads of one picture or crop since Fix's last message, `vision_analyze` refuses. Do not keep zooming: send Fix one line with the exact fact in doubt and let his ✅/🔁 decide, by setting the flag (`ready … --frame flag:<what>:<times>`). The flag reaches review rather than deadlocking the job.

**Every sheet hit is a screening, not a verdict.** Scan tiles come out ~240 px wide, and at that size an
anatomy read invents fused/short fingers and mis-reads labels that are not in the source. For each flagged
window pull one full-res frame (`ffmpeg -ss <t> -i shotK_raw.mp4 -frames:v 1 -q:v 2 f.jpg`, then `crop` +
`scale` the region) and re-read just that crop; only what survives goes into `--frame flag:…`, and name
the times you verified in the note. Printed text survives the crop far more often than anatomy does — a
brand read at full res is a real flag even when the sheet named the wrong brand.

**Judge product identity side by side, never from a description of the reference.** `hstack` the
reference photo and a frame of the shot scaled to the same height, and ask for the structural diff:
tier count, split top vs full-width shelf, pull-out drawer vs hanging basket, what hangs at the very
bottom, height:width ratio. **Pick the frame so NO hand covers the part being compared** — a finger resting
on a grip makes the read report swapped controls, missing buttons and a changed finish on a product that is
right, and the shot's last frame is usually the one where a hand is touching it: take the hstack from a
CLEAN hold beat instead. If two identity reads disagree, re-take the hstack on that clean frame with one
targeted question (list each panel's controls top-to-bottom) before writing `drift:` — a diff that only one
read sees and a clean frame does not confirm is not a drift. A standalone read of a cropped `ref1.jpg` can
contradict the original listing photo (`img1.jpg` …): when they disagree the listing photo is the product —
re-read it before calling
Drift.

**The `idcheck` sheet and scan tiles are ~240 px, so every identity or structure verdict from them is a
screening, not a verdict — and "size in frame is framing, not identity" is the standing false positive.**
Both rules, and the full-res confirmation that settles them (ref crop paired with a full-res frame, one zoom
read, `--identity drift` only for what survives — a part the tile claims present must be confirmed there too),
live in `frame-check.md` → The identity sheet; apply them here unchanged.

**Before calling drift the model's fault, check the prompt's product paragraph against the reference.**
If `shot<K>.txt` describes parts the photo has no trace of, Flow only obeyed what it was told and a regen
with the same paragraph returns the same product: correct the paragraph first, tell Fix which of the two
was wrong, then re-submit.

## Graphics
- `layout_probe.py` does not fit (no face, no studio wall): vision-read 2–3 frames per shot, as in 📦 —
  but take placement geometry the way `product-mode.md` → Graphics says (grid-frames, never sheet estimates).
- The `avoid` box covers the product's WHOLE motion path in that shot, plus the hands: a union of
  per-window measurements, time-sliced where the framing changes (a close-up puts a support pole through
  the centre of the frame; a late camera rise lifts the rim into the top band) — not one frame's box.
- Fewer elements than 📦: the frame is already busy. One headline per shot, pills on the selling points.
  Where no measured window keeps the text off product and hands, that shot ships without a headline —
  "text never covers the product" outranks the headline count.

## Status — first real ✋ run (`aimi-rack-20261113`, 2 shots, 30 credits, delivered)
- **Actions that held a rigid rack's shape:** pushing a floor rack into a corner, setting a bottle onto a
  tier, an index finger pressing a caster lock (close-up), pouring water onto the top tray, hands on the
  top rim gliding it, the final point-down. Tier count, colour and scale stayed exact against the
  reference. The redraw warning still goes in the storyboard message.
- **The weak beat is the static one.** A frame where the hands only rest reads as filler: keep every beat
  an ACTION and let the previous action's result carry the in-between frames.
- A product that stands on the floor takes a body anchor as its size cue ("top tray at mid-thigh"), not
  "fits in the palm".
- The VO/build/graphics chain of 📦 worked with flags 0.
- **Faults the 3-frame check passed** (the run's own notes said "no face in any sampled frame"; a later
  0.4 s sampling of the raw shots showed otherwise): a woman's face in profile at the left edge of shot 1
  (~3.6–4.4 s), arms to the shoulder from both sides, shot 2 in another room with the rack empty, the brand
  name printed on a skincare tube. The scan gate, the close-framing rule and the continuity rule above
  answer these and are not yet proven on a real order.
