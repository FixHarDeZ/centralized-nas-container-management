# 🧑 one scene (8 s): post-production chain
For a job with ONE rendered scene. Several scenes: `presenter-post.md` → Two-scene recipe. `W` = `/opt/data/clips/work/<job>/post`,
`S` = the scripts dir. Run every script under `uv run` as written: the base python has no numpy / cv2, and opencv 5 dropped the
face cascade.

1. **Layout.** `clipjob.py assemble-check <job>` prints the approved files (already 720x1280). Use ABSOLUTE paths everywhere: scripts run from the `S` dir, so a relative `post/…` path fails (`No such file … 'post/plan.json'`).
   **Multi-shot jobs: `ffprobe` each shot.** A file longer than its board shot = Fix's Flow length stayed at 10 s (nacon, arcade-dirty 12-22; doudou 6+6 came back right): say it to him in one line (credits). Cut only at a pause in the speech, never mid-word, and write the plan's `script` = the speech that survives (`vofit` it first): nacon shipped shot 1's line as the sub over 4 s of other speech, cut mid-word at the end.
   Copy the trimmed result to `W/scene1_raw.mp4` and the product picture to `W/ref1.jpg`, write `W/plan.json`:
   `{"scenes":[{"video":"scene1_raw.mp4","script":"<VO line exactly as on the board>","pills":[{"text":"<EN ≤2 words>","start":0.4,"end":2.2}]}],"xfade":0,"seam_whoosh":false,"model":"auto","trim":"auto","product":"ref1.jpg"}`
   Pill tokens are whitespace-split: a spaced number counts as a word (`4 IN 1` = 3, refused). Write `4-IN-1` (one token) or drop a word.
   If `assemble-check` refuses while the AI upscale runs, start `clipjob.py ai-wait <job>` as a background job with notify and end the turn; `ai-skip` only when Fix says he is in a hurry. The file it prints is the one to copy (usually `shotK_a1.mp4`; no `_720` copy appears).
2. **Subs + pills** (1–2 min, background it and poll):
   `uv run -q --with faster-whisper --with numpy --with pillow --with pythainlp python S/post_presenter.py W/plan.json --workdir W --out out.mp4`
   (`--out` is taken from `--workdir`: the bare name; a relative `W/out.mp4` becomes `W/W/out.mp4` and ffmpeg dies with exit 254).
   `notes` in `W/report.json` are settled, only `flags` are open. `NOTE: pill … moved` is fine.
3. **Graphics:** `uv run -q --with numpy --with pillow --with "opencv-python-headless<4.11" --with rapidocr-onnxruntime python S/autogfx.py gfx W/out.mp4 --report W/report.json --out W/gfx.json --product W/ref1.jpg`
   One sparkle sticker and no headline is a valid plan. Empty plan (`deliver` refuses it): `--headline "<EN ≤2 words>@<t0>-<t1>"` on a
   clear window, or the hand element of `presenter-graphics.md` step 0b.
   A pill the post script reports as `DROPPED` (her face fills its band) is placed as a headline here, never left out. A close-up
   presenter (her face fills the frame) = expect that: pass `--headline` on the FIRST `gfx` run, in the background (2–3 min). Close-up
   clips leave few clear windows: try a headline on a short window (≈0.8 s) at the clip's start first, then candidate windows
   in turn, keeping the first `graphics_layer.py --check` that prints `layout OK` (a headline over the face is refused there).
   Each candidate is one `gfx` + one `--check` run; run them in sequence, not in parallel. A loop of 3+ candidates exceeds the 600 s foreground cap and becomes a tracked background process: wait on it with repeated `process_manage` waits (each wait clamps to 180 s), do not re-run it.
   **Every `gfx` run overwrites `gfx.json`:** the last candidate tried wins the file, even when an earlier one passed `layout OK`. After a candidate loop, re-run the winning `--headline` alone and `--check` again before `render`, or a losing candidate's plan ships (its headline is then left out with no flag).
   No window passes and the log says `headline … left out`: keep the forced sticker (`layout OK`), never place the headline by hand, and name the lost pill in deliver's `--notes`.
   A headline `gfx` lists under `skipped` can still be in `gfx.json` and ship (adjwrench, hammer 12-16/17, notes said skipped): before `deliver`, read `gfx.json` `headlines` and write the notes from that file; `deliver` refuses notes that call a drawn headline skipped.
4. **Render:** `uv run -q --with numpy --with pillow python S/graphics_layer.py W/out.mp4 W/gfx.json W/final.mp4 --report W/report.json`,
   first with `--check` (writes no file), then without.
