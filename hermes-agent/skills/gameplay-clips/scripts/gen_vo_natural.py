#!/usr/bin/env python3
"""Natural-sounding Thai VO + subs.ass, per-phrase prosody (edge-tts OR Gemini TTS).

Why: gen_vo_custom.py uses ONE rate/pitch and ONE gap for every phrase -> flat,
metronomic, "AI" delivery. Here every phrase carries its own mood/rate/pitch
and its own gap_after, and the Gemini engine takes a natural-language
direction ("excited teen girl reviewing a game") per phrase.

Usage:
  uv run --with edge-tts python gen_vo_natural.py plan.json [--probe] [--out-mp3 vo.mp3] [--out-ass subs.ass]
  (Gemini needs GEMINI_API_KEY in env or /opt/data/.env; stdlib urllib only)

plan.json:
{
  "engine": "gemini" | "edge",
  "voice":  "Laomedeia"            # gemini prebuilt voice | edge voice (th-TH-PremwadeeNeural)
  "model":  "gemini-2.5-flash-preview-tts", # gemini only (see synth_gemini for why not 3.8)
  "style":  "cheerful, casual Thai teen girl telling a friend about a game",  # gemini, ENGLISH, all phrases
  "lead": 0.10,                    # silence before first phrase
  "phrases": [
    {"say": "spoken text (numbers as words)", "sub": "on-screen text, \\n = 2nd line",
     "mood": "excited",               # gemini: appended to style (English)
     "rate": "+4%", "pitch": "+14Hz",  # edge only (defaults -3% / +11Hz)
     "gap_after": 0.30}               # silence after this phrase (default 0.35)
  ]
}
Outputs vo.mp3 (48k stereo), subs.ass (Itim style identical to v4), and prints the
timeline + gates: gaps>0.25 count (need one per 5 s of VO, vo_gates.gap_need), last end, per-phrase
chars/sec (a phrase far faster than its neighbours = engine skipped words).
Every phrase is RMS-levelled to the same loudness so per-call takes match.
"""
import time, argparse, asyncio, base64, io, json, math, os, struct, subprocess, sys, urllib.request, wave

