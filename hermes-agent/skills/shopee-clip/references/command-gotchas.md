# Command gotchas (IU's live notes 12-15 → 12-17, ported 2026-12-17)

> Moved here from IU's live edits of the router (router budget). Each line is a refusal or a wasted round-trip that
> happened on a real job. Grep for the command name before running it a second way.

## Intake and board
- **Duplicate check:** match the `"product"` field, not the whole row (a plain grep also hits YouTube `watch?v=` URLs in
  `notes`): `grep -i '"product": "[^"]*<type noun>' /opt/data/clips/logs/clip-log.jsonl`.
- **Hook claims must match the product (IU 12-20, 12-26):** `pick-hook` rotates and knows no product facts (a co-op hook on a single-player
  game). A claim the listing does not support = another id of the same section, or a line for this product stamped `custom-<slug>-N`
  with the same `--hook-id` flag.
- **Skincare / beauty hooks:** `perf.py pick-hook --category beauty` returns a valid id (`beauty-N`); use it and stamp that id.
- **`vofit` counts characters:** a 10 s shot needs 95–120 (the last shot 95–115), 8 s = 76–96 / 76–92. Run it, do not count by eye.
- **Never cut a helper's output with `head -c` (`pick-character`, 12-26):** `look` sits past the first ~800 bytes. A look written from memory
  (or another girl's: nextool-gemini-s30e) is refused by `shots`; the printed `look` and the one `shots` wants are the same line of female.txt.
- **Board draft:** paste `photo_line`, `shape_line` and the 💳 `credits_line` of `board --check` into board.txt before the stamp.
- **Basket words are a link CTA** (`ปักตะกร้า`, `ใส่ตะกร้า`, `กดลิงก์`): `board --check` and the stamp refuse them in the board's พากย์
  (kirby-switch2-2 12-26: `shots` refused them after his tap, the voice changed behind it). They also refuse a price that is not seconds × rate next to a
  model name (hwaoc-1226: 30 เครดิต for 10 s of Omni 360p).
- **A new slug has no picture:** `intake_images.py <image> <workdir>` first; `photo --use` refuses until the workdir holds `img1.jpg`.
- **Accessories the reference lacks get drawn in (feeding bottles, cups, pumps, kits):** Flow adds a part the picture does not show
  (a teat/nipple on a bottle whose ref has a plain cap; idcheck tiles 4-7 said so). The `shape` and `product` lines must name the
  closure or cap as it IS and forbid the missing accessory by name in `product` ("no teat, no nipple, plain cap only"); a bare
  "bottle" lets the model pick a standard one. Check the teat/cap in `idcheck`'s sheet before `ready`, every shot.
- **`photo --shape`:** English words, part by part, no digits (a Thai outline with สาม was refused as a digit). A numeral in the
  product's own name is a digit too: write `Switch Two` for "Switch 2" in `--shape`, in `shots.json` `shape`/`product`, and in the board's 🔎 line.
- **`decide --text`** takes the button text as it came in, with its `· <job>` part.
- **📝 files (IU 12-20):** `ready` refuses a shot still `pending` (only `ingest` moves it to `submitted`), so a file already on
  disk, an older job's too, goes through `ingest` first. A cancelled job cannot be reopened (`reopen` = delivered jobs only):
  a re-run is a new job with its own board approval, even when Fix approved the same board.
- **Queue and time box (IU 12-21):** `intake` may answer `queued_behind`: follow its `next` (it says when the order starts now,
  two clips at once, or waits). A time-box refusal on `status` from an unrelated stale job is cleared only by Fix's call
  («ทำอันนี้ ยกเลิกงานเก่า» = `cancel <old job> --reason …`), never by IU deciding alone.
- **🧑 `presenter` field (IU 12-21):** paste the character's recorded look word for word from the `shots` gate message (a
  generic look is refused: it draws a stranger). A listing that gives only a volume (4 ลิตร) = `size --unknown "<why>"`.
- **`production <job> prompt|auto`** never takes `fallback`: that locks out `auto` for the job. 🤖 → 📝 needs Fix's words (read by itself; another form = `--fix "<his words>"`)
  or a failed step on record (`trouble <job> --step attach --reason "<what Flow showed>"`). A `reserve` refusal is a to-do list, not a failure (tixx-carpet-17000 12-26).
- **`remode <job> hands|product|presenter --fix "<his words>"`** = the same order as another kind of clip, in place (run-mode-gates.md → Mode change).
- **`S/send_status.py`** posts its FIRST argument as is (no flags, never `--help`): a board = `send_status.py "$(cat <workdir>/board.txt)"`, one message.
- **A 🔁 that names no fault = the SAME spec again** (`reserve` + Start); `shots.json` changes only when Fix names a wrong product or beat (IU 12-28).
- **Regen of a reviewed 🤖 shot:** `decide --text "🔁 gen ใหม่ ช็อต K · <job>"` (the exact button text; a bare 🔁 is refused) → state `regen_approved` → only then change `shots.json` and run `shots`. After that flow-driver from its refs step.
- **Hands ledger:** the product name is byte-identical in every beat ("Dr. Walker orange shoe" and "… shoes" are two items, `shots` refuses).
- **A review flag names the time and the part** ("~4.5 s: a third hand"), not only `limbs`. For a product in a hand the review also says its size against that hand; «ขนาดพอดี» only after a look at that frame (dr-walker 12-27: written unmeasured, Fix sent the take back).
- **`pick-character` draws from our pool, not from Flow:** a picked name that Flow does not have is created there first (flow-driver `references/flow-steps.md`), before `reserve`.
- **Intake sheet:** the vision pass on `intake_images.py`'s `sheet` key takes `question=` only (`prompt=` is ignored); a
  guessed path burns a slot.
- **🎬 + 🧑 from one order (Fix 2026-12-21):** his Q1 tap «🎬+🧑 ทั้งสองแบบ» = `clipjob.py twin <job>`; an order that names
  footage + presenter makes the twin inside `intake`. The job = 🧑 (photo, board, his tap first), `<job>-ft` = 🎬, queued
  behind it: it starts when `next` says `START the 🎬 twin now: <job>-ft` (🧑 waits on his 📝 file or the AI upscale, or
  after its delivery), with `new <job>-ft --mode gameplay` + gameplay-clips. 📦 is no button any more: he types it (✏️ Other).
  No usable footage on the twin = `cancel <job>-ft --reason …` + one line, never `to-presenter` (the 🧑 clip is on its way).
  Both share the product title: every `clarify` names its slug. No duplicate check and no Q1 for the twin.
- **`intake --mode` bypasses the mode question:** pass it only when Fix's own order names the mode or `intake` already settled it.
  Otherwise run `intake` bare, so the gateway prints `ask Q1` and the buttons come from there. Map the order's own words first:
  `คลิปมือ` = `hands`, `presenter`/`คนรีวิว` = presenter, footage = gameplay. Pass `--order "<his text>"` so intake reads them.
- **A variant pick after the board tap changes the approved board:** the picture can show two editions or colourways (e.g. a
  standard case and a key-card case) and Fix picks the other one after the tap. Re-check the board with the new outline in its
  🔎 line, `photo --shape` for the picked one, and the shots' product lines, then re-send and re-ask. Editing shots.json alone
  leaves the approval standing for a product Fix never approved.
