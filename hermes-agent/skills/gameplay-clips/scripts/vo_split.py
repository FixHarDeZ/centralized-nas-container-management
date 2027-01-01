"""Where to cut a whole-script Gemini take into phrases.

Why (2026-11-17, dragonddogma2-sw2-gameplay): the old cut = quietest 20 ms within +-0.35 s of a
character-proportion estimate. The estimate ran 0.3-0.5 s late, so the real line pause (0.42-0.65 s)
fell outside the window and the cut snapped to the 60 ms closure of a stop consonant INSIDE a word
("ดรา|ก้อน", "โลก|เปิด"). gen_vo_natural then put `gap_after` there = a 0.5 s hole mid-word.

Gemini pauses at every newline of the script, and those pauses are the longest silences in the take.
So the cuts are chosen from real pauses: an ordered set of N-1 pauses that maximises
sum(pause length) - SLOPE * sum(|pause middle - estimate|). Cut = middle of the pause.

2026-12-24: a script full of English/number words (AM4, Ryzen, 5500X3D) is heard as shorter or longer letters than
it is written, the estimates slid 0.3-0.6 s and pick took a long pause INSIDE phrase 2. `text_fit` adds what the ASR
heard on each side of a pause: words that match the end of this phrase and the start of the next one.
"""
import difflib
import os
import re
import sys

import numpy as np

# thainum lives with the shopee-clip scripts (one copy for both aligners)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shopee-clip", "scripts"))
import thainum  # noqa: E402

FRAME = 0.01        # s per envelope frame
REL_DB = -24.0      # a frame is quiet when it is this far below the take's p95 loudness
MIN_RUN = 0.06      # s; shorter quiet runs are ignored
REACH = 1.5         # s; a pause further than this from its estimate is never used for it
SLOPE = 0.3         # s of pause length worth giving up per s of distance from the estimate
REAL_PAUSE = 0.15   # s; a cut in a shorter run is likely inside a word -> warn


# stokke-bedbox 2026-12-31: Whisper lost the take at 6.3 s and gave one letter 10.6 s ('้' 6.32-16.96); every boundary after it slid and subs 2-4
# came 3-4 s after the voice. The longest word of the 18 healthy takes of 12-25..01-01 is 1.0 s
LOST_S = 2.0
# the fastest line over the slowest: 1.9 at most on 30 healthy clips, 4.2 on bedbox
SPREAD_MAX = 2.6
SPREAD_LETTERS = 12  # a shorter line («เดี๋ยวนะ») is drawn out on purpose: not judged


def lost(words, total, runs=()):
    """Longest stretch (s) of the take the ASR gives no usable word for: a word longer than LOST_S, or voice with no word on it at all."""
    at, worst = 0.0, 0.0
    for a, b in [*((a, b) for _, a, b in words if b - a <= LOST_S), (total, total)]:
        quiet = sum(max(0.0, min(a, y) - max(at, x)) for x, y in runs)
        worst = max(worst, a - at - quiet)
        at = max(at, b)
    return round(worst, 2)


def spread(cuts, total, says):
    """Fastest line over slowest (letters per second) when the take is cut at `cuts`; 1.0 when fewer than two lines are long enough to judge."""
    edges = [0.0, *cuts, total]
    rate = [n / max(0.01, b - a) for a, b, n in ((a, b, len(x.replace(" ", ""))) for a, b, x in zip(edges, edges[1:], says)) if n >= SPREAD_LETTERS]
    return round(max(rate) / min(rate), 2) if len(rate) > 1 else 1.0


def pauses(mono, sr):
    """Quiet runs of a mono float/int take -> [(start_s, end_s)]."""
    win = int(FRAME * sr)
    n = len(mono) // win
    if n == 0:
        return []
    x = np.asarray(mono[:n * win], np.float64).reshape(n, win)
    db = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-9)
    quiet = db < np.percentile(db, 95) + REL_DB
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * FRAME >= MIN_RUN:
                runs.append((i * FRAME, j * FRAME))
            i = j
        else:
            i += 1
    total = n * FRAME
    # leading/trailing silence is not a phrase boundary
    return [(a, b) for a, b in runs if a > 0.05 and b < total - 0.05]


