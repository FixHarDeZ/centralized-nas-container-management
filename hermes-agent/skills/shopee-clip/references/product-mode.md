# 📦 graphic ล้วน: Flow product b-roll with no person, plus gameplay-style VO and graphics

> ✋ hands mode reuses this file for the voiceover, build and graphics; its own shot rules are in `hands-mode.md`.

Fix 2026-11-10: the voice copies the gameplay recipe ("ลอกแนวเสียงจากคลิปแนว gameplay ได้เลย อันนั้นเทสมาแล้ว").

🧊 CPU, power supply, power bank, M.2 SSD, monitor, USB charger, graphics card, hard drive (external or bare), 2.5" SATA SSD, USB stick, memory card, electric drill / screwdriver / wrench, floor / desk / wall fan, portable fan, desktop mainboard, desktop PC set, hair dryer / blower / vacuum / carpet washer, smartwatch, hand-held game console, notebook: the clip also gets a 5-6 s 3D look inside → `insert3d.md` (plan its two phrases with the board).

## Shots (Flow)
- 📦: no person and no hands: the product on a lit stage, macro or texture, the product in use by itself (pouring,
  opening, lighting up). A lifestyle set is fine when its light is the show too (a sunbeam, a glow).
- **The show (Fix 10-31 «จัดเต็ม อลังการ … ที่สุด», 12-19 «ขอแบบอลังกว่าเดิม»): every 📦 clip, no extra word needed in the order.**
  `board` and `shots` refuse a plain one (`scripts/showcase.py`); `SHOWCASE_OK=1` only when his order asks for a calm look.
  baseus / remax 12-19 were a light-grey floor + one slow turntable on an อลังการที่สุด order.
  - `set` (copy, fill the <…>): `a glossy round plinth on a mirror-like dark floor, a vivid gradient backdrop from <colour A>
    to <colour B> that contrasts with the product's <colour>, a two-tone rim light (<warm> left, <cool> right), thin light
    streaks and fine sparkles behind the plinth, a soft reflection under the product`. Dark product = bright backdrop,
    pale product = deep backdrop: the outline must read at once.
  - 8 s beats: `(0-2 วิ) wide view, a light sweep crosses the dark stage and reveals the product, the camera pushes in` →
    `(2-4 วิ) the camera orbits about 45 degrees around the product, streaks race past behind it` → `(4-6 วิ) macro close-up
    on <the selling point>, the light glides over it` → `(6-8 วิ) the camera pulls back to a low-angle hero view, rim lights
    at their brightest, sparkles burst behind it`. Checked: 3 of push-in / orbit / macro / hero over the clip.
  - The CAMERA travels, the product stands still: a full turntable turn shows a back the ref never showed.
  - The board line says the same in Thai (stage + light + camera), so he approves the show he gets.
  - The floor mirrors the product's own print (`hoco.` reads `poco` at the bottom of the frame). `ready`'s text gate knows
    it since 12-20 (same centre and width under the real print) and stays quiet. A warning that still comes for a
    mirrored print is no defect: never cut, freeze or regen for it.
  - No person word in a 📦 spec (her, hand, smile, ถือ, ยิ้ม): `shots` refuses it — inside a prohibition too
    (`any people … stay out of the video` still refuses), so name only what may appear (`any phones`). `size`
    carries no body part either: `palm-sized` alone or against the plinth (`in one hand` refuses;
    `about as big as a phone but thicker` passes).
  - **Tools need a `shape` line from the ref, not from memory.** `shots` refuses a tool without it. Get it from ONE
    vision read of the ref asking for the outline part by part, front end to rear end, with each part's form, colour,
    join and relative length, and whether the grip sits in line or at an angle. Write that as `front to rear: …`.
    Name no tool kind in the read; it is only the outline.
  - **The moving-part gate** reads `finger loop`, `ring holder`, `kickstand`, `lanyard` and `ห่วง` as a part that moves; the refusal
    names the word and the line it stands in. On a tool, `finger grip` and a plain `ring` pass; `trim ring` / `ribbed ring`
    pass on any product. A fixed part it still names: call it `rear handle` or `band`. A real moving part (trigger, hinge) needs one positive pose line: `hinged at <where>, resting in the ref's
    pose`, with no negation next to it.
  - Paste `board --check`'s `credits_line` verbatim under the board's 💳 line; `--check` warns when it is not quoted. Also paste its `photo_line` (the 📎 line) as its own line in the board body. Re-run `board --check` after editing: the warning is only cleared by a re-check, not by the edit.
  - Shot line form that passes `board --check` for a single 📦 shot: `1. [R 10 วิ] <stage/light/camera beats> — พากย์: "..." — กราฟิก: pill "<≤2 words>", สติกเกอร์สินค้า (ถ้ามีที่วาง)`. Use the seconds of the ordered length; `--seconds` on `new` takes the same number.
