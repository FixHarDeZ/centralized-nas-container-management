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
