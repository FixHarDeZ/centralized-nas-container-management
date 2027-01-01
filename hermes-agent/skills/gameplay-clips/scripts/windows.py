#!/usr/bin/env python3
"""windows.py — every usable footage window of one trailer, measured, in one run.

Run (in the container, from the clip workdir):
  uv run --with faster-whisper --with rapidocr-onnxruntime --with numpy --with pillow \
      python <skill>/scripts/windows.py tr_x.mp4 [--vtt subs_x.en.vtt] [--rebase S] [--min 1.0]
  -> tr_x_windows.json + tr_x_windows.jpg (one labelled sheet, already vision-sized) + a table on stdout

Why (lego-hp-switch2-gameplay 2026-11-17, 535 min): Hermes found the windows by hand — ASR, VTT, OCR,
luma, VAD and vision maps read and re-read in its head for 6.5 hours, 100-200k chars of reasoning a
turn. This script does that join once. A window here is a run of the source that is
  * speech-free: silero VAD united with the auto-caption cues when --vtt is given, each padded PAD s.
    No --vtt (yt-dlp auto-subs 429 / none): faster-whisper runs on the source too, and a whisper WORD
    that overlaps or sits within ASR_NEAR s of a VAD span EXTENDS it (switch2-oblivion-rd 2026-11-22: VAD
    ended quiet speech under music ~1 s early). A whisper word far from any VAD span is dropped (music
    hallucinates words, "do do do" on lego-hp). The joined speech is written as <stem>_speech.vtt (master
    time with --rebase) = the build_v5 "vtt" key, so build and table agree — with --vtt too (word spans
    + VAD, never the raw captions). --no-asr skips whisper;
  * not dark: per-frame luma (4 fps, whole frame) >= DARK; a black dip at a cut never starts a seg;
  * not washed out: every frame at the source rate (64x36 gray) — mean > WASH_MEAN with almost no detail
    = a white flash cut (switch2-oblivion-rd 2026-11-22: 2-5 frame flashes at most of the trailer's cuts,
    one blinked in the hook; 4 fps misses them), padded WASH_PAD;
  * text-free: RapidOCR at 1 s over the candidates only, every text run's edges re-scanned at 0.25 s.
    A string seen on >= half the scanned frames is a persistent overlay (watermark, HUD, rating bug):
    reported, never dirty. One-character hits are listed as `suspect`, never dirty — unless the glyph is BIG
    (box >= BIG_GLYPH of the frame height, confident, not a thin I/L/1): typography, dirty;
  * not a date reveal: the DATE_LEAD s before any date / year hit are dirty. fate-extra-record-ps5 2026-11-27
    shipped giant "2" / "02" / "JA" fragments (the release-date animation before "JAN 28, 2027"): OCR read only a
    few of those frames, as single characters (`suspect`), and both windows there were offered as clean.
Each window also carries its motion (mean frame difference; `static` = a card or a still), the hard
cuts inside it and the best 3 tile times. The sheet shows those tiles labelled `W<n> <t>`, for ONE
vision call: gameplay / cutscene / card / logo per window. Pick segs from the table; don't re-measure.

--song: the soundtrack is a SONG with no narration (lyrics under music, footage-sourcing §0): no VAD, no whisper,
no caption spans — speech is empty and <stem>_speech.vtt is header-only (the build_v5 "vtt"). gta6-codebox-gp2
2026-11-25: the "Now Playing" clips' lyrics counted as speech left 1.5 s of 19 s; Hermes worked the rule out in
a 20-min reasoning turn. With --vtt the script prints a SONG? hint when the captions have [Music] / ♪ cues and
no ">>" speaker mark.
--ocr-step S: OCR sample step (default 1.0). Game footage with button prompts that flash for under a second
(gta6: an L2 prompt at 12.5 s, between the 1 s samples) wants 0.5.
--hud-ok: a gameplay capture where Fix accepts the game's HUD (Fix 2026-11-27, fate-extra-record-ps5: real gameplay with
HUD beats an 8 s clean cinematic cut). A short small string (<= HUD_WORDS words, <= HUD_CHARS chars, box under
HUD_MAX_H of the frame: "Saber Lv. 3", "MP 11/11", "/3") is listed per window as `hud`, never dirty. Still text
(besides the list below): a recorder / kiosk timer "55:54/60:00" or REC (TIMER_RE). Still text:
dialogue lines and other sentences, anything HUD_MAX_H or taller (BATTLE START / ENEMY TURN banners, big damage
popups, title supers), big glyphs, dates and the date reveal. Measured on the TGS 2026 Saber capture (292 s): its text
runs 1.7-4.1 % of the frame height (p10-p99) and the dialogue lines sit in the same 3.5-6 % band as the labels, so
length, not size, splits them. Replay: default STOP 1.2 s; --hud-ok USABLE 21.5 s in 8 battle windows.
--rebase S: the master was encoded from `-ss S`; table and JSON also give master times (t - S).
Exit 0 always when it ran; the last line says USABLE (>= 15 s), SHORT (> 5 s: enough to build a short clip, no question
to Fix, Fix 2026-12-18) or STOP (<= 5 s). SKILL.md "Length" sums the unique seconds over the official sources.
"""
import argparse
import concurrent.futures
import json
import os
import queue
import re
import subprocess
import sys