- Every prompt carries **"no speech, no voiceover, no music — natural ambient sound only"**. The VO is added in
  post, and Flow speech would fight it. Add the no-on-screen-text block from `presenter-post.md`.
- A 📦 prompt has NO `Audio (Thai voiceover):` line, so `ctarule.py` has nothing to check there (since 2026-12-04
  it reads only that block); the VO script itself carries no link line (`product_build` refuses one in its subs).
- Use the reference photo as the Ingredient on every shot, the same as 🧑. The product must not drift
  between shots. Check it in each shot's frame verdict.
- **`shape` / `product` lines describe the picture, not the product's name.** `shots` cross-checks them against the
  reference photo and refuses a contradiction (a hose the picture shows as grey ribbed was written as black). Read the
  part's colour and form off `ref1.jpg` first; a screen product also needs `screen` ("lit: …" or "off: <why>"), and
  `size` needs the job's real size (`clipjob.py size` first) or `shots` refuses it.
- Shots are ~8 s on Veo 3.1 Lite (default, 10 credits, no seconds control) or 3–10 s on Omni 1.2 when Fix picks it (`--model omni --seconds`; 360p, 1 credit/s, so no spare seconds beyond the VO need). Plan ~1–2 s more footage than the VO needs (`fit()` holds the last frame when the
  footage is short, and flags a hold >2 s).

## Voiceover = the gameplay recipe
- **The script comes from the approved board, not from the shots — write the plan and generate the take WHILE
  the shots are still rendering or waiting on Fix's ✅** (it costs Gemini quota, never Flow credits, and needs
  no mp4 in the workdir). Do the ASR phrase-by-phrase check in the same window, so when the last shot lands the
  only work left is `assemble-check` → build. Waiting idle on the review reply and then starting a 10-min VO
  chain is the avoidable half of a long tail.
- Run `gen_vo_natural.py` with `--with faster-whisper --with numpy --with edge-tts` in the `uv run` (without
  faster-whisper it dies at `align_bounds` after the Gemini call has already spent the take). Pass
  `--take-out <name>.wav` so the take survives for `from_take`.
- Write the plan for `gameplay-clips/scripts/gen_vo_natural.py` exactly as `gameplay-clips/references/natural-vo.md`
  says: engine `gemini`, voice `Leda`, style "cheerful, casual, like telling a friend", spoken Thai with
  particles, numbers as words in `say`, uneven gaps, and edge `rate/pitch` on every phrase for the fallback.
- **Keep each `sub` line ≤ ~35 Thai chars** (Itim 48 in the 620 px sub width: 36 chars render on one row, 43
  wrapped to a 3rd). A third row grows the block upward out of the sub band over the product — split the words
  across the two lines differently; the `say` can stay as long as the pacing needs.
- `vo_end` must land in `DUR−3 … DUR−1.6`. Fit it from stdout as the gameplay skill does (`--from-take`
  costs 0 requests).
- **Never `vofit` a 📦/✋ board line.** That window is Flow's in-shot speech rate, and `vo_board_check` runs only
  for 🧑 — at 10 s it calls the post script "short" (wants 95–115 chars) while the vo_end budget below wants
  60–65; padding to its verdict overshoots `vo_end` and buys a new take. Size the line from this section only.
