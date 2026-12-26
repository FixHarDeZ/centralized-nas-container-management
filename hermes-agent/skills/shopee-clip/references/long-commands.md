# Long commands and interrupted turns

> Moved out of `house-rules.md` (doc budget, 2026-11-30). Same rules, read when a command runs past a few minutes
> or a turn was cut (refusal, timeout, "orphan" call).

- **A long command runs in the foreground with `timeout` ≤ 600.** Above the 600 s cap the terminal starts it as a
  background process and says so (`promoted_from_foreground` … "Do NOT re-run it"); then poll it with
  `process_manage(action="poll", session_id=…)` or read `/opt/data/clips/logs/heavy-log.jsonl` for its `end` row —
  never `pgrep -f <name>` / `ps | grep` (the shell running the check matches itself: honma-gt6-gp 2026-11-18 polled
  a `build_v5` that had died in 2 s for 17 min), never a sleep loop inside `execute_code` (its cell dies at 300 s).
  `build_v5` ≈ 70 s, `windows.py` 0.5–5 min, `post_presenter` 2–15 min.
- **Work that can outlast 600 s** (`ingest` sharpening, `product_build`, `ai-wait`): `terminal(background=true, notify_on_complete=true)`, never a shell `&` (refused), and never
  a second run while the first is alive.
- **An interrupted turn ran further than its error says — inspect, never re-run blind.** After a cut, refused or
  "orphan" call, read `heavy-log.jsonl` for a `start` with no `end`, list the workdir for that stage's output files and
  check `ps` for the pid before launching anything: the job may have finished (output on disk), or been killed
  mid-stage (start row, no `end`, no process) — re-run only the stage whose output is missing, and never start
  a second copy beside a job that is still alive (two `windows.py` at once ≈ 2.4 GB against the 4 GB fence).
- **`clipjob.py deliver` runs in the `terminal` foreground with `timeout 560`, never from `execute_code`** —
  `execute_code` has no working `timeout`, so the run is promoted to background and its stdout (the `REFUSED:`
  line naming the undecided flag or the bad argument) is lost; you then cannot tell refused from sent without
  reconstructing state from `delivery-log.jsonl` + the job JSON. The REFUSED line is the whole point of the
  pre-flight: it lists every mechanical blocker at once, and a refusal sends nothing. A stage promoted to
  background anyway (`post_presenter`, `graphics_layer` print `Background process started`) still reports
  through its OUTPUT FILE — `report.json` / `gfx.json` / the printed plan — so read the file before the next
  stage; never wait on stdout that may only arrive in a later batch notification.
- **A delivery-log `ok:false` row is one ATTEMPT** (`deliver` retries a send internally): read the job JSON's
  `delivery.sent` before reporting a failed send; a real failure = re-run the same `deliver`.
