#!/usr/bin/env python3
"""Mode 📦 build: approved Flow product b-roll shots + gameplay-style TTS voiceover -> one 9:16 clip.

The voice recipe is the gameplay one Fix already approved (gen_vo_natural.py: Gemini Leda by default,
edge Premwadee + warm EQ when Gemini is out of quota). Flow's own shot audio becomes the bed,
ducked under the VO with the gameplay sidechain. Subs come from the VO timeline (known text), so no ASR
timing is involved. Graphics are NOT added here: run graphics_layer.py on the output with
--report <workdir>/report.json (same as the presenter chain).

Usage:
  uv run --with edge-tts --with faster-whisper --with numpy --with pillow \
      python product_build.py plan.json [--workdir DIR] [--out out.mp4]

plan.json:
{
  "shots": ["shot1.mp4", "shot2.mp4", "shot3.mp4"],     # `clipjob.py assemble-check JOB` order
  "vo": "vo_plan.json",           # gen_vo_natural plan (engine gemini, voice Leda, edge rate/pitch per phrase)
  # or prebuilt: "vo_mp3": "vo.mp3", "vo_ass": "subs.ass"   (timeline = subs.timeline.json beside the ass)
  "from_take": "gemini_take.wav", # optional: rebuild the VO from a saved take (0 Gemini requests)
  "pills": [{"text": "Soft Tip", "start": 0.4, "end": 2.2}],   # FINAL-timeline seconds, EN <=2 words
  "xfade": 0.25 (left out on a rc-8 job = 0.04, its hard cut), "bed_gain": 0.75, "tail": 1.6,
  "ring": false,                  # a press with a visible result (light / screen / water) gets the ring by itself (ring.py): false = none,
                                  # {"shot": 1, "t": 4.5, "at": [460, 880]} = this moment of that shot, from this point of the 720x1280 frame
  "insert3d": {...},              # written by insert3d.py make (plan_3d.json): the 3D insert among the shots
  "bed_speech_ok": false          # true = keep Flow audio that has speech (default: speech found or not checkable -> bed muted)
}
Outputs in workdir: vo.mp3, subs.ass, out.mp4 (mastered, faststart), report.json
  report.json: {flags, out, v_dur, a_dur, vo_end, engine, pills[(t0,t1,text)], subs[(t0,t1,text)]}
  flags = anything Fix must hear about; clipjob.py deliver refuses while flags is non-empty.
"""
import argparse
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

import boardread

HERE = os.path.dirname(os.path.abspath(__file__))
GP = os.environ.get("GAMEPLAY_SKILL", os.path.normpath(os.path.join(HERE, "..", "..", "gameplay-clips")))
FONTS = os.path.join(GP, "fonts")
MASTER = os.path.join(GP, "scripts", "master.sh")
GEN_VO = os.path.join(GP, "scripts", "gen_vo_natural.py")
PILL_COLORS = ["0xFF8FB1", "0xFFD166", "0x8AC926", "0x7A5CFF"]
PILL_Y = 210
SUB_MARGINV = 465        # full-frame 9:16 layout: subs band y~700-835 (post_presenter default)
WARM_EQ = ("highpass=f=120,equalizer=f=220:g=-7:w=1.2,equalizer=f=2400:g=5:w=1.2,"
           "equalizer=f=4500:g=-4:w=1.3,equalizer=f=7500:g=2.5:w=1.0,"
           "acompressor=threshold=0.2:ratio=2:attack=12:release=200:makeup=1")
LINK_SAID = re.compile(r"ลิ[้]?ง[กค]์|ลิ้ง|ใต้คลิป|คำอธิบาย|พิกัด|ตะกร้า|ไปดูรายละเอียด|กดดู")


def link_said(text):
    """Thai link-line words in a VO script / subs (the Latin key names of a plan never match)."""
    return sorted(set(LINK_SAID.findall(text or "")))


LINK_PILL = re.compile(r"\blink|below|\bcart\b|basket|\bbio\b", re.I)
MONEY = re.compile(r"฿|\$|%|\d+\s*(บาท|baht)|\b(price|sale|off|discount|promo|cheap)\b", re.I)


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"command failed ({r.returncode}): {' '.join(cmd[:3])} …\n{r.stderr[-1500:]}")
    return r


# A cut of 0.04 s is one frame. After fps=30 the last frame of a shot can stand before the cut's offset (97 or 101 frames of 24 fps): xfade then never starts and
# a shot is gone (tixx-stand-fan-16 2026-12-26: 6.7 s of 16, no flag). A few copies of the last frame cost nothing, xfade drops what follows the cut.
SEAM_PAD = "tpad=stop_mode=clone:stop_duration=0.2,"


def ffdur(path, stream="v:0"):
    out = sh(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", "stream=duration",
              "-of", "csv=p=0", path]).stdout.strip()
    if not out or out == "N/A":
        out = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip()
    return float(out)


def has_audio(path):
    return bool(sh(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                    "-of", "csv=p=0", path]).stdout.strip())