- **A wrong `--mode` at intake is not fixable in place, and a cancelled slug stays taken:** `cancel` then `intake` on the same slug
  is refused as `job exists`. Re-intake under a new slug (`<slug>-2`) after cancelling the wrong one.
- **Same product, another mode, while its job is open = a second clip** (atelier 12-21: «จะทำทั้งคู่ไม่ได้ทำแค่ gameplay»):
  `intake` it as its own job (it queues), or `twin` at intake. `cancel` refuses a job with a paid shot unless Fix wrote
  ยกเลิก / เปลี่ยนเป็น … / ไม่เอา since it started; unclear = one clarify «ทำคลิปใหม่เพิ่ม หรือเลิกอันเดิมคะ».
- **Two clips at once (Fix 2026-12-20, 📝 first):** an order behind ONE open job starts as soon as that job waits on Fix or on
  the AI upscale; a third one queues. `intake`, `pack`, `wait` and `ingest` say so in `next` (`START the next order now`).
  - The older clip goes first: when its file or answer comes, `ingest` + `ready` + its post, then back to the other.
  - Every `clarify` names its product or job. A bare «ผ่าน» while the other clip also waits on his word approves nothing:
    `new` refuses, ask the board question again.
  - His file belongs to the prompt he replied to: `ingest` refuses the wrong job and prints the right command. A file with
    no reply while both wait: ask him which clip, then `ingest … --sure "<his words>"`.
  - Still one at a time: Flow's Chrome, the post build, the AI upscale.
- **He moves the clip to another listing** («เปลี่ยนไปโพสสินค้านี้แทน» + a link, 12-19): `clipjob.py link <job> <url> --product
  "<title>"`. `deliver` refuses while he sent a link no job holds: swap it, `intake` it as its own order, or
  `link … --not-mine "<his words>"`. The common case is a NEW order that arrives with its own link while another job is still
  delivering: `intake` that link first (it queues behind the open job), then re-run the blocked `deliver` — the refusal names the link.
- **First look at his photo: never name the tool in the vision question** (12-19: "is it an impact wrench or a nail gun?" →
  wrong product, wrong clip). The gate refuses and prints the outline question. A picture he attached is never
  questioned (→ His picture).
- **Once `intake` settles the mode, no later `clarify` offers mode buttons** (🎬/🧑/📦/✋): the gateway refuses it. A
  blocked 🎬 job asks in plain text with the measured number and the options on one line.
- **A direct question from Fix** ("ใช้ได้กี่วิ", "ทำยังไงต่อ") is answered in plain text with the real number, not a `clarify`.
- **`approval_question`:** send it byte-for-byte from the `--check` output (Thai, emoji variation selectors included); a
  reworded question is refused and printed back. It prices the board's own `[… N วิ]` lines (12-17); a board with a
  shot over 8 s has no Lite button (Fix 12-17, Lite renders 8 s: 2 buttons 📝/🤖 Omni). No `--model` just to get 10 s: `new` takes the board's seconds itself and opens a longer board on Omni 360p unless he
  typed Lite (then 8 s a shot).
- **Board order (12-18/19):** (a) `board <job> --check --mode … [--model …]` with the SAME flags you will stamp with;
  (b) `board <job> --hook-id <id>` + those flags must succeed BEFORE the send (a board sent first and refused at the stamp
  went out unstamped; until 12-21 `--check`'s own `next` printed send-then-stamp, now it prints stamp first); (c) send it: `S/send_status.py "$(cat board.txt)"`; (d) run `--check` again and copy its CURRENT
  `approval_question` + choices (the text changes with the stamp and the model). Gate refuses it → `--check` once more, paste
  the new one, send once more; still refused = send the question as a plain message, end the turn, wait. Never improvise one.
  A `warning` in the check output is a fix to make before the send, not a note.
  Taking up a job whose `last` says `board sent`: read `board.answer` in the job JSON. Empty = the clarify never went out (that run ended after the
  send): send the same `approval_question` now, no digging in the session history. Present = he has it, ask nothing.
- **Contact verbs on a Lite board** (ขันน็อต, เจาะ, เสียบ, ต่อสาย, ประกอบ) are refused: write hold/show beats on the shot line and
  put the contact use on the ⚠️ line as `ถ้าเลือก Omni: …`; an order that named Omni = `--model omni`.
- **`omni` = 360p + Flow's free upscale, everywhere** (`board`, `new`, `model`, `cost`; since 12-19). Native 720p (3× the
  credits) = `omni720`, only when Fix's own words say 720p.
- **The stamp's `--model` is wording, not the choice:** stamp with the model `--check` recommends; his tap decides and `new` reads
  it off the answer itself.
- **Fire / strike / cut tools** (nail gun, drill, saw, impact driver; nailgun-1 12-19): on Lite the tool is held, never aimed into a
  surface or at a person. A fired or cut result misstates the product: that beat goes on the ⚠️ line as `ถ้าเลือก Omni: …`,
  and the VO names the spec and the use, not the impact.
- **Read a spec off a poster from a crop of its panel** (`vision_analyze` with `region=`): a read of the whole poster invented another CPU, graphics card, board and
  power supply (comset 12-28). The listing text decides when the two differ.
- **A model number is copied from the listing title, never read off the picture:** the title said «MKT- 0262», the card's block letters were read as «MKT-02G2», and that went
  into the job name, board, cover, caption and the 🔎 search words, with «ตรงกับที่ฟิกพิมพ์» to Fix (12-28). They look different = the title's number, without asking.
- **`idcheck` says `look: wrong` = a real stop, an ad card as reference too:** `ready --identity drift:<part>`, and the parts named are the ones `look` lists. A second vision call of your own
  is no better: comset 12-28 told Fix "2 front fans instead of 3" (the picture has the same three) and left out the Ryzen 5 box of `look`.
- **An ad card as the only reference** (matikaili, nailgun-1 12-19): it is a usable reference, and so is a shop's own CGI render
  (crop a corner watermark off first, the bottom 10 %, and read the crop again). Say the drift risk on the board's ⚠️ line before
  the tap. When the shot comes back as another product, read the prompt first: nailgun-1 ran the same words on two pictures and
  drew the same wrong nailer twice, because the words named the category and never the shape.
- **His picture IS the product (2027-01-01).** «แนบรูปสินค้าไปชอบถูกปฏิเสธว่าไม่ตรงกับสินค้าบ่อยมาก»: 12-29 → 12-31 nine orders stopped on "the picture is another
  product", and every picture that could still be opened was the right one. What was taken for another product: the maker's name on the goods (`eatkit` on a
  Fancino bag, MM on toothpicks), a colour label read as a brand («ฟ้าหม่น» → «ฟาร์มชิค», then «พัคคิม»), a turned logo (ROG → "Z270"), a name from the
  gateway's own description (a clip fan → "COMTECH Pulse Oximeter"), and a neighbour order's picture.
  - Sellers print other names than the listing title uses. Never ask him, never send `wait`, never `photo --none`: the gates refuse all three while his order
    carries a picture. Go on: `photo --use`, and the board's 📎 + 🔎 lines show him what will be drawn before a credit is spent.
  - Name, brand and model on the board, cover, voice and search words come from his order text, never from letters read off the picture (the teether clip
    went out with «พัคคิม» on its cover, a brand nobody sells).
  - He says himself that the picture is wrong, or sends another = use that one.