PAD = 0.15          # speech padding each side (auto-captions lag VAD by up to ~1 s; both are kept)
DARK = 25.0         # mean luma below this = black dip / fade (footage-sourcing §5c)
FPS = 4             # frame-stat rate
# Split-screen co-op (ittw-gameplay 2026-12-01): two views meet at the centre column, the centre crop frames
# neither player (look-v5.md -> hero_x / win_x). Measured at 320x180, 2 fps, edge ratio rolled over 5 frames:
# > 2.5 on 46-48 % of ittw's two trailers, 1-8 % of rs3 / wo-long / eternal-anima / village (their hits =
# centred logos / ESRB / subtitle cards, already text, and a few dark centred-subject frames, short runs).
# 160x90 separated worse (33 % vs up to 11 %).
SPLIT_FPS, SPLIT_W, SPLIT_H = 2, 320, 180
SPLIT_EDGE = 2.5    # seam |dx| / median column |dx|
SPLIT_SHARE = 0.6   # share of a window's frames over SPLIT_EDGE = a split-screen window
WASH_MEAN, WASH_STD = 225.0, 12.0   # 64x36 gray (same numbers as build_v5's seg check)
WASH_PAD = 0.1      # the ramp frames either side of a flash (205-215 luma) are half white too
ASR_NEAR = 1.5      # s: a whisper word this close to a VAD span is the same speech, VAD cut its tail
OCR_STEP = 1.0
REFINE = (0.25, 0.5, 0.75)
READ_MIN = 0.5      # RapidOCR's own text_score default: the map holds nothing under it
MIN_SCORE = 0.6     # RapidOCR confidence for a hit
# RapidOCR has no Thai model: a Thai line comes back as Latin gibberish at 0.5-0.6 ("wsaunasusunsiw aw" = the
# "สื่อเพื่อการโฆษณา | สี รูปร่าง…" legal line huawei-freeclip2s-2 2026-12-04 shipped). Under MIN_SCORE it never
# dirties a window, but a WEAK_MIN+ read of >= WEAK_CHARS is listed per window as `weak` so it is never silent:
# `ocr_scan.py SRC A B out.json 0.5` gives each one a TEXT / MOVING verdict.
WEAK_MIN = 0.45
WEAK_CHARS = 3
BIG_GLYPH = 0.12    # x frame height: a one-character hit this tall is typography (fate: '8' 0.32, '21' 0.14)
BIG_SCORE = 0.8     # ... and this confident
THIN = {"I", "L", "1"}   # poles, edges and rails read as these: never "big typography" on their own
HUD_MAX_H = 0.06    # --hud-ok: a short string under this x frame height is game HUD, not a super
HUD_WORDS = 3       # ... of at most this many words
HUD_CHARS = 14      # ... and this many characters ("Saber Lv. 3", "MP 11/11", "Flash Edge")
DATE_LEAD = 10.0    # s before a date hit: the reveal animation (fate: 175.6-184.6 before "JAN 28, 2027" at 185)
# years 2020-2039 only (hw-fit5's watch UI read "1952"); d/m/y needs the full year (specs read "1.5-10")
DATE_RE = re.compile(r"\b20[23]\d\b|\b\d{1,2}[./-]\d{1,2}[./-]20\d\d\b|\b(JAN(UARY)?|FEB(RUARY)?|MAR(CH)?|"
                     r"APR(IL)?|MAY|JUNE?|JULY?|AUG(UST)?|SEPT?(EMBER)?|OCT(OBER)?|NOV(EMBER)?|DEC(EMBER)?)\.?\s*\d{1,2}\b",
                     re.I)
# a recorder / demo-kiosk timer is not game HUD even under --hud-ok: rs3-destinies-gp 2026-11-29 shipped
# "● 55:54/60:00" (a TGS booth capture) for 3 s. elapsed/total clocks and REC marks only; a race lap time stays HUD
TIMER_RE = re.compile(r"\d{1,2}\s*[:：]\s*\d{2}\s*/\s*\d{1,3}\s*[:：]\s*\d{2}|\bREC\b", re.I)  # noqa: RUF001 (full-width forms are real input)
# a burned subtitle line, in shares of the frame (re-requiem-anniv trailer: cx 0.49-0.51, cy 0.934-0.937, h 0.042-0.054)
SUB_CX, SUB_CY, SUB_TOP, SUB_H = 0.06, 0.02, 0.75, (0.02, 0.08)
SUB_LINES = 2       # different lines read at one height before it counts as the subtitle band
SUB_SEEDS = 16      # frames read inside speech to learn that band: subs sit where people talk, and no window is there
UNREAD_SUB = "<unread subtitle line>"
STATIC = 1.5        # mean abs frame diff (0-255, 160x90 gray) under this = static card / still
CUT_MIN = 20.0      # a frame diff above max(CUT_MIN, 6 x median) = hard cut
USABLE_S = 15.0
SHORT_S = 5.0       # Fix 2026-12-18: "ช่วงคลีนมากกว่า 5 วิสามารถทำได้เลยไม่ต้องมาถาม confirm"
LONG_SRC = 420.0    # s: a source longer than this is scanned in parts (a 27-min capture took 2 h 48 m in one pass)
CHUNK_S = 300.0     # s per part
ENOUGH_S = 60.0     # moving clean s that end the part scan (a clip uses 15-50 s; the rest is choice)


LOOK_STEP = 0.5     # s between the frames Opus reads for burned text
LOOK_MAX = 96       # ... at most, = 8 sheets, 4 at a time
LOOK_TILES, LOOK_COLS, LOOK_W = 12, 3, 512


# ---------------------------------------------------------------- span arithmetic (pure)
def merge(spans, join=0.0):
    out = []
    for a, b in sorted((float(a), float(b)) for a, b in spans if b > a):
        if out and a <= out[-1][1] + join:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(round(a, 3), round(b, 3)) for a, b in out]


def subtract(base, bad):
    """base minus bad, both span lists."""
    bad = merge(bad)
    out = []
    for a, b in merge(base):
        cur = a
        for x, y in bad:
            if y <= cur or x >= b:
                continue
            if x > cur:
                out.append((cur, x))
            cur = max(cur, y)
        if cur < b:
            out.append((cur, b))
    return [(round(a, 3), round(b, 3)) for a, b in out if b - a > 1e-6]


def pad(spans, p, lo, hi):
    return merge([(max(lo, a - p), min(hi, b + p)) for a, b in spans])


# ---------------------------------------------------------------- OCR map rules (pure)
def norm(text):
    """Letters and digits only. CJK / kana / hangul count: `情報正限` was stripped to "" and a Japanese-subbed trailer read as
    clean (re-requiem-anniv 2026-12-24: マジかよ… and くそ… in both delivered clips)."""
    return re.sub(r"[^0-9A-Z\u3005\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", "", text.upper())


def raw_box(box, text, score, w, h):
    """One detector box, read or not, in shares of the frame: {"cx", "cy", "h", "text", "score"}."""
    xs, ys = [float(p[0]) for p in box], [float(p[1]) for p in box]
    return {"cx": round((min(xs) + max(xs)) / 2 / w, 3), "cy": round((min(ys) + max(ys)) / 2 / h, 3),
            "h": round((max(ys) - min(ys)) / h, 3), "text": str(text or "").strip(), "score": round(float(score or 0), 3)}


def sub_place(b):
    """Where a burned subtitle sits: centred, in the lower part of the frame, one line high."""
    return abs(b["cx"] - 0.5) <= SUB_CX and b["cy"] >= SUB_TOP and SUB_H[0] <= b["h"] <= SUB_H[1]


