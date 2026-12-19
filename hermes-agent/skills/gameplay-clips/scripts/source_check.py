#!/usr/bin/env python3
"""Gate for 🎬 product footage: is this video really the model being sold, and from the brand itself?

A brand video of the wrong model (VITURE Pro vs Pro 2 XR, a 10 kg vs 12 kg washer) sells the buyer a
different product. Run this on every candidate source BEFORE downloading or cutting it.

Usage:
  python3 source_check.py <url> --model "Pro 2 XR" [--model "VITURE"] [--brand VITURE] [--search "ytsearch5:VITURE Pro 2 XR"]
  --model   tokens that must ALL appear in the title or description (case/space/hyphen-insensitive:
            "Pro 2 XR" matches "Pro2 XR" and "PRO-2-XR")
  --brand   the channel name (or uploader) must contain it -> official=true; otherwise official=false
            and the video is a third-party upload (reviewers, resellers) = do not use without Fix's OK.
            One exception (Fix 2026-12-19): a Dailymotion copy of the official trailer / film -> rehost=true, ok
  --search  instead of one url, list the first results of a yt-dlp search with a verdict each

Prints JSON; exit 0 = model matches and official, 3 = mismatch or not official, 2 = error (`result` blocked = YouTube refused
every try of ytget.py, which says nothing about the video).
A pass is necessary, not sufficient: still vision-check frames for the model (badge, shape, ports)
against Fix's listing photos — titles can be generic ("VITURE XR glasses"). A rehost: also check that it is the whole official
film (its own title card), with no uploader's mark over it.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ytget  # (the retries: a bot check is per request, never an answer about the video)


REHOST_RE = re.compile(r"trailer|teaser|official|launch film|commercial|announcement|ตัวอย่าง|โฆษณา", re.I)
OWN_WORK_RE = re.compile(r"\breview|unbox|hands[- ]?on|reaction|walkthrough|let'?s play|longplay|รีวิว|แกะกล่อง", re.I)


def norm(s):
    return re.sub(r"[^0-9a-z฀-๿]+", "", (s or "").lower())


def verdict(meta, models, brand=None):
    text = norm(f"{meta.get('title', '')} {meta.get('description', '')}")
    missing = [m for m in models if norm(m) not in text]
    who = f"{meta.get('channel') or ''} {meta.get('uploader') or ''}"
    official = bool(brand) and norm(brand) in norm(who)
    title = meta.get("title") or ""
    rehost = (not official and "dailymotion.com" in (meta.get("webpage_url") or "") and bool(REHOST_RE.search(title))
              and not OWN_WORK_RE.search(title))
    return {"ok": not missing and (official or rehost), "rehost": rehost, "title": meta.get("title"), "channel": meta.get("channel") or meta.get("uploader"),
            "url": meta.get("webpage_url"), "duration": meta.get("duration"), "missing_tokens": missing,
            "official": official}


def _has_rows(out):
    return any(x.strip().startswith("{") for x in out.splitlines())


def fetch(target, many=False, job=""):
    # metadata only: without --ignore-no-formats-error yt-dlp aborts on "Requested format is not available"
    # (no JS runtime in the container) before printing anything (seen 2026-11-10)
    # a search keeps what it found: yt-dlp exits 1 when one hit of eight was refused
    r = ytget.run(["--skip-download", "--ignore-no-formats-error", "-J" if not many else "-j"], target,
                  "search" if many else "meta", job, have=_has_rows, deadline=240, call_s=180)
    rows = [json.loads(x) for x in r["stdout"].splitlines() if x.strip().startswith("{")]
    if not rows:
        raise SystemExit(json.dumps({"ok": False, "result": r["result"], "tries": r["tries"], "error": r["error"],
                                     "next": ytget.NEXT[r["result"]].format(job=job or "<job>")}, ensure_ascii=False))
    return rows if many else rows[:1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?")
    ap.add_argument("--model", action="append", required=True)
    ap.add_argument("--brand")
    ap.add_argument("--search")
    ap.add_argument("--job", default="", help="the clip job (default: the workdir this runs in)")
    a = ap.parse_args()
    if not (a.url or a.search):
        ap.error("give a url or --search")
    try:
        metas = fetch(a.search, True, a.job) if a.search else fetch(a.url, job=a.job)
    except SystemExit as e:
        print(e.code)
        return 2
    out = [verdict(m, a.model, a.brand) for m in metas]
    print(json.dumps(out if a.search else out[0], ensure_ascii=False, indent=1))
    return 0 if all(v["ok"] for v in out) and out else 3


if __name__ == "__main__":
    sys.exit(main())
