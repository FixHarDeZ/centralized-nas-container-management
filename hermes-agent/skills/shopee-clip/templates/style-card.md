# Fixed style card — append to EVERY clip prompt (the "looks like a series" layer)

> **Text-free since 2026-11-16.** The block used to describe caption fonts, a caption position, "EN labels per
> beat" and `Link below!`. It sat in the same prompt as "ON-SCREEN TEXT: NONE", and on hatari-s14m1 shot 2 Flow
> drew exactly those: pastel rounded pills in the top half (`EASY ADJUST`, `3 LEVELS`, `LINK BELOW!`). A prompt
> sent to Flow names NO caption, label, pill, font or CTA wording anywhere. EN pills, Thai subs and the CTA are
> added in post by `scripts/post_presenter.py`; their look is in `references/presenter-graphics.md`.

Purpose: keep the feed visually consistent across products so clips read as one channel. Copy the block below
into step 7's prompt, AFTER the beat list and BEFORE the voiceover line, unchanged. One exception — a dark/night
set approved on the board: reword ONLY the first line's lighting clause to name the scene's real light source
(e.g. `โทนภาพกลางคืน — ห้องมืดสนิท แสงหลักมาจากแผง LED ของสินค้าเอง`), because `โทนภาพสว่างสดใส แสงนุ่ม` makes
the model light a blackout scene and kills the premise; the other four lines and the block's position stay
verbatim. Before `pack` or a submit,
check the finished `shot<K>.txt`: apart from the "ON-SCREEN TEXT: NONE" block it must not contain the words
caption, label, pill, ป้าย, font, ฟอนต์, subtitle or `Link below`.

Scanning it: cut the block out from `ON-SCREEN TEXT: NONE` through the end of the `ห้ามมีตัวอักษรใดๆ … ทีหลังเอง`
line before grepping — the block itself contains `ป้าย`, so scanning the raw file always false-positives on it.
Match that end marker EXACTLY: the line reads `…จะใส่ทีหลังเอง` (`ที`, not `ที่`). A mistyped marker leaves the
block uncut, and the scan then reports the block's own `ป้าย` / `label` / `subtitle` — which reads as a failing
prompt when the CUT is what failed, so assert the block was actually removed before trusting any hit.
A hit in the product prose (`a green-and-white label printed …`) is still a hit: the gate is word-based, not
intent-based, so reword the prose (`the green-and-white printed front reading …`) instead of exempting it.
The scan matches SUBSTRINGS, not words: an innocent word containing a banned token still hits (`spills` ⊃
`pill`), so reword the sentence (`water flows out of …`) rather than assuming a word boundary.
Two words is the whole fix; do not shorten or drop the ON-SCREEN block to make the scan pass.

## The block (Thai, ready to paste)

```
การ์ดสไตล์ (ใช้คงที่ทุกคลิป ห้ามเปลี่ยน):
- โทนภาพสว่างสดใส แสงนุ่ม — ฉาก พื้นหลัง และแสง เหมือนกันทุกช็อตของคลิปเดียวกัน
- จังหวะคลิป: เปิดด้วยท่าดึงสายตา (0-2 วิ) → โชว์จุดเด่น 1-2 ข้อ → จบด้วยถือสินค้าโชว์เข้ากล้อง + ยิ้ม
- ภาพทั้งคลิปสะอาด ไม่มีตัวอักษรหรือกราฟิกใดๆ ซ้อนบนภาพ (ตัวหนังสือที่พิมพ์อยู่บนตัวสินค้าเองไม่นับ)
- ห้ามมีในภาพ: ราคา, สกุลเงิน, % ส่วนลด, คูปอง, บาร์โค้ด, โลโก้ร้าน, ชื่อร้าน — QR ที่พิมพ์มากับตัวสินค้าเอง (เช่น บนแถบ key-card ของกล่องเกม) ไม่นับเป็นข้อห้าม
- ผู้บรรยาย: พูดเป็นกันเอง ไม่ hard-sell ไม่ตะโกน
```

## The 📦 block (product only, no person; since 2026-12-19)

Fix: «ขอแบบอลังกว่าเดิม». A 📦 prompt gets this block INSTEAD of the one above (`shotbuild.py` picks it by mode): the block
above asks for soft light, a smile and the product held up to the camera. The stage itself is the spec's `set`
(`references/product-mode.md` → The show).

