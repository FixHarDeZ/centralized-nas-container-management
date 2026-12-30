# 👩‍👧 Mother + child cast (สินค้าเด็ก) — a 🧑 presenter clip with her child

Fix 2026-12-08: *"ถ้าอยากทำสินค้าที่จำเป็นต้องมีตัวละครเด็กด้วยเวลาทำสินค้าเด็ก เช่นรถเข็นเด็ก ต้องมีแม่กับเด็กในคลิป"*.
Before this, 12 kids' products (KENZZO wardrobe, MALI BABY swaddle, Nikos bath toy, Cal-D-Kiiz …) shipped with the
presenter alone. **Unproven on a real order: Flow has never been asked to draw a child here** (see First order).

## When
- Mode is 🧑 (Q1 unchanged) and the product is used WITH or BY a child: stroller, car seat, carrier, high chair,
  walker, toys, kids' clothes / shoes / bags, kids' furniture, feeding bottles and tableware. An order that says
  แม่ลูก / แม่กับเด็ก / มีเด็กในคลิป / สินค้าเด็ก forces it. Name the cast on the board; Fix's ไม่เอาเด็ก = solo.
- **Never a child in frame** for bath / skin / body care, diapers, swaddles, swimwear, underwear, potty, medicine,
  vitamins and supplements — `clipjob.py new` refuses them (`NO_CHILD_RE`); the clip is a solo presenter. Only Fix
  asking for the child anyway opens it (`CLIPJOB_CAST_OK=1`), and the child stays fully clothed.
- Hooks + hashtags: category **`kids`** (`templates/hooks.md`, `templates/hashtags.md`), with or without the cast.

## Cast
- **Mother** = `clipjob.py pick-character <job>` (the female pool, rotation as usual), her chip attached; the prompt calls
  her "the mother (the attached character chip)". **She speaks every line.**
- **Child** = no chip, no photo — a real child's picture is never a reference (house-rules). One look line, written
  for THIS product's age: a stroller → `a 1-year-old`, a car seat → its group's age, clothes → the size's age.
  **In English** (`new` refuses Thai: it sits outside the quoted VO, and Flow paints a Thai prompt line on screen),
  age as `N-year-old` / `N-month-old`, hair, one everyday outfit with colours, e.g.
  `a 2-year-old Thai toddler girl, short black bob with a tiny clip, pastel yellow t-shirt and denim shorts`.
- `clipjob.py new <job> --mode presenter --character <mother> --cast family --kid "<that line>" …` — `--kid` without
  an age is refused (Flow draws a generic "a child" as a different child every shot).

## Prompt (every shot) — `pack` / `reserve` refuse a shot without both lines
```
The mother is the attached character chip. The child: <the --kid line, word for word>.
The child does not speak; only the mother speaks the Thai voiceover.
```
- Flow refuses the shot: first look for Thai outside the quoted VO in `shot<K>.txt` (it was the cause once). The card names minors = stop: no other wording, no resubmit (`reserve` / `pack` refuse it while a child is in shot<K>.txt); Fix picks: the shots he has, that shot with the product alone, or cancel.
- Fix drops the child after the board = a new job `<job>-2` with a fresh board (same mother, same ref1), `cancel` the old one.
- No name for either of them outside the quoted voiceover (`name_check`; "ลูก" / "น้อง" inside the VO is spoken, fine).
- Hand ledger (`handsrule.py`) = the MOTHER's hands. Header: `HANDS AND LIMBS: the mother has exactly TWO arms and TWO
  hands, the child exactly two arms and two hands; nothing floats in mid-air.` The board's `มือ:` = hers too; say what
  the child does in the action itself.
- Wholesome and safe use, written into the action: fully clothed everyday outfit; the child never alone — the
  mother within reach, a hand on the stroller handle; harness / strap buckled (stroller, car seat in a parked car,
  high chair); nothing small near the child's mouth; no crying, no sleeping-alone shot. A product used the wrong way
  on screen is a defect even when it looks nice.
- No safety, health or development claim in VO / pills / subs unless the product's own label says it (house-rules
  → Claims). "ลูกนั่งสบาย" yes; "ปลอดภัย 100%" no.

## Frame check (add to every shot's questions)
- Same child across shots and seams (age, hair, outfit)? A different child = `--frame flag:` → regen; the mother's
  face is still `--identity` (`presenter` kind).
- Child anatomy normal (two arms, two hands, no merged limbs with the mother)? Harness buckled, hand on the handle?

## Post (🧑 pipeline, one extra key)
- Put `"cast": "family"` in the `post_presenter` plan: it measures every face (mother + child, `pillclear.pick_faces`),
  slides pills off both heads, and moves a sub off every face like off the product (`subclear` `faces`; the low sub
  band is where a toddler's face often is — saker-stroller 2026-12-08 shipped 4 subs on the child; replayed on its
  measured faces all 4 move off: 3 up between the faces, 1 sideways). `NOTE: sub … moved off a face`; no spot misses every face = left in the band with a NOTE (Fix 2026-12-15: put it in, never ask)
  (shorten it, or Fix acks it). `graphics_layer --check` then checks headlines / stickers against every
  face. `deliver` refuses a family job whose report has no `cast`.

## First order (feasibility)
- Board ⚠️ line: `ครั้งแรกที่ให้ Flow วาดเด็ก — ถ้า Flow ไม่ยอม จะถามก่อนว่าเอาแม่คนเดียวหรือ 📦`.
- 🤖: a refusal / policy message / a render with no child = stop after ONE try, one line to Fix (credits spent), his
  call: solo mother (`new` again without `--cast`) or 📦. Never re-submit the same prompt.
- If the child drifts between chained shots on mom chip + prompt, the next lever to test is a Flow character whose
  portrait is the mother HOLDING the child (one chip, 0 credits to create) — only with Fix's OK.
- Record the outcome in the job `note` and the delivery `--notes` (Flow drew a child: yes/no, drift, refusal text).
