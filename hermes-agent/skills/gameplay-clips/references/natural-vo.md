# Natural VO: `scripts/gen_vo_natural.py` (edge-tts or Gemini TTS)

Fix's complaint (2026-11-05): the gameplay VO "ยังไม่ธรรมชาติมาก". Root causes in the old
`gen_vo_custom.py` output: written-Thai script, one rate/pitch for every phrase, identical
0.4 s gaps (metronome). `gen_vo_natural.py` fixes all three; plan.json schema in its docstring.
A/B demo sent 2026-11-05 (LEGO Batman, msg 6244 = edge, 6245 = Gemini).
**Fix's call: B (Gemini) is the default. A (edge) is the fallback only when Gemini hits its limit.**

## Run rules from SKILL.md step 7 (moved 2026-11-12, read every run)
- บทเป็น **ภาษาพูด** (นะ/เลย/อะ/สุดๆ, ตัดภาษาโฆษณา), ตัวเลขใน `say` เป็นคำ, ใน `sub` เป็นเลขได้; gap ไม่เท่ากัน (0.22 ในเรื่องเดียว, 0.30–0.50 เปลี่ยนเรื่อง); ≥1 gap >0.25 วิ ต่อ 5 วิของ VO (20 วิ = 4; `vo_gates.gap_need`)
- **plan.json ต้องมี edge `rate/pitch` ต่อวลีด้วยเสมอ** — Gemini ฟรี 10 req/วัน/โมเดล, หมดทุกโมเดลสคริปต์ fallback เป็น **เสียง A (edge Premwadee, hook `+5%/+15Hz`, body `-2..+3%/+11..+14Hz`, closer `-6%/+9Hz`)** เอง → stdout `engine used: edge` = ใส่ warm EQ chain (pitfall "เสียงเหมือน AI") และแจ้งฟิกใน delivery ว่าใช้เสียง A เพราะติด limit
- **จำนวนวลี + ช่วงที่ยอมรับของ `vo_end`**: ต้องจบในช่วง `DUR−3 … DUR−1.6` (20 วิ = 17.0–18.4 วิ) — สั้นกว่านั้นทิ้งหางดนตรีเปล่าท้ายคลิปเกิน 3 วิ, เกินนั้นซับล้นเฟรมสุดท้าย. Gemini พูดบทไทยได้ 10–16 อักขระ/วิ ต่อวลี แล้วแต่ take → **อย่าเชื่อสูตร "กี่วลี = กี่วิ"**: เขียน 5–6 วลี รัน แล้วแก้จาก stdout `vo_end` เท่านั้น. จบช้า → รัน `--from-take <take.wav>` (0 request) ตามลำดับใน pitfall «ฟิต VO เข้าเดดไลน์»; จบเร็ว/หางดนตรีเปล่าเกิน → **รี-gap ก่อน: `--from-take` + ดัน `lead`/`gap_after` ทุกช่องเข้าเกณฑ์ 0.30–0.50 วิ (0 request, กู้ได้ ~1 วิ — ตัวอย่างใน «Gap ladder example» ล่างสุด) หรือเลื่อน DUR ลงถ้ายังลดได้**, เพิ่มประโยค (gen take ใหม่ = กินโควตา) เฉพาะตอนที่ขาดเกินกว่า gap ladder จะกู้ (~1–1.5 วิ)
- **โควตา 2.5 หมดได้เร็ว** → สคริปต์ไล่ไป 3.8 เอง (stdout `engine used: gemini`); ดู stdout ทุกครั้ง
- **ASR ทุก take ก่อน build** (Gemini อาจอ่านคำสั่งออกเสียง/เติมคำ) — **ต้องเป็น ASR ภาษาไทย**: `uv run --with faster-whisper --with numpy python <skill_dir>/scripts/asr_th.py vo.mp3` (raw array path, `language='th'`) แล้วเทียบทีละวลีกับบท **ทั้งข้อความและ timing**: `Dialogue` window ใน `subs.ass` ต้องทับ span ของ ASR ของวลีเดียวกัน ไม่ทับ = boundary ผิด ห้าม build (ตัวบอกเร็ว: stdout `ch/s` ห่าง median เป็นเท่าตัว — **`GATE WARN` ฝั่ง ch/s เป็นแค่สัญญาณให้ ASR ไม่ใช่คำตัดสิน**: ASR ตรงบททุกคำ = take ใช้ได้ แม้วลีนั้นช้ากว่า median มาก (closer สั้น ๆ มักถูกอ่านเนิบ ~6 อักขระ/วิ ทั้งที่คำครบ) อย่าเสีย request ทำ take ใหม่จาก warn อย่างเดียว). ต้นเหตุเคส ps2-hdd-175 (2026-11-24: ตัวเลขใน `say` เขียนเป็นคำไทย แต่ Whisper เขียนเป็นเลข) แก้ในโค้ดแล้ว (`vo_split.estimate_bounds` + `thainum.py`). ยังไม่ทับอีก → ตัด boundary ใหม่จาก word-level ASR (`word_timestamps=True`) แล้วแก้ **ทั้ง** `subs.ass` และ `subs.timeline.json` ส่งเข้า build ด้วย prebuilt keys (`--from-take` ได้ boundary ชุดเดิม) **`scripts/asr_speech_spans.py` hardcode `language="en"`** → รันกับ vo.mp3 ได้ขยะ (คำไทยถูกถอดเป็น ASCII ซ้ำ ๆ ทุกบรรทัด) ห้ามใช้ตรวจ VO; เช็คคำลงท้ายด้วยหู/whisper medium (whisper small หลอนคำลงท้ายไทย) — **ต้องการ word timestamps เอง → ส่ง array 16 kHz mono (ถอดด้วย soundfile/ffmpeg) เข้า `transcribe()` เสมอ**: ส่ง path ไฟล์ตรง ๆ ชน av decode ของ env นี้ตั้งแต่บรรทัดแรก (`metadata_errors` TypeError); `asr_th.py` เป็น raw array path อยู่แล้ว
- **Gemini whole-script take อ่านวลีเดิมซ้ำได้ — นับ "จำนวน utterance ต่อวลี" ไม่ใช่แค่เทียบข้อความ**: วลีที่ดัง 2 รอบทำให้ทุก boundary เลื่อน → เสียงกับซับเพี้ยนกันทั้งคลิป, แต่ `ch/s` gate อาจเงียบหรือ warn ไปที่วลีอื่น และ ASR ที่เทียบข้อความอย่างเดียวจะผ่านเพราะ "คำครบ" — ห้ามปล่อยผ่านเพราะข้อความครบ. **`gen_vo_natural` ตรวจเองแล้ว (12-06): `GATE FAIL: the take says '…' 2x` แล้วหยุด (take ดิบยังอยู่) — แก้ตามนี้แล้วรัน `--from-take` (`VO_REPEAT_OK=1` เฉพาะฟังแล้วได้ยินครั้งเดียว)**; ตรวจทุก take = ASR แล้วนับว่าวลีไหนดัง 2 ครั้ง (ข้อร้องเรียนเรื่องเสียง → ASR ไฟล์ที่ส่งไปแล้วก่อน แล้วค่อยไล่กลับมาที่ take ใน workdir). แก้ 0 โควตา: หา silence ระหว่างสองรอบ (RMS envelope 10 ms) → `ffmpeg -ss <mid-pause>` ตัดเอาเฉพาะรอบที่ถูกเป็น `take_clean.wav` → ASR ซ้ำจนเหลือ 1 utterance ต่อวลี → รัน `--from-take take_clean.wav`; ความยาวเสียงเปลี่ยน → รี-fit ก่อน build: ดัน `vo_end` กลับเข้า `DUR−3 … DUR−1.6` ด้วย gap ladder (ห้ามขยาย `tail` เกิน 3 วิ) แล้วตั้งคีย์ `tail` ของ plan เป็น `DUR − vo_end` ใหม่
- **เส้นตาย VO**: `end ≤ DUR − 1.5` และจบก่อนเซกการ์ดท้ายที่มีเสียงประกาศ ≥0.3 วิ; Gemini พูดช้ากว่า → ใช้ `max_inner_pause` + `tempo ≤1.07`, เกินนั้น **ตัดคำ** อย่าเร่ง
- เก็บ raw take ไว้ (`--take-out`) → จูน gap/ตัดใหม่ด้วย `--from-take` ไม่เสียโควตา
- ถ้ามี REF clip ของฟิก: ส่ง 2 โทน (`+30Hz` = A ที่ฟิกเลือกกับ REF, `+50Hz`) ตาม `references/audio-reference-matching.md`