- **8 s single shot (the common 📦 order): the window is 5.0–6.4 s, so the whole script is ~2 phrases ≈ 50–55 Thai chars**
  (Gemini ran 13–17 ch/s on these takes, lead 0.10, gap 0.30). Measured: a ~70-char, 2-phrase script landed at vo_end
  7.6 s (over the window, a re-take); a ~55-char one at 5.8 s (passed). A 4-phrase, ~80-char script landed at 10.2 s.
  Count the chars before the first take, and read `vo_end` off stdout before building.
- **Size the script to that window BEFORE the first take.** On a 10 s clip the window is 1.4 s wide, and
  Gemini's real rate runs under the char-rate estimate (the first phrase often lands ~7–9 ch/s), so a 5–6
  phrase script overshoots by seconds and `--from-take` cannot buy it back (tempo ≤1.07 +
  `max_inner_pause` save under 1 s). Keep a 10 s script to ~4 phrases ≈ 60–65 Thai chars — 74 chars in 4 phrases measured vo_end 8.38 s, the
  ceiling of the 8.4 window, so there is no headroom above 65; or 3 phrases of ~25 with gaps 0.55, 0.55, 0.30 (tixx-stand-fan-16 12-26: 7.77 s; 4 phrases of ~30 ran 12.1 s). When `vo_end`
  overshoots by more than ~1.5 s, cut phrases and take a NEW take — re-timing cannot fix it.
- **VO must fit the footage, both ways (tixx-carpet-17000 12-26).** Too long: the last frame freezes (flagged from 2 s). Too short: `fit()` cuts
  the footage to the voice; a shot shown for under half its seconds is a FLAG that names the board phrase nobody says. Its first take ran 12.0 s on 10 s of footage; cut to two phrases, `vo_end` was 5.6 s and the
  clip 7.3 s: shot 2 showed 1.3 of its 4 s and the dual tank, the board's selling point, was gone. Target `vo_end` = footage − 1 to − 2 s; to
  shorten, drop words, not the phrase that carries a shot.
- **Undershoot is fixed by re-timing, not a new take:** a 10 s script that lands `vo_end` under DUR−3 (4 phrases,
  lead 0.10, gaps 0.35/0.30/0.30 gave 6.8 s) is re-timed with `--from-take <take>` at lead 0.20 and gaps
  0.55/0.50/0.50 (7.5 s, 0 requests), then `tail = DUR − vo_end` in the build plan. Check `vo_end` against DUR−3…DUR−1.6 again after each re-time.
- **`engine: "edge"` can fail at the service** (`connection closed … close code 1006`, no audio): run it once more, then `engine: "gemini"` with `voice`, `model`, `style` (leave the edge `rate` / `pitch` in the plan).
- **VO facts come only from the listing / ad-card text.** A benefit the listing does not state (reliability,
  "ไม่ดับ", noise, temperature claims) is an unverified claim: rewrite it to a spec the listing shows (grade,
  wattage, warranty wording on the listing) before the board is sent, never after approval.
- ASR the take with `gameplay-clips/scripts/asr_th.py` and compare it phrase by phrase with the script before
  building — **then compare the TIMING as well as the words**: each `subs.ass` Dialogue window must overlap the
  ASR span of its own phrase. ps2-hdd-175 (2026-11-24) cut phrase 1 at 1.38 s (spoken to 3.55 s) because the
  boundary estimate counted Whisper's digits ("175") against the `say` line's Thai number words; `vo_split`
  now counts both as spoken (`thainum.py`) and that take re-cuts at 3.50 / 4.97 / 9.39 by itself. A window
  that still misses its span (stdout `ch/s` twice the median is the quick tell): re-cut from word-level
  timestamps (`word_timestamps=True`; segment ends hide the cut), edit BOTH `subs.ass` and
  `subs.timeline.json` (`product_build` reads `vo_end` from the timeline) and pass them as prebuilt files —
  `--from-take` re-derives the same split.
