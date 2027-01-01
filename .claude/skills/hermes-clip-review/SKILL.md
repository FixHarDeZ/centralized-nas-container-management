---
name: hermes-clip-review
description: Daily review of the Shopee clip jobs Hermes (IU) ran since the last review — verdict per clip, Fix's complaints, gate/watch-item results, enhancement proposals, live-edit port, daily_log entry. Use when Fix says ตรวจงานคลิป / ตรวจงานเมื่อวานกับวันนี้ / มีอะไร enhance ได้อีกไหม / /hermes-clip-review, or starts a hermes-agent clip-tuning session.
---

# Hermes clip review (hermes-agent, Shopee clips)

Read-only on the NAS until Fix approves proposals. Output = one Thai reply (table + findings + proposals) and one
`hermes-agent/.notes/daily_log.md` entry headed `## <date> 🔎 …`. Building proposals is a separate step that
starts only when Fix says so (ทำได้เลย / ทำตามแนะ) — then follow the 🛠 pattern of earlier log entries.

Helpers: `S=.claude/skills/hermes-clip-review/scripts`; every one runs in `hermes-gateway` through
`$S/rv.sh <script> [args]` (pipes the file over ssh; no scp on DSM).

## Steps

1. **Context.** `SCRATCH` = this session's scratchpad dir (absolute path; set it now, steps 2 and 5 use it). Read `hermes-agent/.notes/00_INDEX.md` Status line + the last 🔎 and 🛠 entries of
   `daily_log.md` (`grep -n '^## ' … | tail`). List their **Watch / Unproven / Pending** items — every one gets an
   answer in this review (proven / still unproven / broke).
2. **Pull live edits first:** `make hermes-skills ARGS=--pull`. `PULLED:` lines = IU edited live files; get the diff
   from the NAS clone (`ssh nas "sudo -n /usr/local/bin/docker exec -u hermes hermes-gateway bash -lc 'cd
   /opt/data/centralized-nas-container-management && git diff -- hermes-agent/skills'" > $SCRATCH/live.diff`),
   `git apply` it locally, condense under the budgets (`tests/test_hermes_skills.py` → `DOC_BUDGETS`: router
   15,360 B; move detail into a reference, never drop a rule), run that test.
3. **Jobs:** `$S/rv.sh jobs.py` (since the last `mark.py`; `--since <iso>` to override). Note **OPEN JOBS** — while
   any is open: no sync, no restart, no gateway touch this session.
4. **Fix's words:** `$S/rv.sh msgs.py <since-iso> [--assistant] [--until …]`. Every complaint, rejection, reroll,
   "ใช้อันนี้เลย" and question is evidence; quote him exactly in the findings.
5. **Look at every Flow clip** (🧑/📦/✋; 🎬 only when Fix remarked): `$S/rv.sh sheets.sh <job>…`, copy back
   `ssh nas "sudo -n /usr/local/bin/docker exec -u hermes hermes-gateway tar cf - -C /opt/data/cache/scratch review<MMDD>" | tar xf - -C $SCRATCH`,
   then Read each sheet + `_ref.jpg`. Check: product identity/shape vs ref, **size/proportion**, subs/pills on faces
   or product, action vs board, audio (foreign speech, silent tail).
   Then `$S/rv.sh look.py <job>…` for every 🧑/📦/✋ job: Opus 5.6 compares each shot with the listing picture and knows nothing of your
   verdict. Go back to the frames for every `wrong` before you write ✅ (12-24: riser's cable that turns grey and milk-frother's whisk at the
   wrong end both stood in the log as ✅). It is stricter than Fix: a difference he saw and accepted stays ✅ with a word about it.
6. **Measure, don't eyeball** what you will claim: size drift `$S/rv.sh scale.py <job>[:<file>]…` (product ÷ face,
   ≈cm), gens per shot `docker exec … python3 /opt/data/skills/shopee-clip/scripts/clipjob.py genrate --since <date>`,
   and re-run a gate's own function on the job (`sys.path` = live scripts dir) when a gate "should have" fired.
   Read the job's `board.txt` / `shots.json` / `shot1.txt` to tie a defect to the prompt that caused it.
   3D: `docker exec -u hermes … python3 /opt/data/skills/shopee-clip/scripts/scenefit.py survey`: read `unknown` (add a row to `KINDS` / `NOT_LAST` in
   `scenefit.py` + a test title for each) and put the first two kinds of `text` in the reply; a new scene is built only when Fix picks it.
