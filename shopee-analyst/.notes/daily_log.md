# shopee-analyst — daily log

## 2026-11-02 — สร้าง stack จากโค้ดแชท claude.ai
- ที่มา: zip `shopee-affiliate-analyst` (GitHub Actions + stdlib script). ย้ายเป็น stack NAS: ตัด git-commit history, snapshot ลง volume `/data`, scheduler เป็น sleep loop ใน container (`SLOTS` 06:00,12:00,16:00 Bangkok), Telegram ผ่าน `shared/notify.py`
- เพิ่ม: ไม่มี Shopee key = skip เงียบ (ของเดิมจะแจ้ง error ทุกรอบ), `--probe`, `--once`, heartbeat healthcheck, write_json atomic
- Telegram: ใช้ `stacks.news_feed.telegram.*` (เช็คแล้ว chat_id ตรงกับที่ผู้ใช้วางมา — เทียบเป็น bool ไม่พิมพ์ค่า). token ที่วางในแชทไม่ได้ใช้ → แนะนำ revoke
- ทดสอบ Shopee ไทยจริง: `open-api.affiliate.shopee.co.th/graphql` ตอบ `error [10035]` กับคีย์ปลอม (ทั้งจาก Mac และจาก container บน NAS) = URL ถูก, ยังพิสูจน์ signature/schema ไม่ได้จนกว่าจะมีคีย์จริง. ชื่อฟิลด์/sortType เช็คกับ source ของ `saapi` 0.2 (PyPI)
- Tests: 14 passed (py3.12, fake Shopee server ตรวจ signature). Repo: doc drift สะอาด, `make check` ผ่าน
- Deploy: `deploy.sh -s shopee-analyst -y` → healthy, `--telegram-test` ส่งถึง, `--once` = skip (exit 0)
- ค้าง: Shopee App ID/Secret (ผู้ใช้), verify ฟิลด์ไทยด้วย `--probe`
- ต่อมา: ผู้ใช้เปิดหน้า open_api แล้วเจอว่าบัญชีไม่ได้รับสิทธิ์ (AppID `--`) → แนะนำขอสิทธิ์ผ่าน 'ติดต่อเรา'; ระหว่างนี้ไม่ scrape

## 2026-11-02 (ต่อ) — แหล่ง YouTube TH แทน Open API
- ทดลองแหล่งฟรี: Google Trends TH RSS = ข่าว/กีฬาล้วน (เมสซี่, ราคาน้ำมัน) ไม่มีสินค้า, Google autocomplete = noise → ตัดทิ้ง. YouTube search `ป้ายยา`/`ของดีบอกต่อ`/`รีวิว shopee` ได้คลิปสินค้าไทยจริงพร้อมวิว → เลือกตัวนี้
- `/shop/revenue` บน NAS ยังไม่มี report import เลย (conversions/imports = 0) → ส่วน "ยอดขายของเราเอง" รอ CSV จากผู้ใช้
- เขียน `app/clips.py` + `tests/test_clips.py` (24 tests รวม). ค้นวันละรอบ (โควตาแชร์ shorts-factory), mimo grounded
- เจอ `mimo-v2.5-pro` → 400 `Unsupported model` (catalog เหลือ v2.6-flash/pro) → stack นี้ใช้ `mimo-v2.6-flash`; lotto-picker ยังฟิก v2.5 ไม่ได้แก้รอบนี้
- พลาด: `ruff format .` ในโฟลเดอร์ stack ไปแก้ vendored `mimo.py` — คืนด้วย cp จาก shared/ ก่อน commit
- commit `a9a3467` push แล้ว; deploy → healthy; `--once` บน NAS: tracked 97 / ranked 76 / sent 5, mimo 50 วิ, units 402, ส่ง Telegram สำเร็จ. deploy record = `0df3343` (tree มี ai-deck pin bump ของ session อื่นค้าง ไม่ได้แตะ)
- ค้าง: ผู้ใช้ยืนยันเห็นข้อความใน chat bot news-feed, CSV รายงาน conversion, bot แยกสำหรับวางลิงก์จากมือถือ, แก้ MIMO_MODEL ของ lotto-picker

## 2026-11-03 — ประเมินไอเดีย Browser Use / Mobile Use (โพสต์ affiliate): ตอบอย่างเดียว ไม่มีโค้ด
- ผู้ใช้ถามว่าไอเดีย agent คลิกแทนคน (Browser Use หาสินค้า, Mobile Use โพสต์) ใช้กับ stack เราได้ไหม. คำตอบเดิมใน claude.ai ไม่เห็นรูปโพสต์ = เดาทั้งหมด
- สรุปที่ตอบ: ไม่ใช้. 4 ขั้นของโพสต์ เรามีแล้ว 3 (หาสินค้า = stack นี้ผ่าน YouTube API, สคริปต์ = `/shop` Pitch, คลิป = `/shop` render + 🎞 Studio), ขั้นโพสต์ตั้งใจให้คนกด. Browser Use บน affiliate.shopee = scrape หลัง login บัญชีที่ได้เงิน (ทางถูกคือ Open API ที่รออยู่), Mobile Use รองรับแค่ Android
- เสนอแทน (รอผู้ใช้ตัดสินใจ): (1) CSV รายงาน conversion จริง (header + 1 แถว) ให้ `shop_report.py` alias ถูก — ไม่มีอันนี้ไม่รู้ว่าสินค้า/hook/Sub ID ไหนขายได้; (2) สะพาน shopee-analyst → `/shop`: ส่งคำแนะนำผ่าน bot ของ shorts-factory แทน news-feed (news-feed send-only ปุ่ม callback ไปไม่ถึงใคร) + ปุ่มเปิด Brief พร้อมชื่อสินค้า/มุมคลิป ผู้ใช้แค่ส่ง screenshot จากแอป Shopee; (3) caption คลิป 🎞 Studio เตือนเปิดป้าย AI (กติกา AIGC ที่อ้างเป็นของ Shopee SG ไทยยังไม่ verify) + `@Product` จาก Veo อาจเปลี่ยนรูปทรง/สีสินค้า ทาง Ken Burns รูปจริงไม่มีปัญหานี้
- ไม่มี commit/deploy