## Default run (B with automatic A fallback)
```
uv run --with edge-tts --with faster-whisper --with numpy python <skill_dir>/scripts/gen_vo_natural.py plan.json
```
Pass `--with numpy --with faster-whisper` on every run, including `--from-take`: a bare `uv run --with edge-tts python ...` saves the Gemini take and then dies with `No module named 'numpy'` during alignment, which looks like a failed VO run.
- If the edge side throws `ConnectionClosedBeforeAudio` (a service/network block on the edge endpoint), set `"engine": "gemini"` in plan.json and run again; the gemini take is saved (`gemini_take.wav`) before alignment.
- Missing `numpy` / `faster_whisper` after the take is saved: the run exits with a traceback that looks like a crash but the take is kept. Re-run with the deps in `uv run --with numpy --with faster-whisper …` plus `--from-take gemini_take.wav` (0 requests).
- Write the plan with `"engine": "gemini"`, `"voice": "Leda"`, `"style": "cheerful, casual, like telling a friend"`.
  Give every phrase `say/sub/mood/gap_after` **plus** edge `rate/pitch`; the fallback needs them.
- The model chain `3.8-flash → 3.1-flash-preview → 3.8-flash-lite → 2.5-flash` moves to the next model
  ONLY on a daily-quota 429. Per-minute 429s are retried. When every model is exhausted it falls back
  to edge automatically.
  - stdout prints `engine used: …`, which is also written to `vo.engine`.
  - If it is `edge`: apply the warm EQ chain, and tell Fix in the delivery that the clip used voice A
    because of the limit.