def mean_db(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else None


# ---------------------------------------------------------------- pure helpers (tested)
def segs_problem(shots, xfade, segs):
    """cut_segs.py sliced the bed for ITS xfade: a build plan that crossfades differently opens a hole (or a
    double) in the music at every seam. segs = the workdir's segs.json (None = shots not cut by cut_segs)."""
    if not segs or not segs.get("shots"):
        return ""
    cut = set(segs["shots"])
    mine = {os.path.basename(x) for x in shots}
    if cut & mine and abs(float(segs.get("xfade", 0.25)) - float(xfade)) > 1e-6:
        return (f"plan xfade {xfade} but segs.json cut the bed for xfade {segs.get('xfade')} — use the same value "
                "(or re-run cut_segs.py with the new one)")
    return ""


SHOWS = ("product", "context")
FILM_SHARE = 0.6      # product on screen in >= this share of a 🎬 product film's footage
SPEC = re.compile(r"\d|ATM|IP\d|mAh|กันน้ำ|แบต|ชั่วโมง|ชม\.|กรัม|มม\.|มิล|เซน|ลิตร|วัตต์|องศา|เปอร์เซ็นต์")
# amazfit-helio-ring 2026-12-07 (🎬 product film): the ring showed in ~40 % of the runtime - 5.3-12 s was a swimmer,
# an empty sports field, a phone and a man in bed with no ring, `กันน้ำ 10 ATM` played over the bed shot and the
# last 3.6 s was a blurry nightstand. Segments were chosen "clean + any source"; nothing asked whether the product
# is in them. The location sheet already answers it per window — segs.json now carries that answer per seg.


def film_marks(segs, shots):
    """🎬 product film (shots cut by cut_segs.py) -> (marks, refusal). Every seg says what it `shows`
    (`product` = the product is on screen, `context` = a lifestyle / people shot without it), read off the
    product-location sheet. marks None = not a cut_segs build (📦 Flow shots all show the product)."""
    if not segs or not segs.get("shots") or not set(segs["shots"]) & {os.path.basename(x) for x in shots}:
        return None, ""
    by_file = {sg.get("file"): sg for sg in segs.get("segs", [])}
    marks = [by_file.get(os.path.basename(x), {}).get("shows") for x in shots]
    bad = [os.path.basename(x) for x, m in zip(shots, marks) if m not in SHOWS]
    if bad:
        return None, (f"segs.json: {', '.join(bad)} need \"shows\": \"product\" (the product is on screen) or "
                      f"\"context\" (no product in the shot) - read it off the product-location sheet and add it to "
                      f"each seg (references/product-footage.md -> Product on screen)")
    return marks, ""


def film_problems(marks, shots, durs, xf, timeline):
    """Flags for a 🎬 product film: product under FILM_SHARE of the footage, a last shot without the product,
    a spec claim (number, unit, waterproof, battery) spoken over a context shot."""
    if not marks:
        return []
    starts, t = [], 0.0
    for d in durs:
        starts.append(t)
        t += d - xf
    footage = t + xf
    on = sum(d for d, m in zip(durs, marks) if m == "product") - xf * max(0, marks.count("product") - 1)
    flags = []
    if on < FILM_SHARE * footage:
        flags.append(f"product on screen {on:.1f}s of {footage:.1f}s ({on / footage:.0%}, need {FILM_SHARE:.0%}) - "
                     f"swap context segs for windows that show it, or shorten the clip")
    if marks[-1] != "product":
        flags.append(f"the last shot ({os.path.basename(shots[-1])}) does not show the product - end on it")
    for ph in timeline:
        text = f"{ph.get('say', '')} {ph.get('sub', '')}"
        mid = (float(ph["start"]) + float(ph["end"])) / 2
        k = max(i for i, s0 in enumerate(starts) if s0 <= mid + 1e-6)
        if marks[k] == "context" and SPEC.search(text):
            flags.append(f"claim '{ph.get('sub', ph.get('say', ''))[:24].strip()}' plays over "
                         f"{os.path.basename(shots[k])} (context, no product) - put the claim on a shot that shows it")
    return flags


def check_pills(pills, total):
    probs = []
    ps = sorted(pills, key=lambda p: p["start"])
    for p in ps:
        if len(p["text"].split()) > 2 or not p["text"].isascii():
            probs.append(f"pill '{p['text']}': EN only, <=2 words")
        if MONEY.search(p["text"]):
            probs.append(f"pill '{p['text']}': money-shaped")
        if LINK_PILL.search(p["text"]):
            probs.append(f"pill '{p['text']}': points at the link (Fix 2026-12-04: no link CTA in any clip)")
        if not 0 <= p["start"] < p["end"] <= total + 0.01:
            probs.append(f"pill '{p['text']}' {p['start']}-{p['end']} outside 0-{total:.2f}")
    for x, y in itertools.pairwise(ps):
        if y["start"] < x["end"]:
            probs.append(f"pills overlap: '{x['text']}' / '{y['text']}'")
    return probs


# oppo-watch-5 2026-12-06: "AMOLED" / "iOS Android" sat on the models' eyes in both versions - pills were drawn at
# PILL_Y whatever the footage held. Before the render each pill's time is mapped back to its source shot frame (the
# pill is not on it yet), faces are found there (facecheck.py --min, smaller than a presenter's), and a pill over a
# face moves below it, or stays at its planned height with a note when no band is left (Fix 2026-12-15). A pill with its own "y" is left alone.
FACECHECK = os.path.join(HERE, "facecheck.py")
FACE_MIN_PX = 70
PILL_UP, PILL_DOWN = 24, 52      # drawtext box around y: 40 px Fredoka + boxborderw 14
PILL_LOW_MAX = 628               # pill box bottom stays above the subtitle band (~690 with SUB_MARGINV 465)


def shot_spans(shots, durs, xf, total, skip=None):
    """[{k, start, end}] of the shots Flow made, in the finished clip (headshot.py: a headline stays in the shot its board line has)."""
    import headshot
    out, off, n = [], 0.0, 0
    for i, d in enumerate(durs):
        if i != skip:
            n += 1
            out.append({"k": headshot.number(shots[i], n), "start": round(off, 2), "end": round(min(total, off + d) if i < len(durs) - 1 else total, 2)})
        off += d - xf
    return [r for r in out if r["end"] > r["start"]]


def board_spans(shots, durs, xf, total, ins3):
    """shot_spans without the 3D insert and without the rest of a shot that closes the clip (insert3d.lay_shots): that is no shot of the board, no line
    waits for it and no headline goes there."""
    rest = (ins3 or {}).get("rest")
    keep = len(shots) if rest is None else rest
    return [{**r, "end": min(r["end"], round(sum(durs[:keep]) - xf * (keep - 1), 2))} if rest is not None else r
            for r in shot_spans(shots[:keep], durs[:keep], xf, total, (ins3 or {}).get("index"))]


def shot_at(durs, xf, t):
    """Final-timeline t -> (shot index, seconds into that shot); past the footage = the held last frame."""
    off = 0.0
    for k, d in enumerate(durs):
        nxt = off + d - xf
        if t < nxt or k == len(durs) - 1:
            return k, max(0.0, min(t - off, d - 0.05))
        off = nxt
    return len(durs) - 1, max(0.0, durs[-1] - 0.05)


def pill_rect(text, y):
    w = 24 * len(text) + 28
    x0 = (720 - w) / 2
    return (x0, y - PILL_UP, x0 + w, y + PILL_DOWN)


def _hits(r, f, pad=6):
    return r[0] < f[2] + pad and f[0] - pad < r[2] and r[1] < f[3] + pad and f[1] - pad < r[3]


def place_pill(text, faces, y=None):
    """faces = boxes seen during the pill -> (y, note or None); y None = no free band (drawn as planned, a note)."""
    y = PILL_Y if y is None else y
    moved = False
    for _ in range(len(faces) + 1):
        over = [f for f in faces if _hits(pill_rect(text, y), f)]
        if not over:
            break
        y, moved = max(f[3] for f in over) + PILL_UP + 8, True
    else:
        return None, f"pill '{text}' covers a face at every height"
    if y + PILL_DOWN > PILL_LOW_MAX:
        return None, (f"pill '{text}' sits on a face and no band is free above the subtitles (face down to "
                      f"y {max(f[3] for f in faces)}) - drop it, move it in time, or set its \"y\" by hand")
    return y, (f"pill '{text}' moved to y {y}, below a face" if moved else None)


def pill_faces(pills, shots, durs, xf, wd):
    """{pill index: [face boxes]} from 3 source frames per pill, or None when the face check could not run."""
    frames, owner = [], []
    for i, p in enumerate(pills):
        for j, t in enumerate((p["start"] + 0.15, (p["start"] + p["end"]) / 2, p["end"] - 0.15)):
            k, local = shot_at(durs, xf, t)
            f = os.path.join(wd, f"_pillface_{i}_{j}.jpg")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{local:.3f}", "-i", shots[k], "-frames:v", "1",
                            "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280", f],
                           capture_output=True)
            if os.path.exists(f):
                frames.append(f); owner.append(i)
    if not frames:
        return None
    r = subprocess.run(["uv", "run", "-q", "--with", "opencv-python-headless<5", "--with", "numpy", "python",
                        FACECHECK, "--min", str(FACE_MIN_PX), *frames], capture_output=True, text=True, timeout=300)
    for f in frames:
        os.remove(f)
    try:
        found = json.loads(r.stdout.strip().splitlines()[-1])["frames"]
    except (ValueError, IndexError, KeyError):
        return None
    out = {}
    for i, fs in zip(owner, found):
        out.setdefault(i, []).extend(fs or [])
    return out


