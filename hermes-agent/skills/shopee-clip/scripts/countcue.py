#!/usr/bin/env python3
"""A finger count and its number pills land on the words she counts with. Pure rules, stdlib only.

yoole-se-dryer 2026-12-24 (recipe rc-5, 3 เหตุผล นับนิ้ว): she says หนึ่ง 6.42, สอง 7.46, สาม 8.90 s. The prompt raised one finger from
4 s and asked for "two fingers and then three fingers in turn" in the last beat, so two fingers were up on หนึ่ง and three on สอง; the pill
"1" showed at 4.6-5.8 s.

  shots.json     one action per count, starting where the voice reaches it (`spoken_at`), said in the action (`as she says the first …`)
  plan.json      pills "1" / "2" / "3" are moved onto the measured words (`snap`, called by post_presenter and pilltime)
"""
import re

import thainum

OVERRIDE = "COUNT_OK"
WORDS = {1: "หนึ่ง", 2: "สอง", 3: "สาม", 4: "สี่", 5: "ห้า"}
EN = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, **{str(n): n for n in WORDS}}
NAME = {n: w for w, n in EN.items() if w.isalpha()}                      # words: Flow paints digits
ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}
FINGER_RE = re.compile(r"\b(one|two|three|four|five|[1-5])\s+(?:\w+\s+)?fingers?\b", re.I)
BEAT_RE = re.compile(r"\(\s*(\d+(?:\.\d+)?)\s*[-\u2013]\s*(\d+(?:\.\d+)?)")
# the ASR letters come without tone marks (post_presenter.norm): หนึ่ง is heard as หนึง. From 12-24 to 12-28 no pill was ever moved
TONES = re.compile("[\u0e48-\u0e4b]")
# every finger in one action: dr-walker 2026-12-27 `right = raised, fingers counting 1-2-3`
RUN_RE = re.compile(r"\b(?:count\w*|fingers?)\b[^.;]{0,24}?\b(?:1\s*(?:[-\u2013,/]|to|and)+\s*2|1\s*(?:-|\u2013|to)\s*[345]|one\s*(?:[-\u2013,/]|to|and)+\s*(?:two|three))\b", re.I)
CUE_RE = re.compile(r"\bas (?:she|he|they) (?:say|says|names|reaches|counts)\b", re.I)
PILL_RE = re.compile(r"^\s*([1-5])\b(?!\s*[\d.,%])")
TAIL = 0.4              # s of a shot after the last word
SLACK = 1.0             # s a beat may start off the estimate
LEAD, HOLD, GAP, MIN_LEN = 0.1, 0.9, 0.05, 0.8          # MIN_LEN = post_presenter drops a shorter pill


def chain(text, words=WORDS):
    """Char offsets [(start, end)] of หนึ่ง, สอง, สาม … counted in order, the tightest run of them (สองร้อยล้าน before หนึ่ง is not the
    count), [] when the line does not count to two."""
    best = []
    for first in (m.start() for m in re.finditer(words[1], text)):
        run, at = [(first, first + len(words[1]))], first + len(words[1])
        for n in range(2, len(words) + 1):
            i = text.find(words[n], at)
            if i < 0:
                break
            run.append((i, i + len(words[n])))
            at = i + len(words[n])
        if len(run) > 1 and (not best or len(run) > len(best) or len(run) == len(best) and run[-1][0] - run[0][0] < best[-1][0] - best[0][0]):
            best = run
    return best


def spoken_at(vo, seconds):
    """[s] where the voice reaches each count, by the share of letters before it; [] = the line does not count."""
    text = re.sub(r"\s+", "", thainum.digits_to_thai(vo or ""))
    total = max(1, thainum.spoken_len(text))
    return [round(thainum.spoken_len(text[:a]) / total * (seconds - TAIL), 1) for a, _ in chain(text)]


