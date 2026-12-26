# Product-image prep — turning Fix's screenshots into a clean ingredient

**The picture never stops a job (Fix 2026-12-14: "บางทีรูปผมหาได้แค่นี้แต่ไม่ยอมให้ไปต่อ").** Pick the picture that shows the
product best, run `clipjob.py photo <job> --use <img>` and go on to the board. It paints out the price badges OCR can read
(not ฿ or Thai alone: crop such a badge off when one cut does it, else leave it), writes
`ref1.jpg`, and gives the one 📎 line for the board (ad card / small picture). Text, logo, badge, model or hand left in the
picture: the prompt gets a line saying those graphics are not part of the product (`shots` adds it); the board never says a label was
removed unless a pixel step removed it. Never ask for a cleaner
photo and never wait for one; a better one he sends later replaces it (`photo --use` again).
Ask him only when no picture shows the product, it shows a different product / variant than the order, or a real child
is on it in every picture (a child's pixels never go to Flow):
`clipjob.py photo <job> --none "<what is missing>"`, then one `clarify`. The gateway refuses the question without it.
One photo of the product alone beats an ad card; an ad card beats a tiny crop. A person's face in it: crop the face out when
the product survives whole; when Flow refuses the picture, take the next best one.
**A Flow error the moment a shot is submitted (unproven cause, deli-battery-1216 12-16).** A "creation failed" toast, nothing generated, credits returned, twice, with the prompt cleaned in between; the job was cancelled before a cropped ref was tried, so the card is a suspect, not a finding: an ad card with promo copy, or a crop still carrying a logo or badge, has been refused on submit. Fix: crop the bare product out of the card (no printed copy inside the crop, verified with free OCR), `clipjob.py photo <job> --use <crop>`, then re-send that shot with `clipjob.py pack <job> --shot K` after the spec rebuild. Before blaming the prompt, check that the failed submit carried this reference. Do not re-send the unchanged card.
**Keep the model code in the spec consistent with the picture.** When the order's model code differs from the printed label (CR2032 vs CR2025), the spec and the picture must match the model Fix picked, and a changed model means a fresh board confirmation before paying for a generation.

**Everything below is craft for a better cutout or sticker, for when one command does it; it is not a gate.** Where it
says a check failed: take the best candidate and go on. No clean cutout = no sticker.

Fix's screenshot is always the primary ingredient (the Shopee listing itself is WAF-blocked), and he usually sends the SHOP'S AD GRAPHIC: a composed promo image with the product plus Thai promo copy, discount/coupon banners, a CTA button, a shop logo and sometimes a Yen/Baht figure on a card preview. Sometimes it is instead a plain product PHOTO pasted inside a listing frame — the promo lives in the frame's white margin, not the photo — and that shape has its own fast locator (step 2a). The no-price HARD RULE applies to the PIXELS you attach, not only to the voiceover — but the answer is to salvage the image, not to skip it, because a clip with no product shot is worse than no clip.

**Decision before any salvage — vision-read the source once, then branch.** ONE read on the FULL image asking for every readable text plus any price / currency / discount / coupon / QR / shop wordmark. Any of those present → run the salvage recipe below. NONE present → attach the ORIGINAL file un-cropped: the no-price rule bans price / promo / wordmark TEXT, not ad layout, and cropping a clean ad only throws away product context (branding, spec badges, feature icons) the model can use as reference. Name the branch in the delivery — which file was attached, and that the source was checked clean.

**Photo gate — free probes first, ONE vision read (keem-herm-loud-800a 2026-11-27):** the job's vision budget
also has to cover post, so settle text with OCR + pixel probes first — free — and spend ONE vision read
on the decisive question (does the whole product fit inside the largest text-free rect?).
**The intake sheet's own "no text / clean" prose does NOT clear a source: run free OCR over every `img<n>.jpg`
yourself before accepting one AS IS.** A sheet read describes what is salient at thumbnail scale — dashed grey
dimension leader lines and small `76cm` labels are exactly the low-contrast annotation it skips, while OCR returns
them with boxes in seconds at zero budget cost; a source called clean on the sheet then reaches the ref carrying
spec numbers the no-size rule bans.
**The inverse settles it too: when a vision verdict CLAIMS a Latin/digit mark or watermark that free OCR cannot
find, OCR wins** — re-run OCR on that exact region, upscaled 2–3× and autocontrasted, and when those passes
return nothing the claim is unconfirmed: close the gate on the measured verdicts, keep the crop, and let the
prompt's standing ignore-text line (added beside the ON-SCREEN TEXT block) carry the residual risk.
**Never apply that to THAI copy: rapidocr under-returns Thai badly** — an ad with a Thai header plus four Thai
labels came back with ONE garbled fragment, and a green Thai banner went unreturned entirely — so a quiet OCR
is NOT evidence against a vision verdict that names Thai wording. Settle Thai text by a row/column glyph probe
of that band over a flat background, or by one listing read, never by OCR silence.
Never spend a third vision check chasing a mark measurement cannot see; the remaining slots belong to the post
frame sheet and the cover.
the product is source-limited: use the best partial crop or the whole card (`photo --use`), never another candidate sheet.

**A shop's graphic overlay on an otherwise clean product photo (brand wordmark bar, mascot, logo lock-up) is NOT a gate failure** — the gate bans price / promo / rating / UI / people, and a brand mark on the brand's own product photo is context the model can use. Do not spend the 2-check budget cropping it away and do not ask Fix about it: (1) `md5sum img* ref*` in the workdir first — a ref whose hash equals its img is an un-cropped copy, so no salvage has happened yet and you are deciding fresh; (2) ask for the overlay's position as FRACTIONS of the frame IN THE SAME first vision call as the verdict, so crop candidates are designed before the last check; (3) when the report shows the product spanning the overlay's rows, every crop that loses the overlay also loses product — attach the original and add one line to the Flow prompt (`the reference images carry graphic overlays at the bottom: ignore them completely and reproduce no logo, cartoon or text from them`) beside the standing ON-SCREEN TEXT block, which is what actually stops Flow drawing it. A price is painted out by `clipjob.py photo`.

## Time budget — 2 vision checks per reference (Fix 2026-11-12)
A vision call takes 20–150 s here. One job spent 55 min on ~14 crop → check rounds for a single reference
(anttermite, 2026-11-12). So:
- Make ALL candidate crops first (different sources / margins), paste them on ONE sheet with a big label per
  tile (PIL, labels from code), and ask vision once: which tiles are free of text / price / UI / people and
  show the whole product.
- **Size every sheet for the call: ≤ ~1100 px on its long side.** A sheet that outlives the call's timeout costs
  the check anyway and buys nothing — downscale the SAME sheet and re-ask the same `question=` once, rather than
  splitting it into two reads that each spend a check.
- **When NO tile of the intake sheet is clean as-is, run the brand lookup BEFORE building the first crop sheet**
  (one `web_search` for the brand's official store + the root `products.json` curl in "official brand renders"
  below). The trigger is the sheet's verdict — every tile carries text / promo / hands / UI — NOT the phrase
  "composed ad graphic": a sheet whose prose merely says "not clean" for each tile is the same signal, and
  reading it narrowly is what sends you cutting blind candidates first. A clean official packshot makes the whole
  salvage unnecessary, and two failed crop sheets are exactly the point at which the brand site gets tried anyway
  — spend the search first. The one check a pre-lookup crop sheet buys is the proof that cropping is hopeless,
  and the sheet already gave you that.
  **Key the `products.json` title grep on the model code in the ORDER** (`T27`, `K30`), not on the product
  noun — the brand's own title carries the code, so one root curl returns that model's whole gallery. Then ONE
  sheet read (per-tile identity match + text + people, and it names the clean picks) plus free OCR on the exact
  files you attach closes the gate for those tiles, and the crop round is skipped entirely (both crop checks
  saved). A miss on the code is not a dead end: widen to the product noun before falling back to crops.
- **The verdict call must carry the answer slot: `vision_analyze` takes `question=`, not `prompt=`.** An
  ignored argument comes back as an unsolicited description instead of the verdict you asked for, and the round
  trip still burns one of the two checks — write the whole numbered question into `question=` the first time.
- Use pixel probes (recipe below), not vision, to find edges and to confirm a fix.
- A second sheet is allowed after fixing what the first check named. A defect that measurement can settle (banner
  text above the product → tighter rect, then OCR; a badge on a flat face → the paint recipe below, then a
  residual-hue scan) may close with those free verdicts instead of that sheet — ONE measured pass; the people/UI
  question still stands on the source's own vision read. Then STOP: both checks spent, or the measured pass's free
  verdicts not all clean → the next action is `clipjob.py photo <job> --use <best candidate>`, no more pixel work on that
  image (cal-d-protein 2026-11-25: 2.5 h of hand probes painting out an ×2 badge).
  (The zoom reads in "Review-screenshot salvage" count against this budget.)
- **When the first sheet comes back ALL-failing (every crop still carries text), cut nothing blind again —
  run one LOCATOR read first.** Overlay a labelled 10 % grid on the SOURCES (one sheet, labels drawn in
  code) and ask only WHERE things are, in each tile's own percent coordinates: the box covering every
  non-photographic element (text / banner / icon / inset) and the box of the complete product. Cut the next
  candidates from those boxes, padding away from the text side — vision draws these boxes SMALL, so expect
  to keep only the tiles whose text sits entirely along one edge, and name the ones you drop. The budget
  counts CANDIDATE verdicts (sheets you ask "is this clean?"); a locator asks only for positions, so it may
  sit once between the two sheets — but it never replaces the second verdict. **On a composed ad whose layout no
  probe resolves (copy zones and product interleaved), run that locator read BEFORE the first sheet instead of
  after it:** its boxes design the candidates, so the first sheet usually passes and the second verdict stays in
  reserve for the hero crop.

## Lifestyle photos — a styled room is a valid reference
Shop photos often show the product set up in a real room: a clothes rack holding clothes and a bag, a shelf with jars, a desk with a lamp. When the photo has no text/UI/people, it passes the photo gate AS IS. Do not refuse it, do not ask Fix for a plain-background photo, and do not try to cut the product out (thin white frames on a pale wall do not survive a cutout, and the props show what the product is for). (2026-11-10: a clothes rack in a bedroom was refused as "not product-only" and stalled the order.)
- The ~1000 px floor in `house-rules.md` is for ad screenshots where the product is a small part of the frame. A lifestyle photo where the product fills most of the frame is fine at Shopee's usual ~750–800 px.
- Attach the whole photo. Crop only when a test shot shows the model merging an edge object (bed, vase) into the product.
- In the clip prompt, name the product precisely ("the white clothes rack with a wheeled basket") and list the props as allowed set dressing that is NOT part of the product ("clothes, bag and baskets are styling, not included"). This replaces the single-product stray-prop line in `templates/clip-prompt.md` for this case.
- The risk is the structure warping, not the background: keep the product static, use a slow push-in or pan, and have the presenter stand beside it and point. No rolling the product and no handling the items on it.
- Narration and pills talk about the product only. Never imply the props come with it.

## Use-context gate for review and listing screenshots
A crop from a buyer's review photo or a listing thumbnail often shows the product as shipped: loose parts, a tray on cardboard, the item unassembled beside its screws. That crop is not a valid shelf, rack or appliance reference, because the model then invents the installed form. Before offering any such crop as the reference, vision-read it once and require that the product appears assembled and in its use context (on or beside the appliance it is meant for). When only loose-part crops exist, say so in the question to Fix, with the options (wait for a clean installed photo, or accept the structure risk), and spend no credits until he picks.

### Review-screenshot salvage — strip the UI band first
A review post (buyer photo + comment UI) is often the only photo of the exact product Fix has. Salvage it in two stages:
1. **Cut the screenshot's UI out before touching the product.** Ask ONE layout read with bounds as FRACTIONS of the image (0.0–1.0), never pixel coordinates: vision's pixel answers come back in whatever canvas it assumed and two reads disagree by tens of px, while fractions are scale-free and self-consistent. Crop the PHOTO band out first, so the @handle, star row, price bar and avatar are outside your working rect from then on and can no longer ride into any later crop.
2. **Adjudicate hands and cut edges with targeted zoom reads, not hue probes.** On warm-lit photos every skin predicate also matches the beige background and the product's own orange label art, so a skin-count probe finds "fingers" on label graphics and misses pale skin. Settle "is a hand in the crop / is the base cut" with ONE zoom read of that zone (tile several suspect zones into one sheet if there are several), and take the product's top/bottom from row profiles instead: count near-white pixels per row across the product's x-range — the first and last row with a real count are the nozzle top and the base bottom. Vision's completeness verdicts flip between runs; the row count does not.
3. A sliver of finger at one corner is accepted: record it in the storyboard (drift check before the next shot's submit) and in the delivery.

## Product worn by a person — cut the design out instead of asking for a new photo
A photo of the product ON someone (a tee on a model, a bag on a shoulder) fails the photo gate as a whole, but
the element the clip is about (a back print, a chest graphic) is often croppable with NO person in it. Try that
BEFORE asking Fix for a product-only photo or demoting the element to a prompt description: a measured crop keeps
the design identity a text description cannot. The whole photo still ships nothing — only the person-free crop
does (same rule as the child-in-composite case in step 5).
**Apparel first: the annotated size-chart photo usually hides the only person-free view.** When every photo
shows the garment on a model, the size-chart / spec image (measurement text + numbered markers) almost always
embeds a flat-lay of the whole set beside or below the model — THAT inset is the reference; the model photos
feed the storyboard only, and no torso crop of a worn garment is person-free. Locate it with a free
colour-classified row/column map (~32 px cells: white / navy / skin classes, printed per image) before spending
any read — the inset shows as one solid product-hue block on plain background while the model shows as mixed
skin+garment cells; the measurement text lives in a band BELOW the flat-lay, so a crop ending above that band
excludes the numbers. The candidate verdict read then settles it as usual (person-free, whole garments, no text).
1. ONE locator read: overlay a labelled 10 % grid on the source and ask for the design's box in FRACTIONS plus
   the boxes of every head / arm / hand, and whether any skin or hair sits inside the design box. A locator sits
   between the two verdict sheets and does not count against them.
2. Cut the candidates with padding, tile them on ONE sheet, and spend verdict check #1 there: readable text, any
   price / UI, any human part, and whether the whole design sits inside with margin.
3. Settle what that check names with PIXELS, not a third sheet:
   - "design cut off" → count dark ink (`max(rgb)<110`) in a 6–8 px band on all four sides of the crop; zero on
     every side means the design is inside. Vision over-estimates a design's extent by ~10–15 px, so take its
     true edge from a per-column ink profile (the last column holding real ink), not from its box.
   - "skin / hair in frame" → paint a skin-fraction map of the crop (16×16) and read WHERE the hits cluster.
     Hits INSIDE the design are the product's own warm art (a yellow beak, an orange foot) or the beige backdrop:
     they never reach zero and are not a defect. Hits in a border band are the body — shrink only that edge, in
     ~0.4 %-of-frame steps, until a 10–16 px band on all four sides measures zero while the design box stays
     inside. The skin predicate is a LOCATOR for the body, never the cleanliness verdict; that is what the
     zoom-read rule under "Review-screenshot salvage" is for.
4. If a real doubt survives (a hand that could sit anywhere in the crop), spend verdict check #2 on ONE read of
   the FINAL crops — not on another candidate sheet — and never a third sheet: after it, either ship the measured
   crop and say in the delivery that it was verified by measurement.
5. Attach the person-free crop (LANCZOS-upscale a small one per "Small-source crops"), drop the whole photo, and
   name both in the delivery: the source was worn by a model, the person was removed by measurement.
   **Fold the winner's countable identity features into THAT verdict question** (piece count, collar/closure type,
   button count, trim positions): the candidate sheet is where you learn which tile becomes ref1, so its answer
   must also carry the storyboard's 🔎 identity line — a winner whose features went unasked costs a separate
   identity read after the board, which is exactly the slot the photo-gate cap protects.

## Two-sided apparel — settle which side each photo shows before writing the prompt
A printed garment's identity is PER SIDE (front and back carry different artwork), so a prompt that puts the back
print on the front ships a wrong product that no frame check can un-fail. Settle it in the SAME intake/photo-gate
read — it costs no extra vision round when folded into the question you already ask:
- **When Fix STATES the unseen side in the order ("ด้านหลังไม่มีลาย"), that is authoritative:** no locator read
  needed — write both sides verbatim into the prompt's product-identity block (front artwork, back plain) and
  still require the turn-around beat for the side no photo shows.
- **NO photo shows the unseen side and Fix did not state it, yet the order asks for the turn-around ("หมุนตัวให้ดู
  ด้านหลัง"):** name the assumed back on the board's ⚠️ line BEFORE he approves — write the assumption into the
  prompt's identity block (e.g. plain back, no print) and give the route to correct it ("ถ้าด้านหลังมีลาย/กระเป๋า
  บอกก่อน gen") — and keep the turn-around beat. An assumed side that reaches a paid gen unspoken is a
  wrong-product defect no frame check can un-fail; his approval tap on the ⚠️ line is what turns the assumption
  into his call instead of a silent invention.
- The cue that works: the neck label is sewn into the inside BACK, so a folded tee showing its label through the
  open collar is the FRONT view; a hanging shot with no collar label and one large centred graphic is usually the
  BACK. Confirm against any worn photo (whichever side the person is showing).
- Then name each side's artwork verbatim in the prompt (exact words, layout) and require a beat that shows the
  OTHER side — without a turn-around beat half the product never reaches camera, which is the defect the
  storyboard gate exists to catch.

## A printed game case nobody can read — settle identity by COVER ART
Moved to `references/cover-art-identity.md` (this file hit the 100 K cap): cover-art matching for printed artwork,
plus how to pull the official key art out of a console storefront's own HTML.

## Salvage recipe — locate, cut, verify by pixel probes
1. Copy the cache image into a scratch dir under a descriptive filename and `ffprobe` it for WxH (the picker lists by filename, so make it descriptive).
2. **Locate the product, trying in this order — stop at the first that returns numbers:**
   a00. **A promo disc on the box ("x2", a sale sticker) → `box_crop.py` lists it per candidate (`badges`, tile
   label `+badge`); a 1-px screenshot border no longer stretches every candidate to the full image height
   (cal-d-protein-1mo 2026-11-25: 3 h of hand probes).** A `+badge` crop: re-run with
   `--paint-badge` (inpaints just the discs crossing a candidate's edge, never the box's own printed art; flat
   faces only); a badge that stays is fine (`photo --use`). No question, no hand painting.
   a0. **Boxed product (game case, retail box, device with a straight outline) → `scripts/box_crop.py` FIRST** (2026-11-23): `mkdir -p <out-dir>` first — the script saves into `--out-dir` without creating it and dies with `FileNotFoundError` AFTER it has already found the candidates. Then `uv run --with opencv-python-headless --with numpy --with pillow --with rapidocr-onnxruntime python /opt/data/skills/shopee-clip/scripts/box_crop.py img1.jpg --out-dir <workdir>` → `box_C1..Cn.jpg` + ONE `box_crop_sheet.jpg` (send its `ask_vision`; that is the crop budget's first check) + OCR text per candidate (a shop wordmark in `text` = that tile is out). **The script writes FIXED output names (`box_C1.jpg`, `box_crop_sheet.jpg`)**, so a second source run into the same `--out-dir` overwrites the first source's candidates — copy or rename the outputs between sources (or use a per-source out-dir); a lost candidate can be re-cut from the `rect` the run printed. It finds rectangles by contour and pushes each side to the farthest full straight edge, so a case whose coloured header sits on a same-colour banner is still whole (oblivion 11-22: art 143,162 → case 143,57, the crop Hermes reached with four hand probes). **A collage / how-to sheet / catalog page (a photo above numbered step tiles, panels on white) → the same command:** with no rectangle it splits the page at its uniform gutters (`"src": "panel"`, margins trimmed to 12 px) — ps2-hdd-175 11-24: ~15 scratch pixel probes and 50 min found the photo panel this does in one call. No candidate / `NONE` → the steps below.
   a. **Frame scan — run this FIRST whenever the screenshot is a product PHOTO pasted into an ad frame** (a Shopee/Amazon listing shot: photo rectangle surrounded by a white margin that carries the price tag, the QR code and any promo strip). Run it only on that shape: on a COMPOSED ad (product on a gradient with copy flanking it) every column comes back non-white, the "largest run" spans the whole canvas and the result means *skip to (b)* — it is never a crop. The ad elements then live entirely OUTSIDE the photo, so you do not need the product's bbox at all — you need the PHOTO's. Scan for pure white (`r>248 and g>248 and b>246`) per row and per column, take the largest contiguous non-white run on each axis, and crop to that rectangle: one cut removes price + QR together. Verify by an edge test, not vision: count white pixels along all four crop edges and require 0 — a nonzero bottom edge means you are still inside the frame's margin (the frame can end mid-row, so re-scan the exact boundary row rather than nudging by eye). Deterministic, no vision round-trip, and it beats asking where the product is when the whole problem is where the FRAME is.
   a2. **Brightness-step profile — the first choice whenever the product is ONE solid object sitting on a busy, textured or DIAGONAL-WAVE background** (no white frame to scan for, and the product's hue is shared with the ad art so 2c's mask covers the canvas). No colour predicate at all: sample the MEAN brightness of every column over a y-slice safely inside the product's vertical span (`colmean(x, y0, y1)`), then the mean of every row over an x-slice inside its horizontal span. Background columns/rows read a steady plateau; the product's first column/row steps by hundreds. Print the profile every ~4 px to find the band, then re-scan that band at 1 px for the edge. This found all four edges of a game case on a red/white diagonal-wave ad in one pass with zero vision round-trips — it needs no reference column, no hue and no prior bbox, which is why it beats 2c (hue-dependent) and the per-row reference sampling in the gradient section (which needs a known-empty column).
   - **Sanity-check the result against the product's known proportions before cropping.** A retail case, box or book has a stable aspect ratio (a Switch case is nominally ~0.61 w/h, but an ad-composited or perspective render measures 0.58–0.61). Divide measured width by measured height — anything in 0.55–0.62 is independent confirmation that all four edges were found, and only a way-off ratio means one edge is still background (re-scan that axis rather than trusting the jump you saw). Do not re-scan a box that already passed the edge-touch test just because it lands a few percent under the nominal ratio.
   - **A narrow strip whose brightness is CONSTANT across every height while the background beyond it changes is the product's drop shadow, not the product.** Sample the strip at 2–3 y positions: a real part of the object co-varies with the scene lighting and with the object's own edge; a shadow reads the same ~10-value band top to bottom with whatever background lies behind it (white at the top of the ad, dark at the bottom). Crop flush at the object's own edge and exclude the strip — including it puts a dark bar down one side of every frame the clip renders from it. Conversely, when the object's own bottom rim differs from the background but the background row-matches across the full canvas width, that rim IS the object: end the crop on it.
   b. ONE `vision_analyze` on the FULL original asking for `left_x, top_y, right_x, bottom_y` of just the product, with the image's WxH stated in the question. **Stating the size does NOT pin the canvas — the model answers in a size it assumes (it reported 1000×999 for a 950×950 ad even with the size in the prompt), so divide every returned coordinate by `assumed_width / ffprobe_width` before cutting; an unscaled bbox is off by ~5 % and clips the product's edge.** This used to work reliably; the model now OFTEN ignores the format and answers with a prose description of the ad instead. If you get prose rather than four integers, do not re-ask — go to (c). **A MAP question elicits locations better than a BBOX question does:** asking it to map EVERY element (product, every readable text with its approximate location, QR code, shop wordmark, regional badge) returns a located table even when "give me four integers" comes back as prose — and the product's bbox then falls out by difference, because the price / QR / logo zones it names are exactly the zones your crop must exclude. Feed that table into (e)'s profile refinement; never treat it as a measured edge.
   - **Even after the ratio-scaling above, treat the bbox as approximate by a few–tens of px per edge and pad the cut OUTWARD when the ad elements sit far from the product.** Vision placed a box's bottom edge ~50 px above its real one on a 950² ad even with its own dimension claim accounted for, so a cut flush to the estimate clips the very edges the four-edges gate then rejects. With ±15–20 px of margin outside the estimate there is nothing for the extra band to leak in, and the existing strict four-edges verification converges in one round — no pixel probe needed. Reserve flush/tight cuts for ads whose promo elements hug the product, where (e)'s profile is still the measured edge.
   c. **Hue mask in PIL** — mask pixels of the product's own colour and take the bbox of that mask, but ONLY when that hue is absent from the ad's art: a bright-yellow vehicle on a red/white ad masks cleanly, while a red box on a red/coupon ad (see Dead ends) masks the whole canvas. Count masked pixels per row and per column, then take the contiguous band holding ≥ ~12 % of the peak on each axis (thin same-hue strays — text strokes, logos — fall outside the band) and join gaps ≤ 3 px. **Pad that band out hard**: the mask covers only the coloured bodywork, so the real product (black wheels, seat, mirrors) is far larger — expect to roughly double the band's span before it contains the whole object.
   d. Otherwise crop by position (hero product off-centre, promo copy left, CTA strip bottom) and let the verification below converge.
   e. **Refine the resulting box with column/row profiles before trusting it — this applies to a vision bbox too, even when vision answered with four integers.** A guessed bbox is not a measured edge. For x across each of its side margins, over the box's y-range, count dark pixels (`max(rgb)<90`) and ad-red pixels (`r>170, g<70, b<70`) per column: background columns read ~0 dark while the product's first column jumps by hundreds; the same profile run per row finds the top and bottom. Crop just INSIDE the jump — losing a few px of product beats letting a sliver of ad margin ride along the edge (a red stripe 5 px wide on the left edge is the ad's banner still in frame, and only this profile shows it). One pass converts a plausible bbox into a clean one; no vision round-trip needed.
   f. **A thin run of content that connects down into the product's body from well above it is a PART of the product (a spray lance, an antenna, a carrying handle, a strap), not ad art — take the crop's TOP from that run's start, not from the body's bbox.** The body's row profile begins hundreds of rows below it, so a cut at the body's top amputates the part and the model then invents its own. Probe the column window ABOVE the body for a dark run, then settle what it is in the SAME numbered verdict read as the candidate sheet ("is that rod part of the product or an ad graphic?") — identification and cleanliness come back from one check instead of costing one each.
   The same run BELOW the body is the trap on a listing card: a band under the product that LOOKS like the spec table or a second panel is often the product's own extension (an unrolled blade, a lanyard, a hook, a cable), and a row profile that "goes quiet" at the body's last row then reads as where the product ends. Never take the crop's bottom from that row — put the band in the SAME verdict read ("is this band part of the product, or is it the table below it?") and cut it only when the read says table (the table's own numbers must leave the ref anyway, so the two answers agree); when it is the product, the crop keeps it and the model no longer invents the missing part.
3. **Verify with pixel probes first; treat vision prose as corroboration.** `vision_analyze` frequently ignores "answer tersely / binary only" and returns a full description, so do not spend rounds forcing a yes/no — measure instead, in pure PIL (about a second on a 950² image):
   - *Edge-touch test*: count product-hue and dark pixels touching each of the four frame edges. A nonzero count on an edge means the product is cut there (e.g. right edge 207 px → the tail ran out of frame); top/bottom/left at 0 means those sides are clear. **Take that count with a darkness threshold (`min(rgb) < 215`), never a loose "anything not near-white" predicate:** JPEG noise and the product's soft drop shadow live in the 216–235 range, so a loose edge count returns hundreds of hits along a correctly flush edge and reads a good cut as still-cut — when the loose count is high but the ≤215 count is near zero, the edge is FLUSH and the leftover pixels are shadow and compression noise, not margin. Extend the cut on any offending side and re-measure. A couple of pixels where the tyre meets the frame bottom is acceptable when the body is fully inside. **A crop cut exactly ON the product's own boundary legitimately shows dark on all four edges** (a flat-sided product fills its own bbox), so dark alone cannot separate "cut" from "flush". Disambiguate with the AD's colours: count banner-red and pure-white pixels in the outermost columns and rows — a nonzero count USUALLY means the margin is still inside the crop, and the fix is to move that edge inward a few px, not to re-derive the whole bbox. **OCR answers TEXT only, so the edge test must run over ANY non-background hue, not just the promo colours:** a neighbouring inset / badge / panel sitting a few px outside the chosen cut leaks a coloured fragment into the crop's border while OCR still returns clean, and only the crop's own edge columns show it. Probe the first and last ~6 columns/rows of the FINAL crop (non-background count must be 0 outside the product's own pixels); where the background there is flat, white-fill that ≤6 px sliver instead of losing margin — a clean OCR plus an edge count of zero on all four sides is what closes the gate, never OCR alone. **On a RED-background ad this test cannot reach zero at a correct cut: the product edge anti-aliases into the background red, red bleeds through that blend zone, and the product's own art can carry the same hue — a residual count of a few hundred px along a ~700-row edge is FLUSH, not margin. There take the edge from the VALUE TRANSITION instead (scan each side column across the product's rows for where the steady background breaks into artwork), confirm with the 0.55–0.62 aspect check, and stop nudging inward: crops that keep 'failing' the red count while the aspect passes mean the count is wrong, not the crop (same move as the gradient section's per-row sampling — decide by value change, not by colour membership).**
   - *A white product under warm light fails a strict white test.* `r>232 and g>232 and b>228` reads a warm-lit white towel or cream panel (242,232,220) as background, so its per-row count drops to zero in the MIDDLE of the object and you conclude the object ends there — every crop cut on that line then comes back "cut off at the bottom". Re-probe the disputed band with a warm predicate (`r>235 and g>222 and b>205`) and with per-row MEAN colour before trusting an edge: a mean that stays inside the product's own colour band across those rows is still object, and only a mean that shifts to the wall's colour is the edge.
   - *Promo-band map*: count pure promo-colour pixels (the ad's banner red: `r>170, g<70, b<70`) in ~25 px bands across the region you are about to keep. Wherever they start, your bottom edge is inside the promo strip — move the bottom ABOVE that band, then re-run the edge-touch test (the product's own last row is found by scanning row-runs: the product is one wide contiguous run per row, promo glyphs are scattered short runs on different rows).
   - *Stray ad text inside the crop*: scan for glyph-like pixel runs in the kept region (non-background density maps — an 8×8 grid of non-background counts, then a fine ASCII map over any hot cell). A single line of small dark glyphs at a corner is ad copy (variant colour labels, wordmarks), not the product.
   - *The text question is OCR's, not vision's.* Run `uv run --with rapidocr-onnxruntime --with pillow python -c "…"` on the EXACT crop you mean to attach before any verdict sheet: it returns every string with its box in seconds and costs no vision budget, so a clean answer is "only the packaging's own printing" and any other string tells you which edge to move. A verdict read on a downscaled contact tile misses small claim copy running along one edge — OCR does not, which is how a tile called clean still fails the final listing read. **OCR is not deterministic on patterned surfaces:** a plaid/check weave can yield a single glyph (often CJK, ~0.7 confidence) that an earlier OCR of the SAME pixels did not return — a hit landing on product PATTERN which the source's own previous read missed is an artifact: re-run OCR on the source once to confirm, never spend a vision check or cut product area for it.
4. **Removing a stray glyph line without damaging the product or the background:** paint the text's bounding rect (a few px of margin) by vertical interpolation — for each column, blend from a clean row a few px above the rect to a clean row a few px below. Guard the rect first with two tests: (a) NO product-hue pixels inside it, and (b) dark pixels are confined to the text's own y-band — glyph antialias cores ARE dark (`min(rgb) < 90`), so a bare "dark pixels present" must NOT abort the paint, only dark pixels outside the text band must. Keep the rect off background boundaries too: a red/white diagonal edge crossing the rect gets smeared by the interpolation, which is visible damage — start the rect just right of such an edge instead of covering it.
- **Paint every rect of one image in ONE process.** PIL edits live only in memory: a second script that re-opens
  the source silently discards the first run's paints, so the file ends up carrying only the last run's edits and
  an OCR run in between proves nothing. Collect every rect (text lines, icons, connector lines, banner slivers)
  into a single script that paints → crops → upscales → OCRs, and trust a clean OCR only when it ran at the END of
  that same process.
- **A flat-fill fallback must sample a column that is background at EVERY row of the rect.** A diagonal product
  crosses x-columns between rows, so a column clean near the rect's top can be inside the product at its bottom,
  and the fill then smears product pixels across the whole rect as a grey band. Check the sample column per-row
  (or fall back only where the guard rows above AND below are clean across the full rect width); vertical
  interpolation is safe only when both guard rows are clean for every column of the rect.
- **Take the rect from a dark-pixel scan of the region, not from OCR's box.** OCR reports the glyph core and
  under-reports its extent (antialiasing, plus any icon, connector rule or line fragment sitting beside the text,
  falls outside its box and often outside its output entirely), so a rect built from OCR coordinates leaves a rim
  the verdict read then names as a stray mark. Scan `min(rgb)<200` over the whole region, cover every hit plus a
  few px, and paint the neighbours in the SAME rect — one process, one scan.
- **OCR-clean is not paint-clean: close the paint with a banded dark scan, not with OCR alone.** After the paint,
  count dark pixels per y-band (and per x-band) across the whole image and require every band with hits to fall
  inside the product's own measured extent; a hit band OUTSIDE it is leftover decoration OCR cannot see — OCR
  answers `NO TEXT` while a faint icon still fails the vision verdict, and that verdict is a budget slot spent on
  something measurement already could have found. Extend the rect and repaint in the same process, re-scan, and
  only a scan with no band outside the product may stand in for the second vision check.
  **Scan the WHOLE region you were working in, not only the rects you chose, and scan it with BOTH a dark and a
  colour predicate.** Rects taken from a dark scan leave UNPAINTED ISLANDS wherever the copy was coloured — a red
  or orange headline's core is brighter than any dark-product threshold (`max(rgb)<110` counts zero "text" pixels
  inside a rect full of red copy, only its antialiased edges read as dark), so the rect list built from that scan
  silently skips it and the leftover mark sits in the GAP between two painted rects; a residual map of the band
  (non-background counts per cell, printed) finds that gap in one pass. The same asymmetry approves the paint: a
  dark-only guard reads a coloured-copy rect as product-free and lets the fill run over it. Close with a
  non-background count per band across the FULL region, split into dark hits and promo-hue hits (`r>150, g<90,
  b<90`), every hit band inside the product's own measured extent.
5. Ship the clean crop and tell Fix in the delivery which promo elements you cut away (headline, 0 % / installment banner, bank logos, CTA button, variant-colour label).
   - **Run the final listing read as FIVE questions on EVERY crop, in one call:** every readable text verbatim, any price/currency, any shop wordmark, whether any HUMAN OR HUMANOID FIGURE appears, and WHAT PRODUCT the crop shows — a real photo, a face at any size, or a rendered/stylized game character printed on the product's own artwork (character livery on a controller strap or faceplate counts). **When this crop is the one that becomes ref1, this read IS the identity read the storyboard needs: add the countable parts to the same question (how many units, which head/type variants)** — a separate identity call after the gate spends a vision slot the post frame sheet still needs. The figure question is not optional — Flow's prominent-person refusal is driven by the ATTACHED image, not the wording, so a figure caught here costs one vision round-trip while one that reaches the submit costs a whole refused generation (SKILL.md → Pitfalls). **A read that answers "no real human face" while character art sits ON the product is NOT a clearance**: ask about humanoid figures explicitly, and when the product's surface is covered in character art, crop a region WITHOUT a figure (grip, panel, spec band) instead of shipping the whole product shot. **Exception — a printed game box/case:** its cover art IS the product and no figure-free crop keeps identity, so attach the official packshot whole (the figure bar targets real people and photographs — a rendered game character on a cover has submitted as an ingredient without refusal); still run the humanoid read, and name the on-box figure in the storyboard. Ask it of the crops, not only of the source ad: a rectangle placed by eye can put a head at an edge the full-image read never mentioned.
   - **A reference that shows a real child or toddler is not attachable, even when the product is clean.** Ad composites often put a child in the bath or in use beside the product. Drop that image, or crop to the bottle only with the child fully outside the crop, and verify with a humanoid read on the crop. Vision bboxes around such ads place the bottle's base close to the child, so pad outward and verify.
- **A crop whose identity reads as a DIFFERENT product than the one being sold must not be attached — and that check runs on YOUR crops, not only on photos Fix sends.** Re-read it once: if the two reads disagree about what the object even is, the identity is illegible, and an illegible reference cannot be one — the model draws whatever it guesses, so the wrong subject reaches frame. Drop that item from the reference set, name the drop and the reason in the delivery, and never voice over an item you could not attach. **That bar governs IDENTITY, not visibility:** an item whose reads disagree about what it even is stays out of VO entirely, but a bundle extra whose identity Fix's own ORDER text states (a free gift named in his pasted link line) may be spoken from his brief when no clean photo of it exists — put the spoken-not-shown call on the board, where his approval tap signs off on it, and name the dropped photo in the delivery.
   - **An OPTIONAL extra that cannot be cropped complete is dropped after one measurement pass, not approximated.** Bundle contents laid out on the ad's own background hue with a neighbour tucked under one edge have no measurable edge on that side, so every crop either includes the neighbour or clips the item — and a clipped reference makes the model invent the missing part. A coarse colour-classified ASCII map of the region (PIL, ~a second) shows in one look which sides are unmeasurable; when it does, cut your losses, drop the item and spend the remaining round-trips on the hero product's crop instead.
   - **Judge a brand fragment sliced by your own crop edge against the SOURCE ad, never against a single read.** Vision names a different company on each pass over a logo cut mid-word, so 'shop wordmark found' from one read is not proof — compare with the original, and keep such a fragment out of frame by moving the crop edge rather than by trusting either reading.

## The ad background is often a GRADIENT, not white
The frame scan (2a) and the edge test (3) both assume pure-white margins. A common variant puts the product on a light-blue / lavender GRADIENT panel — store wordmark at one corner, a regional flag badge at another — with a separate white band along the bottom carrying the price and the QR code. The white scan then finds no frame at all and every column reads "product", which looks like a composed ad and sends you to a bbox hunt you do not need. Define background as a PREDICATE, not a colour: `r>245 and g>245 and b>245` (white) OR `b>=g>=r and b>200 and r>140 and g>160` (a light-blue gradient) — row/column profiles over `not isbg(...)` then land the product's left and right edges as a jump in the count, exactly as step 2e describes. **Sample the panel's own background colour before writing that predicate** (a `Counter` over a downsampled grid, ~1 s): a mid-gray listing panel (236,236,236) defeats both predicates above and every "anything not near-white" test, so the first profile comes back full-width on every row and reads as a composed ad with no frame at all — build `isbg` around the sampled value with a ±10 tolerance instead, then profile over `not isbg(...)`. Two probes finish the box:
- **Bottom edge = where the gradient meets the white band.** Scan down a column inside the product until the pixels turn pure white, then step back to the last non-white row — the frame band is a hard boundary, so this is a measured edge, not an eyeballed one.
- **The ad side panel is also "not background",** so a horizontal profile PLATEAUS at the panel rather than dropping to zero. Take the product's right edge from the last big jump in the count, not from where the counts reach zero — the gap between those two x values is the width of the ad panel you would otherwise leave in the crop.
- **When NO colour predicate covers the background (a dark→bright red gradient, for one), sample it per row instead of classifying it.** A red mask returns the whole canvas here (see Dead ends), so pick a column you know is empty background — between the product and the side panel — and, for each row, compare every pixel against `px[ref_x, y]`, counting the columns whose max channel delta exceeds ~45; the product's edge is where that count jumps. The reference is taken on the SAME row as the test, so it works on any gradient without needing to know what colour the background is.
Verify the final crop with the edge-touch test as usual, and specifically re-check the two bottom corners: the price band and the QR code live in that white strip and will ride along if your bottom edge sits even a few rows low. Then run the listing-text verification (one vision read listing every readable text) — a clean crop answers with the product's own branding only (PS5 bar, game title), which is what confirms no promo copy survived.

## Composite ads — several products, copy scattered everywhere
A multi-item promo graphic (2–3 same-hue items staggered across the frame, Thai promo copy above them, a cashback badge at one side, a trust strip along the bottom) defeats every bbox locator: the items touch, merge into ONE connected blob and their bounding boxes overlap. Map the canvas first, then choose crop RECTANGLES — never try to segment objects.
- **Layout grid first (~25 px cells):** paint an ASCII map classifying each cell by priority — product hue (A) > promo red (R) > near-black glyphs (D) > white (.) > other — printed with row labels. One screen shows every copy zone and product cluster at a glance, no vision round-trip, and it beats a single bbox hunt for this shape.
- **On a FLAT saturated background (solid red, solid blue), skip hue-mask tuning and use a DOMINANCE predicate instead.** Background pixels are strongly single-hue, so "is this pixel dominantly the background colour" — e.g. `r - (g+b)/2 < 60` for red — separates content from backdrop in one pure-PIL pass with no reference column, no per-row sampling and no mask threshold to calibrate. Scan ROWS over a column-slice inside the product band to get each object's top/bottom, then COLUMNS over that row-band for its left/right; the START/END transitions are the measured edges. This is the cheapest locator for the layout where several SAME-COLOUR products stack vertically down one side while a scatter of same-hue small parts sits on the other: it yields each object's extents independently, so every subject gets its own tight crop instead of one rectangle spanning the whole canvas. Verify each crop with the four-question listing read (step 5), NOT with the 0.55–0.62 box-ratio check — a handheld console with grips and a cluster of loose button caps have no fixed retail-box aspect.
- **Two reads of the SAME crop disagreeing about which border clips the product is a tie, not a defect signal — resolve it by pixels, never by a third read.** Vision answers border yes/no questions inconsistently on busy crops (one read "all four clear", the next "left and right clipped", on identical input). Re-derive the extents with the dominance/row-column scan above and trust those numbers; do not keep re-reading hoping for agreement, and do not widen a crop the pixel scan already shows has margin.
- **Exact ad-element rects from connected components** of the promo-red and dark masks (walk with ~2 px dilation, keep components ≥ ~150 px): banner strips, price figures, cashback badge, CTA button each come back as its own rect — those are the zones your crops must MISS.
- **Touching/overlapping products cannot be cropped per object:** component-splitting slices the neighbours. Pick 2–3 OVERLAPPING rectangles that together cover the whole cluster while clearing every ad-element rect; overlap between your own crops is fine (they are references, not a jigsaw). A promo prop planted ON an item (a red flag tag stuck to a bottle) is cleared the same way — move a rectangle edge past the prop's rect or drop that item's crop; never inpaint over busy product art.
- **When the objects OVERLAP each other AND share the ad's background hue, they are not croppable at all — drop them rather than attaching a partial.** Neither edge is then measurable (the neighbour hides one side, the hue hides the other), so no rectangle passes the four-edges gate, and a crop that fails it hands the model a missing side to invent. Judge that from one colour-classified ASCII map of the region, not from repeated vision reads: the reads disagree with each other about which border clips, which is the tie already resolved by pixels, not a cue to re-read.
- **Same hue ≠ ad copy:** thin red marks staggered identically on every item can be each item's own logo, not promo — colour alone decides nothing. Run the listing-text verification from the watermark section (crop the element's own region small, ONE vision read listing every readable text): product branding printed on the item → keep it; promo wording → the rectangle must clear it. When two reads disagree on the wording, the wording doesn't matter — a coloured prop bearing script is already ad copy.

