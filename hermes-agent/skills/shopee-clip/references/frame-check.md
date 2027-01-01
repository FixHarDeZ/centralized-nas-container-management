# Frame check — defect classes, and running the gate when vision reads fail

Standing depth for SKILL.md step 10 (per-shot review). Step 10 owns WHAT to sample and the delivery format; this file owns the defect classes that decide the verdict and the workflow when `vision_analyze` itself is failing.

## The identity sheet (code-gated since 2026-11-19)
- `clipjob.py idcheck <job> K --raw <file>` writes `shot<K>_id.jpg` (up to 2 refs + frames at 5/25/45/65/85 % and
  the last frame, one row) and prints `ask_vision`. Ask that question AND this file's questions (Flow text, sub
  band, scale, planned action, presenter identity) in ONE `vision_analyze` of the sheet. `ready` refuses a Flow
  shot with refs until the sheet of THAT file exists and `--identity match|drift:…|count:…|presenter:…` is given.
  The value is exactly `match`, `drift:<product part>`, `count:<a part count that differs — compartments,
  buttons, pieces>` or `presenter:<how her face/hair differs from the portrait>`: prose after `match:` is refused.
  `count:` cannot be fixed in post, so the review puts 🔁 first (onesuper-basket 2026-11-22 shipped 2
  compartments vs 3). `presenter:` words the review line as the face, not the product (eucerin 2026-11-19).
  **📝 shots skip all of this** — Fix's reply is his review (`prompt-pack.md`); this file is for 🤖 shots and
  the post frame sheet.
- **`idcheck` says `ffmpeg made no identity sheet` and `mpeg1video … Picture size 0x0` / `Cannot determine format of input N` scrolls = one
  timestamp of the raw is corrupt** (hanze-uv35 shot 2, 1.80 s), not the sheet command. A clean full decode (`-f null -`) does not clear it, and a
  new download is the same bytes. Extract each sheet time by itself (`ffmpeg -ss <t> -i <raw> -frames:v 1 -update 1 f.jpg`, `ffprobe` it: the
  bad one is mpeg1video 0x0), re-encode the raw (`-c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p -c:a copy`), put it in the raw's place,
  run `idcheck` again. Never build the sheet by hand: `ready` wants the sheet of that file.
- **Pixel check (2026-11-25, 0 vision): `idcheck` also runs `scripts/prodcheck.py`** — it locates each ref in the
  shot (SIFT) and compares the product with ITSELF over time, band by band. `pixel.verdict: change` names the band
  and seconds (cal-d-protein-1mo: the boxes' navy bottom band went brown/pink at 3 s; the vision read said MATCH and
  misnamed the box). The question then asks about that band; `ready … --identity match` is refused until you add
  `--pixel-ok "<the hand / shadow / glare over it>"`, a real change is `--identity drift:<part, from s>`.
  `shot<K>_prod.jpg` = the product straightened at those moments. `no-match` (round, glossy, soft products) =
  nothing measured, not a pass. It cannot see a product wrong from its first frame — the parts check does.
