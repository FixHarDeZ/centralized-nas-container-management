**2026-11-30 (4) — ถอดงาน Google Flow ทั้งหมด (`7607739`, push + deploy, NAS รัน `7607739`, 3 containers: bot/dashboard/nginx).** ผู้ใช้เลือก "ถอดงาน Flow ทั้งหมด" (ทำคลิป Flow ใน hermes-agent เท่านั้น). ลบ: 🎨 footage/parked (ADR 0005), 📋 storyboard + `/storyboard` (0006), 🎞 Studio pack + 🗣 (0016/0017), คลังตัวละคร `/settings`, `app/studio.py`/`storyboard.py`/`characters.py`, `script.flow_prompt`/`condense`, render hooks (supplied/narration/hold/low/voice), หน้า `/storyboard/<id>`. ปุ่มรีวิวเหลือ 🎬 render / 🗑 ทิ้ง. ไฟล์/รูปที่ส่งมา = ตอบว่าไม่รับแล้ว. startup `state.drop_removed_leftovers()` ล้าง `shop`/`parked`/`clip_wait`/`storyboard_wait`. vault `stacks.shorts_factory.shop` ลบทั้ง key, env `DASHBOARD_PUBLIC_URL` ออก. ข้อมูล NAS ลบแล้ว: `/output/footage` (161M), `/data/studio`, `/output/studio-inbox`, `/config/characters.json`, `/data/character_tags.json`. sf-test 304 passed, root 82. ไม่มีงานค้าง. ดูต่อ: `/learn` + หัวข้อ /trends เอียงกีฬาเกินไหม, median day-7 ใน ~2 สัปดาห์ (ก่อน ~1,000).
**2026-11-30 (3) — shop เหลือศูนย์ + ถอดช่องอัปเว็บ Studio pack (`29068e3`, push + deploy, NAS รัน `29068e3`, 3 containers: bot/dashboard/nginx).** ผู้ใช้: "เลิกใช้หมดแล้ว". ลบ inbox service + ฟอร์มอัป + `static/studio.js`; export Studio กลับทาง Telegram reply ≤20MB อย่างเดียว (พักใน `/output/studio-inbox` ระหว่างหั่น — `studio.claim/unclaim_inbox` ยังใช้). ลบแล้วถาวร: `/volume1/shorts/shop` + `shop-studio`, volume `shorts-factory_shorts_factory_shop`, `~/backups/shorts-factory-shop`, n8n workflow `4uYGddwteUuqsb6j` + credential `WiB5mnu7xgCtFCR0`, vault `shop.automation_token` (`shop.public_url` ยังใช้เป็น `DASHBOARD_PUBLIC_URL`). sf-test 476 passed. เสนอได้: ถอด 🎞 Studio pack ทั้งระบบถ้าไม่ใช้ Telegram reply ด้วย.
**2026-11-30 ปิดงาน — main = origin/main, NAS รัน `1e39d4e`.** (ของค้างด้านล่างจัดการแล้วใน (3)) ดูต่อ: `/learn` + หัวข้อ /trends รอบถัดไปเอียงกีฬาเกินไหม, median day-7 คลิปใหม่หลัง ~2 สัปดาห์ เทียบ ~1,000.
**2026-11-30 (2) — self-learning จากคลิปแมส ลงแล้ว (`1e39d4e`, ADR 0019, push + deploy, NAS รัน `1e39d4e`).** `app/learning.py` อ่าน day-7 ใน Manifest: แมส = วิว ≥2× ค่ากลาง + ดูจบ ≥80% ค่ากลาง, ≤8 ≤3/หมวด, หมวดดี/แย่ → picker `/trends` (`learned=`) + writer (`winners=` title ไม่ส่ง hook). `/learn` ดูได้. แทน `winning_examples()`. th: กีฬา ×1.7 ดี, เทค ×0.2/การเงิน ×0.4 แย่. ดูต่อ: หัวข้อรอบถัดไปเอียงหมวดดีไหม, median day-7 หลัง 2 สัปดาห์ (ก่อน ~1,000).
**2026-11-30 — ถอด `/shop` ทั้งหมดแล้ว (Product Clips, 🎞 Studio สินค้า, เว็บ Creator Studio, affiliate, n8n Shop_Flow_Studio).** คลิป Shopee ไปทำที่ hermes-agent. เหลือ `shorts-factory-inbox` (`app/inbox_api.py`, `POST /inbox/<token>`) รับ export Studio pack ปกติ >20MB; env `DASHBOARD_PUBLIC_URL` แทน `SHOP_PUBLIC_URL`; startup `drop_shop_leftovers()`. ข้อมูลเก่าบน NAS ยังไม่ลบ (`/volume1/shorts/shop`, `shop-studio`, volume `shorts_factory_shop`). sf-test 473 passed. คำถาม self-learning: loop มีแค่ title top 3 (ตาม % ดูจบ) เข้าตอนเขียนสคริปต์, picker ไม่เห็นผลงาน — เสนอขยาย รอผู้ใช้. **push `5b76a8a` + deploy แล้ว** (4 containers Up: bot/dashboard/inbox/nginx, `/inbox/session` 200, `/shop` 404). ไฟล์ลบหลุดไปใน `e2bc4a9` (commit maid-tracker ของ session อื่น). n8n `Shop Flow Studio` live deactivate แล้ว (ไม่ลบ). รอผู้ใช้: ลบข้อมูล shop บน NAS/workflow n8n/vault token, ยังใช้ 🎞 pack ปกติไหม, ขยาย learning loop ไหม.
**2026-11-23 ปิดงาน — main = origin/main, NAS รัน `b58eca5`.** ไม่มีงานโค้ดค้าง. ดูต่อ: รอบ /trends จริงเหลือกี่หัวข้อหลังกรองข่าว 7 วัน, Tavily ใช้ต่อเดือน (1000), คุณภาพสคริปต์ทรงข่าว. ทดสอบ: Docker local ไม่รัน → tar app/tests ไป NAS `/tmp/sf-test` แล้ว `docker run --network none` image `shorts-factory-shorts-factory:latest`; root tests ใช้ `uv run --no-project --with pytest --with pyyaml --with jsonschema`.
**2026-11-23 (2) — trends = มุม "มีอะไรใหม่" จากข่าว 7 วัน (`b58eca5`, deploy + push แล้ว, NAS รัน `b58eca5`).** picker ขอ 7 + `search` term → `main.with_news()` ค้น Tavily `topic=news days=7` (แถวมีวันที่+มีคำค้น) โชว์ ≤5 ที่เจอ + 📰, ข่าวติดใน `suggested[].news` เป็น Fact sheet; ไม่มีข่าว = ปฏิเสธ `no_recent_news` (`!` ข้าม), auto-pick ลองหัวข้อถัดไป; `generate(fresh=)` hook = เรื่องที่เพิ่งเกิด. หัวข้อพิมพ์เองไม่โดน. Tavily 1000/เดือน ≈ 630 ใช้. ดูต่อ: รอบจริงเหลือกี่หัวข้อ.
**2026-11-23 — บอทค้าง `writing` 27 ชม. แก้ + deploy + push แล้ว (`44a61f6`+`9982ecc`), NAS รัน `9982ecc`.** ต้นเหตุ: ส่งสคริปต์เข้า Telegram ConnectTimeout หลังเขียนเสร็จ → mode ค้าง. แก้: `reap_orphan()` ใน poll loop (busy mode + ไม่มี task รัน = ปลดเป็น idle + บอกในแชท), `Bot.api` retry connect error, `manifest.covered()` ป้อนคลิปที่ทำแล้ว 90 วัน (cap 150) ให้ `suggest_topics` ข้ามเรื่องเดียวกันแม้มุมต่าง (Skibidi 3 รอบ, GTA 6 4 รอบ; dry-run จริงผ่าน). **รอผู้ใช้**: แก้กฎ "ข้อเท็จจริงที่อยู่ตัวแล้ว" ใน `TRENDS_PROMPT_TH` ไหม (91% ของคลิป trends เป็น evergreen explainer = คนดูว่าข้อมูลเก่า). เทสต์รันบน NAS ได้ (daily_log 23/11).
**2026-11-03 — ไอเดีย Browser Use/Mobile Use: ตอบอย่างเดียว ไม่มีโค้ด.** เสนอ (รอผู้ใช้): shopee-analyst ส่งคำแนะนำผ่าน bot นี้ + ปุ่มเปิด Brief `/shop` prefill; caption 🎞 Studio สินค้าเตือนเปิดป้าย AI. รายละเอียด `shopee-analyst/.notes/daily_log.md` 03/11.
**2026-10-30 ปิดงาน — main = origin/main, NAS รัน `96e7c4f`.** ไม่มีงานโค้ดค้าง. ข้อสังเกต: mp4 เก่า 52 ไฟล์ (ไม่อยู่ใน history) prune ไม่แตะ, backup `/data/*.bak-20261030` ลบได้, ช่อง en token ตาย (เดิม).
**2026-10-30 (2) — mp4 ของคลิปที่อัปแล้วเกิน 7 วันลบเองแล้ว (`app/prune.py`, `CLIP_KEEP_DAYS`), deploy + push.** วันละครั้งใน poll loop, เฉพาะโฟลเดอร์ locale, title ต้องอยู่ใน history, ปุ่มอัปค้าง = เก็บ, `.txt`/`.srt` ไม่ลบ. รอบแรกลบ 261 ไฟล์ 4.6→1.6 GB. คลิปอังกฤษไม่โดน (ไม่อยู่ใน history).
**2026-10-30 — render ซ้ำ 4 รอบจาก 🎬 ที่ค้างคิวตอน Telegram ล่ม: แก้ + deploy + push แล้ว (`b7c2df4`).** `on_callback` จอง `mode=rendering` ก่อน spawn, workdir มี suffix สุ่ม. ซ่อม manifest `20261030-081303-552` (published `6EtAvFfTuCE`) + history topic + ลบ uploads entry แล้ว (backup `*.bak-20261030`). mp4 ซ้ำ `0832`/`0834` ลบแล้ว. rotation ทำแล้ว (ดูบรรทัด 30/10 (2)). รายละเอียด daily_log 30/10.
**2026-10-21 (2) — ปุ่มอัป YouTube ไม่หายแล้วเมื่อคลิปเกิน 50 MB (`7e4f6dc`, deploy + push แล้ว).** `sendVideo` 413 (คลิป 62 วิ = 57 MB) → ข้อความแจ้งพก `reply_markup` แทน. คลิป 08:11 ส่งปุ่มให้แล้ว (msg 4016). ⚠️ snapshot ช่อง en `invalid_grant` "Account has been deleted". ปิดงาน 21/10: main = origin/main, NAS รัน `7e4f6dc`. ค้าง: ช่อง en (token ตาย), preview คลิป >50 MB ในแชท (ยังไม่ทำ).
**2026-10-21 — ส่อง MoneyPrinterTurbo ให้ Shopee affiliate: ตอบอย่างเดียว ไม่มีโค้ด.** สรุป: ไม่ deploy (generic topic→stock footage, ไม่มี image-to-video/สินค้า, Upload-Post ไม่ถึง Shopee). ไอเดียที่เสนอ: hook variant ต่อสินค้า + Sub ID ต่อ variant ให้ CSV revenue ตัดสิน. รอผู้ใช้ตัดสินใจ. รายละเอียด daily_log 21/10.
**2026-10-20 ปิดงานรอบ 2 — main = origin/main (push แล้ว), NAS รัน `a7d11f5`.** ไม่มีงานโค้ดค้าง. Shopee Video รับ 3–60 วิ (Seller Centre ทางการ). รอผู้ใช้: ลองคลิปสินค้า 🎞 Studio ด้วย export จริง (2 Asset Profile/ราคา/ฉลาก), ลอง script.md ทรงใหม่, ตัดสินใจเตือนคลิป >60 วิ.
**2026-10-20 (5) — 🎞 Studio คลิปสินค้า phase 2 เว็บ Creator Studio deploy แล้ว (`9334deb`..`a7d11f5`, ยังไม่ push) + คู่มือ HTML 3 ไฟล์อัปเดต.** job `mode: studio` + `character`, studio plan 3-7 ฉาก บทล็อก, export ไฟล์เดียว (asset `export`, probe ≤180 วิ ต้องมีเสียง) → worker `cut_export` → asset `scene`+`voice`, render `shop_studio.build_shots`. shop API mount `/config:ro`. dry-run worker จริงผ่าน (หลังแก้ @Product/overview defaults). เทสต์ `tests/test_shop_studio_web.py`. คู่มือ: `docs/studio-pack-guide.html`, `docs/shop-guide.html#studio`, `docs/shop-flow-studio-guide.html#studio-mode`. ค้าง: ลองจริงด้วย export จริง, push.
**2026-10-20 (4) — 🎞 Studio คลิปสินค้า phase 1 (Telegram /shop) deploy แล้ว 15:19 (`fdd5379`..HEAD, ยังไม่ push).** ADR 0018 + spec `2026-10-20-shop-studio-pack-design.md`. ปุ่ม 🎞 บนรีวิว Pitch → pack Flow ล้วน ตัวละครพูดบังคับ `@Product` เป็น Ingredient ไม่มีการ์ดราคา; แกน `app/shop_studio.py`; ใช้ช่อง `clip_wait` (kind studio + product). dry-run จริงผ่าน (plan 🤖 123 วิ / @Kim 248 วิ). เทสต์ใหม่อยู่ `tests/test_shop_studio_pack.py` (**`test_shop_studio.py` = เทสต์หน้า Creator Studio อย่าทับ**). ค้าง: ผู้ใช้ลองจริง, **phase 2 เว็บ Creator Studio** (save_plan รับ 3-6 ฉาก vs beats+1 ≤7, export เข้า asset store ของ job), push.
**2026-10-20 ปิดงาน — main = origin/main, NAS รัน `87ba0eb`.** ไม่มีงานโค้ดค้าง. รอผู้ใช้: ลอง script.md ทรงใหม่ใน Storyboard Studio, ดูบทที่ 🎞 ย่อเอง (คำถามเปิดการ์ดแรกยังอยู่ไหม), ดูคลิป 14:02.
**2026-10-20 (3) — script.md ทรงสั้น + 🗣 ย่อบทเอง + pack ลงทะเบียนตอนเขียน (`a497967`, deploy แล้ว ยังไม่ push).** script.md = `Story Title:`(title_en)/`Characters:`/`Scene N:`+`Dialogue:` (`storyboard.scene_text()` ตัด lock/boilerplate). `main.fit_speech()`+`script.condense()`: การ์ด 🗣 take >7.875 วิ ย่อด้วย mimo ตามงบ แล้ววัดใหม่ ≤2 รอบ เขียนทับ `clip_wait.script` (ซับตาม). token เข้า `clip_wait.versions` ทันทีหลังเขียน pack.json (ConnectTimeout ตอนส่ง script.md เคยทำ export 55MB เงียบ) + startup `adopt_written_pack()`. ต่อ: credits ตามความยาว shot (8 วิ=12, 10 วิ=15, `8090400`); condense ขอเป็น `keep_percent` ไม่ใช่จำนวนตัวอักษร (ขอนับ = flash เงียบ 600 วิ; แบบ % 6 การ์ดจริง 210 วิ ผ่านงบ, `87ba0eb`) deploy แล้ว. export `0c891e9d4156` (57.0 วิ, shot จริง 10/9/10/9/10/9) ผู้ใช้กด cut evenly → render ส่งแล้ว 14:02. shot 9 วิ = ผู้ใช้ trim เองตรงเสียงขาด, cut evenly ผลโอเค. push แล้ว. ค้าง: ลอง script.md ทรงใหม่ใน Storyboard Studio + 🎞 ที่ย่อบทเอง. /settings ตั้งแล้ว: th=kim, footage=all, 🗣 on = 🎞 ถัดไปย่อบทเองตั้งแต่แรก.
**2026-10-20 (2) — ค่าเริ่มต้น Studio pack ใน `/settings` (`d21d62a`, deploy แล้ว ยังไม่ push).** การ์ด 🎞: ⭐ radio ที่แถวตัวละคร (`row:<n>`→id), 🤖 `""` / 🚫 `none` ต่อช่อง, footage rule, `speak` (🗣+🚫 = ปฏิเสธ). `on_studio()` เริ่ม pack จากค่าเหล่านี้. ค้าง: ผู้ใช้ตั้งค่า + push.
**2026-10-20 — ปุ่มเปลี่ยนใจ 🎨/📋/🎞 (`4b6e061`+`7da3a47`, deploy แล้ว ยังไม่ push).** ↩️ ยกเลิก = สคริปต์กลับ review (ต้องมีช่องว่าง ไม่งั้นเสนอ 🗑), 🗑 เลิกทำคลิปนี้ = abandoned (เฉพาะ `drafting`); ข้อความปฏิเสธ 🎞/🎨 มีปุ่ม swap `wait:swap:<studio|park>:<old>:<new>`. pack: `stb:`/`stq:` ห้ามระหว่าง `clip_wait.working` (export/cut/render), ↩️ ปฏิเสธเมื่อ Manifest `rendered`. `parked` เก็บ `research` แล้ว, board record มี `token`+`clip_id`. ค้าง: ผู้ใช้ลอง swap กับ pack `20261019-133610-434` (อายุ 30-40) + push.
**2026-10-19 — 🗣 ตัวละครพูดเอง ลงโค้ดแล้ว (ADR 0017).** toggle ต่อ pack, เฉพาะการ์ด 🎬 (🖼 ยัง TTS), 1 การ์ด = 1 shot 8 วิ (take ≤6.3) / 10 วิ, cut เก็บ `segments/cNN.wav`, `studio.speaking_take()` ต่อเข้า take, script.md มี VOICE/DIALOGUE, prompt ทีละ shot `Speaks in Thai: "…"`. export จริงผู้ใช้: มีเสียง, เสียงคนเดียวกันทุก shot, Veo ช้ากว่า TTS 15-25%. ffmpeg 7.1 loudnorm+areverse กราฟเดียว assert → 2 pass. deploy แล้ว (`d969939`) ยังไม่ push. **ต่อ: ตัด scrim ทุกการ์ด footage (ขอบดำ 9% แทน) + การ์ด 🗣 ซับใต้คาง (`low=`, ขอบล่าง 75%/กว้าง 800/≤72px) deploy `d62d26f`.** **push แล้วทั้งหมด (ถึง `d834521`, 2026-10-20).** ค้าง: ผู้ใช้ฟัง `~/Downloads/speaking-test-rendered-v2.mp4` + ตอบ ไทยชัด/lip-sync/DCA, ขนาดซับใต้คาง (`LOW_WIDTH`/`LOW_BOTTOM`) บนมือถือจริง, ขอบดำบน Pexels ฉากวุ่น, เครดิต 10 วิ, กด 🗣 กับ pack จริง, Flow download 1080p.
**2026-10-19 — Studio pack ปุ่มตอบทันที (`90773fd`, deploy แล้ว ยังไม่ push).** ทุก tap บน pack ตอบ toast ผ่าน `toast()` ครั้งเดียว + `mark_pack_busy()` edit ข้อความที่กด (✓ ใหม่ + ⏳, keyboard คงไว้), busy = toast, กดตัวละครที่ ✓ อยู่ = ไม่ re-plan, ข้อความ pack บอก ปุ่มเลข = การ์ด ไม่ใช่ฉาก. เสนอค้าง: coalesce taps ระหว่าง busy (ตอนนี้ 1 tap = 1 version = ~1 นาที/ครั้ง); ให้ตัวละครพูดเอง (Veo dialogue/lip-sync) ยังไม่ทำ — segment Flow `-an`, prompt ห้ามไทย.
**2026-10-16 — Storyboard Studio Pack Phase 1: ลงโค้ดครบ 12 task + deploy แล้ว (main `d46931f`..`a3fcd9e`, push แล้ว).** ADR `docs/adr/0016-storyboard-studio-pack.md`. คู่มือผู้ใช้ `shorts-factory/docs/studio-pack-guide.html`.
ปุ่ม 🎞 บนสคริปต์ → toggle 🎬 Flow/🖼 Pexels ทีละการ์ด + เลือกตัวละคร → `script.md` (อังกฤษล้วน) + หน้า dashboard `/storyboard/<clip_id>` → คนทำใน Flow → ส่ง export กลับ (reply Telegram ≤20MB หรืออัปเว็บ `static/studio.js` → Shop API `POST /shop/api/studio-inbox/<token>` → `/output/studio-inbox/`) → บอท poll, หั่น per Card (`ceil((span+0.5)/8)` shot, ±0.5 วิ ไม่งั้นปุ่ม cut evenly), render ด้วยเสียงที่เก็บไว้ + `tpad` ค้างเฟรมสุดท้าย.
คลังตัวละคร `/config/characters.json` (dashboard `/settings` เขียน, marker `characters_form=1`) + cache อังกฤษ `/data/character_tags.json` (บอทเขียน). ไฟล์ pack `/data/studio/<clip_id>/` ลบตอนอัปสำเร็จ/หมดอายุ. คลิป Studio ไม่นับใน `experiment.tally`/`by_category`.
เทสต์: `shorts-factory/scripts/sf-test tests/ -q --deselect tests/test_shorts_factory.py::test_narration_is_one_take_with_a_start_per_card` = 518 passed/2 skipped (รวมเทสต์ว่า `/static/studio.js` เสิร์ฟจริง, image rebuild แล้ว import ครบ); root `make test` 63 passed; `make check` ผ่าน.
**ยังไม่ยืนยัน live**: STYLE header, `@tag` ผูก Asset Profile, aspect ของ frame, เครดิต/เดือน (`FLOW_CREDITS_PER_SHOT` default 12), **อัป >20MB ผ่าน DSM RP อาจ 413** (เลี่ยงได้ด้วย LAN `<NAS_HOST>:5071`). **Deploy แล้ว 16/10** (NAS รัน `a3fcd9e`, push แล้ว). ค้าง: ทดสอบ live 1 คลิป.
**2026-10-15 — Storyboard Studio Pack: spec รอผู้ใช้รีวิว (ยังไม่ลงโค้ด).** แทน loop ทีละ scene ของ Shop Flow Studio:
บอทออก `script.md` + หน้า `/storyboard/<id>` → คนทำใน Flow Storyboard Studio → reply ไฟล์รวมไม่มีเสียงไฟล์เดียว → บอทหั่นทุก 8 วิ + เสียงที่เจนไว้ตอนสร้าง pack.
คลังตัวละคร `/config/characters.json` + cache แปล `/data/character_tags.json`. **ห้าม automate Flow** (gflow-cli ไม่ headless; flowkit #67 บัญชีโดนบล็อก). ต้องฟรี — ไม่ใช้ Veo API.
card ยาวได้ หลาย shot ต่อ card (34% ของ card จริงเกิน 7.5 วิ). Step 0 ผ่านเกือบหมด (export 24.000 วิ ตัดที่ 8/16 พอดี, 21.3MB เกิน Telegram → อัปผ่าน Shop API inbox). เลือก Flow/Pexels ทีละการ์ด default hook=Flow. spec ผ่าน; **แผน Phase 1 พร้อม** `docs/superpowers/plans/2026-10-15-storyboard-studio-pack-phase1.md` → ลงโค้ดแล้ว 16/10 (ดูบรรทัดบน).
Spec `docs/superpowers/specs/2026-10-15-storyboard-studio-pack-design.md`. รายละเอียด daily_log 15/10 "Storyboard Studio Pack".

**2026-10-15 ปิดงาน — main = origin/main, NAS รัน `438ad26`.** Affiliate tracking (Sub ID/posts/CSV import/`/shop/revenue`/alerts) ใช้งานได้บน NAS.
Pitch fix: `validate()` รวมปัญหาทุก beat + บอกจำนวนตัวที่ต้องตัด, `fit_lines()` ตัดบรรทัดที่ช่องว่างเอง, `MAX_ATTEMPTS=5` ตาม deadline.
ค้างอย่างเดียว: CSV จริง (header + 1 แถว) เพื่อยืนยัน alias; งาน SHARP WH-B55 ต้องกดสร้างแผนใหม่ (ยังไม่เห็นผล).

**2026-10-15 — Shop affiliate tracking (1-6) commit `c0672ac` + deploy + push แล้ว (fix Pitch retry `438ad26` ด้วย). Backup ก่อน deploy: NAS `~/backups/shorts-factory-shop/shop-20261015-143216.sqlite3`.** Sub ID ต่องาน/ช่องทาง (`sf…sv|fb|yt`),
บันทึกโพสต์, import CSV รายงาน Affiliate (`app/shop_report.py` alias table — **ยังไม่เทียบไฟล์จริง**), product snapshot + ค่าคอม history,
`/shop/revenue`, alert ไม่มีคลิก 7 วัน/แคมเปญใกล้หมด ผ่าน worker สแกนรายชั่วโมง → `notify`. ข้อมูลอยู่ตารางแยกใน `shop.sqlite3`
(`app/shop_affiliate.py`) **ห้าม bump `job.revision`** (fence ของ render/approve). Docker 423 pass. ค้าง: ขอ CSV จริงจากผู้ใช้ (header + 1 แถว) แก้ alias. รายละเอียด daily_log 15/10 "Affiliate tracking".

**2026-10-15 — Shop Flow Studio direction selected.** User chose manual Google Flow generation/import and Creator Studio scene UI, with Telegram notifications. Detailed design draft: `docs/superpowers/specs/2026-10-15-shop-flow-studio-design.md`; awaits review before implementation planning. Proposed dedicated Shop API/worker and persistent jobs, preserving dashboard read-only bot mount; n8n orchestration with idempotent render dispatch. No runtime code changes or deployment; NAS/n8n live state unverified.

**2026-10-15 — Shop motion redesign: audit only, design pending.** Local Shop is image-only (Ken Burns); Pitch sees text + photo count, no visual analysis. No Shop job/media API. Proposed mixed video sources + manual Google Flow import first, n8n orchestration through future persistent job API; paid video API is separate alternative. Await production-path preference. No implementation, tests, commit, deploy or NAS verification this session. See daily_log “Shop motion redesign”.

**2026-10-15 — คำถาม affiliate ในคลิป trends ปกติ: ตอบแล้ว ยังไม่ทำ.** ลิงก์ใน description Shorts กดไม่ได้ (ตั้งแต่ 08/2023);
ทางจริง = YouTube Shopping affiliate (Shopee) ต้อง YPP + ติด tag ใน Studio เอง. รอผู้ใช้ตอบว่าช่องเข้า YPP หรือยัง —
ได้ = ช่องลิงก์ optional ตอนรีวิว + `paidProductPlacementDetails` + flag `affiliate` ใน Manifest (แยกจาก Experiment/Gate);
ไม่ได้ = ใช้ `/shop` ต่อ. รายละเอียด daily_log 15/10. edge-tts `7.3.1` commit แล้วใน `d85451c` — สถานะบน NAS ยังไม่ได้ตรวจซ้ำ.

**2026-10-14 — ⚠️ บอท render ไม่ได้ (edge-tts 403) — แก้ในเครื่องแล้ว ยังไม่ถึง NAS.** Microsoft เปลี่ยน token 13/10;
7.2.8 = 403, 7.3.1 = ผ่าน (ทดสอบแล้ว, API เดิม). `requirements.txt` → `edge-tts==7.3.1` (commit แล้ว `d85451c`).
คอนเทนเนอร์ยังเป็น image 09/10 (ไม่มี `/shop`). **ค้าง (ผู้ใช้เลือก)**: (1) hot-patch `docker exec -u 0 shorts-factory pip install edge-tts==7.3.1` + `docker restart`
(ไม่พ่วง `/shop`, classifier บล็อกตอนผมยิง) หรือ (2) commit + deploy เต็ม (พ่วง `/shop` 3c8d73b). หลังแก้: `/redo` คลิปจับผิดภาพ (อยู่ใน `last_script`).

# shorts-factory — Index

**2026-10-13 — `/shop` Product Clips (ADR 0015) commit `3c8d73b` push main แล้ว — ยังไม่ deploy (ผู้ใช้ขอทำใน DSM เองก่อน).**
โหมดคลิปสินค้า Shopee affiliate: รูป 1-6 + ข้อความ → Pitch (mimo) → render เสียง
`th-TH-PremwadeeNeural` รูปจริง ซับฝัง การ์ดท้ายราคา → mp4 + caption `#ad` โพสต์เอง.
ไม่มี Manifest/history/Experiment/dashboard, ไฟล์ที่ `/volume1/shorts/shop/<id>/` + `shop.json`,
backfill ข้าม `shop/`. `mode: shop` อยู่ใน `st.HOLDING_MODES` (ถือบอท), หมดอายุ
`REVIEW_LIFETIME_HOURS`, restart = กลับไปรอคน. Code: `app/shop.py`, `app/shop_render.py`,
`state.py` shop helpers, `main.py` section "Product Clips". เทสต์ `tests/test_shop.py` 37 ข้อ,
ทั้งชุด 345 pass ใน image. E2E จริง: Pitch 46s + render 122s = คลิป 29.6s.
**ค้าง**: deploy (`git archive 3c8d73b shorts-factory` + `--restart-only -s shorts-factory -y`, เช็ค mode=idle + tag rollback) หลังผู้ใช้บอกว่าทำ DSM เสร็จ → ผู้ใช้ลองจริง + ฟังเสียงตัวเลข.
รายละเอียด daily_log 2026-10-13. คู่มือผู้ใช้ `docs/shop-guide.html` (14/10). **ไม่ต้องทำอะไรใน DSM** ตอน deploy
(compose/image/secrets ไม่เปลี่ยน).

**2026-10-09 — Creator Studio 01 ปิดงานแล้ว: main pushed + deploy สำเร็จ.**
ผู้ใช้อนุมัติแบบและ scope ด้วย “จัด 01 ได้เลย”. ทำงานใน managed worktree
`shorts-creator-studio`, branch `codex/shorts-factory-creator-studio`, แยกจากงาน Hermes.
Design/plan: `docs/superpowers/{specs,plans}/2026-10-09-shorts-factory-modern-dashboard*.md`;
design commit `fc4810d`, feature `d85a546`, review fixes `66d2abd`;
merge เข้า main ที่ `565de60` และ push แล้ว. README/stack memory รวมกับซอร์สใน feature commit.
Managed worktree archive ผ่าน Codex แล้ว; working directory และ local feature branch ลบแล้ว.
Git เหลือ checkout หลัก; ซอร์สทั้งหมดอยู่ main.

Dashboard 5 views ใช้ Creator Studio charcoal/amber + light theme, sidebar/mobile nav,
search/status/channel filters, title covers, KPI/Gate/schedule แยก TH/EN. `_summary()`
เลิกนับรวมสองช่อง; missing Day 7 ไม่แทนด้วย 0; percent ใช้ average viewing percentage.
Clip workspace มี latest script, previous drafts, copy feedback, pronunciation checklist
จากข้อความ, sources, render/snapshots และ SVG เดิม. Experiments ใช้ verdict เดิมหลัง
channel Gate, ไม่แสดงผู้ชนะก่อน Gate; arm/explore/category ที่ไม่มี Day 7 views แสดง —
พร้อม measured coverage โดยใช้ grouping/counters เดิม. State ย้ำ recorded data ไม่ใช่ heartbeat,
งานรอสรุปสั้น; structured parked/auto_pick อยู่ใน raw disclosure, unknown fields ยังดูได้. Settings เก็บ invalid edits และ escaped invalid model,
validate ทั้งสอง payload ก่อนเขียนไฟล์. `app/dashboard_view.py` รวม presentation helpers.

Verification ล่าสุด: dashboard/studio/pronunciation **64 pass**, shared-sync **5 pass**.
Frontend task review ผ่านหลังแก้ touch targets 44px; final whole-branch review พบ P2 สองจุด
แก้แล้ว; focused re-review ที่ `66d2abd` ผ่าน ไม่มี finding ค้าง.
Browser จริงผ่าน search+status/reset/no-results, TH/EN KPI scope, copy success/disclosures,
form rejection (สองไฟล์ไม่เปลี่ยน)/success, empty/404, light/dark, no-JS ผ่าน CSP wrapper.
ทั้ง 5 หน้าใน 1440/768/390/320px ไม่มี horizontal overflow; keyboard skip/focus ผ่าน.
Targeted Ruff ผ่าน; main-preview console warn/error ว่าง (แยก intentional CSP no-JS errors).
Local actual-app preview `http://127.0.0.1:8071/` ใช้ข้อมูลตัวอย่างแยกใน ignored
`.superpowers/sdd/shorts-creator-studio/preview/` ใน checkout หลัก, ไม่ใช่ข้อมูล NAS.
Screenshots/review reports และ primary design drafts เดิมเก็บใต้ directory เดียวกันก่อน archive.
ADR 0007/0009, `/data:ro`, no credentials,
POST/settings เดียว และไม่มี PIL/edge_tts ยังเดิม. Bot/compose/media-serving ไม่เปลี่ยน.
NAS deploy เฉพาะ committed shorts-factory ด้วย tar+SSH แล้ว
`scripts/deploy.sh --restart-only -s shorts-factory -y`; เก็บ source/image เดิมสำหรับ rollback.
Image ใหม่ **307 pass / 1 deselected** (เว้น TTS จริง), Raqm=True. ทั้ง 3 containers running,
restart=0, ไม่มี recent error/traceback. App source 34 ไฟล์ใน bot/dashboard ตรง main.
GET ภายใน container ครบ 5 views + health/assets = 200; nginx guard GET 8 paths และ
POST/settings = 401 เมื่อไม่ส่ง credentials. `/data:ro`, `/config:rw`, no credential env ผ่าน.
Basic Auth เดิมบน NAS ต่างจาก vault ทั้ง user/password; local htpasswd ตรง NASและไฟล์ไม่เปลี่ยน.
จึงยังไม่ได้ยืนยัน authenticated nginx 200 ด้วย credentials จาก vault; ไม่แก้บัญชีหรือรหัสผ่าน.
ไม่มี implementation/deployment ค้าง. งานต่อยอด: real video
preview/thumbnail และ heartbeat/job timestamps แยก proposal ก่อนเพิ่ม mount/bot fields.

**Git cleanup 2026-10-08 — ปิดงานแล้ว:** checkout หลักกลับมาอยู่ `main`; local และ GitHub เหลือ
branch `main` เท่านั้นตามคำสั่งผู้ใช้ (ลบ 17 local + 1 remote). Release worktree เดิม
archive ผ่าน Codex แล้ว จึงไม่มี worktree อื่นล็อก `main`. สำรอง Git refs/history
ก่อนลบและตรวจ bundle ผ่าน: `.git/branch-cleanup-backups/20261008T095910Z/branches.bundle`
พร้อม `manifest.json` ในโฟลเดอร์เดียวกัน (local เท่านั้น). Commit ของ branch ที่ยัง
ไม่อยู่ main เก็บใน backup; cleanup ไม่เปลี่ยนโค้ด production และไม่ deploy ซ้ำ.
บันทึก cleanup `8b55c6a` push เข้า main แล้ว; ปิด session ตามคำสั่ง “จบงาน”
โดยอัปเดต index/log ทั้ง shorts-factory และ news-feed. ไม่มีงาน Git cleanup ค้าง.

**ปิดงาน 2026-10-08 ตามคำสั่งผู้ใช้.** ฟีเจอร์ `eb474e5` และบันทึกผล release
`aea0937` อยู่ main/origin แล้ว; production deploy และตรวจครบ 284 tests ผ่าน.
อัปเดต memory ทั้ง index/daily log สำหรับปิด session. ไม่มีงาน implementation หรือ
deployment ค้าง; ผู้ใช้ยังต้องฟังคำในคลิปจริงตาม checklist เมื่อเลือก Topic ครั้งถัดไป.
การปิดงานแก้เฉพาะ memory จึงไม่ต้อง deploy ซ้ำ. สถานะ checkout ล่าสุดดู Git cleanup ด้านบน.

**2026-10-08 — Pronunciation checklist (commit `eb474e5`, main pushed + deploy แล้ว).** หลังเขียนหรือแก้
Script ส่งข้อความ 🎧 แยก: คำ + คำอ่านจาก Script + Card (เริ่ม 1) + จุดที่ควรฟัง.
`app/pronunciation.py` ตรวจ optional per-Card `pronunciation_checks` จากคำตอบโมเดลเดิม
(`term`, `spoken`, `kind` = acronym/loanword/proper_name/model_name), ข้าม metadata
ผิดรูป/คำที่ไม่มีจริง ไม่ทำให้ Script valid ถูก reject. รวมคำซ้ำ+Card แต่คำอ่านต่างกัน
แสดงแยก; fallback ไทยเก็บละตินรวม `2FA/3D/4K/C++/C#/GPT-4`/ชื่อหลายคำ,
อังกฤษเน้นตัวย่อ/ชื่อรุ่น/ชื่อมีสัญลักษณ์ ไม่เตือนทุกคำ. ไม่มีคู่คำอ่าน = ยก `spoken`
ของ Card ให้ตรวจ ไม่เดา. ยังไม่ได้ฟังเสียงจริงและ `/say` อาจแทนที่ตอน render.
Metadata normalize ก่อนเก็บใน state/Manifest; Scripts เก่าใช้ fallback ได้. ส่งรายการผ่าน
`say()` ไม่แตะ review id/ปุ่ม; wrap บรรทัด >4096 เฉพาะการแสดงผล กัน transport ตัดหาง.
ส่งพังไม่ขวาง render; auto Claim `rendering` ก่อน await ส่ง กัน typed revision `/redo` ซ้อน.
ผลตรวจบน NAS image ใหม่: 283 pass (ปิด network) + TTS จริง 1 pass = ครบ 284 ข้อ;
ข้อจำกัด Raqm/font 8 ข้อบน Mac ไม่เกิดใน NAS. shared-sync 5 pass; Ruff ไม่มี finding ใหม่;
code review ไม่มีประเด็นค้าง. Deploy ผ่าน `scripts/deploy.sh -s shorts-factory -y` จาก main
ใน worktree แยก ตรวจ SHA-256 ของ main/script/pronunciation ใน container ตรงซอร์ส,
prompt TH/EN + checklist smoke + Raqm ผ่าน, dashboard health ok, 3 containers running,
restart=0 และไม่มี error/traceback. ค้าง: เลือก Topic จริงผ่าน Telegram แล้วฟังคลิป.
Main checkout ล่าสุดอยู่ที่ `/Users/peerawat.ujaiyen/MyCode/centralized-nas-container-management`;
release worktree `~/.codex/worktrees/shorts-pronunciation-release/centralized-nas-container-management`
archive แล้ว. งาน shorts/news-feed release อยู่ main; branch งานเดิมลบตามคำสั่งผู้ใช้.
Spec/plan ที่ `docs/superpowers/{specs,plans}/2026-10-08-shorts-factory-pronunciation-checks*`.

**2026-09-21 (2):** **deploy แล้ว** (`deploy.sh -s shorts-factory -y`) — คำถามตัวละครไม่เคยขึ้นบนบอทจริงเพราะ image build 2026-09-14 ซอร์สใหม่นอนอยู่บน volume เฉยๆ (`grep SBCHAR_CB` ในคอนเทนเนอร์ = 0 ขณะที่บน `/volume2/docker/...` = 5) **เช็คในคอนเทนเนอร์เสมอ ไม่ใช่บน volume**. เพิ่ม: หัวข้อที่คนพิมพ์เองเข้า brief ของ storyboard แล้ว (`for_script(topic=)` → `_brief_from_script(script, topic)` กำกับว่าห้ามเปลี่ยนจำนวนฉาก) เดิมตกหายเพราะ Script เก็บแค่ title/cards → โหมด 🤖 แต่งคนใหม่ทุกครั้ง. commit + push แล้ว — ดู daily_log 21/09.

**2026-09-21:** 📋/`/storyboard` ถามตัวละครก่อนยิงโมเดล (🤖/✍️/🚫, `state['storyboard_wait']`) และรับคลิปที่ประกอบเสร็จกลับทาง reply (`state['clip_wait']` → uploads + ปุ่มอัปเดิม).

**2026-09-15:** hedge ใน `script._say` รื้อออกแล้ว (README อธิบาย), `app/mimo.py` +
`app/telegram.py` เป็นสำเนาจาก `shared/` **ห้ามแก้ตรงๆ** (`make sync-shared`),
`app/state.py` ถือ `to_idle()/busy_note()/claim_auto_pick()` — เพิ่มทางกลับ idle ที่ไหน
ให้เรียก `st.to_idle(state)` ไม่เขียน `state.update(mode="idle", ...)` เอง.
`main.py` ยังใหญ่ (1,634 บรรทัด) — flows/commands split ค้างไว้ ดู daily_log 15/09.

Telegram bot that turns a one-line Topic into a 40-50s vertical Thai
DevOps/AI clip. Design decisions live in the repo root: `CONTEXT.md`
(vocabulary) and `docs/adr/0001..0003` (why no YouTube upload, why no HTTP
surface, why Pillow). Those ADRs are binding — read them before changing shape.

## Shape

- **Locale (2026-09-07).** `app/locales.py` bundles everything that moves
  together for a different audience — prompt language, TTS voice, on-screen
  line width, captions language, output subfolder, trends country, and the
  YouTube channel (its env prefix; the second channel's credentials are still
  outstanding) — behind `locales.get()`, which degrades an
  unknown or missing `locale` code to `th` so a Manifest written before
  Locales existed still loads. Environment is read at call time, not import.
  `/en <topic>` writes and renders an English clip; `/trends en` pulls Google
  Trends US plus the YouTube US chart and its number buttons produce English
  clips. Bot messages, buttons and errors stay Thai regardless of the clip's
  language. English files land in `/output/en` (`/volume1/shorts/en` on the
  NAS); Thai output is unchanged at `/output`. `app/backfill.py` walks with
  `rglob` instead of `glob` to reach both folders and reads the locale back
  from the folder name. See `docs/adr/0008` for why English publishes to a
  second channel instead of sharing the Thai one.
- **Numbers are per channel (2026-09-07, batch 2).** `history.json` carries a
  `locale` per upload; `history.video_ids(locale)` / `recent_titles(locale)`
  filter on it (no argument = every channel, no field = Thai).
  `analytics.performance/latest_data_date/gate_note/format_report/winning_examples`
  all take a Locale and use that channel's token, so ADR 0004's Gate is
  reached per channel with the same thresholds. `experiment.for_locale()`
  filters before `tally`/`by_category`, and `report(records, locale)` prints
  one section per channel. `snapshots.run()` groups the day's clips by Locale
  and does one Analytics pull per channel — a video id the channel does not
  own returns no row rather than an error, which would read as "not processed
  yet" — skipping a Locale with no credentials and catching a channel that
  fails so the other still gets its reading. `retention.fetch(..., locale)`
  takes the channel from the clip's own Manifest, so there is no command
  argument that could name the wrong one.
- **Locale pairs (2026-09-07).** `/both <topic>` and the 🌏 row under a Thai
  `/trends` list make the same Topic in both Locales, sequentially: Thai is
  written, reviewed and rendered through the existing path, and `do_render()`
  spawns `continue_pair()` only after the Clip is actually delivered. The
  English half is written natively with the approved Thai Script as context
  (`script._sibling_note()`), never translated — the line budgets and the
  hooks differ. Both Manifests carry `pair_id` (the Thai half's clip id). A
  failed render or a discarded Script cancels the queued half and says so. The
  🌏 row is only drawn for `locale == th` (2026-09-08): a pair starts in Thai,
  so under `/trends en` it turned a US list into a Thai clip. A stale 🌏 tap
  against an English list is refused rather than starting one.
  Variants are drawn independently per half. Numbered buttons and the
  automatic rounds stay Thai-only.
- **Upload buttons carry their Clip id** (`upload:<clip_id>`), with the
  pending set in `state["uploads"]` capped at 10. Before this the button meant
  "whatever was rendered last", so two clips rendered back to back — which a
  pair does by design — left the older button uploading the newer clip. A
  button with no id still means the last clip, which is what it meant when it
  was sent.
- One container for the bot itself: no ports, no scheduler thread. A single
  Telegram `getUpdates` long-poll loop is its entire interface; the two
  recurring jobs (daily snapshots, `/trends` three times a day) ride that
  loop. The stack as a whole now has an HTTP surface — see the Dashboard
  bullet below and `docs/adr/0007` — but the bot process itself is unchanged:
  still portless, still Telegram-only.
- Flow: Topic → mimo returns a Script → human reviews it in Telegram →
  button → the whole narration is spoken in **one** edge-tts call, footage is
  fetched per Card, cards are drawn with Pillow → silent video segments cut to
  the sentence boundaries, concatenated, then the narration muxed over the
  whole thing → mp4 delivered to Telegram and to `/output`.
- **Every Card has two narrations.** `narration` = screen/subtitle form
  (English stays English), `spoken` = Thai-script transliteration, the only one
  edge-tts reads. `validate()` rejects any Latin character in `spoken`, and
  `render._speakable()` strips hyphens/dashes before synthesis — the voice reads
  one as a ~1s pause ("เอฟ-35" became "เอฟ" … "35"), so model names are said whole.
  **Thai spaces become `", "` (2026-10-02):** the Thai voice ignores spaces and
  puts its own phrase break a word late ("มาก ด้าน|ใน" 0.34s); commas are
  honoured. ~6% longer audio. say.json overrides apply before this step.
  Deployed + pushed 02/10 (ff07168); not yet heard on a real Clip.
  **The rule is mirrored for English (2026-09-07):** Thai `spoken` still
  forbids Latin, but an English clip's `spoken` forbids Thai instead, and
  `render._speakable()` joins words with a space for English — Thai has no
  word boundaries to join on, English does.
- **Pronunciation overrides live in `/data/say.json`.** `validate()` cannot see
  that a word is said wrong: the model letter-spelled "TH-AI Passport" into
  `ทีเอไอพาสปอร์ต` (2026-08-31), and edge-tts mangles some correctly spelled
  Thai on its own. `/say <wrong> = <right>` writes the substitution; it is
  applied in `render._tts_text()` and **must stay there** — later than that and
  `narrate()`'s boundary check compares pre- against post-substitution text,
  fails on every Card, and falls back to per-Card speech silently.
- **`/redo` re-renders the last Script.** Everything `deliver()` snapshots
  into `last_*` is put back into `state` and `do_render()` runs again — same
  words, new synthesis, same Manifest. It exists because a `/say` fix would
  otherwise cost a full rewrite (minutes of model time, and a different
  Script). Anything else starting with `/` is answered as an unknown command:
  a typo used to open a Clip (`/stat` 2026-08-30, `/redo` 2026-08-31).
- **Result-shaped Topics are refused.** `main.RESULT_TOPIC` matches ชนะ/แพ้/
  สกอร์/ตกรอบ/a scoreline and turns the Topic away inside `make_script()`,
  before a Manifest or a Variant is claimed, so every entry point (typed,
  trend button, automatic pick) goes through one door. The model cannot know a
  result — it writes the same generic essay and invents figures (six
  volleyball clips, 2026-08-29..31, two published with made-up numbers).
  A leading `!` skips the check; revisions are never checked.
  **Since 2026-09-28 (ADR 0014)** they are written when web research finds
  sources, refused otherwise / without `TAVILY_API_KEY`. **Since 2026-10-03
  auto-pick searches too** (was refused outright before searching; deployed b7abaf7); bare
  ชนะ/แพ้ no longer match (idioms ไม่แพ้/ชนะใจ were refused by mistake).
- **Web research** (`app/research.py`, deployed 2026-09-28): every fresh Topic
  → Tavily (topic as typed, ≤5 results, ≤3k chars, 20s wait_for, best effort)
  → Fact sheet system message; `validate(facts=)` refuses ≥2-digit narration
  numbers absent from the sheet; review shows 📎 3 links; revisions reuse
  `state["research"]`; Manifest field `research`, outcome `no_sources`.
  Vault `stacks.shorts_factory.tavily_api_key` (dev key, free 1k/month).
  Pending: rotate that key (was pasted in chat).
- **Render keeps the Script on screen** (2026-09-28): `do_render()` edits the
  review message to the full Script minus buttons (`format_script(footer=)`),
  so 🗣 lines stay copyable for `/say` + `/redo`.
- **A bare URL is not a Topic.** Telegram's rich link preview is not included
  in `message.text`; the bot receives only the URL, while mimo has no browser
  and commonly answers prose instead of Script JSON. `make_script()` rejects
  URL-only input before claiming a Manifest/Variant and asks for a headline or
  topic. A topic plus an optional reference URL still goes through normally.
- **Line length is checked in pixels for Thai, but the character count is
  enforced for English (2026-09-07 clarifies what changed).** `script._too_wide()`
  measures the line with Waree at `render.MIN_TEXT_SIZE` against 864px — the
  1080px frame less margins, which is the narrower of the two draw paths (text
  over footage; the gradient card is 1210px wide). For Thai, that pixel
  measurement is still the only gate: a character count is a bad proxy for
  Thai, measured across 209 accepted lines the widest was 719px at 33
  characters, and a 37-character line lost a whole Script on 2026-08-29, so
  `HARD_MAX_CHARS_PER_LINE = 34` survives only as prompt guidance (the model
  cannot measure pixels) and as the fallback where the font is unavailable.
  English does not get that free pass: at full size (size 92) Waree-Bold
  renders a Latin character at about 50px against Thai's 21px, so the same
  pixel floor would pass a 38-character Latin line and draw it at the 40px
  minimum — unreadable on a phone. The English Locale sets
  `enforce_char_count: True`, and `_too_wide()` rejects any English line over
  24 characters (target 18) regardless of what the pixel measurement says.
  Keep these two figures attached to their own language: 719px/33 chars is
  Thai's pixel measurement, 50px-vs-21px is the full-size per-character figure
  behind English's hard character cap — they are not the same measurement and
  do not merge into one number.
- **Footage can come from the human.** 🎨 on a Script makes the bot write an
  English Flow Prompt for the Hook card and park the Clip in `state["parked"]`;
  the human generates it in the Google Flow app and replies to that message
  with the mp4. The reply's `reply_to_message.message_id` is the only thing
  that binds a file to a Card — never the filename, never the arrival order.
  Files land in `/output/footage/<clip_id>/c00.mp4` and reach the renderer as
  `render.build(..., supplied={0: path})`. One parked Clip at a time, 24h to
  live, `auto_pick_due()` stands down while one exists. The bot never calls a
  video model itself: `docs/adr/0005`.
- **The footage reply renders itself (2026-09-13).** No 🎬 tap: the Script was
  reviewed before 🎨 and the file arriving is the approval. `PARK_KEYBOARD` is
  still sent when the bot is busy or has a Script under review — `render_parked()`
  refuses in those states and a reply with no button left would be stranded.
  A queued pair now rides inside `parked` rather than in the live state, or an
  unrelated Clip rendering while the footage is generated spawns
  `continue_pair()` for the parked Topic. The English half inherits the same
  file (`pair["footage"]`, handed over at render time so overwrites count) and
  goes through `make_script(auto=True, supplied=...)` — unattended, because the
  angle was approved in Thai and the Hook shot is the same. Missing file: said
  out loud, falls back to Pexels with a normal review.
- **The synthesis endpoint drops whole calls.** `NoAudioReceived` ("No audio
  was received. Please verify that your parameters are correct.") is raised
  from `stream()` as well as `save()`, reads like a parameter error, and is
  not: 2026-09-13 an English clip died in `speak()` at 23:23 while another
  English clip on the same voice rendered at 19:09 that evening (log, not
  reproduced on demand). `_with_retry()`
  wraps both `narrate()` and `speak()`: `TTS_ATTEMPTS` (3), backoff growing by
  attempt, a fresh `Communicate` and a reopened file each time (`stream()`
  runs once per object; a half-written take must not be prepended). Exhausted
  in `narrate()` is not fatal — return None and let the per-card path try.
- **`suggest_topics()` asks twice.** A reply in prose instead of JSON killed an
  automatic `/trends` round (2026-09-13 08:36), which has nobody to retype it.
  The bad reply and what was wrong with it go back to the model once; a second
  failure raises.
- **Storyboards are written for Google Flow.** 📋 plans one for the Script
  under review (9:16, one Scene per Card), `/storyboard <brief>` plans a 16:9
  one for long-form. Both cost a model call and both stop at prompts — the bot
  assembles nothing (`docs/adr/0006`). Sent as one message per Scene: Thai to
  read, English in copy blocks to paste. The master character is locked by a
  phrase `validate()` requires verbatim in every scene's image prompt; the
  narration and on-screen lines are written back in from the Script
  (`lock_to_script`) rather than trusted to the model. 📋 mutates no state, and
  reads `clip_id` before the model call because the human can move on mid-run.
  **Both ask who is in it first** (`storyboard.AUTO/OWN/NONE` → rule 1 of the
  system prompt, enforced by `validate(choice=)`): the character is repeated word
  for word in every scene, so it cannot be corrected after the board exists. The
  question is parked in `state['storyboard_wait']` with a token in the callback
  data, its branch sits *above* the `mode != review` guard (`/storyboard <brief>`
  asks it while idle), and with ✍️ pending a typed line is the character, not the
  next Topic — for 30 minutes (`CHARACTER_WAIT_LIFETIME`), then it is a Topic again.
  📋 still mutates nothing that belongs to the Clip. **The Topic as typed rides into
  the brief** (`for_script(topic=)`): a Script keeps only hook/cards/title/description/
  hashtags, so "ตัวละครหญิง 25 ปี สไตล์เกาหลี" is gone by planning time and 🤖 invents
  somebody else — the line is labelled *visual detail only, the cards decide the scene
  count*, because a Topic asking for six scenes against five cards burns a retry.
- **A Storyboard's finished clip comes back by reply.** `send_storyboard()` returns
  the trailer's message id and `wait_for_clip()` parks it in `state['clip_wait']`
  with a snapshot of the Script, Topic and **Locale** (it picks the folder and
  the channel, and a board takes minutes to plan — ADR 0008); `handle()` routes a
  video by `reply_to_message`
  alone (a Flow shot for one Card and a whole clip are indistinguishable
  otherwise). `on_storyboard_clip()` files it under `/output`, opens **its own
  Manifest** (one record cannot hold both a rendered and a Flow-shot video without
  the second publish erasing the first) and writes the usual `state['uploads']`
  entry, so `upload:<clip_id>` and `do_upload()` are untouched. 20MB getFile
  ceiling; 72h wait (`STORYBOARD_CLIP_HOURS`), not closed when a file arrives.
  Downloaded to `<stem>.mp4.part` and renamed, so a broken stream leaves nothing
  in the library. Counts in the Gate and `/stats` (it is a published clip) but
  carries no `variant`, so `experiment.tally()` skips it.
  Long-form has no Script → `storyboard.as_script()` (title only, empty
  description). The bot still assembles nothing (`docs/adr/0006`).
- **Card joins are trimmed.** The paragraph break that produces the boundary
  events also produces ~1.0s of dead air per join (measured; clause breaks are
  0.12-0.53s). `render.tighten()` slices at the boundaries, trims each slice's
  tail back to `JOIN_SILENCE` (0.30s) and re-joins, recomputing the starts by
  measuring the trimmed slices — the endpoint's offsets overshoot the file.
- **Card timing comes from `SentenceBoundary` events.** Thai emits no
  `WordBoundary` (no spaces), so per-word timing does not exist. If the
  boundaries do not line up with the Cards, it falls back to speaking each Card
  separately.
- Two card looks: over footage (transparent card with outlined text, no scrim
  since 2026-10-19; 🗣 Cards caption under the chin; footage supplies the
  motion) or, when no footage came back, the gradient card with a Ken Burns
  move. The fallback is silent by design.
- **Learning loop (ขั้น 1-2 ลงแล้ว 27/08).** แผน 6 ขั้นที่
  `.notes/plan-learning-loop.md`, เหตุผลที่ `docs/adr/0004`, ศัพท์ที่ root
  `CONTEXT.md`. หัวใจ: บันทึกทุกอย่างลง Manifest ต่อคลิป (รวม Script ที่ไม่ได้อัป)
  แต่**ห้ามสรุปหรือปรับพรอมป์เอง**จนกว่าจะผ่าน Gate. `winning_examples()` ต้องปิด
  ก่อนถึง Gate. **ลงแล้ว**: `app/manifest.py` (1 ไฟล์ต่อ Topic ที่ `/data/clips`,
  เก็บ draft ทุกรอบรวมที่กดทิ้ง + `render` details ที่ `build()` คืนกลับมา) และ
  `analytics.gate_note()` ที่ปิด `winning_examples()` จนกว่าจะครบ 30 คลิป.
  `app/snapshots.py` (job รายวันขี่ poll loop ไม่ใช้ scheduler thread, `/snapshot`
  สั่งมือได้, day-7 = ตัวเลขทางการ) และ `app/backfill.py` (กู้ manifest 9 คลิปเก่าจาก
  `.txt`/`.srt` ใน `/output` ตอน startup, idempotent, ติดธง `reconstructed`).
  `app/experiment.py` (factor `hook` 2 variant สุ่มต่อคลิปตอนเปิด Topic ไม่ re-roll,
  explore 1 ใน 3 ไม่นับผล, `/experiment` รายงาน + ปฏิเสธที่จะฟันธงก่อนถึงเกณฑ์).
  `app/retention.py` (เส้น retention + หา cliff + map กลับเป็น card + วาด PNG ด้วย Pillow,
  `/retention`) และ `app/trends.py` (Google Trends RSS ไทย + YouTube chart ไทย → mimo
  แปลงเป็นหัวข้อ, `/trends` — ลิสต์หัวข้อแนบปุ่มเลข กดแทนพิมพ์ได้ `callback_data`
  = `pick:<suggested_at>:<index>` เทียบ timestamp กันกดปุ่มของลิสต์เก่า). **หัวข้อไม่ล็อก DevOps/AI แล้ว** (ADR 0004 ท้ายไฟล์) —
  `category` เป็นมิติที่บันทึกไว้อ่านแบบสังเกตการณ์ ไม่ใช่ variant ที่สุ่ม.
  **ยังไม่ลง**: recommender (ขั้น 6 รอ Gate)
- **mimo model chosen in the dashboard (28/09).** `/settings` has a primary +
  fallback dropdown (closed list `app/model_choice.CHOICES` = `mimo-v2.5-pro`,
  `mimo-v2.5`; empty = bot env `MIMO_MODEL`/`MIMO_FALLBACK_MODEL`), stored in
  `/config/models.json`, read on every `script._say()` call (Script, trends
  suggestions, Flow prompt, storyboard) — no restart. Same single `POST
  /settings` route, both files validated before either is written (ADR 0009
  amendment). `app/mimo.py` untouched (vendored). Deployed 28/09 (55c5ea5).
  **Dropdown list is live (28/09):** bot pulls `GET /models` at startup + every
  `MIMO_CATALOG_HOURS` (6) in the poll loop (spawned), filters `-asr`/`-tts*`,
  natural-sorts newest first → `/data/mimo_models.json`; dashboard reads it
  (`model_choice.choices()`, falls back to `CHOICES`). Endpoint listed 28/09:
  mimo-v2.5, v2.5-pro, v2.6-flash, v2.6-pro (+ speech models). Deployed 7b6b21b. Bot still on
  v2.5-pro until picked; **v2.6 untested** (timeouts/effort tuned on v2.5).
- **The bot starts Topics itself (28/08), on a schedule the dashboard edits
  (08/09).** `auto_slots()` owes the newest passed hour **per Locale** from
  `/config/schedule.json` — hours, the pick deadline and an on/off switch, one
  row per channel, written by `POST /settings` (docs/adr/0009) and read fresh
  every tick so an edit needs no restart. `TRENDS_HOURS`/`AUTO_PICK_MINUTES`
  are now only the defaults for a container with no stored schedule, and
  English defaults to **off**. `state["last_auto_trends"]` went from one string
  to a Locale→slot map; the old bare string is Thai's and nothing else's, or
  Thai fires twice on the first tick after the upgrade. One round at a time and
  only from `mode == "idle"`, guarded by `state["trends_running"]` (cleared at
  startup — a `finally` does not run through a kill): two overlapping rounds
  leave one `suggested` list in state with the other's buttons on screen, which
  is now reachable because two Locales can share an hour. The other Locale
  keeps its slot owed for a later tick. The slot is stamped *before* the run
  spawns — `suggest_topics()` takes minutes and
  an unstamped slot re-fires on the next 30s tick. The automatic list carries a
  ✋ button (callback `cancel:<suggested_at>`, stamp-checked like the 💡 ones,
  and its branch must stay **above** the `mode != "review"` return in
  `on_callback()` or the tap dies silently). No tap within `AUTO_PICK_MINUTES`
  (default 15) and while `mode == "idle"` → a random suggestion is written and
  **rendered unattended**. That Script is posted with no keyboard and no
  `message_id`: `do_render()` rewrites the message it tracks. Auto-render sits
  at the end of the success path *inside* `make_script()` — the failure handler
  returns with `script=None`. Uploading is still a button (ADR 0001).
- State: `/data/state.json`. Working files under `/data`, wiped after each
  render. Finished clips and their metadata `.txt` land in `/output`
  (`/volume1/shorts` on the NAS, reachable over SMB).
- **Dashboard (2026-09-01).** `app/dashboard.py` runs as a second container
  (`shorts-factory-dashboard`, same image, different `command`) behind an
  nginx sidecar publishing 5071 with basic auth. Read-only twice over: `/data`
  mounted `:ro` and the app declares no non-GET/HEAD route (`test_no_route_can_write`).
  No `env_file` — it holds neither the Telegram bot token nor the YouTube
  refresh token. Four pages: `/` (clip list + day-7 numbers), `/clip/{id}`
  (full manifest incl. discarded drafts), `/experiment` (arms + verdict),
  `/now` (state.json + say.json + recent uploads). Reads `say.json` itself via
  a local `_say()`, does not import `app.render`. See `docs/adr/0007`.
- **Dashboard look (2026-09-02).** Token-based CSS shared in spirit with
  `dupe-sweeper` (amber accent here), light/dark from the system with a
  `localStorage` toggle and an anti-flash inline script in `<head>`, tables
  collapsing to one card per row below 600px. `app/static/app.js` (~20 lines,
  no dependency) does the toggle and a client-side outcome filter — filtering
  stays in the browser so no route grows a query parameter. `/` leads with four
  day-7 KPIs; `state.mode` is not one of them (a stale value would read as
  live). `/clip` charts views over age as **inline SVG** built by
  `dashboard._chart()`: `app.retention`'s Pillow rendering must never be
  imported here, and `test_no_drawing_library_in_this_process` asserts `PIL`
  and `edge_tts` are absent from `sys.modules`.
- **Port 5071, not 5069 (2026-09-01).** The dashboard originally shipped on
  5069; that collided with `dupe-sweeper` which already owned it. Moved to
  5071 in `docker-compose.yml` — ADR 0002/0007 and the original design
  spec/plan still say 5069, they're left alone (decision record, not live
  config). External access: DSM Reverse Proxy `15071 → localhost:5071` plus a
  homepage tile (`homepage/config/services.yaml`, no ping/widget — the whole
  path is behind basic auth so a ping would 401 and show as down).

## Settings

| Key | Source | Note |
| :--- | :--- | :--- |
| `MIMO_API_KEY` | `shared.llm.mimo_api_key` | shared with news-feed; ops-bot keeps its own copy |
| `TELEGRAM_BOT_TOKEN` | `stacks.shorts_factory.telegram.bot_token` | dedicated bot, not ops-bot's |
| `TELEGRAM_CHAT_ID` | `stacks.shorts_factory.telegram.chat_id` | only trust boundary — all other senders dropped |
| `TTS_VOICE` | literal | `th-TH-NiwatNeural` |
| `TTS_VOICE_EN` | literal | `en-US-AndrewNeural`; English Locale's voice, added 2026-09-07 |
| `PEXELS_API_KEY` | `stacks.shorts_factory.pexels_api_key` | free key; absent = every card falls back to the gradient |
| `BGM_DIR` | literal `/output/bgm` | drop CC0 tracks in; empty or missing = no music |
| `MIMO_REASONING_EFFORT` | literal `low` | mimo-v2.5-pro is a reasoning model; the default budget doubles latency for no better script |
| `YOUTUBE_SET_THUMBNAIL` | literal `false` | the Shorts feed ignores custom thumbnails, so it is opt-in |
| `MIMO_TIMEOUT_SECONDS` | literal `600` | wall-clock deadline per model call — httpx's own timeout is per read and will not fire on a trickling server |
| `MIMO_STALL_COOLDOWN_SECONDS` | default `180` (unset) | how long `make_script()` waits out a sick window before its one retry |
| `TRENDS_HOURS` / `AUTO_PICK_MINUTES` | literals | **defaults only** since 08/09 — the live schedule is `/config/schedule.json`, edited in the dashboard |
| `CONFIG_DIR` | default `/config` | volume `shorts_factory_config`: `:rw` on the dashboard, `:ro` on the bot |
| `YOUTUBE_*` | `stacks.shorts_factory.youtube.*` | empty until `scripts/youtube_auth.py` is run; no credentials = no upload button |

## Gotchas

- **A model call must have `asyncio.wait_for` around it.** httpx logs
  `200 OK` on headers, so a stalled body looks like success in the log, and its
  `timeout` is per read, not a total budget. The poll loop is inline, so a hung
  call freezes the entire bot.
- **"mimo ไม่ตอบภายใน 600 วินาที" does not mean mimo was down.** The retry
  shares one deadline, so an attempt that answers slowly *and* fails
  `validate()` leaves the second attempt only the remainder. Read the log
  before blaming the endpoint: two hedge warnings mean the first attempt came
  back and was rejected. The `%d tokens (%.0f tokens/วินาที)` line from
  `once()` is the discriminator — a healthy think runs at about 30 tokens a
  second however long it takes, and a stalled request never logs at all while
  its hedged twin does. The `HTTP Request: POST ... 200 OK` line lands ~8s
  after every mimo call (httpx logs on headers) and says nothing about health.
- **`generate()` retries until the deadline, not twice.** Until 2026-09-04 the
  loop was `for attempt in range(2)`: an attempt that failed fast burned an
  attempt rather than time, and the 08:16 auto round gave up after 172s with
  ~420s of the 600s budget still unspent, on a topic that succeeds on a plain
  retry. It now loops while `deadline - now >= MIN_ATTEMPT`, capped at 4 so a
  client that always fails fast cannot spin.
- **Only a reply that parsed as JSON is fed back to the model.** A reply that
  did not parse (the 60-character answer that started the above) is retried
  with `messages` untouched — appending garbage plus a correction turn only
  poisons the next model's context, and the small model answered that with a
  fragment missing `title`. A parsed-but-invalid reply still gets the
  append-and-correct turn, which is what that mechanism was for.
- **A truncated reply is a failure, not an answer.** `once()` reads
  `finish_reason` and raises on `"length"` or blank content, so the hedge and
  retry handle it instead of `_parse()` choking on half a JSON object. The
  reason is logged on the `ตอบใน ... วินาที` line, and both failure branches
  log `raw[:300]` — the old warning logged only the length, which is why
  nobody could say what those 60 characters were.
- **The schema retry leads with `mimo-v2.5`, not the pro model.** It inherits
  only the remainder of the shared deadline, which can be shorter than a pro
  think (measured: 257s left against a 347s worst case). The hedge still goes
  to the *other* model either way.
- **A stall is a window, and no hedge has ever rescued one.** Counted across
  the whole container log on 2026-09-08: two hedge episodes, zero rescues. On
  2026-09-07 19:02 the hedge fired at 240s and then the *primary* answered at
  268s — a healthy long think, not a save. On 2026-09-08 08:02 the primary and
  both hedges were all silent at the 600s deadline together, while unrelated
  requests half an hour either side answered in under a minute. So the answer
  to a stall is not a fourth concurrent request, which would die with the other
  three: `generate()` raises `ScriptStalled` (a `ScriptError` subclass) when
  the budget expires with nobody answering, and `make_script()` waits
  `STALL_COOLDOWN` and writes the same Topic once more. Exactly once, and only
  for a stall — a reply that failed `validate()` comes back invalid again.
- **Anything sent to Telegram goes through `say()`, which chunks it.**
  sendMessage rejects text over 4096 characters with a 400 and delivers
  *nothing*; it does not truncate. `/help` crossed the line at 4690 characters
  and went silent with only a log line to show for it (2026-09-08). `chunks()`
  splits on paragraph breaks, and `reply_markup` plus the returned
  `message_id` belong to the last piece — a keyboard on an earlier one gets
  text posted under it, and callers edit the id they were handed.
- **`/stats` and prompt priming only know about clips uploaded through the
  bot** (`/data/history.json`). Anything published by hand is invisible to
  them.

- **Pillow needs `libraqm0` from apt.** The wheel does not bundle Raqm, and
  `ImageFont.Layout.RAQM` fails *silently* without it — Thai tone marks vanish
  with only a `UserWarning`. The Dockerfile asserts `features.check('raqm')` at
  build time so this can never ship broken again.
- **Use `Waree-Bold` (`fonts-thai-tlwg`), never Noto Sans Thai.** Noto Sans
  Thai's cmap has no Latin letters or digits, so any English word inside a Thai
  sentence renders as tofu boxes; Pillow does no font fallback.
- **ffmpeg `drawtext` cannot render Thai** (no shaping). Not an escape hatch.
- **Do not downgrade `edge-tts`.** 7.0.2 gets `403` from the synthesis endpoint;
  the `Sec-MS-GEC` token scheme moves server-side. **2026-10-13 it moved again**:
  7.2.8 → `403 Invalid response status` on `wss://speech.platform.bing.com` (render
  ล้มทั้งคลิป), 7.3.1 fixes it (`Sec-MS-GEC-Version` `1-`→`2-` + new token hash;
  public API identical). Pin = 7.3.1. Check: clock skew first (`date -u` NAS vs
  container), then PyPI for a release dated the day the 403 started.
- **No `cpus:` in compose.** DSM's kernel has no CFS bandwidth control and the
  daemon refuses to create the container. `mem_limit` works fine.
- Host RAM is under pressure (swap fully consumed; whole-box OOM on
  2026-08-19), hence `mem_limit`/`cpus` in the compose file.

## Gaps

- Built and verified on the NAS but **not running**: `/volume1/shorts` must be
  created as a shared folder in DSM first, and the human must press Start on
  `@JaFixShortsBot` (a bot cannot open a chat; `sendMessage` returns "chat not
  found" until then).
- **Answered 2026-08-26:** the first upload came back `public`, so an unaudited
  project did not force it to private — the caution in ADR 0001 did not bite.
- The Shorts feed cover cannot be set through the API; `thumbnails.set` only
  affects search, the channel page and suggestions.
- The Google API-audit and OAuth-refresh-token claims behind ADR 0001 were
  never checked against Google's own docs. Confirm before building any upload.
- **English Locale: closed 2026-09-07.** Both channels are live — Thai
  `FixHarDeZ` (`@fixhardez`), English `Just Decoded It` (`@justdecodedit`) —
  with `stacks.shorts_factory.youtube_en.*` in the vault and the three
  `YOUTUBE_EN_*` names mapped in `secrets.manifest.yaml`. That mapping goes in
  **after** the vault holds the values, never before: `render_env.py` raises
  `missing vault path` and `make secrets` then fails for every stack in the
  repo, not just this one. Which channel a token actually belongs to is only
  visible by asking (`channels.list?mine=true` per Locale) — worth re-checking
  after any re-auth. The rest landed the same day:
  per-channel history/analytics/Gate, one snapshot pull per channel,
  `/retention` reading the channel off the Manifest, `/experiment` and the
  dashboard split per Locale, and the dashboard's ภาษา column. The
  upload-routing guard is credential-gated: `youtube.py` reads every setting under the Locale's own
  env prefix with no shared fallback, `deliver()` only shows the button when
  `youtube.configured(locale)` is true for that clip's locale, and
  `add_captions` tags the track from the Locale — so until `YOUTUBE_EN_*` is
  provisioned the button simply never appears on an English clip, and the
  human still uploads it by hand from `/volume1/shorts/en`.
  `storyboard.SHORTS_LAYOUT` also still describes its negative space as being
  "for Thai subtitles" — left alone in this batch.
- **English line width is self-healing since 2026-09-09.** `validate()`
  re-breaks an over-long Latin line at a word boundary (`script._rewrap()`,
  gated on the locale key `wrap_lines`) instead of spending a model round trip
  on it, and reports every card's slips in one message rather than the first
  one it finds. Thai is deliberately excluded — no word boundaries. The only
  thing the model is still asked to fix is a card whose *total* on-screen text
  exceeds 4 x 24 characters.
- An expired park now says the queued English half goes with it
  (`drop_parked()`), and `render_parked()` hands `PARK_KEYBOARD` back on every
  refusal — `on_footage()` decides about the button from a mode read taken
  before its own sendMessage.
- **Uploads now self-declare synthetic media (2026-09-21).** `youtube.metadata()`
  never sent YouTube's AI-disclosure flag, so YouTube auto-detected the TTS
  voice/generated footage and slapped its own "AI label" notice on the clip
  after upload. Fixed by adding `"containsSyntheticMedia": True` to the
  `status` object in `metadata()` (`part=snippet,status` already covers it —
  no new API scope). Test `test_metadata_strips_hashes_into_tags` extended to
  assert the field. **Not committed/deployed yet** — only affects future
  uploads; clips already live keep whatever label YouTube auto-applied
  (fix those manually in YouTube Studio if it matters).
- **Review has a clock since 2026-09-22 (`REVIEW_LIFETIME_HOURS`, default 6).**
  Every other wait in the bot ages out — `parked` at 24h, `clip_wait` at 72h,
  `auto_pick` on a deadline — and review was the one that never did. Because
  the unattended trends round only fires from `mode == "idle"`
  (`main.py`, the `owed` branch), one Script nobody answered silenced *every*
  channel's schedule indefinitely, with no error line anywhere: the branch is
  simply skipped. `state.py` now has `REVIEW_LIFETIME`, `to_review()`,
  `review_expired()` and `stamp_review()`; `review_at` joined `IDLE_FIELDS`,
  and `_aged_out()` takes a `key=` because review *is* the live state, not a
  sub-record. The stamp lives in the transition, not at the three call sites,
  for the reason `state.py`'s own docstring gives — and
  `test_every_entrance_to_review_starts_the_clock` reads `main.py` with spaces
  stripped, so `mode="review"` or `mode = "review"` written anywhere turns the
  suite red. On expiry the sweep (next to the other two, so the freed slot
  fires on the *next* tick) clears state before the notice goes out, records
  the clip `abandoned`, retires the old buttons and says why in chat —
  including that the storyboard wait survives, since `to_idle()` does not touch
  `clip_wait` and that record carries its own copy of everything. An unstamped
  review never expires (no guessing an age); `stamp_review()` at startup closes
  that window. **Deliberately not fixed: 📋.** Making the storyboard button go
  idle was the tempting one-line fix and it is wrong — `main.py:46` says 📋
  "Changes nothing about the Clip" on purpose, 🎨 parks because that clip cannot
  be rendered any other way while 📋 leaves 🎬 Pexels available, and it would
  not close the class anyway (a human who taps nothing still silences the bot).

## 2026-10-15 — Shop Flow Studio implementation (local branch)

Implemented persistent Shop product/plan/media/render API and Creator Studio UI, manual Google Flow prompt/reference export and scene import/acceptance, durable worker leases and ownership fencing, immutable render snapshots, bounded FFmpeg operations, destination-specific closings, real video composition and shared legacy render lock. Added private API/worker Compose services and authenticated nginx routing; scoped automation token added through SOPS tooling. HTML Thai visual user guide requested and linked from README/usage guide.

Review: final cross-module review PASS with no Critical/Important findings. Focused current Shop tests: 63 passed, 1 skipped (local Raqm/font dependency), one existing Starlette warning. nginx syntax and make check passed. Docker image build and container render regression still in progress. Browser visual validation unavailable; real Flow video and live providers not verified. No implementation commit, push, NAS deployment, or live n8n activation. Worktree `/private/tmp/shorts-flow-studio`, branch `codex/shorts-flow-studio`; original design commit `ec2eb27`.

### Verification follow-up — 2026-10-15

Full production-dependency container regression: **408 passed, 2 skipped, 1 deselected**, exit 0. The two repository-wiring tests skip in source-only mounts and passed locally. The live TTS integration test was deliberately excluded; no real provider calls or secrets were mounted. HTTP → durable worker → real FFmpeg → restart → MP4/caption download → approval integration passed. Synthetic output: `/private/tmp/shop-flow-artifacts/shop-flow-synthetic.mp4` (246,587 bytes; synthetic image/audio, not a real product demo). `make check` passed using the main checkout venv.

Thai standalone HTML guide completed at `docs/shop-flow-studio-guide.html`: six steps, role diagram, illustrative mockups, example, exact limits, troubleshooting/checklist, offline and print CSS. README and Markdown guide link to it. HTML anchors/local links validated; browser visual inspection unavailable. Current Flow help sources checked 15 Oct 2026. Final application review PASS; no Critical/Important findings. No production deploy, live n8n activation, or live Flow/provider acceptance. Implementation remains uncommitted in task worktree.

Guide review follow-up: explicitly documented save → validate → reapprove after changing crop/contain, source or reference, before accepting all scenes again. Final image rebuild passed.

## 2026-10-15 - Task closed at user request

Implementation and Thai HTML guide completed locally in `/private/tmp/shorts-flow-studio`, branch `codex/shorts-flow-studio`. Implementation remains UNCOMMITTED; no merge, push, NAS deployment, or live n8n import/activation. HEAD remains design commit `ec2eb27`. Main checkout memory includes this handoff so the next session can find the implementation.

Verification: Docker regression 408 passed, 2 repository wiring tests skipped (passed separately locally), 1 live TTS test deselected. Image build, make check, and final code review passed; no Critical/Important findings. HTML anchors/local links and save/validate/reapprove instructions checked. Browser visual inspection and real Flow/provider acceptance remain unverified.

Next session: resume existing worktree, review/commit full changes, configure public URL and automation credentials, import inactive n8n workflow, deploy through scripts/deploy.sh when requested, and validate a real Flow clip end-to-end on NAS before production acceptance. Local tests do not imply deployment.

Completed Shop API/UI/worker, motion scene import/approval/render/recovery and illustrated Thai guide: `/private/tmp/shorts-flow-studio/shorts-factory/docs/shop-flow-studio-guide.html`.

## 2026-10-15 - Release authorized

User explicitly requested commit to main, push, and deploy. Reopening release work. Preserve prior closure entries as history; current deployment outcome will be recorded after verification. Shop public URL now resolves from vault-managed deployment configuration using the existing Creator Studio external origin. No secrets in workflow JSON.

## 2026-10-15 - Main pushed and NAS deployment completed

Implementation commit `baa021f` fast-forwarded into main and pushed to origin/main (HTTP/2 transport failed once; retry over HTTP/1.1 succeeded). `scripts/deploy.sh -s shorts-factory -y` completed; local deploy ref points at baa021f. Existing data volumes retained. Shop API/worker, legacy bot, dashboard, and nginx all running with restart count 0. Public HTTPS /shop returned 200 with valid authentication; anonymous /shop returned 401. From the real n8n container, Shop page, job list and automation pending all returned 200; pending queue empty.

Deployment uncovered a stale gitignored nginx/.htpasswd (both username and password differed from vault). Backed up the old file locally, regenerated bcrypt from the authoritative vault dashboard credentials, verified, and redeployed through the standard script. No secrets committed. SHOP_PUBLIC_URL is vault-managed and uses the existing Creator Studio external origin.

Live n8n workflow `4uYGddwteUuqsb6j` (Shop Flow Studio) imported via public API with bound encrypted httpCustomAuth credential and all timeout/retention/timezone settings preserved; activated. n8n service was not restarted. Portable workflow JSON deliberately contains no instance-specific credential ID. Generic import helper only preserves executionOrder; documented restoration of the other settings and credential binding.

Release regression: 408 passed, 2 repository-wiring skips covered by 2 passing local tests, 1 live TTS deselection. Browser visual acceptance and a real Flow clip with live TTS remain untested; synthetic HTTP/worker/render/restart/download integration passed. No test Telegram messages or automatic publishing performed. Prior closed/uncommitted/inactive entries above describe earlier states and are superseded by this release entry.

Scheduler verification: successful GET /shop/automation/pending requests increased from 2 to 3 while no additional smoke requests were sent, with workflow active and queue empty. Worker logs contained no traceback. Successful executions are not retained by configured policy, so an empty executions list is expected. Real Flow/video/TTS production acceptance still remains.

## 2026-10-15 - Expanded end-to-end Affiliate HTML guideline

User requested instructions starting inside Shopee Affiliate and ending at publication. Expanded `docs/shop-flow-studio-guide.html` to 12 ordered steps: account readiness, product shortlist/store/variant/stock/current commission checks, media rights and campaign eligibility, affiliate-link creation and product brief, all six existing Shop/Flow production steps, detailed Shopee Video product attachment/publishing, and post-publication verification/report tracking. Added separate Facebook/YouTube paths, illustrative product-selection/posting mockups, reusable brief/caption/log templates and expanded checklist. README and Markdown guide point to the expanded scope.

Primary Shopee Help and YouTube Help sources checked and linked near claims. Explicitly distinguishes ordinary commissions from Mission/free-sample requirements; referenced Mission excludes AI, and real-footage mode still uses synthesized narration, so no eligibility guarantee. Menu positions vary by account/app version; no current UI screenshots or Shopee account access claimed. Rates, payout timing, and campaign deadlines are not hardcoded.

Verification: HTML/SVG nesting, unique IDs, all internal/local links, steps exactly 1-12, zero remote assets, and git diff --check passed. No runtime code changed; no runtime tests rerun. Browser visual inspection unavailable. This documentation change does not post products or change n8n/services; runtime remains the previously verified release. Published as commit `898c7ea` on main and pushed to origin/main. Standard deploy.sh upload-only completed successfully (16s); no services restarted and n8n unchanged.

## 2026-10-15 - Final closure: Affiliate guideline

User closed the task. Expanded 12-step HTML guide published in `898c7ea`; publication record pushed in `d9cc8e9`. Main and origin/main verified aligned before closure. NAS upload-only completed successfully; runtime and n8n were not restarted or changed by the documentation release. HTML structure, step order, links and offline assets verified; browser visual inspection and real-product/live-TTS acceptance remain unverified. No remaining requested documentation work. Existing untracked `.agents/` left untouched.
