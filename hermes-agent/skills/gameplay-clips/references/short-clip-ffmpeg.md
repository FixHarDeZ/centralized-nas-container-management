# Short footage clip (≤15 s) without build_v5: direct ffmpeg path

Use when the usable footage is one or two clean windows and a full `build_v5.py` plan is overkill
(the 12 s clip on 2026-11-07 used this path). The gates in SKILL.md still apply; this file is the
recipe and the traps. Template: `templates/short_clip_build.py` (copy, edit the constants, run).

## Recipe
1. **Pick the window from measured gaps, then verify it by frames.** Gap seconds come from
   `asr_speech_spans.py` (`--start 0 --dur <full>`). Before cutting, sample the window at 1 fps
   on a tile sheet and check: no on-screen text (subtitle boxes, dialogue panes, title cards,
   HUD prompts that read as text, unless the table was made with `--hud-ok`), no logos, no cutscene if gameplay is the promise. Start ≥1 s
   after a scene change, end ≥0.5 s before one.
2. **Check the source audio of that exact window** before designing the mix:
   `ffmpeg -ss T -t D -i src -af volumedetect -vn -f null -`. A window can be completely silent
   (-91 dB) when the trailer's music starts later. Then take the sound of another clean window of the film,
   or write the voice to the end of the clip: 1.5 s without any sound is refused (xbx-one-pro 12-31).
3. **Generate VO per phrase** with `uv run --with edge-tts python script.py` (not `uv tool run`),
   record each phrase's real duration with ffprobe, place phrase starts at known times, and assert
   `last_end <= DUR - 1.0`. Use the same start times for the subtitle `Dialogue` events.
4. **Mix VO into one track with `adelay` + `amix`**, then `apad=whole_dur=DUR,atrim=0:DUR` so the
   track is exactly DUR long.
5. **Duck the music with sidechain, one graph, one label per use** (see pitfalls below).
6. **Encode once** with the output flags from SKILL.md (`-profile:v high -level 4.0 -pix_fmt yuv420p
   -movflags +faststart`, AAC 48k stereo, `-r 30`).
7. **Verify:** `ffprobe` (duration equal for v and a, 30/1), `volumedetect` on the OUTPUT
   (mean > -40 dB), `silencedetect=n=-50dB:d=1.5` on it (must find nothing: the mean of a clip that is silent after the voice
   still looks fine, and `deliver` refuses it), and frames at each phrase start and at the last second, read by vision for stray
   text, price, watermark, or subtitle clipping.

## Verified 9:16 multi-window command (720x1280, window 720x405 at y 190)
Each window: cut with `-an` and cut its sound beside it (`-vn`, same `-ss/-t`; it goes under the VO, steps 2 and 5), then one `filter_complex` branch per input:
`[i:v]split[a][b];[a]scale=720:405,setsar=1[f];[b]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,boxblur=24:2,eq=brightness=-0.12[g];[g][f]overlay=0:190,setsar=1,fps=30,format=yuv420p[vN]`
then `[v0][v1]…concat=n=N:v=1:a=0[out]`, encoded with `-profile:v high -level 4.0 -pix_fmt yuv420p -r 30`. Check `ffprobe` duration after: a 3-window clip of 4.62+1.75+1.37 s came out at 7.77 s.

## Pitfalls (each one cost a run)
- **libx264 rejects odd dimensions**: scaling a 16:9 window to 720 wide gives 405 high and the encoder fails with `height not divisible by 2`. Use `scale=720:404` (or another even height) for the window before encoding.
- **`volumedetect` prints its `mean_volume` / `max_volume` at info level, so `-v error` hides them and the grep comes back empty** (looks like a silent file, is not). Run it as `ffmpeg -hide_banner -nostats -i out.mp4 -af volumedetect -vn -f null - 2>&1 | grep -E 'mean|max'`.
- **Short VO plan that overruns the clip:** when the first Gemini take ends past `DUR − 1.6`, drop the trailing phrase(s) and re-run the plan (a 2-phrase take of ~4 s + ~2 s fit a 9.2 s clip; the 3-phrase take ran to 9.0 s and was refused). Keep `gap_after` ≥0.30 on the phrase that now ends the take.
- **Proofread every Thai `say` string before the first Gemini request.** The take voices the text exactly as written, so a typo (a garbled word in the script) becomes an audible error and a paid re-take. Read the plan's `say` lines back once, check each word, and only then run `gen_vo_natural.py`.
- **`edge-tts` from this host can fail with close 1006 on turn.start; use `gen_vo_natural.py` with `engine: "gemini"` (key in /opt/data/.env) instead.**
- **An ffmpeg filter label can be consumed only once.** Using `[vo]` both as the sidechain key and
  as the amix input produced a silent output with no error at `-v error`. Split first:
  `asplit=2[vo][vok]`, then key with `[vok]` and mix `[vo]`.