ap = argparse.ArgumentParser()
ap.add_argument("plan")
ap.add_argument("--probe", action="store_true", help="synthesize + print timeline, write no outputs")
ap.add_argument("--out-mp3", default="vo.mp3")
ap.add_argument("--out-ass", default="subs.ass")
ap.add_argument("--keep-takes", action="store_true", help="keep .take_N.wav per phrase")
ap.add_argument("--from-take", help="gemini: reuse a saved whole-script take (wav/mp3) instead of calling the API")
ap.add_argument("--take-out", default="gemini_take.wav", help="gemini: where the raw whole-script take is saved")
args = ap.parse_args()
P = json.load(open(args.plan, encoding="utf-8"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vo_gates  # noqa: E402
if _keys := vo_gates.plan_problems(P):
    sys.exit("GATE FAIL: " + "; ".join(_keys) + ". Phrase keys: say, sub (what the viewer reads: USB-C, 2-in-1, N52), mood, "
             "rate, pitch, gap_after")
# surface-pro-12-gp 12-22: say «ความจุสองร้อยหกสิบหก» (266) under the sub «ความจุ 256». Checked before any TTS call.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shopee-clip", "scripts"))
import thainum  # noqa: E402
_bad = [(i, m) for i, ph in enumerate(P.get("phrases") or [])
        if (m := thainum.say_sub_mismatch(ph.get("say", ""), ph.get("sub", "")))]
if _bad and not os.environ.get("NUMBER_OK"):
    sys.exit("GATE FAIL: a phrase says other numbers than its sub shows: "
             + "; ".join(f"[{i}] say {sorted(a)} / sub {sorted(b)}" for i, (a, b) in _bad)
             + " — fix the wrong side to the listing's number (Thai words in `say`: 256 = สองร้อยห้าสิบหก); "
               "NUMBER_OK=1 only when both are right on purpose")
ENGINE = P.get("engine", "edge")
SR = 48000
TH = 600
TAIL = int(0.06 * SR)
TARGET_RMS = 3200.0  # int16 RMS of voiced part, all phrases levelled to this

STYLE_HDR = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Itim,48,&H0066D1FF,&H0066D1FF,&H00203050,&H60203050,1,0,0,0,100,100,0,0,1,5,2.5,2,50,50,290,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def gemini_key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k and os.path.exists("/opt/data/.env"):
        for line in open("/opt/data/.env"):
            if line.startswith("GEMINI_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        sys.exit("GEMINI_API_KEY missing")
    return k


class QuotaExhausted(Exception):
    pass


GEMINI_CHAIN = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview",
                "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"]
if os.environ.get("VO_GEMINI_CHAIN"):  # override, e.g. to test the fallback with exhausted models
    GEMINI_CHAIN = os.environ["VO_GEMINI_CHAIN"].split(",")


def synth_gemini(ph, model=None):
    """-> raw input bytes for ffmpeg + input format args."""
    model = model or P.get("model", "gemini-3.8-flash-tts")
    # Prompt form is model-specific (measured 2026-11-05, ASR-checked):
    #  * gemini-2.5-flash-preview-tts: "Read aloud in a <how> tone:\n<text>" -> obeys
    #    the direction, speaks only <text>. DEFAULT.
    #  * gemini-3.8-flash-tts: any prose direction (Thai OR English, "Say ...:" or
    #    "Read aloud ...:") is READ ALOUD (16-19 s takes for a 2 s line); "[excited] <text>"
    #    tags work but it improvises extra words ("โอ้โห ...") -> subs no longer match.
    how = ", ".join(x for x in (P.get("style", ""), ph.get("mood", "")) if x)
    if ph.get("_text"):
        text = ph["_text"]
    elif not how:
        text = ph["say"]
    elif "2.5" in model:
        text = f"Read aloud in a {how} tone:\n{ph['say']}"
    else:
        text = f"[{ph.get('mood') or P.get('style')}] {ph['say']}"
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig":
                                                                  {"voiceName": P.get("voice", "Laomedeia")}}}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    last = None
    payload = body  # keep the JSON payload: the except-branch below rebinds `body` to bytes,
    # and json.dumps(bytes) on the next retry raised "Object of type bytes is not JSON serializable"
    for _ in range(7):
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json",
                                                  "x-goog-api-key": gemini_key()})
            r = json.load(urllib.request.urlopen(req, timeout=120))
            c0 = r["candidates"][0]
            if "content" not in c0:  # intermittent: candidate with finishReason only, no audio
                raise RuntimeError(f"no audio (finishReason={c0.get('finishReason')})")
            part = c0["content"]["parts"][0]["inlineData"]
            raw = base64.b64decode(part["data"])
            return raw, vo_gates.gemini_input(raw, part.get("mimeType", ""))
        except Exception as e:  # 429/500/empty candidate -> retry
            body = getattr(e, "read", lambda: b"")() or str(e).encode()
            last = body[:300]
            if b"PerDay" in body or b"per day" in body.lower():
                raise QuotaExhausted(model)  # daily free quota: retrying is pointless, next model
            time.sleep(35 if "429" in str(e) else 5)  # per-minute limit / transient
    sys.exit(f"gemini TTS failed for {ph['say'][:30]!r}: {last}")


def gemini_whole():
    """ONE request for the whole script (free tier = 10 requests/DAY/model -> per-phrase calls burn
    the quota in 1-2 clips). Returns 48k stereo s16 frames of the raw take."""
    if args.from_take:
        return vo_gates.unwrap_take(to_frames(open(args.from_take, "rb").read(), []))
    lines = "\n".join(ph["say"] for ph in P["phrases"])
    style = P.get("style", "")
    chain = GEMINI_CHAIN if os.environ.get("VO_GEMINI_CHAIN") or not P.get("model") \
        else [P["model"]] + [m for m in GEMINI_CHAIN if m != P["model"]]
    raw = None
    for model in chain:
        text = (f"Read aloud in a {style} tone:\n{lines}" if "2.5" in model
                else (f"[{style}] {lines}" if style else lines))
        try:
            raw, fmt = synth_gemini({"say": lines, "_text": text}, model)
            print("gemini model:", model)
            break
        except QuotaExhausted:
            print(f"quota exhausted today: {model} -> next")
    if raw is None:
        return None  # every model out of daily quota -> caller falls back to edge (plan A)
    fr = to_frames(raw, fmt)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
                    args.take_out], input=fr, check=True)
    print("raw take saved:", args.take_out, f"{len(fr)/4/SR:.2f}s (reuse with --from-take)")
    return fr