- **💳 line** = the `credits_line` value pasted verbatim (`--check` warns when it is missing).
- **`cost <job>`** prices the job's planned shots and ignores every other flag, so before `new` it answers 0 (wrench-graphic
  12-19). Before `new`, leave the job out: `cost --model omni360 --seconds 8,6`. Never put a 0 on the board.
- **`pick-character <job>`** (the job since 12-30: it reads the cast from Fix's words); run it once per job (each run is a new roll) and copy the `pick` name and
  that same run's `look` line into shots.json (`shots` refuses a look from another run). ตัวละครผู้ชาย = a rotation,
  not a roll, so it names the same man until a clip with him ships.
- **Swapping a face Flow refused** (ergonoz-shaver 12-20): only after flow-driver `references/pitfalls.md` pinned the refusal on the
  CHARACTER chip (the same card also comes from the product picture or a plate): `clipjob.py face-refused <job> --why "<what Flow said,
  what you tried>"`, BEFORE `cancel`. The face rests 14 days, the next one is picked for you, `new` takes it without `CLIPJOB_CHAR_OK`.
  Do not ask Fix who; the new board says the swap in one ⚠️ line.
- **Shape (2026-12-20):** the product's outline is read off `ref1.jpg` by a reader that is not told what it is, once, at `photo`
  (`scripts/shaperead.py`, 0 of your vision budget). cm-atmos2-pro-gold: the spec said `a round pump block`, `three black fans`; the shop's
  is octagonal with gold blades; Flow drew the words, and the idcheck read said MATCH.
  - Board: paste `shape_line` (🔎 ทรงจากรูปจริง …) word for word. Compare it with the picture first.
  - It names the state the picture shows (`lid closed`) and colours by row, left to right (12-25: bibistori's closed lid was read as `hinged`,
    Flow drew it standing open). State or a colour wrong in the line = `photo <job> --shape "…"`.
  - `shots` puts the outline in the prompt as SHAPE by itself (a tool keeps the `shape` you wrote) and refuses `product` lines that
    contradict the picture: reword them. Never describe a product from memory or from its category.
  - A picture that shows two sizes of one model (a 13L and an 11L side by side) makes the reader write both: `shots` then refuses
    `product` lines that say "one bin". Set `photo --shape` to the ordered size, one piece, before the board, then write the 🔎 line and
    `shape`/`product` from that same outline.
  - The picture shows another colour, a pack of two, or an option he did not order: `clipjob.py photo <job> --shape "<outline of the ordered
    one, in words, no digits>"`; then write the 🔎 line yourself.
  - The picture shows several pieces (a twin pack, a stack of rolls, a multi-view ad card showing folded and open): nothing goes into the
    prompt by itself, and `shots` prints "no outline in the prompt" until `photo <job> --shape "<one piece>"` is run; then re-run `shots`
    and the SHAPE line appears. Write the outline of the view the shot shows, not of all views together.
  - No 🔎 line otherwise = cloth, or the read failed: go on, it never stops a job.
  - `idcheck` also asks for parts the shot left out (`<part>: the picture = has it …; the shot = not there`): corsair-cx750-white 12-23 lost
    its rocker switch and every older check said ok. Look at that spot yourself; really gone = `--identity drift:<part>`.
- **What he ordered to see, and a lit screen (2026-12-23, `scripts/showrule.py`):** `shots` refuses shots.json without them.
  - His order says โชว์ … / ให้เห็น …: `must_show`: `[{"shot": 2, "words": "<copied from that shot's actions>"}]`. The words are what the camera
    sees, not a feature name. `idcheck` then asks vision whether it is there. `SHOW_OK=1` only when Fix dropped it.
  - A product with a screen (watch, phone, tablet, notebook, monitor): `screen`: `"lit: <what is on it, shapes and colours, no digits>"`, from the
    product picture or the function he wants seen; `"off: <why>"` when it should be dark. With `lit`, `black screen` / `dark screen` anywhere is
    refused: Flow draws the words (watch-d3-mocha: no reading in the clip; pura-x-max: a phone switched off). `SCREEN_OK=1` = the title fooled
    the rule, there is no screen.
- **`shots` reads the board and the voice against the actions (12-24):**
  - Counting fingers while she says หนึ่ง … สอง … สาม: one action per count, each opening with its own seconds (`(6.6-7.5 วิ) … one finger`).
    The refusal prints the seconds from the VO; copy them. The 1 / 2 / 3 pills move onto the spoken number by themselves (they never did before
    12-28: the count was looked for with its tone marks). `fingers counting 1-2-3` in one row = refused: one row per finger. `COUNT_OK=1` = the
    count is not in the voice.
  - The board's Set / Presenter line says what she wears: `presenter` carries it in English with its colour (`wearing a casual white
    shirt`), or Flow picks the clothes. `OUTFIT_OK=1` only when Fix dropped it. A clip of 2+ shots: EVERY garment
    carries its colour (`beige lounge pants`), or it changes between the shots (air-mattress-pvc 12-25).
  - `shape` is English: a Thai outline is refused, the reader of the shot cannot compare it.
  - **The board has her walk (`เดินเข้าหากล้อง`): one action says so** (`(0-3s) She walks slowly toward the camera through the bedroom, already
    holding …`). `camera: เดินตาม` alone does not move her (saker 12-24 stood still). `WALK_OK=1` only when Fix dropped the walk.
  - **A spray can (สเปรย์, aerosol) in her hand:** `shots` adds "the can is only held, its top stays closed" to the prompt by itself. She has to
    spray = the action says where: `… away from her face, onto the bed`; without it `shots` refuses. `SPRAY_OK=1` = as Fix wants it.
  - **Every list field may be one string** (`product`, `actions`, `hands`, `extra`); 5+ lines of one single character in a prompt are refused at
    `shots`, `pack` and `reserve`: a field was read letter by letter (17 prompts up to 12-25).
- **`deliver` of a game (12-24):** the listing title says PRE-ORDER (date not past) or GAME KEY CARD = the caption, post hook or comment
  says it (`พรีออเดอร์ได้แล้ว`, `เป็น Game Key Card`), no date, no countdown. `LISTING_OK=1` only when it is on sale now.
- **`deliver` of a Flow clip (12-25, `scripts/claimrule.py`):** a property on the headline or the cover (เงียบ, กันน้ำ, กันกระแทก, ทน, ประกัน …)
  has a source. Headline: the listing title, the board Fix passed or the voice. **Cover, and a voice line that was not on the board (12-30): the
  LISTING alone** (title, print on its picture): «ล้อใหญ่ไม่ลื่น» on IU's own board backed «ล้อกันลื่น» on the cover (yy-balance-bike). Also read: `USB-C`, `ใช้…ทั้งวัน`,
  แม่เหล็ก on another part than the title's. `CLAIM_OK=1` only when the listing's picture or page says it, and `--notes` says where, or it opens nothing.
- **Fever, pain, cure words (12-28, `board --check` and `deliver`):** only when the LISTING TITLE has them; the board, your own product name and the voice are no
  proof. A thermometer that reads surfaces («วัดพื้นผิว», a scale of 100 °C and up) takes no fever word at all, `#วัดไข้` included: sell the pan, the oil, the air
  conditioner. `HEALTH_OK=1` only when Fix says the listing page has it; name where in `--notes`.
- **`new --character`:** leave it out when nobody is in the clip (`none` / `ไม่มี` = left out too, 12-28).
- **Never ask Fix to delete a picture from Flow's prompt box** without a `chip_read.py` file of the last 15 minutes that shows it (`send_status`, `wait`, a question
  and the last reply are all refused, `chipask.py`): remove a real stray yourself with its cancel icon.