def pick(runs, estimates, fit=None):
    """Choose one run per estimate, in order, no run used twice. fit = text_fit(...): seconds of bonus per (estimate, run).
    -> list of (cut_s, run_len_s) or None when there are fewer usable runs than estimates."""
    k, m = len(estimates), len(runs)
    if k == 0:
        return []
    if m < k:
        return None
    mid = [(a + b) / 2 for a, b in runs]
    ln = [b - a for a, b in runs]
    NEG = -1e18

    def score(i, j):
        d = abs(mid[j] - estimates[i])
        return NEG if d > REACH else ln[j] - SLOPE * d + (fit[i][j] if fit else 0.0)

    best = [[NEG] * m for _ in range(k)]
    back = [[-1] * m for _ in range(k)]
    for j in range(m):
        best[0][j] = score(0, j)
    for i in range(1, k):
        run_max, run_arg = NEG, -1
        for j in range(m):
            if j - 1 >= 0 and best[i - 1][j - 1] > run_max:
                run_max, run_arg = best[i - 1][j - 1], j - 1
            s = score(i, j)
            if run_max > NEG / 2 and s > NEG / 2:
                best[i][j] = run_max + s
                back[i][j] = run_arg
    j = max(range(m), key=lambda c: best[k - 1][c])
    if best[k - 1][j] <= NEG / 2:
        return None
    out = []
    for i in range(k - 1, -1, -1):
        out.append((mid[j], ln[j]))
        j = back[i][j]
    return out[::-1]


def estimate_bounds(words, says):
    """Boundary estimate after each phrase but the last: the end time of the ASR word where the cumulative
    spoken length reaches that phrase's share of the script. Both sides count SPOKEN letters (thainum): the
    `say` line spells numbers in Thai words while Whisper writes digits ("175" = 3 chars vs 19), which slid
    every estimate after a number early (ps2-hdd-175 2026-11-24: sub 1 cut at 1.38 s, spoken until 3.55 s).
    words: [(text, t0, t1)] as Whisper gives them (a number may come split: ' 22', '5')."""
    ws = [(t1, thainum.spoken_len(text) or 1) for text, _, t1 in thainum.merge_digit_tokens(words)]
    tot_asr = sum(k for _, k in ws)
    say = [thainum.spoken_len(x) or 1 for x in says]
    tot = sum(say)
    est, acc = [], 0
    for n in say[:-1]:
        acc += n
        target = acc / tot * tot_asr
        c, t = 0, ws[-1][0]
        for end, k in ws:
            c += k
            if c >= target:
                t = end
                break
        est.append(float(t))
    return est


FIT_N = (3, 5, 8)   # letters compared on each side of a pause; short ones first, so a match one word away does not count
FIT_W = 0.6         # s of pause length a perfect text match on both sides is worth
FIT_MIN = 0.15      # less is noise (Whisper wrote both sides in English: cm-mwe-gold-v4-1000, 0.06 beat 0.02 and split เกรด|โกลด์)


def text_fit(runs, words, says):
    """[[bonus_s per run] per boundary]: how well the ASR letters just before / after each pause match the end of the
    phrase and the start of the next one. A letter's time is spread evenly over its ASR word."""
    heard = []
    for text, t0, t1 in thainum.merge_digit_tokens(words):
        ls = [c for c, _ in _letters(text)]
        heard += [(float(t0) + (float(t1) - float(t0)) * (k + 0.5) / len(ls), c) for k, c in enumerate(ls)]
    lines = ["".join(c for c, _ in _letters(x)) for x in says]

    def like(a, b):
        """How alike two letter strings start, read away from the pause."""
        return sum(difflib.SequenceMatcher(None, a[:n], b[:n], autojunk=False).ratio() for n in FIT_N) / len(FIT_N) if a and b else 0.0

    out = []
    for prev, nxt in zip(lines, lines[1:]):
        row = []
        for a, b in runs:
            mid = (a + b) / 2
            before = "".join(c for t, c in heard if t <= mid)[::-1]
            after = "".join(c for t, c in heard if t > mid)
            got = FIT_W * (like(before, prev[::-1]) + like(after, nxt)) / 2
            row.append(got if got >= FIT_MIN else 0.0)
        out.append(row)
    return out


