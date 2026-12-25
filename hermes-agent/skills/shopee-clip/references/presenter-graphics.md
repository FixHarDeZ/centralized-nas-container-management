# Preset: presenter + graphics (Fix 2026-11-07)

Fix's order: keep OUR subtitle style for all Thai subs, and add a preset that combines the presenter with graphics.

**Graphics v2 is the DEFAULT for every presenter clip.** Fix chose it over the plain build in an A/B, with one change: *"ภาพนิ่งที่แทรกขอ crop แค่รูปสินค้าวางบนจอให้ไม่บัง presenter"*.
- Every product still (hook card AND inserts) uses `presenter_fx.py` `"mode": "overlay"`: the product is cut out (edge flood-fill bg removal + white sticker border + shadow), slides in and bobs.
- Place it in the empty backdrop beside her. Read that rect off real frames with vision first; for Flow presenters it is usually the right side, centre x≈615–625, y≈380–405, h 225–270.
- **Check the rect at BOTH ends of its window.** She walks across the frame, so a rect that is empty wall when the overlay starts can sit on her by its end: vision-read the drawn rect on a frame at the start AND on the last frame of the window, then cap `dur` at the last clean frame instead of letting the sticker cover her.
- Never use a full-screen card that hides the presenter.
- Keep sparkle/heart stickers ≥20 px away from the cutout's edge, or they read as crammed.
- With a hook overlay, set `"trim": [0, "auto"]` in the post_presenter plan.

## Subtitles (unchanged)
- Itim 48, pastel yellow `&H0066D1FF`, dark brown outline `&H00203050`, Outline 5, Shadow 2.5.
- `BorderStyle=1` (no box), Alignment=2, burned with `ass=...:shaping=complex`.
- Do NOT switch to the reference clip's style.

## Pipeline order (all post-production, 0 credits)

### Coordinates come from `scripts/autogfx.py`, not from reasoning (2026-11-16)
On hatari-s14m1 the post scripts ran for about 2 minutes while the model spent 81 minutes working out face boxes,
the hook card rect, punch centres and sticker spots. `autogfx.py` measures all of them (layout_probe's face
detection and free-wall mask, plus a texture mask so a white product or cream knitwear is not taken for wall):

```
R='uv run --with opencv-python-headless<5 --with numpy python /opt/data/skills/shopee-clip/scripts/autogfx.py'
$R fx sceneN_cut.mp4 --out fx1.json --hook --product ref1.jpg     # scene 1: hook card + punch (step 1 input)
$R fx sceneN_cut.mp4 --out fx2.json                               # later scenes: punch only
$R gfx out.mp4 --report report.json --out gfx.json --fx1 fx1.json # after post_presenter (step 3 input)
```

**Every element the board promised is a flag, not a hand job** (huawei-watchfit5 11-23: 73 min of hand geometry,
fx → post re-run, Fix asked "ค้างไหม"). Read the board's กราฟิก lines BEFORE `fx` and pass them:
```
$R fx shot1_cut.mp4 --out fx1.json --product ref1.jpg --punch-at 0.6-2.6:face --punch-at 4.4-6.4:product
$R gfx out.mp4 --report report.json --out gfx.json --fx1 fx1.json \
    --product-sticker ref1.jpg --sticker-cut flood [--sticker-at 11.1-20.2] --headline "No Phone@1.5-3.8"
```
- `--punch-at T0-T1[:face|:product|:auto]` (scene-local, repeatable) REPLACES the automatic punch: `:face` = her
  steady face, `:product` = the ref's saturated colour found in the frames (a scan / screen / label close-up has no
  face), `:auto` = face, else product. End capped at `dur − 0.5`, and the window must STILL be ≥1 s after that
  cap — a shorter candidate comes back `under 1 s inside the scene` and is skipped, which reads like a failed
  detection rather than a too-short one, so never iterate sub-second windows of a beat. At zoom 1.12 the crop moves ≤ 40 px, so the
  measured centre is enough; never refine it by hand.
  **`:product` and `:auto` need `--product <ref.jpg>` on the `fx` call itself** — without it the punch is skipped
  with `no --product to find the product by`, which reads like a failed detection rather than a missing argument.
  The path must EXIST too: intake copies Fix's photos as `imgN.jpg`, and `refN.jpg` appears only when you cropped
  one, so `no such file: ref2.jpg` is that naming convention, not a broken tool — pass the file on disk.
