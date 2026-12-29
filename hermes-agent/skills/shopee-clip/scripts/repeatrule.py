#!/usr/bin/env python3
"""The big letters and the last words of a clip are not those of the clips before it. Pure rules, stdlib only.

Review 2026-12-25: three camping clips in one day all said «สายแคมป์ต้องมี», and three voices of that day closed on «…ตัวนี้จบเลย». The hook has had
its rotation since 12-12 (Fix: «hook ซ้ำซากมาก»); the headline and the close had none. `clipjob.py board` compares them with the boards of the
last WINDOW clips (not cancelled, not the twin, not the same product).
"""
import re

import boardread
import recipe

OVERRIDE = "REPEAT_OK"
WINDOW = 10
SAME_HEADLINE = 0.7
SAME_CLOSE = 9            # letters both lines end on. 158 real boards: 9 refuses 11 of them, each on a stock close; 5 refuses 27 and ordinary words
CLAN_RE = re.compile(r"^สาย.{1,24}?ต้อง")
_TAIL = re.compile(r"(?:นะ)?(?:ค่ะ|คะ|ครับ|คับ|จ้า|จ้ะ)?[\s!.…ๆ]*$")


def _letters(s):
    return "".join(re.findall(r"[a-z0-9ก-๙]", _TAIL.sub("", (s or "").strip().lower()))).replace("ๆ", "")


def _common_end(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[-1 - k] == b[-1 - k]:
        k += 1
    return a[len(a) - k:].lstrip("ะาำิีึืฺุู็่้๊๋์ํ๎") if k else ""


def headlines(board):
    return [h.strip() for h in recipe.HEADLINE_RE.findall(board or "")]


def own_voice(board):
    """The voice without the 3D insert's phrases: two fans open on the same motor, and insertvoice.py writes both boards."""
    stock = set(boardread.insert(board))
    return [v for v in boardread.voice(board) if v not in stock]


def problems(board, others):
    """others = [(job, board text)], newest first."""
    old = [(job, h) for job, text in others for h in headlines(text)]
    said = [(job, _letters(v)) for job, text in others for v in own_voice(text)]
    out = []
    for h in headlines(board):
        hit = next(((job, o) for job, o in old if recipe.alike(h, o) >= SAME_HEADLINE or _letters(h) == _letters(o)), None)
        clan = CLAN_RE.match(h) and next(((job, o) for job, o in old if CLAN_RE.match(o)), None)
        if hit or clan:
            job, o = hit or clan
            out.append(f"headline «{h}» " + (f"was on {job}" if hit else f"is the frame `สาย…ต้อง…` of {job} («{o}»)"))
    for v in own_voice(board):
        mine = _letters(v)
        hit = next(((job, end) for job, o in said if len(end := _common_end(mine, o)) >= SAME_CLOSE), None)
        if hit:
            out.append(f"the line «…{v[-24:]}» closes on «{hit[1]}» like {hit[0]}")
    if not out:
        return []
    return ["; ".join(out) + f". The last {WINDOW} clips' headlines are used up: " + (" / ".join(dict.fromkeys(o for _, o in old)) or "none")
            + ". Write what only THIS product does (a number, a part, the moment it helps), and let the voice end on that point. "
            f"{OVERRIDE}=1 only when Fix wrote that line"]