- **Shape check (2026-12-20): `idcheck` also outlines the shot's product alone and compares it with the outline of the picture.** A `SHAPE
  CHECK` in `next` quotes both texts. The id sheet holds reference and shot in one picture, and there vision answers MATCH for another
  product (atmos, 2 of 2), so decide from the two texts: the same big part differs = `--identity drift:<part>`. `ready` puts the
  difference on Fix's review as ⚠️ either way. Silence is not a proof: it misses a product that is only thinner or flatter (yoobao 12-20).
- **Look check (2026-12-24): `idcheck` also shows the id sheet to Claude Opus 5.6** (`gameplay-clips/scripts/opusread.py`, Fix's Claude
  subscription, ~5 s) and asks what a buyer would notice after opening the parcel. `ready` puts it under the shot as `look`: ⚠️ with two
  differences (`wrong`), ℹ️ with one (`minor`). **`wrong` = `ready --identity match` is refused on that file since 12-28** (nine shots of 12-26..27 went
  out as a match over it): send it as `drift:<what differs>`, the refusal prints the argument. Fix reads the line and decides, he took many such
  shots as they were: no other gen and no question of your own. `LOOK_OK=1` only when the reference shows another colour / option than he ordered. `look: {"error"}` (quota, timeout) = go on without it, never retry by hand.
- **Hand count (2026-12-25, Fix «เหมือนมีมือมาเกิน 2 รอบละ»): `idcheck` also has Opus count the hands in one frame per 0.5 s** (✋ / 🧑, no child;
  ~10 s, 📝 files too). More than two = `HAND COUNT` in `next` and ⚠️ `hands` with the seconds on Fix's review. Look at those seconds yourself; you
  see it too = `--frame flag:limbs:<seconds>`. Never tell him the shot passed everything under that line. IU's own read passed three hands
  lasting 2.8 s (rolling-cart-4tier). `hands: {"error"}` = not counted, no retry by hand. The same read names the seconds with a
  person's face or head (`faces`). In ✋ that fails gate `person` (📝 too: the shot then waits for his ✅/🔁); in 🧑 it means nothing.
- **ℹ️ on the review = not measured:** `parts` could not read the shot, or the product is cloth (folds read as parts, a folded duvet as a
  wrong size). Look at that point yourself before `ready`.
- **Parts check (2026-12-13; `idcheck` takes ~1 min, run it with `timeout 180`): `idcheck` also runs `scripts/partcheck.py`.** Flow drew
  an ordinary phone with its cameras in a column for a whole shot (iphone-duo-slimcase-standout take 1) and the sheet
  read answered "consistently show the reference". The cause is the picture: with the reference and the shot in one
  image, vision describes one from the other, and it said MATCH even on big crops. So the script asks about the
  reference alone, then about the shot alone, and compares the answers itself. `parts.verdict: change` = three quizzes
  named the same part. Then ONE more `vision_analyze` (the job's budget grows by it) on `shot<K>_parts.jpg` (shot crops only) with `parts.ask_vision`
  word for word: it sees the `in the shot` option → `--identity drift:<part>`; it sees the `as sold` option →
  `--identity match --parts-ok "<its answer>"`. `ready` refuses a bare `match`. **Never settle a parts flag with a
  ref-and-frame pairing** (the framing rule below is for size and colour). `ok` / `unread` = no flag, not a pass: the
  sheet read still decides.
- **This read is the GATE, not a discretionary check — it runs even when `note`/`status` prints `vision N/budget … no more vision_analyze`.** That warning exists to stop the extra rounds (crop locators, chip zooms, a second opinion on a question the pixels already settled); an `--identity` verdict cannot be invented and `ready` refuses without one, so spend the read on the sheet, then `note` the overage and name what you cut to stay near budget.
- A product that changes BETWEEN frames is drift even when each frame looks plausible (aukey-pby92: silver →
  thick dark box with a big display → white, built-in cable turned into a loose one). DRIFT goes into the review
  as `❌ identity` with the part named; Fix decides.
- **A DRIFT verdict read off the idcheck SHEET is a screening, not the verdict — and its usual false positive is
  shot framing.** The sheet pairs a large ref tile with ~150 px shot tiles, so a wider shot (product smaller in
  frame) reads as `base shape / post thickness / head size / product size changed` on every tile at once while the
  structure is identical. Before recording `--identity drift`, pair the ref with one FULL-resolution frame of that
  shot (same height, side by side) and ask the structural question only — parts present, counts, proportions of the
  product against ITSELF — explicitly splitting the two: `is the product RESHAPED, or just SMALLER in this shot's
  framing?` Smaller-in-frame = framing, record `match`; a part that differs on the full-res pairing = real drift.
  **The same screening misreads COLOUR at tile size.** A ~150 px shot tile turned a blue-grey plaid with a teal
  lining into `monochrome grey — matches the OTHER reference` on two shots of the same job, while the full-res
  ref-vs-frame pair read the identical colourway both times: so a sheet verdict of `wrong colourway` / `wrong
  lining colour` goes through that same full-res pairing (ask for the exact plaid and lining colours there)
  before it becomes `--identity drift`. The same tile-size misread turns a BLACK product cut-out sticker into
  `the white variant`: settle a sticker's colour/variant on a `crop` of the element's own region from the actual
  frame, never on the sheet tile. On a worn garment the lining can be in shadow or simply out of view at
  that frame — that is `match`, not a colour flip.
  **A colour / panel claim can be closed FREE, without spending the pairing, when the graphics pass already located
  the product:** `autogfx`'s `gfx.json` carries `product_boxes` (one rect per beat), so count the claimed hue inside
  those rects on one frame per beat and run the same predicate over `ref1.jpg`'s product region. A share comparable
  to the reference on every beat refutes "the panel / colour is gone" outright (the tile read was at fault); only a
  zero share across every beat supports the claim, and only that earns the full-res pairing.
  Conversely a full-res pairing that finds every part matching overrides the sheet's drift call the same way —
  the pixels decide, never the tile read. The confirmation runs BOTH ways: a part the tile claims is PRESENT is
  not cleared until the full-res pairing shows it either.
  **The same screening turns a WORN garment into a HELD one** — a ~150 px tile of a presenter in a hoodie read
  `she holds the hoodie up` while full-res frames showed it on her body (the chip outfit she no longer wears
  still read as her outfit at tile size). For apparel, put `is she WEARING it, or HOLDING it while wearing
  something else?` on the full-res pairing alongside the structural question, and let that answer overrule the
  sheet: wearing vs held decides both the identity verdict and whether the planned action (wear/fit beats) happened.
- **The product's own mechanism moving as the board planned is NOT drift** — a clicker's halves springing apart,
  a lid opening, a fold unfolding all change the silhouette between frames while the object is doing exactly what
  the storyboard asked. Check the planned-action answer in the same read before flagging: drift is a part or
  appearance changing that the board did NOT plan (colour flip, port gone, thickness changed), not the object
  performing its action.

## Defect classes
- **When Fix names the time range of a defect, re-sample THAT range at ~280 px tiles and ask COUNT questions — a
  generic "is the product deformed?" read at thumbnail scale passes defects he can plainly see.** Ask literally,
  per frame: `how many <product>s, how many hands, NORMAL or DISTORTED:<what>` — counting catches extra or fused
  parts (a second hand appearing on the grip, a second tool entering frame) that a shape question on 150 px tiles
  answers NONE. His window is an estimate of where he paused, not a frame number: extend it a few seconds each way
  until two consecutive clean frames bookend the defect before cutting anything.
- **Build every sheet with `scripts/postsheet.py`** (`--out <sheet.jpg>` is REQUIRED — the script dies on `the following arguments are required: --out`; plus `--at T=label`, `--zoom T=x0,y0,x1,y1`; labels in a gutter, vision-sized JPEG, prints the ASK line below) — never a scratch sheet script.

## Product identity (📝 post sheet, deli-cs36 2026-12-06)
- `--identity drift:<what>@<s>` names the difference you saw and when. A line that only says what the reference is (`drift:ref-is-ad-card`) is
  refused: samsung-odyssey-g3 (a 16:9 screen drawn almost square) and tixx-carpet-17000 (a long low machine drawn as an upright drum) went out with it on 12-26.
- `ready` on Fix's own 📝 file compares it with the reference by itself (Opus, `gates.look`) and tells him in the "รับแล้ว" message; it never stops the job. What
  it saw belongs in `--identity drift:…` too, unless your own read of the sheet says it is wrong.
- A vision read of the printing on an ad card is no proof (it made up a title, IU 12-26): ask about structure only, parts, colours, proportions.
- 📝 shots skip idcheck (Fix's file is his review), so the ONE post-sheet read also compares the product with its photo:
  `postsheet.py <final> --ref <workdir>/ref1.jpg --every 1.5 --out <sheet.jpg> [--at …]` puts REF first and samples the whole clip (the
  deli drill showed at 2-4 s and 6-7 s, between the pill and sub moments). Its ASK line carries the identity question.
  **The reference side of that comparison is the INTAKE's description of `refN.jpg` — never spend a call re-reading
  the reference photo to settle colour/variant** (the intake sheet already described it); spend the budget on the
  zoomed RENDERED frame, which is the side that can actually be a defect.
  **Put every burned element on that SAME sheet with `--at <start+0.3>=<label>`** (headline, product sticker,
  sparkle — times from `report.json` / `gfx.json`): the `--every` cadence falls between the windows of a ~1 s
  element, so a separate element sheet costs a second read the budget rarely has — one read then settles
  identity, element presence, stacked subs and no-price together (name our overlays in the question per the
  rule above). Build it with `postsheet.py`, never a scratch sheet.
- `deliver --identity match` or `--identity "drift:<what>@<s>"` is required on a 📝 job with refs; a drift is not a
  refusal — it goes into the log and to Fix as one ℹ️ note (post cannot fix it; a regen is his call and his credits).
- **A contact sheet's own filename/timestamp labels are annotations, not on-screen text — say so in the question.** Otherwise the reader reports `f1.jpg @ 0.5s` as a caption the video drew, which reads as a text defect that does not exist. Name the labels as sheet furniture in the prompt ("the text above each frame is my label, not part of the video"), and treat any text answer that quotes a filename as the annotation, not the clip.
- **Name every element WE burn before asking what else is on screen — or the read reports ours as Flow-drawn text.**
  The sub band is the usual false positive (a pastel-yellow Thai line read as "extra orange Thai text at the
  bottom"), then our own headline and product sticker: enumerate them with their positions ("the Thai subtitle at
  the bottom, the EN pill, the Thai headline near the top and the product cut-out are mine and expected") in the
  same question, so the Flow-text answer is only what is OUTSIDE that list. Naming three overlays and forgetting
  the subs buys a text-defect report about our own subtitles.
- **A geometry verdict read off a SHEET is not a verdict — confirm it on the pixels of the actual frame.** The sheet's own black label bar sits directly above each tile, so a reader reports `hair cut flat by the top edge` on a frame whose top rows hold zero dark pixels, and the same furniture reads as a dark border or a shadow. Before any "cut / touching the edge / clipped" claim enters a review, crop that edge straight from the video (`-vf crop=720:220:0:0`) and count dark pixels (luminance < 90) across the subject's columns in the top ~30 rows: zero = background there = CLEAR, a wide span = genuinely cut. Pixel counts decide geometry; vision reads decide presence, wording and identity.
- **Brand text printed on the object is not Flow-drawn on-screen text — settle it with a TIME SWEEP, not a read.** OCR the same band (top ~240 px) at 4–6 timestamps with RapidOCR: a string whose bbox MOVES between frames and vanishes once the object leaves frame is print on the product the presenter holds (the ON-SCREEN TEXT: NONE clause binds overlays, not the object), while a string pinned at fixed coordinates is a Flow overlay and a real text defect. A single frame cannot tell them apart — both read as floating text — so a one-frame "stray text" verdict is never reportable, and calling product print a defect costs a paid regen of a shot that was correct.
- **A tile-scale sheet read reporting text or a logo the model drew on a background PROP (a monitor screen, a sign) is a SCREENING — one full-res frame of that region decides, in either direction.** Tile scale invents glyphs from glows and lighting (a blank monitor came back as `blue B + additional text` on a ~300 px post sheet and BLANK on the full-res frame at the same time), so a prop-text presence claim needs a full-res read that QUOTES the string before it enters a report in either direction; a full frame that quotes nothing = clear. Same family as the geometry rule above: sheets screen, the frame decides.
- **A price-shaped detail IS a price.** A yellow/green shop sticker on the case's shrink wrap — or any price tag the model paints onto the product — counts as a price defect even when its figures are illegible. Report it as a sticker with its frame time; never fold it into "no price reached the screen", and never quote a figure you could not read. Both directions matter: an unread price must not be claimed present, and a present price-shaped tag must not be reported away.
- **A zoom settles only the frame it zoomed.** Two frames of the SAME date caption can return different years (2026 vs 2020) while both read the same Thai day/month line — the year is the model's preferred silent swap. When zooms disagree on a digit, that date's year is UNREADABLE: give Fix both candidates plus the brief's date, and do NOT pick the candidate that matches the brief — a hallucinated digit matching the brief is indistinguishable from the real one.
- **Two reads of ONE zoomed crop disagreeing about a printed detail is a cue to change the FRAME, not the wording.** Re-asking the same crop buys a third guess — instead sample a different frame where the product is held larger and ask the identical pointed question ("is there a red band across the case's top edge, transcribe it"). Agreement between two such frames is the verdict; continued disagreement means the detail is illegible, so quote every candidate with its frame time and let Fix judge from the clip. Never clear a frame on the single read that happened to agree with the brief.
- **A printed GAME TITLE that full-frame reads report as a different instalment is an OCR guess, not a wrong-game defect — and the numeral stays unverifiable even zoomed, so settle instalment identity on the ARTWORK, not the lettering.** Stylised cover lettering makes full-frame reads substitute the franchise's better-known entry (plus an invented subtitle) on the very frames where a zoom of the title region reads the product's own title, and a zoomed stylised numeral flips V/VI between calls while the panel artwork never moves. The discriminator is the panel content — the specific characters/animals/vehicles and the border colour — read off ONE labelled sheet carrying the frame crop, your reference crop, and the official cover art downloaded from the publisher or a wiki as controls: ask which control each crop matches BY ITS SUBJECTS, never "is it V or VI". Settle YOUR REFERENCE against the official art FIRST — reads of the reference flip the same way, and a clip judged against a misread reference is wrong in either direction — and treat title/numeral disagreement across reads as illegibility: quote every candidate with its frame time, never present the more famous title as what is on screen. **When a regen whose prompt explicitly named the cover spec reproduces the identical wrong artwork, the reference chip is being ignored, not misread:** report that to Fix with the credits spent and wait for his call — do not queue another regen on the same lever.
- **A printed STICKER whose text returns a NEW Thai string on every read is ILLEGIBLE — including shop-name-shaped strings.** Language-support notices and distributor seals read back as a different (sometimes store-shaped) name per read; the no-shop-name rule is violated only when two reads agree on a name. Report the candidates with frame times for Fix to judge from the clip: never fold an unread sticker into "no shop name reached the screen", and never assert the violation off one read either.
- **An on-screen SPEC the brief never stated is a factual defect of the same weight as a wrong date.** The model invents ratings and numbers that look native (`IPX6 Water` from a brief that only said กันน้ำ, a capacity, a size, a count), and the invented figure reaches the buyer as a claim. Compare every caption's claimed spec against the brief word by word, not just its digits: report it with its frame time as "ไม่ได้ระบุใน brief", and in the fix swap it for the brief's own wording (`Water Proof`) rather than deleting the beat. The other direction binds too — do not strip a spec that IS in the brief just because it looks like a number.
- **The PRODUCT itself can drift between shots while presenter, set and captions stay matched** — a transparent shell turns opaque, a printed LED strip, port or window disappears at one beat, because every shot is re-drawn from the reference rather than re-used. So ask each sampled frame the same property question the brief makes load-bearing (shell type, visible display/LED, ports, colourway, cover art) and, when the answer changes across frames, report the exact frame time and which property changed. Prevention belongs in the prompt, not only the check: a `PRODUCT LOCK` line naming the properties that must be visible in EVERY shot, repeated verbatim in each scene, is what keeps a key selling point from vanishing mid-clip.
- **The reference-vs-render identity comparison on a small source is a verdict for the shot it examines, not only a gate before the next submit.** A reference under ~1000 px gets redrawn as a plausible lookalike, so a part can come back wrong in EVERY frame while the render stays internally consistent — every between-frame question then passes on the same wrong part. When that side-by-side answers DRIFT on a structural part (display block, port count, strap, proportions), it goes to Fix in that shot's review message as a flag naming the part; only a clean comparison clears the next submit. Prevention is the product-structure block in the prompt (exact part counts plus the part's own look), which is what pins what the model otherwise redraws.
- **A product drawn at the wrong real-world scale fails the clip even when every shape question passes.** A kids' drawer unit rendered wardrobe-tall answers the drawer-count questions correctly and still fails Fix's review (size เลือกเกินจริงไปมาก). Prevention is prompt-side: shots.json `size` (a body anchor in words, `its roof reaches only her HIP when she stands beside it`; `templates/clip-prompt.md` → Real size). `scalecheck.py` measures it in `ready` (product ÷ face ≈ cm vs `clipjob.py size`, + the in-shot jump) — a `scale` gate note is a measurement to look at, not a guess. Verify per frame by asking where the product's top lands on the presenter (knees / hip / chest) against the reference photo's proportions, and report the frame time when it moves.
  **When the reference has no person in it (packshot / ad crop) the ratio has no counter-anchor: its denominator is her
  face, which moves with the shot's framing, so a 2x reading can sit beside a natural palm-sized hold.** Adjudicate a
  failed scale gate on the full-res ref-vs-frame pairing with a hand anchor — `does it fit entirely inside her closed
  hand, or does it overflow it?` — and take that verdict, never the ratio alone, to Fix; the same pairing is what clears
  a sheet read calling the product `miniature` or `full-size`, which is the framing artifact above.
- **A full-frame read that reports a shop watermark or platform logo needs a ZOOM of that exact corner before it enters the delivery in EITHER direction.** A caption-height decorative graphic (a sparkle, star or sticker beside the caption) reads as a Shopee-style shopping-bag logo at full-frame scale, while a small real corner badge can vanish inside a prose description — so crop that corner (`ffmpeg -vf crop=W:H:X:Y,scale=2*`) and re-read it: only what survives the zoom is reportable, exactly as for price and date claims. A watermark verdict off one full-frame read is never a verdict — not to assert the violation, and not to clear the frame either.
- **Report which prompt-requested captions actually rendered.** The agent rewrite picks its own caption set and can silently drop a caption you asked for (a date caption like `Restock 24 Nov` never appearing while the other beats caption fine): absence is not a content defect, but the delivery names it — Fix needs to know the on-screen info carries less than the prompt asked, and a dropped date is exactly the claim a buyer looks for.
- **Garbled engraving on the product is not an on-screen-text defect when the real product carries engraving there.** Vision flags a lid's embossed brand mark (`KATHY AMREZ` re-drawn as `KATHYAMREZ`/`AVYA`) as "pseudo-text" because it applies the ON-SCREEN TEXT: NONE clause to the object itself. Check the source photo: if the real product has a mark in that spot, the re-drawn mark is product fidelity. At most, name it as "engraving reads soft" in the review. Only captions, overlays and invented labels count as text defects.
- **Presenter identity is a frame-check question on every P/R shot. Ask it about shot 1 BEFORE the review send (Fix caught it 2026-11-09: น้องเนย was attached, but the presenter rendered as น้องมิ้นท์ from shot 1 onward).** The chip alt only reads `Character ingredient image`, so it cannot prove which character is attached. **Settle WHICH file each chip is with pixels first — `flow-driver/scripts/chip_read.py`, no vision call:** `… chip_read.py --expect <ref> --expect /opt/data/clips/characters/<name>.jpg --pool-dir /opt/data/clips/characters --out <workdir>/chipsK.json` (whole command: `flow-browser-env.md` → A chip's name) → exit 0 = every chip is the file you intended, exit 1 = fix the attach (no read), exit 3 = ONE vision read of only the chip it could not separate. The zoom it replaced cost one vision call per attach, which is what spends a job's budget before the frame sheet. Then put the chip image and the rendered frame side by side in ONE vision call and ask whether they show the same person (hair, face, outfit) — chip_read proves what was ATTACHED, that pairing proves Flow HONOURED it; neither answers the other. **Compare on a frame where her FACE is unobstructed:** when she holds the product in front of her chin the same pair answers DIFFERENT (it guesses at age and outfit through the occlusion), while the face-clear frame answers SAME on every feature — so sample for a clear-face moment first, and let the clear-face read overrule the occluded one (the zoom rule above, applied to identity). **Getting the chip when nothing local has it:** over CDP on the open Flow project, click the `Characters` button, then walk each name `SPAN` up to ~5 ancestors for its `img.src` — each tile URL carries its OWN `Signature`, so copying one tile's query string onto another returns a 337-byte error body; download every full URL, lay the N cards out as a numbered PIL grid beside the rendered face, and ask which NUMBER matches. **A grid pick alone is not a verdict:** confirm with a second two-panel VIDEO-vs-chosen-card read; when the two disagree, identity is UNSETTLED — report it as unsettled with both candidates, never as a settled mismatch. A CHARACTER chip's `img.src` serves an HTML page instead of an image to a cookie-less fetch, so when the fetched bytes are HTML, crop the chip rect out of a prompt-box screenshot (PIL, 5–6x LANCZOS) and use that zoom. A mismatch is a defect: report it in the review message with the re-gen cost. In manual mode, name the character Fix must attach, and run the same comparison on his render.
- **When the chip and the render disagree, settle WHICH is wrong before reporting it — the two causes need different fixes.** Lay every roster portrait out as one numbered sheet (TILE 1..N) — numbered ONLY: printing the Thai names under
the tiles invites the reader to invent a Latin name in their place, and an invented name reads like a verdict;
keep the name↔number map in your code — beside one face-clear rendered frame and ask `which tile matches the
VIDEO tile, or NONE`: a match means the portrait file on disk is a wrong crop (repair the portrait before any
regen), while NONE means Flow rendered a face outside the roster — **but only once the chosen character's OWN
portrait file was among the tiles**: `/opt/data/clips/characters/` can lag `character_roster`, and without that
file the grid never tested the one name that matters, so confirm the file first; if it is missing, fetch that
character's chip over CDP and compare against it, or report identity as unresolved. When the grid really is
complete, NONE = the chip was never attached or not honoured, so the fix is the attach step, and another generation on the same setup returns the same stranger. Report the outcome with the mismatch; a regen spent on the wrong cause costs credits and changes nothing.
- **Ask each shot whether its planned ACTION happened, prop state included.** A presenter result shot can pass on look and voiceover while the compact stays closed and the eye and lip touches never happen, so the voiceover (`แก้ม ตา และปาก`) claims what the frames do not show. Put the planned action in the vision question verbatim, including open/closed state and each touch point. A miss is a defect for the review message, offered as a choice between keeping it (0 credits) and re-generating it (with the cost).
- **Thai captions read at thumbnail scale are not evidence of their wording.** Contact sheets and downscaled frames make the model misread Thai subtitles (a line that says `ดูหนัง` returns as `ดูหนิ่ง`). Use a contact sheet only to locate candidate time windows. Before a caption is reported as wrong, or passed, crop it at full resolution (`ffmpeg -ss T -i clip -frames:v 1`) and read that crop alone.
- **A printed spec on the PRODUCT at full-frame scale is equally not evidence — the label ZOOM overrules it.** A full-frame read of a softener jug's label returned `2000 ml` (drift flag vs the reference's `3000 ml`) while a LANCZOS zoom of the label region on the SAME frame returned `3000 ml.` and the variant name correctly. Volume, model and variant text printed on the product are read from a zoom of the label (PIL mask of the label hue, or crop the label rect, 3–4× upscale); a full-frame reading of small printed digits is a guess and never enters a verdict in either direction — it must not raise a drift flag, and it must not clear one.
- **Overlay text whose intended string is on disk (`gfx.json` headline, `subs.ass`, pills) is checked AGAINST that string, never transcribed blind — one line per crop.** Give the reader the candidate from the plan and ask MATCH/MISMATCH glyph-by-glyph on a `crop` of that single line's y band (y and size come from the gfx entry) at ~3×: free transcription of stylized Thai overlay invents a new syllable set on every call, and a full-band crop reads worse than a line crop. When candidate and reader disagree, the frame-change rule above applies — confirm on a second frame's crop before reporting a mismatch; never ship a mismatch verdict resting on one read. **For EN pills (Latin, and the ≤2-word / price-like gate turns on the exact printed string) skip vision: crop the pill band (`y 190–260` of the 1280 frame) at each pill's time from `work/timeline_v5.json` and RapidOCR it** — OCR returns the printed words verbatim, so `THIS SCENE` / `Link below!` and any digit or `%` come out as fact rather than a read; reserve vision for the Thai overlay lines and for presence/position questions.
- **A caption that lives only in the hook window (first ~2 s) survives mid/late sampling.** Frames at 4.5/8.0/9.3 s read clean while a Thai caption sat on screen from 0.3–2.0 s, so one of your samples must fall inside 0–2 s — and a text-ABSENCE verdict needs a band sweep, not full frames: crop the top and bottom ~260 px at 10–12 timestamps (`ffmpeg -ss T -i clip -frames:v 1 -vf crop=720:260:0:0`, and `crop=720:260:0:1020` for the bottom), tile each set `4x3`, and read every cell for presence. Two reads returning different strings for the same band mean the text is present but illegible (rule above): report the window, never the wording.
- **Count physical parts (tiers / slots / drawers) from a FULL frame, never from a crop.** A crop placed by eye clips the object, and wire racks are the worst case: thin rods drop out at the crop edge, so the SAME frame read through different crops returns 3, then 4, then 5 slots — each read internally consistent and all of them wrong. Take the count from one full-resolution frame (`count every slot top to bottom, including empty ones`), and use a crop only to confirm a specific ACTION (board seated, lid slotted into which slot). When a full frame and a crop disagree on the count, the crop is at fault: re-derive from the full frame and stop re-reading the crop — a second crop read buys another guess, not a verdict. Two FULL frames disagreeing with each other are likewise no arbiter: the reference photo of the real product is the only image that cannot be a render defect, so settle the count there — unless the reference shows SEVERAL units (a listing shot with two sizes side by side), which arbitrates nothing: settle that case on a crop that frames the WHOLE rendered unit edge to edge, and a crop that answers `CROP MISSES` is not a read — re-cut it wider (a full-width band across the object's rows) and ask once, never re-ask the same crop. Never count a part the clip is MOVING — spinning blades behind a wire grille blur into a plausible extra blade — take it from the last frame before the motion starts and confirm against the reference. Report occupancy, not just the count (`4 of 5 slots used`), so Fix sees what the clip actually shows. When the FIRST review sheet flags a count, confirm on a SECOND sheet spread across the clip's timeline before the verdict and name which frames carry the extras — extras appear and vanish between beats, so a count is a per-frame fact, never a clip-wide one.
- **A wordmark or logo that is mid-animation at the sampled frame is not a truncated product name.** Logo reveals and wipes are partial by design. Re-sample about 1 s later before flagging it, and report it as a flag only when the settled frame is also wrong.
- **Consistent ABSENCE of a reference token across every independent read is a flag, not a pass.** The illegibility rules say quote candidates and let Fix judge — but when frames and zooms keep returning a slot-by-slot near-miss (`OMEGA … DAILY` with a different third word each read) and NEVER the reference's own word (`TRIPLE`) that the previously approved shot showed clearly, the pattern itself goes into `--frame flag:` with its frame times. Small print at 720p (~200 px label) makes each single read a guess; only the pattern — same slots agreeing, reference token never appearing on any frame — is reportable, never one read alone.
- **LIMBS / FLOAT are asked on every 🧑 / ✋ shot (Fix 2026-12-01).** `idcheck` appends the question on those modes:
  more than two arms or hands, an arm with no shoulder behind it, a hand growing out of the product = `--frame
  flag:limbs:<tiles>`; a product hanging in the air with nothing under it = `flag:float:<tiles>`. A sheet tile is
  ~360 px: confirm a hit on one full-res frame before the flag goes out (same rule as ✋ anatomy). The prompt side
  is the Hands ledger (`templates/clip-prompt.md`); a flag here with a ledger that passed = Flow ignored it → regen.
- **LEFTOVER / POP-IN are asked with it (Fix 2026-12-14).** A shot that picks the product up: look at the spot it stood on
  in the tiles before and after. Another one like it (or its base) still there = `--frame flag:leftover:<tiles>`; held
  without ever having been visible = `flag:pop-in:<tiles>`. msi-crosshair r2 was approved with a second laptop under the
  lifted one. 🔁 on the same prompt is a coin toss (3 of 4 takes had it): rewrite the beat first, `templates/clip-prompt.md` → Lifting the product.
- **A hand-held product parked at chest height is a framing defect, asked on every P/R shot.** The subtitle band (y 700–835 of 1280, 55–65 % down the frame) is burned over that height in post, so the label ends up under the Thai text (venita-sunscreen 2026-11-16: `SPF 50 PA+++` covered for 7 of 10 s; no script gate sees it). Add to the 3-frame question: `is the product's label between 55 % and 65 % of the frame height?` Yes on 2 of 3 frames = tell Fix in the review message (`ฉลากจะอยู่ใต้ซับ`) with 🔁 as his option; it is his call, not an automatic re-gen. Prevention is the holding-height line in `templates/clip-prompt.md`.
- The rest of the verdict rules (caption garble = defect, claim-word flips, stray props, cover-art fidelity, multi-scene seam continuity) stay in SKILL.md step 10.

