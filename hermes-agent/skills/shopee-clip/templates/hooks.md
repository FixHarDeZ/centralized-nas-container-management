# Hook rotation — vary the opener per clip without inventing one each time

Pick ONE hook per clip by category with `perf.py pick-hook --category <cat>` (least recently used over the
clip-log rows AND every storyboard that carried an id of the same family), put its id on the board stamp
(`clipjob.py board <job> --hook-id <id>`, every board) and in the deliver row (`--hook-id`).

Rule: never reuse a `hook_id` for the same category within 5 consecutive rows.

**Same-date ties break on FILE ORDER.** The log records a date, not a time, so when every candidate's most recent use carries the same `date`, LRU picks the id whose last row sits EARLIEST in the file — that is the least-recently-used one, and the wording tie-break below only applies after that.

**The 5-row rule bends for small families:** `perf.py` excludes at most (candidates − 2) recent ids, so a 6-hook
category keeps 2 eligible. Take its pick — do not stall or invent a new id. Only when the pick is wrong for the
product does a tie-break matter: prefer the eligible id whose wording the product actually fits.

**A VO opener that is NOT one of the templates below gets a `custom-<slug>-N` id** (written bespoke for
the clip from the ad/creative): template ids exist to track template rotation, so logging a template id
the VO never spoke corrupts that category's LRU. Slug = short product/job name; N counts the product's
clips. This includes when LRU lands on a template whose wording plainly does not fit the product (a
before/after hook for a product with no before state): write the opener from the ad's own creative and
log the custom id — rotation never justifies a mismatched hook.
**Settle that id BEFORE the board is stamped, from the line you actually wrote on it:** the template's
wording (even with its subject or verb swapped to fit the product) keeps the template id; an opener taken
from the ad's creative takes `custom-<slug>-N`. Never stamp a template id over a bespoke line — the stamp
is one-way: `clipjob.py board --hook-id` rewrites the board record, so once Fix has tapped approval it
resets `sent` (the window `new` reads his reply in) and drops `answer`, and `new` then refuses as
unapproved. A wrong id discovered after the tap can only be recorded in the job's `note`.

