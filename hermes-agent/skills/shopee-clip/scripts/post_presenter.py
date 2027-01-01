#!/usr/bin/env python3
"""Post-production for Google-Flow `presenter` scenes rendered with NO on-screen text.

Flow burns garbled Thai into its own captions, so the prompt now forbids ALL
on-screen text (block in references/presenter-post.md) and we add text here:
  * EN caption pills (Fredoka-SemiBold 40, pastel boxes)  -- from a plan
  * burned Thai subtitles (Itim 46, libass box)          -- KNOWN script text,
    timed by faster-whisper ASR of Flow's own voiceover + silence snapping
  * head-freeze trim, hook whoosh (+ optional seam whooshes), xfade stitch,
    loudness master via gameplay-clips/scripts/master.sh, FB-safe encode.

Usage:
  uv run --with faster-whisper --with numpy --with pillow --with pythainlp \
      python post_presenter.py plan.json [--workdir DIR] [--out out.mp4] [--sheet]

plan.json:
{
  "scenes": [
    {"video": "scene1_raw.mp4",
     "prompt": "prompt_s1.txt",          # script = text inside  Audio (Thai voiceover): "..."
     # or "script": "น้ำดื่มที่บ้าน... ลองดูอันนี้สิ ..."   (spaces = phrase breaks)
     "pills": [{"text": "Clean Water", "start": 0.4, "end": 2.2}]   # scene-LOCAL secs (after trim)
    },
    {"video": "scene2_raw.mp4", "prompt": "prompt_s2.txt",
     "pills": [{"text": "Mineral Rich", "start": 1.0, "end": 3.0},
               {"text": "Easy Pump", "start": 7.6, "end": 9.6}]}
  ],
  "keep_words": ["โชกุบุสซึ"],  # Thai brand / product names as spoken: a subtitle line never breaks inside one
  "xfade": 0.25,            # seconds; 0 = hard cut
  "seam_whoosh": true,      # extra whoosh at each seam (hook whoosh is always on)
  "model": "auto",          # small | medium | auto (small, escalate to medium if CER > 0.35)
  "trim": "auto",           # auto | 0 | <seconds> (single value or list per scene)
  "product": "ref1.jpg"     # the product ref (default: ref1.jpg next to plan.json): a subtitle moves off the
                            # product she holds (subclear.py, autogfx.py boxes); NO_SUB_CLEAR=1 = the fixed band
}
Outputs in workdir: subs.ass, pills.txt, out.mp4 (mastered), report.json, [sheet.jpg]
"""
import argparse, functools, json, math, os, re, shutil, subprocess, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import countcue  # noqa: E402
import linebreak  # noqa: E402
import thainum  # noqa: E402
import voiceflags  # noqa: E402
GP = os.path.normpath(os.path.join(HERE, "..", "..", "gameplay-clips"))
FONTS = os.path.join(GP, "fonts")
MASTER = os.path.join(GP, "scripts", "master.sh")

HANDED_S = 1.4          # a pill that becomes a headline stays at least this long (claimrule.MIN_S)
PILL_COLORS = ["0xFF8FB1", "0xFFD166", "0x8AC926", "0x7A5CFF"]
SUB_FONT, SUB_SIZE = "Itim", 46
SUB_MAXW = 480            # px per subtitle line: text area x60-580 (safe-zones.md) - 2*16 box outline - slack
SUB_ROOM = 520            # what libass really has between the margins (720 - 60 - 140): a two-line split may go this wide
STYLE_HDR = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Itim,48,&H0066D1FF,&H0066D1FF,&H00203050,&H60203050,1,0,0,0,100,100,0,0,1,5,2.5,2,60,140,{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def ffdur(path, stream="v:0"):
    out = sh(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries",
              "stream=duration", "-of", "csv=p=0", path]).stdout.strip()
    return float(out)


