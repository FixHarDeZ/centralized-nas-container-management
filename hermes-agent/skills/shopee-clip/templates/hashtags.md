# Hashtag pools by category: you write the product tags, the code does the rest

Fix (2026-12-20): every set close to 150 characters, always with
`#ShopeeTH #ShopeeVideo #HappyNewYear #ของดีบอกต่อ #ของมันต้องมี`.

- Pass `--hashtags` **6-8 product tags, strongest first** (≈85 characters): type in Thai and in English, brand, model,
  what it is for, who it is for; then 1-2 vibe tags from the pool. Only what is true of this product.
- `deliver` and `send_copy_buttons.py` add the five fixed tags and filler (`#รีวิวของดี #ป้ายยา` …) up to 150 and leave
  out the last tags that do not fit (`scripts/hashtags.py`). Do not count characters and do not type the fixed tags.
- Refused: under 135 characters even after filling (add product tags), a space inside a tag
  (`#คีย์บอร์ด ergonomic`), CJK/full-width characters, price-flavoured tags (#ราคาถูก #ลดราคา #โปร #คุ้มราคา).
- Vary the product tags per clip so posts do not look duplicated.

**Picking `game` vs `gadget` for gaming products:** content (cartridge / key / title) → `game`; hardware you hold or plug in (controller, handheld, dock, shelf, capture card) → `gadget` — every hardware clip in the log sits under `gadget`, and the category drives BOTH this pool and the hook LRU in `hooks.md`, so guessing wrong changes two things at once.

## `game` (ตลับเกม / คอนโซล)
product pool: draw 4 product nouns from the product's OWN title / platform / genre — the pool is a vocabulary, not a fixed list. LEGO Batman: `#LEGOBatman #แบทแมน #TTGames #WarnerBros #NintendoSwitch2 #Switch2 #เกมตลับ #เกมส์ตลับ`; a PS5 title: `#PS5 #UntilDawn2 #เกมPS5 #เกมสยองขวัญ #XboxSeries #เกมแอคชัน #เกมผจญภัย`
vibe pool: `#เกมเมอร์ #สายเกม`

## `gadget` (อิเล็กทรอนิกส์ / แก็ดเจ็ต)
product pool: `#แก็ดเจ็ต #ของมันต้องมีโต๊ะทำงาน #อุปกรณ์ไอที #รีวิวแก็ดเจ็ต #เทคโนโลยี` + brand/model tag
vibe pool: `#ดีไซน์มินิมอล`

## `home` (บ้าน / ครัว)
product pool: `#ของใช้ในบ้าน #เครื่องใช้ไฟฟ้า #ตัวช่วยแม่บ้าน` + brand tag
vibe pool: `#ดีไซน์มินิมอล #บ้านและสวน`

## `beauty` (ความงาม)
product pool: `#skincare #รีวิวความงาม` + brand tag
vibe pool: `#ดูแลตัวเอง #หน้าเด็ก`

## `fashion` (เสื้อผ้า)
product pool: `#แฟชั่น #เสื้อผ้า #แมตช์ลุค` + brand tag
vibe pool: `#ดีไซน์มินิมอล`

## `kids` (แม่และเด็ก / ของใช้เด็ก)
product pool: `#ของใช้เด็ก #แม่และเด็ก #ของใช้ลูก #รถเข็นเด็ก #ของเล่นเด็ก #เสื้อผ้าเด็ก` (pick the ones the product is) + brand tag
vibe pool: `#แม่มือใหม่ #คุณแม่`

## `food` (อาหาร / ของกิน)
product pool: `#ของกิน #รีวิวของกิน` + brand tag
vibe pool: `#ของกินเล่น`