- **Hand THAT take to the build:** `plan.json` with `"vo": "vo_plan.json"` re-rolls a FRESH Gemini take, so
  the ASR'd take is discarded and an unverified one ships. Two ways out, both keeping the verified audio:
  add `"from_take": "<the saved take.wav>"` (the build re-times THAT take from the plan — 0 requests, no
  file juggling), or copy the verified files to distinct names and point the plan at the prebuilt keys
  (`vo_mp3`/`vo_ass` + the `.timeline.json` beside the ass — never at the workdir's own paths: that branch
  copies source→workdir and raises `SameFileError`).
- No link line (Fix 2026-12-04): the VO ends on a selling point or a short closer. No price, as always.

## Build
```
uv run --with edge-tts --with faster-whisper --with numpy --with pillow \
  python /opt/data/skills/shopee-clip/scripts/product_build.py plan.json --workdir <workdir>
```
`plan.json`: `{"shots": [<assemble-check files>], "vo": "vo_plan.json", "pills": [...], "xfade": 0.25}`. rc-8 (hard cut): `"xfade": 0.04` or leave the key out, 0.25 is refused.
- **Before the build, each shot's length must equal its board seconds** (`ffprobe -show_entries format=duration` per shot). A shot longer than its board slot pushes every later phrase past its shot, and the build refuses it (`LEAD`). Trim the shot to the board seconds with an FB-safe re-encode (`ffmpeg -i s.mp4 -t <sec> -c:a aac -b:a 192k -c:v libx264 -crf 18 -pix_fmt yuv420p -profile:v high -level 4.0 -movflags +faststart out.mp4`), then point the plan at the trimmed copy. **Cut with the sound, never `-an`:** without it the build cannot hear that someone speaks in the shot (bimosonic-10, hanse-uv-10 01-01); it mutes the sound by itself where a voice-over goes on top.
  Omni renders the length the job asks for (46 of Fix's files from 12-24 on came back at 6 or 4 s): a 10 s file on a 6+4 board means the job was opened wrong (01-01: `new --seconds 10`), not that Flow ignores it.
  Copy each approved file into the build dir under the name the plan lists (`shot1_raw_720.mp4` …), or `product_build` answers `missing shot files`.
- **`gen_vo_natural` phrase keys:** `say`, `sub`, `gap_after`, `rate`, `pitch`, `mood` only. A `lead` key fails the gate. Speed and inner pauses are top-level `tempo` and `max_inner_pause`, applied with `--from-take`.
- **Worked plan for a 10 s ✋ clip (6+4 s shots, one take reused):** `{"shots": ["shot1_raw_720.mp4", "shot2_raw_720.mp4"], "vo": "vo_plan.json", "from_take": "take.wav", "tail": 2.1, "pills": [], "xfade": 0.04}` with `tail` = 10 − vo_end (vo_end 7.9 → tail 2.1). The default tail (1.6) ships 9.5 s for a 10 s order. Use the shot files from `assemble-check` (the `_720` versions), and rebuild if `v_dur` is short.
- **Never for a 🧑 clip.** She speaks inside Flow, a voice laid over it no longer fits her lips (adda-butterbear 12-28, Fix: «เสียงกับปากเลยไม่ตรง»). 🧑 = `post_presenter.py`
  (`presenter-single-scene-post.md`): it keeps her voice and times subs and pills on it. `bed_speech_ok: true` with a voice cut out of the Flow file is no way round:
  that revision lost «ไซส์ 4-7» from the subs and the third pill. `product_build.py` refuses a 🧑 job itself, and a ✋ job whose shot shows a woman who talks (`hands-mode.md` → She speaks); `deliver` a 🧑 report without `scenes` (`VOICE_OVER_OK=1` only when Fix asked for a voice over her).
- **What the build refuses** (12-29). Before the voice: a board pill that is not in `pills` as written (`PILL_OK=1` only when Fix dropped it). Once the times are known: a board opening
  that no phrase says (`OPENER_OK=1` only when he changed the opening), a phrase that starts more than 1 s before the shot that shows it (`LEAD_OK=1` only when the picture already shows it).
  `board.txt` and `ref1.jpg` are found one folder up as well: a plan in `post/` is read like one in the workdir.
- **The voice of a shot starts in that shot** (`shot_spans` in report.json): «เสียบใส่กล้องแล้วแน่นพอดี» at 3.7 s and «ส้อมจิ้มขึ้นมาดู» at 3.5 s ran over shot 1, the camera slot and the fork came at 6-7 s (12-28).
- **10 s hands clip, the numbers that passed:** `vo_end` must land in 7.0–8.4 s (DUR−3 … DUR−1.6). Two phrases of ~35–50 Thai
  chars each in the first take (lead 0.10, `gap_after` 0.55 then 0.30) landed at 9.0 s; re-time the SAME take with `--from-take`
  at `tempo` 1.07, `max_inner_pause` 0.18 and gap 0.40–0.65 (0 requests) to bring it inside the window. Too short (<7.0 s):
  raise only the first gap. A pill longer than two whitespace tokens is a FLAG at build: write it hyphen-joined (`25-IN-1`).
  `tail` = 10 − `vo_end`, as below; a `tail` over 3 s is the same undershoot problem.
- **Post order that passed on a 10 s hands clip:** (1) ASR the take with `uv run --with faster-whisper --with numpy python
  /opt/data/skills/gameplay-clips/scripts/asr_th.py vo.mp3` (the shopee-clip copy does not exist); (2) copy the verified
  files to distinct names (`vo_src.mp3`, `subs_src.ass`, `subs_src.timeline.json`, and each approved shot to `shotK_raw.mp4`)
  and build with `vo_mp3`/`vo_ass` keys; (3) `tail` = DUR − vo_end, build reports `v_dur`; (4) `autogfx.py gfx out.mp4
  --report report.json --out gfx.json --headline "<board words>@T0-T1"` (headline window inside a voice gap); (5)
  `graphics_layer.py out.mp4 gfx.json final.mp4 --report report.json` after `--check`; (6) loudness with
  `ffmpeg -hide_banner -i final.mp4 -af volumedetect -vn -f null -` (no `-v error`: it hides the stats line; max must be below −3 dB).
  No product sticker when the only ref is an ad card.
- **`tail` sets the shipped length: the clip ends at `vo_end + tail` (capped by the stitched footage), so set it
  to `<ordered seconds> − vo_end`, never a default.** A default 1.6 s under-shoots any order whose VO ends early
  (7.8 + 1.6 = 9.4 s shipped against a 10 วิ order): read `v_dur` off the build stdout and rebuild with a bigger
  `tail` — a rebuild costs ~1 min and 0 credits — while keeping the empty music tail after the VO at ≤3 s (the
  `vo_end ≥ DUR−3` window is the same constraint seen from the VO side).
- A VO already built in the workdir goes in prebuilt (`"vo_mp3"`/`"vo_ass"` + the `.timeline.json` beside
  the ass), but never point them at the workdir's own files: the prebuilt branch copies source→workdir and
  raises `SameFileError` on the same path. Copy to distinct names first (`vo_src.mp3`, `subs_src.ass`,
  `subs_src.timeline.json`) and point the plan at those.
- The bed is Flow's ambient audio at 0.75, ducked under the VO with the gameplay sidechain. Speech in it (whisper
  small, VAD) mutes the bed with a note (shinchan-tissue 12-11: Lite spoke Chinese under a `no speech` prompt and it
  shipped); plan `"bed_speech_ok": true` keeps it. Subs use the
  Itim house style from the VO timeline (known text, no ASR timing). Pills are drawn at y=210. A sub over the
  product moves off it (`subclear`, like 🧑; no person in frame, so it may climb above the band) when the plan has
  `"product"` or `ref1.jpg` sits beside it: `NOTE: sub … moved off the product` (nextool-w20-pro 2026-12-08: subs
  across the wrench and the hands). `NO_SUB_CLEAR=1` = the fixed band. `NOTE: sub … is on the product at 0.2, 1.5 s: a close-up of 55% of the
  frame` = the rc-8 opening: the product is larger than the whole sub area, nothing to move; tell Fix only when it hides the selling point.
