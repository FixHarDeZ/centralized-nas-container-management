#!/usr/bin/env python3
"""Which shot of the board a headline belongs to, and when that shot is on screen. Pure rules, stdlib only.

12-26..12-28: 7 of 13 ✋ clips (tixx-carpet-cleaner-h8, chashu, hiksemi, seagull, yamaha, two TIXX) drew the headline of shot 1 at 7.8-8.5 s of a 10 s clip:
the recipe said "in the voice gap" and the only long gap is the tail. The words meant for the opening came when people had left.

  spans(report)          {shot number: [(t0, t1)]} in the finished clip; {} when the report does not know (nothing is asked then)
  board_shot(text, b)    the shot line that carries these words, or None
  outside(entry, …)      -> why this headline is not in its shot, or ""
"""
import os
import re

import boardread
import recipe

SLACK = 0.3
FILE_RE = re.compile(r"(?:shot|scene)[_-]?(\d+)", re.I)


def number(path, default):
    m = FILE_RE.search(os.path.basename(str(path or "")))
    return int(m.group(1)) if m else default


def spans(report):
    """product_build writes `shot_spans`; post_presenter's scenes have a start each."""
    out, report = {}, report or {}
    for r in report.get("shot_spans") or []:
        out.setdefault(int(r["k"]), []).append((float(r["start"]), float(r["end"])))
    if out:
        return out
    rows, end = report.get("scenes") or [], float(report.get("v_dur") or 0)
    starts = [float(s.get("global_start") or 0) for s in rows]
    for i, s in enumerate(rows):
        out.setdefault(number(s.get("video"), i + 1), []).append((starts[i], starts[i + 1] if i + 1 < len(rows) else end))
    return out


def _flat(t):
    return re.sub(r"[\W_]+", "", str(t or "").replace("\\N", " ").lower())


def board_shot(text, board):
    """1-based, only when exactly one shot line draws these words."""
    want, hits = _flat(text), []
    for k, ln in enumerate(boardread.shots(board), 1):
        drawn = [q for q in boardread.QUOTE_RE.findall(boardread.VO_RE.sub(" ", ln))]
        if want and any(_flat(q) == want or recipe.alike(q, text) >= 0.8 for q in drawn):
            hits.append(k)
    return hits[0] if len(hits) == 1 else None


def windows(text, board, report):
    """-> (shot number, [(t0, t1)]) the words belong in, or (None, []) when nothing says so or the clip is one shot."""
    where = spans(report)
    k = board_shot(text, board) if len(where) > 1 else None
    return (k, where[k]) if k in where else (None, [])


def inside(t0, t1, wins):
    return any(a - 0.05 <= t0 and t1 <= b + SLACK for a, b in wins)


def outside(entry, board, report):
    k, wins = windows(entry.get("text"), board, report)
    if not k or entry.get("shot_why") or any(a - SLACK <= float(entry["start"]) < b - SLACK for a, b in wins):
        return ""
    at = ", ".join(f"{a:g}-{b:g}" for a, b in wins)
    return (f"headline «{str(entry['text']).replace(chr(92) + 'N', ' ')}» starts at {float(entry['start']):g} s and the board gives it to shot {k} ({at} s): run `autogfx.py gfx` again with the "
            "same --headline, it finds the place in that shot by itself, then graphics_layer. HEADLINE_TIME_OK=1 only when Fix set the time")


def board_near(report_path):
    """board.txt beside the report, or one folder up (post/)."""
    d = os.path.dirname(os.path.abspath(report_path))
    for p in (os.path.join(d, "board.txt"), os.path.join(os.path.dirname(d), "board.txt")):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    return ""