## Picking (moved from house-rules 2026-11-26)
The category argument is the `hooks.md` section id (`game|gadget|home|beauty|fashion|food|kids`); an id outside that
set returns `no candidate hook ids` with no list — read the `##` sections of `hooks.md` to get the id, don't
invent one from the product noun.
**A product with no section of its own (hand tools, outdoor gear, sports gear) takes `gadget`** — that is where
the log's prior rows of that class already sit, and `gadget`'s lines are generic enough to take a subject swap.
Never invent a section id for such a product, and never re-pick because the wording feels off: swap the subject
and keep the id (next paragraph).
Split classes go by what the product sells on: an accessory sold on STYLE (a plain eyewear frame, bag, hat) takes
`fashion`; the same form with electronics inside (smart glasses, smartwatch) takes `gadget`.
**Product sections (gadget / home / beauty / fashion / food / kids) are SLOT templates since 2026-12-12:** fill every
`<…>` from the board's `😣 ปัญหาลูกค้า:` line (→ Pain-point opener); whatever fills the slots, the id stays. A problem
that fits none of the six shapes = `custom-<slug>-N`, still problem-first. The swap rules below are for game / gph / pft.
When the picked hook's subject does not fit the product (a desk line for a wearable), keep the returned
`hook_id` and swap only the subject noun — the LRU tracks ids, not wording, so a rewritten line with the
original id keeps the history intact; do not re-pick for a subject mismatch.
For a placeholder that must name ANOTHER game (`gph-1`'s `<เกมที่คล้าย>`), choose by genre *and* by how certainly
the name reads in Thai (house-rules → brand name): sharing the genre is enough — the technically closest title is
the wrong pick if its Thai reading is uncertain, and the id still stays. The same holds for a verb that
contradicts the product's state: `gph-3` ("ต้องพรีฯ") is wrong once the game is already on sale → swap that
verb only (ต้องมี / ต้องโดน), keep the id, and name the change in the delivery notes. It also holds for a CLAIM
the product contradicts — a palm-size line for a five-piece tool set, a "single" line for a multipack: swap only
that claim (size/scale → a count or capability phrase), keep the id and the rest of the template's wording, and
name the swap in the delivery notes; a claim the product cannot back is never spoken just because LRU picked it.
**A personal-experience opener is a claim, not a template slot.** An opener that asserts the presenter's own use or history ("ใช้มาสักพักแล้ว", "ลองใช้มาหนึ่งสัปดาห์", "ติดมาตั้งนาน") cannot be backed for a product sourced from its listing or ad, because nobody on the team used it. Skip that id even when LRU lands on it, and take the next eligible id whose line is true of the product as shown.
**One test separates a subject swap from a bespoke line: does the sentence stay TRUE of this product with only
the subject noun changed?** A desk line for a wearable still describes the wearable (swap the noun, keep the
id — that example IS this shape), while a desk-DECOR line for a hand tool stays false however the noun is swapped
(a screwdriver set does not make a workdesk look expensive): no noun swap repairs a premise the product does not
live in, so that is the "wording plainly does not fit" branch — write the opener from the ad's own creative and
take `custom-<slug>-N`. Settle it before the board is stamped: the stamp is one-way, and a wrong id found after
Fix's tap can only be recorded in the job's `note`.

## เกม / ตลับเกม (`game`)
**กติกาใหม่ของ Fix (2026-10-28): คลิปแผ่นเกมห้ามใช้ hook/เสียงพากย์แนวนี้ "วางบนชั้นแล้วเพื่อนทักทุกครั้งที่มาบ้าน"** (ใช้ไปแล้วในคลิป FINAL FANTASY RESONANCE — เขาสั่งเลิกเด็ดขาด) ให้ hook + voiceover พูดถึง **ตัวเกม** แทน: แนวเกม (RPG / แอคชัน / ผจญภัย / สยองขวัญ / ไฟต์เตอร์ / แข่งรถ / จำลองสถานการณ์), เนื้อเรื่อง, เกมเพลย์ หรือระบบการเล่น — แนวเกมนั้น **หาจาก `web_search` ครั้งเดียว** (ชื่อเกม + publisher/แพลตฟอร์มทางการ): ลิสติ้ง Shopee อ่านไม่ได้เพราะ WAF จึงเป็นแหล่งข้อมูลที่ใช้ไม่ได้จริง, และผลค้นหาทางการยืนยันได้ทั้ง แนวเกม + วันวางจำหน่าย (ใช้เป็นวันที่ในคลิปได้) + ภาษาที่รองรับ (ใช้ยืนยัน region/language ที่ Fix ส่งมา) แล้วเติมลง `<แนวเกม>` ใน hook ที่เป็น template — **ค้นครั้งแรกให้ใช้ภาษาของ publisher ด้วย**: query ชื่อเกมภาษาอังกฤษล้วนคืนผลว่างได้จริงสำหรับเกมที่ marketing ญี่ปุ่น (เช่น FINAL FANTASY RESONANCE ค้นอังกฤษได้ 0 รายการ แต่ `ชื่อเกม + スクウェア・エニックス + 発売日` ได้ press release ทางการทันที) ซึ่งให้ แนวเกม (ジャンル) + วันวางจำหน่าย + ตาราง対応言語 ที่ยืนยัน region/language ของตลับที่ Fix ส่งมา — ถ้า query แรกคืนว่าง ให้สลับภาษาอีกครั้งเดียวแล้วหยุด อย่าวนลูป

**Fix 2026-11-26: "คำ hook ซ้ำๆ ตลอด น่าเบื่อ"** (ตัวอย่างที่เขายก: "เบื่อเกมจำเจเดิมๆ อยู่ใช่ไหม") — เดิมมีแค่ 4 ประโยค
ใช้ไป 30 คลิป และ `game-2` "เบื่อเกมเดิมๆ ที่เล่นยังไงก็จำเจอยู่ไหม?" ขึ้นบอร์ดซ้ำ 3 ครั้งใน 12 วัน (gundam-ro 11-14,
gotg 11-20, metroid 11-26) เพราะทุกครั้งที่ฟิกสั่งแก้ แถว log เป็น custom id แล้ว template ไม่เคยแก่ลง. กติกา:
- **ทุก hook ต้องมีของที่เกมนี้มีเกมเดียว** — ชื่อซีรีส์ / เนื้อเรื่อง / ตัวเอก / ระบบเด่น / โลกของเกม / จำนวนผู้เล่น /
  แพลตฟอร์มที่เพิ่งมาลง — มาจาก `web_search` ครั้งเดียวข้างบน หรือจากชื่อสินค้าเอง. ประโยคที่ยกไปใส่เกมอื่นได้ทั้งดุ้น
  = ใช้ไม่ได้ ให้ข้ามไป id ถัดไปที่ข้อมูลครบ.
- **ห้าม:** "เบื่อเกมเดิม / จำเจ / เกมซ้ำๆ" ทุกรูปแบบ, "เกมแนวนี้" ลอยๆ ไม่บอกแนว, "ของมันต้องมี" เปิดคลิป, และชั้นวาง/เพื่อนทัก (กฎ 10-28).
- **ยาว ≤ ~36 ตัวอักษร** (นับแบบ `vo_rate`: ก-๙ + ละติน/ตัวเลข ≈ 3 วิ) — hook เป็นแค่ต้นประโยคของช็อต 1 ที่เหลือต้องพอให้จุดขาย. **ชื่อเกม/ซีรีส์ยาวกินงบ ให้ตัดหางของแม่แบบ ไม่ใช่ตัดชื่อ** (`แฟน The Apothecary Diaries ภาคนี้ต้องมีติดเครื่อง` = 42 ตัวอักษร → ตัด `ติดเครื่อง` เหลือ `…ภาคนี้ต้องมี` = 35): ชื่อคือส่วนที่ทำให้ hook ระบุเกมนี้เกมเดียว ส่วนหางแม่แบบเป็นแค่คำเสริม — ตัดชื่อแล้ว hook ใช้กับเกมอื่นได้ทั้งดุ้น = ผิดกติกาข้อบน. วัดด้วย `len(re.findall(r'[ก-๙A-Za-z0-9]', hook))` ก่อนส่งบอร์ด.
- เลือก id ด้วย `perf.py pick-hook --category game` แล้วส่ง id เดียวกันใน `clipjob.py board <job> --hook-id <id>`
  ทุกบอร์ด: picker นับทุกบอร์ดเป็นการใช้ (ฟิกเปลี่ยนเป็นประโยคของเขาเอง template นั้นก็ถือว่าใช้ไปแล้ว). id ที่ได้มา
  แต่ข้อมูลไม่ครบ (ไม่มีซีรีส์ / ไม่มี co-op) → `--candidates` เฉพาะ id ที่ข้อมูลครบ แล้วรันใหม่.
- **`game-3`'s fill comes from the source, never from the cover art:** the face printed on the box is not a
  playability source — the same search can name a custom/original protagonist and remove the very mechanic the
  cover shows. When the source refutes the cover's implied hero, fill the VERIFIED ROLE instead (e.g.
  `นักล่าไททัน`) and keep the id; naming the cover's character is a claim with no source.