- **A close-up beat often comes back `product not located …` — read WHICH message before iterating.**
  `the product moves N px across the beat` is a window problem: iterate neighbouring windows of the SAME beat
  (and drop to `:auto`/`:face`) until one lands — the promise is the beat, not the exact seconds.
  **But when the colour patch sits on a moving body or a gesturing hand, plan `:face` for that beat up front:**
  `:product` reports the same `moves N px` in EVERY window there (the lock follows a patch that never stays
  still), so iterating windows buys nothing, and `:auto` on that beat falls back to face anyway — which is the
  punch you wanted. Reserve `:product` for a patch that holds still across the beat (a screen, a label, an item
  at rest). In fashion clips the garment she WEARS is that moving patch by construction — every worn-product
  beat (stroking the fabric, showing the piping) goes `:face` up front and earns NO window-iteration round;
  `:product` is for the same garment held STILL (flat, on a hanger, laid down) or a held item's own detail.
  When the promised beat locks on neither lever, move the punch to the nearest ≥1 s slice that does (rule below)
  and name the moved beat in the delivery.
  at rest).
  **But the magnitude is the stop signal:** a beat where the tool and the presenter are in continuous MOTION
  (drilling, hammering, sanding) reports the same ~300+ px move in EVERY window and `:face` answers
  `no steady face` — several windows × both levers × a second ref all failing means the beat cannot be locked,
  not that the window was wrong. `presenter_fx` runs fine on an empty `fx.json`: leave the punch out and name it
  in the delivery line; never hand-place a centre on a beat that will not lock.
  **But `no steady face` on ONE wide window is not yet that verdict — slice the beat first:** a 2 s window is
  usually Haar unioning a face that moves (he bends, swings, looks down), so run `layout_probe --window` on ≥1 s
  slices of the beat and take the slice that returns a COMPACT box — that slice is the punch; when no slice
  inside the beat holds, the nearest adjacent ≥1 s slice that does is the punch instead (name the moved beat in
  the delivery). Only slices × both levers × a second ref all failing means the beat cannot be locked.
  **And run the hue probe whenever `:product`/`:auto` reports `moves N px` in EVERY window: hits covering the
  WHOLE frame (mask bbox spanning the full 720×1280, ~10⁵ px per frame) mean the background IS the product's hue
  (a green handle in a green garden) — `:product` can never lock there and `:auto` prints the same colour message
  instead of falling back, so drop straight to `:face`. The SPARSE/ZERO outcomes below are for a product the
  background does not share.
  `the ref's colour was found in 0/N frames`, in EVERY window tried, is a colour-model failure rather than a
  timing one: Flow redrew the product (or the ref is not colourful enough to model), so the next window reads 0
  as well — **but run your own hue probe on the frames FIRST (one PIL pass, free): it splits the two causes
  with different consequences.** Count the ref's hue predicate over 3–4 frames: hits present but SPARSE (a disc
  edge or small part at ~1 % of pixels) = the product IS in frame and only the colour model is too strict —
  no identity problem, stop iterating windows at once and take `:auto`/`:face` for that beat; ZERO hits = Flow
  really redrew or dropped the product, which is an identity concern to note for the delivery, and only then is
  a second ref worth trying (the board's named garment can be the
  one that will not model: a dark green dress read 0–2/7 frames under mall light while the second ref locked at
  once), and verify where the lock landed by pixels before accepting it: mean RGB of a patch around the centre
  against each ref's own garment mean — matching the OTHER garment is a product punch, matching NEITHER is a
  background lock the frame-edge rule cannot catch. Only then stop after one retry and go straight to
  `:auto`/`:face`, and spend the time on the rest of the chain.
  **When the product shares its hue with the surface it stands on (warm wood on a warm floor), neither probe can
  tell a product lock from a background lock** — both surfaces read the same colour and the same smoothness, so
  the patch-mean comparison has no power and an edge-density comparison is equally inconclusive. Plan `:auto` for
  that beat instead of iterating windows on a colour that has two possible owners; if `:product` is kept anyway,
  ONE vision read of a frame AT a time inside the window is what settles where the centre landed. Never hand-edit
  the centre to "fix" it either way — the frame-edge rejection still applies.
  **A ref that holds MORE than one product part (a bottle beside its box, a device with its case) can lock onto the
  part that is NOT the beat's subject:** the other part is often the biggest patch of the ref's hue and sits still,
  so the centre lands on a static prop while the beat is about the item in her hand — check the centre against what
  the beat shows before accepting it. A lock on the wrong piece of the same set is as unusable as a background
  lock: take `:auto`/`:face` for that beat and name the swap in the delivery.
  Judge candidates from the WRITTEN PLAN FILE, not stdout — stdout wraps the run as
  `{wrote, plan, skipped}` while `--out` holds the plan itself (`{"punch": […]}`), so a loop reading stdout's
  `plan` key sees `null` on every working candidate. And reject a punch whose centre lands on a frame edge (a
  corner cx/cy = the colour lock caught the background or her leggings, not the product): a usable centre sits
  inside the frame with margin, and the fix is the next window, never a hand-edited coordinate.
  **An interior centre that disagrees with its own label still needs one frame check:** a `:face` lock landing
  far outside every face box `layout_probe` measures for the scene is not her face — draw a crosshair at (cx,cy)
  on ONE frame inside the window and spend a read on what sits there. If it lands on the beat's subject (the
  product being worked on), the punch is good: keep it and note the label swap in the delivery; if it lands on
  nothing the beat is about, drop the punch. Judge a lock by what its centre sits on, never by the `on:` tag. A black / white /
  grey ref has no hue, so `:product` / `:auto` REPORT SUCCESS with exactly such a corner centre (x≈717, y≈1273
  on 720×1280) instead of failing — reject that lock like any edge hit, then either move the punch to the nearest
  steady-face window ≥1 s inside or adjacent to the promised beat (name the moved punch in the delivery) or leave
  it out; never accept it just because no `skipped` entry was printed.
- **Head in the zoom = `presenter_fx`'s own `PUNCH` line, no probe of your own** (hyundai-keem-pump 2026-12-08: a
  107-min hand-written head probe on what was a hands-only insert). Before it renders, `presenter_fx` measures the
  faces at each punch window and prints one line per punch: `PUNCH OK` (head inside the zoom, or no face = an insert
  on the hands/product), `PUNCH INFO` (head top already above the frame in the raw scene: Flow framed it, the zoom
  changes nothing), `PUNCH CUT` (the zoom slices her head) → exit 3: move or drop that punch, never hand-place a
  centre (`PUNCH_OK=1` only when Fix ordered this exact framing). Quote the line in the delivery; nothing else to check.
- `--sticker-cut` is required with `--product-sticker`: `flood` = a product photo on a plain white background, `rect` = a game case / box cover crop (flood eats its white PS5 header / regulation band). A PNG with its own transparency keeps it either way. flood needs a UNIFORM background, not a white one: a rack or flat-lay shot on a plain pale wall floods cleanly
(it keeps the hanger and drops the wall), while a room scene with bedding and props does not — that one is `rect`
on a tight crop of ONE unit, because a whole-photo `rect` sticker carries the neighbouring unit and contradicts
the prompt's exactly-ONE lock. Judge from the background itself, not from "lifestyle vs packshot".
  **Test the cut before committing to it (free, seconds):** the helper lives in `presenter_fx.py`, NOT
  `autogfx.py` — `from presenter_fx import cut_layers`, then `rgb, alpha = cut_layers("<ref path>", 300, cut)`: the
  first argument is a FILE PATH (not a PIL image) and it returns an `(RGB, L alpha)` tuple. Count the alpha
  coverage of the result — the alpha band is 0–255, so divide by 255 before comparing to the thresholds below (a
  raw `np.array(a).mean()` of ~119 = 0.47 = flood WORKED). Only ~255 (= 1.00) means the background never flooded
  (glitter, star confetti, a busy pale-pink
  flat-lay), so `flood` ships a full photo tile: take `rect` on a tight crop of ONE product instead, or report the
  sticker left out. A white-background flat-lay whose tools leave gaps floods to ~0.5 — that low number is the
  flood WORKING (background gone, product kept), not a failure; only ~1.0 means no flood happened.
- `--product-sticker` = the board's cut-out as `image_stickers`, in the `--sticker-at` window (default: the last
  scene) where it fits biggest: on free wall, else beside a plausible face box, never on the face, the body under
  it, the product she holds, the pill/sub bands or the right rail.
- **`graphics_layer --check` (with `--report`) gates IMAGE stickers too, not just text:** it flags a sticker whose
  rect covers an `avoid` face rect ("image sticker … covers avoid-zone …", exit 2) and, from `report.json`, one
  crossing a burned `sub_rect` ("sits in the subtitle band"). Run `--check` BEFORE rendering and treat its rects
  as the truth — when it flags one, shift x/y by arithmetic on its printed boxes (sticker half-width =
  `(w_est+42)/2`, half-height = `(h+42)/2`, the cut-out canvas padding included) until both clear, then re-check;
  that is measurement, not a guessed coordinate. The old claim that check "gates TEXT elements only" is wrong —
  it is what let a face-covering sticker through when people skipped the check.
- **The product she holds is found by the ref's HUE** (`--product REF`, default the `--product-sticker` image; 5
  frames a window, every patch of that hue joined and padded for the black parts): decker-cordless-drill 2026-11-27
  put the cut-out ON the drill in his hand and `2 BATTERIES` across its body because the old saturation-110 colour
  blob caught only a few teal accents. A black / white / grey ref has no hue: `gfx` then reuses post's vision boxes
  (`report.json` `product_boxes`, 2026-11-30); with none, `skipped` says "product not located" — then look at the
  frame sheet for a cut-out or headline on the product yourself.
