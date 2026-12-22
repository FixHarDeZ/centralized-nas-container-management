# Hermes plugins owned by this repo

Not synced by `make hermes-skills` (that syncs `skills/` only). Install or update by hand, with no clip job open:

```sh
# from the repo root, for each plugin dir
COPYFILE_DISABLE=1 tar --exclude __pycache__ -C hermes-agent/plugins -cf - clip-vision-gate | ssh nas "sudo -n /usr/local/bin/docker exec -i -u hermes hermes-gateway tar -C /opt/data/plugins -xf -"
# once: add the name to plugins.enabled in /opt/data/config.yaml, then restart hermes-gateway (plugins load at boot)
```

- `clip-vision-gate` — `pre_tool_call` on `vision_analyze` (asks `clipjob.py vision-gate`) and, while any job is open,
  on `terminal`/`execute_code`/`write_file`/`patch` (asks `clipjob.py tool-gate`: one blocked call with the wrap-up
  order past the 🎬 `TIMEBOX_MIN` or the 🧑/📦/✋ `POST_BOX_MIN` after the last approval, again every 60 work
  minutes; 0.3.0, 2026-12-08). Rules live in `skills/shopee-clip/scripts/clipjob.py` and
  ship with the skills sync; the shim itself needs a reinstall + restart. Fails open.
  0.4.0 (2026-12-14) adds the **turn gate**: `on_session_end` (a Telegram turn that ended by itself, also one out of
  tool calls) asks `clipjob.py turn-gate` 12 s later from a thread; on `continue` it counts the nudge
  (`turn-count`, `/opt/data/clips/turn-continue.json`), queues the text as the session's next turn
  (`ctx.inject_message`) and sends Fix one line (`turn-tell`). Rules: `skills/shopee-clip/scripts/turngate.py`
  (3 nudges per unchanged state, 10 per job). Needs in `config.yaml`:

  ```yaml
  plugins:
    entries:
      clip-vision-gate:
        allow_gateway_injection: true   # without it: "gateway injection denied" in the log and the turn just ends
  ```

  Every turn end with an open job logs one `turn gate:` line (`grep "turn gate" /opt/data/logs/agent.log`).
  Off switch: set `allow_gateway_injection: false` + restart, or write `clipjob.py wait <job> "<why>"` for one job.

  0.5.0 (2026-12-14) adds the **question gate**: before a `clarify` it asks `clipjob.py ask-gate`, which refuses a question
  that is already settled (mode named in his order, length, model, a separate "who runs Flow", a cleaner picture, an ASR
  note, "ทำต่อไหม" / "deliver ไหม") and returns the command that answers it. Rules: `skills/shopee-clip/scripts/askgate.py`; two
  refusals per job and kind, the third ask goes out (`/opt/data/clips/ask-gate.json`). Every clarify logs one `ask gate:`
  line (`grep "ask gate" /opt/data/logs/agent.log`).

  0.6.0 (2026-12-17) puts every gate under a **hard wall clock**: Hermes caps a `pre_tool_call` callback at 30 s and fails a
  timeout CLOSED (every tool refused ~60 s; screw-extractor 12-16 09:02, insta360 12-17 07:40). Each gate now runs on a
  4-worker pool; past `WALL_S` (5 s tool-gate, timeout + 1 s vision / ask) the hook returns "allow" and logs
  `gate … over its … wall clock`; any gate over 2 s logs `gate … took N s` (and a slow jobs-dir read its own line). The
  subprocess starts in its own session. The turn gate no longer nudges into that block: when the turn's last tool result
  is Hermes' timeout refusal, `turn-gate` answers `retry` and the shim asks once more 65 s later (`--no-retry`).

  0.7.0 (2026-12-19) stores a **💳 / 🆓 account tap at once**: `pre_gateway_dispatch` hands it to `clipjob.py account-tap` (saves,
  answers Fix, right buttons back up) and drops the message, so no LLM turn runs. Only Fix's own chat id + user id; anything
  that fails or takes over 10 s goes to IU as before (`clipjob.py decide --text`, which stays quiet when the tap is already
  answered). Hermes does not call this hook for a message sent while a turn is running: those are read back from
  `state.db` by `clipjob.py account-sweep` at every Telegram turn end and every 5 min from the `clip heartbeat` cron.
  No config key needed. Log: `grep "account tap\|account sweep" /opt/data/logs/agent.log`. Needs the skills sync first
  (an older `clipjob.py` has no `account-tap`: the shim logs it and IU handles the tap).

  0.7.1 (2026-12-20): a running `clipjob.py ai-wait` no longer switches the turn gate off, because a second clip may be IU's
  move during the upscale (`turn-gate` sees the waiter itself). Without it the overlap works, only unwatched in that time.

  0.7.2 (2026-12-22) guards **the clip system's own crons**: a `cronjob_manage` (or legacy `cronjob`) call that would
  update/pause/remove/cancel `clip heartbeat`, `flow credit daily` or `clip delivery watchdog` (by id from
  `/opt/data/cron/jobs.json`, or by name) asks `clipjob.py cron-gate`, open job or not. Refused unless Fix's own message in the
  last 30 min names the cron or says cron/ครอน. create/list/run/resume always pass. Cause: 12-22 07:22 Fix wrote «ยกเลิกงานเดิม»
  and IU removed the heartbeat and the watchdog with the cancel. Log: `grep "cron gate" /opt/data/logs/agent.log`.

## Local patches on third-party plugins (`patches/`)

Third-party plugins live as git clones in `/opt/data/plugins/` on the volume. Hermes rebuilds its runtime copy
(`/opt/data/runtime/provider-plugins/…`) from that clone at gateway start, so patch the clone, never the runtime copy, then
restart `hermes-gateway` with no clip job mid-render. A reinstall or `git checkout` of the clone drops the patch: re-apply with
`git apply` from the repo copy.

```sh
ssh nas "sudo -n /usr/local/bin/docker exec -i -u hermes -w /opt/data/plugins/antigravity-subscription-directsdk hermes-gateway git apply" \
  < hermes-agent/plugins/patches/antigravity-subscription-directsdk-1.0.35-no-effort-on-suffixed-id.patch
```

- `antigravity-subscription-directsdk-1.0.35-no-effort-on-suffixed-id.patch` (2026-12-21, on pin `6e46b46`): drop `--effort`
  when the resolved id already ends in `-<effort>` (`gemini-4-neon-low`). With both flags, agy (1.5.26 on 12-18, 1.6.1 on 12-21)
  now and then failed one turn mid-session with `invalid model selection (--model "gemini-4-neon-low" --effort "low"):
  --effort is not supported for model …`. Hermes reads that as model-not-found (no retry) and the turn falls back to mimo.
  Measured on agy 1.6.1: a bare `-low` id thinks as much as `-low --effort low` (649 vs 676 thinking tokens; `-high` 1478),
  on a fresh call and on `--conversation` resume. Upstream deprecated the provider in 1.0.36 and has no fix.
  **It does not stop the fallback:** on 12-21 22:36 the same event came back as `model gemini-4-neon-low is not recognized`
  (the agy model list had no Neon at that moment). The effort message was that event seen through the effort check.
  The patch only changes the text and stays because it is harmless.
  ⚠️ agy on the volume updates itself; the plugin notes that agy 1.2.x refused a suffixed id without `--effort`. After an agy
  update, run one provider call and check the agent.log line `API call #1: model=gemini-4-neon` (not mimo).