| id | ประโยคเปิด (เติม `<…>` จากผลค้น) | ต้องมีจากแหล่ง | ตัวอย่าง |
|---|---|---|---|
| `game-1` | "แฟน <ซีรีส์> ภาคนี้ต้องมีติดเครื่อง" | เกมเป็นภาคหนึ่งของซีรีส์จริง | แฟน Metroid ภาคนี้ต้องมีติดเครื่อง |
| `game-2` | "ถ้าต้อง<สถานการณ์ของเกม> จะรอดไหม" | เนื้อเรื่อง/สถานการณ์เปิดเกม ≤6 คำ | ถ้าต้องติดอยู่บนดาวสัตว์ประหลาด จะรอดไหม |
| `game-3` | "เกมนี้ได้เล่นเป็น<ตัวเอก/บทบาท>" | ตัวเอกหรือบทบาทผู้เล่น | เกมนี้ได้เล่นเป็นนักล่าค่าหัวในชุดเกราะ |
| `game-4` | "เกมนี้<ระบบเด่น>ได้ด้วยนะ" | ระบบการเล่นที่ทางการโปรโมต 1 อย่าง | เกมนี้ม้วนตัวเป็นลูกบอลกลิ้งหนีได้ด้วยนะ |
| `game-5` | "พาไปเดินเล่นใน<โลกของเกม>กัน" | ฉาก/ยุค/โลกของเกม | พาไปเดินเล่นในญี่ปุ่นยุคซามูไรกัน |
| `game-6` | "ใครชอบ <เกมที่คล้าย> ตัวนี้ต้องลอง" | เกมดังแนวเดียวกันที่เทียบได้ชัด (ไม่มี = ข้าม) | ใครชอบ Hollow Knight ตัวนี้ต้องลอง |
| `game-7` | "ชวนเพื่อนมาเล่นด้วยกันได้<จำนวน>คน" | multiplayer/co-op + จำนวนคน (พูดเป็นคำ) | ชวนเพื่อนมาเล่นด้วยกันได้สี่คน |
| `game-8` | "<ชื่อเกมสั้น> มาลง <แพลตฟอร์ม> แล้ว" | ฉบับแพลตฟอร์มนี้วางขายแล้วไม่เกิน 12 เดือน — ยังไม่วางขาย (พรีออเดอร์ / อีกไม่กี่วันก็ปล่อย) ใช้ไม่ได้ เพราะกริยา "แล้ว" ผิด → `--candidates` ตัวอื่น | Oblivion ฉบับรีมาสเตอร์ มาลง Switch 2 แล้ว |
| `game-9` | "<ชื่อเกมสั้น> ตลับนี้มีอะไรให้เล่น ดูกัน" | ชื่อเกมจากชื่อสินค้า (ตัวสำรองเมื่อค้นไม่เจออะไร) | Metroid ตลับนี้มีอะไรให้เล่น ดูกัน |

ตัวอย่างในตารางห้ามพูดตามคำต่อคำกับเกมอื่น — เป็นแค่รูปประโยค. ชื่อเกม/ซีรีส์อังกฤษพูดตามที่อ่านออกเสียงแน่ใจ
(house-rules → brand name) ไม่แน่ใจ = ใช้ id ที่ไม่ต้องพูดชื่อ.
ถ้อยคำที่เลิกใช้แล้ว (id เดิมถูกเขียนทับ 2026-11-26 ห้ามพูด): game-1 "สายเกม<แนวเกม>ฟังทางนี้…",
game-2 "เบื่อเกมเดิมๆ ที่เล่นยังไงก็จำเจอยู่ไหม?", game-3 "<แนวเกม>ที่เล่นแล้ววางจอยไม่ลง ตัวนี้ต้องมี",
game-4 "ของมันต้องมีสำหรับคนที่รอเกมแนวนี้อยู่".
- **ก่อนค้น ให้สแกน `/opt/data/clips/logs/clip-log.jsonl` หาชื่อเกมเดียวกันก่อน** (อีกแพลตฟอร์ม / อีกรุ่นของเกมที่เคยทำคลิปไว้) — แถว log *อาจ* ทิ้งแนวเกม + วันวางจำหน่าย + ภาษาที่ยืนยันจากแหล่งทางการไว้ใน `notes` (notes ส่วนใหญ่เป็นบันทึกเทคนิคเรื่องเสียง/ซับ ไม่ใช่ข้อมูลเกม จึงไม่ใช่ทุกแถวที่มี) ถ้าแถวของเกมเดิมมีครบก็ใช้ซ้ำและข้าม `web_search` ไปได้ (เกมเดียวกันเพิ่งทำคลิป Switch แล้วมาทำ PS5 = ข้อมูลชุดเดิม ไม่ต้องค้นใหม่); **ถ้าแถวไม่ได้ทิ้งไว้ อย่าสมมติว่ามีใน log — ค้นตามกฎข้างบนหนึ่งครั้ง แล้วใช้ผลค้นนั้น**
- **ค้นแล้วไม่เจอแนว/ข้อมูลเกมเลย** → `game-9` (ใช้แค่ชื่อเกมจากชื่อสินค้า) และอย่าเดาแนวในเสียงพากย์
- **ทิศทาง hook ของฟิกก็เป็น claim เช่นกัน:** ถ้าเขาสั่ง hook แนวนั้นแน่นี้พร้อมระบุ attribute (2D / open-world / co-op / เล่นคนเดียว) ให้ยืนยัน attribute นั้นจากแหล่งเดียวกับที่ค้นแนวเกมก่อนใส่เสียงพากย์ — ผลค้นยืนยัน "แนว" ได้ แต่ไม่ได้ยืนยันทุกอย่างที่ direction บอก, และกับเกม "label สินค้า" คือแหล่งนั้นเอง: ยืนยันไม่ได้ = ตัดคำนั้นทิ้งแล้วคงเจตนาไว้ ไม่ใช่พูดตาม