- **🧑 / ✋: the headline of the board is the headline of the clip** (12-25: air-mattress-pvc's was never drawn, moon-camp-chair and
  msi-rtx5070ti-ventus-hands got words Fix never saw). No headline on the board = no Thai headline in the clip: write it on the board.
  `deliver` refuses a board headline that is neither a headline nor a pill of the clip, and a Thai headline that is not on the board. No free spot at any
  moment: `HEADLINE_OK=1`, and the delivery message tells Fix it is missing.
- `--headline TEXT@T0-T1` (repeatable; ≥1.2 s and not starting in the last 1.5 s of the clip, `HEADLINE_TIME_OK=1` = Fix set the time) = a text the board promised, e.g. a pill `post_presenter` dropped off her
  face; size 58→46, y measured clear of faces, the product, live pills/subs (where `report.json` `sub_rects` says
  each sub is drawn) and the sticker, and clear of the chin / neck (0.3 × face height under the face box; hyundai-
  hand-saw 2026-12-08: SK5 BLADE sat on the collar right under the chin) — only when nothing else fits it goes
  there with a note `under the chin` (= PLACED, it ships). A ref with no hue (silver / black / white), a hue under
  half the ref (a blue grip on a silver tool) or a hue box in under half the frames gets the product boxes from one
  vision call (12-21 s); gfx.json keeps them as `product_boxes` and `graphics_layer --check` refuses a headline on
  them (adjwrench / hammer 12-16/17: the hue boxed only the grip and the headline sat across the silver head). An older report's
  `headlines` (a pill post could not draw) are added the same way. **`graphics_layer` aborts with `PLAN ERROR:
  headline … overlaps …` on TIME alone, before any layout test.** No link CTA as a headline (Fix 2026-12-04:
  `deliver` refuses link text anywhere in gfx.json).
