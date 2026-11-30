#!/usr/bin/env python3
"""Find (and optionally cut) phrases Flow repeated in a RAW presenter scene (Fix 2026-11-07).

Flow pads a short voiceover by saying a phrase or word chunk twice ("สเต็ปง่ายๆ สเต็ปง่ายๆ").
post_presenter's prompted ASR HIDES this (it snaps onto the script), so this runs UNPROMPTED,
word-level, vad_filter=False, and looks for an ADJACENT doubled character run that the script
itself does not contain twice.

Usage (one scene at a time - RAM):
  uv run --with faster-whisper --with numpy python detect_repeats.py scene_raw.mp4 \
      --script prompt_s2.txt [--cut scene_cut.mp4] [--fps 24] [--min 4]
--script: a prompt file (text inside  Audio (Thai voiceover): "...") or the plain script.
Prints JSON {repeats:[{text,t0,t1,cut:[a,b]}], cut_file, kept_s}; exit 0 = clean,
3 = repeats found (cut applied when --cut given), 2 = error.
Cut = trim/atrim + concat with 10 ms fades, FB-safe High/yuv420p/L4.0 bt709 faststart.
Edges are the midpoints of the silence gaps around the repeat, snapped DOWN to frame times.
Report every cut (time + text + seconds removed) in the delivery.

deli-trash-can (2026-11-30): Flow said 'ปิดเบาไม่กระแทก' and 'ลิงก์อยู่ใต้คลิปนะ' twice each and this exited 0
both times (Fix heard them). A full pass collapses a doubled phrase into one: whisper small writes it ONCE plus a
standalone 'ๆ' (which norm() used to strip), medium stretches one character over the second copy. So besides the
adjacent run, a repeat is (b) a standalone ๆ token the script does not have at that place, and (c) an adjacent run
found when each WINDOW (4 s, hop 1 s) is transcribed on its own. Cut edges snap to the quietest 10 ms within
+-0.15 s (ASR word times jitter ~0.15 s).
"""
import argparse, json, math, os, re, subprocess, sys, tempfile, wave

THAI_MARKS = re.compile(r"[\s\u200b.,!?\"'“”…]+")


def norm(s):
    s = s.replace("ๆ", "")            # ASR writes ง่ายง่าย for ง่ายๆ; compare without the repeat mark
    return THAI_MARKS.sub("", s)


def script_text(path):
    t = open(path, encoding="utf-8").read() if os.path.exists(path) else path
    m = re.search(r'Audio \(Thai voiceover\)[^"“]*["“](.+?)["”]', t, re.S)
    return m.group(1) if m else t


def expand_mai_yamok(s):
    # "ง่ายๆ" -> "ง่ายง่าย" so the script and ASR spell the doubling the same way
    out = re.sub(r"([\u0E00-\u0E7F]{1,6}?)\s*ๆ", r"\1\1", s)
    return THAI_MARKS.sub("", out)


WIN, HOP = 4.0, 1.0          # s: a doubled phrase up to WIN - HOP long sits whole inside one window
SNAP = 0.15                  # s: cut edges move to the quietest 10 ms within this


def load_audio(wav):
    import numpy as np
    w = wave.open(wav)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def asr_words(model, audio, offset=0.0):
    """-> [(text, t0, t1)] (absolute s), unprompted, no VAD, word-level."""
    segs, _ = model.transcribe(audio, language="th", vad_filter=False, word_timestamps=True)
    return [(wd.word, offset + wd.start, offset + wd.end) for sg in segs for wd in sg.words]


def chars_of(words):
    chars = []          # (char, t0, t1)
    for word, t0, t1 in words:
        txt = THAI_MARKS.sub("", word)
        if not txt:
            continue
        n = len(txt)
        for k, c in enumerate(txt):
            chars.append((c, t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n))
    return chars


def asr_chars(wav):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    return chars_of(asr_words(m, load_audio(wav)))


def yamok_repeats(words, script_raw, dur):
    """(b) A standalone ๆ after a word = whisper's way of writing that the phrase came twice. Legit when the script
    itself has ๆ right after that word ('ง่ายๆ'). -> [{"text", "t0", "t1"}]: t0 = the ๆ token, t1 = the next word."""
    out = []
    raw = THAI_MARKS.sub("", script_raw)
    for i, (w, t0, t1) in enumerate(words):
        if w.strip() != "ๆ" or i == 0:
            continue
        prev = THAI_MARKS.sub("", words[i - 1][0]).replace("ๆ", "")
        if prev and (prev[-3:] + "ๆ") in raw:
            continue
        nxt = next((x[1] for x in words[i + 1:] if THAI_MARKS.sub("", x[0])), dur)
        back = "".join(THAI_MARKS.sub("", x[0]) for x in words[max(0, i - 6):i]).replace("ๆ", "")
        # whisper's next-word time is early here (deli-trash-can: 'ถัง' read at 6.04, spoken at 6.23): give the end
        # edge room to find the real gap
        end = max(t1, nxt - 0.03)
        out.append({"text": back[-12:], "t0": t0, "t1": end, "how": "ๆ",
                    # search windows for the two cut edges: the gap before the second copy sits up to ~0.2 s from
                    # whisper's ๆ time (9.00 vs 9.16 on deli-trash-can), the gap after it up to 0.25 s late
                    "a_win": (min(words[i - 1][2], t0) - 0.15, t0 + 0.25), "b_win": (end - 0.05, min(dur, end + 0.25))})
    return out