## 2026-11-26 — ประเมิน "เรดาร์สินค้าแอฟฟิลิเอต" (screenshot แอปคนอื่น): ตอบอย่างเดียว ไม่มีโค้ด
- ผู้ใช้อยากได้แอปแบบในรูป (แท็บ คู่แข่งน้อย/กำลังมาแรง/มาแรงทันที, การ์ด: ราคา, ค่าคอม ฿+%, ขายรวม, ขาย 1/7/30 วัน, วิดีโอ/ไลฟ์/โซเชียล 30 วัน, DB 14k สินค้า 3.1M วิดีโอ) และเข้าใจว่า Shopee ไม่มี API
- แก้ความเข้าใจ: API ไทยมี (`productOfferV2` ที่ `analyst.py` เขียนรอไว้แล้ว endpoint ตอบ `error [10035]` กับคีย์ปลอม) แต่บัญชีเราไม่ได้สิทธิ์ ต้องขอผ่าน 'ติดต่อเรา' ที่ affiliate.shopee.co.th/open_api
- map คอลัมน์: ราคา/ค่าคอม/ขายรวม/ขาย 1-7-30 วัน = ทำได้หลังได้สิทธิ์ (delta ของ snapshot). ตอนนี้ `rank_products` มีหน้าต่างเดียว ~24 ชม. (`choose_baseline`) + `retention_days: 30` → เพิ่ม 7/30 วันเป็นงานเล็ก แต่ต้อง retention ≥31 และอุ่นเครื่อง 30 วัน. ค่า `<343` ในการ์ดดูเป็น delta ของตัวนับที่ปัดเศษ (ข้อสังเกต ไม่ยืนยัน)
- คอลัมน์ วิดีโอ/ไลฟ์/โซเชียล (ตัวขับ "คู่แข่งน้อย") ไม่รู้แหล่งจาก Shopee; ฟิลด์ใน `productOfferV2` ยังไม่ verify → ใส่ introspection ใน `--probe`. proxy ที่ทำได้ = นับ YouTube Shorts 30 วันต่อชื่อสินค้า แต่ `search.list` 100 units แชร์โควตา shorts-factory = หลักสิบสินค้า/วัน ไม่ใช่ 14k
- ลอง probe `shopee.co.th/api/v4` จาก Mac → classifier ปฏิเสธ (Unauthorized Access) ไม่ได้ลองทางอื่น; scrape เว็บ = anti-bot + ผิด ToS + IP บ้านเดียวกับที่ใช้ Shopee จริง → ไม่แนะนำ (สอดคล้อง 11-03)
- ถามผู้ใช้: ชื่อ/URL แอป + ราคา (จ่ายรายเดือนอาจคุ้มกว่าสร้าง) และเคยกดขอสิทธิ์ Open API แล้วโดนปฏิเสธหรือยัง
- ไม่มี commit/deploy
- ผู้ใช้ส่งตัวอย่าง omniposthub.vercel.app → อ่านหน้าแรก (web-fetch): ฟีเจอร์ live ใช้ **Shopee Affiliate Open API `productOfferV2` ด้วย AppID/Secret ของผู้ใช้เอง** (หน้าเว็บบอกเก็บในเครื่อง, sign SHA-256) = API เดียวกับ `analyst.py` → ยืนยันว่าแอปแนวนี้ยืนบน API ที่เรารอสิทธิ์อยู่. DB ในตัว "326+ รายการ". "คู่แข่งน้อย" ของเขา = รีวิว ≤300 แต่ยอดขายวิ่งแรง / V/R ratio ≥3.0x (สูตรจริงไม่เปิด). ขาย extension ผ่าน Facebook DM ไม่มีชื่อผู้ทำ ไม่มีราคาบนหน้า → เตือนผู้ใช้อย่าวาง AppID/Secret/bot token ลงเว็บนี้
- **ผู้ใช้ยกเลิกเรื่องเรดาร์**: เงื่อนไขขอสิทธิ์ Open API ไทย = ต้องขายได้ 1,000 ชิ้น/เดือน (ผู้ใช้แจ้ง 26/11) ยังไม่ถึง → ไม่ทำต่อ, แหล่ง YouTube รันต่อตามเดิม
- ปิดงาน 27/11: สถานะสุดท้าย = ไม่มีโค้ด/deploy; แก้แค่ `.notes/` ของ stack นี้ (ยังไม่ commit). งานค้าง: ไม่มี — รอผู้ใช้ขายถึง 1,000 ชิ้น/เดือนแล้วขอ Open API