- **`board` reads the order and the product's place (12-28).** Each override only on Fix's word:
  - `orderact.py`, `ORDER_ACT_OK=1`: a movement he wrote (วิ่ง, เดิน, หมุนตัว, ขัน, ทาปาก, ล้างรถ …) is on a shot line, not only in the voice or the camera
    word (dr-walker: «ใส่สินค้าวิ่งที่สวน», she stood). «ใช้สินค้าให้ดู» on a board that only holds it up = a `warning`: draw the use.
  - `heldrule.py`, `HELD_OK=1` (🧑; `shots` too): one thing is in her hand OR standing in the set. Both = Flow draws two (sofa: two pumps). Picked up
    or put down in an action is fine.
  - `footrule.py`, `FOOT_OK=1`: no shoe and no sole in a hand; she lifts her foot to show it.
  - `claimrule.py`, `CLAIM_OK=1`: «ปั๊มในตัว» while the title says «พร้อม…ปั๊ม» = a separate piece: say แถม… / มี…ให้.
- **«ต่อ» alone approves no board (12-28)**: ask the board's `approval_question` once more. «ต่อเลย», «ผ่าน», «โอเค», a button = the go.
- **`deliver` flag `«…» is on the board and nobody hears it in the clip` (12-28)**: both readings of the voice miss a whole sentence (lespecs lost its third
  reason). Listen; really gone = tell Fix which line, then `--ack "<the line>=<his call>"`.
