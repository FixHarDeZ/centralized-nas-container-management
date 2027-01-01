# 🎬 Product footage: the gameplay pipeline on official brand videos

Fix 2026-11-10: "แบบ gameplay footage … อยากทำกับคลิปสินค้าด้วย เช่นเครื่องซักผ้า ทีวี หรือแว่น Viture Pro 2 XR
ให้ไปหา video trailer มาทำคล้ายๆแบบเดียวกับเกม".

Follow SKILL.md steps -1 … 11 as for a game. **Only the deltas below change.** It costs 0 credits and needs
no Flow. Log rows use `style: "footage"` (`clipjob.py deliver … --style footage`), `category` = the product's (`gadget` / `home` / `beauty` / …),
and `hook_id: "pft-N"`.

## Step 1 — research: specs, not a release date
- Use one `web_search` on the brand's own product page (or the Thai distributor's) for the exact model
  in Fix's listing. Keep the facts you will say: what it does, 2–3 headline features, and a size or
  capacity if it is a selling point.
- **When search returns only aggregators and review sites, get the brand's own page from its sitemap:**
  `curl -sL https://<brand>.com/sitemap_products_1.xml | grep -o '<loc>[^<]*</loc>'` → the product URL →
  `web_extract`. Shopify stores list every product there; that page (not the listing) is the spec source.
- **Every claim in the VO must come from that page.** No "ประหยัดไฟ 50%", "ดีที่สุด" or "อันดับ 1" unless the
  page says it in those words. When the listing and the brand page differ (capacity, variant, colour),
  tell Fix and use the brand page.
- Drop `release_date` / `release_pill` from the plan (step 8 already says to delete the key when there
  is no date). Countdown and date hooks do not exist for products.
- A listing that says PRE-ORDER for a product already on sale goes to Fix as a note, same as for games.
- **A bundle listing whose photos show only part of it** (controller listed with a display stand, console with a
  bundled game) → the missing item simply never appears on screen: say so in the delivery, and never draw or
  source a stand-in for it.

## Step 2 — footage source: official brand video of THIS model
- Search with `source_check.py --search` (it retries a bot check): `ytsearch8:<brand> <exact model>`, plus `official` / `film` / `introducing` /
  `TVC`. Brand channels, the brand's Thai channel, and the brand's own site (CDN mp4s download
  directly with `curl`) are the only sources.
- **Run 2–3 query phrasings before concluding nothing passes:** `<brand> <exact model> official`, `<exact model>
  introducing`, `<exact model> <edition> official film`. Official campaign films often pass on their DESCRIPTION
  tokens even when the title is generic, while a generically-titled launch film fails `missing_tokens` — one query's
  result set is not the candidate list.
- **Confirm a PDP fetch before grepping it:** the curl can come back as a few-KB `noindex` bot shell instead of the
  page — check size/`noindex` first; a shell means fall back to the channel + search queries, no retry loop.
- **Harvest the brand's PDP videos in the same pass as the channel search:** `curl -sL -A 'Mozilla/5.0' <product-page-url> -o page.html`, then `grep -oE 'https?://[^"'"'"' ]+\.(mp4|webm)' page.html` (absolute CDN URLs are the usual form, often on a separate `resource.` host; a page with none may still carry `videos/...` paths below), then extract every `.mp4` path AND every `videos/...` path that
  carries no extension (poster / `section*` assets) and append `.mp4` to those, range-checking each with
  `curl -r 0-1000 -o /dev/null -w '%{http_code}'` (206 = exists, 404 = skip). One product page yielded 10
  official clips — a 4K hero film plus one short demo loop per feature — and every one went through
  `windows.py`; the SUM of unique clean seconds across them is what the length gate counts. Record the page
  URL and the file paths in the delivery notes as the source. **A path that names the exact model
  (`/products/<exact-model>/…`) is the right variant BY CONSTRUCTION — prefer those assets and spend no identity
  read on them** (a `/product-series/…` or `<model>series` path is the whole range and can be the higher variant).
  The vision budget is 8 per job and the frame sheet plus the cover still need theirs; identity reads burned on
  sources that cannot be the wrong model are what run it out. Plan the 8 up front: intake sheet · OCR-hits
  sheet · windows sheet · ONE combined product-location + identity sheet (a REF tile plus dense samples of
  every candidate window — both questions in one call) · frame check · cover = 6, two in reserve. A sparse
  location map followed by a denser re-map of the same windows is the overrun — make the first map dense
  enough to settle location AND identity together. A label bar you draw on a composed sheet is read as burned-in
  VIDEO text: name it as your annotation in the question (or draw labels in a strip outside the picture), or the
  read reports your own labels as on-screen text and you discard clean windows over them.