## เกมเพลย์ / trailer footage (preset `gameplay` — `gph-N`)
**New ids `gph-1`..`gph-10` (2026-11-05).** Do **not** reuse or extend `gameplay-N` — those are old per-clip counters already in `/opt/data/clips/logs/clip-log.jsonl`; from now on log `hook_id:"gph-N"` for gameplay clips. LRU / 5-row rule / same-date tie-break exactly as above, looked up over rows with `style:"gameplay"`.
Placeholders: `<แนวเกม>` (genre from the one `web_search`), `<เกมที่คล้าย>` (a well-known game in the same genre/series — must be a real, obvious comparison; skip the hook if none), `<จำนวนวัน>` (days from post date to release, written as a word for TTS).
**📅 = needs a day-level release date confirmed by two sources** (store page = search result, per gameplay-clips step 1). If only month-level is safe, do NOT pick a 📅 hook — take the next LRU one. All hooks are price-free; never pair them with "ถูก/คุ้ม/ลด" wording.
EN pill = the caption for the hook beat (≤2 words, EN only).

| id | Thai spoken opener | type | EN pill | 📅 |
|---|---|---|---|---|
| `gph-1` | "ถ้าชอบ <เกมที่คล้าย> ตัวนี้ห้ามพลาด" | comparison | `MUST PLAY` | |
| `gph-2` | "อีก <จำนวนวัน> วันได้เล่นแล้ว นับถอยหลังกันเลย" | countdown | `ALMOST HERE` | 📅 |
| `gph-3` | "ฉากนี้แหละ คือเหตุผลที่ต้องพรีฯ" | pattern-interrupt (cut on the best shot) | `THIS SCENE` | |
| `gph-4` | "สาย<แนวเกม>ห้ามเลื่อนผ่าน ดูให้จบก่อน" | callout | `WAIT FOR IT` | |
| `gph-5` | "ใครเล่นฉากนี้ผ่านรอบเดียว ขอคารวะ" | challenge | `TRY THIS` | |
| `gph-6` | "รู้ยัง? เกมนี้ทำได้มากกว่าที่ trailer บอก" | curiosity | `NO WAY` | |
| `gph-7` | "เตรียมเคลียร์ตารางได้เลย <แนวเกม>ตัวนี้มาแน่" | hype | `CLEAR SCHEDULE` | |
| `gph-8` | "หยุดก่อน! ดูช็อตนี้แล้วจะเข้าใจ" | pattern-interrupt | `STOP` | |
| `gph-9` | "เกมที่แก๊งเพื่อนต้องนัดเล่นด้วยกัน" | social | `SQUAD UP` | |
| `gph-10` | "วันที่ <วันวางขาย> นี้ ใครยังไม่พรีฯ ระวังตกขบวน" | FOMO / release date | `DAY ONE` | 📅 |

Notes: `gph-10`'s `<วันวางขาย>` is spoken as words ("สิบห้าพฤศจิกายน"); on the pill use `DAY ONE` or `25 FEB` style (≤2 words), never the full date with year. `gph-1`/`gph-4`/`gph-7` without a confirmed `<เกมที่คล้าย>`/`<แนวเกม>` → choose another id rather than guessing.
- **A hook the FOOTAGE cannot pay off is the same call**: `gph-5` needs a scene the viewer could fail (a jump, a trick, a hard corner) — no such shot in the source → take the next eligible id instead of forcing the line (`gph-8`/`gph-6` carry no premise); a swapped noun cannot invent the missing beat.
- **The pill column must fit `build_v5`'s 2-word pill gate**: `gph-4`'s `WAIT FOR IT` is 4 words and the build hard-fails any pill over 2 → use `DON'T SKIP` (same callout meaning) as the pill when gph-4 is picked, keep the id, and name the swap in the delivery notes.
- **`gph-7`'s "มาแน่" fits only a game that is not on sale yet** (pre-order / upcoming). Once it ships, swap the verb (ต้องมี / ต้องโดน) and keep the id — the same rule as `gph-3` above.