class ReadAloud(Exception):
    """The take says something before the script's first words."""


def align_bounds(fr):
    """Phrase boundaries in the whole take: ASR word timestamps (faster-whisper small) mapped by
    cumulative script-character proportion give an estimate per boundary; the cut is then the middle
    of a REAL pause chosen by vo_split.pick (longest pauses near the estimates, in order). The old
    'quietest 20 ms within +-0.35 s' snap cut inside words (dragonddogma2 2026-11-17: ดรา|ก้อน)."""
    import numpy as np
    from faster_whisper import WhisperModel
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import vo_split
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shopee-clip", "scripts"))
    import heavylock
    heavylock.acquire("gen_vo_natural")
    st = np.frombuffer(fr, np.int16).reshape(-1, 2).mean(1)
    mono16 = st[::3].astype(np.float32) / 32768.0           # 48k -> 16k
    model = WhisperModel("small", device="cpu", compute_type="int8")
    says, total, runs = [ph["say"] for ph in P["phrases"]], len(st) / SR, vo_split.pauses(st, SR)

    def hear(**how):
        segs, _ = model.transcribe(mono16, language="th", word_timestamps=True, **how)
        return [(w.word, w.start, w.end) for sg in segs for w in sg.words]

    def judge(words):
        """-> (cuts, what is wrong with them or "")."""
        if extra := vo_split.read_aloud(words, says):
            raise ReadAloud(extra)
        gone = vo_split.lost(words, total, runs) if words else total
        if gone > vo_split.LOST_S:
            return None, f"the ASR lost {gone:.1f} s of the take"
        cuts = cut_take(words, says, runs, st)
        fast = vo_split.spread(cuts, total, says)
        return cuts, f"one line is read {fast:.1f}x faster than another (healthy takes: under 2)" if fast > vo_split.SPREAD_MAX else ""
    cuts, why = judge(hear())
    if why:                   # stokke-bedbox: the second reading, without the text before it, found every line
        print(f"ASR read again: {why}")
        cuts, why = judge(hear(temperature=0, condition_on_previous_text=False))
    if why:
        sys.exit(f"GATE FAIL: {why}, twice: the subs would come seconds off the voice (stokke-bedbox 2026-12-31). Nothing written; the raw take is kept "
                 "(--take-out / --from-take file). Run asr_th.py on that take: a line left out or read twice shows up this way too. "
                 "Then ask for a new take (one request, without --from-take)")
    return cuts


def cut_take(words, says, runs, st):
    """Where the whole take is cut into the plan's lines, from the ASR words of one reading."""
    import numpy as np
    import vo_split
    rep = vo_split.repeats(words, says)
    if rep and not os.environ.get("VO_REPEAT_OK"):     # oppo-watch-5 2026-12-06: the hook spoken twice shipped
        for r in rep:
            print(f"GATE FAIL: the take says '{r['text']}' {len(r['at'])}x (at {r['at']} s), the script fewer times")
        sys.exit("GATE FAIL: a phrase is spoken twice in this take — every boundary after it slides. The raw take is "
                 "kept (--take-out / --from-take file): cut the extra utterance into take_clean.wav, rerun with "
                 "--from-take take_clean.wav (natural-vo.md → duplicate utterance), or request a new take. "
                 "VO_REPEAT_OK=1 only after LISTENING and hearing it once (an ASR echo).")
    est = vo_split.estimate_bounds(words, says)
    chosen = vo_split.pick(runs, est, vo_split.text_fit(runs, words, says))
    if chosen is None:  # fewer real pauses than boundaries: old snap, loudly
        print(f"GATE WARN: only {len(runs)} pauses for {len(est)} boundaries -> quietest-point snap; "
              "a cut may sit inside a word: listen to every boundary / ASR it")
        env = np.convolve(np.abs(st), np.ones(960) / 960, "same")  # 20 ms envelope
        bounds = []
        for t in est:
            i0, i1 = int(max(0, t - 0.35) * SR), int(min(len(st) / SR, t + 0.35) * SR)
            bounds.append((i0 + int(np.argmin(env[i0:i1]))) / SR)
        return bounds
    print("align estimates:", [round(t, 2) for t in est],
          "| pauses used:", [f"{c:.2f}({ln:.2f}s)" for c, ln in chosen])
    for i, (c, ln) in enumerate(chosen):
        if ln < vo_split.REAL_PAUSE:
            print(f"GATE WARN: boundary {i}->{i + 1} at {c:.2f}s sits in a {ln:.2f}s dip = likely INSIDE a word "
                  "(Gemini ran the lines together); listen there before shipping")
    return [c for c, _ in chosen]