## Sending the review
- **One shot's `ready` at a time.** Two review keyboards in flight make the answer ambiguous (which ✅/🔁 is he tapping?), so shot K's review goes out only after shot K−1 is decided; run shot K+1's frame checks while he answers, so the wait costs nothing.
- **A shot flag's `clarify` that times out is the zero-spend KEEP, and it must be recorded:** run
  `clipjob.py decide <job> K approve` before moving on, or the shot stays `in_review` and `deliver` refuses
  with "unapproved shot" long after the run stopped being able to ask. Same for report flags at delivery:
  `--ack "<flag>=zero-spend default (clarify timed out)"` — the ack must say it was the timeout default, never
  that Fix chose it.

## Locating a crop
A crop guessed from memory lands on the wrong region (a torso where the fan head was) and burns a vision call.
- **Probe the pixels FIRST whenever the target has a detectable signature** — a saturated product hue, a near-white
  cord/strap, dark printed marks on a light body: mask the predicate over a step-2 PIL scan, take the mask's bbox,
  pad outward, cut — zero vision round-trips. Require a per-row AND per-column hit-count floor (≥6) so scattered
  matches do not set the bbox: a loose hue range also catches a burned-in pill/subtitle fill and antialiased text,
  which returns a bbox spanning the full frame width; tighten the predicate (raise the red floor, lower the green/
  blue ceilings) until the mask sits on the product alone. A grid-sheet vision bbox came back in the wrong region
  even with coordinate labels drawn on the sheet, so treat vision's box as a guess to be corrected by the probe,
  never as the cut line.
