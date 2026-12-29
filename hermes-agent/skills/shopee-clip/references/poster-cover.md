# Poster cover — the posting cover of EVERY clip (Fix 2026-11-17)

Fix: "แนวนี้โอเคเลยเอาแบบนี้ หลังจากนี้ gen ปกแบบนี้ให้ทุกคลิปเลยนะ" (approved mock: message 11667). It is the
only file `clipjob.py deliver --cover` takes, in every mode (🧑 📦 ✋ 🎬 games and
product films): the script marks its JPG and `deliver` refuses a JPG without the mark or one made in another job's
workdir (12-06..13: 11 of 75 covers were a bare frame, the old frame + pill, or box art; Fix 2026-12-13:
"บางทีเหมือนแค่ cap คลิปไม่เป็น template"). Pass the script's own file: a resize / re-save drops the mark. `deliver` sends it to Fix and to the Secretary chat as before. The in-clip case sticker of a 🎬 clip is a
separate feature and stays.

```
uv run --with pillow python /opt/data/skills/shopee-clip/scripts/make_poster_cover.py <workdir>/cover_spec.json --out <workdir>/cover.jpg
```

Minimum spec: `{"hero": "hero.jpg", "title": ["<what it is>", "<the benefit>"], "sub": "<short>", "chips": ["…", "…"],
"theme": "auto"}`. All keys and limits are in the script docstring. It costs no Flow credit: every picture already exists in the workdir.

## Where each part comes from

