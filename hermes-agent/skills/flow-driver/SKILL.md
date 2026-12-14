---
name: flow-driver
description: Mode 🤖 of shopee-clip — drive Google Flow in Chrome over CDP for one clipjob. Load only after Fix chose 🤖 and `clipjob.py production <job> auto` is set. Not an entry point for clip orders.
version: 1.0.0
author: Hermes (IU) + Fix
license: MIT
metadata:
  hermes:
    tags: [google-flow, browser, cdp, chrome]
    related_skills: [shopee-clip]
---
# Flow driver (🤖 auto)

The browser mechanics from the retired `flow-shopee-clips` skill are kept intact in `references/`.
This file covers only how a 🤖 run is wrapped by `clipjob.py` (S = `/opt/data/skills/shopee-clip/scripts`).
The source of truth is the repo (`hermes-agent/skills/`); every sync overwrites this skill. Flow project state:
`/opt/data/clips/flow-state/<project-id>.json` (read it in step 0, write it during the run).

## Before anything
- **Read `references/flow-browser-env.md`** for the Chrome launch flags, profile, layout detection and
  download dirs. It is mandatory every session.
- The mechanics, step by step: `references/flow-steps.md` steps 0–8: project state, character pick, attaching
  references, typing the prompt, Start generation, wait, download, verify.
  - Its delivery steps 9–12 are **replaced by `clipjob.py deliver`**.
  - Its multi-scene review is **replaced by `clipjob.py ready`/`decide`**.
- Picker DOM recipes: `references/flow-picker-dom.md`, `templates/picker-attach-helpers.md`. Character creation (prompt + how to run it): `templates/character-prompt.md`. Failure catalogue:
  `references/pitfalls.md`. Tool-call cap: `references/session-cuts.md`. Flow-UI production facts moved from the
  house rules: `references/flow-production-notes.md`.
- To SEE a page region (chip row, zoom for vision): `scripts/cdp_shot.py <out.jpg> <x> <y> <w> <h> [scale]` to a
  file — never `Page.captureScreenshot` through a tool result (its base64 costs tens of thousands of tokens).
- **TRIAL (Fix 2026-11-24, next 🧑 / ✋ order only): a scene plate before shot 1** — Image tab, 0 credits,
  the set (+ her) with no product, used as shot 1's start frame: `/opt/data/skills/shopee-clip/references/scene-plate.md`.
  Switch back to the Video tab before `reserve`; it refuses shot 1 until `clipjob.py plate <job> used|skipped --why "…"`.
- **Model check before every `reserve`:** panel model = the shot's (`clipjob.py status` → `model`); credit line =
  `clipjob.py cost <job>` (Lite 10, no Length; Omni 3/s, `omni360` 1/s). A fresh project opens on Omni (30 cr):
  switch BEFORE typing (`references/flow-browser-env.md` → Model switch, Omni 360p); `reserve` cannot see it.
- **Chip identity after every attach = `scripts/chipcheck.py` (pixels, no vision):** exit 0 verified, 1 fix the
  attach, 3 = ONE vision read of that chip only. Recipe: `references/flow-browser-env.md` → chip's name.
- **Clicks that change nothing = routing:** CDP pointer events, `templates/character-prompt.md` → Running the create flow.