## Watermarks and annotation lines drawn ON the product
Ads frequently stamp a SECOND shop's watermark over the product artwork itself (a small logo badge in one corner, a store name running vertically up an edge, a barcode graphic) and draw measurement annotation (a red dimension bracket labelled "80 CM" / "30 CM") ACROSS the product rather than outside it. The recipe above assumes ad elements sit in the margin; these do not, so they need their own handling.
- **Colored annotation MARKERS on the garment (numbered rings, dots) are erased by a saturated-component fill,
  never a crop** — cropping a marker off the garment takes the garment with it. Scan connected components of
  saturated pixels (`max-min>70 and max>140 and not (b>=r)` so the navy/dark garment itself never matches), fill
  each component bbox + ~5 px with the RING-MEDIAN colour of a ~14 px band around it: a marker over fabric takes
  the fabric's colour, one over white takes white. Then rescan with a brightness-independent hue predicate
  (`g>r and g>b and max-min>35`): a marker's dark halo sits below the saturation threshold (`max>140`) and
  survives the first fill as a coloured smudge — fill its full bbox too. Close FREE on the exact file: OCR
  returns NO TEXT and both scans return zero; no vision round is spent.
- **A grey-run scan mistakes garment edges and background panels for leader lines.** Antialiased
  fabric-against-white edges and flat light-grey backdrop bands both come back as 'grey components'. Probe the
  actual pixel values along every candidate run BEFORE painting: a leader line is a 2–3 px dark-on-white rule or
  a dashed run on flat background; a smooth value ramp into navy is the garment's own edge, and painting it
  carves a visible notch no later read catches.