- Anything printed `left out` stays out — tell Fix in the delivery line which promise did not fit. That bar is
  absolute for GEOMETRY (punch centre, sticker rect, hook card): never hand-guess a coordinate. A TEXT headline
  is the one exception, because `graphics_layer --check` itself asks for it ("… gfx.json has no headline for it
  — run `autogfx.py gfx` with this report, or place it by hand"): place it by hand from the recipe under
  Practical slots.

**Quote the opencv pin exactly once.** Inline it as `uv run --with 'opencv-python-headless<5' …` — a bare `<5` is parsed as input redirection by the shell, which then reports the swallowed `<` as `5: No such file or directory` for that argument (recognise it as the quoting, not a missing package, and re-quote inline rather than retyping the spec) — while inside the single-quoted `$R` assignment it stays unquoted, because double quotes there are handed to uv verbatim and uv rejects a quoted spec.

- About 20 s per call. Each prints the plan it wrote and a `skipped` list. On the real hatari shots its hook card
  and punch came within 10 px of the hand-made ones.
- **A skipped element is left out on purpose** (no face found, she leans into the camera, no free wall because the
  product fills the frame). Do not fill the gap with a guessed coordinate — but a skip whose reason is `no free wall`
  / an all-busy freerect still has the measured path in the all-busy recipe below (avoid boxes = measured, not
  guessed), so a board-promised vector sticker goes through that recipe FIRST and is reported as left out only when
  those boxes leave no legal spot (outside every face rect, out of the pill/sub bands). A clip with one sticker is fine. Judge emptiness from `gfx.json`'s own arrays
  (`stickers` / `image_stickers` / `headlines` non-empty = the plan is NOT empty), never from the stdout banner:
  `skipped` also lists the fallback placement it DID take (`product sticker T0-T1s h N (beside face)`) and prints
  `NO sticker on free wall` before that entry, so the banner reads as an empty plan while gfx.json holds the sticker —
  hand-adding an element there duplicates it. A `FORCED sticker` note = gfx found no free spot and put one sticker over the frame (may cover the product, never a face): keep it and go on — Fix 2026-12-15: overlap is fine there, never ask him about it. Only a genuinely empty `gfx.json` needs you: add ONE element by hand
  with step 0b's probe, because `deliver` refuses an empty plan. Minimal hand element (a vector sticker in the free left column, verified `layout OK`): read gfx.json, set `stickers` to `[{"kind":"sparkle","x":150,"y":300,"size":70,"start":0.5,"end":2.5,"anim":"twinkle"}]` (keys: kind, x, y, size, start, end, anim), write it back, then run `graphics_layer.py … --check` before the render. Keep x within the left column (x<300) when the face sits centre-frame; face on the left (x≈27–272): x≈620, y≈250, size 60 passed on a 720-wide clip. **`gfx` REWRITES gfx.json on every run, so an
  element you placed by hand is gone after the next `gfx`** — re-add it (and re-run `--check`) after every gfx
  re-run, not only after a post re-run. **When the free-rect map comes back all-busy (interiors — cars, dashboards: no wall to measure against) step 0b and `freerect` cannot place it either:** take coordinates from `report.json`'s avoid boxes — `graphics_layer --check` gates stickers only against faces it MEASURES and the `avoid` boxes, so a sticker outside every face rect passes; keep it out of the pill window and every sub — take those times and rects from `report.json` (`pills`, `sub_rects`), never the nominal y186–262 / y700–835 bands: post MOVES a sub off the product (a raised sub can sit near y590, above the nominal band), `--check` gates only IMAGE stickers against `sub_rects`, so a VECTOR sticker over a sub passes the check while covering it — and derive "near the product" from a strict-hue mask's densest-cluster centroid (measured, not guessed) — a black/white/grey ref has NO hue, so then the anchor is the product sticker's OWN rect already in gfx.json: keep the vector sticker ≥20 px outside it. An
  `image_stickers` entry also SLIDES UP 40 px at its `start` (the hook-overlay rule above), so a sticker placed just
  below an avoid box must clear the SLID union too — reserve that 40 px of headroom between the box's bottom and the
  sticker's top, or the start of its window lands on her.
- Add what the product needs on top (a callout on a close-up, a headline): keep the numbers already in the file.
- The gates after it are unchanged: `graphics_layer.py --check`, then ONE vision look at a frame sheet of the
  render (each sticker's start + 0.3 s). The check that the hook card is clear at both ends of its window is
  already inside `fx` (it probes 0–1.4, 0–2.0, 0–2.5, 0–3.0 s and keeps the last window that fits).
- Steps 0b, 1 and 3 below describe the same maths for the cases you place by hand.

### 0a. `scripts/detect_repeats.py scene_raw.mp4 --script prompt_sN.txt --cut sceneN_cut.mp4` (every raw scene, one at a time)
**Skip the run when the job JSON already has `gates.repeats` for that shot — `clipjob.py ready` runs exactly this detector on every 🧑 shot.** Read the verdict instead of paying a second whisper pass over every scene: `note: ""` = clean (use `shotK_raw.mp4`), `note: "ตัดคำซ้ำแล้ว: …"` = the `_cut.mp4` exists and is the file to feed step 1. Only run it yourself when a scene arrived outside `ready` (no gate in the JSON).
Run it as `uv run --with faster-whisper --with numpy python …`. It runs unprompted word-level ASR and looks for ADJACENT doubled phrases that the script does not contain twice.
- exit 3 = repeat found and cut (0 credits). Use `sceneN_cut.mp4` from here on and NAME the cut in the delivery (text + seconds removed).
- exit 0 = clean. Since 2026-11-30 it also reads a standalone `ๆ` whisper writes for a doubled phrase and re-reads every 4 s window on its own (a full pass collapsed both deli-trash-can repeats); `how` in the JSON says which signal fired. When Fix still hears one, re-probe the window he names (word-level, small model) before believing exit 0.
- Proven on ENFANT scene 2: it found `สเต็ปง่ายๆ` ×2, cut 5.792–6.458 (identical to the manual cut), and a re-probe of the cut file came back clean.
- It replaces the manual "unprompted ASR" gate in `presenter-post.md`.

### 0b. `scripts/layout_probe.py scene.mp4 --window S E [--window …] --product <crop.jpg>` (placement without vision rounds)
Run it as `uv run --with "opencv-python-headless<5" --with numpy python …`. **Pin <5: opencv 5 ships no Haar cascades.**

One JSON line per window:
- `face`: Haar union. Use it as the `avoid` rect — but that box is in RAW time: for `graphics_layer`'s `avoid` on the final `out.mp4`, re-probe there (step 3), because punch and xfade move it.
  - A `face` box in a scene that has NO face (hands-only close-up) is Haar firing on skin or a lit panel — keep it as `avoid` anyway: it marks the action area, and centred text landing on the hands reads as covering the subject just as a face hit does.
- `empty_left` / `empty_right`: the backdrop rect free in EVERY sampled frame, inside y 260–640.
- `overlay`: {x, y, h} for the product cutout, sized to its aspect. When `note` says the side is too small → skip or shorten that overlay.

It is CONSERVATIVE: the mottled wall makes it reserve more than vision does, e.g. h 94 where vision allowed ~240. When it says too small but you need the overlay, one vision read of that window may overrule it. Still vision-check one frame of the final render.

- **Sample only times strictly inside the scene**: keep the window END ~0.5 s under the duration (`--window 0 9.5` on a 10 s scene). A sample at or past the duration returns an empty frame and the run dies with `ValueError: cannot reshape array of size 0 into shape (1280,720,3)` — that is a window problem, not a broken video.
- **When it answers `no empty side big enough`, do not go hunting for the rect with vision reads.** Build the free-rect map instead (Lessons → *Free-rect map*); spend vision on checking the render, not on locating empty wall.

### 1. `scripts/presenter_fx.py scene_raw.mp4 fx.json scene_fx.mp4`
Run once per RAW scene, BEFORE post_presenter. It touches video only and copies audio, so duration, ASR and sub timing are unchanged.
- `hook_card` (`"mode": "overlay"`, ~1.4 s): a cut-out product sticker appears beside the presenter from frame 0. Dur: aim ≥3 s (a 1.2 s card reads as a flicker), but the last clean frame of the rect — the both-ends check above — is the hard cap.
- `punch`: snap zoom ≤1.15 on each new selling point. (cx,cy) = the face or the product in hand.
  - **Verify head clearance by measurement, not by a side-by-side read.** The decisive check counts a WIDE dark span (luminance < 90 over >60 % of the head columns) in rows 0–30 of a frame cropped straight from the OUTPUT at a punched time: zero dark rows = background above the head = CLEAR, a wide span = clipped — but scope the columns to the face
  box: a dark tree, doorway or jacket at the frame edge satisfies the same test over ITS columns and reports a
  clipped head that does not exist (0 hits inside the face's own x-range = CLEAR; a span outside it is background). A bare "topmost dark row" comparison false-OKs whenever the detector latches onto brows or a raised hand instead of the hair, and a vision read of a sheet reports `hair cut flat by the top edge` off the sheet's own black label bar — either way a false verdict costs a re-render of the scene, so pixels on the output frame decide it. **Run `facecheck.py` on that punched frame FIRST when the punch window is a product close-up:** with no head in frame the dark rows are the product or background filling the top of the frame, and the wide-dark-span test would otherwise report a clipped head that does not exist.
  - **Confirm the punch RENDERED by measurement, never from the frame sheet.** A ≤1.15 snap zoom is invisible at
    thumbnail scale, so the ONE vision read of the sheet reports `missing zoom` on a punch that shipped, and the
    false verdict costs a re-render of a correct scene. Compare the Haar face box from `layout_probe` at one time
    INSIDE the window against one just before it and one just after: ~6–12 % taller inside = it rendered; equal
    heights = it did not. That delta is the whole check.
  - **That comparison needs the SAME subject in all three windows — check the boxes before reading them.** When
    the punch sits on a hands close-up (the usual shape for a money-moment punch on a tool clip) there is no face
    there: the before window returns `null`, the inside window returns Haar unioning skin/action, and the after
    window returns a real face elsewhere in the frame, so the three heights describe different content and the
    delta proves nothing either way. Probe all three windows first; when they are not the same subject, take
    `presenter_fx`'s own `punch=N` line as the render confirmation, run head clearance only where a head is in
    frame (facecheck first, per the bullet above), and say in the delivery that the punch came from the FX plan
    rather than from a box comparison — never quote a `null`-vs-union-vs-face delta as evidence.
- `inserts` (`"mode": "overlay"`, 1.2–1.5 s): put one on a word that names the product or its label art.
  - Without `mode` you get the old full-screen card. Use that only to hide a seam or a looped phrase, because it hides the presenter.
- Source images must be CLEAN crops (no price/QR/claims, see `product-image-prep.md`), on a plain light background so the flood-fill cutout works. A game case / box cover crop takes `"cut": "rect"` instead (the whole crop is kept).
- Input is the step-0a output (`sceneN_cut.mp4` when a repeat was cut), so post_presenter aligns to the corrected audio.
- Overlay x/y/h come from step 0b's `overlay` field for that window — but fit them to the cutout's own canvas math BEFORE trusting that `h`: `cutout_png(h)` returns `w = round(src_aspect × h) + 42` by `h + 42` (21 px of outline padding per side), and the overlay then slides up 40 px at `t=start`. So the rect to verify is the UNION of the settled and the slid positions, its centre must satisfy `x0 ≥ empty_left` and `x0 + w ≤ 715` (the overlay never clamps, so a centre near the right edge clips the sticker's border off-frame), and `h ≤ empty_h − 42 − 40` — plus the WIDTH bound `h ≤ empty_w − 42`, which binds first for a square cutout (canvas `w = h + 42`): a 110 px-wide strip of wall caps `h` at 68 no matter how tall the rect is. Check that union on frames at BOTH ends of the window.
- **The probe's own `overlay.h` and `note` are NOT the verdict.** It can print `note: null` ("fits") while suggesting an `h` above the cap that this same rect allows — recompute the cap from `empty_*` with the math above and shrink its suggestion to fit; the canvas math wins.
- **Find the hook card's `dur` by probing successive windows, not by picking a duration.** The empty side shrinks as she moves, so run `--window 0 1.4 --window 0 2.0 --window 0 2.5` and take the LAST window whose rect still passes the cap: that window's end is the hard `dur` cap, and a card sized for the first window clips or covers her by its end.
- Keep every `punch` window OUT of the hook card's window: punch re-frames the base video while the composited sticker stays at fixed coordinates, so an overlap drags her arm under a sticker you already cleared.
- **Settle the whole `fx.json` before `post_presenter` runs.** A punch or hook card added later invalidates every face box, pill-clearance decision and sub timing the chain already measured — that is a full re-run of fx → post → gfx → graphics_layer, not an edit.
- **Settle the board's punches and its product sticker with `--punch-at` / `--product-sticker` (top of this file)
  BEFORE `post_presenter`.** A punch added after post re-runs fx → post (whisper) → gfx; a cut-out or punch
  the flags leave out is reported to Fix as not fitting, never placed by hand.
- **The board's `✂️ ตัดต่อ:` line (recipe, Fix 12-21) is the source of those flags:** `ซูมกระแทก … @T` = `--punch-at
  T-(T+2):face|product` (scene-local, out of the hook card), `สติกเกอร์ฟีเจอร์ @T` = `--product-sticker ref1.jpg --sticker-at
  T-(T+3)`, `pill เลข 1 / 2 / 3` = pills at the counted beats in `plan.json`. A trick the measures refuse goes on deliver
  `--notes` as not fitting.

### 2. `post_presenter.py`
Run it as `uv run --with numpy --with faster-whisper --with pillow --with pythainlp python …/post_presenter.py <plan> --workdir <wd> --out out.mp4`,
with each scene's `video` pointing at its `scene_fx.mp4` (PCM load needs numpy, sub timing needs faster-whisper,
sub line breaks need pythainlp — without it they cut inside words, `เป` / `็น`, 11-29..12-03; the script refuses).
- **Pill `start`/`end` are scene-local seconds you write into `plan.json` BEFORE this run — measure them with
  `scripts/pilltime.py`, never a hand-written ASR script** (12-01/12-02: 2-3 scratch ASR scripts per job, 4-5 min):
  `uv run --with faster-whisper --with numpy python S/pilltime.py <scene_fx.mp4> --shot <wd>/shotK.txt
  --pill "<EN pill>=<the Thai words she says for it>[|<latin alt>]" [--pill …] [--final]` — one whisper pass
  (post_presenter's own pipeline, heavylock), fuzzy match, prints every SEG line + each pill's `start`/`end`
  (word − 0.1 … word + 0.3) and, with `--final` (scene with the link line), `link_start` with the end already pulled
  back and `SHORT` when under 0.8 s. Key = the whole phrase the pill covers (one word → a short pill). `MISS` =
  read the SEG lines and add the heard spelling as `|alt` (ASR romanises loanwords: `โอเวอร์ไซส์` → `Oversize`).
  The prompted pass skips an opening it "already read" in the prompt, so pilltime re-reads a head before a first
  SEG past 1 s WITHOUT the prompt and prints it first (sweatpant-2 12-02: hook 0.20-2.64 back) — no hand probe.
  **The collapse can also land INSIDE a segment that still starts at 0** — one SEG spanning the whole scene that
  carries only the script's TAIL makes every key MISS and `with_head` never fires (its trigger is a first SEG
  past 1 s). Sanity-check before trusting: the SEGs' text must roughly cover the script — when it does not,
  re-run the same command with `--script " "` (neutral prompt) and take that read's windows; post's own ASR
  already falls back to unprompted timing on its own (it prints `timing from unprompted` when prompted CER is
  high), so only the pill windows are at stake.
  Copy its numbers into `plan.json`; post's own ASR times the SUBS only.
- **Pills `1` / `2` / `3` sit on the spoken หนึ่ง / สอง / สาม by themselves** (12-24, `countcue.py`, note `count pill … moved`): give the
  order, not the second.
- **When her face fills the pill band post DROPPED the pill and says so** (`put that word in gfx.json as a
  headline`) — take that path: a headline can use the face_bottom → sub_top gap (Practical slots), a pill never can.
  **When EVERY pill on the shot was dropped, no pill ever shows, so the pill band y186–262 is free for the whole
  clip: put the dropped words THERE first** (y192, sized so `bottom ≤ face_top − 1`), not in the face_bottom →
  sub_top strip, which is centred at x360 and usually lands on the product she holds. Reuse `pilltime`'s measured
  `start`/`end` as the headline windows — those are the seconds the word is really on screen — and give two
  dropped words NON-OVERLAPPING windows at the same y, or `--check` refuses the time+rect collision.
  `autogfx gfx` may still print `no y clear of her face and the pill/sub bands` there: place it by hand from the
  `avoid` boxes and `--check` it — the check gates only face + pill/sub bands, not the product.
- **Put `"product": "<a ref that exists>"` in plan.json on the FIRST run** (default = `ref1.jpg` next to the
  plan; when the workdir holds only the intake copies, name one of those — `img1.jpg`). Without it
  post prints `NOTE: subtitles not checked against the product`, never moves a sub off the product she holds, and
  fixing that later costs a second whisper pass over the whole scene.
- The plan path is opened from the process CWD, NOT from `--workdir` (which only sets where the scene
  `video` paths and the outputs resolve): pass the plan ABSOLUTE, or `cd` into the workdir first — a bare
  `plan.json` dies with `FileNotFoundError` before any work runs.
- **plan.json keys are exactly: `scenes[]` with `video` (the `scene_fx.mp4`), `script`, optional `pills[]` (`text`, `start`, `end`); top-level `trim` (`"auto"`), `product`.** Any other key (`file`, `out`, `report`) is ignored silently and the run then reads no script or pills; `--out` and `--workdir` are CLI flags, not plan keys. The shell command needs the pin quoted: `uv run --with 'opencv-python-headless<5'` — a bare `<5` redirects stdin and kills the run before python starts.
- Read the FLAG lines and `report.json`.

### 3. `scripts/graphics_layer.py out.mp4 gfx.json final.mp4 --report report.json`
Run `--check` first. Exit 2 = a layout violation; fix the plan before rendering.

Elements:
- `headlines`: Thai, ≤2 lines.
  - Styles: `pop|stamp|bounce|wipe` (rotate them across clips).
  - `hl` = the keyword highlighted in pink.
- `stickers`: ASS vector shapes `sparkle|heart|arrow|check|ring|star|burst`.
  - Animations: `pop|twinkle|bounce`.
  - `gfx` CHOOSES the kind for each window (there is no flag for it): when the BOARD named one (sparkle), edit
    `kind`/`anim` in gfx.json to match — that is style, not geometry, so the tool's coordinates stay put and
    `--check` (which gates only text elements) is unaffected.
- `callouts`: ring on a product part + leader line + EN label.
  - The label is ≤2 words, ASCII, nothing money-shaped.
- `badges`: ①②③ feature numbers.
- `endcard` (`x` = card centre): the product card drops in on the last beat. No arrow by default (the point-down
  arrow read as "link below"; Fix 2026-12-04 ruled out every link CTA).
  - Skip it when the presenter already holds the product at the end: two bottles on screen read as redundant clutter.
- `cover`: a twinkle sparkle over Flow's lower-right sparkle mark. **Prove the mark exists before placing it:** Flow's overlay is static, so tile the SAME corner crop from 4 frames far apart in one sheet — a real mark sits at identical coordinates in all four while scene content moves. Shifting coordinates across reads, or NONE in all four, mean no mark: drop the `cover` element (`gfx_elements` does not count it, so the plan still passes `deliver`) instead of sparkling a guessed coordinate.
- `avoid`: the presenter face box.
  - **Probe it on `out.mp4` itself, in final-clip time** (`layout_probe out.mp4 --window S E …`, one window per gfx span): step 0b's boxes are RAW-scene coordinates, and `punch` zoom plus the xfade shift every face rect — carrying a raw box over (even + the scene's global start) lands the headline on her cheek. Fall back to a vision read only when the probe finds no face.
  - Flow presenters sit centre-frame, so headlines at the old default y=300 land on the face.
- Auto SFX: pop/twinkle at each element plus a whoosh on the endcard.
  - Mixed at gain 0.35 under a limiter at 0.63 (AAC overshoot otherwise lands the max at exactly −3.0 dB).

### 3b. Cover (every clip, every mode)
The poster template and nothing else: `references/poster-cover.md` → `S/make_poster_cover.py <workdir>/cover_spec.json
--out <workdir>/cover.jpg`. `deliver` refuses any other picture (a clip frame, box art, a re-saved poster).

### 4. Check and send
0. **Single-scene presenter run, the minimal order that passes all gates:** `autogfx.py fx` (needs `--product` and `--hook` for ref1) → `presenter_fx.py raw.mp4 fx1.json scene_fx.mp4` → `plan.json` (`scenes[{video,script}]`, `trim: auto`, `product`) → `post_presenter.py` → `autogfx.py gfx` → hand-add one sticker if gfx.json is empty → `graphics_layer.py … --check` → render → cover spec (`make_poster_cover.py`) → `cover_check.py` run with `uv run --no-project --with rapidocr-onnxruntime --with pillow --with numpy` (plain `python3` lacks rapidocr and dies with ModuleNotFoundError) → `clipjob.py deliver`. A pill is optional; a board pill whose word the VO never says is a text the viewer will not hear — put it on the cover or a sticker instead.
   Exact calls (al14 12-14; each `uv run --with 'opencv-python-headless<5' --with numpy [--with pillow] python`): `autogfx.py fx raw.mp4 --out fx1.json --hook --product ref1.jpg`;
   `presenter_fx.py raw.mp4 fx1.json scene_fx.mp4` (`PUNCH CUT` = move the punch); plan.json `{"scenes":[{"video":"scene_fx.mp4","script":"<approved VO>"}],"trim":"auto","product":"ref1.jpg"}`
   (the key is `script`, a `prompt` key is ignored); `post_presenter.py <abs plan.json> --workdir <wd> --out out.mp4`; `autogfx.py gfx out.mp4 --report report.json --out gfx.json --fx1 fx1.json
   --product-sticker ref1.jpg --sticker-cut flood`; `graphics_layer.py out.mp4 gfx.json final.mp4 --report report.json --check`, then without `--check`. A vision FLAG on text ON the product's
   screen is its own wallpaper: judge the subs from `subs.ass`, not from that read.
1. **Do NOT pre-run `verify-clip.py`** — `clipjob.py deliver` runs it; "byte-identical" there = a clip delivered or
   downloaded before (your own copy of this final does not count since 12-24). The QC
   that belongs here is `sub_linecheck` (1b) and the frame sheet (2–3).
1b. `uv run --with pillow python /opt/data/skills/gameplay-clips/scripts/sub_linecheck.py <workdir>` (`fonts/`
   is already populated once `post_presenter` has run — it copies the skill's own font files into `<workdir>/fonts`
   itself, so do NOT pre-create that directory with symlinks to those same files: the copy then dies with
   `SameFileError`; drop your symlinks and let post_presenter write them): the per-event band count is deterministic, while vision OCR misreads small Thai and will invent a "truncated" subtitle that is not there — never clear a sub defect from a vision read alone. When it reports `bands=1 want=2`, settle it without OCR — `scripts/sub_bandprobe.py <final.mp4> <mid-times…>` (`uv run --with numpy --with pillow …`, pass a PASSING event's mid-time in the same run as the control) does the whole probe below and prints the zero-ink rows that prove two lines; by hand: crop the sub area at the event's mid-time (`-vf crop=720:340:0:580`) and count lit-row clusters of the subtitle FILL colour only (mask R≈255, G≈214, B≈102 with a TIGHT tolerance plus yellow dominance `(g−b)>70 and (r−b)>90`, rows with >4 px lit): two base-glyph clusters split by zero-ink rows = two lines = false fail — count only sustained clusters
(~≥10 lit rows): a 1–3 row stray between the two tall ones is a tone mark or a descender, not a third line. A loose tolerance (±70 per channel) also matches skin and wall, so every row in the band reads lit, the two lines merge into one continuous cluster, and the check reports exactly the genuine-looking single-line defect it was meant to disprove — tighten the mask and find the zero-ink gap instead of trusting the merged result.
   **The shipped probe can BE that loose mask:** `sub_bandprobe` joins clusters across a small gap, so a genuine
   two-line sub with tight line spacing (a 4–5 row zero-ink run) comes back as ONE sustained cluster and reads like a
   real defect. Before believing a single cluster, re-profile that same frame with a stricter fill predicate
   (`r>230 and g>170 and (g−b)>85` — rejects skin and wall) and compare the clusters' x-extents against the script:
   two clusters of clearly different widths that each match one of the script's two lines = two lines = false fail.
   The REVERSE case (`bands=2 want=1`, an EXTRA band) settles the same way and its `x=` runs name it first: one
   full-width run beside a run only a few px wide (a tone mark, a descender, a sticker edge) is a stray, not a
   line — then one sustained fill-colour row cluster = one line = false fail.
   A sub `post_presenter` MOVED off the product is read at its own height since 2026-11-30 (it used to fail
   `bands=0 want=N` at the fixed band).
   **Fastest settle for ANY bands mismatch: run the same probe at a PASSING event of the same clip** (its mid-time)
   and compare the yellow-fill band structure — two bands with the same spacing there = the FAIL event is a false
   fail. The control proves the tolerance against THIS clip's wall, skin and uniform, which no fixed tolerance can:
   even ±40 per channel matches a tan backdrop, so a standalone mask counts background rows as glyph rows.
2. Make a frame sheet at each element's start + 0.3 s.
   **An element the sheet cannot make out is settled by a WINDOW DIFFERENTIAL, not a zoom read:** sample the
   element's own rect at one time INSIDE its window and one time just OUTSIDE it — content present inside and
   absent outside (or the reverse) proves it rendered, in one PIL pass over two ffmpeg frames. **Name the
   element's ACTUAL rendered colour in the sheet question: a vector sticker defaults to `color: yellow`
   (`sticker_ev`), so a question that pre-describes it as white makes the reader answer about a sticker that
   does not exist and report your own yellow shape as "not the sticker". When the read comes back ambiguous
   anyway, the differential settles it free — count that hue over the element's rect at one time inside its
   window and one outside (yellow: `r>190 and g>160 and b<130 and (r−b)>90`); a spike inside only = rendered.**
   The zoom read is
   for what pixels cannot answer (is that cut-out the RIGHT product, is a face under it), so spend it only when
   the differential is inconclusive.
3. Vision-check the sheet:
   - every element is present;
   - Thai marks are stacked;
   - nothing covers the face;
   - no price.
   **A read that reports price/currency/discount — or ANY stray word — inside or beside the burned Thai subs is
   unproven, not a defect:** at sub size vision invents plausible Thai (it has read an approved script line as
   `ราคาเพียง … บาท`, and a two-word sub as a different phrase entirely), so settle CONTENT free before any
   re-render or panic — the `subs.ass` event text is the authority for what SHIPS, but it is DERIVED from the
   script through `thainum.display_numbers`, so diff it against the plan's script first (`presenter-post.md` →
   Run gate) before calling a read wrong; rapidocr on a FULL frame at that time covers Latin/digits (its Thai misses stylised glyphs, but an absent price
   there is a real absence). Proof that a reported word IS the sub: its OCR box lands on that event's `report.json`
   `sub_rect`. Only those two can produce a hit; the sheet remains the check for presence and position.
4. Send.

## Layout rules (enforced by `graphics_layer.py --check`)
Text-bearing elements are the headline, callout labels and badges.
- They stay inside x80–592 / y192–832.
- They may not collide with each other in time + rect.
- With `--report`:
  - they stay out of the pill band y186–262 while a pill shows;
  - they stay out of the sub band y700–835 while a sub shows.
- They stay off `avoid` zones.
- **Off her face, measured on the clip (2026-12-08):** `--check` with a post_presenter `--report` runs pillclear's face boxes
  on the input video (every 0.25 s) and refuses any headline, callout, badge, image sticker or endcard whose rect covers
  ≥15 % of a found face in ≥2 samples (`LAYOUT: … covers the presenter's face at T s`). `avoid` zones stay — they
  catch what Haar misses. No uv/cv2 = it prints `face check not run` and the frame-sheet look is the only face
  check. `FACE_OK=1` only for a frame Fix okayed.
- **A headline never repeats the sub showing with it (2026-12-08, clip-coppexton-disc `ตัดเนียนไม่แตก`):**
  headline text contained in the concurrent sub (or the sub in it, spaces/`\N` ignored) is refused by
  `--check` and by `autogfx.py --headline`. A headline adds a point the voice does not say, or one keyword
  the sub does not show.
- **Compute a headline's rect before running `--check`.** `text_rect()` takes `y` as the box TOP and returns `h = lines*size + 12`, width = longest line as libass draws it (`asssize.py`: Fontsize is the cell height, Itim draws at 0.83 em) + 12, centred at x360 — so a face-avoid hit is nearly always the second line or those 12 px of padding, not a bad placement: drop to one line, shrink `size`, or lift `y` until `bottom < face_top`. A headline may sit inside the pill band (y186–262) **only while no pill shows at that time**, so timing it to end before the first pill is the cheapest way to buy the space above her head.
- A callout's leader LINE may not cross the sub band while a sub shows. Product parts below y≈700 (label art at the bottle base) cannot take a callout, so point at the pump or cap instead.

Practical slots:
- Headline at y≈200–260, but only while NO pill shows. Otherwise put it beside the head at size 46–50.
- **When pills + subs saturate the timeline (one 10 s scene, 4 pills, subs edge-to-edge), y≈200–260 and
  "beside the head" are both unusable** — the headline is centred at x360, so there is no side column — and
  the only slot left is face_bottom → sub_top: take `face` from step 0b and the first sub start from
  `report.json`, set `y = face_bottom + ~20` with `bottom < sub_top` (face bottom 525 + subs from 700 →
  y 545, size 42, 2 lines ≈ 121 px). It lands on the product she holds, which is allowed: only `avoid`
  (the face) is hard.
  Legal, but DROP the headline instead when what she holds IS the identity art (a game case's cover): centred
  text over it hides the exact thing the shot exists to show. Ship callout + stickers + pills + subs, and say in
  the delivery that no headline slot survived.
- **`--check` prints a text element's ACTUAL rect — read it and shift, don't re-guess.** A callout label is
  CENTRED on (lx, ly) with width ≈ its own text (~240 px for a 2-word label), so a 2-word label needs
  lx ≥ ~201 to stay inside x80 and ly ≥ face_bottom + ~10 to clear `avoid`; the printed rect is the answer,
  not a second vision ask.
- **A scene's single sub-free gap hosts ONE text element.** A headline in the `face_bottom → sub_top` strip and a callout label in the same strip collide in time + rect. Put the callout on the product close-up (the ring is that moment's job) and give the headline to another scene or drop it — two text elements cannot share the gap.
- Callout labels go beside the product.
- Badges go in the left column, x≈120.
- **When `autogfx gfx` drops a headline with `no y clear of her face and the pill/sub bands` — routine on a
  10 s close-up, where Haar unions cover the whole frame — FIRST re-run `gfx` with the same
  `--headline "TEXT@T0-T1"` on a TIGHTER window: the drop is usually the SPAN (a wide window unions several
  face boxes, and the tool only tries sizes 58/52/46), while the beat's own few seconds often has a legal y.
  The re-run rewrites gfx.json deterministically from the same report/fx1, so every other element comes back
  where it was. Only when that retry also prints `no y clear` place it by hand from boxes already on disk:**
  (`autogfx place_headline` tries ONLY sizes 58/52/46, so any gap under 72 px drops the headline even though
  42 fits — computing the size here is why this recipe exists, not a fallback for a broken tool.)
  1. Use the `avoid` rects gfx.json carries for that span. `--check` enforces THOSE (unions over ~2.4 s spans),
     not the tighter boxes a fresh `layout_probe --window` returns — they are a superset of her real face, so
     clearing them clears reality; a fine probe is only for confirming the strip is genuinely empty of her.
  2. `gap = sub_top − face_bottom`, where **`sub_top` is the MEASURED top of the sub showing in that window —
     `report.json` `sub_rects`, not the nominal band** (700/832 are fallbacks only when no rect exists; `--check`
     compares against the measured rect, where a two-line sub sits at 687 or 745). One line needs
     `h = size*1.3 + 12`, so 46 needs 72 px of gap, 40 needs 64, 30 needs 51. Take the largest size that fits
     with `y = face_bottom + 2` — the `+ 2` counts against the gap, so size 46 needs 74 px of measured gap — and
     require     `bottom ≤ sub_top`. A gap under ~51 px fits only a SMALLER size — the ladder does not stop at 30:
     `h = 1.3·size + 12` still holds below it, so a 47 px gap takes size 25 at `y = face_bottom + 2`
     (44.5 + 2 ≤ sub_top). Step the size down towards 25 before giving up; only a gap that cannot hold size 25
     falls back to the
     pill band (y192–262) **only while no pill shows in that window** — and size it against that span's face_TOP
     with the same formula, `bottom = y + 1.3·size + 12 ≤ face_top − 1`: y192 against a face top near 257 leaves
     size 40, which is exactly why `autogfx`'s 58/52/46 all drop there while a hand edit lands. When two
     headlines both need that band
     stagger their windows in time instead of stacking them at one `y`. A band with no legal y at all still drops
     the headline — but only AFTER searching the REST of the same final shot: a closing headline belongs to the SHOT, not the
     beat, so a close-up tail with no legal y can still host it in an earlier span of that same shot. Take the span
     whose avoid face_TOP leaves a pill-band y (y192 with `bottom = y + 1.3·size + 12 ≤ face_top − 1`) and end the
     window BEFORE the next pill starts, then place it by hand there and `--check` it. Moving it into an earlier
     SHOT changes what it closes; dropping it does not — say so in the delivery only when no span of the last shot works.
  3. Keep the whole window inside ONE avoid span — a window straddling two spans inherits the taller box.
  4. Still bound by the two rules above: never centred over the identity art she holds, and only one text
     element in a gap. Then `--check`, render, and confirm on the frame sheet as usual.

## Fonts
- **Fredoka-SemiBold.ttf is a VARIABLE font, and libass cannot select it from fontsdir.** fontselect falls back to DejaVuSans, so labels come out in a plain system font.
- Use `gameplay-clips/fonts/FredokaSB-Static.ttf` instead: a static wght=600 instance, family `FredokaSB`, made with fontTools `varLib.instancer`.
  - In any ASS style, set `Fontname=FredokaSB, Bold=0`.
  - drawtext pills (`fontfile=`) are unaffected.
- To verify a font, run `ffmpeg -v verbose ... -vf ass=... -f null - 2>&1 | grep fontselect`. It must name the intended font, not DejaVu/Liberation.

## Hard rules that still apply
- No price, currency or discount, spoken or on screen.
- Efficacy or kill-rate claims (e.g. "กินแล้วตายทั้งรัง", "ออกฤทธิ์แบบโดมิโน") stay out of the voiceover, graphics and subs unless Fix supplies a source that backs them.
- Shopee-safe layout, no shop name or watermark, EN pills/labels ≤2 words, no link CTA (Fix 2026-12-04).

## Still not built
- Explainer scenes (mechanism diagrams, cross-sections) as separate Flow scenes. Each one costs credits and needs the review gate.

## Lessons
- **post_presenter.py drops a short Thai phrase when it sits between two short gaps** (FLAG: `script phrase ... SKIPPED`, and its subtitle line is missing from `subs.ass`). Spaces in the `script` string are phrase breaks, so a 2–3-word phrase flanked by short pauses becomes its own event and gets rejected. Fix: remove the space inside that phrase in the plan's `script` (merging it with its neighbour), re-run post_presenter, then grep `subs.ass` to confirm the phrase now has its own event. Read every FLAG line before sending.
  **A NUMBER-only phrase (`9`, `20`) is the hard case: merge it with the FOLLOWING phrase, never the previous
  one.** Its digit is folded into the previous phrase's ASR window, so the number's own slot has no voiced audio
  and the phrase is SKIPPED — and `glue_numbers` only glues a number phrase that was NOT skipped, so the auto-glue
  never fires. Merging left (`กันสนิม 9` → `กันสนิม9`) raises the previous phrase's char count past the 0.06 s-per-char
  skip threshold and flips THAT phrase to skipped — a bigger loss than the one you started with. Merge right
  (`9 ถึง` → `9ถึง`): the phrase then matches on `ถึง`'s characters, comes back `partial` (the sub still shows the
  full text), and the digit stays on screen.
- **A Flow thumbnail is a poor check.** Scene 1's first frame showed no bottle while later frames did. Download the 720p file and check frames before judging a scene.
- **Judge a rendered product's TITLE from one full-resolution frame, never from a contact-sheet tile.** At
  thumbnail scale vision substitutes the nearest real product name for a stylised printed title — a fictional
  sequel reads as the real game it continues — and acting on that false verdict costs a paid regen of a shot
  that was correct. Sheets are for presence and position; identity is one full-frame read.
- **Chaining two scenes:**
  - Upload the last frame as an ingredient, attach it, and say "start exactly on the attached image" in scene 2.
  - The chip shows no filename, so verify it from the thumbnail.
- **Never guess coordinates.** Guessed coordinates put headlines on faces and rings on empty space.
  - Faces and empty sides come from `layout_probe.py`.
  - A callout TARGET (pump, cap, label part) still needs a point on the real frame at the element's time — but **budget exactly ONE coordinate ask** (gridded frame, cyan lines every 100 px, labels carrying parent-frame coords). To cover several points inside that one ask (a callout target AND a CTA-hand sticker), `vstack` the frames into a single image with the grid and y-labels drawn per panel — each panel's labels restart from its own top — and name the panels A/B in the question: multiple points, one round. Vision replying with prose instead of numbers happens often enough that a second rephrasing burns the run: when the answer carries no `(x,y)`, drop the geometry-dependent element (callout ring, endcard) and keep headlines + stickers + pills + subs. **And REJECT any coordinate that falls outside the 720×1280 frame** — a box edge past x720 or a point at x850 means the read invented geometry, which is the prose failure in numeric clothing: drop the element rather than trusting a number that cannot exist. That is still a complete graphics pass; a ring on a guessed point is a defect Fix sends back.
  - **When the only legal text slot is a strip that may hold the product (face_bottom → sub_top), fold the
    PROPOSED TEXT BOX into that same coordinate ask:** one gridded frame question then returns the product's
    bbox AND a YES/NO for the box, so the drop decision costs no extra round. A box whose rect lands on the
    product is a DROP, never a placement — centred text over the screen or cover hides the very thing the shot
    exists to show — and the ladder ends on the board-promised vector sticker (which keeps the plan non-empty
    for `deliver`), with the text promise named in the delivery.
  - **Consult `report.json`'s sub timeline BEFORE spending the ask:** a callout target below the sub band (y > 835) can only show its leader line in a sub-free gap, so when the beat it labels sits inside a long sub the element never renders — drop it from the plan first, or the one ask is spent on a dead element.
- **Free-rect map — the fallback when `layout_probe` reports `no empty side big enough`.** Sample 6–7 frames across the scene (`ffmpeg -ss <t> -i <scene> -frames:v 1 -f rawvideo -pix_fmt rgb24 -`, 720×1280), take each frame's wall as the median of the outermost 8 px of the left and right edge columns over rows 100–1200, mark a 20×20 cell busy when the median per-pixel `|px − wall|` summed over RGB exceeds ~26, and print the grid as ASCII with x labelled every 100 px (`.` <20 free, `:` <45, `*` <90, `#` busy). The largest `.`/`:` block that lies outside y186–262 and y700–835 is your overlay/insert rect — then vision-check one frame of the render as usual. The recipe is implemented as `scripts/freerect.py` — `uv run --with numpy python <skill>/scripts/freerect.py <scene.mp4> <t1,t2,…>` prints this grid directly (`.` free, `#` busy; numpy is not in the `execute_code` kernel). Freerect also shows wall the probe structurally cannot see: `layout_probe` scans side columns only inside y260–640, so free space above her head (rows 0–200) appears only here — check the hair at the frame edge before using a top strip.
- **The `--report` timeline moves when a scene's trim changes** (e.g. hook overlay → `trim: 0`). Re-read `report.json` pills/subs and shift every gfx time after each post_presenter re-run, before `--check`.
- **Close-up product shots (no face) are the slot for the headline and callout.** On presenter shots the face takes the centre column, and the pill and sub bands take the top and bottom.