def whole_take():
    """-> (frames, phrase boundaries), frames None = every Gemini model out of quota. A take that speaks its style tag is asked for once more without the tag."""
    for last in (False, True):
        fr = gemini_whole()
        if fr is None:
            return None, []
        try:
            return fr, align_bounds(fr)
        except ReadAloud as e:
            if last or args.from_take or not P.get("style"):
                sys.exit(f"GATE FAIL: the take says «{e}» before the script's first words (bimosonic-10 2027-01-01: the style tag was read aloud and shipped). Nothing written. "
                         "Ask for a new take: one request, without --from-take, `style` left out of the plan")
            print(f"TAKE AGAIN: it says «{e}» before the script: the style was read aloud. New request without the style")
            P["style"] = ""


def synth_edge(ph):
    import edge_tts
    last = None
    for _ in range(5):
        try:
            async def run():
                c = edge_tts.Communicate(ph["say"], P.get("voice", "th-TH-PremwadeeNeural"),
                                         rate=ph.get("rate", "-3%"), pitch=ph.get("pitch", "+11Hz"))
                b = io.BytesIO()
                async for ch in c.stream():
                    if ch["type"] == "audio":
                        b.write(ch["data"])
                return b.getvalue()
            d = asyncio.run(run())
            if d:
                return d, []
        except Exception as e:
            last = str(e)
    sys.exit(f"edge TTS failed for {ph['say'][:30]!r}: {last}")


def to_frames(raw, fmt):
    out = subprocess.run(["ffmpeg", "-v", "error", *(fmt or []), "-i", "pipe:0", "-ar", str(SR), "-ac", "2",
                          "-f", "s16le", "pipe:1"], input=raw, capture_output=True, check=True).stdout
    return out


def trim_level(fr):
    n = len(fr) // 4
    s = struct.unpack("<%dh" % (2 * n), fr[:4 * n])
    s0 = s1 = None
    for i in range(n):
        if abs(s[2 * i]) > TH or abs(s[2 * i + 1]) > TH:
            if s0 is None:
                s0 = i
            s1 = i
    if s0 is None:
        return fr
    s1 = min(n, s1 + TAIL)
    seg = s[2 * s0:2 * s1]
    voiced = [x for x in seg if abs(x) > TH] or seg
    rms = math.sqrt(sum(x * x for x in voiced) / len(voiced))
    g = TARGET_RMS / rms if rms else 1.0
    peak = max(abs(x) for x in seg) * g
    if peak > 30000:
        g *= 30000 / peak
    return struct.pack("<%dh" % len(seg), *[int(max(-32768, min(32767, x * g))) for x in seg])


