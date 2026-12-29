# 🧊 3D insert: 5-6 s inside the product, in the middle of a review clip

Fix 2026-12-24 «ทำเป็นท่อนแทรก 5-6 วิในคลิปรีวิวได้เลย». For products whose selling point is inside, where no camera can go: a **CPU**
(the models in `insert3d.py` `CPUS`), a **power supply**, a **power bank**, an **M.2 SSD** (NVMe or SATA; not a 2.5" one), an
**LCD monitor** (not OLED, portable or a TV), a **USB charger** (wall or desktop; not wireless or car), a **graphics card** (the card itself, not a PC, a notebook or a bracket),
a **hard drive**, external or bare 3.5" / 2.5" SATA (the drive itself; not a box/dock/cable/bag for one, a NAS or recorder, a drive sold for the games on it),
**storage on chips** (2.5" SATA SSD, USB stick, microSD, SD card; not a portable SSD in its own box, a reader, or the card that comes with a camera or a phone),
an **electric drill, screwdriver or wrench** (the machine; not a hand tool, a bit, a socket, a battery or bag for one, a grinder or a saw),
a **floor, desk, wall or industrial fan** (a grille and a motor behind it; not turbo, tower, ceiling, mist, or a part of one),
a **portable fan** (a barrel «jet fan», or a round grille on a handle; not round the neck, without blades, a phone cooler, or a case or battery for one),
a **desktop mainboard** (the board itself; not a bundle with CPU or memory, nor a notebook's, a TV's or an appliance's),
a **machine that moves air** (hair dryer, blower, hand-held or stick vacuum, carpet washer; not a robot, canister or mite vacuum, a heat gun, an air bed, a filter or bag for one),
a **smartwatch** (with a screen; not a band without one, a ring, a chest strap, a child's watch, a strap or film for one),
a **hand-held game console** (a PC one, an Android or a Linux one; not a game, case, dock, drive or controller for one), a **notebook** (a clamshell with a fan; not a mini PC, a tablet with a
keyboard such as Surface Pro, a MacBook Air, nor a bag, stand, memory or battery for one),
a **desktop PC set** (คอมประกอบ / Computer Set whose title names one CPU; not a mini PC, a notebook, or a thing made for a PC). 0 credits, 0 Gemini requests beyond the clip's own voice,
drawn by headless Chrome in this container in about 5 minutes in the background. You write no 3D code: the eighteen scenes are fixed,
you give `insert.json`. Only when Fix orders a scene for a new kind of product: `references/insert3d-new-scene.md`.

| scene | what it shows | steps |
|---|---|---|
| `chip` | lid off, cores light up, the extra cache drops on (X3D only), cache total counts up | `core`, `stack` (X3D only), `cache` |
| `psu` | cover off, fan and power path, watts count up, 80 PLUS badge | `power`, `badge` (when `eff` is known) |
| `powerbank` | shell off, cells fill up, mAh counts up, ports light up | `power`, `ports` (when `ports` is given) |
| `ssd` | sticker peels off, memory fills up, capacity counts up, data runs to the gold contacts | `fill`, `read` (when `pcie` or `read_mbs` is known) |
| `monitor` | panel comes apart: back light, liquid crystal (IPS / VA), RGB filter; closes, picture runs, Hz counts up | `layers`, `refresh` |
| `charger` | shell off, power runs chip → transformer → front, watts count up, ports light up | `power`, `ports` (when `usb_c` / `usb_a` are given) |
| `gpu` | cooler with the fans lifts off, graphics chip and memory light up, GB count up; the cooler closes, air runs through the fans | `memory`, `cool` |
| `hdd` | case and steel lid lift off, the platter spins up and its tracks fill while the capacity counts up, the head jumps between tracks, data runs out through the USB socket. A bare drive (`internal`): no case, a label on the steel lid, a SATA plug | `store`, `seek` |
| `flash` | the lid lifts off, the memory fills up while the capacity counts up, data runs through the controller and out of the plug (MB/s when printed); drawn as a 2.5" drive, a USB stick, a microSD or an SD card | `fill`, `read` |
| `tool` | the near half of the body lifts off, power runs up the grip and the motor turns, volts count up; the gear stage slides apart, the tip turns, N.m count up | `motor`, `drive` (must be there when `nm` is known) |
| `fan` | the fan turns its back, the motor cover slides off, the motor lights up and turns the blades; it turns round again, air runs out through the grille, inches count up | `spin`, `blow` |
| `handfan` | the shell opens (`jet`: the near half of the barrel, `round`: the front grille), the motor lights up and turns the blades; then the air runs through while m/s, speed steps or inches count up (none printed = «ด้านหน้า») | `whirl`, `gust` |
| `mainboard` | the socket cover lifts off, glass memory sticks drop into the slots one by one, then light runs from the CPU socket to memory, SSD and graphics card slot | `seat`, `link` |
| `pcset` | the side glass slides off, the parts float out; CPU with its cooler, memory and the graphics card (only when the title names one) slot in and light up; the machine starts, air runs front to back | `parts`, `boot` |
| `turbine` | the near half of the shell lifts off, the motor lights up and turns the impeller; then the air runs its way through this body while Pa, W or V counts up: past the heating wire (dryer), out of the mouth (blower), dust stays in the cup (vacuum), dirty water falls into its own tank (carpet washer) | `rotor`, `flow` |
| `watch` | the watch turns round, the back cover lifts off, the light sensor blinks; it moves aside and the battery fills, days count up when printed, GPS waves when the title says GPS | `sense`, `cell` |
| `handheld` | the front with its screen and sticks lifts off, chip, memory and storage light up (GB count up when printed); the battery feeds everything (mAh when printed), the fan blows warm air out when it has one | `logic`, `supply` |
| `notebook` | the keyboard deck lifts off, chip, memory and storage light up (GB count up when printed); the heat pipe glows, the fan blows the warm air out | `logic`, `vent` |

## A product without a scene: is it worth one?
`scripts/scenefit.py` knows the kinds that could have a scene (what works inside, which number counts up, the nearest scene) and why the rest do not.
- `scenefit.py job JOB` = the verdict for one product; `scenefit.py survey` = all clips so far, kinds ranked, `text` for Fix as it is. He asks
  «งานไหนเหมาะทำ 3D» / «ควรเตรียมฉากอะไร» = `survey`, no own list.
- **Every clip ends with the verdict:** the 🏁 ปิดงาน message carries it (`clipjob.close_text` → `scenefit.close_advice`, sent by the script, tap or timer):
  worth a scene (3 products or more) / fits, too rare yet / not for 3D and why / not known. Say nothing of your own about it, and nothing on the board.
- He answers «ทำฉาก 3D <ชนิด>» = his order for that scene: `insert3d-new-scene.md`, with the steps, number and nearest scene of that row in `survey`.
- `unknown` = no rule knows the title: say so, never "not suitable". The review adds the row.

## Order of work
1. **Board.** `clipjob.py board JOB --check` returns `insert3d` when the product fits, and refuses a board without its line. Paste
   `board_line` as it is under ✂️ ตัดต่อ and write the voice lines about the inside. Fix can say no («ไม่เอา 3D»): then drop the line; the script reads his words.
   `ready: false` = a needed number (`missing`) is not in the title, or the title has two sizes. **Read the listing photos first**: found =
   `insert3d.py offer JOB --fact mah=20000` gives the 🧊 line. Not there = paste `ask_line` (🧊❓ …) under ✂️ ตัดต่อ and go on: Fix
   always hears that a 3D insert is possible, the job never waits for it. No answer = no insert, nothing to say. He sends the number =
   `INSERT_FACTS_OK=1 insert3d.py offer JOB --fact …` (his bare «20000» is in no source `make` reads, so `make` needs it too), the 🧊 line
   in place of the question, the two voice phrases, and the board goes to him once more before any gen.
2. **Voice budget: two phrases over the insert, about 40-45 Thai characters together** (5-6 s with the pauses), one fact each, written on the board's 🧊 line
   BEFORE it goes to Fix (a phrase written after his tap is one he never saw):
   `ข้างในหกคอร์ สิบสองเธรด` / `ซ้อนแคชเพิ่ม รวมเก้าสิบหกเม็ก`; monitor `แสงวิ่งผ่านผลึกเหลวแบบไอพีเอส` / `ภาพลื่น ร้อยห้าสิบห้าเฮิรตซ์`;
   charger `ข้างในใช้ชิปแกน จ่ายไฟร้อยวัตต์` / `ยูเอสบีซีสี่ช่อง เอสองช่อง`;
   graphics card `แรมการ์ดจอสิบหกกิ๊ก` / `สามพัดลมช่วยระบายความร้อน`;
   external hard drive `จานหมุนเก็บข้อมูลจนเต็มสองเทราไบต์` / `หัวอ่านวิ่งหาข้อมูลส่งผ่านยูเอสบี` (bare drive: `ส่งผ่านซาต้า`);
   SSD / USB stick / memory card `ชิปเก็บข้อมูลเต็มสองเทราไบต์` / `ส่งข้อมูลผ่านซาต้า` (stick `ออกทางหัวยูเอสบี`, card `ออกทางหน้าสัมผัสทอง`; never how fast it feels);
   electric tool `ไฟวิ่งเข้ามอเตอร์ไร้แปรงถ่าน` / `ส่งแรงผ่านเฟือง ร้านระบุสี่พันห้าร้อยแปดสิบนิวตันเมตร`;
   fan `เปิดดูข้างใน มอเตอร์หมุนใบพัด` / `ดันลมพุ่งผ่านตะแกรงออกมา`;
   portable fan `เปิดดูข้างใน มอเตอร์หมุนใบพัด` / `ร้านระบุลมแรงสิบเอ็ดเมตรต่อวิ` (no m/s printed: `ดันลมพุ่งออกด้านหน้า`);
   mainboard `เสียบแรมดีดีอาร์ห้าได้สี่ช่อง` / `เชื่อมซีพียู การ์ดจอ ครบบนบอร์ดเดียว`;
   PC set `ไอไฟว์ คู่อาร์ทีเอ็กซ์` / `เปิดเครื่อง ลมผ่านทั้งเคส`, NO VGA `ข้างในใช้ไรเซนไฟว์` (never a word about a graphics card);
   dryer `มอเตอร์ในด้ามหมุนใบพัด` (`intake` rear: `มอเตอร์ข้างในหมุนใบพัด`) / `ลมผ่านขดลวดร้อนพุ่งออกมา`; vacuum `มอเตอร์หมุนใบพัดดูดลม` / `ฝุ่นตกในกล่อง ลมออกด้านหลัง`; carpet washer `มอเตอร์หมุนสร้างแรงดูด` / `น้ำสกปรกแยกลงถังน้ำเสีย`;
   smartwatch `ใต้ตัวเรือนมีเซนเซอร์แสง` / `แบตเตอรี่จ่ายไฟทั้งเรือน` (days printed: `ร้านระบุใช้ได้สิบวัน`);
   game console `ข้างในมีชิป แรม ที่เก็บข้อมูล` / `แบตเตอรี่จ่ายไฟทั้งเครื่อง`; notebook `ชิปกับแรมทำงานด้วยกัน` / `พัดลมเป่าลมร้อนออก` (memory printed: `แรมสิบหกกิ๊ก`). A phrase comes before them (the clip opens on the product) and one after
   (it closes on the product or her face). Three phrases run past 7 s and are refused.
   **The two phrases must be short:** each runs about 1.5-2.5 s (≤ ~22 Thai characters). A phrase that runs 3 s+ pushes the insert past 7 s and `make` refuses it, and shortening after a Gemini take costs another take; write them short on the board. `steps` are 0-based phrase indices of the whole VO, so with a hook first, the layers step is index 1, refresh index 2.
   ✋ / 📦: the insert opens 1 s before its first step and the shot before it is cut there, so the voice before it must last about as long as
   that shot. A 6 s shot 1 needs TWO phrases (hook + a bridge such as `ถึงเวลาเปลี่ยนการ์ดจอแล้ว`), else its last beat (the push-in, the finger)
   is cut away. Write both on the board: a phrase added after his approval is a line he never saw. Say the real total there too
   (footage + insert), so an ordered length is not a surprise at delivery.
3. **`insert.json`** (`insert3d.py offer JOB --write` starts it):
   `{"after_shot": 1, "steps": {"core": 2, "stack": 3, "cache": [3, 1.1]}}`. A step = the 0-based phrase it starts with, or
   `[phrase, seconds into it]` when two steps share a phrase: put `cache` where the total is said. 🧑: `"scene": 1` for `after_shot`.
   `facts` only for what the title does not say: psu `watts, eff, modular ("full"|"semi"), fan_mm, colour`; powerbank
   `mah, ports ([["USB-C", 20], ["USB-A", 0]]), wireless_w, colour`; ssd `gb (1 TB = 1000), pcie ("4.0"), read_mbs`; monitor `hz, inch,
   panel ("IPS"|"VA")`; charger `out_w, gan (true), usb_c, usb_a (how many of each), desk (true = a desktop block), colour`; chip `model`;
   gpu `model ("RTX 5070 Ti"), vram_gb, mem ("GDDR7"), fans, colour`; hdd `gb (1 TB = 1000), usb ("3.0" | "3.2" as the listing prints it), colour`, a bare drive `gb, internal (true), sata`: `offer` fills both in;
   flash `gb, body, plugs, ssd, sata, usb, read_mbs, colour` (below);
   tool `nm, volt (one of the two is enough), brushless (true only when the listing says ไร้แปรงถ่าน), body, tip, colour`; fan `inch, blades, colour`; handfan `form, ms, levels, inch, colour`; mainboard `ddr (4 | 5), slots, colour`;
   pcset `cpu ("Core i5-14400F"), gpu ("RTX 5060 Ti"), vram_gb, colour`: all but `colour` come from the title, `colour` = the case on `ref1.jpg` (`white` or left out). «NO VGA» = no card is drawn. The size of
   the memory and the drive is shown nowhere. The case is a neutral tower, not the listing's: never say «เคสรุ่นนี้» over it.
   turbine `body, intake, pa (17kPa = 17000), watts, volt, cordless, colour`: one number is enough (a dryer: watts; volts count only with `cordless` true, 12V alone is a car's socket). No word about how well it filters. **`body` is needed by `make`: look at `ref1.jpg`**, also when `offer` filled it in from
   the title: `"dryer"` | `"blower"` | `"vacuum"` (hand-held) | `"stick"` (long tube) | `"carpet"` (box, two tanks, hose). A dryer needs **`intake`** too: `"grip"` = air holes round the foot of the
   handle (the motor is drawn in the handle), `"rear"` = the back of the barrel. The product looks like none of them, or no photo shows the holes = no insert, tell Fix. Watts are the whole
   machine's: never «มอเตอร์ 1600W». Nothing about ions, noise or motor speed over it; numbers are «ร้านระบุ».
   watch `shape, days, atm, gps, colour, frame`: no number is needed. **`shape` (`"round"` | `"square"`) is needed by `make`, off `ref1.jpg`**; `colour` = the strap (also `brown`), `frame` = the metal of the case
   (`gold` | `silver` | `black` | `gray`). **No health value and no accuracy, on screen or in the voice over it** (heart rate, blood pressure, oxygen, ECG), whatever the title sells: only the light blinks.
   handheld `form, fan, ram_gb, rom_gb (1 TB = 1000), inch, hz, mah, colour`; notebook `ram_gb, rom_gb, inch, hz, colour`: no number is needed, `offer` reads the printed ones («8/128GB» = memory /
   storage; «RTX 4050 16GB» says neither, two sizes = none). A listing photo prints one: `offer JOB --fact ram_gb=16`. **`form` is needed by `make`, off `ref1.jpg`**: `"wide"` (the screen between two
   grips) | `"tall"` (the screen above the buttons) | `"duo"` (it folds, a screen on each half); it looks like none of them = no insert, tell Fix. `fan` = true only when air slots show on a photo (the
   PC ones: filled in from the title). `colour` = the body on the picture (also `silver`, `beige`). The inside is neutral: never name the chip, its clock, frames per second, battery hours or how many
   fans, on screen or in the voice over it.
   handfan: no number is needed. **`form` is needed by `make`, off `ref1.jpg`**: `"jet"` (a barrel, the air comes out of its end) | `"round"` (a flat round grille on a handle); it looks like neither = no insert, tell Fix.
   `ms` = the wind speed the listing prints. Never name the battery, the number of blades, rpm or how cold it feels: the grip stays closed.
   flash: **`body` is needed by `make`, off `ref1.jpg`**: `"box"` (a flat 2.5" drive) | `"stick"` | `"microsd"` | `"sd"`; most titles give it away, «SSD … USB 3.2» does not (hiksemi-s560 is a stick). A stick needs
   **`plugs`** too: `"a"` (the wide one) | `"c"` | `"ac"` (one at each end). It looks like none of them = no insert, tell Fix. `read_mbs` = the MB/s the listing prints, shown as «ตามสเปกร้าน»; never name the chip, a speed class or a lifetime.
   **`slots` (2 or 4) is needed by `make`: count the memory slots on `ref1.jpg`**; `colour` = its heatsinks (`white` or left out). No memory is sold with the board: never say so.
   **`blades` (3-7) is needed by `make`: the title's «3 ใบพัด», else count them on `ref1.jpg`**; `colour` = the body on that picture. The foot is not drawn.
   **`body` and `tip` are needed by `make`: look at `ref1.jpg`.** `body` = `"pistol"` (grip at an angle) | `"straight"` (a stick) | `"ratchet"` (a stick with a
   round head across it, always `"socket"`); `tip` = `"chuck"` (three jaws) | `"bit"` (hex holder) | `"socket"` (square drive); `colour` = the body on that picture
   (`blue`, `red`, `yellow`, `green`, `orange`, `black`, `gray`, `white` …). No battery is drawn: many listings sell the bare tool. The torque is shown as
   «แรงบิดตามสเปกร้าน»; say it the same way (`ร้านระบุ…`), never as a measured force.
   **`fans` (1-3) is needed by `make`: count the big fans on `ref1.jpg`**, the card is
   drawn with that many and says so; two sizes in the title (8GB / 16GB) = the 🧊❓ question,
   unless the job's product name or the board already says which one (gan-ai-charger-67w 12-26: `offer` takes that number itself).
   `usb_c` / `usb_a` only when the title or a photo prints them ("4 USB-C", "2C1A", sockets marked C1 … C4), never counted by eye; without
   them no sockets are drawn and there is no `ports` step.
   The insert opens as a **ring from the middle of the product** (`make` finds it, the clip keeps its length). `"ring_at": [x, y]` (720x1280
   frame) starts it at the finger or the port instead, `false` = a plain cut, only when Fix asks.
4. **Render, timed to the real voice.**
   - ✋ / 📦: `gen_vo_natural.py vo_plan.json --take-out vo_take.wav --out-ass subs.ass`, `"from_take": "vo_take.wav"` in plan.json, then
     `insert3d.py make plan.json insert.json`. It returns `rendering` with `left_s`: run the same command again until `done`.
   - 🧑: `post_presenter.py plan.json` once (its report has the time of every phrase), then `make`. The phrases are what SHE says in the Flow clip, so the insert lies over the approved line as it is:
     no new voice for it. Muting or re-voicing the scene leaves `make` without times (comset 12-28).
   - **`insert.json` starts from `offer JOB --write`**: it holds the scene (`scene_name`) and its step names; you fill in phrase numbers, never words. `make` names other steps than `offer` did = stop and tell Fix,
     no new voice take. A step refused for its time: move it once by the seconds the refusal prints; the last step needs 0.9 s before the end of its phrase, two steps 0.7 s between them.
5. **Look at `insert3d/sheet.jpg` and `insert3d/ring.jpg` once** (the ring starts on the product: if not, `ring_at` and `make` again, seconds),
   then build **`plan_3d.json`**: `product_build.py` (✋ / 📦) or `post_presenter.py` (🧑).
   `make` copies the `pills` of plan.json as they are; a plan.json without any gives a clip without any (wd-passport-2tb 12-25, one
   more build). ✋ / 📦: put the board's pill lines into plan_3d.json now (final-timeline seconds, outside the window), before the build. Then
   `autogfx.py` and `graphics_layer.py` as always. Pills, headlines and stickers stay out of the window (`report.json` `insert3d`); the
   scripts refuse one inside it.
   **A read that names on-screen text no scene draws is a hallucination, not a defect:** the only strings a frame carries are the
   scene's own `k.title(...)` / `k.label(...)` calls plus the fixed `ภาพจำลองภายใน`, so settle a claimed label with
   `grep -n '<string>' assets/insert3d/<scene>.js assets/insert3d/index.html` (0 vision) before hunting for it in the render — the
   read budget is small and a second full-frame read to disprove the first one spends it.

✋ / 📦: the insert is an extra shot, the clip gets about 6 s longer; one-shot clips are split and go on after it. 🧑: the picture lies
over her own voice, the clip keeps its length.

## Rules
- **Every number on screen is in the title, Fix's order or a listing photo.** `make` reads them itself and names what it cannot find:
  take it out of `facts`. A CPU comes from the table; a model that is not there gets no insert (add it with a source, never from
  memory; 9800X3D is left out on purpose, its cache lies under the cores). A fan, torch, pouch or PC case that only names a power bank /
  supply gets none.
- The label `ภาพจำลองภายใน` is always on. No brand logo, no FPS or speed claim (one exception: an
  SSD's `read_mbs`, the exact number a listing photo prints, never one from the web), no "real cutaway" in caption or voice.
- **Another voice take, another cut of the shots or other `gap_after` values = `make` again**, `product_build.py` refuses the old one.
- **The insert window is 3.5–7.0 s, and the VO takes its phrase texts from `insert.json`.** Once a 🧊 line is on the approved
  board, the clip ships with the insert or a `--notes` line saying why not. Changing a phrase's wording means a new take
  (`gen_vo_natural.py` without `--from-take`), then `make` again. Each step's index counts from the first phrase of the whole VO
  (hook = 0), so after an added phrase, recount every `steps` value.
- **`make` refuses with `shot 1 would keep 0.0 s before the insert`:** an `open` step in `insert.json` sits on the hook. Take `open` out, the insert opens 1 s before its first step by itself (x870e-dark-hero 12-29 lost its insert to `"open": 0`; its voice was right). Without `open`: the first step stands on too early a phrase, give it a later one.
- **✋ / 📦: `plan_3d.json` from a `from_take` plan stops `product_build.py` with `KeyError: 'vo_mp3'`.** Copy `vo.mp3`, `subs.ass`, `subs.timeline.json` to names of their own and give plan.json `vo_mp3` + `vo_ass`.
- **A phrase spoken over the insert can be refused as «before its shot»** (`product_build.py` does not count the insert as a picture). First give the insert the phrase that names what it draws; `LEAD_OK=1` only when the insert itself shows
  that thing, and say so in `--notes`.
- **Only Fix drops an insert he approved** (the 🧊 line, or a yes to 🧊❓). His last word on it is read off his messages and taps; `INSERT_OK=1` opens nothing since 12-30 (x870e-dark-hero 12-29: dropped six minutes after he tapped «+ แทรก 3D», he found out from the clip). `make` refuses = move `open` / the steps; it will not work = ONE `clarify` before `deliver`: why, «ตัดท่อน 3D ออก ส่งเลย» / «รอท่อน 3D».
- 🧑 with a short line: the window can come out under 3.5 s. `"open": [0, <s>]` late in the hook opens it earlier, and a negative offset (`[3, -0.18]`) gives the last step its 0.9 s.
- **Fix asks why a clip has no 3D: check the scene list and that job's `--notes` before building anything.** The scene may exist and the insert have been dropped; then `clipjob.py reopen`, `make`, build, `deliver`.
- A refusal about a step or the length: move the step (`[phrase, seconds]`), or shorten `gap_after`; both are 0 requests
  (`gen_vo_natural.py --from-take`). A new voice take is the last resort (10 a day).
- **A pill or headline must end before the insert window opens** (`make` prints the window, e.g. 2.39-7.52 s): give the pill a time ending before its start, or it is refused at `product_build`. Set the pill in plan.json BEFORE `make`, and set `plan_3d.json`'s pill again after `make` copies it.
- `failed` twice, or no Chrome: the same `clarify`. He takes it out = build plan.json without the insert and say so in `--notes`.