- **Do NOT paint a watermark out of detailed artwork.** The vertical-interpolation removal in step 4 is for a stray glyph line over a FLAT background or a smooth product surface. Over busy art (foliage, neon, texture) it leaves a hard-edged rectangular smear that reads as image corruption — worse than the watermark it removed. Paint only where the surrounding pixels are near-uniform; everywhere else, crop.
- **Crop to an INTERIOR rectangle as the default remedy.** Cut a rect strictly inside the product that clears every watermark corner, sacrificing product area instead of damaging art. A wide flat product (desk mat, mouse pad) tolerates this well — a ~500×160 interior strip still reads unmistakably as the product and still fills a 9:16 frame.
- **Mask annotation colour per-REGION, never globally.** A red dimension bracket is easy to find with `r>170, g<70, b<70`, but the product's own art may be full of the same hue (red tropical plants in a jungle scene), so a global red mask returns the whole canvas and a red-based crop destroys the product. Locate where the red count is locally high per row/column, crop INSIDE the annotation, and leave same-hue pixels that belong to the art.
- **Per-row extent scanning finds the true product edge under a skewed shot.** For a wide product photographed in perspective, print `(min, max, count)` of non-annotation pixels per row across the band: the extents reveal the perspective slant and exactly where the annotation stops overlapping, so the crop boundary is measured rather than eyeballed.
- **Vision's watermark bboxes are unreliable — verify by LISTING text, never yes/no.** Two reads of one crop returned different shop names AND different coordinates, so use pixel probes to choose the crop, then run ONE `vision_analyze` asking it to list EVERY piece of readable text. A clean crop answers with the product's own branding only — a brand wordmark printed ON the product (e.g. "LEGION" on a mat) is the product, not a watermark, and must stay.
- **A promo badge straddling the product's EDGE (half on the product, half on the background) cannot be cropped away without cutting the product — paint it out when the surface under it is near-uniform, in three measured fills.** A red circular shop badge ("x2", a quantity sticker) centred on a box's top-right corner is the classic shape: cropping it removes the corner, keeping it fails the gate. Recipe (flat-faced packaging only — busy art stays a crop per the rule above): (1) fill the on-product part PER ROW with the colour sampled from a clean product column on the SAME row, which preserves any vertical gradient and the top-edge shading; (2) rebuild the product's own EDGE columns (right-edge highlight, corner) from an unoccluded row of that same edge below the badge — the edge colours are near-constant down the side, so a sample row reconstructs them; (3) fill the off-product part with the sampled background colour. Then verify with a residual scan of the badge's own hue predicate inside the repaired rect (red pixels → 0) and close with the standard OCR listing read — packaging printing only = clean. This is the flat-background fill rule above applied to a badge that crosses the object boundary; the edge reconstruction in (2) is what keeps the box from looking amputated.
- **When the surface UNDER a straddling badge is not near-uniform (printed bands, a gradient, a curved bottle), neither remedy exists: cropping away the badge removes the product's own corner, and the three fills smear the art.** That defect is source-limited exactly like claim text printed across the product — stop measuring and use the photo as it is (`photo --use`).

