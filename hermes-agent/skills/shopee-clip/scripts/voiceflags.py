#!/usr/bin/env python3
"""What a speech check may ask Fix, and what it settles itself. Stdlib only; post_presenter.py calls it per scene.

Fix 2026-12-14: "ด่านตรวจให้ confirm หลายรอบเกินไป". 12-01..12-14 the speech flags were 26 questions and 94 waiting
minutes for 20 "ส่งเลย" and one change (the dropped "2" below). So:

  settled here (a note): a word whisper spelled its own way, a timing it had to interpolate, a phrase half heard, a
      short sound that is not in the script; a phrase Flow never said loses its sub (a sub over silence)
  never dropped: a phrase one of the two passes did hear. mat-xpe-mom-2 12-14 shipped "แผ่นนุ่มหนา ซม." because the
      prompted pass lost the "2" the free pass had heard: its text joins the next phrase
  a question (a flag): she says a price or a link line, or most of the scene is not the script
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thainum  # noqa: E402

PRICE_RE = re.compile(r"฿|\$|%|บาท|ราคา|ส่วนลด|ลด\s*\d|เปอร์เซ็?น|โปรโมชั่?น|\b(?:price|sale|baht|discount|promo)\b", re.I)
LINK_RE = re.compile(r"ลิ[่้]?ง[กค]|\blink\b|(?:ใต้|ไต้|ต้าย|ไต)\s*คลิป|คำอธิบาย|พิกัด|ตะกร้า", re.I)   # whisper's spellings
SILENT_SHARE = 0.6        # of a phrase's guessed window: nothing was said there
CER_MAX = 0.5             # character error of the free pass over the whole scene (a normal scene: 0.04-0.35)
UNSAID_MAX = 0.5          # share of the script's letters that neither pass heard


def silent_share(t0, t1, sil):
    if t1 <= t0:
        return 0.0
    return sum(max(0.0, min(t1, b) - max(t0, a)) for a, b in sil) / (t1 - t0)


def settle(phr, sil):
    """The prompted alignment after the free one was read -> (phrases for the subs, notes). A SKIPPED phrase the free
    pass heard, or a bare number (never shown without it: "หนา ซม."), joins its neighbour; a `fallback` phrase over
    silence becomes SKIPPED (its sub goes)."""
    notes, out, carry = [], [], []
    for p in phr:
        q = dict(p)
        heard, num = q.get("free_status") in ("matched", "partial"), thainum.is_number(q["text"])
        if q["status"] == "fallback" and not heard and not num and silent_share(q["t0"], q["t1"], sil) >= SILENT_SHARE:
            q["status"] = "SKIPPED"
            notes.append(f"'{q['text']}' was never said (silence {q['t0']:.2f}-{q['t1']:.2f} s): its sub is removed")
        elif q["status"] == "SKIPPED" and (heard or num):
            carry.append(q["text"])
            notes.append(f"'{q['text']}' has no time of its own: shown with the phrase next to it")
            continue
        elif q["status"] == "SKIPPED":
            notes.append(f"'{q['text']}' was not heard: no sub for it")
        if carry and q["status"] != "SKIPPED":
            q["text"], carry = " ".join([*carry, q["text"]]), []
        out.append(q)
    if carry:                                       # the last phrase: it joins the one before
        last = next((q for q in reversed(out) if q["status"] != "SKIPPED"), None)
        if last:
            last["text"] = " ".join([last["text"], *carry])
    return out, notes


def judge(phr, ins, cer, asr_text, script, okp=(), oki=()):
    """-> (flags, notes) of one scene. okp / oki = what post_presenter.auto_ok already explained."""
    flags, notes = [], []
    for i, p in enumerate(phr):
        if i in okp:
            continue
        if p["status"] == "partial":
            notes.append(f"'{p['text']}' {p['ratio']:.0%} heard @{p['t0']:.2f}-{p['t1']:.2f} s: sub kept as scripted")
        elif p["status"] == "fallback":
            notes.append(f"'{p['text']}' timing interpolated {p['t0']:.2f}-{p['t1']:.2f} s: sub kept as scripted")
    for i, x in enumerate(ins):
        if i not in oki:
            notes.append(f"a sound '{x['asr']}' @{x['t0']}-{x['t1']} s is not in the script: no sub")
    said = " ".join([asr_text or "", *[x["asr"] for x in ins]])
    price = PRICE_RE.search(said)
    if price and not PRICE_RE.search(script):
        flags.append(f"she says a price / discount word ('{price.group(0)}') that is not in the script")
    link = LINK_RE.search(said)
    if link and not LINK_RE.search(script):
        flags.append(f"she says a link line ('{link.group(0)}') that is not in the script")
    n = sum(len(p["text"]) for p in phr) or 1
    unsaid = sum(len(p["text"]) for i, p in enumerate(phr) if i not in okp and p["status"] in ("SKIPPED", "fallback")
                 and p.get("free_status") in ("SKIPPED", "fallback", "unmatched")) / n
    if cer > CER_MAX or unsaid > UNSAID_MAX:
        flags.append(f"most of the line is not the script (letters wrong {cer:.0%}, not heard {unsaid:.0%}); Flow said: "
                     f"'{(asr_text or '').strip()[:120]}'")
    return flags, notes