- An edge fallback applies the warm EQ automatically and adds a `notes` line. Tell Fix that voice A was used.
- **Ring at a press** (Fix 2026-12-24): a shot where a finger presses something and a light, a screen or water comes on gets a ring that opens
  from the finger, by itself; length and sound stay. The `ring at …` note names the moment: look at `ring.jpg` once. Wrong moment or point:
  `"ring": {"shot": 1, "t": <last second before it comes on>, "at": [x, y]}` in plan.json (720x1280 frame), `"ring": false` = none. One a clip;
  a clip with the 3D insert has that ring instead. `built without it` = send the clip as it is.
- `report.json` has `flags`, and `deliver` refuses while any flag stands.
- The VO pause gate scales with length (`vo_gates.gap_need`: one gap >0.25 s per 5 s of VO, so 2 on a 10 s
  clip, 4 on 20 s). `VO GATE WARN: N gaps > 0.25s, need M …` is therefore real: widen a `gap_after` to ≥0.30
  via `--from-take` (0 requests) before asking Fix. Never re-cut a verified VO just to silence it. Set the gaps in the
  FIRST take (≥0.5 s between phrases on a 10 s clip): `--from-take` can only re-time gaps, so a gap written too short
  costs a new take, and changing the phrase count or wording always needs a new take.