## Spec diagram — dimension labels and leader lines OUTSIDE the product
A spec-sheet photo puts `76cm` / `35cm` labels with dashed leader lines on the plain background AROUND the product
(never overlapping it). This is the easy annotation case — crop to the product's own bbox, then paint the leader
remnants:
1. **Measure the bbox with a product-hue predicate, never a vision bbox** (warm wood: `r>140 and r>b+12` — grey
   annotation fails it, so product pixels and leader dashes separate cleanly): per row / column count hue hits and
   take the contiguous band holding ≥ ~12 % of the peak (step 2c). The dimension text itself is excluded from the
   count by scoping the scan to the product's own x/y span.
2. **Crop bbox + 15–25 px margin on every side.** A flush crop is what a later vision read reports as "the top /
   bottom is cut off" even if the measured bbox says otherwise — the margin, not the verdict, is the defect.
3. **In ONE process (paint → crop → OCR), white-fill every pixel inside the crop that is neither white nor
   product-hue.** This hue-scoped paint can only touch annotation, so leader dashes crossing right up to the
   product's edge are safe to erase — unlike step 4's vertical interpolation, it needs no flat-surrounding guard.
   **The blanket fill assumes the crop's background IS near-white** (the spec-diagram case): when it is a tinted
   wall or a grey sweep, "neither white nor product-hue" matches the background itself and wipes it — then
   restrict the fill to the measured leader bands only (the rows/columns where the neutral-pixel count spikes
   outside the product bbox), which is the same paint scoped to where annotation actually lives.