- `tempo`/`max_inner_pause` apply to Gemini only. The fallback ignores them.
- Test the fallback without spending quota: set `VO_GEMINI_CHAIN=<already-exhausted models>`.
  Verified 2026-11-05: falls back to edge, 6 events.

## Script writing (both engines; biggest win)
- Spoken Thai, not ad copy: particles (นะ / เลย / อะ / สุดๆ), cut "มาพร้อมกับ / สัมผัสประสบการณ์".
  e.g. "เปิดโลกก็อตแธมเล่นได้อิสระเต็มที่" -> "โลกก็อตแธมเปิดกว้าง จะไปตรงไหนก็ได้เลยอะ".
- Numbers as words in `say` ("เจ็ดตัว"), digits allowed in `sub` ("7 ตัว").
- Uneven gaps: 0.22 s inside one idea, 0.30–0.50 s between ideas/topics.

## edge engine
Per-phrase prosody: hook `+5% / +15Hz`, body `-2..+3% / +11..+14Hz`, closer `-6% / +9Hz`.
Apply the warm EQ chain from SKILL.md pitfalls ("เสียงเหมือน AI") to `vo.mp3` afterwards, level-matched.

## Gemini engine (key `GEMINI_API_KEY` in /opt/data/.env)
- **Run the script with no env prefix.** It loads the key from `/opt/data/.env` itself. Do not `source` the file in the shell: that command is held for approval and stalls the run (see SKILL.md pitfalls).
- **Free tier = 10 requests / DAY / model** (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`,
  checked on 2.5-flash and 3.8-flash). The default mode is therefore `"mode": "whole"`: ONE request for
  the whole script, then the take is split into phrases: faster-whisper word timestamps give an
  estimate per boundary, and `scripts/vo_split.py` cuts in the middle of the REAL pause Gemini leaves
  at each newline (longest pauses near the estimates, in order). The old "quietest 20 ms within
  ±0.35 s" snap cut inside words (ดรา|ก้อน, โลก|เปิด on dragonddogma2, 2026-11-17) and `gap_after` then
  opened a 0.5 s hole mid-word. stdout `pauses used: 3.94(0.44s) …` shows each cut + pause length.
  `GATE WARN: … likely INSIDE a word` (pause <0.15 s, or too few pauses) = Gemini ran two lines
  together: **check the take's envelope before acting** — decode it and print 10 ms RMS around the cut; digital silence straddling the cut means the pause is real and whisper's word boundaries (which run long) only made it look mid-word, so keep the take and re-gap with `--from-take` (a re-gen on that guess burns a request for nothing). Speech on both sides inside the dip is the real defect: fix by joining those two lines into one phrase, not by nudging gaps.
  Never use per-phrase mode (`"mode": "phrase"`) on the free tier: it burns 6 requests per clip.
- `ASR read again: …` = Whisper lost a stretch of the take (stokke-bedbox 12-31: 10 s, subs 3-4 s late); the second reading is used. Still lost, or one line
  over 2.6× faster than another = `GATE FAIL`, nothing written: run `asr_th.py` on the take, then a new take.
- The raw take is saved (`--take-out`). Re-time or re-gap with `--from-take` at **0 requests**.
- A burst of noise after the last word = a take from 12-17 … 12-24 (Gemini's WAV read as bare sound). `--from-take` cuts it off; no new take.
- Fallback models when one is 429: `gemini-3.8-flash-tts` → `gemini-3.1-flash-tts-preview` →
  `gemini-3.8-flash-lite-tts` → `gemini-2.5-flash-preview-tts`. Each has its own 10/day.
- **Prompt form is model-specific (ASR-verified):**
  - **3.x models READ prose directions aloud.** This applies to a Thai instruction block, "Say …:" and
    "Read aloud …:" alike, and produced 13–19 s takes for a 2 s line. Use the tag form `[cheerful, casual] <script>`.
  - 2.5 obeys `Read aloud in a <how> tone:\n<text>`.
  - 3.8 + tag on a single phrase improvised an extra "โอ้โห". The whole-script call followed the script
    exactly. **Always ASR the take before building.**
  - The tag form is read aloud too, now and then: bimosonic-10 (01-01) shipped «Cheerful, casual, like telling a friend» before the first line, and `tempo` 1.35 squeezed the rest to fit.
    The script hears it since: `TAKE AGAIN` = it asked once more without the style by itself; `GATE FAIL: the take says «…»` = a new take, `style` left out. A `tempo` over 1.07 that you need to
    fit a take is the sign that the take holds more than the script.
- Gemini speaks slower and breathes more: the same 6 lines took 20.0 s raw vs 15.6 s on edge. Fit a
  deadline with `max_inner_pause` (0.18) and `tempo` (≤1.07). Cut words before going above 1.07, or it
  sounds rushed again.
- An intermittent candidate comes back with `finishReason` but no `content`. The script retries it.
- Voices tried: Leda (used), Laomedeia, Zephyr, Aoede. Female, youthful.
- **Closer phrase must start inside the last seg — solve the gap from one run's numbers, don't nudge-and-rerun.** No link line since Fix 2026-12-04 (`build_v5 --check` dies on a sub saying ลิงก์/ใต้คลิป): the clip ends on a short closer (a one-line verdict or the title), spoken in the final seg only; `--check` does not time it, so it stays green while the closer straddles the cut — so verify this at GEN time, before render: catching it after build costs a full rebuild + master + every gate. From one stdout you have `prev_end` (end of the phrase before the closer) and `closer_dur = vo_end − closer_start`; `--check` prints the last seg's `t0`. The gap window is `last_seg_t0 − prev_end ≤ gap_after ≤ (DUR − 1.6) − prev_end − closer_dur` (closer start = prev_end + gap, measured exact; the DUR−1.6 top is because the sub outlasts the speech — see «ฟิต VO เข้าเดดไลน์» in gameplay-pitfalls). Take the middle of the window, re-time ONCE with `--from-take` (0 requests), confirm both numbers from stdout + the `VO end` line. **`--from-take` re-derives the phrase split points, so `prev_end`/`closer_dur` from an earlier run do NOT carry over** — recompute the window from the printed numbers of the run you intend to ship and re-read that run's closer/`VO end` lines after every re-time, instead of assuming the previous result still holds. Window empty (closer line too long for seg boundary → deadline) = shorten the wording; no gap fixes that.
- **Lay the segs out around this math BEFORE writing the VO** (`scripts/segplan.py` prints the last seg's t0 and the closer-speech ceiling; `--last-min` = closer + 1.6): `last_seg_t0 ≤ DUR − 1.6 − closer_dur`, so the last seg must run at least `closer_dur + 1.6` s — keep the closer line to ≤ ~2.5 s of speech and give the last seg ≥ ~4 s when you place the segs; a 4 s closer inside an ordinary last seg leaves an empty window that no `--from-take` gap can fix, and it forces either a re-gen or a longer DUR. The closer *pill* lives on the same window: build_v5 draws it from `last_seg_t0 + lead` to `DUR − loop_tail`, so EVERY other cap must end before `last_seg_t0 + lead` — a cap crossing it hard-fails `--check` with `pills overlap` (the message prints the resolved start). Plan cap ends from the last seg's t0 (aim t0 ≈ closer_start − 0.3), not from the VO phrase ends.
- **A last seg you cannot lengthen (a ~3 s borrowed end card) makes the closer length the binding constraint — solve for DUR, don't pick it.** With `t0 = DUR − L` and the closer starting just after `t0`, the deadline needs `L ≥ closer_dur + 1.6` (the binding bound is `vo_end ≤ DUR − 1.6`; a 3.0 s card therefore allows at most ~1.4 s of closer speech). **Size the closer wording BEFORE the request, not after**: Gemini runs Thai at ~10.6–13 อักขระ/วิ, so an `L ≈ 2.9 s` card wants a closer of ≈10–12 Thai characters (`ลิงก์ใต้คลิป` ≈ 1.0 s) — a 14-character line came back at 1.41 s, over the ceiling, and rewriting the text costs a whole new request because the take is baked. Never stretch DUR to fit it. Then, from the ONE run you intend to ship, the workable DUR is the narrow band `vo_end + 1.5 ≤ DUR ≤ closer_start + L`: pick DUR inside that band before writing the gaps (a real clip landed in a 0.17 s-wide band). A DUR outside it cannot be rescued by `--from-take` alone — it needs a longer last seg, a shorter closer line or a re-gen. **A borrowed end card is the cheapest longer last seg: re-run `endcard_crop.py <src> --at <earlier first time>,…,<last time>` — `dur ≈ last_at + 0.5 − first_at`, so an earlier first time grows the card (a 3.5 s card became 4.5 s and bought a 17 s DUR), but the card ends ~0.5 s after the LAST listed time, so keep `last_at ≤ source_duration − 0.6` or `in + dur` reads past the file and the seg dies at build. The earliest `--at` frame must still hold the whole logo block inside the printed `crop` (an animating wordmark enters the crop from below), then re-run `segplan --write` with the bigger DUR.
- **A take that lands outside the DUR band is re-fitted, not re-generated:** from the shipped run's numbers take the band `vo_end + 1.5 ≤ DUR ≤ closer_start + L`, then re-run `segplan.py <table> --dur <new DUR> --picks … --endcard … --write plan.json` — it rewrites only `segs` + `dur` (0 requests, seconds), as long as the new DUR still fits the footage caps (exit 1 prints the longest reachable DUR). Re-timing the gaps with `--from-take` is the other 0-request lever (it moves `vo_end`/`closer_start` instead of the band): pick whichever closes the constraint you violated — a band that comes out empty is the only case needing a longer card, a shorter closer line or a re-gen.
- Gap ladder example (20 s, 5 phrases at ~14 ch/s): lead 0.10 + gaps 0.35–0.40 gave `vo_end` 15.9 s. Re-timing the same take with lead 0.25 + gaps 0.65 via `--from-take` gave 17.1 s at 0 requests. Adjust gaps before writing extra phrases, since each new phrase costs a request.

## Gates (same as SKILL.md)
- `sub_linecheck.py` passed for both demos.
- VO end must be ≤ (end-card start − 0.3 s). The LEGO end card starts at 18.70 s; Gemini VO ended 18.36 s.
- ASR (whisper small) of the final Gemini VO heard the ending as "นะครับ", while the raw take ASR said
  "นะคะ". Whisper small hallucinates Thai particles, so check endings **by ear or with whisper medium**
  before shipping.