def spec_problems(spec, seconds):
    """seconds = [length of each shot]. -> [reason]"""
    out = []
    for k, (s, sec) in enumerate(zip(spec.get("shots") or [], seconds), 1):
        at = spoken_at(str(s.get("vo") or ""), float(sec or 0)) if sec else []
        acts = [str(a) for a in s.get("actions") or []]
        if run := next((m.group(0) for x in [*acts, *map(str, s.get("hands") or [])] if (m := RUN_RE.search(x))), None):
            each = " · ".join(f"… {NAME[n]} finger{'s' * (n > 1)}, as she says the {ORDINAL[n]} reason" + (f" (≈{at[n - 1]} s)" if len(at) >= n else "")
                              for n in range(1, max(2, min(len(at), 5)) + 1))
            out.append(f"shot {k}: «{run}» puts the whole count in one action: Flow shows one hand sign and stops there (dr-walker 12-27). One action, and one "
                       f"`hands` row, per count: {each}. {OVERRIDE}=1 only when Fix wants other timing")
            continue
        counts = [sorted({EN[m.lower()] for m in FINGER_RE.findall(a)}) for a in acts]
        if len(at) < 2 or len({n for c in counts for n in c}) < 2:
            continue
        why = []
        for a, c in zip(acts, counts):
            c = [n for n in c if n <= len(at)]
            beat = BEAT_RE.search(a)
            if len(c) > 1:
                why.append(f"one action shows {' and '.join(NAME[n] for n in c)} fingers")
            elif c and beat and abs(float(beat.group(1)) - at[c[0] - 1]) > SLACK:
                why.append(f"{NAME[c[0]]} finger(s) from {beat.group(1)} s, she says {WORDS[c[0]]} at ≈{at[c[0] - 1]} s")
            elif c and not CUE_RE.search(a):
                why.append(f"the action with {NAME[c[0]]} finger(s) names no moment")
        if why:
            ends = [*at[1:], float(sec)]
            want = " · ".join(f"({t:g}-{e:g} วิ) … {NAME[n]} finger{'s' * (n > 1)}, as she says the {ORDINAL[n]} reason" for n, (t, e) in enumerate(zip(at, ends), 1))
            out.append(f"shot {k}: the finger count is off the voice ({'; '.join(why)}). One action per count: {want} (yoole 12-24: two fingers "
                       f"were up on หนึ่ง). {OVERRIDE}=1 only when Fix wants other timing")
    return out


def count_times(chars, upto=len(WORDS)):
    """chars = [(normalised letter, t0, t1)] of the ASR -> [(t0, t1)] per count, [] when it did not hear her count. upto = the highest number that has
    a pill: without its tone mark สี่ is สี, a word of most lines."""
    words = {n: TONES.sub("", w) for n, w in WORDS.items() if n <= max(2, upto)}
    chars = [c for c in chars if not TONES.match(c[0])]
    return [(chars[a][1], chars[b - 1][2]) for a, b in chain("".join(c for c, _, _ in chars), words)]


def snap(pills, chars, end):
    """Scene pills [{"text", "start", "end"}] -> (the same list with the number pills on their words, [note]). A pill stays until the
    next number; one the voice leaves under MIN_LEN keeps its plan time."""
    num = {}
    for i, p in enumerate(pills):
        m = PILL_RE.match(str(p.get("text") or ""))
        if m:
            num.setdefault(int(m.group(1)), i)
    if not {1, 2} <= set(num):
        return pills, []
    at = count_times(chars, max(num))
    if len(at) < 2:
        return pills, ["number pills kept at the plan's times: the count was not heard in the voice"]
    out, notes = [dict(p) for p in pills], []
    for n, i in sorted(num.items()):
        if n > len(at):
            continue
        t0 = max(0.0, at[n - 1][0] - LEAD)
        t1 = at[n][0] - LEAD - GAP if n < len(at) and n + 1 in num else min(end, max(at[n - 1][1] + 0.3, t0 + HOLD))
        if t1 - t0 < MIN_LEN:
            notes.append(f"pill '{out[i]['text']}' kept at the plan's time: only {t1 - t0:.1f} s before the next number")
            continue
        if abs(out[i]["start"] - t0) > 0.05 or abs(out[i]["end"] - t1) > 0.05:
            notes.append(f"pill '{out[i]['text']}' moved onto the word: {out[i]['start']:.2f}-{out[i]['end']:.2f} -> {t0:.2f}-{t1:.2f} s")
        out[i].update(start=round(t0, 2), end=round(t1, 2))
    if not notes:
        return out, []
    for i, p in enumerate(out):                      # another pill makes room, or the plan stays as it was
        for n in sorted(set(num.values()) - {i}):
            q = out[n]
            if i in num.values() or p["start"] >= q["end"] or q["start"] >= p["end"]:
                continue
            p.update({"end": round(q["start"] - GAP, 2)} if p["start"] < q["start"] else {"start": round(q["end"] + GAP, 2)})
        if i not in num.values() and p["end"] - p["start"] < MIN_LEN:
            return pills, [f"number pills kept at the plan's times: on their words they leave no room for '{p['text']}'"]
    return out, notes