4. **Close free: OCR on the final crop (`NO TEXT`) + a measured margin check (bbox inside the crop on all four
   sides), no vision round.** When a vision verdict later claims the product is cut off but the measured margins
   are ≥ 15 px, the margins are the answer — pad and re-measure instead of re-reading (vision completeness
   verdicts flip between runs; the row/column count does not).
Record the dimension values on the job (`clipjob.py size <job> "<value + unit>"`: the prompt's size words come
from it; give height or width — a thickness alone is refused, a phone case takes its phone's height) and name them in the delivery — no size/dimension numbers may reach VO, pills or the cover
(`house-rules.md` → Claims, specs).

## Watermark sitting in the BACKGROUND beside the product
- **A corner mark on FLAT background is erased IN PLACE, not cropped: fill its rect with the sampled background
  and the file keeps its full WxH.** A fill costs no vision round and leaves the ~1000 px reference floor intact,
  which cropping the corner away would break — so when the mark is only the brand's own logo (its wordmark still
  printed on the product itself, so identity is not lost) and Flow reproducing it would only duplicate what the
  ON-SCREEN TEXT block already bans, fill it and save the result as `<workdir>/ref1.jpg` rather than keeping the
  mark or sacrificing the corner. Locate the rect with a hue-scoped pixel scan of that corner (never vision's
  bbox) — but measure where the PRODUCT starts first: per-row non-white count over the columns the product
  actually SPANS, taking the EARLIEST top row across several column windows — never one centre window, which
  reads late when the product's top is thin parts outside it (garment straps, a handle, an antenna), and the
  mark band then swallows those rows so the sanity check trips on a "badge" as wide as the product. Scope the
  scan to the rows ABOVE that top row minus ~10 px of margin: a dark-predicate scan
  over a dark product that is allowed to reach into the corner returns the product's own bbox as the "badge",
  and the fill then paints background over the product itself. Symmetrically, a probe for the product's edge
  INSIDE the mark's own columns must skip the mark's rows — the mark's pixels are non-background too, so an
  unscoped scan there returns the mark's own top row as the "product top"; when the mark sits on plain
  background the cheap proof is to count non-background rows across the mark's full column band OUTSIDE the
  mark's own row band: zero rows means the product never enters the band, so the fill cannot touch it. Sanity-check the detected rect BEFORE filling —
  a badge is a small corner box, so a rect spanning a third of the frame, or the SAME rect coming back on two
  different colourways, is the product, not the mark. Then assert the rect clears the measured product edge,
  fill, and require BOTH zero non-background pixels inside the filled rect AND zero changed pixels in the
  product region (diff against `img<n>.jpg`) before attaching. A bad fill costs nothing to undo: `img<n>.jpg` is
  never written, so re-copy it over `ref<n>.jpg` and redo the probe.
