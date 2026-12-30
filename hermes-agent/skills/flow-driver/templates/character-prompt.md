# Create character — description prompt scaffold

Used from Flow's `Create character` flow (procedure + rename waits: `references/flow-steps.md` step 2).
One prompt = one character. Fill the `<…>` slots; keep every fixed phrase.

## Female roster style (default)

```
Portrait of a young Thai woman in her early 20s, sweet K-idol visual style. <hair: length, colour, parting/bangs or updo>. Wearing <outfit: top layer> over <under layer>. <expression>, looking at the camera. Soft studio lighting, plain <hue> backdrop, clean beauty-shot look, upper body, no text, no logo.
```

## Male variant (when Fix orders a male presenter)

```
Portrait of a young Thai man in his late 20s, K-idol visual style. <hair: short neat style + parting>. Wearing <top: e.g. navy blue polo shirt> over <under layer>. <expression>, looking at the camera. Soft studio lighting, plain <hue> backdrop, clean beauty-shot look, upper body, no text, no logo.
```

## Rules
- **Distinct slots per roster:** the hair style, wardrobe and backdrop hue must not duplicate any character already in THE roster this character belongs to (the main roster's used hues are listed in `references/flow-steps.md` step 2 — a second account has its own roster; check that one, not the main list).
- **No Thai text and no name in the description** — the name is set afterwards via `Edit name` (with the Angular wait sequence), never in the prompt.
- **No text/logo in the generated image** — keep the trailing `no text, no logo` clause.
- Same-day siblings in one batch must differ from EACH OTHER too (three characters created together = three distinct hair/outfit/hue combos).
- Character render shows no cost line; never quote a leftover video-confirm credit figure as its cost.
- **บ้านๆ faces (Fix 2026-12-28) go into `/opt/data/clips/characters/folk.txt` ONLY** (`name | look`, a man's look opens with `Thai man`), not
  female.txt / male.txt and not `character_roster`: those feed the normal roll. Prompt that worked first time: `Candid realistic portrait of an
  ordinary Thai <man/woman> in …, a friendly small-town neighbour, not a model. Sun-tanned skin with natural pores …, soft natural daylight,
  no retouching`. They are cast only for «ตัวละครบ้านๆ», never for «รีวิวถ่ายเอง» / «รีวิวบ้านๆ» (the look, rc-9). The name still starts with `น้อง` (the prompt name gate looks for it).
- After creation: every OTHER new character (not บ้านๆ) gets a `name | face, hair` line (from the portrait, no outfit) in
  `/opt/data/clips/characters/female.txt` (women) or `male.txt` (men) — `clipjob.py` refuses a 🧑 prompt without it.
  A MALE character's name also goes on its own line in `/opt/data/clips/characters/male.txt` (`clipjob.py pick-character` and `new` read that file, never the notes). Append the name to the project's `character_roster` in `/opt/data/clips/flow-state/<project-id>.json`, and verify the name appears BOTH on the Characters tiles and in the ingredients picker's Characters category before attaching it to a prompt. When Fix asks that new characters join the random presenter rotation, this append IS that step — and for a MALE also append a note naming him MALE to the same file's `notes` array, because that note is what the presenter random-pick reads to keep him out of the pool unless Fix explicitly asks for a man.

## Running the create flow (beyond `flow-steps.md` step 2)
- **Fastest route: one terminal script on one websocket** (import `Page` and `flow_target` from `scripts/flow_ws.py`; no `browser_exec`, so no
  blank-tab drift). At 1280 px, per character:
  1. `flow_chrome.py up <project url>`, then `Page.bringToFront`. JS-click the `Characters` leaf, `[aria-label="Add media menu"]`, then the
     `Create character` item; go on only when the URL ends in `/character`.
  2. Assert the editor is empty, focus it, one `Input.insertText`, compare whitespace-normalised text.
  3. Hit-test `Start generation`, click it once with `Input.dispatchMouseEvent`, poll every 5 s for `img[alt="Generated character image"]`.
  4. Fetch that image in-page (credentials) as base64 and decode it in Python; the 2720 px original goes on disk as a ~1376 px JPG.
     Look at it (age, defects, text) BEFORE naming, so a bad face is rerolled and never enters the lists.
  5. Select `input[placeholder="Character name"]`, `Input.insertText` the name, 1.5 s, Enter, 2.5 s, real click on `Done`.
  After the last one: reload the project, open the ingredients picker's `Characters`, scroll through it collecting card names (LAST line of each
  card) and require every new name; then `flow_chrome.py down`.
- **Write the recorded look from the finished portrait, not from the prompt:** the render can come out older than the age asked for, and the
  look line is copied word-for-word into every shot.
- **Confirm the page by URL, not by finding an editor.** The description box only exists on
  `/project/<pid>/character`; a bare `document.querySelector('div.ProseMirror')` is ALSO true of the project's own
  prompt box, so a click that did not navigate still "finds" an editor — and the description then lands in the
  MAIN prompt box. Recover by focusing it, selecting its contents and `execCommand('delete')` before retyping.
- **Never use `Format` as a click test.** It rewrites and expands whatever sits in the editor rather than
  appending, so your description is replaced by its own expansion.
- **`Start generation` and the top-right `Done` take real pointer events only** — route
  `Input.dispatchMouseEvent` (`mouseMoved` → `mousePressed` → `mouseReleased`) through `browser_cdp` with the
  page's `target_id`; `browser_exec`'s own `cdp()` can time out on `Input.*` — that timeout is the signal to move
  the event to the stateless `browser_cdp` tool, not evidence the page is dead. Their hit-test returns the child
  `MAT-ICON`, which is fine: click the button's centre.
  **A click that dispatches but changes nothing = diagnose before re-firing:** read `button.disabled` and
  `elementFromPoint(centre)` in the SAME call — a leftover overlay (an open picker/menu pane, `flow-loading-page`)
  disables the button and shifts its rect, so the hit-test answers a container DIV instead of the MAT-ICON and the
  old coordinates land on nothing. Escape-close the overlay (`rawKeyDown` + `keyUp`), re-read rect + `disabled` +
  hit-test, then click once; never re-fire the same coordinates twice without that read.
  Sidebar leaves and menu items DO take a JS click — but read the overlay text first, because each click toggles
  and a re-click closes the menu you just opened.
- **Verify the description box is EMPTY before `insertText`** (stripped length ≤ 1): the clear can silently fail
  and the insert then concatenates old + new (e.g. 400 + 365 = 765 chars). Recover with
  `range.selectNodeContents(pm)` + `execCommand('delete')`, re-check empty, then insert — and always compare the
  read-back length against the expected length, which is what catches a bad clear either way.
- **The name input is often already visible** on that page holding `Untitled character`: focus + select +
  `Input.insertText`, then the `flow-steps` wait sequence (fill → ~1.2 s → Enter → ~2 s → confirm), instead of
  hunting for an `Edit name` control.
- **Portrait out of Flow with no base64 round-trip:** in-page
  `fetch(img.currentSrc, {credentials:'include'})` → blob → an anchor with `download` → the file lands in ONE of
  the two Downloads dirs (`/opt/data/Downloads` or `/opt/data/home/Downloads` — never predict which; find it with
  `find … -name 'char_*' -mmin -5` across both). Copy it to `/opt/data/clips/characters/<name>.jpg` and run OCR on
  it (free) to confirm no stray text reached the portrait — a single low-confidence glyph (a `®` at 0.61) is
  usually a false positive on hair/detail: settle it with ONE vision read of that portrait before dropping it.

## Export an EXISTING character's portrait (no create flow)
`clipjob.py new --character <name>` refuses a roster name with **no portrait file on disk** — even when the shot
will describe the presenter in the prompt instead of attaching the chip, because that field is what the review and
the next clip's face-exclusion are keyed on. When the name already exists in Flow, download its tile instead of
running the create → rename → export cycle; create a character only for a look Fix's order demands.
- On the project page find the SPAN whose text is exactly the character's name, then climb to its `img`
  (`alt="Character thumbnail"`, e.g. 1376×768). Read the span text BEFORE climbing: a file saved under the wrong
  name passes every later check while poisoning that character's identity comparison.
- Pull the bytes in-page and carry them out as base64 — `fetch(img.currentSrc, {credentials:'include'})` →
  `blob.arrayBuffer()` → `btoa` → decode in Python. The src answers an HTML page to a cookie-less fetch, so only
  the in-page credentials fetch returns the picture; the anchor-`download` route above is the alternative when a
  download is available.
- Convert with PIL (the tile is usually WEBP), save as `/opt/data/clips/characters/<name>.jpg`, and OCR it (free)
  to confirm no stray text reached the image.
