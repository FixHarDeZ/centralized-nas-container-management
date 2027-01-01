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

This file covers only how a 🤖 run is wrapped by `clipjob.py` (S = `/opt/data/skills/shopee-clip/scripts`).
The source of truth is the repo (`hermes-agent/skills/`); every sync overwrites this skill. Flow project state:
`/opt/data/clips/flow-state/<project-id>.json` (read it in step 0, write it during the run).

## Before anything
- **Read `references/flow-browser-env.md`** (launch flags, profile, layout, download dirs) every session.
- The mechanics, step by step: `references/flow-steps.md` steps 0–8: project state, character pick, attaching
  references, typing the prompt, Start generation, wait, download, verify.
  - Its delivery steps 9–12 are **replaced by `clipjob.py deliver`**.
  - Its multi-scene review is **replaced by `clipjob.py ready`/`decide`**.
- **Desktop run:** `references/run-mechanics.md` (chips, prompt, Start, finished render, refused shot) + `templates/flow_agent_helpers.py`.
- Picker DOM recipes: `references/flow-picker-dom.md`, `templates/picker-attach-helpers.md` (narrow layout). Character creation (prompt + how to run it): `templates/character-prompt.md`. Failure catalogue:
  `references/pitfalls.md`. Tool-call cap: `references/session-cuts.md`. Flow-UI production facts moved from the
  house rules: `references/flow-production-notes.md`. Clicks / blank tab / fetch: `references/flow-tab-driving.md`.
- To SEE a page region (chip row, zoom for vision): `scripts/cdp_shot.py <out.jpg> <x> <y> <w> <h> [scale]` to a
  file — never `Page.captureScreenshot` through a tool result.
- **TRIAL (Fix 2026-11-24, next 🧑 / ✋ order only): a scene plate before shot 1** — Image tab, 0 credits,
  the set (+ her) with no product, used as shot 1's start frame: `/opt/data/skills/shopee-clip/references/scene-plate.md`.
  Switch back to the Video tab before `reserve`; it refuses shot 1 until `clipjob.py plate <job> used|skipped --why "…"`.
- **Which Flow project to open:** the `project_id` field of `/opt/data/clips/flow-state/<id>.json` (the newest, `Shopee Affiliate`, is the shared one): open `https://flow.google.com/project/<project_id>` with `new_tab(...)`, then close the home tab from `/json/list`. `flow_chrome.py up` without a URL leaves Flow's home page only.
- **Omni 10 s on the shared project (verified):** `flow_settings.py --seconds 10` through `uv run --with websocket-client` exits 0 and the trigger reads `Video · 360p · 10s`; the model is confirmed by opening the trigger and reading `button[aria-label="Select model family"]` (`Omni 1.2 Flash`), then closing the trigger with a real click. Only then open the picker.
- **Model check before every `reserve`:** panel model = the shot's (`clipjob.py status` → `model`); credit line =
  `clipjob.py cost <job>` (Lite 10, no Length; Omni 360p 1/s). Status says Omni without `360p` (= 720p, 3/s)
  and Fix never said 720p → `clipjob.py model <job> omni`. A fresh project opens on Omni (30 cr):
  switch BEFORE typing (`references/flow-browser-env.md` → Model switch); `reserve` cannot see it. Omni length:
  `scripts/flow_settings.py --seconds N` before EVERY shot (it persists; exit 0 = Flow shows N).
  The family button exists only while the panel is open. Panel closed: a trigger with `360p` and the shot's seconds = Omni (Lite has no 360p);
  `720p` proves nothing, open the panel.
- **What hangs in the prompt box = `scripts/chip_read.py` ONLY (pixels):** exit 0 ok, 1 fix the attach,
  3 = ONE vision read, 5 = no live box. Recipe: `references/flow-browser-env.md` → chip's name.
- **Clicks that change nothing = routing:** CDP pointer events, `templates/character-prompt.md` → Running the create flow.

## The wrap (run order: `flow-browser-env.md` → One-shot desktop run order)
| Flow step | clipjob call |
|---|---|
| right before clicking Start generation for shot K | `S/clipjob.py reserve <job> K --wait --chips <chip_read.py --out>` (K≥2: `startframe` first). Exit 4 = pacing: it slept ≤150 s (terminal cap 180 s): run the same command again. Exit 1 = a rule refused: do what it says (K-1 failed a gate = wait for Fix's ✅/🔁). **Never click Start on a non-zero exit.** |
| the submit went out (two signals: prompt cleared + button state) | `clipjob.py submitted <job> K [--credits N]` — add `--edit-id <id>` only when the real id is already known |
| the shot's tile is opened on its own `/edit/<id>` | `clipjob.py edit-id <job> K <id>` |
| Flow refused before rendering, or a Failed card | `clipjob.py submit-failed <job> K --reason "<card text>" [--credits-spent]`. "No tile yet" = refused for 12 min: keep looking. With `--credits-spent` it sends Fix the 🔁 button for that shot itself. A refunded POLICY refusal: `references/pitfalls.md` → Policy refusal order |
| a picker, chip, upload or CDP step failed (overlay empty, wrong chip, screenshot timeout) | `clipjob.py trouble <job> --step <picker\|chip\|upload\|cdp\|download> --reason "…"` |
| downloaded (never `ingest` it) | 360p: clip page open, `flow_upscale.py <raw>` (720p over it); then `clipjob.py idcheck <job> K --raw <file>`, one vision read of it, then `ready <job> K --raw <file> --frame pass\|flag:<what> --identity match\|drift:<what>`. `pass: true` = the review went to Fix (`in_review`), not passed: `decide`, then `assemble-check` prove it. |

**Fallback is decided by clipjob, not by you.** It fires on the first `unusual activity`, the second submit
failure in the job, or the second `trouble` on the same step. When an output says `"FALLBACK": true`:
1. Stop touching Flow, `flow_chrome.py down`.
2. Send Fix one line: the reason, credits spent, shots left (taken from the output).
3. Run `clipjob.py pack <job>`.

The shopee-clip router takes over from there as 📝. Shots that already spent credits (`credits_spent_shots`)
are never re-packed unless Fix taps 🔁. A shot still rendering (`in_flight`) may finish: if it shows up in
Flow, download it and `ready` it.

Never retry by hand after a fallback: it caused the rejects.

## Pace and memory
- clipjob enforces ≥300 s between submits across all jobs. Fill the wait with the review of the previous shot.
- Chrome plus Flow in this 4 GB container: close every other tab, and run no whisper or render while Chrome
  holds a heavy page.
- Chrome: only `python3 /opt/data/skills/flow-driver/scripts/flow_chrome.py up` / `down`, never your own launch.
  `down` at the end of the run or on a fallback.
