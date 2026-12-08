#!/bin/bash
#
# Status line for `agy` (Antigravity CLI) on the desk:
#
#   Gemini 4 Neon (High) · ctx 3%
#   5h 1% ↻4h50m · wk 1% ↻6d · cr 0
#
# Plan quota comes from the JSON agy pipes to a statusLine command (`quota`,
# keyed by bucket: gemini-5h, gemini-weekly, 3p-5h, 3p-weekly — 3p is the
# Claude/GPT group). Shown as % used, the way the Claude rows and the page's
# chip show it. The row follows the model in use: a Claude or GPT model
# shows the 3p group.
#
# AI credits are not in that JSON. upload.py reads them with
# `agy -p /credits` for the page's chip and leaves the number in
# ~/.gemini/antigravity-cli/desk-credits.json; this only reads that file
# (agy kills a status line command after 5 s, and runs it every 300 ms).
#
# Lives in the image (/opt/ai-deck), wired in by entrypoint.sh, for the same
# reason statusline.sh does: a named volume is only seeded while empty.
# Needs bash + jq, both in the image.

input=$(cat)
RESET=$'\033[0m'
DIM=$'\033[2m'
YELLOW=$'\033[93m'
RED=$'\033[91m'
CYAN=$'\033[96m'

credits_file="${AGY_CREDITS_FILE:-$HOME/.gemini/antigravity-cli/desk-credits.json}"
credits=""
if [ -r "$credits_file" ]; then
    credits=$(jq -r '.remaining_credits // empty' "$credits_file" 2>/dev/null)
fi

# One jq pass. Unit-separated, not tabs: tab is IFS whitespace, so read would
# collapse an empty field and shift every value after it.
IFS=$'\x1f' read -r model ctx p5 r5 pw rw < <(echo "$input" | jq -r '
    def group: if ((.model.id // "") + (.model.display_name // "") | test("claude|gpt"; "i"))
               then "3p" else "gemini" end;
    def used(k): if (.quota[k].remaining_fraction | type) == "number"
                 then ((1 - .quota[k].remaining_fraction) * 100 | round | tostring) else "" end;
    def left(k): (.quota[k].reset_in_seconds // 0) as $s
                 | if (.quota[k].reset_time // "" | startswith("1970")) then "" else ($s | tostring) end;
    group as $g
    | [ (.model.display_name // .model.id // "agy"),
        ((.context_window.used_percentage // "") | tostring),
        used($g + "-5h"), left($g + "-5h"),
        used($g + "-weekly"), left($g + "-weekly") ] | join("\u001f")' 2>/dev/null)

fmt_reset() {
    local s=$1
    [ -z "$s" ] && return
    if [ "$s" -le 0 ] 2>/dev/null; then printf ' ↻now'; return; fi
    local d=$((s / 86400)) h=$(((s % 86400) / 3600)) m=$(((s % 3600) / 60))
    if [ "$d" -gt 0 ]; then printf ' ↻%dd' "$d"
    elif [ "$h" -gt 0 ]; then printf ' ↻%dh%dm' "$h" "$m"
    else printf ' ↻%dm' "$m"; fi
}

paint() {   # label pct reset
    [ -z "$2" ] && return
    local color=""
    if [ "$2" -ge 95 ] 2>/dev/null; then color=$RED
    elif [ "$2" -ge 80 ] 2>/dev/null; then color=$YELLOW; fi
    printf '%s%s%s %s%s%%%s%s%s%s' "$DIM" "$1" "$RESET" "$color" "$2" "$RESET" "$DIM" "$(fmt_reset "$3")" "$RESET"
}

line1="${CYAN}${model:-agy}${RESET}"
if [ -n "$ctx" ]; then
    line1+="${DIM} · ctx $(printf '%.0f' "$ctx" 2>/dev/null || echo "$ctx")%${RESET}"
fi
printf '%s\n' "$line1"

parts=()
five=$(paint 5h "$p5" "$r5"); [ -n "$five" ] && parts+=("$five")
week=$(paint wk "$pw" "$rw"); [ -n "$week" ] && parts+=("$week")
[ -n "$credits" ] && parts+=("${DIM}cr${RESET} ${credits}")
if [ "${#parts[@]}" -gt 0 ]; then
    out="${parts[0]}"
    for part in "${parts[@]:1}"; do out+="${DIM} · ${RESET}${part}"; done
    printf '%s\n' "$out"
fi
exit 0