# ---------------------------------------------------------------- 1. head freeze
def head_freeze(video, noise=0.003, mind=0.08):
    """-> seconds of static video at t=0 (0 when none / not at head)."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-t", "1.5", "-i", video, "-an", "-vf",
                          f"freezedetect=n={noise}:d={mind}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = re.findall(r"freeze_start: ([\d.]+)", err)
    du = re.findall(r"freeze_duration: ([\d.]+)", err)
    if st and float(st[0]) < 0.05 and du:
        return float(du[0])
    if st and float(st[0]) < 0.05:          # freeze still running at 1.5s cut
        return 1.5
    return 0.0


# ---------------------------------------------------------------- 2. ASR + alignment


def expand_mai_yamok(s):
    """`ใสๆ` -> `ใสใส`: the VO repeats the word, so the script must too, or the
    repeat shows up as a bogus 'Flow said something not in the script' insertion."""
    while "ๆ" in s:
        i = s.index("ๆ")
        head = s[:i].rstrip()
        try:
            from pythainlp.tokenize import word_tokenize
            last = word_tokenize(head, engine="newmm")[-1] if head else ""
        except ImportError:
            last = head[-2:]
        s = head + last + s[i + 1:]
    return s


# a letter under the karan (์) is silent, with ิ/ุ before it too (พันธุ์); tone marks are spelled loosely by
# Whisper (ลิงก์ / ลิ้ง). deli-foam-2l 2026-12-01: บาร์ heard as บาท matched 2/4 = "only 50 % heard", and Fix was
# asked about a word she had said.
SILENT = re.compile("[ก-ฮ][ิุ]?์")
TONES = re.compile("[่-๋]")


def norm(s):
    # numbers as spoken (175 -> หนึ่งร้อยเจ็ดสิบห้า): letters-only would drop digits and leave the phrase empty
    s = thainum.digits_to_thai(s)
    s = expand_mai_yamok(s).lower()
    s = TONES.sub("", SILENT.sub("", s))
    return "".join(c for c in s if unicodedata.category(c)[0] in "LM")


def base_len(s):  # visible width proxy: chars that are not combining marks
    return sum(1 for c in s if unicodedata.category(c) != "Mn")


def script_from_prompt(path):
    t = open(path, encoding="utf-8").read()
    m = re.search(r'Audio \(Thai voiceover\):\s*\n?\s*"(.+?)"', t, re.S)
    if not m:
        raise SystemExit(f"no `Audio (Thai voiceover): \"...\"` block in {path}")
    return m.group(1).strip()


def pcm16k(video, ss, dur):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", video,
                          "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


_MODELS = {}


def asr(audio, model_name, prompt=None):
    from faster_whisper import WhisperModel
    if model_name not in _MODELS:
        # one model in RAM at a time: small + medium together reached ~3.5 GB and the gateway's
        # 4 GB cgroup killed the run twice (2026-11-12). A reload costs seconds.
        _MODELS.clear()
        import gc
        gc.collect()
        _MODELS[model_name] = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = _MODELS[model_name].transcribe(audio, language="th", word_timestamps=True,
                                              beam_size=5, vad_filter=False, initial_prompt=prompt)
    segs = list(segs)
    chars = []   # (normalized char, t0, t1)
    for s in segs:
        # a number comes split over tokens (' 22', '5'): join it so it reads as one number
        for word, w0, w1 in thainum.merge_digit_tokens([(w.word, w.start, w.end) for w in s.words]):
            n = norm(word)
            if not n:
                continue
            step = (w1 - w0) / len(n)
            for k, c in enumerate(n):
                chars.append((c, w0 + k * step, w0 + (k + 1) * step))
    return {"text": "".join(s.text for s in segs).strip(),
            "segments": [(s.start, s.end, s.text.strip()) for s in segs], "chars": chars}


def lev_align(a, b):
    """Levenshtein alignment -> list of (i or None, j or None, op) with op in M/S/D/I."""
    n, m = len(a), len(b)
    D = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i-1][j-1] + (a[i-1] != b[j-1]), D[i-1][j] + 1, D[i][j-1] + 1)
    i, j, path = n, m, []
    while i or j:
        if i and j and D[i][j] == D[i-1][j-1] + (a[i-1] != b[j-1]):
            path.append((i-1, j-1, "M" if a[i-1] == b[j-1] else "S")); i -= 1; j -= 1
        elif i and D[i][j] == D[i-1][j] + 1:
            path.append((i-1, None, "D")); i -= 1
        else:
            path.append((None, j-1, "I")); j -= 1
    return path[::-1], D[n][m]


def align_script(phrases, A, speech, subs_as_ins=False):
    """phrases: [display str]; A: asr chars; speech: (t0, t1) of voiced region.
    -> per-phrase dicts {text,t0,t1,ratio,status}, inserted flags, mode."""
    S, owner = [], []
    for k, p in enumerate(phrases):
        for c in norm(p):
            S.append(c); owner.append(k)
    a_str = "".join(c for c, _, _ in A)
    path, dist = lev_align(S, a_str) if A else ([], len(S))
    sim = sum(1 for _, _, op in path if op == "M") / max(1, len(S))
    res = [{"text": p, "idx": [], "m": 0, "n": len(norm(p))} for p in phrases]
    for i, j, op in path:
        if i is not None and j is not None:
            res[owner[i]]["idx"].append(j)
            res[owner[i]]["m"] += op == "M"
    inserted, run = [], []
    for i, j, op in path + [(0, None, "END")]:
        if op == "I" or (subs_as_ins and op == "S"):
            run.append(j)
        else:
            if len(run) >= 3:
                inserted.append({"asr": "".join(a_str[x] for x in run),
                                 "t0": round(A[run[0]][1], 2), "t1": round(A[run[-1]][2], 2)})
            run = []
    mode = "aligned" if sim >= 0.5 else "proportional"
    total = max(1, len(S))
    if mode == "proportional":
        # ASR text too far from script: spread phrases over the voiced span by char share
        t0, t1 = speech
        pos = 0
        for r in res:
            r["t0"] = t0 + (t1 - t0) * pos / total
            pos += r["n"]
            r["t1"] = t0 + (t1 - t0) * pos / total
            r["ratio"] = r["m"] / max(1, r["n"])
            r["status"] = "proportional"
        return res, inserted, mode, sim, dist
    for r in res:
        r["ratio"] = r["m"] / max(1, r["n"])
        good = [j for j in r["idx"]]
        if r["ratio"] >= 0.3 and good:
            r["t0"], r["t1"] = A[min(good)][1], A[max(good)][2]
            r["status"] = "matched" if r["ratio"] >= 0.6 else "partial"
        else:
            r["t0"] = r["t1"] = None
            r["status"] = "unmatched"
    # fallback: unmatched phrase -> proportional slot between timed neighbours
    for k, r in enumerate(res):
        if r["t0"] is not None:
            continue
        lo = next((res[x]["t1"] for x in range(k - 1, -1, -1) if res[x]["t0"] is not None), speech[0])
        hi = next((res[x]["t0"] for x in range(k + 1, len(res)) if res[x]["t0"] is not None), speech[1])
        grp = [x for x in range(len(res)) if res[x]["t0"] is None and
               all(res[y]["t0"] is None for y in range(min(x, k), max(x, k) + 1))]
        tot = sum(res[x]["n"] for x in grp) or 1
        before = sum(res[x]["n"] for x in grp if x < k)
        r["t0"] = lo + (hi - lo) * before / tot
        r["t1"] = lo + (hi - lo) * (before + r["n"]) / tot
        # nothing audible in that slot -> Flow skipped the phrase
        r["status"] = "SKIPPED" if (r["t1"] - r["t0"]) < 0.06 * r["n"] else "fallback"
    return res, inserted, mode, sim, dist


def silences(video, ss, dur, noise=-30, d=0.08):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", video,
                          "-vn", "-af", f"silencedetect=noise={noise}dB:d={d}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    while len(en) < len(st):
        en.append(dur)
    return [(max(0.0, a), b) for a, b in zip(st, en)]


def timing_error(A, sil, dur):
    """ASR char boundaries vs silencedetect pauses (internal pauses only)."""
    errs = []
    gaps = [(A[i][2], A[i+1][1]) for i in range(len(A) - 1)]
    for s0, s1 in sil:
        if s0 <= 0.01 or s1 >= dur - 0.05:
            continue
        mid = (s0 + s1) / 2
        if not gaps:
            break
        g = min(gaps, key=lambda g: abs((g[0] + g[1]) / 2 - mid))
        errs.append({"pause": (round(s0, 2), round(s1, 2)), "asr_gap": (round(g[0], 2), round(g[1], 2)),
                     "err_end_of_speech": round(g[0] - s0, 3), "err_start_of_speech": round(g[1] - s1, 3)})
    onset = None
    if sil and sil[0][0] <= 0.01 and A:
        onset = round(A[0][1] - sil[0][1], 3)
    return errs, onset


def snap(t, edges, win):
    best = min(edges, key=lambda e: abs(e - t), default=None)
    return best if best is not None and abs(best - t) <= win else None


# ---------------------------------------------------------------- subtitle layout
_FONT = None


def text_w(s):
    """Line-splitting measure against SUB_MAXW: it reads ~1.27x the drawn width, so lines stay short enough to read on a phone.
    Where a subtitle really is = drawn_w."""
    global _FONT
    from PIL import ImageFont
    if _FONT is None:
        _FONT = ImageFont.truetype(os.path.join(FONTS, "Itim-Regular.ttf"), SUB_SIZE)
    return _FONT.getlength(s) * 1.06


def drawn_w(s):
    """px the burned line takes (style = Itim 48)."""
    import asssize
    return asssize.width(s, os.path.join(FONTS, "Itim-Regular.ttf"), 48)


TITLE = [""]              # the product name of the job: its compounds stay in one piece, its numbers settle «พันห้า» (job_title)
KEEP = []                 # plan "keep_words": brand / product names a subtitle line never breaks inside


def glue_names(words, known):
    """Rejoin a name the dictionary cut up. newmm cuts โชกุบุสซึ into โช|กุ|บุ|สซึ and the 2-line split then
    broke inside the brand (shokubutsu-shower-gel 2026-11-17). A run of pieces that are each unknown to the
    dictionary or at most 2 letters long is one word, when at least one piece is unknown."""
    out, run = [], []

    def flush():
        if run:
            out.extend(["".join(run)] if any(w not in known for w in run) else run)
            run.clear()
    for w in words:
        if w not in known or base_len(w) <= 2:
            run.append(w)
        else:
            flush(); out.append(w)
    flush()
    return out


# A Thai vowel / tone mark written AFTER its consonant, and one written BEFORE it. A line may never start with
# the first or end with the second: "เล่นเป" / "็นนักล่า" (aot3 2026-12-02) and "ตัวที่เ" / "บาและ" (yuedpao-vest
# 2026-12-03) shipped when pythainlp was missing from the run and the split fell back to single characters.
FOLLOW_MARKS = set("\u0e30\u0e31\u0e32\u0e33\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a\u0e45"
                   "\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d\u0e4e")
LEAD_VOWELS = set("\u0e40\u0e41\u0e42\u0e43\u0e44")
NLP_RUN = ("uv run --with faster-whisper --with numpy --with pillow --with pythainlp "
           "python <skill>/scripts/post_presenter.py <plan> --workdir <wd> --out out.mp4")


def safe_break(left, right):
    """True when a line may end with `left` and the next one start with `right`."""
    if not left or not right:
        return False
    if right[0] in FOLLOW_MARKS or left[-1] in LEAD_VOWELS:
        return False
    return not (left[-1].isascii() and left[-1].isalnum() and right[0].isascii() and right[0].isalnum())


def clusters(s):
    """Dictionary-free fallback: cut only where `safe_break` allows (no orphan vowel / tone mark, no Latin word
    cut). Not word-aware - `main` refuses to run without pythainlp; this keeps a library caller readable."""
    out = []
    for ch in s:
        if out and safe_break(out[-1], ch):
            out.append(ch)
        elif out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def glue_latin_numbers(words):
    """`Switch` `·` `2` -> `Switch 2`: a model number stays with the Latin name before it (aot3 2026-12-02 broke
    "Switch" / "2 วางขาย…")."""
    out = []
    for w in words:
        if (len(out) >= 2 and w.strip() and w.strip().isdigit() and not out[-1].strip()
                and out[-2][-1:].isascii() and out[-2][-1:].isalpha()):
            sp = out.pop()
            out[-1] += sp + w
        else:
            out.append(w)
    return out


# sound and loan words of product clips newmm does not know: one of them turned «เสียงกรุ๊งกริ๊ง» into เสีย|งกรุ๊ง|กริ๊ง (ivorybaby-teether-1 2026-12-31)
MORE_WORDS = {"กรุ๊งกริ๊ง", "เมนบอร์ด", "การ์ดจอ", "ซิลิโคน", "เซรามิก", "มาส์ก", "เมทัลชีท", "เคเบิ้ลไทร์", "พรีออเดอร์", "รีเมค", "กระดองเต่า", "ขวดเครื่องปรุง", "วัดไข้"}


@functools.lru_cache(maxsize=2)
def _dictionary(keep):
    try:
        from pythainlp.corpus import thai_words as corpus
        from pythainlp.util import dict_trie
    except ImportError:
        return None, None
    known = frozenset(corpus()) | MORE_WORDS | set(keep)
    return known, dict_trie(known)


def known_words():
    """(the dictionary of thai_words, its trie), (None, None) without pythainlp."""
    return _dictionary(tuple(KEEP))


def thai_words(s):
    try:
        from pythainlp.tokenize import word_tokenize
    except ImportError:
        return glue_latin_numbers(clusters(s))
    known, trie = known_words()
    return glue_latin_numbers(glue_names(word_tokenize(s, engine="newmm", custom_dict=trie), known))


def split_thai(s):
    """Split one long Thai phrase into 2 lines at a word boundary: near the middle, and where a reader takes a breath (linebreak.py)."""
    words, known = thai_words(s), known_words()[0]
    best, bi = None, None
    acc = ""
    for k in range(1, len(words)):
        acc += words[k - 1]
        rest = "".join(words[k:])
        if not safe_break(acc.rstrip(), rest.lstrip()):
            continue
        wide = max(text_w(acc), text_w(rest))
        # a bad place only when there is no other that fits
        cost = (wide > SUB_ROOM, thainum.keep_together(acc, rest), wide + (linebreak.penalty(words, k, known, TITLE[0]) if known else 0))
        if best is None or cost < best:
            best, bi = cost, acc
    return [bi.rstrip(), s[len(bi):].lstrip()] if bi else [s]


RANK = {"matched": 0, "partial": 1, "fallback": 2, "unmatched": 3}
LATIN = re.compile(r"[A-Za-z]")
HEARD_SHARE = 0.6


def auto_ok(phr, ins):
    """Interpolated phrases that need no listen: -> (phrase indices, insertion indices, notes).
    aot3 2026-12-02: "บน Switch" came back as ASR 'ส์บนสวิต' — Whisper spelled the Latin word in Thai, so both
    phrases fell back to interpolated timing and Fix waited 7 min on a clarify for a line Flow said fine.
    A run of `fallback` phrases counts as said when ALL hold: matched phrases on both sides; every phrase is
    Latin or a connector (CONNECTORS / <= 3 chars) and at least one is Latin; and an ASR insertion covers at least
    HEARD_SHARE of the run's window (Flow spoke something there). Without that insertion the flag stays: that is
    presenter-post.md's "Flow never spoke it" case."""
    okp, oki, notes = set(), set(), []
    i = 0
    while i < len(phr):
        if phr[i]["status"] != "fallback":
            i += 1
            continue
        j = i
        while j + 1 < len(phr) and phr[j + 1]["status"] == "fallback":
            j += 1
        run = phr[i:j + 1]
        texts = [p["text"].strip() for p in run]
        sides = i > 0 and j + 1 < len(phr) and phr[i - 1]["status"] == phr[j + 1]["status"] == "matched"
        kinds = all(LATIN.search(t) or t in CONNECTORS or len(t) <= 3 for t in texts) and any(LATIN.search(t) for t in texts)
        t0, t1 = run[0]["t0"], run[-1]["t1"]
        cover = [(k, x) for k, x in enumerate(ins) if x["t0"] < t1 and t0 < x["t1"]]
        heard = sum(min(t1, x["t1"]) - max(t0, x["t0"]) for _, x in cover)
        if sides and kinds and t1 > t0 and heard >= HEARD_SHARE * (t1 - t0):
            okp.update(range(i, j + 1))
            oki.update(k for k, _ in cover)
            notes.append(f"'{' '.join(texts)}' {t0:.2f}-{t1:.2f}s auto-ok: ASR heard "
                         f"'{' '.join(x['asr'] for _, x in cover)}' there between matched phrases (a Latin word "
                         "spelled in Thai) - timing interpolated, no listen needed")
        i = j + 1
    return okp, oki, notes


