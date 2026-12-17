# Command gotchas (IU's live notes 12-15 → 12-17, ported 2026-12-17)

> Moved here from IU's live edits of the router (router budget). Each line is a refusal or a wasted round-trip that
> happened on a real job. Grep for the command name before running it a second way.

## Intake and board
- **Duplicate check:** match the `"product"` field, not the whole row (a plain grep also hits YouTube `watch?v=` URLs in
  `notes`): `grep -i '"product": "[^"]*<type noun>' /opt/data/clips/logs/clip-log.jsonl`.
- **Mode change on an open order:** `clipjob.py cancel <job> --reason …` first, then `intake` the new one. An open job
  queues the new intake ("queued behind") and blocks `new` until it closes.
- **Once `intake` settles the mode, no later `clarify` offers mode buttons** (🎬/🧑/📦/✋): the gateway refuses it. A
  blocked 🎬 job asks in plain text with the measured number and the options on one line.
- **A direct question from Fix** ("ใช้ได้กี่วิ", "ทำยังไงต่อ") is answered in plain text with the real number, not a `clarify`.
- **`approval_question`:** send it byte-for-byte from the `--check` output (Thai, emoji variation selectors included); a
  reworded question is refused and printed back. It prices the board's own `[… N วิ]` lines (12-17); on a board over
  8 s a shot the Lite buttons read `Lite ช็อตละ 8 วิ` (Lite renders 8 s). Never pass `--model omni` (720p) just to get
  10 s: `new` takes the board's seconds itself and opens a longer board on Omni 360p unless he tapped Lite.
- **💳 line** = the `credits_line` value pasted verbatim (`--check` warns when it is missing).
- **`pick-character`** takes NO job argument; run it once per job (each run is a new roll) and copy the `pick` name and
  that same run's `look` line into shots.json (`shots` refuses a look from another run). `--male` for ตัวละครผู้ชาย.
- **`size`:** a phrase with no unit ("fingertip-sized") is refused: `--unknown "<why>"` and put the phrase in
  shots.json's `size` words. Give the listing text as it is: a screen's lone `27 นิ้ว` is read as its diagonal (→ width,
  21:9 for an ultrawide), and a whole size table (`S 33x45 … XL 60x90 cm`, `60-90 cm`) keeps its range, so the gate
  flags only a product drawn outside it. Never pick one row of a range by hand.

## shots.json and pack
- The product words (colour, grip, parts) match the ONE picture used as `ref1`: read the colour off `ref1.jpg`, not
  another listing image, or Flow draws the other variant.
- `vofit`: one line per shot (extra lines are refused); 8 s = 76–92 chars, 10 s = 95–115 chars.
- **Hands ledger:** every `hands` entry carries the literal `products = <item>` (same string every beat) plus each holder;
  without it = `missing product`. A hand holding the product in every beat is written as holding it (`holds the <item>
  raised toward the camera`); a bare movement verb (pulling, lifting, raised, up) reads as a free hand = `floats`. Two
  items: `products = <item> in both hands` / `in left` / `in right`, or `has no place`.
- 🧑: the product beside the cheek at shoulder height, never chest height (sub band). Exactly ONE `hands` row per `action`.
- A packed prompt is refused by plain `pack`: rebuild with `shots`, then `clipjob.py pack <job> --shot K` (never
  hand-edit `shot<K>.txt`). `--shot` does NOT re-send reference photos changed since the first pack
  (`prompt-pack.md`): send the new photo yourself first.

## Ingest, ready, deliver
- `ingest` refuses a paraphrased / cut reply ("not a reply to a shot prompt"): when the quoted tag names the shot, rerun
  with `--shot K` instead of asking.
- Right after `ingest`, `ready` and `assemble-check` refuse while the AI upscale runs: start `clipjob.py ai-wait <job>`
  as a background terminal job with `notify_on_complete` and end the turn.
- **Quote every `ready` value with a space:** `--frame "flag:logo" --identity "drift:acer logo missing in tiles 2-7"`;
  unquoted words exit 2 before any gate runs.
- `nohup` / `&` wrappers are refused by the terminal tool: foreground with `timeout`, or
  `terminal(background=true, notify_on_complete=true)`.
- Cover: `S/hero_pick.py <raw shot or trailer.mp4> --times t1,t2,… --out hero.jpg` (a still PNG exits `unreadable`),
  then `S/make_poster_cover.py cover_spec.json --out poster.jpg`; `S/cover_check.py` needs
  `uv run --with rapidocr-onnxruntime --with numpy --with pillow`.
- **`--comment`:** grep the clip-log for the last few comments and take an angle none uses; it must address the viewer
  (ไหม / บ้าง / คะ / ?) or the gate refuses it, and each refusal is a full deliver rerun.
- A gate's constant is never edited to let a file through (samsung-g31h 12-17 edited `MIN_KBPS` and restored it): stop
  and report the gate line; a wrong gate is fixed in the repo. The bitrate check now stops only a file Fix sent through
  Telegram; your own 🤖 download gets a note (`probe.info`), not a flag.