- The boundary flag `VO GATE WARN: boundary … likely INSIDE a word` is NOT Fix's call — clear it yourself with
  evidence (gameplay's product-footage.md says the same for 🎬): print a 10 ms RMS envelope of the raw take
  around the cut — digital silence straddling it = a real pause, keep the take — ASR the VO phrase-by-phrase,
  then `deliver --ack "VO GATE WARN=IU evidence: <what you measured>"`, never worded as Fix's call. The ack key is a substring of the flag (prompt-pack →
  Deliver acks), so a short prefix works even though the flag text itself contains `=`.
- **`autogfx.py gfx` works on a 📦 clip with no person** (checked on airnub-shaver: it places the graphics and logs `no face found`). `cv2 has no attribute 'CascadeClassifier'` = a run
  without the pin: `uv run -q --with numpy --with pillow --with "opencv-python-headless<4.11" --with rapidocr-onnxruntime python S/autogfx.py gfx …`.
  Never write `gfx.json` by hand for it. The subs sit at y ~274–432 there: a headline goes near y 480, inside the safe box (y 192–832).
- `graphics_layer.py out.mp4 gfx.json final.mp4 --report <workdir>/report.json --check` runs the layout
  check only and exits without writing the output — render with the same command minus `--check`.
- **`deliver` refuses an empty graphics plan on any Flow-mode clip** (`graphics plan is empty — graphics are
  mandatory`), and `gfx_elements` counts only `headlines` / `stickers` / `callouts` / `badges` / `endcard` /
  `image_stickers` — the `cover` (watermark) element does NOT count. So "that shot ships without a headline"
  still leaves ≥1 element owed across the clip: when no measured window in ANY shot is clear, put a `sticker`
  in a spot you measured clear yourself rather than shipping an empty plan into `deliver`.
- **No free spot anywhere is not a question for Fix** (Fix 2026-12-15: overlap is fine, do not ask). `autogfx.py gfx`
  forces one sticker over the frame when nothing else landed (`FORCED sticker` in its notes: top rows first, may
  cover the product, never a face) — keep it, run `--check`, render, deliver. Never offer regen / cancel for this.
- **`--check` gives plain `stickers` no safety net**: `layout_check` builds its item list from headlines,
  callouts, badges and image_stickers only, so a sticker is never tested against `avoid`, the sub band or the
  pill band — verify its rect by hand from the same measurements before rendering. To decide whether a
  `cover` element is needed at all, crop the four corners of two frames into one sheet and ask whether any
  watermark is burned in.
- **`layout_probe.py` does not fit here.** It looks for a face and a pastel studio wall. For b-roll, use
  `headlines` / `stickers` / `badges` / `endcard`. Keep the subtitle band (y 700–835) and the pill band
  (y 186–262) clear, as the layout check enforces.