- **PDP feature loops are often VIDEO-ONLY: `windows.py` dies mid-run on a file with no audio stream**
  (`CalledProcessError`, ffmpeg exit 234 from the VAD decode) — a crash that costs the whole batch of scans.
  Check first (`ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 <file>`, empty =
  silent) and mux silence before scanning: `ffmpeg -i in.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -shortest
  -c:v copy -c:a aac -movflags +faststart in_a.mp4`. A silent source is then a decision (music-only, run
  `windows.py … --song`), not a traceback.
- **`@Brand/search?query=` can return nothing even when the brand channel has films** (yt-dlp does not list it). An
  empty result is not proof that no official film exists: run `yt-dlp --flat-playlist -j "ytsearch15:<brand> <model>"`,
  read each hit's `channel`, and send only official-channel hits to `source_check.py` (it gates `official:true`). For the
  brand's PDP, a 429 or an ~18-byte body from `curl` means rate limited: one retry at most, then go on with search results.
- **Search the brand's own channel first.** A plain `ytsearch` is dominated by reviewers: on 2026-11-10 the top
  10 for "VITURE Pro 2 XR official" were all third-party. The channel search lists the brand films directly:
  ```
  uv tool run yt-dlp --flat-playlist --no-warnings --playlist-end 15 -j "https://www.youtube.com/@<Brand>/search?query=<model>"
  ```
  For example, `@VITURE … query=pro%202` → "Introducing VITURE Pro 2 …" (50 s, 1080p) and "Sleek on Every Face"
  (32 s, 4K), both 16:9 and both passing the gate. Resolve `<Brand>` first from a video that already passed the gate —
  `uv tool run yt-dlp -j <that url>` → `channel_url` — because a guessed `@<Brand>` handle often 404s and the empty
  result reads like "no official films exist". If the channel search 404s, do not stop there: `ytsearch15:<brand> <model> introducing launch film`
  (plus the brand's name alone) returns the brand channel's own uploads among reviewer hits; read the `channel` field of each hit and
  pass only the brand-channel ones to `source_check.py`. Plain model-name searches return reviewers only.
- **When the brand has no official channel at all, take the brand store's own marketplace listing videos** —
  they are the brand's own asset, so they do not trip the third-party-reviewer ban. A video-detail page carries
  the file in its meta tags: `curl -sL -A 'Mozilla/5.0' '<marketplace video-detail URL>' | grep -o 'og:video:url[^,]*'`
  → the CDN mp4 downloads with plain `curl -o` (the CDN is not behind the listing page's WAF). Read
  `og:video:duration` from the same page first, and still vision-check 2–3 frames against Fix's photos.
- **Prefer 16:9 `watch?v=` films.** `/shorts/` uploads are vertical. The v5 layout puts the source in a 16:9
  window, so a vertical short ends up tiny with bars. When only shorts exist, cut segments from them and build
  with `/opt/data/skills/shopee-clip/scripts/product_build.py` (full-frame 9:16 + the same VO recipe) instead
  of build_v5.
- **Brand channel feature films are the usual source for a product with many features.** `ytsearch12:<brand> <model>
  official film` returned the brand channel's per-feature films (15–36 s each) and `source_check.py` passed them all, while
  the flagship film (212 s) was narrated. Each feature film gives only 1–6 s of clean footage after `windows.py`, so the
  unique sum across 3–4 of them is the length budget; sum before deciding the route.
- **Check titles and supers for prices.** One VITURE short is titled "…now available for $…". A price in the
  title often means a price card in the film.
- **`source_check.py` lives in `gameplay-clips/scripts/`, not `shopee-clip/scripts/`** — `cd` there first (`cd /opt/data/skills/gameplay-clips/scripts`) or the call fails with `No such file`.
- **Brand films with a subtitled band leave few clean seconds.** A film whose lower band (≈79–90 % of the frame) carries subtitles counts every box there as text, so its clean run shrinks to a few seconds. Check the lower band on the first `windows.py` run; when the sum of unique clean seconds across all official films is still ≤ 8 s, decide the route at once instead of running more sources.
- **Gate-count rule:** `clipjob.py to-presenter` is refused whenever the counted unique clean seconds exceed 5 — over 5 s means build the short clip, not `to-presenter`. Count the uniques first, then choose the route the number allows.
- **`to-presenter --unique 0` is refused until a real source attempt exists** (a `windows.py` table in the workdir, or a `ytget.py` give-up on a candidate). Run `source_check.py --search` first; zero official hits alone is not enough for the gate.
- **An unbranded listing (brand absent, search returns only OEM clones and third-party reviews) has no official film of this model.** Ask Fix for the brand name or an official link in one line (`clipjob.py wait`) before switching route; a brand read off a packaging photo (power-adapter print) is a search term, not proof of an official film.
- **Gate every candidate before downloading:**
  ```
  python3 <skill_dir>/scripts/source_check.py --search "ytsearch8:VITURE Pro 2 XR official" --model "Pro 2 XR" --brand VITURE
  python3 <skill_dir>/scripts/source_check.py <url> --model "<model code>" --brand <brand>
  ```
  - `ok:false` because of `missing_tokens` means the video shows a different or unnamed model. Do not use it.
  - `official:false` means a third-party upload (reviewer, reseller). Do not use it. It is someone
    else's work, and their voice is on it. Exception: `rehost:true` = a Dailymotion copy of the official film (Fix
    2026-12-19): fine when the whole film is there and no uploader's mark sits on it.
  - Title and description can be generic ("XR glasses"), so a pass is necessary but not sufficient. Also
    vision-check 2–3 frames against Fix's listing photos: shape, logo, ports, colour.
  - **A variant question is settled against the BRAND'S OWN render of the exact model, not by counting parts in
    two photos.** Counting lenses / cells / buttons off the buyer's photo and off a film frame disagrees because a
    flash or a colour sensor reads as one more part, and a "Series" film is often the higher variant — so two
    reads that disagree look like a wrong-product signal when the product is right. ONE sheet of four tiles
    (official render of the exact model · the buyer's photo zoomed to that part · the film frame zoomed to the
    same part) settles identity in a single call; separate part-count reads of those same two images do not.
- **Product films are often narrated all the way through.** Rank the sources by the total ASR gap
  (footage-sourcing.md), exactly as for trailers. Music-only brand films and "design" films work best.
  When no source has enough gap for the length Fix named, stop and tell him, and offer 📦 (Flow b-roll)
  or a shorter clip. He named none: over 5 s clean = build at that length, 5 s or less = `clipjob.py to-presenter`, neither asks (SKILL.md "Length", Fix 2026-12-18). Do not lay Thai VO over English narration.
- **Measure the text-free runs before committing to a length (brand films are caption-heavy).** Run a 1 fps
  contact sheet over the whole source and count the longest continuous run with no on-screen text and no
  people. A 50 s 16:9 brand film had only a ~6 s clean run; a 60 s vertical short had a 9 s one. If the clean
  seconds are shorter than the length Fix named, stop and offer Fix a shorter clip or another source (shorts are
  often the cleaner option); with no length named, over 5 s = build the short clip, 5 s or less = `to-presenter`. Do not paper over it with brand captions.
- **Locate the product itself before counting those clean seconds.** Text-free seconds of *other* hardware do
  not make a product clip: map where the exact model appears (the OCR map plus one framesheet pass) and require
  at least one moving, supers-free window of it for the hero. Brand films routinely park an accessory in a static
  end-card block with its name and a date burned in across the whole shot — if that block is the product's only
  appearance, no crop saves it (the label sits between the product and the frame edge) → 0 s usable:
  `clipjob.py to-presenter <job> --unique 0 --why "…"`, no question. Checking three official sources is normal here; fetching a fourth on your own is not.
- **Fast gate for short official films (≤ 35 s), run before any other work:** `windows.py <file>` on each
  candidate (about 1–2 min each; a `STOP: 0.0 s clean` line = no usable run). Do it on every official
  candidate first. Vision sheets alone overestimate
  cleanliness: a 1-fps read can look usable where the OCR still finds floating supers. A product whose
  official films all show floating supers (model name, year, promo) through the whole runtime yields 0 s;
  that is `to-presenter`, do not build.
- **Brand films run 8–18 s, so `windows.py` prints its per-source `SHORT`/`STOP: … < 15 s` on nearly every source —
  normal for a product, not a dead end.** Run it on every official source and sum the clean windows; build a short clip
  without asking when the SUM of the *unique* clean seconds is over 5 and under 15 (`SHORT`), `to-presenter` at 5 s or less. Markets re-cut the same film into near-identical
  edits, so count a single copy of shared windows. Two free pre-checks, in order: (1) two sources whose
  `windows.json` in-points match to the frame are the same upload → count its windows once, skip the sheet;
  (2) regional uploads are frequently RE-TIMED, so the in-points differ while the footage is identical — when
  both sources are the same campaign, correlate frames across their clean windows instead: extract at 0.5 s
  steps, downscale to 64×64 grayscale, mean-normalise, and take each candidate's max correlation against every
  frame of the other source (pure-PIL arithmetic; the execute_code sandbox has no numpy): ≈0.9 on matching
  content = the same film → count its windows once. A sheet read settles only what the correlation leaves
  ambiguous.
- **A non-empty `overlays` list in `<stem>_windows.json` means burned text the 1 s OCR cadence did not turn into
  a `text` run** (a small corner title passes unseen while the window reads clean). Confirm every candidate
  window with `ocr_scan.py SRC START END out.json 0.5` before cutting. Every hit carries a verdict: **TEXT = burned
  text, dirty, final** (crop its band out or move the in/out — never re-prove it with your own pixel/OCR scripts);
  **MOVING / BORDER / STILL (a static shot) = one vision read of the `<out>_hits.jpg` sheet it writes**, which settles them all. A score
  under 0.6 is NOT noise: RapidOCR has no Thai model, so a Thai legal line ("สื่อเพื่อการโฆษณา | สี รูปร่าง…")
  reads as Latin gibberish at 0.5-0.6 (huawei-freeclip2s-2 2026-12-04: 44 min of probes called it scene content
  and the clip shipped with it). `windows.py` lists such reads per window as `WEAK=` — scan those windows.
  **`overlays` is a hint, not the gate — it changes between two runs of the same file (empty one run,
  `['HUAWEI']` the next),** so run the 0.5-step scan anyway. Brand films also carry a tiny legal line in a
  bottom corner ("content is for reference only") that the 1 s cadence almost never records: take its bbox
  from the 0.5-step hits (boxes are in source pixels), crop that band out of the source (`crop=W:H:X:0` with H
  just above the bbox) and re-run `windows.py` on the cropped file — dodging the line by trimming the window
  costs more seconds than these 8–43 s films have left.
- **Text printed on the PRODUCT's own display is product content, not a burned overlay.** `windows.py`'s
  `date reveal … = text` line keys on the GLYPHS, not on where they sit, so a device UI showing a date or a
  watch face showing `Fri03 Nov` marks whole stretches "not clean" while the frame is perfectly usable. Settle it
  with ONE frame read asking whether the text floats over the picture or sits on the product's screen before
  discarding those seconds — only floating supers (brand names, feature words, outline type) are dirty, and they
  usually leave clean runs between them. The same rule the cover OCR uses applies: a screen's time/date is not a
  price and not a claim.
  - **A device date present for the WHOLE runtime makes the table say `STOP: 0.0 s clean in 0 windows` — that is
  this rule firing on a usable source, not a dead source.** After the one read settles SCREEN, build the table
  yourself instead of hunting a fourth film: `segplan` reads only `wash` (exit 2 if the key is missing) and
  `windows`, so carry the tool's real `speech` / `dark` / `wash` spans across, set `text: []`, keep the date under
  `date_reveal` carrying the SCREEN verdict, and measure what the tool would have measured —
  `scripts/motion_scan.py SRC <dur>` prints per-0.5 s luma and mean |Δ|, so the window bounds come from pixels.
  Vision mislabels static vs moving on a sheet; pixels do not. Cap the window at the range a sheet read already
  confirmed shows the product, and name the hand-built table plus its verdict in `deliver --notes`.
- **A music-only film's table can be wrong in BOTH directions — verify before discarding seconds.** A flagged
  `speech` span is proved with `vad_check.py SRC START DUR` first: no speech there = a false VAD on the music →
  re-run `windows.py … --song` to drop the speech spans instead of cutting those seconds away. The OCR side is
  not stable between runs (the same file's `text` runs differ from run to run), so re-scan the surviving window
  with `ocr_scan.py SRC START END out.json 0.5`: its TEXT hits are exclusions, its MOVING / BORDER / STILL hits go on the
  `<out>_hits.jpg` sheet for ONE vision read — OCR reads product geometry as text (an earbud tip as `O`, a stem
  recess as `0`, moulded L/R as letters), and a hit that is a product part does not dirty the window.
- **A persistent corner title is cropped out of the source, not refused**: take its box from the OCR hits (a
  centred hit on the end card pins the boxes' pixel scale), `ffmpeg -vf crop=W:H:X:Y` the band plus ~12 px, then
  re-run `windows.py` on the cropped file so the clean table is measured, not hand-edited. Intermittent legal
  micro-captions inside a window are dodged by moving the seg in/out off their timestamps (re-check at the
  planned in points, per footage-sourcing §5d). Cropping a band off a 16:9 film leaves a NON-16:9 file and that is
  fine for `build_v5`: every seg scales to height 1080 before its own crop (hero = 608 px wide, window = the
  centre 1080), and `master`-src segs are redirected to the trailer for their picture — only the master's own
  picture band changes height (a 2.0:1 source pads to 720×356 at y320), which the scene-cut detection still
  reads correctly; keep every seg `snap:false` as usual and no gate cares.
- **Shorts are vertical: use `product_build.py` directly.** They are 9:16 already, so skip the 16:9 window
  path. A short can yield a clean run with zero speech while ASR reports one segment; that is a music-only
  film, not a failed ASR.
- Shopee listing videos sit behind a WAF. Same as games: tell Fix and use the brand video.

## Step 4 — shots: watch for burned-in text
- Brand films carry supers: prices, "% OFF", promo dates, Chinese or Japanese copy, and spec numbers
  that may not match the Thai model. Run the frame check on every seg (price, %, CJK, any number that
  is not in the brand-page facts). Crop or move the in/out to avoid them.
- The end card (logo + model name) can be borrowed as the closing card like a game's, but only when it
  shows **no price and no promo**.
- Hero shot = the product doing its job (glasses on a face with the virtual screen, washer drum
  turning, TV picture), not a lifestyle shot with no product in it.

## Step 6 — background and sticker
- **Check a brand CMS image's pixel size and whether it shows the WHOLE device before cutting it.** Product-page assets are often
  a 100 px thumbnail, a share card, or a partial close-up (one back-corner of the phone with the rest off-frame). Print
  `Image.open(f).size` and run one vision read asking "whole device visible?" first. A partial or sub-300 px source cannot
  make a sticker: use the picture his order carried (`"cut": "rect"`), never ask him for another one; an order without any picture = no sticker.
- **Vision reads the phone's model and finish unreliably** (it named the wrong generation on the same photo). Use vision only for closed questions: "whole device visible?", "clipped edge?", "text on the product?". The model name comes from the listing and the brand page.
- **A flood cut of a white-background full-device photo can clip the bottom and leave a light halo** (vision reported both on a whole phone). When the vision check fails the cutout, use `"cut": "rect"` on the photo cropped with margin: a product on its own white field reads as a card sticker and needs no alpha.
- `bg.png` `--art`: the brand's product key visual, or a 1080p frame from the source (step 6 fallback).
- The case-cover sticker becomes a **product cutout** from Fix's listing photo or the brand page,
  background removed (`/opt/data/skills/shopee-clip/references/product-image-prep.md` covers the cutout).
  Use the same `image_stickers` plan and placement rules as the game cover, with `"cut": "flood"` (product on white). The thumbnail is the poster cover
  (`/opt/data/skills/shopee-clip/references/poster-cover.md`); the cutout can be one of its circles.
- **A spec card / ad graphic whose leader lines TOUCH the product cannot be flood-cut**: the line and its label are
  one connected component with the product, so the component bbox drags the labels into the crop and the alpha
  touches every edge whatever margin you add — stop re-cutting it and take the sticker from the brand's own packshot
  (`references/product-image-prep.md` → official brand renders, whose root endpoint answers when the PDP HTML is
  rate-limited). Free-probe every
  candidate first (border-median background, non-background fraction, RapidOCR for print that is not ON the product),
  then ONE verdict read over a small sheet picks the tile that shows the whole product.
- **Brand-DAM renders are USUALLY transparent cutouts — but extrema prove nothing: measure alpha COVERAGE.**
  `mode == "RGBA"` + `getchannel("A").getextrema() == (0, 255)` + transparent corners all pass on a palette PNG
  whose background is ~78 % opaque (two transparent corner pixels satisfy every one of them), so also print
  `(alpha < 10).mean()`: near 0 = a real cutout, keep the source's own alpha (graphics_layer uses it, no fill).
  Near 1 = the background is opaque and its COLOUR decides the cut:
  - **Solid NON-white background (a brand's dark-green / brand-colour studio field): `cut_layers(src, h, "flood")`
    returns the WHOLE RECTANGLE** — the corner flood seeds for near-white and never leaves the corners, and
    coverage ≈ 0.8–1.0 is that failure, not a success. Cut by COLOUR DISTANCE instead, one PIL pass: take the
    background as the median of the border pixels, `alpha = 255 where |px − bg|.sum() > 60 else 0`, clean with
    `MinFilter(3)` then `MaxFilter(3)`, `getbbox()` crop, 2× LANCZOS; vision-check that cutout once for missing
    chunks and a colour fringe before it reaches `gfx.json`.
  - Background is white or a uniform pale wall → the flood recipe below.
  No single render shows the whole product (case-only and buds-only colourway renders are the normal split),
  so composite same-colourway renders into ONE sticker: buds above case on a transparent canvas, `getbbox()`
  crop, 2x LANCZOS. Placement math (`w_est = h x w0/h0`) uses the composite's aspect, never a source's.
- **A clean product photo on a plain white studio background needs no ad salvage — cut it out in one PIL pass:**
  `ImageDraw.floodfill(work, seed, MARK, thresh=32)` from all four corners with a marker colour, build the
  alpha from where the marker landed, then `alpha.getbbox()` to crop. Flood fill from the corners rather than
  a global "near-white" threshold, or white areas INSIDE the product (labels, highlights, screen bezel) turn
  transparent too. Vision-check the result for clipped parts and a white halo before it goes into `gfx.json`.
  - **Crop the marketing text away BEFORE the flood fill**: corner fill only removes background connected to
    the corners, so a headline/spec block sitting on the same white field survives as floating islands in the
    alpha. Locate the product first (largest dark component on a 4×-downscaled mask), crop to it plus a few px,
    then fill. On an ad graphic, derive that bbox from a row/column profile of non-white pixels with the
    text-banner rows excluded (a banner reads in the profile like the product), never from percentage guesses
    of the image — then gate the cut: **if the alpha `getbbox()` touches a crop edge, the crop clipped the
    product**, re-crop with margin before it reaches `gfx.json` (the frame sheet only catches this after a
    render).
  - **Eat the JPEG halo and keep the sticker sharp**: `alpha = alpha.filter(ImageFilter.MinFilter(3))` before
    `getbbox()` drops the 1-px light fringe left at the edge, and upscaling the cut-out 2× (LANCZOS) stops it
    going soft at display size.

## Step 7 — VO
- Same voice and recipe (Gemini Leda, edge fallback). Write the script as a friend explaining what it
  does, not ad copy: "ใส่แล้วเหมือนมีจอยักษ์ลอยอยู่ตรงหน้าเลยอะ". Specs are spoken as words.
- **The clip's length is DERIVED from the VO, so the segs come first and the script is sized to their window.**
  `product_build` sets `total = vo_end + tail` and trims longer footage to the VO (or holds the last frame), so a
  script that ends early silently ships a clip under the 🎬 floor (15 s, or the clean count when that is 5–15 s) — run `segplan.py … --write` BEFORE the
  first TTS request: it prints `last seg t0` and the `vo_end <= DUR − 1.6` ceiling, and those two numbers bound
  `vo_end` on both sides (`15 − tail` below, the ceiling above), with the closer starting at/after `last seg t0`.
  Aim the first draft at the middle of that window, not at either edge.
- **Never size the script from a chars-per-second estimate: Gemini's Thai rate is not predictable.** Within ONE
  take phrases have run 4.7 to 15 chars/s (a phrase spelling a Latin model name letter by letter is the slow
  end), so a script sized from an average lands outside the window either way. Fix the placement by RE-GAPPING
  first — `gen_vo_natural.py vo_plan.json --from-take <take>` re-times the same take at 0 requests and moves
  `vo_end` / `closer_start` by whatever the gaps need; a new request is the last resort, not the first
  adjustment. Confirm the take's words with `asr_th.py vo.mp3` before trusting a slow phrase (whisper small
  garbles Thai and Latin-in-Thai alike — presence of every word is the verdict, not the spelling), and clear a
  resulting `GATE WARN` with that ASR evidence in `deliver --ack`, never as Fix's call.
- Hook from `/opt/data/skills/shopee-clip/templates/hooks.md` → `pft-N`:
  `python3 /opt/data/skills/shopee-clip/scripts/perf.py pick-hook --category <cat> --prefix pft-`.

## Step 8 — build: `product_build.py` when the footage spans several files
Mixing orientations (a 16:9 brand film plus vertical listing videos) does not fit `build_v5`'s single
master/trailer pair — pre-cut each seg to its own file and drive `product_build.py` instead.
- **Several sources but all landscape-ish → stay on `build_v5` with a MULTI-TABLE plan; do not switch builders:**
  `segplan.py <tableA> <tableB> … --dur D --picks "A:W1@2.0:hero,B:W1,A:W2,B:W1@4.4" --audio B=master --write plan.json`
  (tables are A, B, C… in the order given; the `A:` prefix is optional). A pick whose table's `src` is the plan's
  `trailer` becomes `src: "trailer"`, any other becomes `src: <that file>`, and `--audio B=master` re-keys that
  table's music to the master — so picture can come from three official files while ONE continuous bed runs under
  the whole clip (`audio_in` runs on across tables; the bed is keyed by audio source, not by table). That is what
  satisfies "one source per clip, the music must not jump at a seam": the seam rule is about audio, not picture.
  A source with no audio stream is refused (exit 4) unless `--audio` points at its master — point the
  silence-muxed PDP loops at the master too, and note the multi-source build in `deliver --notes`. Reach for
  `product_build.py` only when the orientations really differ (vertical shorts, a full-frame 9:16 bed).
  - **`--audio B=master` can hand the first seg an `audio_in` inside the master's speech span**, so `build_v5 --check`
    dies with `seg N audio … not inside a no-speech gap`. Re-base the WHOLE contiguous bed — add the same offset to
    every seg's `audio_in` so the first starts at or after the gap start — never one seg alone, or the bed jumps at
    the next seam.
  - **`segplan --dur` counts whole frames at 30 fps**: a rounded decimal is rejected (`not a whole number of
    frames`) — pass the exact quotient (448/30 → `14.933333333333334`). When every pick already sits at its window
    edge, the printed `Longest reachable DUR` IS the honest DUR (the clean count under 15 s), not a ceiling to
    round up past.
- **Product on screen (2026-12-08, amazfit-helio-ring: the ring in ~40 % of the runtime, `กันน้ำ 10 ATM` over a man
  in bed, the last 3.6 s a blurry nightstand):** every seg in `segs.json` carries `"shows": "product"` (the product
  is on screen) or `"context"` (people / place, no product), read off the product-location sheet — `product_build`
  refuses a cut_segs build without it before any TTS. It flags (deliver refuses until fixed or `--ack`ed with
  Fix's word): product under 60 % of the footage, a last shot that is context, and a spec claim (a number, unit,
  waterproof, battery) whose phrase plays over a context shot. Pick product windows first; context is a bridge.
- **Cut every seg with `cut_segs.py segs.json`** (`{"bed", "xfade", "fps", "segs": [{"src", "in", "out"}]}`, run
  in the workdir) — never hand-roll the ffmpeg: a portrait source covers 720×1280; a landscape one becomes a band
  (720 wide) at `y=280` over its own **cover-fit** copy blurred `boxblur=24:2,eq=brightness=-0.12` (cover-fit,
  not a stretch) — the pill band (186–262) and subtitle band (700–835) stay clear. It slices the bed at the
  running offset below, rewrites `segs.json` as the job's recipe record and prints the `shots` + `xfade` lines
  for the build plan; `product_build` refuses a plan whose xfade differs from the one the bed was cut for.
  **Re-using a product's footage: copy the old job's `segs.json` with its sources and edit it. A job from before
  2026-12-04 has none — the layout is this recipe as written; never match an old clip's pixels to "find" it**
  (huawei-freeclip2s-2: ~30 min of frame correlation to re-derive what this paragraph says).
- **The music bed must be ONE track cut into consecutive slices**: give shot *k* the audio of a single
  music-only source at a running offset, so `acrossfade` blends the same musical moment with itself and the
  seams are silent. The offset is `Σ_{j<k}(d_j − xfade)`, **not `Σ d_j`** — `acrossfade` pulls shot *k* forward by
  `xfade`, so summing raw durations leaves an `xfade`-sized hole in the music at every seam (drowned by the
  blend, still audible as a stumble). Slicing each source's own audio jumps the track at every cut.
    - **Probe the bed before cutting shots**: it must be ≥ Σ shot durations, or the LAST shot's audio truncates
      silently and the clip's tail goes dead — check `ffprobe -show_entries format=duration <bed>` against the
      sum, then read each cut shot's `a=` duration (a short `a=` = the bed ran out).
    - **Build a crossfade loop from two explicit `-i` inputs of the same file** (`[0:a]atrim…` + `[1:a]atrim…` +
      `acrossfade`); the `asplit`-on-one-input form emits only the head, which surfaces as that same short shot
      audio instead of as an error.
- **Lay the VO around the last shot before writing it** — `product_build` sets `total = vo_end + tail`, the closer
  may only start inside the last shot, and `hold = total − footage` must stay ≤ 2 s (it flags otherwise). With
  `L = footage − d_last` (the last shot's start) the constraints are `closer_start ≥ L`,
  `d_last ≥ closer_dur + tail − 2`, and the pre-closer phrases must fill `0 → L`: size the script to that window
  first, tune gaps second.
- **Pick the LAST shot's window before cutting any other seg — it is the binding constraint.** With `tail` 1.6
  and a closer line of ~1.6 s, `d_last ≥ closer_dur + tail − 2` puts the floor at ≈3.2 s: a 1.5 s clean window cannot be
  the last shot, because the closer then has nowhere to start inside it and the clip ends on a frozen frame.
  Order of operations: last window ≥ ~3.2 s → the other segs, sized so `footage` lands where you want →
  `vo_end ≈ footage − tail` (the `fit()` flags accept `vo_end ∈ [footage − 5.6, footage + 0.4]`, i.e. `hold ≤ 2 s`
  and `footage − total ≤ 4 s`) → write the script to fill `0 → L`, then tune gaps with `--from-take`.
- **Prebuilt VO files live in a subfolder of the workdir** (`"vo_mp3": "vo_src/vo.mp3"`): keys naming files
  already sitting in the workdir make `product_build` copy a file onto itself and abort with `SameFileError`
  before any render.
- **Widen a tight footage window by lowering `tail` (1.6 → ~1.2), not by re-generating the VO**: `total =
  vo_end + tail`, so a shorter tail lowers the `hold ≤ 2 s` floor while the closer-must-start-inside-the-last-shot
  ceiling stays put.
- **Pill windows measured from adjacent phrases OVERLAP by construction** (`word − 0.1 … word + 0.3` on each
  side of a 0.2–0.5 s gap), and `check_pills` refuses `pills overlap` before any render: trim the earlier pill's
  `end` (or push the later `start`) until there is a real gap, keeping both windows inside the phrase they label.
- **Pills avoid faces by themselves** (oppo-watch-5 2026-12-06: AMOLED / iOS Android on the models' eyes):
  `product_build` reads 3 source frames per pill, moves a pill over a face below it (note `moved to y N`) or FLAGs
  `no band is free` (drop it, move it in time, or give the pill a `"y"` — a set `y` is never moved). Haar misses a
  face hidden behind a prop or blur, so the post sheet still looks at every pill.
- **Tune `bed_gain` BEFORE the first build, not after the gate fails**: `duck_gate.py --master <bed file>
  --vo vo.mp3 --gain <bed_gain> --vo-gain 1.0 --dur <total> --segs 0-<dur> --phrases <windows from
  subs.timeline.json>` needs only step-7 outputs — loop `--gain` down until min delta ≥6, then run
  `product_build` once with the winner (building first costs a full re-render on a FAIL; `duck_stem_gate.py`
  is build_v5-only — no stems / `music_gain` in a product_build plan. Recipe: `gameplay-pitfalls.md` → Audio).

## Steps 9–10 — gates, log, delivery
Gates unchanged **except the duck gate — it was tuned in step 8 with `duck_gate.py`; `duck_stem_gate.py` is
build_v5-only and dies on a product_build plan**. Log row (written by `deliver --style footage`): `style:"footage"`, `category:<cat>`, `hook_id:"pft-N"`. In `notes`, record the
source URL + channel and the source_check verdict.
- **That `deliver` must carry `--gfx <gfx.json>`; add `--report <report.json>` only when the job actually wrote one** — the sticker gate
  (`cta_product_problems`: a footage clip with no end card must show the product through its last 2 s,
  `start ≤ dur − 2.0`, `end ≥ dur − 0.4`) and the gfx half of the on-screen-link check run only on a non-empty
  gfx, so omitting `--gfx` lets a sticker that ends before the clip ship silently. `report.json` is written only by
  `product_build.py` / `post_presenter.py`: a build_v5 footage job has none, `clipjob` allows `--report` to be omitted
  for 🎬, and `graphics_layer.py --report` READS an existing report (FileNotFoundError when there is none) — it does not write one. gfx timings are absolute
  against the FINAL duration: after any rebuild re-check `image_stickers[].end` against it, and a refusal is
  fixed by extending `end` to that duration in gfx.json + re-rendering graphics_layer (`--check` first) —
  never by dropping `--gfx` to dodge the gate.
- **The frame check will report the 16:9 blur-stretch background as "distorted / stretched"** — that background
  is the step-8 recipe, not a render defect, and no filter in the chain rescales an axis. Settle it with pixels
  instead of a second read: mean FIND_EDGES of the picture band (y 280–636) against the background above and
  below it on the same frame; a band several times the background is the designed layout → say so in `notes`
  and move on.

- **The ending shows the product (2026-11-30).** A brand film has no title card to end on: keep the product sticker on
  through the last 2 s (`gfx.json` `image_stickers` `end` = the clip length) or end on a product shot. honor-600-gp ran
  old "LINK BELOW" pill (retired 2026-12-04) over a water bottle and a sea creature from the ad; `deliver --style footage` now refuses that.