7. **Root cause before proposal.** For each defect: was the rule live then (`.repo-synced` mtime vs job `created`),
   did the gate fire, did IU ignore its output, or is there no gate? Docs that already say it but did not stop
   it = propose a code gate (router rule: "a missed gate is fixed in code + a test").
8. **Reply to Fix (Thai, phone-sized):** table `job | mode/model | นาที | ผล ✅/⚠/❌ + เหตุผลสั้น`, then
   findings with numbers, watch-item results, then **ข้อเสนอ (ยังไม่ได้ทำ)** numbered, each = what changes +
   which file/gate + what it would have caught today. End by asking which to build.
9. **Log:** append the 🔎 entry to `hermes-agent/.notes/daily_log.md` (same shape as earlier ones: pull result,
   table, findings, proposals "not built", scratch paths), update the Status line of `00_INDEX.md`.
   Commit only `hermes-agent/` paths + this skill (other sessions leave unrelated changes — never `git add -A`).
   Push: `git pull --ff-only origin main` first; a 403 = wrong `gh` account → `gh auth switch -u FixHarDeZ`, push,
   switch back.
10. **Close:** `$S/rv.sh mark.py` (next review starts here); delete NAS scratch
    (`rm -rf /opt/data/cache/scratch/review<MMDD> /tmp/rv_*` in the container) unless Fix will want the sheets.
    Pulled live edits sit in the NAS clone's working tree: the next sync's `git pull --ff-only` needs them gone —
    after your port is pushed, `git checkout -- hermes-agent/skills` in the clone, then `make hermes-skills`
    (only when no job is open).

## Known signals (don't rediscover)
- `pixel` idcheck = `no-match` on nearly every approved shot (Omni and Lite) → noise, not a defect signal.
- 📝 jobs: Fix's Flow tries come from the 🔢 1/2/3/4+ buttons after `ready` (since 12-11 (2)) or a `รอบ N` caption;
  `tries` None = he did not tap.
- Since 12-11 (2) the job has `real_size` and `auto_gates` carries a `scale` gate (`scalecheck.py`, same metric as
  `scale.py`): count its flags vs what the frames show — the 1.7× threshold is unproven (hinge smoke = 2.18×).
- ✋/📦 post keeps the Flow audio as a ducked bed (`product_build.py` `bed_gain`) — Flow speech leaks through.
- `model_advice` (`board --check`) is advisory: check `board.txt` for `(แนะนำ)` on the advised model.
- `parts` = `unread` (`no frame at N s`) on every shot of 6 s or less until proposal 3 of 12-20 (5) is built; `ok` is no proof either. Look at
  the ref full size next to `shot1_parts.jpg`: the pump head of cm-atmos2-pro-gold passed every gate.
- A vision question on a sheet that holds the ref AND the shot answers "match" for a wrong product; read each side alone.
- Haar face box ≈ 15 cm; `scale.py` repeating one box every second = a coarse vision box, trust the jump not the cm.
- A `packed` job is not proof that Fix owes a file: a reply that lands while a background notice starts a new turn is lost
  (akam 12-23). Compare his video messages in `messages` (native-inputs path) with the job's `ingest` events.
- `sub_rects` in `report.json` are ≈1.28× wider than the drawn sub; judge a cut-off sub on the frame, not on x0 < 0.
- Read every `vo_plan.json` for keys other than say / sub / gap_after (`show`, `gap` are ignored silently), and `report.json`
  notes for "Flow audio not checked for speech": run whisper on those raws yourself.