def squeeze_pauses(fr, max_pause):
    """Shorten silences INSIDE a phrase longer than max_pause s down to max_pause (Gemini takes
    breathe a lot; this fits a deadline without speeding the voice up = no 'rushed' sound)."""
    n = len(fr) // 4
    s = struct.unpack("<%dh" % (2 * n), fr[:4 * n])
    win = int(0.01 * SR)
    quiet = [max(abs(x) for x in s[2 * i * win:2 * (i + 1) * win] or [0]) < TH for i in range(n // win)]
    keep = int(max_pause / 0.01)
    out, run = [], 0
    for i, q in enumerate(quiet):
        run = run + 1 if q else 0
        if run <= keep:
            out.append(fr[4 * i * win:4 * (i + 1) * win])
    out.append(fr[4 * (n // win) * win:])
    return b"".join(out)


def main():
    pos = int(P.get("lead", 0.10) * SR)
    parts = [b"\x00" * 4 * pos]
    tl = []
    global ENGINE
    whole = None
    if ENGINE == "gemini" and P.get("mode", "whole") == "whole":
        whole, bounds = whole_take()
        if whole is None:
            print("FALLBACK: all Gemini models out of quota -> edge-tts plan A (per-phrase rate/pitch + warm EQ)")
            ENGINE = "edge"
            P["voice"] = P.get("edge_voice", "th-TH-PremwadeeNeural")
    if whole is not None:
        cuts = [0] + [int(b * SR) for b in bounds] + [len(whole) // 4]
        pieces = [whole[4 * a:4 * b] for a, b in zip(cuts, cuts[1:])]
        print("align bounds:", [round(c / SR, 2) for c in cuts[1:-1]])
    # tempo / pause squeeze are Gemini fitting knobs; edge (incl. fallback) is already brisk
    tempo = float(P.get("tempo", 1.0)) if ENGINE == "gemini" else 1.0
    for i, ph in enumerate(P["phrases"]):
        if whole is not None:
            fr = pieces[i]
        else:
            if ENGINE == "gemini" and i:
                time.sleep(P.get("sleep", 7))
            raw, fmt = (synth_gemini if ENGINE == "gemini" else synth_edge)(ph)
            fr = to_frames(raw, fmt)
        if tempo != 1.0:  # atempo keeps pitch; use to fit a deadline instead of cutting pauses to 0
            fr = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
                                 "-af", f"atempo={tempo}", "-f", "s16le", "pipe:1"], input=fr,
                                capture_output=True, check=True).stdout
        seg = trim_level(fr)
        if P.get("max_inner_pause") and ENGINE == "gemini":
            seg = squeeze_pauses(seg, float(P["max_inner_pause"]))
        if args.keep_takes:
            w = wave.open(f".take_{i}.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(seg); w.close()
        st = pos / SR
        parts.append(seg)
        pos += len(seg) // 4
        tl.append({"i": i, "start": st, "end": pos / SR, "say": ph["say"], "sub": ph.get("sub", ph["say"])})
        if i < len(P["phrases"]) - 1:
            g = int(ph.get("gap_after", 0.35) * SR)
            parts.append(b"\x00" * 4 * g)
            pos += g
    gaps = [round(tl[i]["start"] - tl[i - 1]["end"], 2) for i in range(1, len(tl))]
    print(f"engine={ENGINE} voice={P.get('voice')} phrases={len(tl)} vo_end={tl[-1]['end']:.2f}s")
    for e in tl:
        d = e["end"] - e["start"]
        cps = len(e["say"].replace(" ", "")) / d if d else 0
        print(f"  [{e['i']}] {e['start']:.2f}-{e['end']:.2f} ({d:.2f}s, {cps:.1f} ch/s)  {e['say'][:44]}")
    big = [g for g in gaps if g > 0.25]
    need = vo_gates.gap_need(tl[-1]["end"])
    print(f"gaps={gaps}  gaps>0.25={len(big)} (need {need} for {tl[-1]['end']:.1f}s)")
    if len(big) < need:
        print(f"GATE WARN: {len(big)} gaps > 0.25s, need {need} for {tl[-1]['end']:.1f}s of VO (one per 5 s)")
    cps_all = [len(e["say"].replace(" ", "")) / (e["end"] - e["start"]) for e in tl]
    med = sorted(cps_all)[len(cps_all) // 2]
    for e, c in zip(tl, cps_all):
        if c > med * 1.45 or c < med * 0.55:
            print(f"GATE WARN: phrase {e['i']} {c:.1f} ch/s vs median {med:.1f} -> engine may have skipped/added words; listen/ASR it")
    if args.probe:
        print("(--probe: no files written)"); return
    pcm = b"".join(parts)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
                    "-codec:a", "libmp3lame", "-q:a", "2", args.out_mp3], input=pcm, check=True)

    def ts(t):
        t = max(t, 0.0)
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    ev = [f"Dialogue: 0,{ts(e['start'])},{ts(e['end'] + 0.12)},Sub,,0,0,0,,{e['sub'].replace(chr(10), chr(92) + 'N')}"
          for e in tl]
    open(args.out_ass, "w", encoding="utf-8").write(STYLE_HDR + "\n".join(ev) + "\n")
    json.dump(tl, open(os.path.splitext(args.out_ass)[0] + ".timeline.json", "w"), ensure_ascii=False, indent=1)
    open(os.path.splitext(args.out_mp3)[0] + ".engine", "w").write(ENGINE + "\n")
    print(args.out_mp3, "+", args.out_ass, "| events:", len(ev), "| engine used:", ENGINE,
          "(edge -> apply warm EQ chain)" if ENGINE == "edge" else "")


main()