| Part | Source | Never |
|---|---|---|
| `hero` | A frame of a RAW shot (`shotK` file in the job, before subs/pills) where the product is large and sharp; 🎬: a clean trailer frame (no caption, no pill, no case sticker) or key art. No product-alone frame (presenter holds it all clip long) → the frame where the product is biggest (`hero_pick.py --times …`) | `out.mp4` / the final (burned text: `deliver` reads the hero's origin off the cover and refuses it), a frame with a Flow defect on the product; the listing's picture (`ref1.jpg`, `img2.jpg`) while the clip has a raw shot: `deliver` refuses it since 12-28 (five covers of 12-27 were the shop's ad with our title on it) |
| `title` | Line 1 = what it is (Thai product name, short; a game: its title). Line 2 = the one benefit the clip sells, from the voiceover | A claim the listing, the board and the VO do not make (เงียบ, กันน้ำ, ทน …: `deliver` refuses it since 12-25) |
| `sub`, `chips`, `badge` | Listing / intake sheet / the approved storyboard, in Thai, 2–4 words each. A game: platform, edition, genre, what you do in it | Price, discount, "ซื้อ 1 แถม 1", coupon, % — the script refuses them; invented specs; a property the listing does not say (`deliver` holds the cover to title + picture, not to the board: `claimrule.py`) |
| `circles` (0–3 detail slots) | **First choice: a listing / official detail photo that literally shows the label** (a strap close-up, the dial, the feature screen on the wrist) — they are 800–3800 px and sharp. A raw frame only for the product in use, and only when the detail is big in it. 🎬: the case front as `"shape": "card"` (whole case, never a circle) + a gameplay frame. Fewer good pictures = fewer slots; the hero grows | A crop of a 720p Flow frame smaller than the circle (the script refuses it: upscaled = mush), a crop where the labelled thing is not the main subject, a store logo / promo badge / price / QR |
| `theme` | `auto` (hue of the hero). Name one when auto picks a muddy colour or the brand colour is obvious | — |

## The presenter's whole face (Fix 2026-12-13: "ปกอยากให้เห็นหน้าเต็ม")

14 of 64 posters cut the head at the eyes or the forehead: detail slots squeezed the hero to ~820×500 and the crop did
not know where the face was. The script now finds the face on the hero and keeps the whole head in the picture.

- The hero of a 🧑 clip is the full raw frame (`hero_pick.py --out`): no `hero_box`. A box that cuts the head is refused.
- With a face on the hero, detail slots are small insets in its bottom corners, max 2. A third one is refused: drop
  the weakest. Their labels fit ~270 px. An inset that would touch the face is refused too.
- `head fills the hero` = the frame is a face close-up: pick a moment where head and product both show.
- The printed `head` is the box it kept. `head: null` on a 🧑 cover = no face found (turned away, hidden by the
  product): look at the cover, and take another frame when the head is cut. `"hero_face": "none"` only when the hit is
  not a face (a palm, a print).

## Detail slots — the rules that failed (Fix 2026-11-18)

Three covers shipped with slots that said nothing: D2 "สายถัก" / "มุมข้าง" were 170–200 px crops of 720p frames blown
up to a 244 px circle (mush), GT6 "แผนที่สนามกอล์ฟ" showed a wrist at an angle with no map, the Lego case art went in
a circle and lost its top and bottom. The workdirs already held the right pictures (`huawei-watch-d-2-blue-straps.jpg`,
`off6_golf.jpg`, `off5_dial.png`). The script now refuses the first and third kind; the second only the check catches.

- **A slot proves its label at thumbnail size.** The label names ONE thing and that thing fills the slot: box tight
  around it (the golf map: the watch face, not the forearm). Can't find a picture that shows it → drop the slot, or
  turn the claim into a chip.
- **Clean picture, wrong label → re-label it, don't re-crop it.** A slot picture that is sharp, whole and on-topic for
  the clip but shows something else than the label (an exploration frame carrying a combat label) is fixed by writing
  the label for what it ACTUALLY shows, taken from the VO / listing vocabulary — one rebuild, no new picture, no
  vision round. Re-crop or drop only when the picture shows nothing labelable (blur, background, cut-off part).
- **`circle`** = square-ish close-up (box w/h 0.8–1.25) with at least as many pixels as the circle shows (1 slot 340,
  2 slots 320, 3 slots 244 px). Exit 1 `too small` → a bigger box or a listing photo; exit 1 `square-ish` → a square box
  or `card`.
  **A product narrower than the floor itself (a tube, pen, wand — content width under the floor after the trim)
  can never fill a circle on ANY photo of it:** a wider box only adds background the script trims away, so every
  attempt exits `square-ish`/`too small` forever — skip the slot (hero-only cover, 0 vision) or show the whole
  product as `card` instead of spending enlarge rounds.
- **`card`** = the whole picture at its own aspect: a game case, a pack, a box, a wide side profile. Nothing is cut.
- **When a component probe of the packshot comes back every part at ratio ≈0.7 or ≈2.0 and the small parts sit
  under the circle floor, stop cropping and use ONE `card` slot holding the whole clean render** — no square box
  survives the white-trim there, so every circle attempt exits `square-ish`/`too small` and the enlarged box just
  re-includes its neighbour. A card of the whole set still proves a label like "หูฟัง เคส ตัวรับ", which is what
  the slot exists to show; probe the components first (one PIL pass) so the decision costs no vision round.
- White / black padding is trimmed off every picture by the script (listing photos, `cover_crop.jpg`).
- **Label words come from the listing or the VO**, 2–4 words; a label longer than the slot fails instead of shrinking.
- "Hero and circles must not contradict": that means the same variant (colour, dial, case). An official photo of the
  same variant next to a Flow hero is fine — it is the sharp picture, not a contradiction.

## Steps

**Vision budget: 1 call per cover with detail slots, 0 for a hero-only cover** (🎬 +1 pick; +1 only for a crop box no probe can place), +1 re-check after a fix (2026-11-19..22: 47 cover calls /
~99 min for 11 covers — per-slot pre-checks and repeated cover reads).

1. **🧑 / 📦 / ✋ hero by measurement — `/opt/data/skills/shopee-clip/scripts/hero_pick.py`, no vision call** (2026-11-23: the grid pick was the day's slowest
   vision read — 390 s, 420 s timeout, 420 s timeout — to choose one letter):
   `uv run --with numpy --with pillow python /opt/data/skills/shopee-clip/scripts/hero_pick.py <raw shot> --times 0.8,1.2,1.6
   --out hero.jpg [--sheet cand.jpg]` — `--times` takes ONE comma-separated argument holding the product-forward
   moments the frame check named; a 📝 run has no frame check, so take them from the board's own beats (the hook
   beat plus the beat where she lifts or shows the product) — 3 moments, ~1 per beat. Space-separated values die in argparse with `unrecognized arguments` → sharpest frame wins, a tie (within 85 %) goes to
   the LOWEST skin share (less face, more product); dark / white-flash frames never win. On 11-23 data it chose
   chihuahua 3.2 s (= the shipped hero) and pepita 5.5 s (the sharp back print, shipped 2.5 s = her face + small
   front print). `hero_pick` takes a VIDEO (`trailer.mp4` or the raw shot `.mp4`) plus `--times`, never an extracted PNG frame: a PNG exits 2 with `unreadable` and reads as a broken file. `hero_pick` takes ONE source: on a multi-shot clip run it once per raw shot with that shot's own
   product-forward `--times`, then take the best row across the runs under the same rule (sharpness first; ties
   within 85 % → lowest skin share). Detail slots come from listing / official photos first (no read needed); a crop box INSIDE a photo
   comes from the pixel probe in `frame-check.md` → Locating a crop before cutting. Only when a slot has no listing
   photo and no probe can place it: ONE vision call on one sheet for that box. No per-slot pre-check call: step 3's
   sheet checks the hero and every slot at once.
   🎬 keeps ONE vision pick** on a sheet of the used segs' windows.py `tiles` (text-free by construction):
   sharpness favours crisp detail over the whole product on a trailer (tinzshop-zelda 11-23: the script chose a dock
   close-up at 39.67 s, the right hero was the whole console at 34.5 s; with no `--times` it chose the legal card).
   🎬 cover = 2 calls (pick + check). **A 🎬 pick may be 0 calls when the job already holds the information:** take
   the moment from a window whose tile sheet THIS job read earlier (subject and text-freedom are then known), and
   measure sharpness only across that window's own frames for the exact crop — the semantic choice comes from the
   read verdict, sharpness only breaks a tie inside it. Never a blind sharpness search over the whole source: that is
   exactly the failure above. Add the pick call only when no window of the chosen hero was ever read, and keep the
   step-3b rule for slots untouched.
2. Write `cover_spec.json`, run the script. Exit 1 names the element that does not fit or the refused word: shorten that
   text and rerun. Nothing is clipped silently.
3. **`cover_check.py cover_spec.json` — pixels, no vision** (huawei / ps5 11-23: the check_sheet read timed out at
   420 s): `uv run -q --with rapidocr-onnxruntime --with 'opencv-python-headless<5' --with numpy --with pillow python
   /opt/data/skills/shopee-clip/scripts/cover_check.py cover_spec.json`. OCR of the hero + every slot picture (a
   currency sign, `6,990.-`, `-30%`, SALE / CODE / ส่งฟรี … = hit; a product screen's `97%` / `10:08` passes), a QR
   that DECODES (a Flow-drawn screen code does not), a typed character with no glyph (tofu). Exit 1 = fix the named
   picture (crop / another frame) and rebuild. `--qr-ok "<what>"` only for the product's own screen. It reads Latin
   and digits; Thai promo text in a picture is the photo gate's job (`product-image-prep.md`), before the cover.
3b. **Vision only for detail slots: ONE call on `check_sheet` with `ask_vision`** (null for a hero-only cover = no
   call). **Skip the call when the slot's picture was already vision-verified in THIS job after its final edit (the photo gate or the cover-crop pick read that exact file): the answer is known — cite the earlier verdict and spend the budget where no verdict exists. The call exists to catch a WRONG picture, not to re-see the same bytes.** Each answer must name its `slot_labels` thing (same order) without being told the label, and no store
   logo / watermark. A vague answer ("a wrist", "a dark room", "unclear") = wrong picture or loose box: fix that
   slot, rebuild, ONE re-check; still failing = drop the slot. Thai spelling is NOT read back (vision garbles Thai;
   the script draws the spec strings verbatim). **A timed-out read is not re-sent as is:** drop to the slot tiles
   alone (`vprep.py`, ≤1600 px) — still the same one call of the budget.
4. Pass `cover.jpg` to `clipjob.py deliver --cover`.

## Traps

- **The spec key is `title` (a list of 1–2 strings), not `headline`:** any other value dies with `title needs 1 or 2 lines`
  even when the text is fine. Read the docstring keys before writing the spec.
- **`cover_check.py` needs its own `uv run` line (step 3); plain `python3` dies on `rapidocr_onnxruntime` and the pixel
  pass never runs.** A skipped check is not a passed check: say so in the delivery note when it did not run.
- **Raqm:** the script stops when Pillow has no Raqm. Run it in the container with `uv run --with pillow`.
- **The banned-word regex matches Thai SUBSTRINGS:** `ลด` inside `เวิลด์` trips `REFUSED … contains price/discount
  wording` on a title like `โอเพนเวิลด์สุดอิสระ`. Reword the spec (e.g. `เปิดเมืองอิสระเต็มที่`) — never edit the
  script's `BANNED` list to let a word through. Franchise and product names count too: `เซลด้า` contains `ลด`, so
  write those in Latin (`ลาย Zelda ลิมิเต็ด`). English claim words trip it too: `Alcohol Free` / `PEG-Free` in a
  badge refuses as price wording because `Free` reads as free-gift pricing — write the claim in Thai
  (`ไม่มีแอลกอฮอล์`): same meaning, gate passes, and never edit `BANNED`.
- **Zoomed band crops use scale expressions, not percentages:** `scale=150%` fails with `Error initializing
  filters` (the graph never builds, so it reads as a broken filter chain) — write `scale=iw*3/2:ih*3/2`
  (2× = `iw*2:ih*2`).
- **A circle exit-1 `too small` is fixed by a BIGGER box on the same photo, not a new photo** — the box vision
  reads off the grid is often a tight bbox of the part; pad it outward toward the whole product view until the
  crop is ≥ the circle's pixel floor (2 slots = 320 px), then re-run. **Do not iterate to reach that: measure
  first, in ONE PIL pass over 3–4 candidate regions** — for each, print the region's non-white content bbox
  (exactly what the script trims before it measures), that bbox's w/h ratio and its min side, then pick the
  region whose content fills the box (the trim is a no-op), whose min side clears the floor and whose ratio sits
  in 0.8–1.25; the first `make_poster_cover` run then exits 0 with no enlarge round and no vision call. While
  picking, keep the labelled detail OFF the box edge: a circle masks the square's corners, so a detail flush
  against the top edge reads clipped even though the box passed every check.
- **On a white (or black) background photo the circle box must hug the PRODUCT's own bbox, not the square you
  eyeballed around it** — the script trims that uniform padding BEFORE measuring w/h, so a visually square box
  on white comes back non-square after the trim and exits 1 `square-ish` (340×340 → 250×326 on a packshot).
  Derive the box from the non-white pixel bbox (step 1 → `frame-check.md` → Locating a crop), so the trim has
  nothing to remove and the aspect you measured is the aspect the script measures.
- **Listing photos are promo collages** (official-store logo, "ซื้อ 1 แถม 1" circle, size banner). Crop inside the clean
  part of the product or use a raw frame instead.
- **The product Flow drew may differ from the listing** (label art, colour). Hero and slots must show the same variant:
  when Flow's variant differs, take every picture from the clip, or every picture from the listing.
- A 16:9 trailer frame is cover-fitted: set `hero_focus` so the subject survives, and avoid frames with a large HUD.
- **A raw frame whose product fills the frame gets cropped by the card to the product's middle** and then fails the
  step-3 "whole product" check. When every raw frame is a close-up, take the hero from the clean official packshot
  (`HERO_OK=1` at `deliver`, and say so in `--notes`) and centre it with `hero_focus`.
- **Product film shot in macro (every trailer frame is a close-up of one part) → skip the 🎬 frame pick and build the
  hero from the RGBA cutout composited on a plate, first try:** cover-fit into the tall hero box crops a landscape
  packshot to its middle too, so both the picked frame and the packshot fail the whole-product check (each failure
  = a rebuild + a +1 vision re-check). Instead: PIL-composite the brand-DAM product cutout (already RGBA,
  already vision-verified as whole) onto a canvas of the hero box's own aspect (e.g. 941×1000) with a brand-colour
  gradient, save as `hero.jpg`, no `hero_box`/`hero_focus` needed — cover-fit then has nothing left to cut.
  **Sizing the plate without reading the layout:** the hero box width is fixed at `PW − 2·PAD` = 820 px and its
  height is `hero_bot − hero_top` (≥420; ~1100–1200 with a 2-line title + sub and no circles), so a ~900×1230
  portrait canvas with the product centred and ~10 % margin on every side leaves `cover_fit` nothing to crop.
  **No brand RGBA render? Flood-fill the buyer's own studio photo into an RGBA cutout first** (product-image-prep
  → the cutout recipe) and plate that instead — a hero with no detail slots makes step 3b a no-op, so the whole
  cover is settled by `cover_check.py`'s pixel pass.
- **An accepted Flow defect ON the product never goes on the cover**: take a moment where that part is hidden or the
  product looks right. The cover is the first thing a viewer sees.
- **One sender:** `deliver` sends the cover itself. Never pre-send it with `send_photo.py` (Fix gets it twice).
- **`box` lives in the coordinate space of the file named in the same `image`** — a box read off the full frame
  exits `box … is outside the <W>x<H> image` once `image` already points at the pre-cropped file. Pass EITHER the
  full frame plus its `box`, OR the pre-cropped file with no `box` (used whole); mixing the two halves from
  different coordinate spaces costs a whole rebuild round.