TAIL_S = 1.6               # s of picture after the last word


def fit(footage_s, vo_end, tail):
    """-> (total, hold_s, flags). Footage shorter than the VO is held on its last frame;
    longer footage is trimmed to the VO."""
    total = round(vo_end + tail, 3)
    hold = round(max(0.0, total - footage_s), 3)
    flags = []
    if hold > 2.0:
        flags.append(f"footage {footage_s:.1f}s is {hold:.1f}s shorter than the VO ({total:.1f}s) — "
                     "last frame frozen that long; add a shot or cut VO phrases")
    if footage_s - total > 4.0:
        flags.append(f"footage {footage_s:.1f}s runs {footage_s - total:.1f}s past the VO — "
                     "the last shot is mostly cut; add VO or drop a shot")
    return total, hold, flags


HALF = 0.5                # a shot shown for less than this share of what the board gave it was paid for and thrown away
BOARD_SECS_RE = re.compile(r"\[[^\]]*?(\d{1,2})(?:\s*[–-]\s*\d{1,2})?\s*วิ")


def board_of(base):
    try:
        with open(near(base, "board.txt") or "", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def unsaid(board, timeline):
    """Selling points of the board's voice that are nowhere in the clip's voice, in other words either: Thai phrases that share next to no
    letters with it."""
    letters = lambda t: re.sub(r"[^\u0e00-\u0e7f]", "", str(t or ""))                                # noqa: E731
    said = letters(" ".join(f"{e.get('say') or ''} {e.get('sub') or ''}" for e in timeline))
    out = []
    for line in boardread.voice(board):
        for ph in re.split(r"[\s,.!?…]+", line):
            t = letters(ph)
            tri = {t[i:i + 3] for i in range(len(t) - 2)}
            if len(t) >= 6 and sum(x in said for x in tri) < 0.1 * len(tri):
                out.append(ph)
    return out


def _tri(text):
    t = re.sub(r"[^\u0e00-\u0e7f]", "", str(text or ""))
    return {t[i:i + 3] for i in range(len(t) - 2)}


OPENER_KEPT = 0.25        # 14 hands clips of December: the dropped opener shares 0.10 with the nearest line, a reworded one 0.42 or more
LEAD_MAX = 1.0            # s a line may start before its shot: a voice that leads the cut a little is fine (0.2-0.9 on clips Fix passed)
SAME_LINE = 0.4


def opener_problem(board, timeline):
    """imou-sd32 2026-12-28: «ถ่ายวิดีโอกล้องค้างกระตุกบ่อยไหม», the hook Fix passed, was not in the voice, which then ended at 7.3 of 10 s."""
    first = next((p for ln in boardread.voice(board)[:1] for p in re.split(r"[\s,.!?…]+", ln) if len(_tri(p)) >= 4), None)
    if not first or os.environ.get("OPENER_OK"):
        return ""
    want = _tri(first)
    if max((len(want & (_tri(e.get("say")) | _tri(e.get("sub")))) / len(want) for e in timeline), default=1) >= OPENER_KEPT:
        return ""
    return (f"the board opens with «{first}» and the voice does not say it: Fix passed that hook. Put it back as the first phrase (shorter words are fine) and make the "
            "voice again. OPENER_OK=1 only when Fix changed the opening")


def lead_problem(board, timeline, spans, total):
    """imou-sd32 / moo-daeddiao-1kg 2026-12-28: «แน่นพอดี» was said 2.2 s and «ส้อมจิ้มขึ้นมาดู» 2.5 s before the shot that shows it."""
    lines = [_tri(" ".join(boardread.voice(ln))) for ln in boardread.shots(board)]
    if len(lines) < 2 or len(lines) != len(spans) or os.environ.get("LEAD_OK"):
        return ""
    for i, e in enumerate(timeline):
        mine = _tri(e.get("say")) | _tri(e.get("sub"))
        got = [len(mine & t) / len(mine) for t in lines] if mine else []
        k = max(range(len(got)), key=got.__getitem__) if got else 0
        if not k or got[k] < SAME_LINE or sorted(got)[-2] > got[k] / 1.5:
            continue
        early = spans[k]["start"] - e["start"]
        if early <= LEAD_MAX:
            continue
        wait, end = round(early - 0.1, 1), timeline[-1]["end"] + early - 0.1
        line = " ".join(str(e.get("sub") or e.get("say")).split())
        room = (f"add {wait} s to `gap_after` of the phrase before it" if end <= total else
                f"add {wait} s to `gap_after` of the phrase before it and take {end - total + 0.2:.1f} s of words out after it (or put a phrase of shot {k} there instead)")
        return (f"«{line}» starts at {e['start']:.1f} s, its shot {spans[k]['k']} only comes at {spans[k]['start']:.1f} s: it is said before anybody sees it. In the voice plan "
                f"{room}, then the voice again with `from_take` (--from-take), 0 Gemini requests while the words stay. LEAD_OK=1 only when the picture of shot {k} shows it too")
    return ""


def shown_flags(durs, xf, total, board="", missing=(), skip=()):
    """A shot the voice is too short for. tixx-carpet-17000 2026-12-26: 5.6 s of voice on 6 + 4 s, shot 2 (the dual tank, the point of the machine)
    was on screen for 1.3 s and `fit` said nothing (it speaks up from 4 s cut). A Lite file is always ~8 s, so the board's seconds count when shorter."""
    secs = [int(m.group(1)) if (m := BOARD_SECS_RE.search(ln)) else None for ln in boardread.shots(board)]
    real = [k for k in range(len(durs)) if k not in skip]
    plan = dict(zip(real, secs)) if len(secs) == len(real) else {}
    out, at = [], 0.0
    for k, d in enumerate(durs):
        shown = max(0.0, min(d, total - at))
        want = min(d, plan.get(k) or d)
        if k not in skip and shown < HALF * want:
            out.append(f"shot {k + 1} is on screen {shown:.1f} s of its {want:.1f} s: the voice ends too early. Give the voice a phrase for it"
                       + (f", the board has {', '.join('«' + m + '»' for m in missing[:3])} and nobody says it" if missing else "")
                       + ", or trim the shots before it")
        at += d - xf
    return out


# ---------------------------------------------------------------- subs off the product (✋ / 📦)
# nextool-w20-pro 2026-12-08: the subs ran across the wrench and the hands at 0-2 s and 5-6 s. The presenter
# chain moves a sub off the held product since 11-27 (subclear.py); this is the same step for the VO subs here.
# No person is in these shots, so a sub may climb above its band (subclear faceless).

def ass_t(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def dialogues(ass_text):
    """-> [(row index, t0, t1, [lines])] of the Dialogue rows (final-timeline seconds)."""
    out = []
    for n, line in enumerate(ass_text.splitlines()):
        if line.startswith("Dialogue:"):
            f = line[len("Dialogue:"):].split(",", 9)
            out.append((n, ass_t(f[1].strip()), ass_t(f[2].strip()), f[9].split("\\N")))
    return out


def event_moments(t0, t1):
    return t0 + 0.15, (t0 + t1) / 2, max(t0 + 0.15, t1 - 0.15)


def moments(events, durs, xf):
    """Each event's 3 moments (start+0.15, middle, end-0.15) -> {shot k: [(event i, seconds into shot k)]}."""
    out = {}
    for i, (_, t0, t1, _) in enumerate(events):
        for t in event_moments(t0, t1):
            k, local = shot_at(durs, xf, t)
            out.setdefault(k, []).append((i, round(local, 3)))
    return out


def with_margins(ass_text, rows):
    """rows = {row index: (MarginL, MarginR, MarginV[, tag[, text]])} -> the ass text with those Dialogue rows set."""
    lines = ass_text.splitlines()
    for n, (ml, mr, mv, *more) in rows.items():
        tag, text = (*more, "", "")[:2]
        f = lines[n].split(",", 9)
        f[5], f[6], f[7] = str(ml), str(mr), str(mv)
        f[9] = tag + (text or f[9])                    # tag: a smaller sub (subclear.shrink)
        lines[n] = ",".join(f)
    return "\n".join(lines) + "\n"


def sub_width(line):
    """Drawn width (px) of one sub line; ~22 px a Thai base char when Pillow is missing."""
    try:
        import post_presenter as pp
        return pp.drawn_w(line)
    except ImportError:
        return 22 * sum(not unicodedata.combining(c) for c in line)


def side_margins(ass_text):
    """MarginL, MarginR of the Sub style (gen_vo_*: 50 / 50, not the presenter chain's 60 / 140)."""
    m = re.search(r"^Style: Sub,(.*)$", ass_text, re.M)
    f = m.group(1).split(",") if m else []
    try:
        return int(f[18]), int(f[19])
    except (IndexError, ValueError):
        return 50, 50


def clear_subs(ass_text, shots, durs, xf, ref, notes, skip=None):
    """Move each VO sub off the product (subclear) -> (the ass text to burn, one drawn rect per Dialogue row).
    The rects go to report.json `sub_rects`, which autogfx headlines/stickers and graphics_layer --check read
    (without them they assume the fixed band and can land a headline on a moved sub)."""
    import post_presenter as pp
    import subclear
    events = dialogues(ass_text)
    boxes = [[None] * 3 for _ in events]
    seen, measured = {}, set()
    for k, pts in moments(events, durs, xf).items():
        if k == skip:                                  # the 3D insert keeps its subtitle band free
            continue
        got, why = pp.product_boxes(shots[k], ref, [t for _, t in pts])
        if got is None:
            notes.append(f"shot {k + 1}: subtitles not checked against the product - {why}")
            continue
        if why:
            notes.append(f"shot {k + 1}: product located by {why}")
        measured.add(k)
        for (i, _), b in zip(pts, got):
            boxes[i][seen.setdefault(i, 0)] = b
            seen[i] += 1
    rows, rects, (ml, mr) = {}, [], side_margins(ass_text)
    for (n, t0, t1, lines), bx in zip(events, boxes):
        drawn, kw = [r for ln in lines for r in subclear.fold(ln, subclear.W - ml - mr, sub_width)], dict(mv=SUB_MARGINV, faceless=True)
        w, h = subclear.size([sub_width(ln) for ln in drawn])
        ch = subclear.choose(w, h, bx, None, ml=ml, mr=mr, **kw)
        if ch["how"] != "kept":                        # off its band: rows that fit the safe box
            narrow = [r for ln in lines for r in subclear.fold(ln, subclear.ROOM, sub_width)]
            widths = [sub_width(ln) for ln in narrow]
            nw, nh = subclear.size(widths)
            mvd = subclear.choose(nw, nh, bx, None, **kw)
            if mvd["how"] == "stuck":
                mvd = subclear.shrink(widths, bx, None, mvd, **kw)
            if mvd["how"] == "moved":
                ch, w, drawn = {**mvd, "cover0": ch["cover0"]}, nw, narrow
            elif mvd["how"] == "kept":                 # the narrower rows clear it inside the band
                ch, w, drawn = {**mvd, "how": "moved", "cover0": ch["cover0"]}, nw, narrow
            else:
                ch = {**ch, "how": "stuck"}
        rects.append([round(v) for v in ch["rect"]])
        label = f"sub {t0:.2f}-{t1:.2f} '{' / '.join(lines)[:24]}'"
        if ch["how"] == "moved":
            rows[n] = (*subclear.margins(ch, ch.get("w", w)), subclear.SMALL_TAG if ch.get("scale") else "",
                       "\\N".join(drawn))
            notes.append(f"{label} {'shrunk to 75% and ' if ch.get('scale') else ''}moved off the product "
                         f"(covered {ch['cover0']:.0%} -> {ch['cover']:.0%}): centre x {ch['cx']:.0f}, bottom y {ch['yb']:.0f}")
        elif ch["how"] == "stuck":
            notes.append(f"{label} overlaps the product ({ch['cover0']:.0%}) and no spot is clear of it - left in "
                         "the band (a close-up the product fills)")
        if out := subclear.left_out(ch["rect"], bx):   # said, never moved: the product is larger than the whole safe box
            at = [t for t in event_moments(t0, t1) if shot_at(durs, xf, t)[0] in measured]
            notes.append(f"{label} is on the product at {', '.join(f'{at[i]:.1f}' for i, _ in out)} s: a close-up of "
                         f"{max(s for _, s in out):.0%} of the frame, no place misses it - these moments are not in any % above")
        if n not in rows and drawn != lines:
            rows[n] = (0, 0, 0, "", "\\N".join(drawn))
    return (with_margins(ass_text, rows) if rows else ass_text), rects


def set_marginv(ass_text, mv):
    out = []
    for line in ass_text.splitlines():
        if line.startswith("Style: "):
            f = line[7:].split(",")
            if len(f) >= 22:
                f[21] = str(mv)
                line = "Style: " + ",".join(f)
        out.append(line)
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- main
SPEECH_NOSPEECH_MAX = 0.5     # whisper's no_speech_prob under this + a real text = someone talks
SPEECH_MIN_CHARS = 4


def speech_segments(segs):
    """[(text, no_speech_prob)] -> the texts that are real speech (ambient hiss transcribes as '' / '...' / 'ฮืม')."""
    out = []
    for text, nsp in segs:
        t = re.sub(r"[\W_]+", "", text or "")
        if len(t) >= SPEECH_MIN_CHARS and nsp < SPEECH_NOSPEECH_MAX:
            out.append(text.strip())
    return out


def bed_speech(shots):
    """Flow's own shot audio is the bed (ducked, not removed). shinchan-tissue 2026-12-11: Lite spoke CHINESE in a ✋
    shot whose prompt said 'no speech', and it shipped under the Thai VO (Fix: "เสียงจีนเอาออก"). -> [(shot, lang,
    text)] for every shot whose audio holds speech; [] = clean or not checkable (never blocks the build)."""
    import numpy as np
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    found = []
    for s in shots:
        if not has_audio(s):
            continue
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", s, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        segs, info = model.transcribe(np.frombuffer(raw, np.float32), vad_filter=True, beam_size=1)
        said = speech_segments([(x.text, x.no_speech_prob) for x in segs])
        if said:
            found.append((os.path.basename(s), info.language, " ".join(said)[:60]))
    del model
    return found


def checked_speech(shots):
    """bed_speech, in its own `uv run` when this interpreter has no faster-whisper. Review 12-23: 5 builds were started
    without it, the check was a note nobody read, and ugreen-n52-mount shipped Flow's voice under the VO («ทำไมมีเสียงพากซ้อนกัน»)."""
    try:
        import faster_whisper  # noqa: F401
        import numpy  # noqa: F401
    except ImportError:
        # --no-project: started from /opt/hermes, uv tried to build Hermes itself and failed (seen on the NAS)
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")}
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "faster-whisper", "--with", "numpy", "python",
                            os.path.abspath(__file__), "--bed-speech", *shots], capture_output=True, text=True, timeout=600, env=env)
        if p.returncode:
            raise RuntimeError((p.stderr.strip().splitlines() or ["speech check failed"])[-1]) from None
        return [tuple(x) for x in json.loads(p.stdout.strip().splitlines()[-1])]
    return bed_speech(shots)