def sub_bands(raw):
    """[(cy, h)] of the subtitle lines of this source: SUB_LINES or more different sure reads, centred at the same height.
    One line alone is a legal line or a title, not a subtitle track."""
    got = [b for boxes in raw.values() for b in boxes if sub_place(b) and b["score"] >= MIN_SCORE and len(norm(b["text"])) >= 2]
    out = []
    for b in sorted(got, key=lambda b: b["cy"]):
        near = [x for x in got if abs(x["cy"] - b["cy"]) <= SUB_CY]
        if len({norm(x["text"]) for x in near}) >= SUB_LINES and not any(abs(cy - b["cy"]) <= SUB_CY for cy, _ in out):
            hs = sorted(x["h"] for x in near)
            out.append((round(sum(x["cy"] for x in near) / len(near), 3), hs[len(hs) // 2]))
    return out


def unread_subs(ocr_map, raw, bands):
    """The detector finds a kana line and the recogniser has no letters for it (`""` at 0.0, `<·`): a box in the source's own
    subtitle band is a subtitle whatever it reads. Added to the map as UNREAD_SUB, a sure hit."""
    n = 0
    for t, boxes in raw.items():
        if str(t) in ocr_map and any(sub_place(b) and any(abs(b["cy"] - cy) <= SUB_CY and 0.6 * h <= b["h"] <= 1.6 * h for cy, h in bands)
                                     for b in boxes) and not any(i["text"] == UNREAD_SUB for i in ocr_map[str(t)]):
            ocr_map[str(t)].append({"text": UNREAD_SUB, "score": 1.0})
            n += 1
    return n


def overlays(ocr_map):
    """Strings on >= half the scanned frames (and >= 4 of them): watermark / HUD / rating bug."""
    n = len(ocr_map)
    seen = {}
    for items in ocr_map.values():
        for k in {norm(i["text"]) for i in items if norm(i["text"])}:
            seen[k] = seen.get(k, 0) + 1
    failed = norm(GRAB_FAILED)          # a run of failed grabs is never a "persistent overlay"
    return sorted(k for k, c in seen.items() if n >= 4 and c >= max(4, n / 2) and k != failed)


def is_hud(i):
    """--hud-ok: a short, small string (unit name, level, MP, damage number, skill name) = game HUD. A hit with no
    box height (older maps, a failed grab) is never HUD."""
    s = i["text"].strip()
    return "h" in i and float(i["h"]) < HUD_MAX_H and len(s.split()) <= HUD_WORDS and len(s) <= HUD_CHARS


def classify(items, skip, hud=False):
    """-> ('text', [strings]) | ('suspect', [strings]) | ('hud', [strings]) | ('clean', []).
    hud=True (--hud-ok): short small strings are 'hud' (never dirty); sentences (dialogue lines, edition cards),
    anything HUD_MAX_H or taller, big glyphs and dates stay text."""
    real, sus, small = [], [], []
    for i in items:
        k = norm(i["text"])
        if not k or k in skip or float(i.get("score", 1)) < MIN_SCORE:
            continue
        big = float(i.get("h", 0)) >= BIG_GLYPH and float(i.get("score", 1)) >= BIG_SCORE and k not in THIN
        if len(k) >= 2 or big:
            (small if hud and not big and is_hud(i) and not DATE_RE.search(i["text"])
             and not TIMER_RE.search(i["text"]) else real).append(i["text"])
        else:
            sus.append(i["text"])
    return (("text", real) if real else ("suspect", sus) if sus else ("hud", small) if small else ("clean", []))


def weak_reads(items, skip):
    """Multi-character reads under MIN_SCORE (WEAK_MIN+): Thai text looks like this, so the table lists them."""
    return [i["text"] for i in items if norm(i["text"]) not in skip and len(norm(i["text"])) >= WEAK_CHARS
            and WEAK_MIN <= float(i.get("score", 1)) < MIN_SCORE]


def date_hits(ocr_map, skip):
    """[(t, text)] of sampled frames that show a date / year (overlays and unsure reads excluded), by time."""
    out = []
    for t, items in ocr_map.items():
        hit = [i["text"] for i in items if norm(i["text"]) not in skip
               and float(i.get("score", 1)) >= MIN_SCORE and DATE_RE.search(i["text"])]
        if hit:
            out.append((float(t), hit[0]))
    return sorted(out)


def date_leads(ocr_map, skip, lead=DATE_LEAD):
    """[(t - lead, t)] before every sampled frame that shows a date / year (overlays excluded)."""
    return merge([(t - lead, t) for t, _ in date_hits(ocr_map, skip)])


def box_h(box, frame_h):
    """{'h': box height / frame height} for an OCR box (4 points), {} when either is unknown."""
    try:
        ys = [float(p[1]) for p in box]
        return {"h": round((max(ys) - min(ys)) / frame_h, 3)} if frame_h else {}
    except (TypeError, ValueError, IndexError):
        return {}


def frame_size(png):
    try:
        from PIL import Image
        with Image.open(png) as im:
            return im.size
    except Exception:
        return None, None


def dirty_spans(ocr_map, skip, hud=False):
    """Text ranges from sampled OCR: each run of hits spans from the clean sample before it to the
    clean sample after it (conservative: the text may start right after the last clean look)."""
    ts = sorted(ocr_map, key=float)
    hit = [classify(ocr_map[t], skip, hud)[0] == "text" for t in ts]
    out = []
    for i, t in enumerate(ts):
        if not hit[i]:
            continue
        a = float(ts[i - 1]) if i > 0 and not hit[i - 1] else float(t) - OCR_STEP
        b = float(ts[i + 1]) if i + 1 < len(ts) and not hit[i + 1] else float(t) + OCR_STEP
        out.append((a, b))
    return merge(out)


def refine_times(ocr_map, skip, lo, hi, hud=False):
    """0.25 s probes at each edge of a 1 s text run (only where a probe was not taken yet)."""
    ts = sorted(ocr_map, key=float)
    hit = [classify(ocr_map[t], skip, hud)[0] == "text" for t in ts]
    want = set()
    for i, t in enumerate(ts):
        if not hit[i]:
            continue
        t = float(t)
        if i == 0 or not hit[i - 1]:
            want.update(round(t - d, 2) for d in REFINE)
        if i + 1 == len(ts) or not hit[i + 1]:
            want.update(round(t + d, 2) for d in REFINE)
    have = {round(float(t), 2) for t in ts}
    return sorted(t for t in want if lo <= t <= hi and t not in have)


def seed_times(speech, n=SUB_SEEDS):
    """At most n times spread over the speech spans, longest spans first."""
    return sorted({round((a + b) / 2, 2) for a, b in sorted(speech, key=lambda s: s[0] - s[1])[:n]})


def ocr_grid(spans, step=None):
    """Samples every `step` s (default OCR_STEP) covering each candidate span, both ends included."""
    step = step or OCR_STEP
    out = set()
    for a, b in spans:
        t = a
        while t < b - 1e-9:
            out.add(round(t, 2))
            t += step
        out.add(round(b, 2))
    return sorted(out)


# ---------------------------------------------------------------- frame stats (pure part)
def frame_flags(times, luma, diff):
    """-> dark spans, cut times, median diff."""
    half = 0.5 / FPS
    dark = merge([(t - half, t + half) for t, y in zip(times, luma) if y < DARK])
    med = sorted(diff)[len(diff) // 2] if diff else 0.0
    thr = max(CUT_MIN, 6 * med)
    cuts = [round(t, 2) for t, d in zip(times, diff) if d > thr]
    return dark, cuts, med


def describe(a, b, times, luma, diff, cuts, ocr_map, skip, hud=False):
    sel = [i for i, t in enumerate(times) if a <= t <= b]
    ys = [luma[i] for i in sel] or [0.0]
    ds = [diff[i] for i in sel[1:]] or [0.0]
    motion = sum(ds) / len(ds)
    near = [classify(items, skip, hud) for t, items in ocr_map.items() if a - 0.5 <= float(t) <= b + 0.5]
    sus = sorted({s for kind, strs in near if kind == "suspect" for s in strs})
    hud_s = sorted({s for kind, strs in near if kind == "hud" for s in strs})
    weak = sorted({s for t, items in ocr_map.items() if a - 0.5 <= float(t) <= b + 0.5 for s in weak_reads(items, skip)})
    inner = [c for c in cuts if a + 0.1 < c < b - 0.1]
    dur = b - a
    tiles = [round(a + 0.2, 2), round((a + b) / 2, 2), round(b - 0.2, 2)] if dur >= 1.0 else [round((a + b) / 2, 2)]
    return {"start": round(a, 2), "end": round(b, 2), "dur": round(dur, 2),
            "luma_min": round(min(ys), 1), "motion": round(motion, 2), "static": motion < STATIC,
            "cuts": inner, "suspect": sus, **({"weak": weak} if weak else {}), **({"hud": hud_s} if hud else {}), "tiles": tiles,
            "score": round(dur * (0.3 if motion < STATIC else 1.0), 2)}


def wash_spans(means, stds, rate, pad_s=WASH_PAD):
    """Washed-out (white flash) frames at the source rate -> padded spans."""
    half = 0.5 / rate
    return merge([(max(0.0, i / rate - half - pad_s), i / rate + half + pad_s)
                  for i, (m, sd) in enumerate(zip(means, stds)) if m > WASH_MEAN and sd < WASH_STD])


# ---------------------------------------------------------------- media IO
def probe_dur(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def vad_spans(src):
    import numpy as np
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    if len(a) < 1600:
        return []
    ts = get_speech_timestamps(a, VadOptions(threshold=0.5, min_silence_duration_ms=300, speech_pad_ms=100))
    return [(x["start"] / 16000, x["end"] / 16000) for x in ts]


def asr_extend(vad, asr, near=ASR_NEAR):
    """VAD spans extended by the whisper word spans that touch or sit within `near` s of them; a word with no VAD
    span near it is music hallucination and is dropped. Chained words reach further only through the VAD
    span they touch, never word to word."""
    vad = merge(vad)
    keep = [(a, b) for a, b in asr if any(a <= y + near and b >= x - near for x, y in vad)]
    return merge(list(vad) + keep)


def asr_segments(src):
    """faster-whisper (small, int8, English, word timestamps) over the whole source -> [(start, end)] per word."""
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    if len(a) < 1600:
        return []
    segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(
        a, language="en", vad_filter=False, beam_size=1, word_timestamps=True)
    # WORD spans: a segment can run 15 s across music (oblivion 85-102 s) and would swallow every window
    return [(round(wd.start, 2), round(wd.end, 2)) for x in segs for wd in (x.words or []) if wd.end > wd.start]


def write_vtt(spans, path, rebase=0.0):
    def ft(t):
        t = max(0.0, t)
        return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"
    lines = ["WEBVTT", ""]
    for a, b in spans:
        if b - rebase > 0:
            lines += [f"{ft(a - rebase)} --> {ft(b - rebase)}", "speech", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


VTT_TM = r"(\d+):(\d\d):(\d\d)[.,](\d{3})"
WORD_TAG = re.compile(r"<" + VTT_TM + r">\s*<c>(.*?)</c>")
VTT_NOISE = re.compile(r"\[[^\]]*\]|&gt;|&lt;|&amp;|>>|<[^>]*>")
WORD_HOLD, WORD_PAD, WORD_MERGE, ECHO = 0.55, 0.12, 0.35, 0.15


def _sec(m, o):
    return int(m.group(o + 1)) * 3600 + int(m.group(o + 2)) * 60 + int(m.group(o + 3)) + int(m.group(o + 4)) / 1000


def vtt_words(text):
    """YouTube auto-captions ROLL: each cue repeats the previous line and adds a new one whose words carry
    `<t><c> word</c>` tags, and the cue runs until the next one starts — through music ("[music]" cues) and
    pauses. Unioning cue bodies marked dqm-withered-ps5's whole 92 s trailer as speech (0 usable, 2026-12-02;
    IU hand-wrote a word parser). -> [(t, word)]: the new line's first word at the cue start, then each tag."""
    out = []
    for block in text.replace("\r\n", "\n").split("\n\n"):   # a space-only line sits INSIDE a cue
        lines = block.strip("\n").split("\n")
        hdr = next((k for k, ln in enumerate(lines) if "-->" in ln), None)
        if hdr is None:
            continue
        m = re.search(VTT_TM + r"\s*-->\s*" + VTT_TM, lines[hdr])
        if not m:
            continue
        t0, t1 = _sec(m, 0), _sec(m, 4)
        body = [ln for ln in lines[hdr + 1:] if ln.strip()]
        if t1 - t0 < ECHO or not body:
            continue                       # echo cue: the finished line again, ~10 ms long
        new = body[-1]
        if not WORD_TAG.search(new):
            words = VTT_NOISE.sub(" ", new).split()
            out += [(t0 + k * WORD_HOLD, w) for k, w in enumerate(words) if t0 + k * WORD_HOLD < t1]
            continue
        head = VTT_NOISE.sub(" ", new[:new.index("<")]).split()
        out += [(t0, w) for w in head]
        for wm in WORD_TAG.finditer(new):
            w = VTT_NOISE.sub(" ", wm.group(5)).strip()
            if w:
                out.append((_sec(wm, 0), w))
    return sorted(out)


def word_spans(words):
    """[(t, word)] -> merged speech spans: each word [t - pad, t + min(next - t, hold) + pad]."""
    spans = []
    for k, (t, _) in enumerate(words):
        nxt = words[k + 1][0] if k + 1 < len(words) else t + WORD_HOLD
        a, b = max(0.0, t - WORD_PAD), t + min(max(nxt - t, 0.0), WORD_HOLD) + WORD_PAD
        if spans and a - spans[-1][1] < WORD_MERGE:
            spans[-1] = (spans[-1][0], max(spans[-1][1], b))
        else:
            spans.append((a, b))
    return spans


def vtt_spans(path):
    """Speech spans of a caption file: word timestamps when it carries them (rolling auto-captions), else the
    cue spans (manual captions: a cue is the line being said)."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if WORD_TAG.search(text):
        return word_spans(vtt_words(text))
    return [(_sec(m, 0), _sec(m, 4)) for m in re.finditer(VTT_TM + r"\s*-->\s*" + VTT_TM, text)]


def vtt_is_song(path):
    """Auto-captions of a song: [Music] / ♪ cues and no ">>" speaker change mark anywhere. Rolling auto-captions
    write the mark escaped (`&gt;&gt;`): dqm-withered-ps5 2026-12-03 got a false SONG? on a narrated trailer."""
    with open(path, encoding="utf-8", errors="replace") as f:
        txt = f.read().replace("&gt;", ">")
    return ">>" not in txt and bool(re.search(r"\[\s*music\s*\]|♪", txt, re.I))


def frame_stats(src):
    import numpy as np
    w, h = 160, 90
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-an", "-vf", f"fps={FPS},scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    fr = np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w).astype(np.float32)
    times = [round(i / FPS, 3) for i in range(n)]
    luma = [float(f.mean()) for f in fr]
    diff = [0.0] + [float(np.abs(fr[i] - fr[i - 1]).mean()) for i in range(1, n)]
    return times, luma, diff


def seam_ratio(fr):
    """fr = n x H x W gray frames -> per frame: |Δ| across the centre column / median |Δ| across other columns,
    rolled (median of 5) so a seam must persist; 0 for flat frames (std <= 8: black, fades)."""
    import numpy as np
    fr = np.asarray(fr, np.float32)
    if not len(fr):
        return []
    n, h, w = fr.shape
    c = w // 2
    d = np.abs(fr[:, :, 2:] - fr[:, :, :-2]).mean(axis=1)              # column k+1 vs k-1, k = 1..w-2
    ks = [k - 1 for k in range(10, w - 10, 3) if abs(k - c) > 8]
    r = np.where(fr.std(axis=(1, 2)) > 8, d[:, c - 1] / (np.median(d[:, ks], axis=1) + 1), 0.0)
    p = np.pad(r, (2, 2), mode="edge")
    return [float(np.median(p[i:i + 5])) for i in range(n)]


def seam_stats(src):
    """-> (times, seam_ratio) at SPLIT_FPS from a SPLIT_W x SPLIT_H gray decode."""
    import numpy as np
    w, h = SPLIT_W, SPLIT_H
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-an", "-vf",
                          f"fps={SPLIT_FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (w * h)
    fr = np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w)
    return [round(i / SPLIT_FPS, 3) for i in range(n)], seam_ratio(fr)


def split_share(a, b, times, ratio):
    sel = [r for t, r in zip(times, ratio) if a <= t <= b]
    return round(sum(r > SPLIT_EDGE for r in sel) / len(sel), 2) if sel else 0.0


def wash_stats(src):
    """Per-frame mean / std at the source rate (64x36 gray) + that rate."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-an", "-vf", "scale=64:36,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (64 * 36)
    if not n:
        return [], [], 30.0
    fr = np.frombuffer(raw[: n * 64 * 36], np.uint8).reshape(n, 36, 64).astype(np.float32)
    rate = n / probe_dur(src)
    return [float(x) for x in fr.mean(axis=(1, 2))], [float(x) for x in fr.std(axis=(1, 2))], rate


EOF_GAP = 0.1        # ffmpeg cannot seek a frame at t == duration: probe this much before the end
GRAB_FAILED = "<frame grab failed>"
FRAME_JOBS = 4       # frames worked on at the same time; 6 was no faster on the NAS (4 cores, 8 threads)
OCR_ENGINES, OCR_THREADS = 2, 2     # 4 engines are 5 % faster and hold 2.0 GB for 1.3; the container has 4 GB, Chrome and the gateway live there too


def grab_time(t, dur):
    """The time actually grabbed: span ends sit on the duration, which has no frame."""
    return max(0.0, min(float(t), dur - EOF_GAP)) if dur else float(t)


def grab(src, t, out, dur=None):
    """One frame -> `out`, BMP or PNG (the mjpeg encoder refuses the tv-range yuv of a plain libx264 re-encode, which
    killed every grab on 2026-11-18). -> True when the file was written."""
    if os.path.exists(out):
        os.remove(out)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{grab_time(t, dur):.3f}", "-i", src, "-frames:v", "1",
                    "-update", "1", out], capture_output=True)
    return os.path.exists(out) and os.path.getsize(out) > 0


def frame_jobs(src):
    """FRAME_JOBS, or 1 for a source over 1080p (or of unknown size): a 4K AV1 decoder holds 342 MB for 100."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of",
                          "csv=p=0", src], capture_output=True, text=True).stdout
    size = [int(x) for x in re.findall(r"\d+", out)[:2]]
    return FRAME_JOBS if len(size) == 2 and size[0] * size[1] <= 1920 * 1200 else 1


def each_frame(src, times, stem, use, dur=None, grab=None):
    """[use(file) of the frame at every time, None where there is no frame], in the order of `times`, `frame_jobs` at a time.
    A file lives only as long as its `use`. The first error stops the rest and is raised.
    One frame after the other was 205 of the 254 s of a 54 s AV1 trailer (stokke-bedbox 2027-01-01). BMP = the pixels of the
    PNG without the packing, 0.32 s a frame for 0.48."""
    grab = grab or globals()["grab"]

    def one(i, t):
        f = f"{stem}{i}.bmp"        # by place: the same time may come twice
        try:
            return use(f) if grab(src, t, f, dur) else None
        finally:
            if os.path.exists(f):
                os.remove(f)

    with concurrent.futures.ThreadPoolExecutor(frame_jobs(src)) as pool:
        jobs = [pool.submit(one, i, t) for i, t in enumerate(times)]
        try:
            return [j.result() for j in jobs]
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise


class Readers:
    """A few RapidOCR engines behind one callable: one engine on all cores spends much of its time waiting for itself (1.33 s a
    frame, two of two threads 1.05 s, same boxes and scores). An engine keeps state in a call, so each serves one frame at a time."""
    def __init__(self, make, n=OCR_ENGINES):
        self.free = queue.Queue()
        for _ in range(n):
            self.free.put(make())

    def __call__(self, f):
        ocr = self.free.get()
        try:
            return ocr(f)
        finally:
            self.free.put(ocr)


def ocr_frames(src, times, ocr, scratch, dur=None, raw=None):
    """A failed grab counts as text (dirty): an unreadable frame is never called clean. `raw` (a dict) also gets every
    detector box of each frame, the unread ones too; the map itself keeps READ_MIN and up, as RapidOCR's own default does."""
    out = {}
    got = each_frame(src, times, os.path.join(scratch, "_win_"), lambda f: (ocr(f)[0], frame_size(f)), dur)
    for t, read in zip(times, got):
        if read is None:
            print(f"WARN: no frame at {t}s — marked dirty", file=sys.stderr)
            out[str(t)] = [{"text": GRAB_FAILED, "score": 1.0}]
            continue
        found, (fw, fh) = read
        out[str(t)] = [{"text": txt.strip(), "score": round(float(sc), 3), **box_h(box, fh)}
                       for box, txt, sc in (found or []) if txt.strip() and float(sc) >= READ_MIN]
        if raw is not None and fw:
            raw[str(t)] = [raw_box(box, txt, sc, fw, fh) for box, txt, sc in found or []]
    return out


def sheet(src, wins, out, scratch, cols=6, tile_w=300, dur=None):
    from PIL import Image, ImageDraw, ImageFont

    def small(f):
        with Image.open(f) as im:
            im = im.convert("RGB")
        im.thumbnail((tile_w, tile_w))
        return im
    want = [(w["n"], t) for w in wins for t in w["tiles"]]
    ims = each_frame(src, [t for _, t in want], os.path.join(scratch, "_ws_"), small, dur)
    tiles = [(f"W{n} {t:.1f}", im) for (n, t), im in zip(want, ims) if im]
    if not tiles:
        return None
    th = max(im.size[1] for _, im in tiles)
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile_w, rows * (th + 26)), "black")
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, (label, im) in enumerate(tiles):
        x, y = (i % cols) * tile_w, (i // cols) * (th + 26)
        canvas.paste(im, (x, y + 26))
        d.text((x + 4, y + 3), label, fill="yellow", font=font)
    canvas.thumbnail((1600, 1600))
    canvas.save(out, "JPEG", quality=82, optimize=True)
    return out


# ---------------------------------------------------------------- second reader for burned text
def look_times(wins, most=LOOK_MAX):
    """Tile times over the windows, every LOOK_STEP s (wider when that is more than `most` tiles). -> ([t], step)"""
    total = sum(w["end"] - w["start"] for w in wins)
    step = max(LOOK_STEP, total / max(1, most - len(wins)))
    out = []
    for w in wins:
        n = max(1, int((w["end"] - w["start"]) / step))
        out += [round(w["start"] + (w["end"] - w["start"]) * (i + 0.5) / n, 2) for i in range(n)]
    return out[:most], step


def look_sheets(src, times, stem, dur=None, grab=None):
    """LOOK_TILES frames per sheet, each labelled `#<n>` (n = its place in `times`), wide enough to read a subtitle."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default(size=22)

    def tile(f):
        with Image.open(f) as im:
            return im.convert("RGB").resize((LOOK_W, max(1, round(LOOK_W * im.height / im.width))))
    got = list(enumerate(each_frame(src, times, f"{stem}_look_", tile, dur, grab)))
    files = []
    for i in range(0, len(times), LOOK_TILES):
        ims = [(n, im) for n, im in got[i:i + LOOK_TILES] if im]
        if not ims:
            continue
        th = max(im.height for _, im in ims) + 28
        canvas = Image.new("RGB", (LOOK_COLS * LOOK_W, -(-len(ims) // LOOK_COLS) * th), "black")
        d = ImageDraw.Draw(canvas)
        for k, (n, im) in enumerate(ims):
            x, y = k % LOOK_COLS * LOOK_W, k // LOOK_COLS * th
            canvas.paste(im, (x, y + 28))
            d.text((x + 6, y + 1), f"#{n}", fill="yellow", font=font)
        files.append(f"{stem}_look{len(files) + 1}.jpg")
        canvas.save(files[-1], "JPEG", quality=88)
    return files


def look_spans(times, step, tiles, skip=()):
    """Tiles Opus read a subtitle or a title in -> [(t - step, t + step)]: the line may start right after the clean tile before it."""
    out = []
    for h in tiles:
        if h["kind"] in ("sub", "title") and 0 <= h["n"] < len(times) and norm(h["text"]) not in skip:
            t = times[h["n"]]
            out.append((max(0.0, t - step), t + step))
    return merge(out)


def look_text(src, wins, stem, skip=(), dur=None, read=None):
    """Opus 5.6 reads the candidate windows for burned text the OCR has no letters for -> {"spans", "hits"} | {"error"}.
    re-requiem-anniv-sw2 2026-12-24: Japanese subtitles in 4 of 7 windows called clean, two reached Fix's clip."""
    if not wins or os.environ.get("OPUSREAD_OFF"):
        return {"error": "off"} if wins else {"spans": [], "hits": []}
    if read is None:
        from opusread import subs as read
    times, step = look_times(wins)
    files = look_sheets(src, times, stem, dur)
    try:
        got = read(files)
    finally:
        for f in files:
            os.remove(f)
    res = {"spans": look_spans(times, step, got["tiles"], skip), "tiles": len(times), "step": round(step, 2),
           "hits": [{"t": times[h["n"]], "kind": h["kind"], "text": h["text"][:60]} for h in got["tiles"]
                    if 0 <= h["n"] < len(times) and norm(h["text"]) not in skip]}       # a persistent overlay is reported as one already
    if got.get("failed"):
        res["error"] = f"{len(got['failed'])} of {len(files)} sheets not read: {got['failed'][0]}"
    return res


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("--vtt", help="auto-caption VTT of the same file (yt-dlp --write-auto-subs)")
    ap.add_argument("--rebase", type=float, default=0.0, help="master encoded from -ss S: also print t - S")
    # = segplan.SEG_MIN: ittw-gameplay 2026-12-01, the old 1.2 printed STOP 14.2 s on a source holding 15.4 s of
    # windows segplan could pick
    ap.add_argument("--min", type=float, default=1.0, help="shortest window kept (s)")
    ap.add_argument("--max-tiles", type=int, default=36)
    ap.add_argument("--no-asr", action="store_true", help="no --vtt: skip the whisper pass (VAD only)")
    ap.add_argument("--song", action="store_true", help="soundtrack is a song, no narration: no speech spans")
    ap.add_argument("--ocr-step", type=float, default=OCR_STEP, help="OCR sample step, s (0.5 for button prompts)")
    ap.add_argument("--hud-ok", action="store_true",
                    help="gameplay capture, Fix accepts HUD: short small strings do not make a window dirty")
    ap.add_argument("--out")
    ap.add_argument("--sheet")
    ap.add_argument("--full", action="store_true", help=f"scan a source over {LONG_SRC:.0f} s in one pass (slow)")
    ap.add_argument("--chunk", type=float, default=CHUNK_S, help="part length (s) for a long source")
    ap.add_argument("--enough", type=float, default=ENOUGH_S, help="stop scanning parts at this many moving clean s")
    a = ap.parse_args()

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shopee-clip", "scripts"))
    import heavylock
    heavylock.acquire("windows")

    dur = probe_dur(a.src)
    if dur > LONG_SRC and not a.full:
        return scan_parts(a, dur)
    scan(a)


def part_plan(dur, chunk):
    """[(start, length)] of the parts a long source is cut into (a remainder under half a part joins the last)."""
    out, t = [], 0.0
    while t < dur - 1.0:
        n = chunk if dur - (t + chunk) >= chunk / 2 else dur - t        # a tail under half a part joins the last
        out.append((round(t, 2), round(n, 2)))
        t += n
    return out


def scan_parts(a, dur):
    """rs3-destinies-gp 2026-11-29: one pass over a 27-min TGS capture took 2 h 48 m (2508 OCR frames + whisper over
    all of it) while the clip needed 20 s and the next order waited in the queue. A long source is cut (stream copy,
    seconds) into parts that are scanned in order until --enough moving clean seconds are found; each part is its
    own source file with its own table (segplan multi-table: A:W1,B:W3)."""
    import copy
    stem = os.path.splitext(a.src)[0]
    if a.vtt:
        print(f"note: --vtt covers the whole {dur:.0f} s source; each part runs its own speech pass instead")
    parts, moving = [], 0.0
    for i, (t0, n) in enumerate(part_plan(dur, a.chunk), 1):
        src = f"{stem}_part{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t0}", "-i", a.src, "-t", f"{n}", "-c", "copy",
                        "-avoid_negative_ts", "make_zero", src], check=True)
        b = copy.copy(a)
        b.src, b.out, b.sheet, b.vtt, b.rebase = src, None, None, None, 0.0
        print(f"=== part {i}: {t0:.0f}-{t0 + n:.0f} s of {dur:.0f} -> {src}")
        res = scan(b)
        parts.append({"part": i, "src": os.path.abspath(src), "from": t0, "len": n,
                      "windows_json": os.path.abspath(os.path.splitext(src)[0] + "_windows.json"),
                      "moving_s": res["moving_s"]})
        moving += res["moving_s"]
        if moving >= a.enough:
            break
    summary = {"src": os.path.abspath(a.src), "dur": round(dur, 2), "chunk": a.chunk, "enough": a.enough,
               "parts": parts, "moving_s": round(moving, 2), "complete": parts[-1]["from"] + parts[-1]["len"] >= dur - 1}
    with open(stem + "_parts.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    left = "" if summary["complete"] else f" (stopped at {parts[-1]['from'] + parts[-1]['len']:.0f} s of {dur:.0f}: enough)"
    print(f"PARTS: {len(parts)} scanned{left} -> {stem}_parts.json. Each part is a source of its own: segplan tables "
          "A/B… = the part files, trailer/master = that part (never the full file); read only the sheet of a part you "
          "build from (one vision call each)")
    print(f"{verdict_of(moving)}: {moving:.1f} s moving clean in {len(parts)} part(s){advice(moving)}")   # as for one source


def verdict_of(moving):
    """The last line's word: USABLE (>= 15 s), SHORT (> 5 s, build without asking), STOP (<= 5 s)."""
    return "USABLE" if moving >= USABLE_S else "SHORT" if moving > SHORT_S else "STOP"


def advice(moving):
    v = verdict_of(moving)
    if v == "SHORT":
        return (f" < {USABLE_S:.0f} s -> sum the unique seconds over the official sources (next one if any is left); a sum over "
                f"{SHORT_S:.0f} s = build the short clip at that length now, do not ask Fix (Fix 2026-12-18)")
    if v == "STOP":
        return (f" <= {SHORT_S:.0f} s -> try the next official source; the sum still <= {SHORT_S:.0f} s = "
                "`clipjob.py to-presenter <job> --why ...`, do not ask Fix (Fix 2026-12-18)")
    return ""


def scan(a):
    """One source in one pass -> the result dict (also written to <stem>_windows.json and printed)."""
    stem = os.path.splitext(a.src)[0]
    out = a.out or stem + "_windows.json"
    sheet_out = a.sheet or stem + "_windows.jpg"
    scratch = os.path.dirname(os.path.abspath(out))
    dur = probe_dur(a.src)

    asr_n, vtt_out = None, None
    vad = [] if a.song else vad_spans(a.src)
    if a.song:
        speech_raw = []
    elif a.vtt:
        speech_raw = vad + vtt_spans(a.vtt)
    elif a.no_asr:
        speech_raw = vad
    else:
        asr = asr_segments(a.src)
        speech_raw = asr_extend(vad, asr)
        asr_n = len(asr)
    speech = pad(speech_raw, PAD, 0.0, dur) if speech_raw else []
    # always: build_v5's vtt_gaps unions CUES, so a raw rolling .en.vtt there ("&gt;&gt; [music]" 13.1-21.3 on dqm)
    # = speech where this table says clean. The build reads this file, never the raw captions.
    vtt_out = write_vtt(speech, stem + "_speech.vtt", a.rebase)
    times, luma, diff = frame_stats(a.src)
    dark, cuts, med = frame_flags(times, luma, diff)
    wash = wash_spans(*wash_stats(a.src))
    cand = [s for s in subtract([(0.0, dur)], speech + dark + wash) if s[1] - s[0] >= a.min]

    from rapidocr_onnxruntime import RapidOCR
    ocr = Readers(lambda: RapidOCR(text_score=0.0, intra_op_num_threads=OCR_THREADS))          # unread boxes too: `raw`; the map keeps READ_MIN
    raw, seed = {}, {}
    ocr_map = ocr_frames(a.src, ocr_grid(cand, a.ocr_step), ocr, scratch, dur, raw)
    ocr_frames(a.src, seed_times(speech), ocr, scratch, dur, seed)
    bands = sub_bands({**seed, **raw})
    unread_subs(ocr_map, raw, bands)
    skip = set(overlays(ocr_map)) - {norm(UNREAD_SUB)}
    for _ in range(2 if bands else 1):       # a sub edge found by a probe is probed again
        more = refine_times(ocr_map, skip, 0.0, dur, a.hud_ok)
        ocr_map.update(ocr_frames(a.src, more, ocr, scratch, dur, raw))
        unread_subs(ocr_map, raw, bands)
    leads = date_leads(ocr_map, skip)
    text = merge(dirty_spans(ocr_map, skip, a.hud_ok) + leads)
    hits = date_hits(ocr_map, skip)
    reveal = [{"span": [round(max(0.0, x), 2), y], "before": next((txt for t, txt in hits if x < t <= y + 1e-6), "")}
              for x, y in leads]

    clean = [s for s in subtract(cand, text) if s[1] - s[0] >= a.min]
    look = look_text(a.src, [{"start": x, "end": y} for x, y in clean], os.path.splitext(os.path.abspath(out))[0], skip, dur)
    if look.get("spans"):
        text = merge(text + look["spans"])
        clean = [s for s in subtract(cand, text) if s[1] - s[0] >= a.min]
    wins = [describe(x, y, times, luma, diff, cuts, ocr_map, skip, a.hud_ok) for x, y in clean]
    st, sr = seam_stats(a.src)
    for i, w in enumerate(wins, 1):
        w["n"] = i
        sh = split_share(w["start"], w["end"], st, sr)
        if sh >= SPLIT_SHARE:
            w["split"] = sh
        if a.rebase:
            w["master"] = [round(w["start"] - a.rebase, 2), round(w["end"] - a.rebase, 2)]
    usable = round(sum(w["dur"] for w in wins), 2)
    moving = round(sum(w["dur"] for w in wins if not w["static"]), 2)

    picked, budget = [], a.max_tiles
    for w in sorted(wins, key=lambda w: -w["score"]):
        if len(w["tiles"]) <= budget:
            picked.append(w)
            budget -= len(w["tiles"])
    picked.sort(key=lambda w: w["start"])
    sheet_path = sheet(a.src, picked, sheet_out, scratch, dur=dur)

    res = {"src": os.path.abspath(a.src), "dur": round(dur, 2), "vtt": a.vtt, "rebase": a.rebase, "hud_ok": a.hud_ok,
           "speech": speech, "speech_vtt": vtt_out, "asr_segments": asr_n, "dark": dark, "wash": wash, "text": text,
           "date_reveal": reveal, "overlays": sorted(skip), "sub_bands": bands, "look": look, "cuts": cuts,
           "motion_median": round(med, 2), "ocr_frames": len(ocr_map), "windows": wins,
           "usable_s": usable, "moving_s": moving, "sheet": sheet_path,
           "sheet_windows": [w["n"] for w in picked]}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)

    print(f"src={a.src} dur={dur:.1f}s speech={len(speech)} spans dark={len(dark)} wash={len(wash)} text={len(text)} "
          f"ocr_frames={len(ocr_map)} overlays={sorted(skip) or '-'}")
    if bands:
        print(f"SUBTITLED source (lines at y {', '.join(f'{cy:.0%}' for cy, _ in bands)} of the frame): every box in that band counts as "
              "text, also a line the OCR cannot read. An unsubbed cut of the trailer has more clean seconds")
    burned = [h for h in look.get("hits", []) if h["kind"] in ("sub", "title")]
    if burned:
        print(f"TEXT the OCR missed (Opus read {look['tiles']} frames, cut out of the windows): "
              + "; ".join(f"{h['t']:.1f} {h['kind']} {h['text'][:24]!r}" for h in burned[:8]) + (" …" if len(burned) > 8 else ""))
    if marks := [h for h in look.get("hits", []) if h["kind"] == "logo"]:
        print("logo seen, not cut: " + "; ".join(f"{h['t']:.1f} {h['text'][:24]!r}" for h in marks[:6]) + " — look at those tiles")
    if look.get("error"):
        print(f"note: burned text was read by the OCR alone ({look['error']}): look at the sheet for subtitles in a script it cannot read")
    for r in reveal:
        print(f"date reveal {r['span'][0]:.2f}-{r['span'][1]:.2f} = text (before {r['before']!r}): footage there is not clean")
    print(" W    start    end   dur  luma  motion  cuts  flags" + ("   master" if a.rebase else ""))
    for w in wins:
        flags = (("STATIC " if w["static"] else "") + (f"suspect={w['suspect']} " if w["suspect"] else "")
                 + (f"WEAK={[x[:16] for x in w['weak'][:3]]} " if w.get("weak") else "")
                 + (f"hud={w['hud'][:4]} " if w.get("hud") else "") + ("SPLIT" if w.get("split") else ""))
        cut = ",".join(f"{c:.1f}" for c in w["cuts"]) or "-"
        m = f"   {w['master'][0]:.2f}-{w['master'][1]:.2f}" if a.rebase else ""
        print(f"W{w['n']:<3} {w['start']:7.2f} {w['end']:7.2f} {w['dur']:5.2f} {w['luma_min']:5.0f} {w['motion']:7.1f}"
              f"  {cut:<10} {flags}{m}")
    split = [w["n"] for w in wins if w.get("split")]
    if split:
        print(f"SPLIT-SCREEN in W{', W'.join(map(str, split))}: the centre crop frames neither player — confirm with "
              "the x952/x968 pixel check, then pick them with +win_x=±420 / +hero_x=±480 (look-v5.md) or +wide")
    weak = [w["n"] for w in wins if w.get("weak")]
    if weak:
        print(f"WEAK reads in W{', W'.join(map(str, weak))}: under {MIN_SCORE} = not counted as text, but Thai lines "
              f"read like this (no Thai OCR model) — run ocr_scan.py SRC <start> <end> out.json 0.5 on those windows; "
              f"its TEXT verdict is final, never prove a hit with your own pixel scripts")
    if vtt_out:
        how = "song: none" if a.song else ("VAD + caption words" if a.vtt else
                                           "VAD + whisper" if asr_n is not None else "VAD only")
        print(f"speech VTT ({how}) -> {vtt_out} = build_v5 \"vtt\" (not the raw captions)")
    print(f"-> {out}" + (f" + sheet {sheet_path} (W{', W'.join(str(n) for n in res['sheet_windows'])})" if sheet_path else ""))
    if a.vtt and not a.song and vtt_is_song(a.vtt):
        print(f"SONG? {a.vtt} has [Music]/♪ cues and no >> speaker mark = lyrics, not narration (footage-sourcing §0). "
              f"If no one speaks over the music, re-run with --song (speech-free = the whole song)")
    print(f"{verdict_of(moving)}: {usable:.1f} s clean{' (HUD accepted)' if a.hud_ok else ''} in {len(wins)} windows, "
          f"{moving:.1f} s moving{advice(moving)}")
    return res


if __name__ == "__main__":
    main()