WIN_MIN = 2.0                # s: a shorter tail window is mostly silence, where whisper invents speech
SCRIPT_MATCH = 0.6           # a window repeat must read like a stretch of the script (ASR misspells Thai)


def in_script(text, script_x):
    """Best difflib ratio of `text` against a same-length stretch of the script: a window read that doubles words
    nobody scripted is whisper hallucinating in near-silence (onikuma-t27: 'สวัสดีครับสวัสดีครับ' in the last
    second of a shot whose script has no greeting)."""
    import difflib
    t, n = norm(text), len(norm(text))
    if not t or not script_x:
        return 0.0
    return max(difflib.SequenceMatcher(None, t, script_x[i:i + n]).ratio()
               for i in range(0, max(1, len(script_x) - n + 1)))


def window_repeats(model, audio, script_x, dur, min_len):
    """(c) Each WIN-s window read on its own: an adjacent doubled run the full pass merged."""
    out, t = [], 0.0
    while t < dur - 0.5:
        if min(dur, t + WIN) - t < WIN_MIN:
            break
        a0, a1 = int(t * 16000), int(min(dur, t + WIN) * 16000)
        ch = chars_of(asr_words(model, audio[a0:a1], t))
        for r in find_repeats(ch, script_x, min_len):
            if in_script(r["text"], script_x) < SCRIPT_MATCH:
                continue
            out.append({"text": r["text"], "t0": ch[r["i0"]][1], "t1": ch[r["i1"]][2], "how": "window",
                        "prev_end": ch[r["i0"] - 1][2] if r["i0"] > 0 else None,
                        "next_start": ch[r["i1"] + 1][1] if r["i1"] + 1 < len(ch) else None})
        t += HOP
    return out


def quiet_at(audio, t, lo, hi):
    """The centre of the quietest 10 ms window in [t-SNAP, t+SNAP], kept inside [lo, hi]."""
    import numpy as np
    a, b = max(lo, t - SNAP), min(hi, t + SNAP)
    if b - a < 0.02:
        return t
    step = 160
    i0, i1 = int(a * 16000), int(b * 16000)
    seg = audio[i0:i1]
    if len(seg) < step:
        return t
    rms = [float(np.sqrt(np.mean(seg[k:k + step] ** 2))) for k in range(0, len(seg) - step + 1, step)]
    k = min(range(len(rms)), key=lambda x: (rms[x], abs(i0 / 16000 + x * step / 16000 - t)))
    return (i0 + k * step + step / 2) / 16000


def quiet_min(audio, lo, hi):
    """Centre of the quietest 10 ms anywhere in [lo, hi]."""
    return quiet_at(audio, (lo + hi) / 2, lo, hi) if hi - lo <= 2 * SNAP else min(
        (lo + k * 0.01 for k in range(int((hi - lo) / 0.01))), key=lambda t: level(audio, t))


def level(audio, t):
    """dB of the 10 ms centred on t."""
    import numpy as np
    i = max(0, int(t * 16000) - 80)
    seg = audio[i:i + 160]
    return 20 * math.log10(float(np.sqrt(np.mean(seg ** 2))) + 1e-9) if len(seg) else -120.0


def snap_frame(audio, t, fr, lo, hi):
    """The frame boundary next to t (inside [lo, hi]) that is quieter: flooring alone put deli-trash-can's cut
    end at 6.042, in the repeat's decay, when the gap ran 6.05-6.21."""
    cand = [x for x in (math.floor(t / fr) * fr, math.ceil(t / fr) * fr) if lo - 1e-6 <= x <= hi + 1e-6]
    return min(cand, key=lambda x: (level(audio, x), abs(x - t))) if cand else t


def merge_spans(spans):
    """Repeats found more than once (full pass, ๆ, several windows) -> one span each, time order."""
    out = []
    for r in sorted(spans, key=lambda r: r["t0"]):
        if out and r["t0"] < out[-1]["t1"] - 0.05:
            if r["t1"] - r["t0"] > out[-1]["t1"] - out[-1]["t0"]:
                out[-1] = {**r, "how": out[-1]["how"] + "+" + r["how"]}
            else:
                out[-1]["how"] = out[-1]["how"] + "+" + r["how"]
            continue
        out.append(dict(r))
    return out


