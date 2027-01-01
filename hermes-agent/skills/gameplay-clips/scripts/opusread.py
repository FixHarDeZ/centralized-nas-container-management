#!/usr/bin/env python3
"""Claude Opus 5.6 looks at a sheet: does the shot show the product that is sold, or is there other text burned into the footage.

Why a second reader (2026-12-24, same picture and same question to both, twice): mimo passed yoole's pink intake (sold: beige) and the
turned-grey riser cable, read the garbled MWE print as "850", and saw 1 of 3 frames with Japanese trailer subs. Opus 5.6 named all of
them. It is also stricter than Fix (corsair's extra fan badge: he liked the clip), so its answer is a note, never a stop.

Usage:
  opusread.py product <id_sheet.jpg> [--refs N]     N = how many panels on the left are listing pictures (default 1)
    -> {"verdict": "same|minor|wrong", "differences": ["<Thai, short>", ...]}
  opusread.py subs <sheet.jpg> [<sheet.jpg> ...]    tiles labelled `#<n>`
    -> {"tiles": [{"n": 12, "text": "...", "kind": "sub|title|logo|hud|scene"}]}
  opusread.py hands <scan sheet> [<scan sheet> ...]  clipjob.py scan_sheets: 10 unlabelled tiles a sheet, one per 0.5 s, one person at most
    -> {"tiles": 12, "over": [{"s": 1.5, "hands": 3, "where": "<Thai, short>"}], "faces": [0.5, 1.0]}   faces = a real person's face or head
    Why (2026-12-25): a third hand in rolling-cart-4tier (2.8 of 4 s) and hanze-uv35 went to Fix as "ผ่านครบ". Replay over 98 ✋ / 🧑 shots:
    4 flagged, all four true by eye (also fingertips at the frame edge in ergonoz-shaver-2 and screw-extractor-13pcs).
  Any failure (no login, no quota, timeout, no JSON) -> {"error": "..."}, exit 0: the caller goes on without it.

Runs the `claude` CLI on Fix's Claude subscription (CLAUDE_CODE_OAUTH_TOKEN, which Hermes leaves in the terminal's environment on purpose).
No tools are given to it: the picture is untrusted input. OPUSREAD_OFF=1 = no call at all (tests, or to save quota).
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

MODEL = os.environ.get("OPUSREAD_MODEL", "claude-opus-5-6")
CLI = "/opt/data/.local/bin/claude"
TIMEOUT_S = 75
MAX_LINES = 3
KINDS = ("sub", "title", "logo", "hud", "scene")

ASK_PRODUCT = (
    "{left} of ONE AI-made video that must show the same product. Compare the product only: not the scene, person, light, angle, size in "
    "the frame, caption graphics, or a part that is hidden or out of view. A lid, screen or moving part in another position is not a "
    "difference. List what a buyer would notice after opening the parcel: another form or colour of a part, a missing or extra part, a "
    "garbled or invented logo / print, or the product changing between the frames. Only what you can really see. "
    "verdict: \"wrong\" = the form, main colour or a main part is not the product sold, or its big brand print is garbled; \"minor\" = a "
    "small part, shade or small print differs; \"same\" = nothing. "
    "Write each difference in plain Thai for a shop owner, at most 70 characters, biggest first, at most 3, saying what the real one is "
    "and what the video shows. Answer JSON only: {{\"verdict\": \"same|minor|wrong\", \"differences\": [\"...\"]}}")
ASK_SUBS = (
    "Tiles of one game trailer; the yellow label over each tile is its number (#12). Find every tile where text or a logo is burned into "
    "the footage, also small, dim or cut lines at the bottom, in any language. kind: \"sub\" = a subtitle of speech, \"title\" = a title, "
    "date, rating, legal or marketing line, \"logo\" = a studio / game / platform logo, \"hud\" = the game's own interface, \"scene\" = "
    "lettering that belongs to the world (a sign, a shirt). Do not guess at text in a texture. Answer JSON only: "
    "{\"tiles\": [{\"n\": 12, \"text\": \"...\", \"kind\": \"sub\"}]}, an empty list when there is none.")

ASK_HANDS = (
    "Frames of ONE AI-made product video in time order, left to right, then the next row: tile 1, 2, 3 ... At most one person is in it, so a "
    "frame can show at most TWO hands. Look at every tile on its own and list each separate hand or forearm you can really see, also half "
    "hidden behind the product, cut by the frame edge, small or blurred: where it is and which way its arm comes from. Then count them. Do "
    "not count a reflection or a picture printed on the product. A black tile is empty: leave it out. When a tile has more than two, "
    "\"extra\" = in plain Thai, at most 40 characters, where the hand that does not belong is. "
    "\"face\" = true when any part of the head of a real person in the scene is in the tile (face, chin, hair, the back of the head), also cut by the "
    "frame edge or blurred; a face printed on a product or a box, a doll, a toy, a screen or a reflection is false. Answer JSON only: "
    "{\"tiles\": [{\"n\": 1, \"hands\": [\"left edge, on the handle\", \"...\"], \"count\": 2, \"extra\": \"\", \"face\": false}]}")
TILES_PER_SHEET, TILE_S = 10, 0.5


def left_of(refs):
    if refs <= 1:
        return "The leftmost panel is the shop's listing picture of the real product. The other panels are frames"
    return f"The {refs} leftmost panels are the shop's listing pictures of the real product. The other panels are frames"


def cli():
    return shutil.which("claude") or (CLI if os.path.exists(CLI) else None)


def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def answer_of(stdout):
    """The `result` event of a stream-json run -> its text. A login or quota message comes back as a result with is_error."""
    for line in reversed((stdout or "").splitlines()):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("type") == "result":
            if d.get("is_error"):
                raise RuntimeError(str(d.get("result") or d.get("subtype") or "error")[:140])
            return d.get("result") or ""
    raise RuntimeError("no answer")


def ask(image, text, run=subprocess.run):
    exe = cli()
    if os.environ.get("OPUSREAD_OFF"):
        raise RuntimeError("off")
    if not exe:
        raise RuntimeError("no claude command")
    if os.path.isdir("/opt/data") and not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        raise RuntimeError("no CLAUDE_CODE_OAUTH_TOKEN here")        # a failed login would touch the stored one
    with open(image, "rb") as f:
        pic = base64.b64encode(f.read()).decode()
    msg = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/png" if image.lower().endswith(".png") else "image/jpeg",
                                     "data": pic}}, {"type": "text", "text": text}]}}
    with tempfile.TemporaryDirectory() as empty:                     # no CLAUDE.md, no project files
        p = run([exe, "-p", "--model", MODEL, "--effort", "medium", "--tools", "", "--setting-sources", "", "--strict-mcp-config",
                 "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"],
                input=json.dumps(msg) + "\n", capture_output=True, text=True, timeout=TIMEOUT_S, cwd=empty)
    d = parse_json(answer_of(p.stdout))
    if d is None:
        raise RuntimeError("no JSON in the answer")
    return d


def product(sheet, refs=1, ask=ask):
    d = ask(sheet, ASK_PRODUCT.format(left=left_of(refs)))
    lines = [" ".join(x.split()) for x in d.get("differences") or [] if isinstance(x, str) and x.strip()][:MAX_LINES]
    v = d.get("verdict")
    if v not in ("same", "minor", "wrong") or (v != "same" and not lines):
        raise RuntimeError(f"odd answer: {str(d)[:100]}")
    return {"verdict": v, "differences": [] if v == "same" else lines}


def subs(sheets, ask=ask):
    """Every sheet in its own call, side by side. One that fails is named: its tiles were not read."""
    def one(s):
        try:
            return ask(s, ASK_SUBS).get("tiles") or [], None
        except Exception as e:
            return [], f"{os.path.basename(s)}: {type(e).__name__}: {e}"[:160]
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(one, sheets))
    tiles = [{"n": int(str(t["n"]).lstrip("#")), "text": str(t.get("text") or ""), "kind": t["kind"]} for rows, _ in got for t in rows
             if isinstance(t, dict) and t.get("kind") in KINDS and str(t.get("n", "")).lstrip("#").isdigit()]
    failed = [e for _, e in got if e]
    return {"tiles": tiles, **({"failed": failed} if failed else {})}


def hands(sheets, ask=ask):
    """Tiles with more than two hands, and the seconds with a face -> {"tiles": read, "over": [{"s", "hands", "where"}], "faces": [s]}. A sheet that cannot be read is an error: a
    half-read shot must not look clean."""
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(lambda s: ask(s, ASK_HANDS).get("tiles") or [], sheets))
    over, faces, read = [], [], 0
    for i, tiles in enumerate(got):
        for t in tiles:
            if not isinstance(t, dict) or not str(t.get("n", "")).isdigit() or not str(t.get("count", "")).isdigit():
                continue
            read += 1
            at = (i * TILES_PER_SHEET + int(t["n"]) - 1) * TILE_S
            if t.get("face") is True:
                faces.append(at)
            if int(t["count"]) > 2:
                over.append({"s": at, "hands": int(t["count"]),
                             "where": " ".join(str(t.get("extra") or "").split())[:60]})
    if not read:
        raise RuntimeError("no tile was read")
    return {"tiles": read, "over": over, "faces": sorted(faces)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("product", "subs", "hands"))
    ap.add_argument("sheets", nargs="+")
    ap.add_argument("--refs", type=int, default=1)
    a = ap.parse_args(argv)
    try:
        res = product(a.sheets[0], a.refs) if a.what == "product" else {"subs": subs, "hands": hands}[a.what](a.sheets)
    except Exception as e:                       # never a block
        res = {"error": f"{type(e).__name__}: {e}"[:200]}
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