RANGE_NOUN = {"ไซส์", "ขนาด", "อายุ", "วัย", "เบอร์", "ระดับ", "ช่วง", "วันที่", "size"}


def glue_ranges(phr):
    """«ไซส์ 4 ถึง 7» is one thing: adda-butterbear-slipper 2026-12-29 was built with «ไซส์ 4 ถึง» in one subtitle and «7 ใส่ได้ทั้งบ้าน» in the next."""
    out, i = [], 0
    while i < len(phr):
        three = phr[i:i + 3]
        if (len(three) == 3 and all(p["status"] != "SKIPPED" for p in three) and three[1]["text"].strip() in ("ถึง", "-", "–")
                and thainum.is_number(three[0]["text"]) and thainum.is_number(three[2]["text"])):
            if out and out[-1]["status"] != "SKIPPED" and out[-1]["text"].strip().lower() in RANGE_NOUN:
                three.insert(0, out.pop())
            out.append(dict(three[0], text=" ".join(p["text"].strip() for p in three), t1=three[-1]["t1"],
                            status=max((p["status"] for p in three), key=lambda s: RANK.get(s, 9))))
            i = i + 3
            continue
        out.append(phr[i])
        i += 1
    return out


def glue_numbers(phr, known=()):
    """Subtitle phrases with numbers as viewers read them: digits, and a count never split from its unit.
    cal-d-protein-1mo 2026-11-25: "…8 ปีขึ้นไป 20" / "กรัมโปรตีน" landed in two sub events. A phrase that is only
    a number joins the next phrase (t0 of the number, t1 of the unit); every text goes through display_numbers.
    Returns new dicts: the report keeps the script's own phrases."""
    out = []
    for p in glue_ranges(phr):
        q = dict(p, text=thainum.display_numbers(p["text"], known))
        prev = out[-1] if out else None
        if (prev and prev.get("_num") and q["status"] != "SKIPPED" and prev["status"] != "SKIPPED"):
            prev.update(text=prev["text"] + " " + q["text"], t1=q["t1"], _num=False,
                        status=max(prev["status"], q["status"], key=lambda s: RANK.get(s, 9)))
            continue
        q["_num"] = thainum.is_number(p["text"])
        if (q["_num"] and prev and q["status"] != "SKIPPED" and prev["status"] != "SKIPPED"
                and (prev["text"][-1:].isascii() and prev["text"][-1:].isalpha() or thainum.month_year(prev["text"], q["text"]))):
            # a model number after a Latin name: `Switch` `2` -> `Switch 2`, not "2 วางขาย…" (aot3 2026-12-02); a year after its month, not
            # «2027 รีบจอง…» (kirby-switch2-2 2026-12-26)
            prev.update(text=prev["text"] + " " + q["text"], t1=q["t1"],
                        status=max(prev["status"], q["status"], key=lambda s: RANK.get(s, 9)))
            continue
        out.append(q)
    for q in out:
        q.pop("_num", None)
    return out


# a preposition / conjunction said as its own phrase opens what follows: it never ends a sub event
# (aot3 2026-12-02: "…เนื้อเรื่องครบทั้งซีรีส์ บน" / "Switch 2 วางขาย…")
CONNECTORS = {"บน", "ใน", "ที่", "กับ", "ของ", "จาก", "สำหรับ", "และ", "หรือ", "แต่", "ถึง", "เพื่อ", "ตาม"}


def glue_connectors(phr, max_gap=0.6):
    """A phrase that is only a connector joins the next phrase (t0 of the connector, t1 of the next)."""
    out, hold = [], None
    for p in phr:
        q = dict(p)
        if hold is not None:
            if q["status"] != "SKIPPED" and q["t0"] - hold["t1"] <= max_gap:
                q.update(text=hold["text"] + " " + q["text"], t0=hold["t0"],
                         status=max(hold["status"], q["status"], key=lambda s: RANK.get(s, 9)))
            else:
                out.append(hold)
            hold = None
        if q["status"] != "SKIPPED" and q["text"].strip() in CONNECTORS:
            hold = q
            continue
        out.append(q)
    if hold is not None:
        out.append(hold)
    return out