## สินค้า — footage จากวิดีโอทางการ (preset `footage` — `pft-N`, added 2026-11-10)
For 🎬 product clips cut from the brand's own film (gameplay-clips `references/product-footage.md`). Pick with
`perf.py pick-hook --category <product category> --prefix pft-`; LRU / 5-row rule as above over rows of that
category. Hooks describe what the footage SHOWS — never a personal-use claim ("ใช้มาหนึ่งสัปดาห์") because
nobody used it, and never price/ถูก/คุ้ม/ลด. Placeholders: `<สินค้า>` = short Thai product noun ("แว่น XR",
"เครื่องซักผ้า"); `<ฟีเจอร์>` = ONE feature stated on the brand page (skip the hook if none).

| id | Thai spoken opener | type | EN pill |
|---|---|---|---|
| `pft-1` | "ดูช็อตนี้ก่อน แล้วจะรู้ว่าทำไมคนพูดถึง<สินค้า>ตัวนี้" | pattern-interrupt (hero shot) | `WATCH THIS` |
| `pft-2` | "<สินค้า>ทำแบบนี้ได้ด้วยเหรอ" | curiosity | `NO WAY` |
| `pft-3` | "ใครกำลังหา<สินค้า>อยู่ ดูตัวนี้ก่อนตัดสินใจ" | callout | `WATCH FIRST` |
| `pft-4` | "<ฟีเจอร์> ฟีเจอร์เดียวที่ทำให้ตัวนี้ไม่เหมือนใคร" | feature | `ONE FEATURE` |
| `pft-5` | "สามอย่างที่<สินค้า>ตัวนี้ทำได้ ดูให้จบ" | list | `TOP 3` |
| `pft-6` | "ดูการทำงานจริงของมันกันเลย" | demo | `SEE IT` |
| `pft-7` | "บ้านไหนยังใช้แบบเดิมอยู่ ลองดูอันนี้" | upgrade | `UPGRADE` |
| `pft-8` | "หน้าตาของจริงเป็นแบบนี้ ไม่ใช่แค่ในรูป" | reveal | `REAL LOOK` |

## Pain-point opener — every PRODUCT hook (Fix 2026-12-12)
Fix: "สังเกตหลายคลิปแล้วชอบใช้ hook ว่าของที่ใช้ทุกวันมีอยู่ไม่กี่ชิ้น, ใช้ชิ้นนี้แล้วบอกตรงๆว่าติด … hook ซ้ำซากมาก
อยากให้ hook พูดถึงปัญหาของลูกค้าที่จะต้องการสินค้าเรามากกว่า" — his two examples: a bed → "เจอปัญหาปวดหลังกันไหม
ปัญหาอาจจะเพราะเตียงที่ใช้อยู่"; a tool bag → "มีปัญหาพกอุปกรณ์ช่างลำบาก หาอุปกรณ์ไม่เจออยู่ไหม". The 2026-11 stock
lines (feature boasts, "ใช้มาสักพัก…ติด", "…ใช้ทุกวัน มีไม่กี่ชิ้น") are retired; every section below is problem-first.
1. **Problem first, on the board:** before writing the hook put `😣 ปัญหาลูกค้า: <ปัญหา>` on the board (under the
   🔎 line) — ONE problem the buyer of THIS product has, that a feature the listing / ad / Fix's order confirms answers:
   a situation + its pain (พกเครื่องมือลำบาก หาของไม่เจอ · ตื่นมาปวดหลัง · ห้องร้อนนอนไม่หลับ). Not a feature
   ("ช่องเยอะ"), not a mood ("ชีวิตดีขึ้น"). Fix signs it with the board.
2. **Shot 1's พากย์ opens ON that problem** — the template's `<…>` slots are filled from the 😣 line — and the product
   comes in right after as the answer ("…อยู่ไหม กระเป๋าคาดเอวใบนี้ ช่องเยอะ…"). Hook part ≤ ~40 counted chars
   (`len(re.findall(r'[ก-๙A-Za-z0-9]', hook))`): it shares an 8 s shot with the selling points.
3. **Hedge the cause, never promise a cure:** "อาจเพราะ<ของเดิม>" is fine; "แก้ปวดหลัง / หายขาด / รักษา / ปลอดภัย 100%"
   never (house-rules → Claims; beauty / kids / bedding most of all).
4. **No personal-use claim** (ใช้มาสักพัก, ขอยอมรับตรงๆ, ใช้ทุกวันจริงๆ, หยิบมาใส่บ่อย, ลองใช้มา): nobody on the team used it.
5. **Rotate the SHAPE, not just the id:** each section has the same six shapes (ถามตรง / ทีไร…ทุกที / ใครเคย…บ้าง /
   อาจเพราะ / ยัง…อยู่หรือเปล่า / คนกลุ่มนี้ ดูอันนี้) under its own ids; `perf.py pick-hook` LRU picks the id, the
   example is only the shape — never speak an example verbatim for another product.