def bed_verdict(shots, check=checked_speech):
    """-> (mute the bed?, note or None). Speech, or a check that could not run = the bed is muted: a clip without room tone is
    fine, a second voice is not."""
    try:
        spoken = check(shots)
    except Exception as e:
        return True, f"Flow audio not checked for speech ({str(e)[:120]}), bed muted"
    if not spoken:
        return False, None
    return True, "Flow audio had speech, bed muted: " + "; ".join(f"{n} [{lang}] '{t}'" for n, lang, t in spoken)


HARD_CUT = 0.05


def insert_problem(ins3, shots, durs, xf, timeline, pills):
    """The 3D insert was rendered to one voice take and one place between the shots: another take, a moved shot or a pill over
    it = make it again, never ship it out of step. -> refusal or ''."""
    k = ins3["index"]
    if not 0 < k < len(shots) - 1:
        return "the 3D insert is never the first or the last shot of a clip: make it again (insert3d.py make plan.json insert.json)"
    at = sum(durs[:k]) - xf * k
    voice = (float(timeline[0]["start"]), float(timeline[-1]["end"]))
    if abs(at - ins3["start"]) > 0.12 or any(abs(a - b) > 0.08 for a, b in zip(voice, ins3["voice"])):
        return (f"the 3D insert was timed to another voice take or other shots (starts at {at:.2f} s, made for {ins3['start']:.2f} s): run "
                "insert3d.py make plan.json insert.json again and build the new plan_3d.json")
    a, b = ins3["start"], ins3["start"] + ins3["dur"]
    if hit := [p["text"] for p in pills if p["start"] < b and a < p["end"]]:
        return f"pill {', '.join(map(repr, hit))} shows during the 3D insert ({a:.2f}-{b:.2f} s, it has its own text): move it out of that window"
    return ""