5. **Cover:** `uv run --with numpy --with pillow python S/hero_pick.py <hero source> --times 2.0,4.0,6.5 --out <workdir>/hero.jpg` (your 3 product moments, ONE comma list: a repeated `--times` keeps only the last; pick moments that pass the identity read in step 6 — a hero at a drifted moment ships a wrong-product cover),
   where `<hero source>` is the exact file `clipjob.py assemble-check` printed (the approved 720x1280 copy, e.g. `shotK_raw_720.mp4` or `shotK_a1.mp4` after upscale; if the `_720` name does not exist, use what assemble-check printed, not a guessed name, otherwise hero_pick answers `unreadable`), NEVER the `ready` raw `shotK_raw.mp4` and never `W/scene1_raw.mp4` (the post copy). `deliver` refuses a hero from any other path ("not a raw shot") and the cover then needs a second run; put `hero.jpg` in the workdir, not `W/`, so `cover_spec.json`'s `hero` matches. Run `hero_pick` once with the right source.
   Give `cover_spec.json` the same absolute hero path,
   `W/cover_spec.json`, `uv run --with pillow python S/make_poster_cover.py W/cover_spec.json --out W/cover.jpg` (`poster-cover.md`).
   Never a frame of `final.mp4`: it carries the sub and the pill, `deliver` refuses it.
   `make_poster_cover` needs `title` as a list of 1–2 lines; a bare string fails with `title needs 1 or 2 lines`. Minimum spec: `{"hero":"<abs hero.jpg>","title":["<product, short>","<one benefit>"],"sub":"<2–4 words>","chips":["…","…"],"theme":"auto"}`. Then `cover_check.py <spec>` (pixels, no vision; a hero-only cover needs no vision call).
   `hero_pick.py` runs under `--with numpy` too (plain `--with pillow` fails with `No module named numpy`).
   `cover_check.py` needs OCR: run it as `uv run -q --with pillow --with numpy --with "opencv-python-headless<4.11" --with rapidocr-onnxruntime python S/cover_check.py <spec>` (plain `uv run --with pillow` dies with `No module named 'rapidocr_onnxruntime'`).
   `make_poster_cover.py` writes `cover_sheet.jpg` next to the cover: look at it once, the cover is the only output a viewer sees before the clip.
6. **Identity:** `uv run --with pillow python S/postsheet.py W/final.mp4 --out W/postsheet.jpg --ref W/ref1.jpg --every 1.5`, one vision
   read: does the product match REF in every tile. A person at a tile's edge is the presenter.
   A vision read can misdescribe REF itself (the same photo read as open and as closed on two passes). Before writing `drift:` for a tile, look at `ref1.jpg` alone once and compare that single view with the tile; a drift the reference view does not confirm is not a drift, and a real one goes into `--identity drift:<what>@<s>`, never silently dropped.
   Shot 1's `idcheck` sheet and the postsheet can disagree on the same product: the `drift:` text you ship is the one you verified against REF, not the first read.
   Name EVERY drifting tile, not only the first one the read gives (a missing brand mark in most tiles and another body shape in one tile = two findings).
   **Check on-screen text and shape against files, not the sheet read alone:** a postsheet read has described burned sub lines that the subs file did not contain. Before reporting any on-screen text or a text mismatch, compare it with `W/subs.ass` (`grep Dialogue`) and one `ffmpeg -ss <t> -i final.mp4 -frames:v 1` extract viewed alone; vision reads of small text are unreliable.
   A drift is no question to Fix on a 📝 job: ship with `--identity "drift:<what>@<s>"`, the same in `--notes`, and say it in the one line to him; never a silent `match`.
7. **Deliver** (router step 12). Before the deliver call: one `clarify` for every open `FLAG` (the report's `scene1:` lines, plus any identity drift as a choice; quote its numbers and what Flow said, e.g. «ตัวอักษรผิด 53% Flow พูด "…"», never «ไม่ตรงบทบางคำ» — nacon 12-22), then rerun with `--ack "<flag text>=<his choice>"`. The `--comment` is refused unless it ends with a question word or `?` (a statement with no ask fails the viewer-address rule; write it as a question first). `deliver` adds its own hashtags to the list, so the list you pass only needs the product tags. A `check_delivery` warning about an older job's cover is not this job's failure: read the file it names before blocking on it. `--comment` asks the viewer something (ไหม / ใคร / บ้าง / ?); the post hook and the comment do not
   repeat the spoken opener (a refusal names the earlier line it matched: write another angle, rerun with the same other flags); a render on another model than the board's goes in `--notes`.
