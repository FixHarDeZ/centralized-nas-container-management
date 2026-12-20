#!/usr/bin/env bash
# Run one local review script INSIDE hermes-gateway on the NAS (read-only helpers).
#   rv.sh <script.py|script.sh> [args…]      .py → python3 (scale.py → uv + opencv), .sh → bash
# The script is piped over ssh (no scp on DSM) to /tmp/rv_<name> in the container; TZ = Bangkok.
set -euo pipefail
f="$1"; shift
[ -f "$f" ] || f="$(dirname "$0")/$f"      # a bare name = one of the helpers here
name="$(basename "$f")"
case "$name" in
  scale.py) run="cd /tmp && uv run -q --with 'opencv-python-headless<5' --with numpy python /tmp/rv_$name" ;;
  *.py)     run="cd /tmp && python3 /tmp/rv_$name" ;;
  *.sh)     run="bash /tmp/rv_$name" ;;
  *) echo "rv.sh: .py or .sh only" >&2; exit 2 ;;
esac
args=""; for a in "$@"; do args+=" $(printf '%q' "$a")"; done
ssh nas "sudo -n /usr/local/bin/docker exec -i -u hermes -e TZ=Asia/Bangkok hermes-gateway bash -lc \"cat > /tmp/rv_$name && $run$args\"" < "$f"
