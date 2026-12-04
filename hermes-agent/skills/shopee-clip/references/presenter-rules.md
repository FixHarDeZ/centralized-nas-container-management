# Presenter clip rules: graphics, post-production, per-shot review

> Moved intact from the retired `flow-shopee-clips` SKILL.md on 2026-11-10. Script paths here mean
> `/opt/data/skills/shopee-clip/scripts/` (Flow browser helpers: `/opt/data/skills/flow-driver/scripts/`).
> Orders come only from Telegram now; the n8n intake route is off. Shot state lives in `clipjob.py`, not shotboard/n8n.
> Runtime paths (outside the skill dirs, which every sync overwrites): `/opt/data/clips/logs/` = `/opt/data/clips/logs/` (clip-log, delivery-log, perf-log);
> `/opt/data/clips/flow-state/<project-id>.json` (Flow project: known edit ids, roster, last character) = `/opt/data/clips/flow-state/`.

## Presenter graphics v2 is mandatory on presenter clips (see references/presenter-graphics-lessons.md)


## Presenter post-production = DEFAULT (run gate: read `report.json` and every `FLAG:` line before any send — see `references/presenter-post.md` → Run gate) (Fix อนุมัติ 2026-11-05: *"รีวิวแล้วเอาตามนี้เลย"*)
- **Multi-scene presenter clip = post_presenter.py is the ONLY delivered build.** The ffmpeg xfade snippet in the assembly mechanics is for the pre-review check only; a plain stitch ships without Thai subs or EN pills, which Fix treats as a missed step. Feed the raw scenes (in order) to `post_presenter.py` with a plan.json (absolute or workdir-relative paths), then verify the `out.mp4` it writes (not the xfade file) with `verify-clip.py` and a 3-frame vision sheet (subs readable, pill text, no price).
- **ทุกคลิป presenter (และ preset อื่นที่ gen ใน Flow): วาง prompt block "ON-SCREEN TEXT: NONE" จาก `references/presenter-post.md` ลงทุก scene แทนคำสั่ง caption/ป้ายเดิม → Flow gen แบบไม่มีตัวหนังสือ → ประกอบด้วย `scripts/post_presenter.py`** (ป้าย EN + ซับไทยจับเวลาจากเสียงพากย์ Flow ด้วย whisper small + บทเป็น initial_prompt, ตัดเฟรมค้างหัว, xfade, whoosh, master, encode FB-safe). กฎ caption เดิมใน style card/templates (ให้ Flow วาดป้าย EN เอง) ถูกแทนที่ด้วยข้อนี้ — ป้าย EN ≤2 คำ/beat, CTA `Link below!` เฉพาะ scene สุดท้าย ยังบังคับเหมือนเดิมแต่เราใส่เองใน plan.json. frame check เพิ่ม: ถ้า Flow ยังแอบใส่ตัวหนังสือ = defect → gen scene นั้นใหม่ (ตาม review gate)
- **ซับไทย (ทั้ง presenter + gameplay) = Itim 48 เหลืองพาสเทล ขอบน้ำตาลเข้ม ไม่มีกล่อง (`BorderStyle=1`)** — ฟิกปฏิเสธกล่องดำตัวขาว เพราะไม่น่ารักและบังสินค้า; ห้ามกลับไปใช้ `BorderStyle=3`. burn ด้วย `ass=…:shaping=complex` เสมอ (ไม่งั้นวรรณยุกต์ซ้อนสระบนพัง). จะเปลี่ยน look ซับ/ป้าย: render variant ลงเฟรมจริงที่ไม่มีตัวหนังสือ → แผ่นเทียบส่ง Telegram → `clarify` ปุ่ม (สูตรใน `references/presenter-post.md` → Changing the subtitle look)
- **บทพากย์ต้องยาวพอเต็มฉาก ไม่งั้น Flow พูดซ้ำเอง (เจอ 2026-11-06 ทั้ง 2 ฉากของคลิปตู้เสื้อเด็ก KENZZO):** 10 วิ ต้องมีบท ~30–38 พยางค์ (พูดจริง ≥70% ของความยาวฉาก) + ต่อท้ายบรรทัด Audio ด้วย `พูดตามนี้ทุกคำ ไม่เพิ่ม ไม่ตัด ห้ามพูดประโยคใดซ้ำสอง พูดจบแล้วเงียบจนจบคลิป` ทุกครั้ง — และ **ห้ามเชื่อ CER ของ `post_presenter.py` ว่าฉากสะอาด** (initial_prompt กลบการพูดซ้ำ: ฉาก 1 รายงาน CER 0.0 ทั้งที่ซ้ำทั้งประโยค) ให้รัน `scripts/detect_repeats.py <scene_raw.mp4> --script <prompt> --cut <scene_cut.mp4>` บนเสียงดิบทุกฉากก่อนต่อคลิป — invoke it as `uv run --with numpy --with faster-whisper --with av python /opt/data/skills/shopee-clip/scripts/detect_repeats.py …`: bare `python3` has no `numpy`, and do NOT add `-I` (isolated mode drops the script's own directory from `sys.path`, so its sibling `heavylock` import dies — `-I` is only for `flow_upload_ref.py`, which imports nothing local) (unprompted word-level ASR หาคำซ้ำติดกัน แล้วตัดให้เอง 0 เครดิต exit 3 = ตัดแล้ว → ใช้ไฟล์ cut ต่อ และบอกคำ/วินาทีที่ตัดใน delivery) — บทยาวพอ (33 พยางค์) ก็ยังเจอซ้ำได้ จึงเป็น gate บังคับทุกฉาก ไม่ใช่แค่ตอนสงสัย — รายละเอียดใน `references/presenter-graphics.md` → 0a, กับดัก PyAV ใน `references/presenter-post.md` → Looped voiceover
- รัน whisper ทีละงานเท่านั้น (RAM NAS น้อย — OOM 2026-11-05). ปก: โปสเตอร์ `scripts/make_poster_cover.py` ตาม `references/poster-cover.md` (ภาพจากช็อตดิบก่อนเผาซับ/pill)
- **plan.json `model`: `auto` = small first, escalates to medium only when small's CER > 0.35** — a run that
  KEEPS small just under the line aligns noisily (short phrases dropped, extra phantom `Flow said` flags).
  When the flags look worse than the clip does and the run line says `model=small`, set `"model": "medium"`
  and re-run; the cost is one longer whisper pass, the gain is a settled alignment.


## Multi-scene review gate — show EVERY scene to Fix BEFORE stitching (his standing rule, 2026-10-27)
> **SUPERSEDED 2026-11-10 (mechanics only):** send each shot for review with `clipjob.py ready` (sends the clip + ✅/🔁
> keyboard) and record taps with `clipjob.py decide`. Do not hand-send `scene<N>_review`. The rule itself, the
> overlap and the defect classes below still hold.
- His exact ask: *"บางคลิปต้องการการ gen ใหม่ ต้องส่งให้ผม review ทุกคลิปก่อนที่จะนำมารวมให้ผมเสมอ"* — so for any clip longer than one generation: generate scene(s) → **send EACH raw scene clip to Fix through `scripts/send_clip.py` (one message per scene, `label` = `scene<N>_review`, same `ok` + `message_id` + byte-size assertion as a final delivery — never a bare `MEDIA:` line, which can leave the attachment behind while reporting success) → STOP and wait** → stitch only after he approves → deliver the final assembled clip. Never hand him an assembled clip whose scenes he has not seen.
- **Send scene 1 for review WHILE scene 2 is still rendering.** The render is the long pole and a review message costs nothing, so overlap them: submit scene 2 (start-frame chained from scene 1's last frame), then send scene 1's clip plus its frame-check verdict immediately — by the time he answers, scene 2 is usually already downloadable. The gate stays intact (nothing is stitched before his OK) and the wall clock drops by most of one render. **Exception — do NOT chain scene N+1 while scene N already carries a defect you found yourself:** if your own pre-review frame check of scene 1 came back with reportable defects (wrong on-screen spec, drifted product), a chained scene 2 is built on a scene he is likely to reject, and both renders are then spent. Send scene 1 alone with the findings and the one-line choice (ผ่าน / gen ใหม่), chain only after he approves — the extra wall clock is cheaper than a discarded render, and that trade-off is one sentence in the delivery, never silence.
- **A scene that carries a zero-credit-repairable defect (a looped phrase): ask with `clarify` buttons (cut it / keep it / re-gen with the credit cost in the text).** If he does not answer, apply the zero-spend repair (the cut) and stitch. Name the repair in the delivery and offer the re-gen as his call. An unanswered defect question must never stall the run or spend credits.
- If he rejects a scene, re-gen ONLY that scene (keep the accepted ones), send the replacement for review again; stitch after his OK. State in each review message which scene number it is and what the fix was.
- This overrides "run end-to-end without per-step confirmation" for multi-scene orders — the review gate IS the confirmation he wants.
- **Defect classes seen on 2026-10-27 (Zelda run, both scenes rejected) and the prompt fix for each:**
  - **จอยซ้อน / duplicated controllers** — the model spawns a second overlapping Joy-Con pair. Fix: state the controller count explicitly, e.g. *"exactly one pair of Joy-Cons attached to the console — no duplicate, overlapping or floating controllers anywhere in frame"*, and vision-check a frame at the controller beat before you send the scene for review.
  - **State teleport (ของโผล่กลับมาเอง)** — console is pulled out of its dock, then reappears seated in the dock with no action. Fix: forbid the prop's return — *"once the console leaves the dock the dock never appears again; camera stays on the console in hand"* — and prefer making the removal the scene's last beat so there is no later frame where the dock can creep back in.
  - **Missed actions while look, voiceover and product all pass** — the closing prop never gets placed and/or the closing pose never happens, because the model bundles several states into one sentence and executes a subset. Fix: rewrite the regen's `Sequence of actions` as explicit ORDERED numbered actions, one visible action each, with the END STATE as its own line (`ALL FIVE slots are used — 4 lids in slots 1-4 + the cutting board in slot 5; nothing left on the counter`) and the CTA pose as its own final numbered action (`she winks AND points straight down, holding the pose until the clip ends`), prefaced by `do them IN ORDER — every numbered action must actually happen on camera`. Do NOT fix it by adding emphasis to the bundled sentence: the skip comes from the bundling, and a re-gen of the same sentence reproduces the miss at another beat.
- Same gate applies to the pixel checks: a scene that fails your own frame sampling gets re-gen'd BEFORE it reaches Fix, so what he reviews is only ever gen-correct material (he is reviewing continuity/meaning, not policing crashes).



## A shot that comes back with a defect Fix names on it ("ช่วงวิ X-Y เพี้ยน ตัดออก")

Repair the take: do not re-gen it, and do not delete those seconds — removing them cuts the voiceover mid-sentence,
and the subtitles, the approved length and the board total go with it. Freeze-cover the range instead: same audio,
same duration, 0 credits. That is the shape every "ตัดเฟรมนี้ออก" order takes.

1. **Find the real range in ONE vision call.** Build a labelled sheet spanning the range he named plus ≥0.5 s of
   margin on each side — ~0.2 s steps inside the range, coarser outside, continuing out to the first stretch that is
   plainly clean — and ask for a per-tile "ปกติ / เพี้ยน" verdict in a single read. His range is a perception, not a
   measurement: the warp usually runs past it at one edge, and one wide sheet beats three edge probes, which are
   vision calls the post frame sheet and the cover still need.
2. **The freeze source is the first clean frame AT the resume time**, not a sharper frame from before the cut: the
   seam then continues from an identical image. An earlier source makes time run backwards at the resume (a
   stutter), and a source from another shot scale turns a held close-up into a jump cut — a defect inside one shot
   gets covered from that same shot.
3. **One ffmpeg pass**: `[0,t0)` + the source frame looped for `t1−t0` + `[t1,end)`, audio `-c:a copy`,
   `-pix_fmt yuv420p -profile:v high -level 4.0`, source fps. `trim` snaps to frame boundaries, so the freeze
   starts one frame early — correct, not a bug.
4. **Prove the seam with pixels, not an eye pass**: mean |Δ| between the last freeze frame and the first resumed
   frame ≈ encoder noise (< 2) and the frame mid-freeze ≈ its source (~0); a seam above ~10 means the source is
   not the resume frame.
5. **`clipjob.py ready` runs on the REPAIRED file**, never the one Fix sent: a 📝 file is his review, so `ready`
   auto-approves — the approved artifact has to be the file that ships, and its repeat/link gates then read the
   repaired timeline.
   **Exception — a revision of a DELIVERED clip:** after `clipjob.py reopen` the shot state stays `approved`, so
   `ready` REFUSES (`not submitted`). Rerun the gates by hand on the repaired file (`detect_repeats.py … --script
   shotK.txt` must exit 0, `ctarule.py shotK.txt`, ffprobe has audio), record the rerun in a `note`, then go
   straight to `deliver` — it re-checks the rest (verify-clip, flags, hashtags). A cover whose hero frame sits
   BEFORE the cut point is unchanged: reuse it as-is, no new cover pass.
6. Only when word-level ASR shows NO speech inside the range could the seconds be dropped instead, but that
   shortens the clip against the board's approved total — freeze-cover stays the default. Name the repair (range,
   source frame, "เสียง/ความยาวเดิม") in `deliver --notes`.

### A repeat IN THE VOICEOVER (Fix: "พูดซ้ำ 2 รอบ") — CUT; freeze-cover cannot help
Freeze-cover keeps the sound, so it repairs visual defects only. A duplicated phrase is repaired by CUTTING
(trim + concat, 0 credits) — the same shape `detect_repeats` applies when it fires — and a cut Fix names is
never a re-gen.
1. **Prove the repeat with word-level ASR on an ISOLATED window of the range he names** before trusting any
   "clean" verdict: a full-pass ASR collapses the second utterance into the first, so `detect_repeats` exits 0
   on a real repeat. Two models (small + medium) agreeing on the same windowed read settles it; his ears already
   did — the window read sizes the cut, it does not re-litigate the defect.
2. **Cut bounds come from an energy probe (10 ms RMS windows), never from ASR word timestamps** — ASR boundaries
   jitter ~0.15 s and place tokens inside measured silence. Probe both edges of the repeat and cut at the
   silence-gap MIDPOINTS so no syllable clips; encode FB-safe (`-pix_fmt yuv420p -profile:v high -level 4.0`,
   faststart). A two-segment cut = two `-ss`/`-to` segment encodes + the concat demuxer — a one-graph
   `trim`+`concat` needs a `split` filter first, since one output pad cannot feed two trims.
3. **Never put `afade=t=out` on a concat output unless the fade ends exactly at EOF** — an out-fade silences
   everything AFTER `st+d`, so a mid-clip seam fade wiped the clip's whole tail (the closing line with it) and the
   damage read as a missing ASR phrase. A seam that sits inside measured silence needs no fade at all.
4. **A cut seam makes whisper hallucinate script tokens across the gap** (`Flow said '…' not in script` flags).
   Settle them from the energy probe or a +30 dB boost transcription of the region — speech sits near −12 dB,
   a reverb tail near −30 dB, real silence lower; no audible word = clear the flag with the measurement stated
   in the ack value and `deliver --notes`, never as Fix's call.
5. **A mid-clip cut shifts EVERYTHING after it**: re-run fx (punch windows move), post (pill/sub times re-measure
   themselves) and gfx against the NEW timeline — every gfx time comes from the fresh `report.json`.
6. Name the range, seconds removed and the new total against the board total in `deliver --notes`; report the
   shortened clip honestly — never re-cut it back to the planned length and never re-ask.

### A price / promo sign — or ANY stray glyphs Flow drew into the SET — repair the raw shot, 0 credits
The ON-SCREEN TEXT block bans our text, but Flow still paints set dressing that carries digits (a red sale tag on a
shop wall, a menu board, a rack card). A number that reads as a price breaks the no-price hard rule on screen, so it
cannot ship — and it is not a re-gen: everything around it is background, so the repair is free.
0. **Settle WHAT the glyphs sit on before repairing anything.** The `ready` text gate's note asserts "Flow วาดเอง"
   by default, but in a shelf, retail or tabletop scene the flagged span is usually print on a PROP — book covers,
   box faces, magazine spines — which the style card already allows and which a delogo or freeze would damage.
   Free OCR gives the bboxes; ONE vision read of a crop of the flagged y-band at two times, asking "printed on an
   object, or floating over the floor/wall with no object behind it?", decides it. On an object → no repair, note
   the false positive in `deliver --notes`. Floating → repair per the steps below.
1. **Find it with OCR on FULL frames of the raw shot, not from the frame sheet.** `ffmpeg -ss T -i shotK_cut.mp4
   -frames:v 1` over a few times, RapidOCR on each — free, and it reports the digits verbatim. A frame-sheet read
   over-reports "price sign" on any number it happens to see and misses one sitting at the frame edge. When OCR and
   vision disagree about whether the object is a price, ONE zoom read of that crop settles it.
2. **Repair `shotK_cut.mp4` BEFORE `presenter_fx`, never the render.** `punch` re-frames, so a rect measured on
   `scene_fx` / `out` is not the rect on the source — and patching after post forces the whole fx → post (whisper) →
   gfx chain to re-run anyway. Patch the source once and the chain runs on clean pixels.
3. **`delogo` cannot touch the frame border** — `Logo area is outside of the frame` writes nothing at all. A sign at
   the very edge needs `x=1`, which leaves a few residual pixels; the verdict is OCR after the repair (no digit
   readable), never a zero-red-pixel count.
3b. **When the glyphs touch the frame border (`delogo` refuses them) and they sit on a plain wall, paint them out
   with per-column vertical interpolation — but only after proving the camera is STATIC there.** Decode the shot to a
   frame sequence, take the bbox from OCR on a full frame (free, exact), and find the scene's cut frame by
   frame-to-frame mean |Δ| (a static run reads under ~3/255, a cut reads tens): a fixed rect smeared over a moving
   camera is a worse defect than the glyphs, and painting past the cut paints over the next scene. Require the guard
   rows just above and below the bbox to be clean background across the whole rect, blend each column between those
   two rows for every frame up to the cut, re-encode with the original audio, then close with OCR on the repaired
   frames plus one before/after read. No digits at all means no price — an arbitrary hallucinated word is still a
   breach of the ON-SCREEN TEXT ban, so the same repair covers it.
4. Judge the patch from a FULL-SIZE tile: a magnified zoom tile reports "smear / discoloured" on any out-of-focus
   background even when the patch has no seam. Settle it with pixels instead — border gradient against a same-size
   control region, local texture energy against that control, then one before/after comparison read.
5. Re-run the whole chain, re-verify on the frame sheet, and name the repair (rect, method, "0 เครดิต") in
   `deliver --notes`, offering a paid regen as his call.

## Lessons from the 2026-11-08 Pureen run → `references/pureen-run-lessons.md`
Narrow-layout, two-scene presenter lessons. Read it when a run comes up at ~800 px or chains two presenter scenes.

## Presenter prompt style (moved from house-rules.md 2026-11-12)
- **ห้ามใส่ "คำอธิบาย/สไตล์บรรยาย น่ารักๆ" ในพรอมป์ผู้บรรยาย (Fix สั่ง 2026-11-05: *"ปรับใหม่ กรณี gen แบบ presenter ไม่ต้องมีคำอธิบายน่ารักๆในคลิปแล้ว เพราะ Flow ชอบแหกกฏใส่มาให้ แล้วภาษาไทยเพี้ยนตลอด เอาออกไปเลยดีกว่า"*)** = ตัดออกหมด: `Audio (Cute and cheerful female voice in Thai)` → `Audio (Thai voiceover)`, `เสียงพากย์ไทยหญิงน่ารักน้ำเสียงสดใส`, `ผู้บรรยาย: พรีเซนเตอร์หญิงน่ารัก ยิ้มเก่ง` — เหลือแค่ประโยคพูดจริง + ป้าย EN สั้นตาม beat. เหตุผล: บรรทัดพวกนี้คือสิ่งที่ Flow เอาไปเขียนเป็นข้อความไทยบนจอแล้วเพี้ยนทุกครั้ง (เจอซ้ำ 2026-11-05 ทั้งรอบ skit และ presenter) — template แก้แล้วใน `templates/clip-prompt.md` + `templates/style-card.md` + `templates/styles.md`
- **เสื้อผ้า/สินค้าที่ใส่ = พรีเซนเตอร์ต้องใส่เองในเฟรม และต้องสู้กับชุดใน character chip (แฟชั่น 🧑):** เมื่อสินค้าคือเสื้อผ้า พรอมป์ต้องสั่งให้เธอใส่สินค้าตัวนั้นแทนชุดประจำตัวของ chip (`wearing the attached white t-shirt (the product itself) instead of any cardigan or jacket`) — ไม่งั้น Flow ใส่เสื้อตัวนอกตาม portrait ทับสินค้า จนลายสกรีนมองไม่เห็น. ของสองด้าน (สกรีนหน้า/หลัง) เขียนลายแต่ละด้านแยกกันทีละด้านตามข้อความจริง แล้วใส่ beat หันตัวโชว์อีกด้านเป็นเลขขั้นตอนต่างหาก (การ์ด bundle หลายท่ารวมประโยคเดียว = ข้ามบางท่า); เช็คด้านของรูปอ้างอิงก่อนที่ `references/product-image-prep.md` → Two-sided apparel.
- **คลิปแนว "โชว์ตัวสินค้า" = จัดเต็มอลังการที่สุด (Fix สั่ง 2026-10-31: *"ถ้าคลิปสินค้าแนวโชว์ตัวสินค้า อยากให้ทำแบบโชว์สินค้าแบบจัดเต็ม อลังการ เสียงสีแสงอลังการที่สุด"*):** ใช้เมื่อ preset เป็น `broll` (สินค้าล้วน) หรือเมื่อฟิกสั่งเองว่า "อลังการ / จัดเต็ม / โชว์สินค้า" ไม่ว่าจะเป็น preset ไหน → **แปะบล็อก `SHOWCASE MODE` จาก `templates/styles.md` เข้าไปใน prompt ทุก scene** (มันสั่งทั้งมุมกล้อง orbit/push-in, แส้แสง + rim light + lens flare + sparkles, ฐาน/แท่นวางสินค้า, และ **เสียง** — music cinematic riser/impact + whoosh/sparkle ทุกครั้งที่แสงวาบ ซึ่งต้องเขียนเป็นคำสั่งเสียงใน prompt เพราะ Flow สร้างเสียงตาม prompt เท่านั้น) **กติกาที่ไม่ขยับ:** ไม่มีราคา/สกุลเงิน/ส่วนลด ทั้งพูดและบนจอ, caption จอเป็น EN ล้วน ≤2 คำต่อ beat, ไม่มีชื่อร้าน/watermark, CTA นุ่มนวลเฉพาะฉากสุดท้าย, และ frame check ทุกเฟรมตามเดิม — อลังการได้แต่ห้ามล้นไปชนกติกาเหล่านี้