- Scan every `shot*.txt` for one-letter lines (a string where shots.json wants a list): the gates and Flow both let them through (12-25, 11 jobs).
- Workdirs go about 5 minutes after `deliver`: `look.py` then uses `finals/<job>[-rev].mp4` and the order's picture. Fix's complaints about a clip can land after the
  review started: rerun `msgs.py` for the last hour before the reply (12-26: Kirby's case on the Zelda clip came in at the end).
- A forgotten step: first ask whether `clipjob.py todo <job>` names it. If not, the fix is a row in `clipjob.kit_items`, not a paragraph.
- `report.json` "moved off the product (… -> 0%)" leaves out moments where the product fills the frame: look at 0-1.5 s of every rc-8 clip.
- A 📝 clip delivered with `drift:ref-is-ad-card` = nobody compared the product (refused since 12-26 (3); `gates.look` on a 📝 shot is what Fix was told). Measure a screen's w/h on the raw shots (16:9 = 1.78).
- `auto` → `production=prompt` within seconds of `reserve` = no attach was tried; read IU's calls before you believe «แนบรูปไม่ได้».
- Clip shorter than ordered: `report.json` `footage_s` − `duration_target` = seconds of the last shot nobody sees; look at the raw shot for what was lost.
- `ready --identity match` next to `gates.look` = wrong is an override by IU, not a pass: list every one (12-27: PS5 case without its title).
- Open each `poster_cover` beside the listing picture: `hero: ref1.jpg` = an ad card with cut text on the cover (12-27, 5 of 5 in the evening).
- An approval that came as typed text, not a button: read the words (12-27: a bare «ต่อ» after a timed-out question cost 10 credits).
- Read the USE the board sells against the listing title before you look at a frame (12-28: a surface thermometer sold for a child's fever passed every gate, and this review's own log had called the job clean).
- «ติดที่ Flow» / "a picture I cannot remove": read the raw `top` / `left` values IU got. Below the viewport (757 px) = the project grid, not the prompt box (12-28 chashu).
- New bullets IU wrote after a blocked job explain the block as IU saw it: check them against the raw calls before you port them.
- «รูปค้างในช่อง prompt»: read the job's `chipsK.json` (`in_box`, `grid_pictures_ignored`); the project grid shows old refs with the same alt text (12-28, 37 min lost).
- A gate regex on long text: replay it on 30 days of `messages` with a timeout before the sync; `(?=.*a)(?=.*b)` with `re.search` is quadratic (12-28).
- 🧑 report without `scenes` = built by the ✋ builder (`product_build`): Flow's voice was muted and another laid over her lips (12-28 adda). Run `asr_th.py` on the final and compare with subs AND pills.
- Compare the model number on cover / caption / 🔎 words with the order title letter by letter: ad-card lettering is misread (12-28 MKT-0262 → 02G2).
- ✋ with two shots: `subs` start times against `shot_spans` in report.json: a line of shot 2 spoken over shot 1 = the picture does not show it yet (12-28, 2 of 3).
- A rule ported from live edits is only words: try its command on the state the job was in (`decide 🔁` on `submitted` is refused, 12-28).
- Gates of 12-29 with an override: `MODEL_OK`, `PILL_OK`, `VOICE_OVER_OK`, `OPENER_OK`, `LEAD_OK`. grep IU's calls for them: an override without Fix's word for it is a finding.
- `INSERT_OK` opens nothing since 12-30 (his words «ไม่เอา 3D» / «ตัดท่อน 3D ออก» do), `CLAIM_OK` only with `--notes` that says where the listing has it. An override in the refusal TEXT is an instruction: IU typed `INSERT_OK=1` because the message offered it.
- Before you call a gate missing, run its reader on the job's own file: 3 silent boards passed because `VO_RE` took the headline's quote for the พากย์ line (12-30).
- Open the pictures Fix sent during a «ไม่ผ่าน» exchange: a grey `ล้มเหลว` tile = Flow refused, and the card's words are the reason (12-29: IU read them as product photos, and minors as copyright).
- Cover words are the last thing written and no gate reads them against the listing: tile all covers on one sheet and check every chip and sub line with the title (12-29: magnetic clamp, non-slip wheels).
- Look for the order's own words («ตัวละครผู้หญิง», «คลิปมือ») inside the voice line: an instruction can turn into a claim (12-29 rs3).
- The `look` verdict is stored only when it is not clean: counts of wrong / minor are no rate.
- Compare each `job.link` with the links in Fix's messages: anything but his `s.shopee.co.th/…` is a broken 🛒 button (12-30: `shopee.co.th/opaanlp/…`, 2 clips), and `order_text` / `link_key` read nothing from it.
- A live edit can be a mistake written down as a rule: before you port it, date IU's first use against the edit and run the claim against the code (12-30: "jobs store the resolved URL").
- Read the board's product noun letter by letter against the listing picture: «แตงกว่า» went through cover, subs and voice (12-30).
- "The picture he sent is another product" in IU's words: open the picture yourself and compare it with the order (2027-01-01: 8 of 8 were right; a maker's name, a colour label or a
  turned logo had been read as a brand). Since then `hispic` refuses it; grep for `photo --none` on orders that carry an `@image:`.