- **The check validates only against the `avoid` boxes you supply — measure them, never estimate them:**
  - Read geometry from FULL-res frames with a drawn grid (100 px lines + coordinate labels + the candidate
    text rect drawn onto the frame). A 50 % contact sheet lies about geometry: its boxes come back in mixed
    coordinate spaces, Thai overlay text misreads, and a spot it calls "clear wall" can be the product
    running straight through the text area.
  - When the product has a detectable hue, skip the grid+vision round and use the pixel probe in
    `frame-check.md` → Locating a crop: a strict mask with a per-row count floor returns the product's top
    per frame in one PIL pass, and that number is exactly what the `avoid` top needs (a grid read's y came
    back wrong even with coordinate labels). **Print the per-row profile before trusting `rows[0]`:** a warm
    mask over a warm-lit set also matches the wall and the shadows, so the first hit is background — the
    product top is the first row of the SUSTAINED block, and the clear text band is the run of zero-count
    rows above it (that run is where a headline actually fits).
  - Pre-measure a headline BEFORE writing gfx.json: `ImageFont.truetype(Itim, size).getlength(text) + 12`
    must fit the safe box (x80–592 = 512 px) — a full product name at size 58 overflows and `--check` fails
    on the first run; drop the size (40–46) or split into two lines first.
  - Sample every intended text window at start/mid/end. Framing changes WITHIN a shot (wide → close-up →
    pull back; a late camera move lifts the product rim into a top band that was clear seconds earlier), so
    time-slice each `avoid` rect to the segment its measurement covers — one rect spanning the whole shot
    either blocks all placement or silently stops protecting anything.
  - Pick windows where the measured product top sits below the text rect (and the rect leaves the pill band
    while a pill shows), then let `--check` confirm the arithmetic.
  - **A product that fills the frame leaves ONE legal text band, so a headline and a pill cannot share that beat.**
    A close-up measuring its top at ~235–275 px leaves only y192–262 clear (the pill band — and only while no pill
    shows; the sub band 700–835 is blocked while subs show, the safe box ends at y832). Stagger the windows instead:
    headline in a window where no pill is showing, the pill after it — and keep the pill's window where the measured
    product top is >262, or the pill visibly sits on the product. Planning both over the same shot only gets settled
    by `--check` failing, which costs a rebuild rather than a re-plan.
  - After render, re-verify each headline on a grid frame plus a ~3× full-res crop of its y-band checked
    glyph-by-glyph against the plan string (`frame-check.md`); when a sheet read and a crop read disagree,
    the targeted full-res crop wins.
  - The same rule covers text printed ON the product: a coarse sheet read that quotes a capacity number or
    a serial has inferred it, not read it — settle it with a ~3× crop of the label before treating it as a
    no-capacity violation, since text the eye cannot read must not become a claim, and text printed on the
    product is excluded by the style card anyway.
- The board's "punch-in at the money moment" has NO implementation in this chain (graphics_layer has no
  zoom effect): substitute a sticker (arrow/sparkle, `anim: pop`) aimed at the money moment and name the
  substitution in the delivery.
- When the product fills the frame and no window satisfies "product top sits below the text rect", pick the
  headline band by drawing two candidate rects on a full-res frame for ONE vision read (e.g. top over
  decorative parts vs bottom over functional parts) and take the verdict's choice; then set the `avoid` top
  from graphics_layer's own rect math — `y + size×1.3 + 12` — because `--check` measures the headline
  with that padding and fails on the few px an eyeballed rect misses.
- **Cover hero must be a raw shot frame from `hero_pick.py`, never an ffmpeg grab:** `deliver` refuses a frame of the
  finished clip, and a plain `ffmpeg -ss … -frames:v 1` frame is of unknown origin to it. Run
  `hero_pick.py <the approved shotK_a1.mp4 that assemble-check lists> --times <t1,t2,t3> --out hero.jpg` (needs `numpy` and `pillow`) and point the cover spec's `hero` at it.
- Proven end-to-end through deliver on the first real hands run (build → 2 headlines placed by the method
  above → cover) and on a pure 📦 clip with no hands (VO → build → sticker + headline → poster cover →
  deliver).