6. **Bespoke line = `custom-<slug>-N`, still problem-first** (the 😣 line is required either way).
**Gate:** `clipjob.py board` (stamp AND `--check`) refuses a product board with no `😣 ปัญหาลูกค้า:` line, a personal-use
claim in any พากย์, or shot 1 opening on a retired stock line (`scripts/hookrule.py`; game / gph / pft / 🎬 footage boards
are skipped). `CLIPJOB_HOOK_OK=1` only when Fix wrote the line himself — note it in the job. "We used it ourselves" («เราลองใช้…มาเองแล้ว»,
«รีวิวใช้เองจริง») is refused on the board's first line, voice and graphics, in the shot prompt, and at `deliver` in caption, hook, comment, cover,
graphics and a voice made in post; only his own typed words open it. «รีวิวถ่ายเอง» is a filming style, no claim.
ถ้อยคำที่เลิกใช้แล้ว (สินค้า, id เดิมถูกลบ 2026-12-12 ห้ามพูด — gadget-1..6, home-1..6, beauty-1..6, fashion-1..6, food-1..6,
kids-1..6): "ของชิ้นเล็กที่ทำให้โต๊ะทำงานดูแพงขึ้นทันที", "ใช้มาสักพักแล้ว ขอยอมรับตรงๆ ว่าติด",
"สเปกเทียบกับรุ่นที่คนนิยม ตัวนี้ชนะขาด", "อันนี้เล็กแค่ฝ่ามือ แต่ทำได้เยอะเกินคาด", "ใครยังทำแบบเดิมอยู่ ดูอันนี้ก่อน",
"ของที่ซื้อมาแล้วใช้ทุกวันจริงๆ มีไม่กี่ชิ้น นี่คือหนึ่งในนั้น", "งานบ้านที่เคยเหนื่อย ตอนนี้เหลือแค่กดปุ่มเดียว",
"ลองใช้มาหนึ่งสัปดาห์ ผลลัพธ์คือ…", "มุมไหนของบ้านที่จัดการยากที่สุด? ตัวนี้จัดให้", "ห้องรกแค่ไหน ดูก่อนกับหลังใช้ตัวนี้",
"ทริคเล็กๆ ที่ทำให้บ้านน่าอยู่ขึ้นแบบไม่ต้องรีโนเวท", "ใครขี้เกียจทำงานบ้านเหมือนกัน ยกมือ", "อยากหน้าดูสดใส ข้อแรกเลยคือ…",
"ใช้แทนตัวที่เคยใช้มาหลายขวด สรุปคือเวิร์กกว่า", "เนื้อสัมผัสแบบนี้ ให้ฟีลแบบนี้ หายากนะ", "ทาไปครั้งเดียว เพื่อนทักว่าทำอะไรมา",
"สายผิวแพ้ง่ายฟังทางนี้", "ขั้นตอนเดียวที่เพิ่มเข้ามา แล้วผิวเปลี่ยนเลย", "ชิ้นเดียวแมตช์ได้หลายลุค ลองดู",
"หยิบมาใส่บ่อยที่สุดในสัปดาห์นี้", "ผ้าดีไซน์โดน แต่ที่สำคัญกว่าคือใส่สบาย", "ไม่รู้จะใส่อะไร หยิบตัวนี้ไม่เคยพลาด",
"ลุคนี้ใส่ไปไหนก็มีคนถามว่าซื้อที่ไหน", "ใส่ทั้งวันยังไม่อยากถอด", "ของกินตุนไว้ที่บ้าน ไม่เคยเหลือ",
"ครั้งแรกที่ลอง ครั้งที่สองสั่งซ้ำแล้ว", "ของกินเล่นที่ไม่ต้องรู้สึกผิด", "เปิดถุงแล้วหยุดไม่ได้ เตือนแล้วนะ",
"หิวตอนดึกทีไร หยิบอันนี้ตลอด", "รสชาติที่ต้องลองเองถึงจะเข้าใจ", "ของใช้ลูกที่แม่บอกว่าซื้อแล้วไม่เสียดาย",
"พาลูกออกไปข้างนอกทีไร ต้องมีตัวนี้ติดไปด้วย", "ลูกชอบ แม่ก็สบาย ดูกัน", "ตัวช่วยแม่มือใหม่ ที่อยากให้รู้จัก".

## อิเล็กทรอนิกส์ / แก็ดเจ็ต / เครื่องมือช่าง (`gadget`)
- `gadget-7` — "<ปัญหา>อยู่ไหม" · เช่น พกเครื่องมือลำบาก หาของไม่เจออยู่ไหม
- `gadget-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น ประกอบตู้เองทีไร เมื่อยข้อมือทุกที
- `gadget-9` — "ใครเคย<ปัญหา>บ้าง" · เช่น ใครเคยแบตมือถือหมดกลางทางบ้าง
- `gadget-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น ชาร์จช้า อาจเพราะหัวชาร์จที่ใช้อยู่
- `gadget-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังขันน็อตทีละตัวด้วยมืออยู่หรือเปล่า
- `gadget-12` — "<คนกลุ่มนี้>ที่<ปัญหา> ดูอันนี้" · เช่น ช่างที่ต้องหยิบเครื่องมือบ่อย ดูอันนี้

## บ้าน / ครัว / ความสะอาด (`home`)
- `home-7` — "<ปัญหา>กันอยู่ไหม" · เช่น ของจุกจิกวางเกลื่อนโต๊ะกันอยู่ไหม
- `home-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น ขัดห้องน้ำทีไร ปวดหลังทุกที
- `home-9` — "ใครเคย<ปัญหา>บ้าง" · เช่น ใครเคยหาของในตู้ไม่เจอบ้าง
- `home-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น เปิดพัดลมยังร้อน อาจเพราะลมไม่ทั่วห้อง
- `home-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังก้มถูพื้นอยู่หรือเปล่า
- `home-12` — "<บ้านแบบไหน>ที่<ปัญหา> ดูอันนี้" · เช่น บ้านไหนของเยอะจนไม่มีที่เก็บ ดูอันนี้