# oppo-watch-5 2026-12-06 (and deli-trash-can 11-30): Gemini read the hook line TWICE in one whole-script take; every
# boundary after it slid, the clip shipped, Fix heard it. The ch/s warn and a word-by-word ASR compare both pass a
# doubled line ("every word is there"). Count instead: a run of REPEAT_N letters the ASR hears more often than the
# script says it is a phrase spoken twice.
REPEAT_N = 12       # spoken letters (tone marks and spaces dropped)
ECHO_RATIO = 0.75   # an ASR run this close to a run the script repeats is that echo
_KEEP = re.compile(r"[ก-ฮะ-ฺเ-ๆa-z]")
_MARKS = re.compile("[็-๎]")


def _letters(text):
    """[(letter, source index)] of a line: numbers spelled in Thai, lower case, no tone marks / spaces / punctuation."""
    text = _MARKS.sub("", thainum.digits_to_thai(text).lower())
    return [(c, i) for i, c in enumerate(text) if _KEEP.match(c)]


# letters the take says before the script begins, minus script letters the ASR missed: 1 at most on 37 healthy takes of 12-25..01-01, 32 on bimosonic-10
LEAD_LETTERS = 10


def read_aloud(words, says):
    """What the voice says before the script's first words, "" when it starts with them. bimosonic-10 2027-01-01: Gemini 3.8 read its own style tag aloud («Cheerful, casual, like
    telling a friend, คราบฝังลึก…»), the Thai was squeezed to 1.35x to fit and every sub ran ahead of the voice (Fix: «เสียงพากผิดไปหมด»)."""
    letters, owner = [], []
    for i, (text, _, _) in enumerate(thainum.merge_digit_tokens(words)):
        for c, _ in _letters(text):
            letters.append(c)
            owner.append(i)
    script = "".join(c for c, _ in _letters(" ".join(says)))
    first = next((b for b in difflib.SequenceMatcher(None, "".join(letters), script, autojunk=False).get_matching_blocks() if b.size >= 3), None)
    if first is None or first.a - first.b < LEAD_LETTERS:
        return ""
    return "".join(t for t, _, _ in thainum.merge_digit_tokens(words)[:owner[first.a]]).strip()


def repeats(words, says, n=REPEAT_N):
    """-> [{"text", "at": [t0, ...]}] for every n-letter run the take says more times than the script does.
    words: [(text, t0, t1)] from Whisper; says: the plan's `say` lines."""
    letters, times = [], []
    for text, t0, _ in thainum.merge_digit_tokens(words):
        for c, _ in _letters(text):
            letters.append(c)
            times.append(float(t0))
    asr = "".join(letters)
    script = "".join(c for c, _ in _letters(" ".join(says)))
    # runs the script itself repeats (a deliberate echo); ASR spells them its own way (ชอด / ช็อต), so match fuzzily
    twice = {script[i:i + n] for i in range(len(script) - n + 1) if script.count(script[i:i + n]) >= 2}
    out, covered = [], [False] * len(asr)
    for i in range(len(asr) - n + 1):
        if covered[i]:
            continue
        chunk = asr[i:i + n]
        hits, j = [], asr.find(chunk)
        while j >= 0:
            hits.append(j)
            j = asr.find(chunk, j + n)
        if len(hits) < 2 or len(hits) <= script.count(chunk):
            continue
        k = n                                    # grow the run while every occurrence still matches
        while all(h + k < len(asr) and asr[h + k] == asr[hits[0] + k] for h in hits) and hits[0] + k < hits[1]:
            k += 1
        if not any(difflib.SequenceMatcher(None, chunk, t).ratio() >= ECHO_RATIO for t in twice):
            out.append({"text": asr[hits[0]:hits[0] + k], "at": [round(times[h], 2) for h in hits]})
        for h in hits:                           # the whole run is settled, echo or not
            covered[h:h + k] = [True] * len(covered[h:h + k])
    return out