- With no usable signature: `ffmpeg -i f.jpg -vf "drawgrid=w=80:h=80:t=1:c=red@0.6" fg.jpg`, ask vision for the
  pixel bbox `[x1,y1,x2,y2]` of the target using the grid lines as the ruler, then `crop=W:H:X:Y,scale=4*` from those
  numbers. Bbox estimates run generous — pad rather than tighten, and re-ask with a narrower question if the crop
  misses; the goal is landing on the right object, not a tight frame.
- Either way, close with ONE vision call on the CUT crop asking what it shows — the crop itself is the verdict that
  the region was right; a wrong box that nobody verified costs a full rebuild round later.

## When vision reads fail mid-run
- Send vision a small JPEG (`scripts/vprep.py <img>` → `<img>.v.jpg`), one `vision_analyze` per tool batch. Before a message that ends the turn on a question only Fix can answer: `clipjob.py wait <job> "<what is needed>"`; a job that is still your move does not end the turn (run-mode-gates → Turn gate).
- A provider-level `vision_analyze` failure (HTTP 400 naming an unsupported model, or repeated timeouts) is a transient work-stop, not a dead run — and never a serial-retry loop: probe once, then move on.
  - "Probe once" = re-send the SAME sheet downscaled to ≤1800 px wide with a one-line question (a full-resolution 2880 px sheet times out on its size, and the resized copy answers in seconds), then — only if that fails — ONE retry with the question cut to its core: a timeout on a large multi-tile sheet is often the long question rather than the provider, and the same image can return normally under a 1-line question. If that trimmed probe also fails, the provider is down — move on, no third attempt.