def job_record(wd):
    """The job whose workdir (or a folder in it) this is, {} when unknown."""
    jobs = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")
    for name in (os.path.basename(wd), os.path.basename(os.path.dirname(wd))):
        try:
            with open(os.path.join(jobs, f"{name}.json"), encoding="utf-8") as f:
                j = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(j, dict):
            return j
    return {}


def job_recipe(wd):
    """The board recipe of the job, None when unknown."""
    return (job_record(wd).get("board") or {}).get("recipe")


def builder_problem(j):
    """adda-butterbear-slipper 2026-12-28: a 🧑 clip was built here. Her own voice was found in the bed and muted, as it should be on a ✋ shot, and a
    Gemini voice went over her moving lips (Fix: «เสียงกับปากเลยไม่ตรง»)."""
    if j.get("mode") != "presenter" or os.environ.get("VOICE_OVER_OK"):
        return ""
    return (f"job {j.get('job')} is a 🧑 clip: she speaks in Flow's own audio, and this builder mutes it and lays another voice over her lips. Build it with "
            "post_presenter.py (references/presenter-single-scene-post.md; several scenes: presenter-post.md). VOICE_OVER_OK=1 only when Fix asked for a "
            "voice-over on top of her")


def near(base, name):
    """`name` next to the plan, else one folder up: a plan in <workdir>/post found neither the board nor the listing picture (imou-sd32, moo-daeddiao-1kg
    12-28: «subtitles not checked against the product»). -> path or None"""
    return next((p for d in (base, os.path.dirname(base)) if os.path.exists(p := os.path.join(d, name))), None)