A clean product shot — a case or box on a plain white margin — often carries the shop's wordmark in a corner OUTSIDE the product, touching nothing but background. There is nothing to inpaint, and an interior crop needlessly sacrifices product area; what you need is the exact column where the product ends and the wordmark begins.
- **When no crop can clear the mark, fill its rect with the SAMPLED background colour.** That happens whenever the mark's rect falls INSIDE the product's bounding band — it shares rows (or columns) with the product, so cutting to the product's edge leaves the mark in frame and cutting past it slices the product (two cases side by side spanning the same rows as a corner stamp is the classic case). Sample the background from a clean cell instead of hard-coding white, overwrite the rect with a few px of margin, and let the fill be invisible — which is the same condition that governs painting anywhere in this file: only over near-uniform surroundings. The "do NOT paint out of detailed artwork" rule is unchanged; this is its flat-background branch, chosen because cropping is unavailable.
- **Derive that rect from a pixel scan, never from vision's bbox, and re-scan after filling.** Vision put a corner stamp's top edge ~50 px below its real one, so a fill built from the quoted bbox leaves a residual sliver of glyphs that the closing listing read reports as "a tiny stray mark". Count non-background pixels per row and per column over the corner region to get the true extents, fill, then require ZERO non-background pixels inside the filled rect before any vision check; residuals cluster just ABOVE the fill line, so extend the rect upward and re-scan rather than calling the first pass clean.
- **Print dark runs per row across the disputed band.** For ~8 rows spanning the watermark's y-range, list every contiguous run of `min(rgb)<200` from the product's edge out to the canvas edge: the run that reappears at the same x on EVERY row is the product (or its shadow); runs that shift, split or appear only on some rows are glyphs. Crop at the last product run — one cut keeps the whole product and drops the wordmark.
- **Bound the watermark's zone with a hue scan scoped to the background first.** Blue wordmark text on white finds itself with `b>110 and b>r+45 and b>g+25`, but only when the scan runs OUTSIDE the product estimate — the same test over the whole canvas returns the product's own art and a bbox spanning both, which looks measured and is useless for cropping.
- **Never take the crop edge from a connected-component bbox in this geometry.** Specular glare on shrink-wrap SPLITS the product so the component stops short of its true edge, and a wordmark touching the product MERGES into it so the component runs on into the glyphs — both failures return a plausible rectangle. Per-row run extents are the measured edge; the component bbox is not.
- **A grid overlay does not upgrade vision to a measuring tool.** Drawing 100 px gridlines with coordinate labels and asking vision to read them off beats prose but still lands tens of pixels off on BOTH edges (product edge pushed out, wordmark pulled inward), so use it only to decide which side the wordmark is on, then measure with the run scan.
- Close with ONE listing read: a clean crop answers with the product's own branding only.

## A QR code PRINTED ON the product is packaging, not an ad element
A Switch 2 game-key-card case carries a printed QR on its own white key-card strip, and a shop's promo QR sits in the ad's margin. Only the second one has to leave the crop — a QR inside the product's own boundary is part of the object the clip is meant to show, so keep it and do not report it as a leftover in the delivery. Distinguish them by where they sit, not by what they look like: if the code lies inside the bbox you measured for the product, it is packaging; if it lies in the margin band you cut away, it was the shop's. Asking vision whether "a QR is present" alone cannot tell them apart and will make you cut product area for nothing.

## Watermarks banded across the top/bottom margins — crop the BAND, not a bbox
When every ad element sits in a horizontal margin (shop wordmark top-right, search-bar logo bottom-left, platform badge bottom-right) while the product(s) occupy the middle of the canvas, you need no element rectangle and no product bbox — only where the content band starts and ends, and one full-width cut drops every mark at once. Measure the band in one PIL pass: print the ROW white-fraction every ~15 px (rows at ~1.0 = empty top margin, falling to ~0 = content) together with per-row horizontal edge energy (peaks mark the product's top/bottom borders), take the first and last content rows, then `ffmpeg -vf crop=W:H:X:0`. This is the cheapest locator for a canvas holding TWO products side by side, where the 0.55–0.62 aspect sanity check cannot apply — a band wider than one box is not a failed edge detection, so judge that crop by the listing read instead of the ratio. If the map-style `vision_analyze` of step 2b answers with prose instead of coordinates (it does so often on
this shape), do not re-ask: run the band probe instead, then close with the four-question listing read (step 5).
- **Fill the band instead of cutting it when the cut would break the reference.** Cropping the band off is the
  first instinct and is wrong in two common cases: it pushes the ref under the ~1000 px floor (a 950² ad minus
  its top 200 rows → 950×750), and a DIAGONAL product's own pixels run through the band's rows, so the cut
  amputates part of the object. Fill instead: (1) prove the band holds no product with a per-row scan — empty
  rows between the band's last content row and the product's first row, and the product's per-row max-x staying
  clear of the copy's columns where they sit side by side; (2) paint `y0..band_last_row + margin` plus, for copy
  beside the diagonal, each row from the product's measured max-x + 8 px to the frame edge (a fixed rect either
  clips the diagonal where it crosses or leaves a copy sliver behind); background sampled from a clean cell,
  all rects in ONE process. **A "product pixel" guard must not use a dark predicate over a text band: the ad's
  own headline IS dark**, so `max(rgb)<130` reports thousands of "product" pixels and aborts a safe fill — guard
  on the product's distinguishing hue (or hue + row scope) and count dark hits inside the band being filled as
  the target, not the product. Close with free OCR (`NO TEXT`) + one verdict read; the file keeps its full WxH,
  which is exactly what the floor needed.

## Two product photos side by side, split by a white gutter — crop ONE panel
An ad that pairs two shots of the same product (a stretch/durability demo beside an installed-use shot) with a plain white column between them needs no bbox: scan every column over the content rows for a full-height pure-white run (`r>248 and g>248 and b>246` on every sampled row) — that run is the gutter, and each side is already a complete panel. Crop whichever side matches what the clip needs, then close with the four-question listing read (step 5). It beats a bbox hunt because the panels' own edges are measured by the gutter rather than estimated, and it lets you DROP a panel outright instead of trying to crop its contents apart — e.g. keep the cat-in-window shot and discard the demo shot carrying a human hand, which is the cheapest way to keep a person out of the attached set (SKILL.md → Pitfalls, prominent-people refusal). The top/bottom ad copy still spans the whole canvas, so run the BAND rule above for the rows and this gutter rule for the columns: two independent axes, one cut each.

## When every ad crop is unusable — official brand renders (Shopify storefront JSON)
Salvage has a ceiling: an ad whose product surface is covered in character/humanoid art, or an ad showing a DIFFERENT product that rode along in the same listing's gallery, cannot be cropped into a safe reference no matter where the rectangle is placed — and re-cropping the same ad costs vision rounds while changing nothing. The Shopee listing itself stays WAF-blocked, so go to the BRAND instead:
- Most accessory brands run Shopify. `curl -s 'https://<brand-domain>/collections/<handle>/products.json'` returns the whole collection with `title`, `handle` and `images[].src` (Shopify CDN URLs — no cookies, no WAF, no JS). Discover the handle by curling a collection JSON (e.g. `/collections/new-arrivals/products.json`) and matching the product TITLE — never by scraping the storefront HTML page, which renders client-side and comes back with no product links at all. The site-root form `curl -s 'https://<brand-domain>/products.json?limit=250'` returns EVERY product in one call and skips handle discovery entirely — try it first; a `/collections/all/…` request may come back rate-limited while the root endpoint answers fine.
- **WordPress / WooCommerce brands publish the whole gallery as JSON — no HTML scraping at all.** `curl -s 'https://<brand-site>/wp-json/wp/v2/media?search=<keyword>&per_page=100'` returns every attachment as `{id, source_url, media_details.width}`; the term matches FILE NAMES, so search the product's short code first (`search=kiiz`) and widen (`search=cal-d`) until the set stops growing. Thai supplement / health / mother-and-baby brands are usually WordPress, so try this endpoint BEFORE regexing the PDP HTML. Filter by filename before downloading: a `Variation_` / basket-cover / certificate suffix is a bundle graphic or a document, not a packshot, and a `-scaled` sibling is the same file at a larger size.
- **Non-Shopify brands: harvest the gallery from the PDP HTML itself.** `curl -sL -A 'Mozilla/5.0' <product-page-url> -o page.html`, then regex every CDN image path (`\.(png|jpg|jpeg|webp)`) out of the HTML — match the PATH, never the absolute URL: DAM links come back protocol-relative (`//brand.com/dam/...`) or root-relative (`/dam/...`), so an `https://`-anchored pattern returns a single logo from a page holding hundreds of assets (prefix the domain yourself when downloading); one PDP can hold 500+ size variants of a few dozen real images — and DEDUPE by stripping the size suffixes (`-2x`, `-thumb`, `-xs-thumb`, `-xs`) while grouping by folder to enumerate the actual gallery (sections like battery/design/gift/golf); download the `-2x` (or unsuffixed) files.  Verified on a corporate DAM (`consumer.huawei.com/.../dam/content/dam/...`) that serves every asset straight from the page HTML with no WAF, cookies or JS — try this before falling back to ad-crop salvage when the brand is not on Shopify.
- **A JS-rendered storefront with no `products.json` and no image paths in its HTML: read its SITEMAP, then pull
  the gallery out of the page's embedded JSON by KEY.** `curl -s <root>/sitemap.xml` is a sitemapindex → the shop
  sitemap → `product-0.xml` lists EVERY product page URL, so grep the slug for the model and colour words instead
  of searching the site or guessing endpoints. Then `curl -sL` each product page and regex the CDN host and the
  JSON keys (`"imageGalleries"`, `"cover"`, `"/galleries/"`, `"/mainAttribute/"`) — **never a
  `\.(png|jpg|webp)` pattern: several Asian commerce CDNs serve extension-less paths** (`…/image/i360xgtl`), so
  the standard file-extension regex finds nothing on a page full of usable images. One page carries several roles
  at once — `cover`, `physical/<id>/image/`, `mainAttribute/…/galleries/…`, plus a per-colour `galleries/` list —
  and they are NOT interchangeable; triage them before attaching (next bullet).
