# Fix sends someone else's clip, and keeping what he liked

## A reference clip («ปรับให้คลิปเราน่าสนใจแบบนี้ได้ไหม»)
1. It is a question about style, not an order and not a returning shot: run `clipjob.py status`, spend nothing.
2. Measure it, do not describe it from the sampled frames: `ffprobe` the length; one contact sheet at 4 fps; hard cuts =
   `fps=30` + `select='gt(scene,0.10)'` scores, where a cut is ~0.5+ and a fast camera move is a run of 0.1-0.35. A screen
   recording often holds the clip twice: the same score pattern repeating = the loop, so give the real length.
3. Put 3-4 of our newest finals of the same mode (`/opt/data/clips/finals/`) on one sheet, 1 fps, and compare: opening
   frame, camera distance over time, cuts, set dressing, on-screen text, sound. The vision tool can misname cuts on a grid;
   the scene scores decide.
4. Answer short: what theirs does by the second, what ours lacks, a shot plan in our modes with its credit cost, the rules it
   would break, and flaws in theirs (a product that changes shape) not to copy. Offer ONE trial on a product we already made
   in another style, so he can compare.
5. A casual go (`จัดดิ`) = make the trial: intake → board → his tap, as any order. A rule stays unchanged until he has
   seen the result.
6. Deliver with an honest gap list against the reference (text size, stickers, sound, silent stretches).

## He likes it («บันทึกได้เลย»)
Skill sync rules: `house-rules.md` → Skill sync. Make it the default in code (recipe + gate + test) and in the mode's reference, not only in prose. In
`/opt/data/centralized-nas-container-management`:
1. `git pull --ff-only`, then `bash hermes-agent/skills/sync.sh --pull` BEFORE editing: live edits come into the clone first,
   else the sync refuses or your edit collides with them. Read `git diff`: a pull also overwrites a fix in the clone that was
   never synced, so put your own change back before the commit. `--pull` skips files the repo does not track (listed as `EXTRA`): a doc that
   names such a script fails `test_every_referenced_file_exists`; point it at a tracked script that does the same, or add the script to the repo.
2. Edit. Pulled notes often push a SKILL.md over its byte budget (`tests/test_hermes_skills.py`): move the detail to a
   reference file. Both routers sit within bytes of their cap: check `wc -c` against `DOC_BUDGETS` before the full test run, not after it.
3. Test from `terminal`, not `execute_code` (its PYTHONPATH shadows Pillow), with
   `export TMPDIR=/tmp/hs; mkdir -p $TMPDIR; unset PYTHONPATH`: a TMPDIR under `cache/scratch` fails the workdir and vision-gate
   tests. The full run takes 5-7 min, so `timeout 590`; `tests/test_hermes_skills.py` alone takes under a second, run it first.
   Run one test by its full node id (a `-k` that matches nothing deselects it and still prints `passed`). Build the dates of a
   fixture from `now()`: a fixed date fails once `ACTIVE_FRESH_H` has passed.
4. `set -o pipefail` before `pytest … | tail && git commit && git push`: without it `tail` hides the failure and a red
   commit goes out.
5. `sync.sh` (runs the tests again), then prove it live: import the changed function from `/opt/data/skills/…` and print it.
6. Tell Fix what changed and what no real render has shown yet.