## The wrap — each step has its clipjob call
| Flow step | clipjob call |
|---|---|
| right before clicking Start generation for shot K | `S/clipjob.py reserve <job> K --wait`. Exit 4 = pacing: it slept ≤150 s (the terminal tool times out at 180 s), so run the same command again. Exit 1 = a rule refused: shot K-1 not rendered, shot K-1 in review with a failed gate (wait for Fix's ✅/🔁), or a regen Fix has not approved. **Never click Start on a non-zero exit.** |
| the submit went out (two signals: prompt cleared + button state) | `clipjob.py submitted <job> K [--credits N]` — add `--edit-id <id>` only when the real id is already known |
| the shot's tile is opened on its own `/edit/<id>` | `clipjob.py edit-id <job> K <id>` |
| Flow refused before rendering, or a Failed card | `clipjob.py submit-failed <job> K --reason "<card text>" [--credits-spent]`. With `--credits-spent` it sends Fix the 🔁 button for that shot itself. A refunded POLICY refusal: `references/pitfalls.md` → Policy refusal order (Omni 1.1 before any prompt edit) |
| a picker, chip, upload or CDP step failed (overlay empty, wrong chip, screenshot timeout) | `clipjob.py trouble <job> --step <picker\|chip\|upload\|cdp\|download> --reason "…"` |
| downloaded | `clipjob.py idcheck <job> K --raw <file>`, one vision read of it, then `ready <job> K --raw <file> --frame pass\|flag:<what> --identity match\|drift:<what>`. `pass: true` = the review went to Fix (`in_review`), not passed: `decide`, then `assemble-check` prove it |

**Fallback is decided by clipjob, not by you.** It fires on the first `unusual activity`, the second submit
failure in the job, or the second `trouble` on the same step. When an output says `"FALLBACK": true`:
1. Stop touching Flow and close Chrome with CDP `Browser.close`.
2. Send Fix one line: the reason, credits spent, shots left (taken from the output).
3. Run `clipjob.py pack <job>`.

The shopee-clip router takes over from there as 📝. Shots that already spent credits (`credits_spent_shots`)
are never re-packed unless Fix taps 🔁. A shot still rendering (`in_flight`) may finish: if it shows up in
Flow, download it and `ready` it.

Retrying by hand after a fallback, outside clipjob, is exactly what produced the rejects. Do not do it.

## Verifying a submitted render
- A submit is confirmed by the editor opening on a NEW `/edit/<id>` holding that shot's own phrase, found by enumerating the project tiles (see `references/flow-browser-env.md` → Desktop). Never conclude "not rendered" from a tile count, the first tile, or a 15-minute poll alone.
- **The tile's `NN%` progress text vanishing mid-render is normal, not a stall or a failure** — the tile re-renders its text while the render runs, so a poll keyed on that string returns `gone` minutes before the clip exists and reads as "render disappeared". Never poll on it and never report `ค้าง` from it: judge progress by opening the newest tile in the sidebar `Videos` list and reading `Total duration` (a `00:00:00` value = still rendering, a non-zero value = finished), with the shot's own phrase as the identity check. The thumbnail count also lags: it rises only when the render lands, and the mixed grid can stay at its baseline while the Videos list already holds the clip.
- **A placeholder edit id that was never replaced means the submit is UNVERIFIED, not rendered.** Prove it against the payload, not the grid: the media-list RPC check in `references/flow-browser-env.md` (grep the captured project list for the shot's own phrase); when that capture returns no sizeable body it proves nothing either way, so fall back to opening the newest tile and requiring the shot's own phrase in the editor plus an `/edit/<id>` outside the known set. When the phrase is nowhere in a sizeable payload, the shot never became an item — reset with `clipjob.py submit-failed <job> K --reason "…"` and NO `--credits-spent`, which returns the shot to `pending` and leaves `production=auto`, so the run can be re-driven. `reserve` refuses a shot still reading `submitted`, so an abandoned placeholder deadlocks the job; and do not run `fallback` just to hand over a pack you can send by message — once a job records a fallback it can never go back to `auto`.
- Run `submitted` without an id as soon as the submit goes out, and `clipjob.py edit-id <job> K <id>` once the tile is opened. Never invent a placeholder id and never edit the job JSON by hand: `pending-…` ids are stored as null, and the clip-log only takes real ids.
- When Fix taps 🔁 on shot K, clipjob drops shot K+1's unsent reservation. If shot K+1 already rendered, clipjob flags it (its start frame is gone) and asks Fix keep/regen itself, and `assemble-check` waits for that answer. A shot K+1 still rendering shows the same warning in its review message.

## Pace and memory
- clipjob enforces ≥300 s between submits across all jobs. Fill the wait with the review of the previous shot.
- Chrome plus Flow in this 4 GB container: close every other tab, and run no whisper or render while Chrome
  holds a heavy page.
- End of the run (or a fallback): CDP `Browser.close`, then verify `curl -s http://127.0.0.1:9222/json/version`
  returns nothing.
