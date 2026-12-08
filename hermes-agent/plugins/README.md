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