- **`amix` with `duration=first` silently truncates to the first input's length.** Use
  `duration=longest`, then `apad` + `atrim` to pin the length.
- **`sidechaincompress` output follows the main (music) input's length.** If the music input is
  shorter than the clip, the mix is short by the difference (measured 0.52 s). Pad the music input
  with `apad=whole_dur=DUR,atrim=0:DUR` before it enters the sidechain.
- **A silent source window makes the duck meaningless.** Check step 2 first; do not try to fix
  it by raising gain on the silent track.
- **Subtitle event end times must come from the real phrase durations**, not planned lengths; a
  planned end that outruns the audio shows subtitles over silence.
- **Pills are drawtext and their `enable='between(t,a,b)'` windows must not overlap.** Position them
  at the same y (the pill row) and check each frame interval in the frame sheet.
- **Concat of separately overlaid branches fails on SAR.** Each `bg`+`overlay` branch can come out with a different sample aspect ratio, and `concat` then aborts with `Input link ... parameters do not match` (exit 234, no output file). Put `setsar=1` on EVERY input of the concat, right before it, not only on the first.
- **Multi-window footage = one `-ss T -t D -i trailer.mp4` input per window**, each with its own `split` → blurred bg + 720x405 window overlay at y=280, then `concat=n=N:v=1:a=0`. Derive the audio of each window from the same input and concat them the same way, and pad the total to DUR. Mute or duck any window whose ASR shows speech; a window whose source has speech and no VO over it breaks the audio gate.
- **Find exact text-free boundaries at 0.25 s steps, not 1 s.** Extract one frame per 0.25 s around each candidate edge (`ffmpeg -ss t -frames:v 1`), tile with PIL with the time written on each tile, and ask vision for subtitle/text yes/no per tile. A 1 s sheet misses a subtitle that appears for 0.5 s, and the edge is where a window fails.
- **Gap-count gate scales with clip length.** The VO gate is one gap >0.25 s per 5 s of VO (`vo_gates.gap_need`; 4 per 20 s), and the generators print that number. A 7 s clip with one 0.5 s gap is normal; do not pad silence or stretch phrases to satisfy the 20 s count.
- **Source-embedded UI glyphs** (player icons in a corner of the trailer window) survive the crop.
  Either crop them out of the source before scaling, or name them in the delivery. A small corner
  glyph reads as a player control, not a watermark, but still check it in the final frames.