def seam(plan, recipe_id):
    """-> (xfade, refusal). rc-8 is a hard cut: huawei-pura-x-max 12-23 was built with the 0.25 dissolve of the other modes."""
    if recipe_id != "rc-8" or os.environ.get("RECIPE_OK"):
        return float(plan.get("xfade", 0.25)), ""
    xf = float(plan.get("xfade", 0.04))
    return xf, (f"plan xfade {xf}: recipe rc-8 is a hard cut, write \"xfade\": 0.04 (or leave it out)" if xf > HARD_CUT else "")


def main():
    if sys.argv[1:2] == ["--bed-speech"]:
        print(json.dumps(bed_speech(sys.argv[2:]), ensure_ascii=False))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--workdir")
    ap.add_argument("--out", default="out.mp4")
    a = ap.parse_args()
    import heavylock
    heavylock.acquire("product_build")
    plan = json.load(open(a.plan, encoding="utf-8"))
    wd = os.path.abspath(a.workdir or os.path.dirname(os.path.abspath(a.plan)))
    os.makedirs(wd, exist_ok=True)
    base = os.path.dirname(os.path.abspath(a.plan))

    def P(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    import hervoice
    if why := builder_problem(job_record(wd)) or hervoice.problem(job_record(wd)):
        sys.exit(why)
    plan["xfade"], why = seam(plan, job_recipe(wd))
    if why:
        sys.exit(why)
    lost = boardread.pills_lost(board_of(base), [p.get("text") for p in plan.get("pills", [])])
    if lost and not os.environ.get("PILL_OK"):
        sys.exit(boardread.pills_why(lost, f"`pills` in {a.plan}"))
    shots = [P(s) for s in plan["shots"]]
    if not shots or any(not os.path.exists(s) for s in shots):
        sys.exit(f"missing shot files: {[s for s in shots if not os.path.exists(s)]}")
    segs_json = os.path.join(base, "segs.json")
    if os.path.exists(segs_json):
        with open(segs_json, encoding="utf-8") as f:
            segs = json.load(f)
        why = segs_problem(plan["shots"], plan.get("xfade", 0.25), segs) or film_marks(segs, shots)[1]
        if why:
            sys.exit(why)
        marks = film_marks(segs, shots)[0]
    else:
        marks = None
    flags, notes = [], []
    fdir = os.path.join(wd, "fonts")
    os.makedirs(fdir, exist_ok=True)
    for f in os.listdir(FONTS):
        if f.endswith(".ttf"):
            shutil.copy2(os.path.join(FONTS, f), fdir)

    # ---- 0. the ring at a press (looks while the voice is made; only the picture step uses it). The 3D insert has its own ring
    import threading

    import ring
    pressed = []
    look = threading.Thread(target=lambda: pressed.append(ring.plan_ring(shots, False if plan.get("insert3d") else plan.get("ring"), wd)),
                            daemon=True)                          # daemon: a refused plan never waits for it
    look.start()

    # ---- 1. voiceover (gameplay recipe)
    vo_mp3, vo_ass = os.path.join(wd, "vo.mp3"), os.path.join(wd, "subs.ass")
    engine = "prebuilt"
    if plan.get("vo") and not os.environ.get("CTA_OK"):      # before any TTS request is spent
        said = link_said(open(P(plan["vo"]), encoding="utf-8").read())
        if said:
            sys.exit(f"{plan['vo']} says a link line ({', '.join(said)}) - Fix 2026-12-04: no link CTA in any clip")
    if plan.get("vo"):
        cmd = ["uv", "run", "--with", "edge-tts", "--with", "faster-whisper", "--with", "numpy", "python", GEN_VO,
               P(plan["vo"]), "--out-mp3", vo_mp3, "--out-ass", vo_ass, "--take-out", os.path.join(wd, "gemini_take.wav")]
        if plan.get("from_take"):
            cmd += ["--from-take", P(plan["from_take"])]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=wd, timeout=900)
        print(r.stdout[-2500:])
        if r.returncode:
            sys.exit(f"gen_vo_natural failed: {r.stderr[-800:]}")
        engine = open(os.path.join(wd, "vo.engine")).read().strip() if os.path.exists(os.path.join(wd, "vo.engine")) else "?"
        for line in r.stdout.splitlines():
            if line.startswith("GATE WARN"):
                flags.append("VO " + line)
    else:
        shutil.copy2(P(plan["vo_mp3"]), vo_mp3)
        shutil.copy2(P(plan["vo_ass"]), vo_ass)
        tl_src = os.path.splitext(P(plan["vo_ass"]))[0] + ".timeline.json"
        shutil.copy2(tl_src, os.path.join(wd, "subs.timeline.json"))
    timeline = json.load(open(os.path.splitext(vo_ass)[0] + ".timeline.json", encoding="utf-8"))
    vo_end = float(timeline[-1]["end"])
    with open(vo_ass, encoding="utf-8") as f:     # read fully BEFORE reopening for write (w truncates)
        ass_text = f.read()
    if "Dialogue:" not in ass_text:
        sys.exit(f"{vo_ass} has no Dialogue lines")
    if (said := link_said(ass_text)) and not os.environ.get("CTA_OK"):
        sys.exit(f"{vo_ass} says a link line ({', '.join(said)}) - Fix 2026-12-04: no link CTA in any clip")
    with open(vo_ass, "w", encoding="utf-8") as f:
        f.write(set_marginv(ass_text, SUB_MARGINV))
    if engine == "edge":    # voice A fallback: warm EQ, level-matched (gameplay pitfall "เสียงเหมือน AI")
        warm = os.path.join(wd, "vo_warm.mp3")
        before = mean_db(vo_mp3)
        sh(["ffmpeg", "-y", "-v", "error", "-i", vo_mp3, "-af", WARM_EQ, warm])
        after = mean_db(warm)
        g = (before - after) if (before is not None and after is not None) else 0.0
        sh(["ffmpeg", "-y", "-v", "error", "-i", warm, "-af", f"volume={g:.2f}dB,alimiter=limit=0.9:level=0",
            "-codec:a", "libmp3lame", "-q:a", "2", vo_mp3])
        os.remove(warm)
        notes.append("voice A (edge + warm EQ) — Gemini quota out; tell Fix in the delivery")

    # ---- 2. timeline
    xf = float(plan.get("xfade", 0.25))
    durs = [ffdur(s) for s in shots]
    footage = sum(durs) - xf * (len(shots) - 1)
    total, hold, fit_flags = fit(footage, vo_end, float(plan.get("tail", TAIL_S)))
    board = board_of(base)
    missing = unsaid(board, timeline) if marks is None else []
    ins3 = plan.get("insert3d") or {}
    spans = board_spans(shots, durs, xf, total, ins3)
    if marks is None and (why := opener_problem(board, timeline) or lead_problem(board, timeline, spans, footage)):
        sys.exit(why)
    shown = shown_flags(durs, xf, total, board, missing, (ins3.get("index"), ins3.get("rest"))) if marks is None else []      # 🎬 film cuts cost nothing, the last one is trimmed
    flags += shown or fit_flags                              # the same cut, named by shot
    if missing and not shown:
        notes.append(f"the board's voice has {', '.join('«' + m + '»' for m in missing[:3])} and this voice says nothing like it: a selling point Fix passed? "
                     "Put it back when there is room, else leave it")
    flags += film_problems(marks, shots, durs, xf, timeline)
    pills = sorted(plan.get("pills", []), key=lambda p: p["start"])
    flags += check_pills(pills, total)
    auto = [i for i, p in enumerate(pills) if "y" not in p]
    seen = pill_faces([pills[i] for i in auto], shots, durs, xf, wd) if auto else {}
    if seen is None:
        notes.append("pill face check could not run - read the pills on the post sheet")
        seen = {}
    for n, i in enumerate(auto):
        y, why = place_pill(pills[i]["text"], seen.get(n, []))
        if y is None:   # Fix 2026-12-15: no free spot = put it in at its planned height, never a question for him
            notes.append(why + " - drawn at its planned height anyway (Fix 2026-12-15: no free spot = put it in)")
        else:
            pills[i]["y"] = y
            if why:
                notes.append(why)

    ins3 = plan.get("insert3d")
    if ins3:
        if why := insert_problem(ins3, shots, durs, xf, timeline, pills):
            sys.exit(why)
    real = [s for k, s in enumerate(shots) if not ins3 or k != ins3["index"]]        # the shots Flow made

    ref = plan.get("product") or near(base, "ref1.jpg")
    sub_rects = None
    if ref and not os.environ.get("NO_SUB_CLEAR"):
        with open(vo_ass, encoding="utf-8") as f:
            ass_text = f.read()
        try:
            moved, sub_rects = clear_subs(ass_text, shots, durs, xf, P(ref), notes, skip=ins3 and ins3["index"])
        except Exception as e:                       # a measuring error never blocks the build
            moved = ass_text
            notes.append(f"subtitles not checked against the product ({str(e)[:120]})")
        if ins3:
            import insert3d
            moved = insert3d.band_subs(moved, ins3["start"] + ins3.get("sub_wait", 0), ins3["start"] + ins3["dur"])
        if moved != ass_text:
            with open(vo_ass, "w", encoding="utf-8") as f:
                f.write(moved)
    elif not ref:
        notes.append("subtitles not checked against the product: no plan `product` / ref1.jpg")

    # ---- 2b. Flow speech in the bed -> mute the bed (plan "bed_speech_ok": true keeps it; NO_BED_SPEECH=1 skips)
    if not plan.get("bed_speech_ok") and not os.environ.get("NO_BED_SPEECH"):
        mute, note = bed_verdict(real)
        if mute:
            plan["bed_gain"] = 0.0
        if note:
            notes.append(note)

    # ---- 3. graph
    look.join()
    ring3, why = pressed[0] if pressed else (None, "ring: the search stopped, built without it")
    if why:
        notes.append(why)
    if ring3:
        at = sum(durs[:ring3["shot"]]) - xf * ring3["shot"] + ring3["t"]
        if at + ring.SECS > total or ring3["t"] + ring.SECS > durs[ring3["shot"]] - xf or (ring3["shot"] and ring3["t"] < xf):
            notes.append(f"ring: the press at {at:.2f} s is cut off by the end or a seam, built without it")
            ring3 = None
        else:
            ring3["start"] = round(at, 2)
            notes.append(f"ring at {at:.2f} s from {ring3['at']} ({ring3['what']}): look at ring.jpg once; wrong moment or point = \"ring\" in plan.json")
    ins, fv, fa = [], [], []
    for k, s in enumerate(shots):
        ins += ["-i", ring3["file"] if ring3 and ring3["shot"] == k else s]
        fv.append(f"[{k}:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,"
                  f"fps=30,{SEAM_PAD if k < len(shots) - 1 else ''}format=yuv420p,settb=AVTB[v{k}]")
        if has_audio(s):
            fa.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{durs[k]:.3f}[a{k}]")
        else:
            fa.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{durs[k]:.3f}[a{k}]")
    n = len(shots)
    vl, al, off = "v0", "a0", 0.0
    for k in range(1, n):
        off += durs[k - 1] - xf
        fv.append(f"[{vl}][v{k}]xfade=transition=fade:duration={xf}:offset={off:.3f}[vx{k}]")
        fa.append(f"[{al}][a{k}]acrossfade=d={xf}[ax{k}]")
        vl, al = f"vx{k}", f"ax{k}"
    chain = [f"tpad=stop_mode=clone:stop_duration={hold + 0.5:.3f}", f"trim=0:{total:.3f}", "setpts=PTS-STARTPTS"]
    for i, p in enumerate(pills):
        tf = os.path.join(wd, f"pill_{i}.txt")
        open(tf, "w", encoding="utf-8").write(p["text"])
        chain.append(f"drawtext=fontfile={fdir}/Fredoka-SemiBold.ttf:textfile={tf}:fontcolor=white:fontsize=40:"
                     f"borderw=3:bordercolor=0x5A2A4A:box=1:boxcolor={PILL_COLORS[i % 4]}@0.92:boxborderw=14:"
                     f"x=(w-text_w)/2:y={int(p.get('y', PILL_Y))}:enable='between(t,{p['start']:.3f},{p['end']:.3f})'")
    chain.append(f"ass={vo_ass}:fontsdir={fdir}:shaping=complex,format=yuv420p,"
                 "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
    fv.append(f"[{vl}]" + ",".join(chain) + "[vout]")
    ins += ["-i", vo_mp3]
    bed_gain = float(plan.get("bed_gain", 0.75))
    fa.append(f"[{al}]apad=whole_dur={total:.3f},atrim=0:{total:.3f},volume={bed_gain}[bed]")
    fa.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={total:.3f},"
              f"atrim=0:{total:.3f},asplit=2[voa][vok]")
    fa.append("[vok]pan=mono|c0=0.5*c0+0.5*c1[key]")
    fa.append("[bed][key]sidechaincompress=threshold=0.04:ratio=4:attack=15:release=500[gduck]")
    fx = ""
    if ins3:                                           # its own sounds stay when Flow's bed is muted for speech
        ins += ["-i", P(ins3["sfx"])]
        fa.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(ins3['start'] * 1000)}:all=1,"
                  f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[fx3]")
        fx = "[fx3]"
    if ring3:
        ins += ["-i", os.path.join(GP, "assets", "sfx", "whoosh.wav")]
        fa.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.4,adelay={int(ring3['start'] * 1000)}:all=1,"
                  f"apad=whole_dur={total:.3f},atrim=0:{total:.3f}[fx3]")
        fx = "[fx3]"
    fa.append(f"[gduck][voa]{fx}amix=inputs={3 if fx else 2}:duration=first:normalize=0[aout]")
    pre = os.path.join(wd, "premaster.mp4")
    enc = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-level", "4.0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-color_range", "tv", "-threads", "3"]
    sh(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fv + fa), "-map", "[vout]", "-map", "[aout]",
        *enc, "-c:a", "alac", "-ar", "48000", "-ac", "2", "-t", f"{total:.3f}", pre], timeout=1500)

    # ---- 4. master + faststart (gameplay master.sh)
    m = sh(["bash", MASTER, pre]).stdout.strip()
    out = a.out if os.path.isabs(a.out) else os.path.join(wd, a.out)
    sh(["ffmpeg", "-y", "-v", "error", "-i", pre, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out])
    os.remove(pre)
    report = {"flags": flags, "notes": notes, "out": out, "master": m, "engine": engine, "vo_end": vo_end,
              "duration_target": total, "xfade": xf, "footage_s": round(footage, 3), "held_last_frame_s": hold,
              "v_dur": ffdur(out, "v:0"), "a_dur": ffdur(out, "a:0"),
              "pills": [(p["start"], p["end"], p["text"]) for p in pills],
              "subs": [(round(e["start"], 2), round(e["end"], 2), e.get("sub", e.get("say", ""))) for e in timeline]}
    if marks is None:
        report["shot_spans"] = spans
    if ins3:
        report["insert3d"] = {"start": round(ins3["start"], 2), "end": round(ins3["start"] + ins3["dur"], 2),
                              "scene": ins3["scene_name"], "texts": ins3["texts"]}
    if ring3:
        report["ring"] = {k: ring3[k] for k in ("start", "shot", "t", "at", "what")}
    if sub_rects and len(sub_rects) == len(report["subs"]):     # Dialogue rows = timeline rows (gen_vo writes both)
        report["sub_rects"] = sub_rects
    elif sub_rects:
        report["flags"].append(f"subs.ass has {len(sub_rects)} Dialogue rows, the timeline {len(report['subs'])}: "
                               "moved subs cannot be handed to the graphics check - rebuild the VO files")
    if abs(report["v_dur"] - total) > 0.2:
        report["flags"].append(f"the clip is {report['v_dur']:.2f} s, the plan {total:.2f} s: a shot is missing from the build, look at out.mp4 before anything else")
    if abs(report["v_dur"] - report["a_dur"]) > 0.1:
        report["flags"].append(f"audio {report['a_dur']:.2f}s != video {report['v_dur']:.2f}s")
    json.dump(report, open(os.path.join(wd, "report.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: report[k] for k in ("out", "engine", "vo_end", "duration_target", "v_dur", "a_dur", "flags", "notes")},
                     ensure_ascii=False, indent=1))
    for fl in report["flags"]:
        print("FLAG:", fl)


if __name__ == "__main__":
    main()