```
การ์ดสไตล์ภาพสินค้าล้วน (ใช้คงที่ทุกคลิปแบบนี้ ห้ามเปลี่ยน):
- Look: a big-brand product commercial, rich saturated colour, high contrast, crisp detail, clean frame with nothing overlaid on the picture.
- Light is the show: a two-tone rim light hugs both edges of the product, a bright light sweep crosses its surface on every camera move, thin light streaks and fine sparkles drift behind and beside it.
- Camera: one smooth flow that keeps moving from wide to close; the last beat is the brightest hero view, the product large in the frame.
- The product is the only subject: sharp, steady in its place, true to its real colours and printing, its front face toward the camera and readable in every beat.
- ภาพทั้งคลิปสะอาด ไม่มีตัวอักษรหรือกราฟิกใดๆ ซ้อนบนภาพ (ตัวหนังสือที่พิมพ์อยู่บนตัวสินค้าเองไม่นับ)
- ห้ามมีในภาพ: ราคา, สกุลเงิน, % ส่วนลด, คูปอง, บาร์โค้ด, โลโก้ร้าน, ชื่อร้าน — QR ที่พิมพ์มากับตัวสินค้าเองไม่นับเป็นข้อห้าม
```

## The home-review block (🧑 recipe rc-9 only; since 2026-12-30)

Fix sent another maker's UGC prompt («ปรับเอาแบบเขามาใช้กับของเรา … ปรับให้เข้ากับระบบเรา»). What made that look is the light, the place and the
hand-held camera, so only those lines differ; the no-text / no-price / narrator lines are the ones above. `shotbuild.py` takes it when the
board is stamped rc-9 (never by hand), and its `Visual style:` line replaces the "Bright, fun social media aesthetic" one, which pulls to
an ad. Positive wording only: naming the ad / the studio draws it, and the word phone draws one in her hand. What she does with
the product stands in the actions only, where the gates read it.

```
การ์ดสไตล์รีวิวถ่ายเอง (ใช้คงที่ทุกคลิปแบบนี้ ห้ามเปลี่ยน):
- โทนภาพแบบวิดีโอที่ถ่ายเองในชีวิตประจำวัน แสงธรรมชาติของที่นั้น สีตามจริง — ฉาก พื้นหลัง และแสง เหมือนกันทุกช็อตของคลิปเดียวกัน
- Camera feel: light, natural hand-held sway through the whole clip, also while the camera moves closer; the product stays sharp and fully in frame.
- จังหวะคลิป: สินค้าอยู่ในภาพตั้งแต่เฟรมแรก → โชว์จุดเด่น 1-2 ข้อในชีวิตประจำวัน → จบด้วยถือสินค้าโชว์เข้ากล้อง + ยิ้ม
- ภาพทั้งคลิปสะอาด ไม่มีตัวอักษรหรือกราฟิกใดๆ ซ้อนบนภาพ (ตัวหนังสือที่พิมพ์อยู่บนตัวสินค้าเองไม่นับ)
- ห้ามมีในภาพ: ราคา, สกุลเงิน, % ส่วนลด, คูปอง, บาร์โค้ด, โลโก้ร้าน, ชื่อร้าน — QR ที่พิมพ์มากับตัวสินค้าเอง (เช่น บนแถบ key-card ของกล่องเกม) ไม่นับเป็นข้อห้าม
- ผู้บรรยาย: พูดเป็นกันเอง ไม่ hard-sell ไม่ตะโกน
Visual style: Everyday home-video look, natural light of the place, true-to-life colours, a lived-in and tidy real place, clean frame with nothing overlaid on the picture, consistent with the product references. Same room, backdrop and lighting in every shot of the clip.
```

Notes
- **No shop watermark — Fix's standing call (2026-10-26):** never put a shop name,
  wordmark or "ร้าน" label on screen in any clip, and never ask him for the shop
  name. (The `IMMERZIV` mark on his ad graphic is not a watermark slot.)
- Never put a Baht figure, a discount %, or a crossed-out price in this card —
  the no-price HARD RULE covers on-screen text, not only the voiceover.
- The card is style, not product: product-specific lines (model, region, feature)
  stay in the beat list above it.