## Multi-window short clip: lessons from the 2026-11-08 P4R run (10.3 s, 4 cuts)
- **Budget the windows before writing any copy.** Four clean windows (ASR gap ∩ vision no-text) summed to 10.4 s from one trailer. Fix had asked for ~12 s and chose the measured length; say the real number in the delivery.
- **Gemini whole-take VO can run longer than the clip.** 3 phrases came back at vo_end 11.8 s for a 10.4 s clip. Re-time with `--from-take` (0 requests) using top-level `"tempo": 1.07` and smaller `gap_after`; the planned gap is applied after each take phrase, so the last phrase lands where the take puts it. Hold the CTA phrase to ~1 s.
- **Subtitle file from gen_vo_natural must be patched before build.** Its Style line carries the v4 values (MarginV 290, Bold 1). Rewrite the Style line to `Style: Sub,Itim,48,&H0066D1FF,&H0066D1FF,&H00203050,&H00000000,0,0,0,0,100,100,0,0,1,5,2.5,2,60,60,465,1` (MarginV 465, Bold 0, BackColour clear) and verify with grep before rendering. Event times are already right from the take's timeline.
- **VO engine for a short clip: Gemini via gen_vo_natural, not the edge template.** edge-tts from this host failed with `ConnectionClosedBeforeAudio` (close 1006 on turn.start). The gemini key lives in /opt/data/.env. Run `gen_vo_natural.py plan.json` with `--with numpy --with faster-whisper` added to uv run; without numpy/faster-whisper it dies at `align_bounds` after the take is already saved, so rerun with `--from-take <take wav>` (0 requests) once deps are in.
- **Window order for a short hook clip:** put the highest-motion window first (cold open), the still/logo-like window last, and keep the total equal to the sum of the window durations (no padding).
- **Sticker + cover on a footage-only short clip:** a product photo on white cut by corner flood fill (`ImageDraw.floodfill`, thresh 32, MinFilter(3) on the mask) worked in one pass; `graphics_layer --check` then the real run; the output re-encodes audio, so re-check volumedetect afterwards.
- **`cover_check.py` needs OCR deps**: run it as `uv run --with rapidocr-onnxruntime --with pillow --with numpy python cover_check.py cover_spec.json`; bare `python3` exits with `No module named rapidocr_onnxruntime`.
- **Fonts for `ass=`**: the clip fonts live in `/opt/data/skills/gameplay-clips/fonts/` (Itim-Regular.ttf, FredokaSB-Static.ttf). Copy those two into `fonts_only/` and pass `ass=subs.ass:fontsdir=fonts_only:shaping=complex`. An empty `fonts_only/` renders silently in a fallback font, so `ls fonts_only` first.
- **Short-clip VO recipe (verified):** `gen_vo_natural.py plan.json` with `engine: "gemini"`, `voice: "Leda"`, 2 phrases of 1–2 s each with `gap_after` 0.6 / 0.3 gives ~4.6 s of VO and ≥1 gap. Run it with `uv run --with numpy --with faster-whisper python …`. Subtitle style patch: rewrite the `Style:` line to the MarginV 465 / Bold 0 line above, then grep to confirm.
- **`to-presenter` is refused once the counted clean footage is over 5 s.** The gate says "over 5 s = build", so a 7–8 s sum goes through this short-clip path (not 🧑). Fallback to 🧑 only at 5 s or less, or when the footage is gone (no windows table): then `to-presenter --unique N --why …`.
- **A subtitled official source (burned lines in a band of the frame) counts as text for the whole band.** `windows.py` prints `SUBTITLED source`; the clean seconds left are only what sits outside that band, so a 50 s film can yield ~1–2 s.
- **Thai subtitle check by vision is unreliable.** A vision read of a frame misreported the Thai subtitle words, so judge subtitle presence and placement by vision, but verify the words with `asr_th.py` on the VO, not by reading the burned text.
- **Duck-only gate graph exits 234 unless `[vo]` is consumed**: end the branch with `[vo]anullsink`. Measure: RMS(mix) − RMS(duck-only) over each VO window ≥ 6 dB (P4R: 12.1 dB min).
- **Cover sticker in graphics_layer: `x`,`y` are the CENTRE of the sticker** (`x + (w_est+42)/2 ≤ 640`, same as cover-sticker.md). A landscape product sticker at h=240 has w_est≈518, so it needs x≈300 to clear the right rail; a crop at x=410 for w≈198 only works because its half-width is small. Run `graphics_layer --check` before the real run: it prints `layout OK` only when the rect fits.
- **Sticker from a white-background listing photo (no ad salvage needed):** distance from white `|r−255|+|g−255|+|b−255| > 70` gives the mask; `MinFilter(3)` then `MaxFilter(3)`; `getbbox()` + 12 px pad; crop, `putalpha(mask)`, 2× LANCZOS. Check it by compositing on white and vision-reading the composite once (the device must be whole, no clipped edge, no halo).
- **Cover = the poster** (`/opt/data/skills/shopee-clip/references/poster-cover.md`), hero from a footage-only render (no pills, no subs).
- **Poster detail circle needs a square box:** `make_poster_cover.py` refuses a circle over a non-square picture (exit 2). Give the slot a square `box`, or set `"shape": "card"` to show the whole picture.

## Voice, subs and the box are not optional on a short clip
- hyrule-aoc-dx (12-26, 7.4 s) went out as trailer music under one plain text box, with the box of the previous clip's game. `clipjob.py todo <job>` names what is missing;
  `deliver` refuses it: no `vo*` audio, no Thai `.ass`, a picture of another job, no case card on the poster. An all-music trailer gives the voice room, it does not replace it.
- `drawtext` with a font path that does not exist falls back to a plain font without an error: copy the clip fonts to `fonts/` first (build_v5 does it for you) or use an absolute path.

## Audio of joined windows (ffmpeg)
- Join the window audio with the **concat demuxer** (`printf "file 'a1.wav'\nfile 'a2.wav'\n" > alist.txt` then `ffmpeg -f concat -safe 0 -i alist.txt -c:a aac`). The `concat:a1.wav|a2.wav` protocol silently reads only the first file: a 7.4 s clip came out with 1.6 s of audio, and `deliver` refused it.
- Cut each audio window with the same `-ss/-t` as its video window, then compare `ffprobe` durations of the video and audio streams before any overlay. Use `-t <video duration>` on the final encode so both streams match.
- When overlaying a 1:1 window on a blurred bg, keep the same y as the window band in look-v5 (y 190 for a 720 window), not an older 280 value, so pills and subs stay clear.

## Motion and text checks that do not rely on vision alone
- `ImageChops.difference` mean across 3 frames 0.5 s apart: a moving camera gives roughly 0.5–90;
  near-zero means a static title/logo frame. Vision called static frames "gameplay", so use this
  number to confirm any window labelled gameplay.
- See `references/footage-sourcing.md` §5 for the bottom-strip subtitle check on a montage.