## ความงาม / ดูแลตัวเอง (`beauty`)
No skin/medical result promised — the problem is what the buyer sees or feels, the product is "ตัวนี้" not a cure.
- `beauty-7` — "<ปัญหา>กันไหม" · เช่น ผมชี้ฟูจัดทรงไม่อยู่กันไหม
- `beauty-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น แต่งหน้าทีไร บ่ายๆ หน้ามันทุกที
- `beauty-9` — "ใครเคย<ปัญหา>บ้าง" · เช่น ใครเคยทากันแดดแล้วหน้าวอกบ้าง
- `beauty-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น ผมแห้งชี้ฟู อาจเพราะแชมพูที่ใช้อยู่
- `beauty-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังล้างเครื่องสำอางหลายรอบอยู่หรือเปล่า
- `beauty-12` — "สาย<สภาพผิว/ผม>ที่<ปัญหา> ฟังทางนี้" · เช่น สายผิวแพ้ง่ายที่หาครีมยาก ฟังทางนี้

## เสื้อผ้า / แฟชั่น (`fashion`)
- `fashion-7` — "<ปัญหา>กันไหม" · เช่น เช้าๆ ยืนหน้าตู้ไม่รู้จะใส่อะไรกันไหม
- `fashion-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น ออกไปข้างนอกทีไร เหงื่อซึมเสื้อทุกที
- `fashion-9` — "ใครเคย<ปัญหา>บ้าง" · เช่น ใครเคยใส่ฮู้ดแล้วร้อนอบบ้าง
- `fashion-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น ใส่แล้วดูตัวใหญ่ อาจเพราะทรงเสื้อ
- `fashion-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังรีดเสื้อทุกเช้าอยู่หรือเปล่า
- `fashion-12` — "<คนกลุ่มนี้>ที่<ปัญหา> ดูตัวนี้" · เช่น สาวตัวเล็กที่หากางเกงพอดียาก ดูตัวนี้