- **Thai FMCG / beauty / household brand: the Thai retailer sites are the fastest packshot source, and Lotus's is the one that answers.** `web_search site:lotuss.com <product name, Thai>` → open `/th/product/<id>` → `curl -sL -A 'Mozilla/5.0'` the page and grep it for `o2o-static.lotuss.com/products/<folder>/<id>.jpg` → download that. It comes back **1000×1000 on white** with the item filling the frame, straight over plain curl with no JS and no WAF, and the folder id is shared across a category so only the trailing id varies. Each size/colourway has its OWN product id and its OWN image — pull one file per variant rather than reusing one for both. A retailer sometimes paints a promo band onto its own packshot (a price strip along the bottom); find it with a per-row non-white count, crop above it, and re-verify — the image is otherwise clean, so that one crop is the whole salvage. Watsons TH answers `Access Denied` and Big C serves a Cloudflare interstitial to plain curl, so do not spend attempts there; go to Lotus's first for anything sold in Thai retail.
- **A gallery renders EVERY variant — settle which one the listing sells before attaching.** Official galleries ship every dial/colourway/edition side by side (a Black & Gold dial next to a teal dial on the same page); a correct render of the WRONG variant is still a wrong reference that poisons identity. ONE side-by-side read — the listing photo against the candidate renders — asking which matches by exclusive design features (pattern, artwork, accents) picks the sold variant; drop the rest, and attach only the matched one.
- **Triage a brand gallery with FREE probes before any vision read — one gallery mixes four shapes that differ
  only in pixels:** the packshot, a colour-grid composite (several garments, so it cannot lock a count), a SIZE
  CHART (prints chest/length numbers → a speccheck conflict plus on-screen digits), and a model/lifestyle shot (a
  real neck, chin or hand → prominent-person refusal). One pass of OCR + a skin-predicate fraction + a non-white
  fraction over every download sorts them in seconds at no budget cost, and only the survivors go on the ONE
  verdict sheet. **On a warm-hued product gallery (amber/orange bottles, oils, serums) the skin predicate matches
  the PRODUCT itself and reads ~0.7+ on every tile, so it separates nothing — screen those by OCR + non-white
  fraction alone and let the ONE verdict read settle people.** Screen by CONTENT, never by file size: the largest file in the gallery was the size chart while
  the clean packshot sat at another key entirely.
- Official renders are usually clean of price / discount / QR / shop wordmark, but they are NOT pre-cleared: a themed-edition render carries the same character livery that trips the prominent-person refusal (SKILL.md → Pitfalls). Download several, tile them into ONE contact sheet, take a single humanoid/text read over the sheet, then the four-question listing read (step 5) on each crop you actually attach.
- Pick shots by what the CLIP is about: a "new colourway" clip needs the colour plus the theme lettering, and a rear/side render is often the clean one because character art lives on the FRONT face. 1–2 renders beat a pile — every attach is a picker round-trip.
- Attach the ORIGINAL file (PNG uploads fine in the picker); do not re-encode to save bytes — but **COPY it to `ref1.jpg`/`ref2.jpg` (keep the download-named original too) before passing it to `new --ref`**: the post chain's defaults (`autogfx --product`, `plan.json`'s `product`) look for `refN.jpg`, so a render left named `off_main.jpg` dies mid-post with `no such file: ref1.jpg`. State in the delivery that the clip shows the brand's official render rather than the shop's ad composite.
- **Console storefronts publish the same data as JSON inside their own pages and do NOT WAF like Shopee.** `curl -sL -A 'Mozilla/5.0' https://www.nintendo.com/us/store/products/<slug>/` returns 200 with the product's `productImage` CloudinaryAsset embedded in the page HTML (a `"publicId":"store/software/<platform>/<productId>/<40-hex>"` pair, plus a `productImage({"shape":"square"})` variant that IS the cover art). The square variant often comes back as a full `url` key instead of a `publicId` — take the path after `image/upload/` (or splice `w_1600` into that url) rather than hunting for a `publicId` beside it. Build the reference big enough yourself by inserting a Cloudinary transform — `https://assets.nintendo.com/image/upload/w_1600/q_auto/f_auto/<publicId>` — because the JSON's own `url` is `q_auto` only; that transform is what turns a store listing into a ≥1000 px clean cover reference in one request.
- **Region check on the packshot:** the store page you can reach sells ITS region's print, while Fix's box may be a
  different region (JP CERO vs US ESRB strip, different legal line). Compare the badge/region markings on HIS box
  against the packshot before attaching; if the arts differ materially, say so in the delivery. Either way the
  rating badge is never spoken or captioned, so a mismatch costs a note, not a re-run.
- **PlayStation: no JSON endpoint either — the store concept page HTML carries every image URL verbatim.** Find the concept URL with one `web_search` (`<title> PS5 site:store.playstation.com`), then `curl -sL -A 'Mozilla/5.0'` it and grep `image.api.playstation.com/vulcan/ap/rnd/<hash>.(jpg|png)` — drop the `?w=54` thumb variants, download the full files, and filter by ASPECT: vertical ~2:3 files (e.g. 1440×2160) are the box covers, 3840×2160 / 1024×1024 are key art, banners and icons. Tile ALL downloads into ONE labelled sheet and take ONE vision check asking which tile is the clean vertical box cover with no edition banner — editions overlay their own banner ("DELUXE EDITION") on the same art, so that banner is what distinguishes them; one sheet check settles it at ≥1000 px and clears the small-source gate outright.
- **Never guess a publisher CDN path.** Enumerating `static.<publisher>/…/Packshot-PS5.jpg`-style filenames returns 403 for every guess while the real asset sits in the page HTML; harvest URLs from HTML (or the store JSON above) instead of constructing them.
- **TRAP: one page's HTML contains assets belonging to OTHER products** (merchandising banners, related-title cards sit beside the real one), so grabbing any image hash you spot yields a different game entirely. Take the hash ONLY from the `productImage` entry whose `<productId>` matches THIS product's own id, and answer step 5's "what product does this show" question on the download before it becomes a reference.
- **Official publisher sites crawl to nothing useful at hero size.** `<publisher>/games/<title>` HTML yields logo, bonus-card and screenshot paths at ~300–640 px — good for small post-production stickers (the bonus cards a physical edition ships with, a game logo), too small to anchor product identity as `ref1`. Harvest them for `graphics_layer` image stickers, not for the reference.
## Small-source crops — product under ~1000 px in the ad
When the product covers only ~300 px of a ~950 px source (a composed ad with the product beside a face), the crop cannot meet the 1000 px reference gate. **Go to the brand FIRST ("official brand renders" above) and only come back here if the brand has nothing usable** — a crop that structurally cannot clear the 1000 px gate is a worse reference than an official render the brand gives away free, so look there before taking a soft source:
1. No question: the board's 📎 line says the picture is small (`clipjob.py photo` writes it).
2. Locate the product with one vision bbox read (ratio-scale it to ffprobe W×H), pad 15–20 px outward, then cut with PIL. Check the cut face is product-only (no face, hand or price band inside).
3. Upscale the crop so its longest side is ~800 px with LANCZOS. Upscaling adds no detail; it only meets the picker's size expectations and keeps the attach loop unchanged.
4. Drop any source whose crop still contains a face or hand, and record the drop with its reason. A face-bearing frame is never salvaged by padding.
5. Name in the delivery that the references are small crops and that the product surface may read soft on screen.

## Tool facts for this host
- **Bottle-on-ad crops from a vision bbox: pad the BASE outward.** The bottle's base is the edge vision clips most often (measured on a 950 px ad: the base sat on the crop's bottom edge). Extend the bottom by 15–25 px past the vision estimate, then ask one vision read whether the base is cut; a cut base also means the cutout reads as a different product.
- `ffmpeg` and `ffprobe` are available. **`PIL` may be missing from BOTH the PATH `python3` and the `execute_code` kernel** — probe once (`python3 -c 'import PIL'`, and inside `execute_code` if that fails), and when neither interpreter has it run the probe FILE with `uv run --with pillow python <probe.py>`: `uv` is installed on this box and pulls Pillow into an ephemeral env, so nothing is installed on the host and the probe file itself does not change. **`numpy` is absent from PATH `python3` and from the `execute_code` kernel — but `uv run --with pillow --with numpy python <probe.py>` pulls it**, exactly as it pulls Pillow: plan numpy probes with that runner instead of ruling them out. Do not `import numpy` in the base interpreters and burn a call discovering it.
- **Write multi-line PIL probes to a scratch `.py` file and run the file — never `python3 -c "..."`.** Nested quotes die in the shell, and a `%` anywhere in the same command string (a curl `-w 'HTTP %{http_code}'`, a regex) makes Python raise `ValueError: unsupported format character` before any of it runs, which reads as a broken probe rather than a quoting bug. A heredoc (`python3 - <<'EOF'`, also into `uv run … python -`) has BOTH been refused by the command scanner and been seen to run, so it is not a form to rely on — the file form always works, and it survives the session, so a re-run with one changed constant costs no re-typing. **Name it for the job too (`<probe>_<job>.py`):** the scratch dir persists across sessions and the write guard refuses to overwrite any file this session has not read, so a generic name (`framesheet.py`, `pillcheck.py`, `hero_pick.py`) costs a read-then-retry round before the probe can even run.
- **Truncated probe output can misattribute rows to the wrong source.** Terminal output is auto-truncated and the
  section header can fall inside the omitted middle, so the tail rows you read back may belong to a DIFFERENT
  image than the section you started reading — two probes then look like they contradict each other on one file.
  Scope each probe run to ONE source file (or print band summaries only, never per-row dumps), and when two
  probes disagree about the same file, re-run each one file-at-a-time before trusting either number.
- **A single-box ad needs no PIL at all — this is the FAST PATH:** one product (a game case, a box) sitting on a gradient panel with a corner shop wordmark, a regional flag chip and a bottom promo/search bar, no price printed anywhere. `ffprobe` the source for WxH → ONE map-style `vision_analyze` (recipe 2b) to place the ad elements and the product → cut with `ffmpeg -vf crop=W:H:X:Y` (offsets from that map, padded inward a few px) → ONE vision read listing every readable text to confirm only the product's own branding survived. Skip the pixel probes unless that read names a leftover ad element — they earn their round-trip on white/gradient FRAME ads and on composite clusters, not on a box isolated in the middle of a canvas.
- A pure-PIL pixel loop over a ~950x950 ad runs in about a second if you genuinely need one.
- **Locating a solid coloured callout box beside a product:** scan each row from the right half for pixels of the callout's hue and take the minimum x over the rows where it appears — that minimum is its left edge, and cropping just left of it excludes the callout. Vision's coordinates for the same box were off by tens of px, so use the scan.

## Texture-only crops are material references, not product references
When the largest text-free rectangle of an ad keeps the fabric or body but drops the feature that identifies the product (a valve, a label, a logo), the crop is only a MATERIAL reference. Two rules follow:
- Name the missing identifying feature in the Flow prompt explicitly (shape, colour, position) and say in the delivery that the reference shows material only, so the model is not free to invent the object.
- If the crop also cuts off the identifying feature, use the uncut source picture instead (`photo --use`).

## When the text-free area is too small to show the product, stop cropping
Ad layouts put headlines and badges across the product area. When the remaining clean rectangle no longer shows the whole product (the handle is cut at the top, the mop head is missing, the valve is out of frame), another salvage pass costs vision rounds and still leaks text. Ask Fix for one clean product-only photo instead (the order waits, nothing is spent).