- Frame sheets hide sound and stillness: run `silencedetect=n=-60dB:d=1` and `freezedetect=n=-50dB:d=0.7` (crop off the subs) on every final (2027-01-01: 3 🎬 clips with a dead end, one 4 s freeze).
- `--ack "<flag>=…"` in IU's `deliver` call is IU's own word, not Fix's: list them and measure what each one claims.
- 🎬 subs against the voice: characters per second per phrase in `subs*.timeline.json`; one phrase at 7 next to one at 29 = the times are wrong (bedbox).
- faster-whisper on the Mac: `uv run --no-project --python 3.11 --with faster-whisper --with 'av<14'`, else `metadata_errors`.
- A clip with hours between his go and the first gen: `grep 'turn gate:' /opt/data/logs/agent.log*` at the minute the turn ended says why nobody went on (toothpick 12-30, 7 h: «not about a clip job»).
- Run whisper on every ✋ / 📦 final and on the raw shots, and compare with `vo_plan.json` and her lips: a frame sheet shows neither a style tag read aloud nor a voice over a mouth that says something else
  (2027-01-01: bimosonic + hanse stood in this review's log as picture faults only; Fix heard the voice). `ffmpeg -an` in IU's cut = the build never heard the shot.
- ✋ + 3D clips built since 2027-01-01 (4) may end on `shotK_b.mp4`, the rest of the shot before the insert: that is the builder, not a doubled shot.
- ✋ with a woman in it: read the actions in `shots.json` for 🧑 words (`looks at the camera`, `speaks`, `smiles`) and look for a 🧑 spec written earlier in the same session (2027-01-01: dodo → hanse → bimosonic).
- Compare the board's shot seconds with `job.shots[].seconds` AND the `new` call: `--seconds 10` on two shots = 2 × 10 s, and no later line notices, because the plan itself says 10.
- Haar + skin on a ✋ clip calls a pork slice a face (chashu): count it, then look. `textsweep`'s «8888» can be the product's own display.
- Before you tell Fix "do not render shot 2 yet", read the job again: a review takes longer than his next gen (2027-01-01).

## Gotchas
- zsh does not split `$J`: pass job names as an array (`J=(a b)`).
- macOS has no `timeout`; `cut` dies on Thai bytes (`LC_ALL=C cut` or none); `rtk` may hide `git diff`
  output → `rtk proxy git diff`.
- Commit messages: no Co-Authored-By trailer (nas-rails hook refuses the commit).
- A test build on the NAS (`post_presenter.py` / `product_build.py` / `build_v5.py`) closes Flow's Chrome, scratch copy or not. A shot IU is still
  preparing (before `reserve`) does not hold it open: 12-24 a test closed it under lexar-nq780. While a job is open, build on the Mac
  (an ffmpeg with libass: `uv run --with imageio-ffmpeg`), only `insert3d.py make` on the NAS.
- Size claims: the cm figure is an estimate (Haar face ≈15 cm, depth); call a product N× too big only when its
  real size is known (listing title/infographic), else say "visibly oversized".
- Never `make hermes-skills` (sync) or restart while a job is open. `--pull` writes into the clone IU syncs from: first check that no `sync.sh` runs
  in the container (12-25: a pull during IU's sync put an old SKILL.md back live).
- State DB = `/opt/data/state.db` (`messages`: role, content, timestamp); jobs `/opt/data/clips/jobs/*.json`;
  workdirs `/opt/data/clips/work/<job>`; finals `/opt/data/clips/finals/<job>.mp4`.
- Copying a tree to the NAS from the Mac: `COPYFILE_DISABLE=1 tar --no-xattrs …`, else hundreds of xattr warnings hide the result.
- The Mac has no Raqm: poster / graphics tests skip there. Run them in the container with `uv run --no-project --with pytest,numpy,pillow,pyyaml,pythainlp --with 'opencv-python-headless<5'` (opencv 5 has no CascadeClassifier),
  `TMPDIR=/tmp/hs`, `PYTHONPATH` unset, and read the `-rs` reasons: a skip can hide a broken test (12-25).