def find_repeats(chars, script_x, min_len=4, max_len=24):
    s = "".join(c for c, _, _ in chars)
    found, i = [], 0
    while i < len(s):
        hit = None
        for L in range(min(max_len, (len(s) - i) // 2), min_len - 1, -1):
            a, b = s[i:i + L], s[i + L:i + 2 * L]
            if a == b and (a + a) not in script_x:
                hit = L
                break
        if hit:
            j0, j1 = i + hit, i + 2 * hit - 1          # second occurrence = the one we drop
            found.append({"text": s[j0:j1 + 1], "i0": j0, "i1": j1})
            i += 2 * hit
        else:
            i += 1
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--script", required=True)
    ap.add_argument("--cut"); ap.add_argument("--fps", type=float, default=24.0)
    ap.add_argument("--min", type=int, default=4)
    a = ap.parse_args()
    import heavylock
    heavylock.acquire("detect_repeats")
    wd = tempfile.mkdtemp(prefix="rep_", dir=os.environ.get("TMPDIR", "/opt/data/cache/scratch"))
    wav = os.path.join(wd, "a.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-ac", "1", "-ar", "16000", wav], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                a.video], capture_output=True, text=True, check=True).stdout)
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    audio = load_audio(wav)
    words = asr_words(model, audio)
    chars = chars_of(words)
    raw_script = script_text(a.script)
    sx = expand_mai_yamok(raw_script)
    spans = []
    for r in find_repeats(chars, sx, a.min):
        spans.append({"text": r["text"], "t0": chars[r["i0"]][1], "t1": chars[r["i1"]][2], "how": "adjacent",
                      "prev_end": chars[r["i0"] - 1][2] if r["i0"] > 0 else None,
                      "next_start": chars[r["i1"] + 1][1] if r["i1"] + 1 < len(chars) else None})
    spans += yamok_repeats(words, raw_script, dur)
    if not os.environ.get("REPEATS_NO_WINDOWS"):
        spans += window_repeats(model, audio, sx, dur, a.min)
    out = {"asr": "".join(c for c, _, _ in chars), "repeats": [], "cut_file": None, "kept_s": dur}
    fr = 1.0 / a.fps
    cuts = []
    for r in merge_spans(spans):
        t0, t1 = r["t0"], min(dur, r["t1"])
        prev_end = r.get("prev_end") if r.get("prev_end") is not None else t0
        next_start = r.get("next_start") if r.get("next_start") is not None else min(dur, t1 + 0.1)
        # never eat into the kept words: start >= previous word's end, end <= next word's start - 30 ms; then the
        # quietest 10 ms near each edge (a mid-syllable cut clicks)
        ca = max((prev_end + t0) / 2, prev_end)
        cb = min((t1 + next_start) / 2, next_start - 0.03) if t1 < dur - 0.05 else dur
        cb = dur if cb >= dur - 0.05 else cb
        alo, ahi = r.get("a_win") or (prev_end, t0 + 0.05)
        blo, bhi = r.get("b_win") or (t1 - 0.05, next_start - 0.03)
        if r.get("a_win"):
            ca = quiet_min(audio, alo, ahi)
        ca = snap_frame(audio, quiet_at(audio, ca, alo, ahi), fr, alo, ahi)
        if cb < dur - 0.05:
            if r.get("b_win"):
                cb = quiet_min(audio, blo, bhi)
            cb = snap_frame(audio, quiet_at(audio, cb, blo, bhi), fr, blo, bhi)
        if cb - ca < 0.2 or any(ca < y and cb > x for x, y in cuts):
            continue
        cuts.append((round(ca, 3), round(cb, 3)))
        out["repeats"].append({"text": r["text"], "t0": round(t0, 2), "t1": round(t1, 2), "how": r["how"],
                               "cut": [round(ca, 3), round(cb, 3)]})
    if cuts and a.cut:
        keep, last = [], 0.0
        for ca, cb in cuts:
            keep.append((last, ca)); last = cb
        keep.append((last, dur))
        fv, fa, cat = [], [], ""
        for k, (x, y) in enumerate(keep):
            fv.append(f"[0:v]trim={x}:{y},setpts=PTS-STARTPTS[v{k}]")
            fa.append(f"[0:a]atrim={x}:{y},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                      f"afade=t=out:st={max(0, y - x - 0.01):.3f}:d=0.01[a{k}]")
            cat += f"[v{k}][a{k}]"
        fc = ";".join(fv + fa) + f";{cat}concat=n={len(keep)}:v=1:a=1[v][a]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", a.cut], check=True)
        out["cut_file"] = a.cut
        out["kept_s"] = round(sum(y - x for x, y in keep), 3)
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(3 if out["repeats"] else 0)


if __name__ == "__main__":
    main()