def glue_kept(phr, max_gap=0.6):
    """Two phrases whose border cuts one thing in two (thainum.keep_together) are one phrase while both still fit two lines:
    split_thai then breaks it somewhere else."""
    out = []
    for p in phr:
        q, prev = dict(p), out[-1] if out else None
        if prev and "SKIPPED" not in (q["status"], prev["status"]) and (unit := thainum.many_unit(prev["text"], q["text"])):
            rest = q["text"].lstrip()[len(unit):].lstrip()             # the unit goes to its count; the rest opens the next line (hwaoc-1226)
            cut = q["t0"] + (q["t1"] - q["t0"]) * len(unit) / max(1, len(unit) + len(rest))
            prev.update(text=f"{prev['text'].rstrip()} {unit}", t1=cut if rest else q["t1"])
            if rest:
                out.append({**q, "text": rest, "t0": cut})
            continue
        if (prev and "SKIPPED" not in (q["status"], prev["status"]) and q["t0"] - prev["t1"] <= max_gap
                and thainum.keep_together(prev["text"], q["text"]) and text_w(prev["text"] + " " + q["text"]) <= 1.8 * SUB_MAXW):
            prev.update(text=prev["text"].rstrip() + " " + q["text"].lstrip(), t1=q["t1"],
                        status=max(prev["status"], q["status"], key=lambda s: RANK.get(s, 9)))
            continue
        out.append(q)
    return out


def leads_next(phr, k, pause=0.2, glued=0.1):
    """Phrase k starts after a pause and runs straight into the next phrase: it opens that clause, so it opens a
    new event (deli-alcohol 2026-11-30: "…มาเป่า จอ" / "LCD ชัด…" - she paused before จอ, said "จอ LCD" at once)."""
    nxt = next((q for q in phr[k + 1:] if q["status"] != "SKIPPED"), None)
    prv = next((q for q in reversed(phr[:k]) if q["status"] != "SKIPPED"), None)
    return bool(nxt and prv and phr[k]["t0"] - prv["t1"] >= pause and nxt["t0"] - phr[k]["t1"] < glued)


# a scene that runs on past its last line: a Veo 3.1 Lite shot is always ~7.9 s, so a VO written for 4 s leaves
# ~3.4 s of her standing there (create-go-16fan 2026-12-09: final 15.5 s, the last sub ended 12.21 s)
TAIL_MAX = 1.5            # dead tail (s after the last spoken char) a scene may keep
TAIL_KEEP = 0.6           # what a cut scene keeps after the last char (the xfade eats 0.25 of it)
TAIL_KEEP_LAST = 1.0      # the closing scene ends on a beat, not mid-breath


def tail_cut(D, phr, A, last=False):
    """Scene length D, aligned phrases, ASR chars [(c, t0, t1)] (scene-local) -> (new D, spoken end) when more
    than TAIL_MAX s of the scene is left after the speech, else (D, None). Never cuts when the closing phrase
    was not heard as said (SKIPPED / fallback): its timing is a guess, the cut could take the line with it."""
    if not phr or phr[-1]["status"] in ("SKIPPED", "fallback"):
        return D, None
    end = max(phr[-1]["t1"], A[-1][2] if A else 0.0)
    if D - end <= TAIL_MAX:
        return D, None
    return round(end + (TAIL_KEEP_LAST if last else TAIL_KEEP), 3), round(end, 2)


def build_events(phr, max_dur=3.2, max_gap=0.35):
    """Greedy merge of consecutive timed phrases into <=2-line events."""
    ev = []
    for k, p in enumerate(phr):
        if p["status"] == "SKIPPED":
            continue
        if ev and not leads_next(phr, k):
            e = ev[-1]
            cand = e["lines"][-1] + " " + p["text"]
            gap = p["t0"] - e["t1"]
            if gap < max_gap and p["t1"] - e["t0"] <= max_dur:
                if text_w(cand) <= SUB_MAXW:
                    e["lines"][-1] = cand; e["t1"] = p["t1"]; e["src"].append(p["text"]); continue
                if len(e["lines"]) == 1 and text_w(p["text"]) <= SUB_MAXW:
                    e["lines"].append(p["text"]); e["t1"] = p["t1"]; e["src"].append(p["text"]); continue
        lines = [p["text"]] if text_w(p["text"]) <= SUB_MAXW else split_thai(p["text"])
        ev.append({"t0": p["t0"], "t1": p["t1"], "lines": lines, "src": [p["text"]]})
    return ev


def ts(t):
    t = max(t, 0.0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


# ---------------------------------------------------------------- 4. whoosh
def product_boxes(video, ref, times):
    """autogfx.py boxes in a uv subprocess (no cv2 here) -> ([box | None per time], None | "vision (…)") or
    (None, why). A ref with no hue is located by one vision call there (2026-11-30)."""
    cmd = ["uv", "run", "-q", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
           os.path.join(HERE, "autogfx.py"), "boxes", video, "--product", ref, "--at", ",".join(f"{t:.2f}" for t in times), "--held"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=True)
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:                          # a measuring error never blocks post
        return None, f"not measured ({str(e)[:120]})"
    if d.get("model") is None:
        return None, d.get("why") or "no hue model"
    if d.get("how") == "vision":                    # no hue / a leaked hue: one vision call located it (autogfx boxes)
        m = d["model"]
        return [b for _, b in d["boxes"]], (f"vision ({m.get('calls')} call, {len(d['boxes'])} frames, {m.get('s')} s)"
                                            f" - {d.get('why') or 'the ref has no hue'}")
    return [b for _, b in d["boxes"]], None


def make_whoosh(path, dur=0.55, f0=250, f1=4500):
    steps, lines = 28, []
    for k in range(steps + 1):
        x = k / steps
        f = f0 * (f1 / f0) ** (math.sin(math.pi * x) if x < 0.5 else 1.0 - 0.6 * (x - 0.5) * 2)
        lines.append(f"{dur * x:.3f} bandpass@bp f {f:.0f};")
    cmd = path + ".cmd"
    open(cmd, "w").write("\n".join(lines) + "\n")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anoisesrc=d={dur}:c=pink:r=48000:a=0.9",
        "-af", f"asendcmd=f={cmd},bandpass@bp=f={f0}:width_type=q:w=1.4,"
               f"afade=t=in:d={dur*0.45:.3f}:curve=exp,afade=t=out:st={dur*0.45:.3f}:d={dur*0.55:.3f}:curve=log,"
               f"aecho=0.6:0.5:40:0.25,loudnorm=I=-20:TP=-6,aformat=channel_layouts=stereo",
        "-ar", "48000", path])
    os.remove(cmd)


# ---------------------------------------------------------------- main
def scene_720(path, wd):
    """A raw 360x640 Omni file -> a 720x1280 copy in the workdir; any other file as it is. `ingest` / `ready` scale a job's
    file, a rework outside a job has neither: three clips went out at 360x640 and Shopee refuses under 540p (2026-12-14)."""
    import clipjob
    if not clipjob.is_360(path):
        return path
    up = os.path.join(wd, os.path.splitext(os.path.basename(path))[0] + "_720.mp4")
    shutil.copy2(path, up)
    clipjob.upscale_360(up)
    return up


SEAM_PAD = "tpad=stop_mode=clone:stop_duration=0.2,"      # product_build.SEAM_PAD: a one-frame xfade loses a shot that ends a hair early


def wrong_builder(wd, scenes=()):
    """✋ / 📦 shots are silent on purpose: with every scene `silent` this script makes them a clip with no voice (two on 2026-12-26). None when the job is 🧑,
    when he wants no voice, or when a scene has a `script` / `prompt`: Flow drew a woman who talks and her own voice stays (bimosonic-10 + hanse-uv-10 2027-01-01)."""
    import clipjob
    import insert3d
    if any(not s.get("silent") for s in scenes):
        return None
    j = insert3d.job_of(wd)
    if not j or j.get("mode") not in ("hands", "product"):
        return None
    return next((f"{j['job']} is a {j['mode']} job: {p}" for p in clipjob.voice_problems(j, {"subs": []})), None)


