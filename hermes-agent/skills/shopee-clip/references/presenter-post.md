# Presenter post-production: `scripts/post_presenter.py` (our own EN pills + Thai subs)

Goal: Flow renders with NO on-screen text, then we burn our own EN pills and Thai libass subs.
Thai subs are timed from Flow's own voiceover. This removes the garbled Flow Thai text for good.
Demo (Giffarine raw scenes, which still carry Flow's own text because it was a timing test):
`/opt/data/cache/scratch/presenter-post-test/out.mp4`, sent to Fix on 2026-11-05 (msg 6263).
**Fix approved it on 2026-11-05 ("รีวิวแล้วเอาตามนี้เลย"). It is now the default presenter path.**

## Run
```
uv run --with faster-whisper --with numpy --with pillow --with pythainlp \
    python <skill>/scripts/post_presenter.py plan.json [--workdir DIR] [--sheet]
```
🧊 CPU / power supply / power bank / M.2 SSD / monitor / USB charger / graphics card / hard drive (external or bare) / 2.5" SATA SSD / USB stick / memory card / electric drill, screwdriver, wrench / floor, desk or wall fan / portable fan / desktop mainboard / desktop PC set / hair dryer, blower, vacuum, carpet washer / smartwatch / hand-held game console / notebook: run it once, then `insert3d.py make`, then again on `plan_3d.json` (`insert3d.md`).
The plan schema is in the docstring: scenes[{video, prompt|script, pills}], xfade, seam_whoosh,
model, trim. The script text comes from the prompt's `Audio (Thai voiceover): "..."` line.
Outputs: `subs.ass`, `pills.txt`, `out.mp4` (mastered, FB-safe High/yuv420p, faststart),
`report.json`.

- **A run that dies printing NOTHING (no traceback, only a leaked-semaphore warning) is an OOM kill**, not an
  empty failure: the container is cgroup-fenced at 4 GB. Cause on 2026-11-12: `auto` loaded whisper medium
  while small was still cached (~3.6 GB). Fixed in the script since (one model in RAM, measured peak 1.95 GB
  for small → medium), so `"model": "auto"` is safe again. If it still gets killed, run with
  `CT2_CPU_THREADS=2 OMP_NUM_THREADS=2` and `"model": "small"`. Heavy scripts take one shared lock
  (`heavylock.py`): exit 75 `BUSY: …` = another one is running, rerun later. Peak RAM per run is in
  `/opt/data/clips/logs/heavy-log.jsonl`.

- **Silent H / B-roll shots:** set `"silent": true` on the scene and leave out `script`/`prompt`. It gets no ASR and no subs, only pills, and still joins the xfade and the timeline. Without the flag, an empty script crashes the align step.
- **No link CTA (Fix 2026-12-04):** post no longer adds a `Link below!` pill (`NO_AUTO_CTA` is gone with it) and exits on a planned pill that points at the link (`Link below!`, `LINK IN BIO`, …). A scene whose audio says a link line gets a `FLAG: … says a link line` — cut it (0 credits: end the scene's plan before it) or re-gen; `CTA_OK=1` only when Fix asked for one.
- **Split pill duty by what is already on screen.** When Fix approves a shot that keeps Flow's own burned-in banners, that scene's plan gets `pills: []` — his approval makes Flow's banners its EN pills (the build then asks for the board's pills: `PILL_OK=1` is right here) — and a Flow banner that reads `LINK BELOW!` is a link CTA: 🔁 or crop it out (Fix 2026-12-04). Our pills go only to the scenes Flow rendered clean; verify the split on the frame sheet, since one of our pills landing on a banner scene puts two captions in the same band.
- **graphics_layer image_stickers:** the avoid-check box is `w_est+42` wide. Keep `x - (w_est+42)/2` past the face box's right edge, or the run exits with `covers avoid-zone 'face'` and leaves the OLD `final.mp4` in place. Check that the sha changed.
  - **Set `w_est` to the cutout's REAL width, `round(src_aspect × h)` — the figure `cutout_png` actually renders — never leave the default `h*0.8`.** The gate box and the rendered sticker are computed from different numbers, so for any product wider than 0.8× its height the box you check is narrower than the sticker you draw: `--check` passes and the sticker still lands on her. Take the aspect from the reference file before writing the plan.

## Run gate (read before any send)
- One scene only: the whole chain in order is `presenter-single-scene-post.md`.
- **ASR flags are settled in code since 2026-12-14 (`scripts/voiceflags.py`).** `notes` in report.json = known noise (misheard word,
  interpolated time, a digit heard as its reading, a stray syllable under 0.3 s): no probe, no clarify, no `--ack`. A phrase
  Flow never said: its sub is already removed. A flag that is still there = a spoken price / link, a script that is mostly
  different, or a sub over a face: ask him once. The probe recipes below are for such a flag, or for a sub that looks wrong.
- **Where a sub breaks = `scripts/linebreak.py`** (before มี / ให้ / จน / กับ, after นี้ / เลย; never inside a word, a name of the listing title, or before หนา /
  พกพา / นี้). A break that still reads wrong: a name goes in the plan's `keep_words`; a rule is fixed there with a test. Numbers show as digits:
  หมื่นสี่ → 14,000, เฮป้าสิบสาม → HEPA 13, พันห้า → 1,500 only when the title has 1500.
- **Diff `subs.ass` against the plan's script FIRST (free, one grep) — the burned line is DERIVED, not copied.**
  Phrase text runs through `glue_numbers` → `thainum.display_numbers`, which rewrites Thai number words into
  digits, so a reading glued inside a longer word (the `ห้า` of `ห้าม` with the `มล` unit lookahead behind it)
  burns a digit where a word belongs while `report.json` still shows `flags: []` and the run prints no FLAG.
  `subs.ass` is what ships, so a mismatch is a render defect: fix the number rule in `thainum.py` (a reading
  converts only when its span is whole tokens — pythainlp spans, plus a regression test; a wrong word on screen is
  a general defect, not a one-job patch, so it does NOT go in a workdir copy), re-run `post_presenter`, rebuild the
  tail chain. Never patch `out.mp4` — the subs are burned into it — and never settle the question from a frame-sheet
  read: vision invents Thai at sub size.
- A run prints `FLAG:` lines and writes `report.json`. Read both before sending. `FLAG: ... not in script` means Flow's voiceover spoke words the script does not contain: the burned subs still follow the script, so the audio can be wrong while the subs look right. Report it to Fix with the frame time, and let him choose between delivering as-is and regenerating that scene — UNLESS the flagged fragments are the script's OWN words out of order (signature: CER far above the ~0.2 norm, `match=0/N`, and a mid-script phrase timestamped at the scene's start): that is Flow speaking the script REORDERED to fit the visual beat order, not ad-libbing. Confirm with an unprompted probe of the raw scene; when every script phrase appears exactly once, reorder `plan.json`'s script to the spoken order and re-run — 0 credits, and the alignment then passes so the subs follow the real audio. Only words genuinely absent from the script go to Fix as deliver-as-is/regenerate.
- **`report.json` already carries a second, UNPROMPTED ASR pass over each scene — read it before paying for any probe.** Every scene has `phrases_matched_unprompted`, and every phrase row has `free` (`matched` = heard with no script hint). A `timing interpolated` flag on a row whose `free` reads `matched`, or under a scene whose unprompted count equals `phrases_total`, is already settled: Flow spoke that phrase, the sub is fine, and running the matrix buys nothing. What that pass cannot see is an EXTRA token the script never contains — only that earns the probe below.
- **Probe a `not in script` flag across configs before calling it genuine:** cut the span out (`ffmpeg -ss <t0-0.3> -t <len+0.6> -i scene.mp4 -ac 1 -ar 16000 -f f32le -` → `np.frombuffer(raw, np.float32)`) and hand **that array** — never a decoded file path: see *uv-env pitfall for the probe* below, a path dies with `TypeError: … metadata_errors` and reads as a broken model — to `transcribe()` small AND medium, `language="th"` AND `"en"`, unprompted AND with an `initial_prompt`/`hotwords` naming the script's word. Configs that DISAGREE = an ASR ghost over Flow's music bed, so the fragment is the script's own word and not a defect; every config landing on the SAME non-script token — even with hotwords forcing the script's word — means Flow really vocalised it, and that is the flag that goes to Fix.
- **A NUMBER in the script is the classic false positive.** The pair `script phrase '<num>' timing interpolated` + `Flow said '<Thai numeral>' … not in script` at the same timestamp is ONE phenomenon: one config writes the digit, another hears its Thai reading (เก้า / สามสิบ). Digit-vs-reading disagreement across configs = the script's own number spoken, and the script-following sub is correct — not an ad-lib.
- **That pair can arrive as ONE half** — as `timing interpolated` with no paired `not in script` row (ASR glued the digit to its neighbours, word ratio 0, the phrase never aligned) or as `script phrase '<x>' only N% heard` at the scene's start. A Latin spec token in a Thai script is the same phenomenon as a digit: `สองจุดห้า เค` heard as `5 K`, `ร้อยสี่สิบสี่ เฮิรตซ์` as `144 Hz` — Thai reading vs Latin spelling across configs, not a garble. Probe FIRST and ask Fix only after the probe: an `only N% heard` flag on a slurred or fast syllable usually resolves to the phrase fully spoken (a word-level transcript covering its whole window), and a clarify sent before that probe costs a turn and leaves him ruling on a flag that was never real. Probe the span with the config matrix above: unprompted configs landing on the digits/Latin while the prompted ones land on the script's Thai = disagreement = ghost; every config hearing the script's own token at the script's position = sub correct — but `deliver` still refuses it, because `INFO_FLAGS` forgives only `auto-added`, so a proven false positive needs Fix's ack too: ONE clarify carrying the probe verdict and `ส่งแบบนี้` as the recommended button, then ONE `--ack "<flag>=<his call>"` PER undecided flag — `--ack` appends and `parse_acks` splits each string on its first `=`, so two flags joined with `|` inside a single `--ack` leave the second one undecided and `deliver` refuses again.
- **`auto-ok` in the report notes = a Latin word Whisper spelled in Thai** (aot3 12-02: `บน Switch` heard as `ส์บนสวิต`): matched phrases on both sides + ASR speech over the window, so post drops that `timing interpolated` flag and its `not in script` flag itself (`auto_ok`). Mention it in the delivery recap; no clarify, no `--ack`.
- **A script phrase Flow NEVER spoke either leaves a sub sitting over music or arrives as an already-dropped sub — prove the absence before offering the choice.** Signature: `timing interpolated` on a NON-numeric phrase with no paired `not in script`, `match` one short of the phrase count, and a gap between that sub's window and its neighbours' (the number rule above does not apply — there is no digit to disagree about). The continuous music bed defeats silencedetect, so prove it two ways: an RMS profile of the scene in 0.5 s buckets (voice runs roughly 3× the bed level, so a flat band at bed level across the sub's window means no voice there) and an unprompted span probe (`ffmpeg -ss <start> -t <len> -i scene -ac 1 -ar 16000` → wav → array → `transcribe(vad_filter=False, word_timestamps=True)`) that returns no words inside the window. The run may arrive as `FLAG: script phrase … SKIPPED - no audio left for it` with the sub already DROPPED instead of sitting over music — same signature, same choice set. Prove the absence first with an unprompted word-level probe (`ffmpeg -f f32le -` → array → `transcribe(vad_filter=False, word_timestamps=True)`); if that probe HEARS the phrase, it is the gap-sizing defect in `presenter-graphics.md` → Lessons (merge the spaces around it in the plan and re-run) — a plan fix, not a Fix decision.
- **A one-word phrase that space-merging CANNOT save takes a patched copy of the script, still not a Fix decision.** An English title split by the whitespace phrase-split (`Stranger | Than | Heaven`) leaves a middle word whose fallback slot is under `0.06 s × chars`, so the run prints `SKIPPED … no audio left` and drops it from the sub — while the UNPROMPTED pass heard it at that spot (`free: matched` in `report.json`). Merging spaces would render the title run together, so the plan fix is unavailable: copy `scripts/post_presenter.py` into the workdir, pin `HERE` to the real scripts dir (bullet below), and in the `for p, f in zip(phr, free)` loop add the reverse of the existing branch — `elif p["status"] == "SKIPPED" and f["status"] in ("matched", "partial") and f.get("t0") is not None: p.update(status=f["status"], t0=f["t0"], t1=f["t1"], ratio=f.get("ratio", p.get("ratio", 0)))` — i.e. adopt the unprompted timing whenever the prompted pass could not slot a phrase the unprompted one heard. Re-run the copy with the same plan, expect `match=N/N` and no `SKIPPED` flag, then rebuild the tail chain (`gfx` → `graphics_layer` → `sub_linecheck`) because `out.mp4`'s sha changed. Never edit the skill's script for one job. Only when the probe finds no words does the ONE clarify go out: cut the phrase from `plan.json`'s script (0 credits, recommended), keep the unspoken sub, or re-gen the scene (cost in the text). Make the cut by swapping that scene's `prompt` for a `script` field holding the trimmed line — the approved `shot<K>.txt` stays untouched as the record of what Fix signed, while the burned sub follows the audio. The cut is a plan edit, so rebuild the whole chain after it — `post_presenter` → `graphics_layer` → `verify-clip`/`sub_linecheck` — the `final.mp4` on disk is stale the moment the plan changes.
- **Not every FLAG is a defect.** `clipjob.py deliver` matches flags against `INFO_FLAGS` (anything containing `auto-added`, e.g. an old report's auto pill) and ships without an `--ack`. Only real defects — words not in script, a skipped phrase, `pause_err` max well past ~1.5 s — need Fix's call passed as `--ack "<flag>=<his call>"`. Never stall a finished clip waiting for him to ratify an auto-added element.
- **Bundle every undecided flag into the SAME `clarify` as a decision the run already blocks on** (a geometry call, a
  colourway) — one round-trip instead of two; a flag whose text matches `auto-added` is informational and is never
  asked. Prove an ASR flag from the word-level pass before asking: heard words that
  are the script's own token read aloud (`SPF50+` → `SP F 50 Plus`) are a transcription artifact, not extra
  speech — say so in the question.
- **One probe-confirmed defect prints as MULTIPLE FLAG lines** (the dropped phrase at its timestamp plus its stray fragment a few ms later), and `deliver` refuses once per undecided line: when the refusal names the fragment of a defect Fix already ruled on, add another `--ack` quoting the SAME decision — do not re-ask him about a second flag that is the same defect.
- A `phrases_matched` count below total, or an `onset_err` over ~1 s, means the subs may lag the audio. Check it before delivery, not after. **When the excess sits on a scene whose FIRST phrase fell back to `timing interpolated`, judge the real gap instead of the number:** one word-level probe of the opening seconds (`ffmpeg -ss 0 -t <first sub end + 0.5>` → f32le → `transcribe(vad_filter=False, word_timestamps=True)`) gives the first spoken word's timestamp, and the first event in `subs.ass` gives the sub's start — that difference is what a viewer hears. Under ~0.2 s is inaudible; do not rebuild the whole chain over an `onset_err` that resolves to it.
- The run can yield to background in the terminal. Poll it to exit before reading its output; never send `final.mp4` while the run is still writing.
- **Fix picks `แก้ใน post` for a sub flag → the subs are BURNED inside post_presenter's encode, so the edit is a re-run, never a patch of `out.mp4`.** There is no resume/skip mode: copy `scripts/post_presenter.py` into the workdir and pin its `HERE = os.path.dirname(os.path.abspath(__file__))` line to the real scripts directory (a copy left pointing at itself resolves `import thainum` and the `GP`/fonts/master.sh paths against the workdir and dies before any work), patch the `events` list immediately before the `# ---- resolve event overlaps` loop — e.g. split a merged two-line event into per-line events using the phrase timings already in `report.json`, so each line shows with its own speech — then re-run the copy with the same plan and re-run the tail chain `autogfx gfx` → `graphics_layer --check` → render, because `out.mp4`'s sha changed. Keep the patched copy in the workdir as a one-off; never edit the skill's script for one job.

## Measured accuracy (2 scenes, 17 phrases)
- **ASR whisper `small` with the script as `initial_prompt`:** CER 0.015 / 0.038. Without the
  prompt it is 0.28 / 0.14, so prompting is what makes it work.
- **Phrases matched:** 17/17. No inserted words flagged.
- **Boundary error vs `silencedetect` pauses:** −0.16…+0.27 s, mostly ≤0.13 s. Subs appear and
  disappear on the right words.
- **Head-freeze trim:** 0.167 s detected on scene 1, 0 on scene 2. a_dur == v_dur (19.583).
- **Master:** I −14.6 LUFS, max −4.3 dB.
- **sub_linecheck:** 1 "FAIL" on event 8 (a 2-line closing sub, 2026-11 run). It is a false fail:
  the two lines' marks touch (1 px gaps), so the band counter merges them. A crop-zoom vision check
  confirmed 2 clean lines. **Verdict: timing is good enough to adopt** once Fix OKs the look.

## Prompt block for Flow (paste into every presenter scene, replaces any caption instructions)
```
ON-SCREEN TEXT: NONE. No captions, no subtitles, no titles, no labels, no logos, no watermark,
no stickers, no emoji, no cartoon graphics, no hand icons, no pointing-hand graphics, no arrows, no floating text of any language anywhere in the frame for the whole clip.
ห้ามมีตัวอักษรใดๆ บนจอตลอดทั้งคลิป (ไม่มีซับ ไม่มีป้าย ไม่มีโลโก้) — ข้อความทั้งหมดจะใส่ทีหลังเอง
Audio (Thai voiceover): "<exact Thai lines>"  — พูดตามนี้ทุกคำ ไม่เพิ่ม ไม่ตัด ห้ามพูดประโยคใดซ้ำสอง พูดจบแล้วเงียบจนจบคลิป เหลือแค่เสียงดนตรี
```
*(Why the block names each graphic type: Flow still drew a cartoon pointing-hand overlay when only "no stickers, no emoji" was written. Writer notes stay OUT of the block — `shotbuild.py` pastes it into the Flow prompt verbatim, and Veo reads every word as scene description; 2026-12-10.)*
Keep each spoken line short with natural breaks between ideas (each break becomes a subtitle event), but the WHOLE script must still fill the scene — see the repetition rule below.

**Products with their own display (smartwatch, phone, appliance panel, dash cam):** the block's absolute "no text anywhere" blanks the device's screen, and a dead screen means the product is never seen working — the defect the storyboard gate exists to prevent. Carve the device's own UI out inside the same block: `(the <device>'s OWN screen may show its normal interface of time and metric numbers — that is the product itself, not on-screen text; no OTHER text anywhere)`. Then judge only OVERLAY text as a frame-check defect, never the device's own readout.

## Looped voiceover: a short script makes Flow repeat the last phrase (2026-11-06)
Flow stretches the voiceover to fill the scene's full duration. When the script runs out early it does **not** go quiet — it says the last phrase again, or stutters one word to pad. Measured on the KENZZO kids-wardrobe clip, both scenes, unprompted ASR of the raw renders:
- scene 1 (script ≈4.3 s of speech in a 10 s scene): `ห้องรกแค่ไหน` 0–2 s, `ดูก่อนกับหลังใช้ตัวนี้` 2–5 s, then **the same phrase again 5–7 s**.
- scene 2: `ลิ้นชักมีกุญแจ` **`ล็อกได้ ล็อกได้`** — one word doubled to pad.
Two causes, both preventable:
1. **Fill the duration.** Thai presenter pace is ~3.5–4.5 syllables/s, so a 10 s scene needs roughly 30–38 syllables (usually 3 phrases; 8 s ≈ 24–30, 6 s ≈ 18–23), i.e. speech covering **≥70 % of the scene**. Count the script's syllables by hand — one consonant cluster = one syllable — divide by 4, compare with the scene length BEFORE submitting; if it falls short, add a จุดเด่น line rather than letting the model improvise. **Never count them by tallying Thai vowel symbols:** a syllable with no explicit สระ contributes nothing to such a count while a single syllable that spells its vowel with two symbols contributes two, so the total lands several low on a line that already fills the shot — and acting on that number means padding a correct script, which is what then overshoots the scene. **Counting the other way is just as wrong:** each written vowel sign, macron or roman letter treated as its own syllable lands HIGH (`มาร์-เวล` = 2, not 4; an English title ≈ its spoken syllables), and acting on that number means cutting a correct script — dropping a selling point to fit a budget that was never real. A genuinely short line belongs in a shorter generation (Omni offers 4/6/8 s), not in a padded 10 s scene.
2. **Write the anti-repeat clause verbatim** — the `Audio (Thai voiceover)` line above. A bare `Audio (Thai voiceover): "..."` with no clause is what shipped the looped clip.

### Detection gate — run it on every raw scene BEFORE stitching
**Never clear a scene on `post_presenter.py`'s prompted CER.** The script is fed to whisper as `initial_prompt`, which snaps the transcript onto the script and HID a whole repeated phrase: scene 1 reported `CER=0.0`, `match=2/2`, no FLAG, while repeating `ดูก่อนกับหลังใช้ตัวนี้` for 2 s. Instead transcribe each raw scene **unprompted with `vad_filter=False`** and read the segment list: any script phrase appearing twice, or speech continuing past the last script phrase, is a repetition defect → re-gen that scene (Fix's call, it costs credits) or report it with the frame check.
Latent signal in the existing report, worth reading every run: `pause_errors` far from zero with no FLAG means silencedetect found speech where the script-aligned ASR had none. Scene 1's `max=4.844 s` was exactly that — treat `pause_err` max above ~1.5 s as "suspected repeat, run the unprompted probe".
`silencedetect` alone cannot find it: Flow lays a continuous music bed, so `-38dB:d=0.25` returns NO silence rows at all on these renders and the speech span is invisible.
### Zero-credit repair when a looped clip already exists (Fix's call 2026-11-06: *"ตัดคลิปช่วงที่พูดซ้ำไปเลย"*)
A re-gen is NOT the only remedy — the repeat can be removed from the delivered file for 0 credits. **Cutting the span out of video AND audio beat muting it**, and is what Fix chose:
- Get the exact span from **word-level** unprompted ASR (`word_timestamps=True`): the repeat's first and last word give the window, and the gaps on either side give the margin to cut in. Convert scene-local → final time with the report's `trim_s` and `global_start` (`final = global_start + raw - trim_s`).
- Snap both edges to frame boundaries (post output is 24 fps) and keep the cut INSIDE the surrounding silence — a cut 7 ms early clips the real phrase's tail.
- One pass, no segment files: `trim`/`atrim` + `setpts`/`asetpts` per kept segment → `concat=n=N:v=1:a=1`, with a 10 ms `afade` at each join (inaudible, and short enough not to swallow a phoneme). **The FB-safe output flags are mandatory here — this is a multi-segment stitch** (`-pix_fmt yuv420p -profile:v high -level 4.0` + bt709 tags), then `verify-clip.py`.
- **Cutting can FIX subtitle sync as a side effect:** the burned subs travel with their own frames, so removing the frames that carried an early-starting caption pulls that caption onto its spoken line. On the KENZZO clip the closing sub went from 0.85 s early to 0.013 s early with no re-burn. Check the kept spans of every pill too — a pill showing on BOTH sides of the cut stays continuous, so it does not flicker.
- Prove it: unprompted ASR of the CUT file must show the script once, and sample one frame each side of every join (subs/pills complete, no half-drawn glyphs).
- Cost it honestly in the delivery: the clip gets SHORTER than the ordered duration (19.71 → 16.71 s) and each cut is a visible jump cut.
- **A final scene cut short needs the script trimmed to match.** The burned subs follow `Audio (Thai voiceover)`, so keep the script identical to the audio that survives the cut (use a `prompt_sN_cut.txt` beside the raw scene), otherwise post_presenter flags the dropped phrase as `not heard`.
- **Mother + child cast: `"cast": "family"` in the plan** (every face measured; `references/kids-mode.md` → Post).
- **Brand names stay on one subtitle line (2026-11-17).** The 2-line split rejoins a name the Thai dictionary cut up (`โช|กุ|บุ|สซึ`). When a name still breaks on the sheet, add it to the plan as spoken: `"keep_words": ["โชกุบุสซึ"]`.
The mute-and-patch alternative (kept for when a cut would break a gesture): voice and music share ONE track, so muting leaves a hole in the music — splice music-only audio from a speech-free span of the same scene over the repeat instead, with ~30 ms crossfades, via stdlib `wave` + numpy, then remux `-c:v copy`.

### Freeze-replacement when the defect is VISUAL but the audio must stay
When Fix asks to cut a span out of a clip whose VO runs through it ("ตัดช่วงนั้นออก"), cutting video AND audio
chops the sentence mid-word — replace the span's VIDEO only and keep the frame count: clone the last clean frame
before the span across it, then mux the ORIGINAL audio back. Duration, VO, sub and pill timings stay identical, so
only the post chain has to be rebuilt; nothing is re-timed.
- Snap both edges to frame boundaries (24 fps → n/24), and make the freeze source a frame that passes the defect
  check itself — a freeze pins ONE frame for the whole window, so a bad source ships the defect for the entire span.
- Build the freeze as its OWN segment (`ffmpeg -loop 1 -t <DUR> -r 24 -i clean.png …`), never `tpad` inside the
  main filter graph: `tpad=stop_mode=clone:stop=…` appended zero frames in one run and the output came out N frames
  short — only a `nb_read_frames` count reveals it.
- Join with the concat FILTER over separately encoded segments, then mux the audio with `-c copy`. The concat
  DEMUXER + `-c copy` writes non-monotonic timestamps: ffprobe still counts every frame, but
  `select='between(n,…)'` decoding stops at the join, so the verification itself looks broken.
- Verify by pixel mean-abs-diff, not by eye: every in-window frame against the freeze source must sit at
  re-encode noise (~1–2); >10 means the window missed the span. Re-verify in the SHIPPED file after the post chain
  re-encodes it — Fix watches that file, not the working copy.
- A hold of ≲0.5 s reads as a natural pause; over ~1 s, freeze on the last clean frame of the beat rather than a
  mid-motion pose, and say in the delivery that the clip holds for N frames there.
- Rebuild = `presenter_fx` → `post_presenter` → `autogfx gfx` → `graphics_layer --check` + render → the usual
  gates. `gfx` REGENERATES gfx.json, so any headline placed by hand (a dropped pill is not one: `gfx` draws it itself) must be re-added
  before `--check`. Then `clipjob.py reopen --reason …` and the same `deliver` command — it logs a REVISED row.

**uv-env pitfall for the probe:** in an ephemeral `uv run --with faster-whisper --with numpy` env, `WhisperModel.transcribe(<path>)` dies with `TypeError: open() got an unexpected keyword argument 'metadata_errors'` (PyAV/faster-whisper mismatch) — which reads as a broken model. Decode the wav yourself and pass the array (a freshly cut `.wav` is still a path — EVERY path argument to `transcribe` hits this same TypeError): `ffmpeg -i scene.mp4 -ac 1 -ar 16000 s.wav`, then stdlib `wave` → `np.frombuffer(raw, np.int16).astype(np.float32)/32768.0` → `m.transcribe(audio, language='th', vad_filter=False)`. Skip the file and the header entirely with `-f f32le -` → `np.frombuffer(raw, np.float32)`.  Run one ASR job at a time (RAM), and never instantiate TWO `WhisperModel`s in one process for the config
  matrix (small + medium together = exit 137 OOM): run each size in its own `uv run` subprocess, or `del` the
  first and gc before loading the second — the probe script's loop is the usual place this bites.

## Two-scene recipe (the delivered build)
One `plan.json` holds every scene, `post_presenter` takes them in one run. `flow_upscale.py <shotK_raw.mp4>` writes over the raw file at 720×1280: the name stays the same.
1. Raw scenes copied into one workdir as `scene1_raw.mp4`, `scene2_raw.mp4`, with the matching `prompt_s1.txt` / `prompt_s2.txt` next to them (the Audio line is the script).
2. `plan.json`: `scenes[{video, prompt, pills}]`, `xfade: 0.25`, `seam_whoosh: true`, `model: auto`, `trim: auto`. Pill `start`/`end` are scene-LOCAL seconds, EN only, ≤2 words, never a link pill (Fix 2026-12-04).
3. Run it with `--workdir` and `--out` both set. Read the per-scene line: `match=N/N`, `pause_err max` under ~1 s, and `CER` (unprompted ASR CER of ~0.17–0.20 on Thai is normal; judge repetition by the unprompted probe, not by CER).
   The board's pills must all be in the plan as written, else the build is refused (`PILL_OK=1` only when Fix dropped one; adda 12-28 lost «3-SIZE 4-7»). A range («ไซส์ 4 ถึง 7») stays in one sub phrase.
4. `out.mp4` is the candidate. Check three frames (~4.5 s, mid, last 1 s) for subs and pills, then `verify-clip.py` on that exact file.

### Chaining scene 2 (verified 2026-11-08)
- Scene 2's start frame can be the ONLY chip. Get it with `clipjob.py startframe <job> 2` (it skips a last frame with no face; `file` null = attach the character chip instead) — by hand it was `ffmpeg -y -v error -sseof -0.15 -i scene1_raw.mp4 -frames:v 1 lastframe.jpg`, upload it, attach it, and leave out the character chip, since the frame already shows the presenter (🤖: `reserve` refuses shot ≥2 without the frame in the chip check, `--chips`; Fix approved shot 1 with another face = the character chip stays out for sure). Dropping the character chip also removes one refusal trigger (see the prominent-person pitfall).
- Prompt for scene 2: `Start exactly on the attached last-frame image`, plus `CONTINUITY:` naming the same face, outfit and backdrop. No scene carries a link line.
- `plan.json` can set `"script"` directly instead of `"prompt"`, which avoids keeping separate prompt files in sync with the plan.
- Re-run post_presenter after every plan change (script or pill edits). A run takes a few minutes, so do not read `out.mp4` until the run exits.

## Pitfalls
- **Plan the total length before you read the output.** Final duration ≈ Σ(scene seconds) − (N−1)·xfade − Σtrim. Five 4 s scenes with xfade 0.25 and small head-trims came out 18.4 s, not 20. To hit the ordered length, use `xfade: 0` (hard cuts, the seam whoosh still plays) or give the sum enough headroom, and state the real length in the delivery.
- **A pill longer than 2 words aborts the whole run** (`pill … has >2 words`) and leaves the previous out.mp4 in place. Check the sha changed after every run. Write pills as 1–2 words before the run starts.
- **Edge text in a raw shot (`text` gate at `ready`, 2026-11-30):** `textsweep.py` (OCR every 0.5 s, 0 vision) flags
  text pinned at the top/bottom edge — UI chrome or a caption Flow drew (onikuma-t27: an Instagram post frame
  0-2.2 s in Fix's 📝 file). Run it on the RAW shot only: on `final.mp4` it flags our OWN pills
  living in the top band, which is where they belong — a hit there is the design, not a defect.
  A warning (⚠️ in the 🤖 review, a note on the 📝 auto-approve message), never a regen
  reason: the fix is free. In post, push the
  band out of frame for that span (a `presenter_fx` zoom/crop on the shot) or freeze-cover it (`presenter-rules.md`
  → defect range); never ship it, and name the fix in `deliver --notes`.
- **Flow may speak words the script does not contain** (an ad-lib interjection at the start of a scene). post_presenter reports it as `FLAG: … not in script` and burns no subtitle for it, so the viewer hears a word the subs never show. Decide per clip with Fix: deliver as-is or regenerate that scene. Do not silently cut it.
- **Post closes Flow's Chrome by itself** (`heavylock` → `flow_chrome.py down --for-post`, 2026-12-15): whisper + ffmpeg peak at ~1.4 GB in the same 4 GB, and a post run was killed (137) beside a resident Chrome. `NOTE: Flow's Chrome kept` = an open 🤖 shot is at Start or rendering: finish that shot first when you can. Chrome is needed again (🔁) = `flow_chrome.py up`.
- **Check the delivered file, not the scratch copy.** `verify-clip.py` flags a file byte-identical to its own Downloads original as a duplicate. Run verify on the Downloads path itself (the `ok:true` verdict carries `sent_from`), not on a copy in scratch. **Never pre-copy `final.mp4` into a Downloads dir before `clipjob.py deliver`** — deliver re-runs verify on the workdir file and reads your own copy as `byte-identical to an earlier clip`; delete that copy and re-run the same deliver command (finished steps are skipped).
- **Always pass the known script as whisper `initial_prompt`.** Unprompted Thai ASR misspells brand
  names (Gifferin, เอาคลาย), and 2/17 phrases then fall back to proportional timing.
- **A pill/sub check reads the rendered frame, not the prompt.** A single late-frame vision read missed both pills in an earlier run; sample each pill's own time (see SKILL.md step 8).
- **Use `small`, not `medium` — but `"model": "auto"` may itself pick medium, and that is fine.** Medium run standalone loaded fine once the one-model-in-RAM fix was in, provided Chrome is already closed; the danger is medium PLUS a resident browser, which is what killed the gateway on 2026-11-05. Do not hand-force `small` over an `auto` run that chose medium, and never start a second ASR job while one is loaded (RAM).
- **Pills like `2-Stage Filter` / `2-Year Warranty`** count the hyphenated token as one word
  (≤2 words OK), but they are still digits. Keep them clearly spec, never money-like.
- **Sub look = Itim 48 pastel-yellow `&H0066D1FF`, dark-brown outline `&H00203050` Outline 5 Shadow 2.5, `BorderStyle=1` (no box)** — the style line in `post_presenter.py` and the `gen_vo_*.py` scripts. Never reintroduce the black box: it reads as a news caption and hides the product held at chest height.
- **Burn subs with `ass=<file>:fontsdir=<dir>:shaping=complex`.** This ffmpeg build defaults libass to simple shaping, which drops stacked tone marks onto the upper vowel (ขึ้น renders as "ขึน"); `subtitles=` has no `shaping` option. Verify by bbox: rendering `ขึ้` must be taller than `ขึ` (complex: +24 px at 140pt; simple: ~+2).
- **Subs use MarginV 465** (safe-zones.md). Presenter faces must sit at y≈250–800 so the text
  doesn't cover the face; check it in the frame check.
- **`sub_linecheck` counts fill pixels only (`LIT=120`)** so the dark outline cannot bridge two lines into
  one band. When it still reports 1 band for a 2-line event the usual cause is its row-grouping: `bands()`
  merges lit rows whose gap is ≤4 px, so two clean lines a few pixels apart read as one band. Confirm with a
  crop zoom — or deterministically with the fill-colour row-cluster count in `presenter-graphics.md` → step 4 —
  before "fixing" anything. `sub_bandprobe.py` makes that reading easy to get WRONG: its `clusters=` rows are
  relative to the crop it sampled, while only the `zero-ink rows abs-y:` line is absolute — map the offsets onto
  the crop's y-origin before comparing them with `report.json` `sub_rects`, or the two-line event reads as four
  clusters. When it is still ambiguous, decode one frame and run the strict mask yourself
  (`r>230 and g>170 and (g−b)>85 and (r−b)>90`, rows >4 px lit, cluster runs ≥8 rows, print each cluster's
  x-extent): two sustained clusters whose widths match the script's two lines = false fail, a lone ≤3 px run
  beside them = a tone mark, not a third line.

## Changing the subtitle look (when Fix complains about it)
1. Find a clean frame (no burned subs) from the last delivered clip, with the product visible:
   `ffmpeg -ss T -i clip.mp4 -frames:v 1 f_T.png` at several T → one vision sheet, pick the clean one.
2. Write one tiny `.ass` per variant (same header as the scripts, only the `Style:` line changes, a real
   phrase with stacked marks such as `…คล่องขึ้น`), burn each with `ass=…:shaping=complex`, plus the
   current style as "เดิม" for comparison. Label and tile them with PIL into one jpg.
3. Vision-check a 2x zoom of the text band (glyphs, contrast against the product) before sending.
4. Send the sheet with Bot API `sendPhoto` (token via `send_clip.read_token()`), then ask with `clarify`
   buttons: colour variant + position (MarginV 465 is the lowest point clear of app UI; the next option
   up covers the face).
5. Apply the pick to every `Style:` line (post_presenter + gen_vo_natural/custom/subs) with an exact
   string replace + count assert, rerun `sub_linecheck.py` on a 1-line + 2-line test ass, `py_compile`.
- **`post_presenter.py` keeps each subtitle off the product she holds by itself (`subclear.py`, 2026-11-27).** The
  sub band is chest height, where Flow puts a held product whatever the prompt says (keem / airnub / decker
  2026-11-27: subs across the case, the battery and the drill). Per sub event it finds the product by the ref's hue
  (`plan.json` `"product"`, default `ref1.jpg` next to the plan; `autogfx.py boxes`) at 3 moments, and when the sub
  covers it moves the sub sideways or up between her chin and the product, never onto her head and never outside
  x 60–580 / y 270–832 (`NOTE: sub … moved off the product (covered 76% -> 34%) …`; `report.json` `sub_rects`,
  which `autogfx gfx` and `graphics_layer --check` read). An insert close-up the product fills is left out of the
  decision — but a big HELD product (≤ half the frame, her face in frame clear of it, not reaching the frame
  bottom) counts (zentor-toolbag 12-12: the bag at 0.30 of the frame sat under every sub), and a hue box from the
  frame top (the backdrop matched the ref's hue) is re-read by one vision call (`autogfx boxes --held`); no spot that misses her face = the sub stays in the band with a note (not a flag) — the frame check
  judges that frame. A black / white / grey ref has no hue: since 2026-11-30 `autogfx boxes` locates it with ONE
  vision call per scene (thinking off, ~10 s; note `product located by vision …`, boxes kept in `report.json`
  `product_boxes` for `autogfx gfx`); a failed call = the old "not checked" note. `NO_VISION_BOXES=1` skips the call,
  `NO_SUB_CLEAR=1` = the fixed band.
- **A scene that runs on past its last line loses the dead tail (2026-12-09).** More than 1.5 s after the last
  spoken char (the closing phrase heard, not SKIPPED / fallback) = the scene is cut to speech end + 0.6 s (the
  closing scene + 1.0 s); `NOTE: sceneN: cut X s of dead tail`, `report.json` scenes `tail_cut_s`, a pill inside the
  cut is moved to its end or dropped with a note. A Veo 3.1 Lite shot is always ~7.9 s, so a short VO leaves her
  standing there (create-go-16fan: 3.4 s, final 15.5 s with the last sub at 12.2 s). Plan `"tail_trim": false`
  keeps a planned silent beat (a product reveal after the last line).
- **`post_presenter.py` keeps pills off her head by itself (`pillclear.py`, 2026-11-16; sideways 2026-11-25).** First it measures her head (Haar face + hair pad, a uv/cv2 subprocess) over each pill's window and, when the centred pill would touch it, slides the pill LEFT or RIGHT of her head inside the same band (y196–252) at 40→30 pt (`NOTE: pill 'X' … beside her head: x N, F pt`; `report.json` `pill_slots`) — yuedpao-rushbag's full-body shots put `No Bounce` and `Link below!` on her forehead because skin share alone read 0.44–0.65 there. No room beside her head (close-up) = the old path: skin share decides, the pill moves to the nearest clear window of the same scene or is dropped. It prints `NOTE: pill 'X' moved …` / `DROPPED …` and stores them in `report.json` `notes`; notes do not block `deliver`. Do not re-time a moved pill back. A dropped pill goes to `autogfx gfx` as a headline by itself (report `headlines`, 12-28). **2026-12-08:** a window that spans a cut keeps one head per shot and the slot must clear them all (yuedpao-sleep-3: one median box of a wide + close-up window slid `Sleep Mode` onto the close-up face), and a window where Haar finds no face but the column above the band is ≥45 % skin is a face cut by the frame top — refused like a face (clip-coppexton-disc: `Clean Cut` moved onto his chin in a lean-in). `NO_PILL_CLEAR=1` switches the check off.
  - **A `moved` NOTE is a proposal, not a clearance.** Its skin-share heuristic misreads a warm backdrop as skin (a peach wall scores like a face), so it can move a pill from one face onto another and leave it there — the frame sheet is where you would otherwise discover it. Confirm the window it moved INTO before building the rest of the chain: `layout_probe` face boxes over that span, or ONE strip sheet (crop y140–320 at 10–12 times, cyan ticks at the pill's x-range, one vision read answering FACE / HAIR / WALL per time).
  - **When no window in the scene is clear, take the pill out of `plan.json` (`pills: []`) and re-run the tail chain** (`post_presenter` → `autogfx gfx` → `graphics_layer`), 0 credits — never ship a pill over her eyes, and name the dropped pill plus the reason in the delivery. A word taken out this way becomes a headline only when the `face_bottom → sub_top` strip is NOT the product's own identity art: centred text over a worn tee's chest print hides the exact thing the shot exists to show, so that clip keeps its subs + stickers and no product-name text.
- **Time a top-band pill from the FACE boxes, not from the beat.** Run `layout_probe.py <scene> --window …` over scene-local windows BEFORE writing the plan: the pill band (y186–262) survives only in a window whose `face` comes back `null`, and when every window carries a face pillclear drops the pill or moves it somewhere still occupied — verify which (pillclear bullet above) — so a close-up scene hosts at most one short pill, in the turn-away window.