- **A `🔢 N รอบ · ช็อต K` tap is a count, never a 🔁.** `tries` prints `note` (the shot's state stays) and `next`: do that `next` in the same turn
  (wd-passport-2tb 12-25 waited for a gen nobody asked for).
- **Who says คะ / ครับ (2026-12-20):** `board` and `shots` refuse ค่ะ / คะ from a man and ครับ from a woman (ergonoz-shaver-2 shipped
  `ระคายผิวบ้างคะ` from น้องวิน). A line rewritten for the other gender: read every particle again. ผม is not judged (hair).
- **Order of the board step (12-26):** `clipjob.py pick-recipe <job>` first (a board without a recipe is refused) → `board <job> --check --mode <mode> --recipe rc-N` → `board <job> --hook-id <id>` with the
  same flags, before the send. The hook id is a `hooks.md` id from `perf.py pick-hook --category <section>`, not an invented one. Send with `S/send_status.py "$(cat board.txt)"`: the whole file is one argument.
- **A recipe on one of the last 3 boards is refused by `board --check`:** take the id `pick-recipe` prints, not a favourite.
- **`shots.json` gates, in order:** `pitch` (one Thai line); `screen` (`lit: <shapes/colours>` or `off: <why>`) when the product has a screen; `camera` on every shot (the board's `กล้อง`); `set`; `size`; hands with `holds`.
- **`set` is one sentence naming 3+ objects of the product's world** (for a fan: a laptop, a power bank, earphones, a charger). A bare
  "clean light wooden desk" is refused even when the rest is right: put the objects in the same sentence, not in a second line.
- **Hard-cut shot 2 opens with the hands already holding:** write `both hands already hold the <product> …` as its first action. A
  "lift / pick up from the table" opening makes Flow start on the product lying there and the cut is lost. For a product that needs
  two hands (a board, a tool held flat), `both hands already hold` can still be refused: write each hand on its own —
  `her left hand already holds the <product> underneath and her right hand already holds its edge` — that passes the gate.
- **A hand that rests a product on a surface is still a holding hand:** `left = holds the <item> with its clamp on the desk edge` passes;
  `sets the <item> down` in a beat with no other holder is refused as floating. Keep the holder on every beat of the ledger.
- **Graphics of the post:** `autogfx.py gfx --product-sticker <packshot>` plus the board's headline (`--headline "<board words>@T0-T1"`, T0-T1 inside the shot the board gives it), run with `--with "opencv-python-headless<4.11"` (else no face cascade, exit 2).
  A packshot comes from this job's product, title read on the picture; never from another job, never an ad card with headline text.
- **Settle the 🧊 line before the board goes out:** a 3D insert that the board promises and nobody builds blocks `deliver`.
  A desktop PC set whose title names one CPU is an insert product: `--check` refuses the board until the 🧊 line of its refusal sits under ✂️ ตัดต่อ. Put the CPU and the graphics
  card into the พากย์ of that shot, so the insert has speech to cover.
- **Board must carry the recipe's own lines:** `board --check` and the stamp take `--recipe <id>` (the id `pick-recipe` printed). The board holds the recipe's `board_line` as is, `กล้อง: <move>` on every shot line, and a `กราฟิก: headline` on a shot line when the recipe has one (a refusal names which). An LCD monitor (or another scene product) gets a 🧊 insert line under ✂️ ตัดต่อ: take its wording from `scripts/insert3d.py` (the scene branch), never invent it.
- **`board --check` needs `<workdir>/board.txt`:** write the draft, check, paste `credits_line` + `photo_line`, check again. Run
  `perf.py pick-hook` before writing the opener, not after.
- **`size` words in body terms:** convert a rigid product's listing figure to a body reference of the right length (forearm,
  torso width, the whole upper body) before writing shots.json's `size`. NOT for cloth sold folded: mali-diaper-24 (24x24 นิ้ว)
  was held folded, which is right; its `scale` "2.9× too small" was the folded-vs-spread case (Fix 12-21: cloth = ℹ️).
  `toolshape.is_soft` takes ผ้าอ้อม / สาลู / มัสลิน / swaddle since 12-22 (not ผ้าอ้อมสำเร็จรูป / ผู้ใหญ่).
- **`size`:** a phrase with no unit ("fingertip-sized") is refused: `--unknown "<why>"` and put the phrase in
  shots.json's `size` words. Give the listing text as it is: a screen's lone `27 นิ้ว` is read as its diagonal (→ width,
  21:9 for an ultrawide), and a whole size table (`S 33x45 … XL 60x90 cm`, `60-90 cm`) keeps its range, so the gate
  flags only a product drawn outside it. Never pick one row of a range by hand. **A working length (tape / cable /
  rope in metres) is skipped since 12-19; only a length = refused: give the BODY, or `--unknown`. Blade length: leave it out.
- **`size --unknown` answers with `typical` when the kind has a standard size (12-28, `typicalsize.py`: game case, M.2 2280, mATX board, ATX PSU, DIMM,
  coin cell, sunglasses, gamepad, shoes).** Use it for the `size` words; a figure on the listing or the box wins. A shot off it is ⚠️, never a fail.
- **The basket link is Fix's own short link, letter for letter** (`https://s.shopee.co.th/…` from his message) in `intake`, `new`, `link` and every message to him: it carries his affiliate
  tracking and it is what the 🛒 button copies. Never store or send what it redirects to (`shopee.co.th/opaanlp/<shop>/<item>`): msi-claw-8-a2vm-g2 and ai-motion-hands-1 (12-30) went out with
  that address and Fix could not pin the basket. With it `intake` cannot find his order either: `mode: null`, no length, no title check, a needless Q1.
  Two short links, same product? `curl -sIL <short> | grep -i ^location` and compare the two `/<shop>/<item>`, for reading only; the job keeps the short one.
  `deliver` says "Fix sent <link> … and no job holds it": look at the link of the job that link belongs to first. A long address there = that job's link is wrong, not a duplicate order.
- **A `s.shopee.co.th` short link is walled** (verify page, no listing text): one `web_extract` try, then `size --unknown` and
  say so on the board; no retry loop.
- **Model number = the listing title's, letter for letter** (comset 12-28: «MKT-02G2» on the cover, the board and the copy text, the shop prints MKT-0262). `intake --product`, `board --check` and `deliver`
  refuse a number that differs from the one in the title Fix sent; a picture misreads 0/G, 6/G, 8/B, so take it from the title. The job already carries the wrong one:
  `clipjob.py rename JOB "<product>"`, then board and cover again. `MODEL_OK=1` only when another number is meant (a comparison).

## Order sequence and refusals (presenter / twin)
- **Command order for a 🧑 job:** `intake` → `photo --use` → `pick-recipe --mode presenter` → `pick-character <job>` →
  `vofit --seconds …` per line → write `board.txt` + `shots.json` → `board --check` → `board --hook-id` (same flags) → send
  the board → `--check` again → ONE clarify with its `approval_question` → `new` → `size` → `shots` → `pack`. `new` refuses
  with «no storyboard on record» until the board is stamped (`--hook-id`, before the send) and answered.
- **Hook category with no candidates:** `perf.py pick-hook --category <section>` prints `no candidate hook ids` for a
  category without a hook section (a sport/gaming product under `gaming`). Use the nearest section that has one
  (`gadget` for controllers, electronics, accessories) and stamp its id.
- **Stamp the id `pick-hook` printed for the board's own section, never an id copied from another section:** a `home-*` id stamped
  on a gadget board passes the stamp but is not the section's hook; the `--check` run does not catch it. Run `pick-hook --category <section>`
  first and pass the id it returns (`gadget-N` for a gadget).
- **Twin from his words:** `twin` takes his Q1 tap or typed words naming both (`ทั้งสองแบบ`, footage + presenter, «ทำทั้งคู่»,
  «ฟุตเทจ … อีกคลิป»). Other wording it refuses: ask the «🎬+🧑 ทั้งสองแบบ» button once, then run `twin`.
- **`note` does not set the mode:** the mode comes from `intake` or `new`; a note saying «mode=presenter» leaves it null.
  `intake` can also leave `mode: null` without printing `ask Q1`: read `status`, never assume a mode.
- **Subs on the held product (12-22):** a sub that finds no free spot at full size is tried at 75% (`subclear.shrink`,
  note «shrunk to 75% and moved»); still stuck = it stays, and `deliver` tells Fix «ℹ️ ซับทับสินค้า N ท่อน». No spot
  below exists (832+ = Shopee UI).
- **Numbers (12-22, surface 266 for 256):** `board --check` / stamp and `shots` refuse a VO number (digits or Thai words) one
  digit off a 3+ digit number of the title or Fix's order; `gen_vo_natural.py` refuses a `say` number its `sub` does not
  show. Write the listing's number; `NUMBER_OK=1` only when Fix confirmed the other one.
- **Cover title lines carry no `%`** (the price-wording gate refuses `100%`): say it in words (`ผ้าฝ้ายแท้`).
- **`intake_images.py` takes ONE anchor image:** extra paths are refused as unrecognized args. Use the first image as anchor and
  pass the other pictures later as `photo --use` / `--ref`.
- **No `clipjob.py show`:** use `status` (open jobs) or read the workdir files.
- **Negation warnings in `shots` (7 per spec):** the gate passes but the warning is real: write what IS in frame
  («the table holds only the laptop») in `product` / `set` lines, not «no cable, no stand». Fix the spec before `pack`.
- **Cancel every named old job:** `status` lists only the open ones. Cancel each slug explicitly (`cancel <slug> --reason …`)
  and read back the `spent_shots` of each; an approved shot is already paid for. A job with a paid shot cancels only after
  his own ยกเลิก / เลิก / ไม่เอา / เปลี่ยนเป็น <mode> (typed or tapped) since it began.
- **Length 10 s on a 🧑 job:** Omni takes 10 s in ONE shot (router step 6: Omni ≤10). The 6+4 splits of 12-22 came back as 10 s files
  (nacon: both shots, ≈20 credits; arcade-dirty: shot 1, shot 2 never rendered): his Flow length stayed at 10 s, and nacon's
  extra 4 s spoke shot 2's line (shot1.txt carried it in the pitch). Since 12-22 `ingest` sends Fix one ℹ️ line (file vs board seconds, credits).
- **`send_status.py` takes no options:** a flag-only argument (`--help`, `-h`) is refused, nothing sent (12-22); read
  its docstring instead.

- **A desktop mainboard / PC part in ✋ triggers the 🧊 insert gate:** `board --check` refuses until a 🧊 line sits under ✂️ ตัดต่อ, and that insert
  adds ~5-6 s on top of the ordered 10 s (the shots still total the order; the clip gets longer). Tell Fix that in the board's ⚠️ line before the
  tap. Without the insert = his own words («ไม่เอา 3D»), read by the script (`INSERT_OK` opens nothing since 12-30).
- **A silent board is not a script:** a board whose พากย์ says `(ไม่มีเสียงพูด)` has no approved voice. When Fix later asks for a VO, the
  lines are new text: quote them back to him in one clarify before `gen_vo_natural` spends a take, then build.

## shots.json and pack
- **🧑 shot spec:** each shot needs `vo` (the approved พากย์ line) and exactly one `hands` row per `action`, also when she holds the product all the time. Leave `extra` empty of style words: any
  pill, caption, subtitle, label or headline wording in a spec line outside the ON-SCREEN block is refused (`shots` prints the word; pills and
  on-screen text belong to the post, so write them as `words on screen` or drop them). A headline on the board is still written on the board line, not in shots.json.
- **`shape` and `product` count what the picture shows:** one sole with one strap = ONE sole. «exactly two» / «a pair» against a one-piece picture is refused, the refusal prints the words to use.
- **🧑 footwear (`footrule.py`):** worn on her foot from the first frame, or one stands beside her foot and her hand points at it. Never a hand that holds a shoe; a sole = her foot lifted toward the camera.
- **Finger counts 1-2-3:** one action per count, its seconds start at the spoken number (the gate prints them from the voice: copy). One action over 1-2-3 is refused.
- **`&` in `terminal` is refused:** a background step = `terminal(background=true, notify_on_complete=true)`. **`write_file` on a file you have not read to its end is refused** (`stale_write_blocked`): read every
  page first, or patch the one line.
- The product words (colour, grip, parts) match the ONE picture used as `ref1`: read the colour off `ref1.jpg`, not
  another listing image, or Flow draws the other variant.
- `vofit`: one line per shot, and `--seconds` has one length per line (one shot = `--seconds 8`); 8 s = 76–92 chars,
  10 s = 95–115 chars, 4 / 5 / 6 s = 38–46 / 48–57 / 57–69. 🧑 only: a 📦 / ✋ line is sized for post (product-mode.md → Voiceover), where `fits` overshoots `vo_end`.
- **Hands gate reads the ACTION text too:** the holding phrase (`in both hands`, `in left`) must appear in the action line itself, not only in the `hands` row, or the gate says `has no place` for a beat that is correct on the row. Any item a beat introduces (a toy dropped in, a second product) needs its own ledger row in every beat, or the beat is cut; the simplest passing spec keeps one product in both hands through all beats.
- **Room word in the `set`:** `studio` (and other staged-set words) is refused on a home-review recipe (rc-9): name the real room of daily use with its plain props, `no studio` inside the sentence trips the same gate.
- **`pick-character` rolls on every call:** a separate call can print a different `pick`, and its `next` line may name a third. Take the `pick` and the `look` from ONE printed output; if they disagree, run it again and use that run's pair only. «เอาคนอื่น» = one more run, same command.
- **Swap of the character after the board tap** = a new board, not a shots.json edit: change the header, the shot's presenter description and the `look` together, re-run `--check`, stamp, send, and ask the approval again.
- **Hands ledger:** every `hands` entry carries the literal `products = <item>` (same string every beat) plus each holder;
  without it = `missing product`. Fields are split on `;` only: write `left = …; right = …; products = …` with semicolons. A `·`
  or `/` between the fields swallows `products`, and `shots` reports `missing product` for a row that looks complete. A hand holding the product in every beat is written as holding it (`holds the <item>
  raised toward the camera`); a bare movement verb (pulling, lifting, raised, up, points, tucks, strokes, resting, rests, rest on) reads as a free hand = `floats`; a hand that keeps the product on a surface is still `holds`. Two
  items: `products = <item> in both hands` / `in left` / `in right`, or `has no place`.
- **Hands continuity:** shot K+1's first `hands` row must equal shot K's last row exactly (the frame `startframe` makes is shot K's last frame); two different rows = `shots` refuses with the hand names. `size` takes the figure from the title or listing (`clipjob.py size <job> "<figure>"`) — a title figure is refused if you skip it; `--unknown` only when neither has one. `set` names 3+ objects of the product's world.
- Edit `shots.json` with a small JSON rewrite in the terminal. A strap, lanyard, ring or hinge needs its own `product` line: where
  it joins the body + the pose the ref shows (`attached at the top end, hanging straight down`), or the spec is refused.
- 🧑: the product beside the cheek at shoulder height, never chest height (sub band); shoes are worn or stand by her foot (clip-prompt.md). Write it so in the FIRST draft of every action line: each refusal costs a rewrite and a rerun. Exactly ONE `hands` row per `action`.
- A packed prompt is refused by plain `pack`: rebuild with `shots`, then `clipjob.py pack <job> --shot K` (never
  hand-edit `shot<K>.txt`). `--shot` re-sends a changed ref itself; a NEW ref file (a crop) goes with `--ref <file>`.

- **Bedding, cloth, anything sold rolled or folded** (ergolab-duvet 12-20): the product line names the form the shot shows (spread on
  the bed, or rolled as in the photo), and the size words set the listing size against the whole body, never the hand.
- `label` in an action line is refused as a style word: write `printed side`.

## Ingest, ready, deliver
- **`ready` flags:** 📝 (his file, ingested) = `--raw` only, no `--frame`; 🤖 = `--frame pass|flag:<what>` too. A `ready` on a shot
  still `packed` (his file not ingested yet) refuses with `shot K is packed, not submitted`: ingest first.
- **After an `Orphan recovery: interrupted side-effecting tool may have executed` message, read `status` first:** the step may have
  run (the shot's `ready` or `ingest` landed) or not. Continue from the state it shows; never re-run the side-effecting command blind.
  The one safe re-run: a `ready` interrupted while the shot still reads `submitted` (ingest landed, ready did not) → run `ready` again
  with `timeout 560` and `> file` redirect; it is the only step that must not be skipped on that state.
- **`ingest` with a reply whose tag is paraphrased or cut:** pass `--shot K` and the same text as `--reply-text`; do not retry the bare form.
- **Post-production output dir:** `mkdir -p <job>/post` before copying the scene into it. A missing dir makes the shell redirect fail before the script starts, and a `nohup … &` wrapper is refused by the terminal tool: run the post command with `terminal(background=true, notify_on_complete=true)` directly.
- **Board headline must be on the clip word for word:** `deliver` compares the board's `กราฟิก: headline "…"` with the headline `gfx.json` actually draws. A shortened headline (the one that fits the window) is refused, even when it reads fine. Order: first try the FULL board headline on the window the VO speaks it (`gfx --headline "<full>@T0-T1"`, then `graphics_layer --check`); a short window of 1.2 s or less is refused by `gfx`, and a full phrase can fit a later window the short one did not. Only when every candidate fails: `HEADLINE_OK=1` on deliver plus the lost words in `--notes`.
- **Identity drift already approved on the review:** deliver still needs `--identity "drift:<what>@<s>"` and the same text in `--ack "<flag>=<Fix's call>"`; an approval tap on the review covers the ack, the identity string is still required.
- **`decide --text` takes the FULL button label** (`✅ ผ่าน ช็อต 1 · <job>`); a bare `✅` is refused, `ready --approve` does not exist.
- **Bedding, cloth, anything sold rolled or folded** (ergolab-duvet 12-20): `parts` ("as sold = rolled") and `scale` ("6× smaller") fail a
  quilt that is simply spread on the bed. Say in the review that it is the packed form against the used form, not a wrong product.
- `ingest` refuses a paraphrased / cut reply ("not a reply to a shot prompt"): when the quoted tag names the shot, rerun
  with `--shot K` instead of asking.
- **`ขนาดสินค้าเปลี่ยนในช็อต ×N` on his own 📝 file is a note** (12-20): `wait` and `clarify` refuse it as a question (markura-blower:
  66 min of waiting on a wrong number). Look at the frames, go on; a size that really moves = one line on deliver `--notes`.
  A jump now needs a second read by vision and both sides of the product growing.
- `ready` does NOT wait for the AI upscale: ingest's `next` marks `file` usable now, and `ready` runs while it still
  goes — but its ASR under that contention takes minutes, so run it with `timeout 600` (a 180 s run dies mid-ASR and
  reads as a hang). Only when EVERY shot is approved, start `clipjob.py ai-wait <job>` in the background with
  `notify_on_complete` and end the turn (ingest's `next` says so); the post chain, `assemble-check` included, runs
  when it exits. A post started during the upscale reads the pre-upscale file and must be rerun from `assemble-check`:
  even a refused `assemble-check` does not stop a background `post_presenter` already launched, so launch the post only
  after the ai-wait notification.
- **Timeouts while the upscale runs (IU 12-21, downy-sunrise-4l):** `ready` took over 120 s and `ai-wait` ran past a 600 s cap,
  so a foreground call exits 124 and can leave the step half done. Run both as background jobs (`notify_on_complete`):
  `ai-wait` = `timeout 3600`, `ready` / `assemble-check` = `timeout 560`. A 124 is no failed shot: run `ai-wait` again.
- **Quote every `ready` value with a space:** `--frame "flag:logo" --identity "drift:acer logo missing in tiles 2-7"`;
  unquoted words exit 2 before any gate runs.
- `nohup` / `&` wrappers are refused by the terminal tool: foreground with `timeout`, or
  `terminal(background=true, notify_on_complete=true)`.
- Cover: `S/hero_pick.py <raw shot or trailer.mp4> --times t1,t2,… --out hero.jpg` (a still PNG exits `unreadable`),
  then `S/make_poster_cover.py cover_spec.json --out poster.jpg`; `S/cover_check.py` needs
  `uv run --with rapidocr-onnxruntime --with numpy --with pillow`.
- **`--comment`:** grep the clip-log for the last few comments and take an angle none uses; it must address the viewer
  (ไหม / บ้าง / คะ / ?) or the gate refuses it, and each refusal is a full deliver rerun.
- A gate's constant is never edited to let a file through (samsung-g31h 12-17 edited `MIN_KBPS` and restored it): stop
  and report the gate line; a wrong gate is fixed in the repo. The bitrate check now stops only a file Fix sent through
  Telegram; your own 🤖 download gets a note (`probe.info`), not a flag.
- **`photo --use` runs BEFORE any question about what the picture shows.** The gateway refuses a `clarify` about the picture while the
  job has no `ref1.jpg`, and vision can read another product type than the listing (markura-blower 12-19: a blower read as a
  flashlight). A real mismatch = ONE question after it, both names as buttons, never a silent pick; his «ใช้รูปนี้» ends it.
- **VO plan keys (`vo_plan.json` phrases): `say`, `sub`, `gap_after`, `mood`, `rate`, `pitch`; top level `lead`.** `gen_vo_natural.py`
  refuses any other phrase key (`show`, `gap`) and a phrase without `sub`.
- **`status` shows `unread_file`** = Fix already sent that shot's clip: ingest the path it prints, never ask him for it.
- **✋/📦 `sub_rects` in `report.json` are about 1.28x wider than the drawn sub** (measured with libass on 21 subs, 12-23): x0 < 0 is
  not proof of a cut-off sub. Look at a frame; put a `\N` at a phrase break when the drawn text leaves the 60-580 safe zone.
- **`idcheck` parts / sheet say drift, or two reads disagree:** hstack the ref with two FULL-res frames and read that once before
  `--identity`; small tiles invent grille, logo and proportion differences, and a wrong flag costs a paid regen.
- **🎬 `new` creates the job itself:** `intake` after it refuses `job exists`. The order's mode / length readout then comes
  from `orderread.read(text)` with `S/` on sys.path; the script's CLI ignores argv and prints `{}`.

## Notes from live runs (moved out of the router 2026-12-28)
- **`new` on a ✋/📦 job: omit `--character`.** `--character none` stores the string "none", and `name_check` then refuses every shot with the
  misleading message "names none".
- **`intake … --order "<his order text, verbatim>"`** when state.db does not hold the message; without it the mode and length are not settled.
- **Board text carries the `credits_line` from `--check` verbatim (its 💳 lines) BEFORE the stamp:** without it the check only warns, and the 💳
  figure is what Fix signs. The approval `clarify` = `approval_question` exactly as printed.
- **Gender-only order (ตัวละครผู้ชาย): `pick-character <job>` gives the man; the first pick is the only one.**
- **«รีวิวถ่ายเอง» (his word since 12-30; «รีวิวบ้านๆ» and UGC mean the same) = the LOOK of the clip, recipe rc-9, with a presenter of the normal roll.** Only
  «ตัวละครบ้านๆ» or the face's own name = the บ้านๆ cast (น้องศรี / น้องชัย). 12-30: 2 of 5 «รีวิวบ้านๆ» orders got น้องศรี and he changed her both times;
  `pick-character --folk`, `board` and `new` refuse her without his word on that job.
- **`vofit --seconds` pairs with the lines in order** (one value per line); a mismatched count gives wrong windows. A 4 s line fits 38–46 chars:
  one selling point, re-run until `ok`.
- **`clipjob.py size` takes only a listing figure WITH a unit** (`10 ซม`, `50-200 ซม`); a descriptive phrase is refused. Write the `size` words
  of `shots.json` after it passes.
- **A start frame can drop a defining profile of the product** (a corrugated slat became a flat slab on shot 2 with the prompt that held the
  ridges on shot 1): name that profile again in the shot's own product block and in `shape`, and run `idcheck` on every shot.

## Moved from the router (12-29, size budget)
- Never pass `--mode` to `intake` on your own: the mode word in his order decides (คลิปมือ / มือ+สินค้า = `hands`, ตัวละคร / presenter = `presenter`). A wrong `--mode` costs a cancel + re-intake under a new slug.
- **The gateway's picture description can name the wrong product** (a fan read as a medical device). Read the picture yourself with `vision_analyze` before naming it on any board: the picture is the product he ordered, the description is what is wrong (→ His picture).
- A board with a 🧊 line on a ✋ clip: its first phrase must hold shot 1 (see `insert3d.md` → Order of work, step 2).
- `new` takes no `--recipe`: the recipe is set by the board stamp (`board --hook-id … --recipe …`), and `new` errors on it.
- **Re-sending one shot's prompt after an edit:** `shots --spec` rewrites the file, then `pack <job> --shot K` (a plain `pack` refuses already-packed shots). Flow refusals of a prompt: remove brand and character names from the spec first, and drop the attached picture that can trigger them before a second send (`flow-driver/references/pitfalls.md` → prominent people).
- `deliver --hook-id` must equal the id the board stamp recorded (`board.hooks` in the job JSON): a different id passes deliver
  but the stamped line and the delivered line disagree. Read `board.hooks` first and reuse that id.
- **Approval clarify timed out (30 min, no answer):** re-ask ONCE with a shorter question carrying the same `approval_question`
  figures and the same buttons; no answer again = zero spend, end the turn.
- `--hook-id` = the id `perf.py pick-hook --category <cat>` prints for this clip, not a default like `home-1` (a gadget clip stamped `home-1` on the board was an off-section hook). `deliver` refuses a post hook that repeats an earlier clip's line: grep `clip-log.jsonl` for its `post_hook` and write a new one from this product's own fact.
- A link in his message that no open job holds blocks `deliver` of the current job: `intake` the other order first, then deliver.
- **«prompt ไม่ผ่าน» / «ไม่ผ่าน» while Fix holds a prompt and no mp4 came back = Flow refused it, there is no clip to look at.** Do not ask what is wrong with the clip (`clarify` is refused since 12-30). His screenshot = `clipjob.py refused <job> K --card "<text on the card>"`. No card text: take brand and character names out of the spec, leave out the picture that
  carries the artwork, `shots --spec`, `pack --shot K` (gigabyte-rx9070gre 12-29: three blind rewrites and 32 minutes before that, then it passed on the first try).
- **A phone screenshot of the Flow grid is no product photo:** a grey tile with ⚠️ `ล้มเหลว … ได้รับเครดิตคืน` = refused, the tiles beside it are his earlier shots. Read the tile text first (gigabyte 12-29: two such screenshots were read as a reference photo and as an MSI card).
- A `cancelled` clarify means no answer: re-ask the open question in plain text rather than looping the same buttons.
- `intake … --order "<his order text>"` when state.db lacks his message.

## Notes from live runs (12-29 evening, moved out of the router)
- **Copy the approval question from `--check` JSON programmatically (dump `approval_question` with `json.dumps`), never retype it:** a hand-typed copy dropped the 💳 line and the gateway refused the clarify ("Send the board question exactly as printed").
- **Pick and confirm the character before the board:** `pick-character <job>` is random on every call (pick and look come from the same output only), so take the name and the `look` line from ONE call and write both into the board's header and shot 1 before `--check`. A name must also exist in Flow's Characters list, not only in `/opt/data/clips/characters/` (`flow-driver` pitfalls → roster check): a local portrait Flow does not list cannot be attached. Check the roster before the board goes out; a swap after the board went out is a new job (`<job>-2`) with its own stamp, send and approval, and the old job is cancelled with its reason (no spend).
- `pick-recipe <job> --mode presenter`: a job without a mode refuses without `--mode`. The board carries the recipe's `board_line` verbatim, every shot line `— กล้อง: <move>` (closed list), one `✂️ ตัดต่อ` line; the same `--recipe` goes to `--check`, the stamp and the send check.
- `pick-character` once per job: each call advances the rotation, a second call gives another name than the one on the board.
- 🧑 line lengths by seconds: 8 s = 76–92 chars, 6 s = 57–72, 4 s = 38–46. `short` = one more selling point, never filler.
- `shots.json`: `size` takes words only ("3-year-old" counts as a digit: "small child"); `camera` takes the closed-list move alone, the cut trick stays on the board's ✂️ line.
- `decide --text` wants the exact button text (`✅ ผ่าน ช็อต 1 · <job>`); a bare `✅ ผ่าน` is refused.
- `drop-shot` today accepts «เอาแค่ช็อต K», «ตัดช็อต K ออก» or «จบที่ shot แรก» in his words (or two refusals on record). He said it another way: ask once for that phrase.
- `send_status.py` takes the message as its one positional argument; a flag such as `--help` is refused as a line for Fix.
- **Lookalike brand after the render:** Flow may print the famous spelling. Read the printed brand on every tile at `ready`; another spelling than the reference = `--identity "drift:brand text <name>"`, Fix decides, never passed in silence.
- **A lookalike brand on the reference (DEWALIT for DeWalt):** name both to Fix, ask whether to go on before the board goes out. Never write the imitated name in voice, pills, prompt or caption, never show its logo.

## Notes from live runs (12-30 afternoon, moved out of the router)
- A mode Fix names only later (a reply, a second order for the same product): `clipjob.py remode <job> <mode> --fix "<his exact words>"`. A paraphrase is refused as "not found in Fix's messages".
- `deliver` refuses a comment or post-hook that repeats an earlier clip's line: write a new line from another angle and run it again.
- `clipjob.py decide --text` wants the whole button text with the job slug (`🏁 จบงาน · <job>`); a bare `🏁 จบงาน` is refused as not a review button.
- `deliver --caption` may not be empty (`missing --caption`). Fix gave none = a short Thai product caption from the listing title, not the hook.
- **Flow refused a 📝 prompt and Fix sent no card text:** ask for the words of the card; meanwhile a new prompt without the brand and without the ad-card picture is one try (dodo-soft-10 2027-01-01 passed so; both were changed at once, so which one helped is unknown). No general ban: haier-shaver-hd21 said «ไฮเออร์» in the voice the same day and passed on its first gen.

## Notes from live runs (12-31, moved out of the router)
- 🎬: run `clipjob.py new` right after `intake`, before any `stage`, `todo` or build call: those refuse a job still at intake. `product-footage.md` lives in the
  gameplay-clips skill: `skill_view("gameplay-clips", file_path="references/product-footage.md")`.
- `photo --shape` takes words only, no digits: `1.2 litre` = `a large tumbler`. A picture with several sizes, colours or pieces: `photo <job> --shape "<the ordered one,
  one piece>"` right after `photo --use`, before the board and `shots`; a shape changed after the board went out needs the board sent again.
- A video frame as the picture gets the `card` verdict and keeps the video's own colour: only when no still exists, and the 📎 line says the colour may differ.
- Fix corrects the product's look (colour, flap, tag): redo the picture, do not patch the prompt: `photo --use <his picture>`, `photo --shape "<outline>"`, correct
  `shots.json` (`shape`, `product`, each action that names the part), `shots`, `pack <job> --shot K --ref <workdir>/ref1.jpg`.
- Write the 💳 `credits_line` and 🔎 `shape_line` into board.txt before the check that counts: one `--check` to read the two strings, paste them, check again.
  Never work out the credit figure by hand.
- `shots.json`: `product`, `shape` and `size` describe the FRONT face as the 🔎 read says it; the word `label` is refused outside the ON-SCREEN block (`printed panel`).
  The `presenter` line carries the job's recorded `look` word for word. Product beside her cheek, shoulder height or higher (the subs sit at chest height).
- `pack` ends in `ConnectionResetError` / `URLError`: run the same `pack` once more without a pipe and see a message_id for each shot before you say it was sent.
- A part flip (handle on the other side, symbols reversed) can slip past one read of the idcheck sheet: when idcheck prints `parts`, run its `ask_vision` on
  `shotK_parts.jpg` before `ready`; a flip found later = `--identity drift:<part>@<s>`, never a silent `match`.
- `assemble-check` refuses while the AI upscale runs: `clipjob.py ai-wait <job>` in the background, end the turn, check again when it wakes you.
- Before `deliver`: final in `yuv420p` (else `ffmpeg -i final.mp4 -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -movflags +faststart final_yuv.mp4`), the planned
  `post_hook` not yet in `clip-log.jsonl`, `--hashtags` = the product tags only (it adds its own; 6-8 in all).
- Never run `graphics_layer.py` twice at once on one `final.mp4` ("Invalid NAL unit size"): one run, then `ffprobe` its length against `out.mp4`.
- A question that was cancelled or timed out on the first open job holds the whole queue: ask it once more before you open more jobs.