- Everything except the pixel gate runs without vision: render poll, download, `verify-clip.py`, log/state writes, and the next clip's submit. Do that work while the provider recovers, then slot the pending frame reads back in.
- If it never recovers in this run, state exactly which frame times went unread in the delivery — an unrun frame check is reported as NOT RUN, never as clean and never as an implied pass.

## Past the vision budget
Decide from substitutes and `note` which you used: RapidOCR boxes for text bounding boxes (card/logo layout, crop
margins), row/column brightness probes for edges and for "is there content up here", a 10 ms RMS envelope for
audio cut timing, pixel-diff means for "did that overlay render". The post frame sheet and the cover read are not
optional: when the count says the budget is spent, check `clipjob.py status <job>` → `vision` first (a queued
job's count was inflated by the job ahead until 2026-11-27).

## Own frame reads
(from `house-rules.md` → Vision budget, 2026-11-30)

Frames you pull yourself to place a beat or identify a product count the same way: ONE labelled sheet of ~8
frames answers every beat (when she lifts the product, where the graphics can go) in a single call, and a
printed TITLE is settled by ONE full-res frame — a sheet tile substitutes the nearest real product name for a
stylised one (`presenter-graphics.md` → Lessons). Prefer a pixel probe (hue/row profiles) over either when the
question is a coordinate.

- **A timed-out sheet read is rebuilt, never resent as is:** crop to the tiles that carry the question and stay
  ≤ ~1200 px, then read once — the timeout already burned one call, so the rebuild is the sheet slot's one retry
  (the same rule `poster-cover.md` applies to a `check_sheet` timeout). If it times out again, settle from pixels:
  element presence = region pixel count at a time inside its window vs outside it (0 vision) — read the ASS colours
  from `graphics_layer.py` `COL` as `&HBBGGRR` (mint `&H26C98A` is RGB(138,201,38) GREEN), or a probe written from
  the name alone ("mint/teal") returns 0 on an element that is drawn and confirmed.

## 🤖 per-shot review (router step 10; moved here 2026-12-08)
- **Never `ingest` a 🤖 file** (the driver's download, or the mp4 Fix sends when it failed): `ingest` is for his 📝 files and starts the
  ~28 min AI sharpen. Already started: `clipjob.py ai-skip <job>` leaves the plain 720p copy.
- `ready` leaves the shot `in_review` and `assemble-check` refuses until each one is `approved`: his ✅ → `decide <job> K approve`.

- **The `face` gate (2026-12-19, `scripts/facematch.py`, 0 credits, 0 vision)** runs inside `ready` on a 🧑 shot: the face against the
  character's portrait (best frame < 0.363 = another person) and against the shot before (median < 0.48). It fails = Fix reads it
  in the review before his tap; your own "same man" read never overrules it. matikaili-wrench: vision said match twice, the
  faces measured 0.31 and 0.41. He approves it anyway = the next shot starts from that frame with the character chip out.
- `ready` with `pass=false` (scale, identity, face) still went to Fix with its ✅/🔁: no second `clarify` with the same flags (his ✅ cancels it). End the turn, act on his tap.
- The scale gate compares with the LARGEST size on the job: a range (S–XL) gets the XL figure and a smaller one fails. Give `clipjob.py size` the size the board shows.

- **Listen to every 🧑 shot before `ready`: no gate and no frame sheet sees a dropped line.** Run `gameplay-clips/scripts/asr_th.py <raw>` and compare with the board's
  พากย์: first phrase there? last word whole? Flow can leave the opening seconds silent or cut the last phrase mid-word, and `ready` still says `pass: true`. A first
  phrase the ASR lacks: check the loudness of those seconds (a steady level far under the speech = nobody speaks; near the speech level = the ASR misheard).
  A missing line goes into the review message, before Fix taps: after his ✅ it can only be patched in post (`presenter-single-scene-post.md` step 2).

The frame checks above first. `clipjob.py idcheck
<job> K --raw <file>` → ONE vision call on its sheet: its `ask_vision` + the frame-check questions (Flow
text, sub band, scale, planned action). Then `clipjob.py ready <job> K --raw <file> --frame pass|flag:<what>
--identity match|drift:<part>|count:<2 vs 3 …>|presenter:<face/hair>`. `count:` = a part count differs (post cannot fix it; 🔁 goes first). ready runs ffprobe + (🧑)
the repeats/link gates and sends ✅/🔁; a failed send → `ready <job> K --resend`. `ready` sends the
review itself: read `clipjob.py status` (`last`: `ready shot K pass=…`) first, a `--resend` after a send that worked puts a
second review keyboard in Fix's chat.
`decide --text` = button text only; his typed order → `clipjob.py decide <job> K approve|regen`. Never hand-edit the job JSON. On 🔁 regenerate via flow-driver;
a regen that repeats the defect = stop: name it, credits spent, zero-credit options, wait for Fix.
A 🔁 on shot K also asks Fix keep/regen for an already rendered shot K+1 (its start frame is gone); wait
for that tap too. Shot 2 may render while shot 1 is reviewed only when shot 1 passed every gate.