def job_title(wd):
    """The listing title of the job this folder belongs to, "" outside a job."""
    import clipjob
    import insert3d
    j = insert3d.job_of(os.path.abspath(wd))
    return f"{clipjob.order_title(j)} {j.get('product') or ''}" if j else ""


def board_pills_problem(pdir, plan):
    """The board's pills that no scene of the plan carries (boardread.pills_lost) -> what to do, "" when all are there."""
    import boardread
    path = next((p for d in (pdir, os.path.dirname(pdir)) if os.path.exists(p := os.path.join(d, "board.txt"))), None)
    if not path or os.environ.get("PILL_OK"):
        return ""
    with open(path, encoding="utf-8") as f:
        lost = boardread.pills_lost(f.read(), [p.get("text") for sc in plan.get("scenes") or [] for p in sc.get("pills") or []])
    return boardread.pills_why(lost, "the scene's `pills` in the plan") if lost else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--workdir", default=None)
    ap.add_argument("--out", default="out.mp4")
    ap.add_argument("--sheet", action="store_true", help="also write sheet.jpg contact sheet")
    ap.add_argument("--sub-marginv", type=int, default=465,
                    help="465 = 2-line box bottom ~y830, inside the y832 bottom-UI band (safe-zones.md)")
    ap.add_argument("--pill-y", type=int, default=210,
                    help="210 = pill box ~y196-252, below the y192 top-UI band (safe-zones.md)")
    ap.add_argument("--whoosh-gain", type=float, default=0.35, help="linear gain of whoosh vs VO bed")
    a = ap.parse_args()
    try:   # word-aware sub line breaks; without it they fell back to single characters (11-29..12-03, 6+ clips)
        import pythainlp  # noqa: F401
    except ImportError:
        sys.exit("REFUSED: pythainlp is missing - subtitle lines would break inside words. Rerun as:\n  " + NLP_RUN)
    plan = json.load(open(a.plan, encoding="utf-8"))
    pdir = os.path.dirname(os.path.abspath(a.plan))
    wd = os.path.abspath(a.workdir or pdir)
    if why := wrong_builder(wd, plan["scenes"]):
        sys.exit("REFUSED: " + why)
    if why := board_pills_problem(pdir, plan):
        sys.exit("REFUSED: " + why)
    import heavylock
    heavylock.acquire("post_presenter")
    os.makedirs(os.path.join(wd, "fonts"), exist_ok=True)
    for f in ("Itim-Regular.ttf", "Fredoka-SemiBold.ttf"):
        shutil.copy(os.path.join(FONTS, f), os.path.join(wd, "fonts", f))
    P = lambda p: p if os.path.isabs(p) else os.path.join(pdir, p)
    scenes = plan["scenes"]
    for sc in scenes:
        if (up := scene_720(P(sc["video"]), wd)) != P(sc["video"]):
            sc["video"] = up
    xf = float(plan.get("xfade", 0.25)) if len(scenes) > 1 else 0.0
    trims = plan.get("trim", "auto")
    model_pref = plan.get("model", "auto")
    report = {"scenes": [], "flags": []}
    KEEP[:] = [w for w in plan.get("keep_words", []) if w]
    TITLE[0] = job_title(wd)

    # ---- per scene: trim, ASR, align
    gstart, events, pills = 0.0, [], []
    for k, sc in enumerate(scenes):
        v = P(sc["video"])
        vd = ffdur(v)
        tr = trims[k] if isinstance(trims, list) else trims
        fz = head_freeze(v)
        T = (min(fz, 0.8) if fz >= 0.08 else 0.0) if tr == "auto" else float(tr)
        D = round(vd - T, 3)
        if sc.get("silent"):
            # H / B-roll shot with no voiceover (music + SFX only): no ASR, no subs, pills only
            for pl in sc.get("pills", []):
                pills.append({"text": pl["text"], "t0": gstart + pl["start"], "t1": gstart + pl["end"], "scene": k})
            report["scenes"].append({"video": sc["video"], "silent": True, "freeze_head_s": round(fz, 3),
                                     "trim_s": round(T, 3), "dur_s": D, "global_start": round(gstart, 3),
                                     "events": 0})
            gstart += D - (xf if k < len(scenes) - 1 else 0.0)
            sc["_T"], sc["_D"] = T, D
            continue
        script = sc.get("script") or script_from_prompt(P(sc["prompt"]))
        phrases = [p for p in re.split(r"\s+", script) if p]
        audio = pcm16k(v, T, D)
        models = ["small", "medium"] if model_pref == "auto" else [model_pref]
        cerf = lambda r: round(lev_align(norm(script), "".join(c for c, _, _ in r["chars"]))[1]
                               / max(1, len(norm(script))), 3)
        best = None
        for mn in models:
            # pass 1, UNPROMPTED: honest check of what Flow actually said (CER, skips, insertions)
            r = asr(audio, mn)
            r.update(model=mn, cer=cerf(r))
            if best is None or r["cer"] < best["cer"]:
                best = r
            if r["cer"] <= 0.35:
                break
        # pass 2, VOCAB-PROMPTED: Whisper then spells brand names / loanwords the script's way
        # (Giferin->กิฟฟารีน), so far more phrases align -> better timing. The prompt is the
        # distinct phrases, longest first, comma-joined - NOT the script verbatim: a verbatim
        # prompt (or hotwords=script) makes Whisper treat the opening as "already said" and drop
        # it (scene1: first 5 phrases vanished, CER 0.62). Never use pass 2 for the "did Flow
        # say it" check: the prompt biases the transcript.
        vocab = ", ".join(sorted(dict.fromkeys(phrases), key=len, reverse=True))
        rp = asr(audio, best["model"], prompt=vocab)
        rp["cer"] = cerf(rp)
        A = rp["chars"] if rp["chars"] and rp["cer"] <= best["cer"] else best["chars"]
        sil = silences(v, T, D)
        sp0 = sil[0][1] if sil and sil[0][0] <= 0.01 else (A[0][1] if A else 0.0)
        sp1 = sil[-1][0] if sil and sil[-1][1] >= D - 0.05 else (A[-1][2] if A else D)
        # prompted transcript spells script words the script's way, so any run of >=3 ASR chars
        # it cannot match (I or S) is speech Flow added (scene2b: a repeated "สองปี")
        phr, ins_p, mode, sim, _ = align_script(phrases, A, (sp0, sp1), subs_as_ins=A is rp["chars"])
        free, ins, _, _, _ = align_script(phrases, best["chars"], (sp0, sp1))  # unprompted view
        for x in ins_p:
            if not any(x["t0"] < y["t1"] and y["t0"] < x["t1"] for y in ins):
                ins.append(x)
        for p, f in zip(phr, free):
            p["free_status"] = f["status"]
            if f["status"] == "SKIPPED" and p["status"] != "matched":
                p["status"] = "SKIPPED"
        raw_phr = [dict(p) for p in phr]             # the report keeps the script's own phrases
        phr, vnotes = voiceflags.settle(phr, sil)
        report.setdefault("notes", []).extend(f"scene{k+1}: {n}" for n in vnotes)
        terr, onset = timing_error(A, sil, D)
        D0 = D
        if plan.get("tail_trim", True):
            D, spoken = tail_cut(D, phr, A, last=k == len(scenes) - 1)
            if spoken is not None:
                report.setdefault("notes", []).append(
                    f"scene{k+1}: cut {D0 - D:.1f} s of dead tail - speech ends {spoken:.2f} s of {D0:.2f} s "
                    f"(plan \"tail_trim\": false keeps it)")

        # silence snapping: speech edges from silencedetect beat Whisper's cross-attention times
        starts = [b for a_, b in sil]           # speech resumes
        ends = [a_ for a_, b in sil]            # speech stops
        evs = build_events(glue_kept(glue_connectors(glue_numbers(phr, thainum.values(TITLE[0])))))
        nsnap = 0
        for e in evs:
            s = snap(e["t0"], starts, 0.30)
            if s is not None:
                e["t0"] = max(0.0, s - 0.05); nsnap += 1
            else:
                e["t0"] = max(0.0, e["t0"] - 0.05)
            s = snap(e["t1"], ends, 0.35)
            if s is not None:
                e["t1"] = s + 0.10; nsnap += 1
            else:
                e["t1"] = e["t1"] + 0.12
            e["t1"] = min(e["t1"], D)
        for e in evs:
            e["t0"] += gstart; e["t1"] += gstart; e["scene"] = k
        events += evs

        counted, cnotes = countcue.snap(sc.get("pills", []), A, D - 0.1)      # "1" / "2" / "3" onto หนึ่ง / สอง / สาม
        report.setdefault("notes", []).extend(f"scene{k+1}: {n}" for n in cnotes)
        for pl in counted:
            t1 = min(pl["end"], D - 0.1)
            if t1 - pl["start"] < 0.8:              # the tail cut took the pill's window
                report.setdefault("notes", []).append(f"pill '{pl['text']}' DROPPED: it showed in the dead tail "
                                                      f"cut from scene {k+1} - move it earlier in the plan")
                continue
            pills.append({"text": pl["text"], "t0": gstart + pl["start"], "t1": gstart + t1, "scene": k})

        import ctarule
        said = [p for p in phr if p["status"] != "SKIPPED"]
        span = ctarule.link_span([p["text"] for p in said])
        if span and not os.environ.get("CTA_OK"):           # no link line in a clip (Fix 2026-12-04)
            report["flags"].append(
                f"scene{k+1}: she says a link line {gstart + said[span[0]]['t0']:.2f}-"
                f"{gstart + said[span[1]]['t1']:.2f} s ('{' '.join(p['text'] for p in said[span[0]:span[1] + 1])}')"
                f" - Fix ruled every link line out: cut it (0 credits, plan the scene to end before it) or re-gen")

        st = {"video": sc["video"], "freeze_head_s": round(fz, 3), "trim_s": round(T, 3), "dur_s": D,
              "tail_cut_s": round(D0 - D, 3),
              "global_start": round(gstart, 3), "asr_model": best["model"], "asr_text": best["text"],
              "cer": best["cer"], "cer_prompted": rp["cer"], "asr_text_prompted": rp["text"],
              "timing_from": "prompted" if A is rp["chars"] else "unprompted", "align_mode": mode, "char_match": round(sim, 3),
              "phrases_total": len(phrases),
              "phrases_matched": sum(p["status"] == "matched" for p in raw_phr),
              "phrases_partial": sum(p["status"] == "partial" for p in raw_phr),
              "phrases_matched_unprompted": sum(p["free_status"] == "matched" for p in raw_phr),
              "phrases": [{"text": p["text"], "status": p["status"], "free": p["free_status"],
                           "ratio": round(p["ratio"], 2),
                           "t0": round(p["t0"], 2), "t1": round(p["t1"], 2)} for p in raw_phr],
              "inserted_by_flow": ins, "speech_onset_err_s": onset, "pause_errors": terr,
              "boundaries_snapped": nsnap, "events": len(evs)}
        okp, oki, oknotes = auto_ok(phr, ins)
        report.setdefault("notes", []).extend(f"scene{k+1}: {n}" for n in oknotes)
        vf, vn = voiceflags.judge(phr, ins, best["cer"], best["text"], script, okp, oki)
        report["notes"].extend(f"scene{k+1}: {n}" for n in vn)
        linked = any(f"scene{k+1}: she says a link line" in f for f in report["flags"])
        report["flags"].extend(f"scene{k+1}: {f}" for f in vf if not (linked and "link line" in f))
        report["scenes"].append(st)
        gstart += D - (xf if k < len(scenes) - 1 else 0.0)
        sc["_T"], sc["_D"] = T, D
    total = round(gstart, 3)

    # ---- resolve event overlaps (xfade seams / tight merges)
    events.sort(key=lambda e: e["t0"])
    for i in range(len(events) - 1):
        a_, b_ = events[i], events[i + 1]
        if a_["t1"] > b_["t0"] - 0.04:
            a_["t1"] = b_["t0"] - 0.04
    events = [e for e in events if e["t1"] - e["t0"] >= 0.3]

    # ---- 2a. the 3D insert (insert3d.py make): a picture over her voice; its own text, so no pill and no moved sub inside
    ins3 = plan.get("insert3d")
    if ins3:
        a3 = report["scenes"][ins3["scene"] - 1]["global_start"] + ins3["start"]
        b3 = a3 + ins3["dur"]
        report["insert3d"] = {"start": round(a3, 2), "end": round(b3, 2), "scene": ins3["scene_name"], "texts": ins3["texts"]}
        if hit := [p["text"] for p in pills if p["t0"] < b3 and a3 < p["t1"]]:
            sys.exit(f"pill {', '.join(map(repr, hit))} shows during the 3D insert ({a3:.2f}-{b3:.2f} s, it has its own text): move it out")

    def in_insert(e):
        return bool(ins3) and min(e["t1"], b3) - max(e["t0"], a3) > 0.5 * (e["t1"] - e["t0"])

    # ---- 2b. a subtitle never covers the product she holds: move it beside / above the product (subclear.py)
    import pillclear
    import subclear
    heads = {}                     # scene -> head boxes every 0.25 s (pillclear), shared with the pill step
    # mother + child cast (references/kids-mode.md): every face per sample too, so pills slide off the child's
    # head as well and a sub over the child's face is a FLAG. A solo presenter measures exactly as before.
    family = plan.get("cast") == "family"
    allf = {}                      # scene -> pick_faces() lists (family only)
    if family:
        report["cast"] = "family"

    def measure(k, sc):
        if k in heads:
            return
        if family:
            allf[k] = pillclear.measure_faces(P(sc["video"]), sc["_T"], sc["_D"], all_faces=True)
            heads[k] = pillclear.primary(allf[k])
        else:
            heads[k] = pillclear.measure_faces(P(sc["video"]), sc["_T"], sc["_D"])
    starts = [s["global_start"] for s in report["scenes"]]
    sizes = [subclear.size([drawn_w(ln) for ln in e["lines"]]) for e in events]   # style = Itim 48
    places = [subclear.choose(w, h, None, None, mv=a.sub_marginv) for w, h in sizes]
    ref = plan.get("product") or ("ref1.jpg" if os.path.exists(os.path.join(pdir, "ref1.jpg")) else None)
    pboxes = {}                    # event -> its 3 product boxes (the family face step re-places with them)
    if not ref:
        report.setdefault("notes", []).append("subtitles not checked against the product: no plan `product` / ref1.jpg")
    elif not os.environ.get("NO_SUB_CLEAR"):
        by_scene = {}
        for i, e in enumerate(events):
            if not in_insert(e):
                by_scene.setdefault(e["scene"], []).append(i)
        for k, idx in sorted(by_scene.items()):
            sc, g = scenes[k], starts[k]
            loc = [(events[i]["t0"] - g, events[i]["t1"] - g) for i in idx]
            times = [sc["_T"] + max(0.0, t) for a_, b_ in loc for t in (a_ + 0.15, (a_ + b_) / 2, b_ - 0.15)]
            boxes, why = product_boxes(P(sc["video"]), P(ref), times)
            if boxes is None:
                report.setdefault("notes", []).append(f"scene {k+1}: subtitles not checked against the product - {why}")
                continue
            if why:                                  # located by vision: say so, keep the boxes for autogfx gfx
                report.setdefault("notes", []).append(f"scene {k+1}: product located by {why}")
                report.setdefault("product_boxes", []).extend(
                    [round(g + tt - sc["_T"], 2), b] for tt, b in zip(times, boxes))
            measure(k, sc)
            for n, i in enumerate(idx):
                face = pillclear.head_box(pillclear.window(heads[k], *loc[n])) if heads[k] else None
                pboxes[i] = boxes[3 * n:3 * n + 3]
                ch = subclear.choose(*sizes[i], pboxes[i], face, mv=a.sub_marginv)
                if ch["how"] == "stuck":
                    ch = subclear.shrink([drawn_w(ln) for ln in events[i]["lines"]], pboxes[i], face, ch,
                                         mv=a.sub_marginv)
                places[i] = ch
                e = events[i]
                if ch["how"] == "moved":
                    report.setdefault("notes", []).append(
                        f"sub {e['t0']:.2f}-{e['t1']:.2f} '{' / '.join(e['lines'])[:24]}' "
                        f"{'shrunk to 75% and ' if ch.get('scale') else ''}moved off the product "
                        f"(covered {ch['cover0']:.0%} -> {ch['cover']:.0%}): centre x {ch['cx']:.0f}, bottom y {ch['yb']:.0f}")
                elif ch["how"] == "stuck":       # a close-up insert the product fills: the frame check judges it
                    report.setdefault("notes", []).append(
                        f"sub {e['t0']:.2f}-{e['t1']:.2f} '{' / '.join(e['lines'])[:24]}' overlaps the product "
                        f"({ch['cover0']:.0%}) and no spot beside or above it misses her face - left in the band")
    if family and not os.environ.get("NO_SUB_CLEAR"):
        # the sub band sits low, where a toddler's face often is (saker-stroller 2026-12-08: 4 subs on the child):
        # a sub on ANY face moves off every face like it moves off the product; no spot left = stays, a note
        for i, e in enumerate(events):
            if in_insert(e):
                continue
            k, g = e["scene"], starts[e["scene"]]
            measure(k, scenes[k])
            if not allf.get(k):
                report.setdefault("notes", []).append(f"scene {k+1}: faces not measured (uv/cv2) - subs not checked "
                                                      "against the child's face")
                continue
            a0, a1 = e["t0"] - g, e["t1"] - g
            faces = [f for f in pillclear.heads_all(pillclear.window(allf[k], a0, a1)) if f]
            r = places[i]["rect"] if places[i] else None
            if not (r and (subclear.on_faces(r, faces)
                           or pillclear.overlay_hits(allf[k], [("sub", a0, a1, r)]))):
                continue
            head = pillclear.head_box(pillclear.window(heads[k], a0, a1)) if heads[k] else None
            ch = subclear.choose(*sizes[i], pboxes.get(i), head, mv=a.sub_marginv, faces=faces)
            label = f"sub {e['t0']:.2f}-{e['t1']:.2f} '{' / '.join(e['lines'])[:24]}'"
            if ch["how"] == "moved":
                places[i] = ch
                report.setdefault("notes", []).append(f"{label} moved off a face (the child's?): centre x "
                                                      f"{ch['cx']:.0f}, bottom y {ch['yb']:.0f}")
            else:
                report.setdefault("notes", []).append(f"{label} covers a face (the child's?) and no spot off every "
                                                      "face is left - left in the band (Fix 2026-12-15: no free spot "
                                                      "= put it in, never ask him)")
    with open(os.path.join(wd, "subs.ass"), "w", encoding="utf-8") as f:
        f.write(STYLE_HDR.format(mv=a.sub_marginv))
        for e, ch, (w, h) in zip(events, places, sizes):
            ml, mr, mv = subclear.margins(ch, ch.get("w", w)) if ch["how"] == "moved" else (0, 0, 0)
            tag = subclear.SMALL_TAG if ch["how"] == "moved" and ch.get("scale") else ""
            f.write(f"Dialogue: 0,{ts(e['t0'])},{ts(e['t1'])},Sub,,{ml},{mr},{mv},,{tag}{'\\N'.join(e['lines'])}\n")
    if ins3:
        import insert3d
        with open(os.path.join(wd, "subs.ass"), "r+", encoding="utf-8") as f:
            text = insert3d.band_subs(f.read(), a3 + ins3.get("sub_wait", 0), b3)
            f.seek(0); f.truncate(); f.write(text)

    # ---- 3. pills: validate
    # no link CTA on screen (Fix 2026-12-04): the auto `Link below!` pill is gone, a planned one is refused
    import ctarule
    for p in pills:
        if (why := ctarule.pill_problem(p["text"])) and not os.environ.get("CTA_OK"):
            raise SystemExit(f"pill {why}")
    # ---- 3b. a pill never sits on her face or hair: slide it beside her head inside the pill band, else move it
    # in time inside its scene, else drop it (pillclear.py)
    if not os.environ.get("NO_PILL_CLEAR"):
        wfn = pillclear.width_fn(os.path.join(wd, "fonts", "Fredoka-SemiBold.ttf"))
        kept, aboves = [], {}
        for p in sorted(pills, key=lambda p: p["t0"]):
            k, g = p["scene"], starts[p["scene"]]
            sc = scenes[k]
            if k not in heads:
                measure(k, sc)
                if heads[k] is None:
                    report.setdefault("notes", []).append(f"scene {k+1}: head not measured (uv/cv2) - pills checked "
                                                          "by skin share only")
            try:
                series = pillclear.skin_series(P(sc["video"]), p["text"], sc["_T"], sc["_D"])
            except Exception as e:                                           # a measuring error never blocks post
                report.setdefault("notes", []).append(f"pill '{p['text']}': face check not run ({e})")
                kept.append(p)
                continue

            if k not in aboves:
                try:
                    aboves[k] = pillclear.skin_above(P(sc["video"]), sc["_T"], sc["_D"])
                except Exception:
                    aboves[k] = []

            def fit(a, b, p=p, k=k, series=series):
                if allf.get(k):
                    hs = pillclear.heads_all(pillclear.window(allf[k], a, b))
                else:
                    hs = pillclear.head_boxes(pillclear.window(heads[k], a, b)) if heads[k] else []
                spot = pillclear.slot_all(hs, lambda f: wfn(p["text"], f))
                if spot is None or (not hs and pillclear.on_face(series, a, b)):
                    return None
                if not hs and heads[k] and pillclear.cut_face(aboves[k], heads[k], a, b):
                    return None             # a face cut by the frame top (lean-in) sits under the band
                return spot

            taken = [(q["t0"] - g, q["t1"] - g) for q in kept if q["scene"] == k] + ([(a3 - g, b3 - g)] if ins3 else [])
            hi = sc["_D"] - (xf if k < len(scenes) - 1 else 0.0) - 0.15
            got = pillclear.relocate(fit, p["t0"] - g, p["t1"] - g, 0.1 + (xf if k else 0.0), hi, taken)
            if got is None:
                # 12-28: 9 of 15 clips lost a pill here and 6 went out with no big word at all (fence, kai): the note asked IU to add it by hand.
                # autogfx gfx places it now (a headline may stand under her chin, a pill never)
                t0 = min(p["t0"], g + max(0.0, sc["_D"] - HANDED_S))
                report.setdefault("headlines", []).append({"text": p["text"], "start": round(t0, 2), "end": round(min(max(p["t1"], t0 + HANDED_S), g + sc["_D"]), 2),
                                                           "from": "pill", "shot": k + 1})
                report.setdefault("notes", []).append(
                    f"pill '{p['text']}' DROPPED: her face fills the pill band of scene {k+1} wherever no other "
                    f"pill shows (close-up) - `autogfx.py gfx` draws it as a headline by itself (report `headlines`), add nothing by hand")
                continue
            if abs(got[0] - (p["t0"] - g)) > 0.01 or abs(got[1] - (p["t1"] - g)) > 0.01:
                report.setdefault("notes", []).append(
                    f"pill '{p['text']}' moved {p['t0']:.2f}-{p['t1']:.2f} -> {g+got[0]:.2f}-{g+got[1]:.2f}: "
                    f"it was on her face (close-up)")
                p["t0"], p["t1"] = g + got[0], g + got[1]
            p["x"], p["font"] = got[2]
            if p["x"] is not None:
                report.setdefault("notes", []).append(
                    f"pill '{p['text']}' {p['t0']:.2f}-{p['t1']:.2f} beside her head: x {p['x']}, {p['font']} pt")
            kept.append(p)
        pills = kept
    pills.sort(key=lambda p: p["t0"])
    for p in pills:
        if len(p["text"].split()) > 2:
            raise SystemExit(f"pill '{p['text']}' has >2 words")
        if re.search(r"[\u0E00-\u0E7F]", p["text"]):
            raise SystemExit(f"pill '{p['text']}' contains Thai glyphs (banned on pills)")
        p["t1"] = min(p["t1"], total)
    for x, y in zip(pills, pills[1:]):
        if y["t0"] < x["t1"]:
            raise SystemExit(f"pills overlap: '{x['text']}' {x['t1']:.2f} > '{y['text']}' {y['t0']:.2f}")
    chain = []
    for i, p in enumerate(pills):
        tf = os.path.join(wd, f"pill_{i}.txt")
        open(tf, "w", encoding="utf-8").write(p["text"])
        fs = p.get("font") or 40
        x = "(w-text_w)/2" if p.get("x") is None else str(p["x"] + 17)    # box edge -> text origin (14 box + 3 outline)
        chain.append(f"drawtext=fontfile={wd}/fonts/Fredoka-SemiBold.ttf:textfile={tf}:fontcolor=white:"
                     f"fontsize={fs}:borderw=3:bordercolor=0x5A2A4A:box=1:"
                     f"boxcolor={PILL_COLORS[i % 4]}@0.92:boxborderw=14:x={x}:y={a.pill_y + (40 - fs) // 2}:"
                     f"enable='between(t,{p['t0']:.3f},{p['t1']:.3f})'")
    with open(os.path.join(wd, "pills.txt"), "w") as f:
        for p in pills:
            f.write(f"{p['t0']:.2f}-{p['t1']:.2f}\t{p['text']}\n")

    # ---- 4. whoosh track
    wh = os.path.join(wd, "whoosh.wav")
    make_whoosh(wh)
    hits = [0.0]
    if plan.get("seam_whoosh", True):
        hits += [s["global_start"] - 0.25 for s in report["scenes"][1:]]

    # ---- filter graph
    ins, fv, fa = [], [], []
    for k, sc in enumerate(scenes):
        ins += ["-i", P(sc["video"])]
        fv.append(f"[{k}:v]trim=start={sc['_T']}:duration={sc['_D']},setpts=PTS-STARTPTS,"
                  f"fps=24,{SEAM_PAD if xf > 0 and k < len(scenes) - 1 else ''}format=yuv420p,settb=AVTB[v{k}]")
        fa.append(f"[{k}:a]atrim=start={sc['_T']}:duration={sc['_D']},asetpts=PTS-STARTPTS,"
                  f"aresample=48000,aformat=channel_layouts=stereo[a{k}]")
    n = len(scenes)
    vl, al, off = "v0", "a0", 0.0
    for k in range(1, n):
        off += scenes[k-1]["_D"] - xf
        if xf > 0:
            fv.append(f"[{vl}][v{k}]xfade=transition=fade:duration={xf}:offset={off:.3f}[vx{k}]")
            fa.append(f"[{al}][a{k}]acrossfade=d={xf}[ax{k}]")
        else:
            fv.append(f"[{vl}][v{k}]concat=n=2:v=1:a=0[vx{k}]")
            fa.append(f"[{al}][a{k}]concat=n=2:v=0:a=1[ax{k}]")
        vl, al = f"vx{k}", f"ax{k}"
    fx = ""
    if ins3:
        ins += ["-i", P(ins3["file"]), "-i", P(ins3["sfx"])]
        fade_in = "" if ins3.get("ring") else "fade=t=in:st=0:d=0.12:alpha=1,"       # the ring opens on her own footage
        fv.append(f"[{n}:v]fps=24,format=yuva420p,{fade_in}fade=t=out:st={ins3['dur'] - 0.12:.3f}:d=0.12:alpha=1,"
                  f"setpts=PTS-STARTPTS+{a3:.3f}/TB[i3]")
        fv.append(f"[{vl}][i3]overlay=eof_action=pass:format=yuv420:enable='between(t,{a3:.3f},{b3:.3f})'[vi3]")
        fa.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(a3 * 1000)}:all=1[fx3]")
        vl, fx, n = "vi3", "[fx3]", n + 2
    ins += ["-i", wh]
    fa.append(f"[{n}:a]volume={a.whoosh_gain},asplit={len(hits)}" + "".join(f"[w{i}]" for i in range(len(hits))))
    for i, h in enumerate(hits):
        fa.append(f"[w{i}]adelay={int(max(0, h) * 1000)}:all=1[wd{i}]")
    fa.append(f"[{al}]" + "".join(f"[wd{i}]" for i in range(len(hits))) + fx +
              f"amix=inputs={len(hits) + (2 if fx else 1)}:duration=first:normalize=0,apad=whole_dur={total}[aout]")
    # Flow tags its mp4s sRGB (trc iec61966-2-1); frame props beat -color_trc, so retag here
    vchain = (",".join(chain) + "," if chain else "") + (f"ass={wd}/subs.ass:fontsdir={wd}/fonts:shaping=complex,format=yuv420p,"
              f"setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    fv.append(f"[{vl}]{vchain}[vout]")
    pre = os.path.join(wd, "premaster.mp4")
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.0", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv"]
    sh(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fv + fa),
        "-map", "[vout]", "-map", "[aout]", *enc, "-c:a", "alac", "-ar", "48000", "-ac", "2",
        "-t", f"{total}", pre], timeout=1200)

    # ---- 5. loudness master (gameplay-clips/scripts/master.sh, in place) + faststart remux
    m = sh(["bash", MASTER, pre]).stdout.strip()
    out = a.out if os.path.isabs(a.out) else os.path.join(wd, a.out)
    sh(["ffmpeg", "-y", "-v", "error", "-i", pre, "-c", "copy", "-movflags", "+faststart", out])
    os.remove(pre)
    report["master"] = m
    report["out"] = out
    report["duration_target"] = total
    report["v_dur"] = ffdur(out, "v:0")
    report["a_dur"] = ffdur(out, "a:0")
    if abs(report["v_dur"] - total) > 0.2:
        report["flags"].append(f"the clip is {report['v_dur']:.2f} s, the plan {total:.2f} s: a scene is missing from the build, look at the file before anything else")
    report["pills"] = [(round(p["t0"], 2), round(p["t1"], 2), p["text"]) for p in pills]
    # pills that slid beside her head (x = box left edge, same band y): the rows above stay [t0, t1, text]
    report["pill_slots"] = [{"text": p["text"], "start": round(p["t0"], 2), "end": round(p["t1"], 2), "x": p["x"],
                             "font": p["font"]} for p in pills if p.get("x") is not None]
    report["subs"] = [(round(e["t0"], 2), round(e["t1"], 2), " / ".join(e["lines"])) for e in events]
    # where each sub is drawn (moved ones off the band): autogfx headlines + graphics_layer --check read it
    report["sub_rects"] = [[round(v) for v in ch["rect"]] for ch in places]
    report["whoosh_at"] = [round(h, 2) for h in hits]
    json.dump(report, open(os.path.join(wd, "report.json"), "w"), ensure_ascii=False, indent=1)

    if a.sheet:
        contact_sheet(out, pills, events, os.path.join(wd, "sheet.jpg"))

    # ---- console summary
    for s in report["scenes"]:
        if s.get("silent"):
            print(f"{s['video']}: trim={s['trim_s']}s SILENT (no ASR/subs)")
            continue
        pe = [abs(x["err_end_of_speech"]) for x in s["pause_errors"]] + \
             [abs(x["err_start_of_speech"]) for x in s["pause_errors"]]
        print(f"{s['video']}: trim={s['trim_s']}s model={s['asr_model']} CER={s['cer']} "
              f"(prompted {s['cer_prompted']}, timing from {s['timing_from']}) "
              f"match={s['phrases_matched']}+{s['phrases_partial']}p/{s['phrases_total']} mode={s['align_mode']} "
              f"pause_err mean={sum(pe)/len(pe) if pe else 0:.3f}s max={max(pe) if pe else 0:.3f}s "
              f"onset_err={s['speech_onset_err_s']} snapped={s['boundaries_snapped']}")
    for f in report["flags"]:
        print("FLAG:", f)
    for f in report.get("notes", []):
        print("NOTE:", f)
    print(m)
    print(f"OUT {out} v={report['v_dur']:.3f} a={report['a_dur']:.3f} target={total}")


def contact_sheet(video, pills, events, path):
    """One tile per pill and sub event, via postsheet.py (labels in a gutter, not on the frame)."""
    import postsheet
    pts = [((p["t0"] + p["t1"]) / 2, "pill " + p["text"]) for p in pills]
    pts += [((e["t0"] + e["t1"]) / 2, f"sub {i}") for i, e in enumerate(events)]
    pts.sort()
    postsheet.sheet(video, [(t, f"{t:.2f}s {lab}"[:38], None) for t, lab in pts], path, tile=240, cols=6)
    print("sheet:", path, [f"{t:.2f} {l}" for t, l in pts])


if __name__ == "__main__":
    main()