## Dead ends (do not re-walk)
- **Hue segmentation fails only when the hue is shared with the ad's art** — mask the strong-red pixels of a red/coupon ad and the mask covers the whole canvas (background art, banners and prop graphics are the same hue), so the bbox comes back as the full image; crop that one by POSITION — but position need not be a guess, because a same-hue product still separates by **run structure**: per row, take contiguous runs of the shared hue and look for the band where ONE wide run spans the product (a case's solid colour top bar gives exactly that) while the ad's own rows fragment into scattered runs; confirm the sides with a dark-pixel column profile over the product's artwork and the top/bottom with a per-row background-white fraction (rows at ~1.0 = banner strip, rows near 0 = product band). One PIL pass, measured edges, no vision round-trip. When the product's hue is absent from the ad (yellow vehicle on red/white), the same mask is the fastest locator there is (recipe step 2c). Decide by hue, not by rule — and for a photo-in-a-frame screenshot, step 2a beats both, since it locates the frame instead of the product.
- **A structure probe needs product/background CONTRAST: a wood-coloured product on a wood floor returns the
  whole canvas from a hue mask and no edge at all from a row/column edge profile.** One failed probe is enough —
do not tune thresholds for a second round. When the probe cannot see the product AT ALL (polished steel shafts on a grey sweep — the same blindness as wood on wood), completeness reads about it disagree (one says cut off, one says complete) and no threshold breaks the tie: take the crop box from the ONE grid-locator read (percent boxes, allowed between the two verdict sheets), pad it outward, and close with OCR + the final verdict read instead of re-reading or re-tuning. Then settle tier/part counts with the single identity vision read the
  storyboard already requires (`templates/storyboard.md` → Product-identity checklist), and when the reads still
  disagree, lock no number (prompt says the count follows the reference images, board's 🔎 line says it is not
  locked) instead of guessing a figure that the frame check will fail on a paid generation.
- **Asking vision for a pixel bounding box ON A CROP.** Pointed at a 460 px-wide crop it returned coordinates in the ORIGINAL 950 px image's space (`right_x: 764` > the crop width), i.e. it answers about the product, not about your crop frame. Never interpolate a bbox from a crop-space answer.
- **Chasing a formatted answer out of vision.** The same model that ignores "output exactly four integers" also ignores "answer in under 30 words" and "binary only" — repeated rephrasings buy prose, not compliance. Ask for the full-image bbox ONCE; if it comes back as description, switch to the pixel probes (recipe step 3) rather than spending more calls on wording. A prose read that happens to mention no promo text and no cut-off parts is a useful second opinion, never the primary check.
- **Treating a printed set/model number as legible.** Repeated vision reads of the same box returned OP-15, OP-06 and OP-16 in turn. When two reads disagree (or the code is small/stylised), the code is illegible — keep it out of the clip entirely (see the variant-mismatch rule in SKILL.md step 1) rather than trusting one reading.

## When the listing and the art disagree
**The photo shows another brand / model than the order** (a case of one brand holding another brand's GPU, 2026-12-15): check it before the
board; a mismatch goes on the ⚠️ line, never silently used. No picture of the product at all = `photo --none "<why>"`, then ONE clarify for a
real photo; he says use it anyway = his call: `photo <job> --use <img>` and the mismatch on the ⚠️ and 🔎 lines. The short
`s.shopee.co.th` link is login-walled for `web_extract`: no listing text = `clipjob.py size <job> --unknown "<that reason>"` right after the photo.
The listing Fix pastes and the ad he attaches can name different variants (link says one set number, the ad banner says another). Do not silently pick one: keep the variant code out of both voiceover and captions so the clip cannot contradict the box on screen, then say so plainly in the delivery and offer to re-shoot the clip from a correct photo — that spends another clip of credits, so it is his call, never a silent re-run.
**Spec numbers are gated (`speccheck.py`, 2026-11-27).** keem-herm-loud-800a: the listing said 800A, the holder in Fix's first photo prints "300A ELECTRODE HOLDER"; Hermes searched "300A 800A" and still put 800A on the board, in the VO, a pill and the cover without a word to Fix. Now `uv run -q --with rapidocr-onnxruntime --with numpy --with pillow python scripts/speccheck.py scan --title "<listing title>" img1.jpg …` OCRs the copied photos (turned ±30/45/90°: a rating printed along a slanted barrel reads only once turned) over the units in its own list (A V W kW mAh Ah Wh Nm rpm Hz GB TB, แอมป์/โวลต์/วัตต์), and reports `conflicts` when no listing value is printed on any photo while a photo prints another value of that unit. `clipjob.py board` and `deliver` run it for you — **`intake_images.py` itself takes no `--product` flag** (its args are `anchor workdir [--window] [--wait]`), so a mode with no board (🎬 footage) should run the `speccheck.py scan` line by hand right after intake to learn the conflict early instead of discovering it at deliver. From then on `pack` / `reserve` refuse a shot prompt carrying either number (digits or Thai words: แปดร้อยแอมป์), and `deliver` refuses one in the caption, post hook, hashtags, pills, subs, gfx texts or the cover's own OCR. Write the board without the number and put the question in the approval clarify (one button per number); his pick = `clipjob.py spec <job> --ok 800A`, accepted only when a reply of his after the conflict names that number (a plain ผ่าน tap does not). `clipjob.py spec <job> [--rescan]` shows the state.

## Intake sheet (misreads and late images)
- `intake_images.py` takes ONE picture + the workdir and finds the rest of the album itself; several picture paths = an argument error.
- **Take the sheet path from the JSON line `intake_images.py` prints (`sheet` key):** it is
  `<workdir>/intake_sheet.jpg`, not a guessed `sheet.jpg` — a wrong path fails the vision call, and a failed call
  still burns the job's vision budget. **When the terminal truncates that JSON line, capture it instead of
  re-running:** redirect stdout to a file (`… intake_images.py <anchor> <workdir> > <workdir>/intake.json`) and
  read `sheet` from there — a re-run is only safe with an identical image set; run after a late image was added
  and it re-numbers `img1…` over the files already there.
- **The sheet draws its OWN tile labels in code — `IMAGE <n>` in red at every tile's top-left
  (`scripts/intake_images.py`).** A vision read reporting that label, or any element sitting at a tile's top-left
  corner, is describing the SHEET, not the photo: probe the source `img<n>.jpg` for it first (a red/dark-pixel
  scan, ~1 s in PIL). Zero hits = the annotation is never in the source, so the photo is clean as-is and no
  photo-gate round is spent cropping an overlay that was never there. Non-zero red hits are NOT proof of the
  label either: the source's own red brand mark (a game case's red corner banner) sits in the same corner and
  matches the same predicate — crop that region and run free OCR on it (seconds, 0 vision); a wordmark coming
  back = source content, leave the photo alone.
The sheet read can misattribute images across tiles, and one
   listing often carries SEVERAL models (a toy rack, a kitchen box set, a pet rack under one link):
   when a tile's description disagrees with what the image plainly shows — INCLUDING when the gateway's
   per-image pre-analysis and the sheet read disagree about whether several tiles show the SAME product (a set of
   similar silver handhelds collapses into "all one product" on a 5-tile sheet) — spend one single-image read on
   that tile before it becomes a ref or a named storyboard source; same re-read when the sheet disagrees with the
   ORDER TEXT on which product it is (a
   game cover read as another entry in the series). Build the clip around the product the order text
   leads with, and name every image you dropped in the delivery.
   - **A photo showing the product in MORE THAN ONE STATE (extended beside folded, open beside closed, boxed
   beside unboxed) reads as a SET of N on the sheet — settle the COUNT with one single-image read of that source
   before writing the prompt's identity lock.** The lock's number is what the frame check's `count:` verdict tests:
   "one product shown twice" must be written as `exactly ONE — do not draw a second one`, a genuine set as its real
   N, and the wrong guess costs a paid regen (a duplicated or a missing product in frame, unrecoverable in post).
   This is what the intake's ≤2 single-image reads exist for (SKILL.md step 1) — ask it of the source
   `img<n>.jpg`, never of the sheet, and carry the verdict into the cover's detail label as well.
   - **A lineup labelled with a per-item size (`20*15cm`, `30*15cm`, `40*15cm`) is ONE product in N sizes, not a
     set of N — free OCR settles the count, so spend no single-image read on it.** The locked count is what
     `count:` tests in every frame verdict, so reading a size range as a bundle ships a wrong identity lock;
     the printed sizes must also leave the ref (`house-rules.md` → no size numbers), so paint them out while
     you are reading them and name the dropped values in the delivery.
   A late image is part of the order: copy it into the workdir by hand as the NEXT number (`img6.jpg`, …);
   re-running `intake_images.py` re-numbers from `img1` and overwrites the files already there.

- **The sheet file is `<workdir>/intake_sheet.jpg` — take the path from the intake run's printed `sheet` field, never a guessed name (`sheet.jpg`).** `vision_analyze` on a path that does not exist errors out AND still increments the job's `vision` counter, so one wrong filename buys zero information at the price of a budget slot — `ls` the workdir or read the JSON before the first sheet call.
- **Two reads disagree on a COLOURWAY's name (navy vs black, cream vs beige) → settle it with a dominant-hue
  probe, not a third read.** Count the most common quantised colour over the product's centre band (`y 35–80 %`,
  `x 25–75 %`, skipping near-white pixels): `(24,24,24)` reads black, `(24,24,48)` reads navy. The colour word in
  the prompt's identity lock is both what the model draws and what the frame check tests, so name it from pixels —
  a read that disagreed with another read is a tie, and a tie is resolved by measurement.
- **When Fix NAMES the colour himself — in the order or in a reply to the board — his word wins outright.** A
  gateway/vision description of a translucent or neutral frame reads "crystal clear" while he calls it Flesh, and
  the board's `สีที่สวม:` line is a promise he signs off on: put HIS colour there and in the prompt's identity
  lock, use the hue probe only to corroborate (warm r>g>b vs neutral) or to word the prompt honestly, and never
  let a pre-analysis description pick the colourway for you.

## Photo-gate cap (from house-rules, 2026-12-08)
**Photo-gate cap: intake sheet + ONE candidate sheet (every ref and crop on it) + at most one locator read between
them = 3 before the board** — the board's identity/count questions ride on that verdict read
(`product-image-prep.md` → step 5), never as their own call; a gate that spends 6 forces the post sheet to run
on the over-budget exception. **The cap is pre-board only:** when that verdict read left countable identity
detail open (collar type, button count, waist type), ONE identity read of the ref may run after the approval
against the job's main budget — keep ≥2 calls for post (a 📝 job skips idcheck, so post needs the frame sheet
± a locator), and never guess those details into the prompt's identity lock instead: a wrong collar type there
is a paid regen, not a post fix.
- **Pictures belong to the product, not to a job (12-26, Kirby's case on a Zelda clip):** cover, sticker and refs come from this order's listing picture or the
  product's official packshot, never from another job's workdir (`kit.py` refuses it at `deliver`). An ad card is no sticker: no clean packshot = no sticker, say so in `--notes`.
