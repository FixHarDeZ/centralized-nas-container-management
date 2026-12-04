# Hermes plugins owned by this repo

Not synced by `make hermes-skills` (that syncs `skills/` only). Install or update by hand, with no clip job open:

```sh
# from the repo root, for each plugin dir
COPYFILE_DISABLE=1 tar --exclude __pycache__ -C hermes-agent/plugins -cf - clip-vision-gate | ssh nas "sudo -n /usr/local/bin/docker exec -i -u hermes hermes-gateway tar -C /opt/data/plugins -xf -"
# once: add the name to plugins.enabled in /opt/data/config.yaml, then restart hermes-gateway (plugins load at boot)
```

- `clip-vision-gate` — `pre_tool_call` on `vision_analyze` only; asks `skills/shopee-clip/scripts/clipjob.py vision-gate`
  (rules live there and ship with the skills sync). Fails open.