## อาหาร / ของกิน (`food`)
No health / diet claim (ลดน้ำหนัก, ดีต่อสุขภาพ) — the problem is hunger, time, taste.
- `food-7` — "<ปัญหา>กันไหม" · เช่น หิวตอนดึกแต่ไม่อยากทำกับข้าวกันไหม
- `food-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น ทำงานทีไร บ่ายๆ ง่วงทุกที
- `food-9` — "ใครเคย<ปัญหา>บ้าง" · เช่น ใครเคยหิวกลางดึกแต่ในตู้ไม่มีอะไรบ้าง
- `food-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น กับข้าวจืด อาจเพราะยังไม่มีน้ำพริกดีๆ
- `food-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังขับรถไปซื้อกาแฟทุกเช้าอยู่หรือเปล่า
- `food-12` — "<คนกลุ่มนี้>ที่<ปัญหา> ดูอันนี้" · เช่น สายทำงานดึกที่หิวบ่อย ดูอันนี้

## แม่และเด็ก / ของใช้เด็ก (`kids`, added 2026-12-08)
Every product bought FOR a child (stroller, car seat, high chair, toys, kids' clothes, baby care), with or without
the mother + child cast (`references/kids-mode.md`). No safety / health claim in the hook (house-rules → Claims): the
problem is the parent's day (เหนื่อย, งอแง, ของเยอะ), never the child's health.
- `kids-7` — "แม่ๆ <ปัญหา>กันอยู่ไหม" · เช่น แม่ๆ พาลูกเดินห้างแล้วเหนื่อยกันอยู่ไหม
- `kids-8` — "<ตอนทำอะไร>ทีไร <ปัญหา>ทุกที" · เช่น พาลูกออกไปข้างนอกทีไร ลูกงอแงทุกที
- `kids-9` — "แม่คนไหนเคย<ปัญหา>บ้าง" · เช่น แม่คนไหนเคยจัดของลูกไม่ลงกระเป๋าบ้าง
- `kids-10` — "<อาการ> อาจเพราะ<ของเดิม>" · เช่น ลูกไม่ยอมนั่งรถเข็น อาจเพราะเบาะแข็ง
- `kids-11` — "ยัง<วิธีเดิมที่ลำบาก>อยู่หรือเปล่า" · เช่น ยังอุ้มลูกเดินทั้งวันอยู่หรือเปล่า
- `kids-12` — "แม่มือใหม่ที่<ปัญหา> ดูอันนี้" · เช่น แม่มือใหม่ที่จัดของลูกไม่ถูก ดูอันนี้

## hook_id selection with performance (when data exists)
Perf numbers live in `/opt/data/clips/logs/perf-log.jsonl` (one row per stats reading, joined to `/opt/data/clips/logs/clip-log.jsonl` by `sha256`) — **never inside clip-log rows**. Details: `references/performance-tracking.md`.
Pick with the script instead of by hand:
`python3 scripts/perf.py pick-hook --category <cat>` (gameplay: `--category game --prefix gph-`, or `--candidates gph-1,gph-3,...` to pass only ids whose 📅/placeholder needs are met).
- It excludes ids used in the last 3 rows of the category, ranks the rest by Bayesian-smoothed CTR (prior 2% over 500 views, so unseen hooks still get explored), and falls back to plain LRU when no perf data exists.
- `orders` is not used for ranking (clicks-per-view is the hook's job; orders depend on the product).
- Record stats only with `perf.py add` when Fix supplies numbers; never edit old clip-log rows.

## Soft CTA — RETIRED 2026-12-04
Fix: no clip ends on "ลิงก์อยู่ใต้คลิป" any more (`cta-1..3` deleted). End on a selling point; a short closer
("ของมันต้องมี!") at most once in 10 clips (`repeatrule.py` refuses the next); `clipjob.py` refuses a link line (house-rules → No link CTA).

## Post hook — the 🪝 copy button (Fix 2026-11-26)
Fix: "อยากได้ปุ่ม copy คำ hook ของคลิปเพิ่มอีกปุ่ม เป็นคำ hook ใหม่ที่ไม่ใช้คำซ้ำเดิมๆ". `clipjob.py deliver --post-hook
"<line>"` (every mode, 🎬 too) puts it on the first copy button, above hashtags and basket link (Fix's chat and
the Secretary copy); he pastes it as the first line of his post.
- **Write it new for this clip at deliver time.** It is not a template above and need not be the spoken opener:
  one Thai line, ≤120 chars (aim 40–80), 1–2 emoji at most.
- **Product clips: lead with the buyer's problem here too (Fix 2026-12-12)** — the same 😣 problem from a different
  situation than the spoken opener ("ขึ้นนั่งร้านทีไร ต้องปีนลงมาหยิบไขควงทุกที"), then the one thing that answers it.
- **Build it on something only this product has** — the facts the board already confirmed (the game's premise /
  hero / mechanic, the gadget's one spec, the cream's texture, the toy's sound) — as a scroll-stopper: a question,
  a POV, a surprising fact, a challenge.
- No price/discount wording, no CJK, no เบื่อ…เดิม / จำเจ, no line from this file with the noun swapped.
- `deliver` refuses a line that repeats any hook line in this file or the post hook of an earlier clip
  (char-bigram ≥ 0.6 after the product's own name words are removed, or one inside the other). The refusal quotes
  the line it matched and its date: write ONE line from a different angle, never re-word the matched one. A rerun
  or revision of the same job may reuse its own line.
- **The spoken opener is usually one of the template lines above, so the first draft of a post-hook naturally
  comes out as that opener re-worded — the bigram check catches it and `deliver` refuses.** Draft the post-hook
  from a DIFFERENT fact than the opener (the closer, the count, the use-context, the shape of the product) and
  `send_status.py --check` it before the deliver call, so a refusal never costs a full deliver round.

## Comment — the 💬 copy button (Fix 2026-11-30)
Fix: "เพิ่มปุ่ม copy อีกปุ่มสำหรับเอาไว้ไป comment ในคลิปผมเอง เป็นคำชวนคุยกับคนที่มาสนใจโพส". `clipjob.py deliver
--comment "<line>"` (every mode) = the copy button under 🔎 in the last message (Fix 2026-12-28); he pastes it as the first comment under his own post.
- **A friend chatting in the comments, not a seller.** Tease the product's one real trait, then call the viewers in:
  a question, a dare, a playful warning. His examples:
  - ไม้เดินเขาเบามาก → "เบาจนลืมว่าถือไม้อยู่พอทน เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ"
  - แผ่นเกม → "เล่นจบกันมั่งไหมเพื่อนๆ" / "จัดมาดองเกมกันไว้ก่อนดี"
- One Thai line, ≤120 chars (aim 20–70), casual (เพื่อนๆ / กัน / มั่ง), 0–2 emoji, no CJK. Write it new for
  this product — not his examples with the noun swapped.
- `deliver` refuses: selling words (price, ลิงก์, ตะกร้า, พิกัด, โค้ด, a URL — the post sells, the comment chats),
  no talk marker (ไหม / ใคร / บ้าง / มั่ง / กัน / เพื่อน / นะ / ยัง / ?), the same line as this clip's post hook,
  or one that repeats an earlier clip's comment (same bigram rule as the post hook).

## Search words — the 🔎 message (Fix 2026-12-25)
Fix: "อยากให้ตอนส่งคลิปมียิงข้อความ keyword สำหรับเอาไป search หาของเพิ่มเข้าตะกร้าให้ด้วย เช่น งาน HDD ก็ยิงว่า WD 2 TB EXT HDD 2.5 My Passport".
`deliver` sends it by itself in every mode, as the last message (🔎 button, then 💬 comment), to his chat and the Secretary copy. `searchword.py` makes it from
the job's product name (brand + model + size + kind; no code, bracket, option list or selling words). Only when that name is not what
people type (a kind without its Thai word, a nickname): `--keyword "<words>"`, same shape. Never type it into the chat yourself.
