#!/usr/bin/env python3
"""A ✋ shot in which Flow drew a woman who talks: her own voice stays, no other voice goes over her lips.

bimosonic-10 + hanse-uv-10 2027-01-01 (Fix: «เสียงพากผิดไปหมด … ทำไมไม่ใช้เสียงจากต้นฉบับ เสียงพูดเลยไม่ตรงปาก»): both shots were cut with `ffmpeg -an`, so the speech
check of product_build.py had no sound to read, and a Gemini voice went over a mouth that said something else. Read on the shot's own file, never on the plan's cut.

    hervoice.py FILE        -> {"t0", "t1", "text"} of the Thai speech in it, {} when nobody speaks (needs faster-whisper + numpy)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASK_S = 90
WAIT_S = "20"          # another heavy job holds the lock: answer "error" soon, the build asks again


def heard(file):
    """Thai speech in a shot -> {"t0", "t1", "text"} or {}. Other languages stay with product_build's muted bed (shinchan-tissue's Chinese)."""
    import numpy as np
    from faster_whisper import WhisperModel
    import product_build
    if not product_build.has_audio(file):
        return {}
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", file, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, info = WhisperModel("small", device="cpu", compute_type="int8").transcribe(np.frombuffer(raw, np.float32), vad_filter=True, beam_size=1, word_timestamps=True)
    said = [x for x in segs if x.words and product_build.speech_segments([(x.text, x.no_speech_prob)])]
    if not said or info.language != "th":
        return {}
    return {"t0": round(float(said[0].words[0].start), 2), "t1": round(float(said[-1].words[-1].end), 2), "text": " ".join(x.text.strip() for x in said)}


def ask(file):
    """heard() in its own `uv run` (clipjob's python has no whisper) -> its dict, {"error": …} when it could not run."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "VIRTUAL_ENV")} | {"HEAVY_WAIT_S": WAIT_S}
    try:
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "faster-whisper", "--with", "numpy", "python", os.path.abspath(__file__), file],
                           capture_output=True, text=True, timeout=ASK_S, env=env)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as e:
        return {"error": type(e).__name__}


def on_her_face(t, seen, slack=0.5):
    """Is her face in the picture (seconds of person_gate, one frame per 0.5 s) while she speaks?"""
    return bool(t and "t0" in t and any(t["t0"] - slack <= s <= t["t1"] + slack for s in seen or []))


def talking(j):
    """[(k, heard)] of the ✋ shots whose face speaks. `ready` stored the answer on the shot; a check that failed there runs again here."""
    out = []
    for s in j.get("shots") or [] if j.get("mode") == "hands" else []:
        seen = ((s.get("gates") or {}).get("person") or {}).get("seen")
        t = s.get("talks")
        if seen and (t is None or "error" in t) and os.path.exists(s.get("file") or ""):
            t = ask(s["file"])
        if on_her_face(t, seen):
            out.append((s["k"], t))
    return out


def problem(j):
    """-> why this job is not built / delivered with a voice-over, "" when it may be."""
    hers = [] if os.environ.get("VOICE_OVER_OK") else talking(j)
    if not hers:
        return ""
    return ("; ".join(f"shot {k}: she says «{t['text']}» at {t['t0']:.1f}-{t['t1']:.1f} s with her face in the picture" for k, t in hers)
            + ". Another voice over her lips is the fault Fix sent two clips back for (bimosonic-10, hanse-uv-10). Build it with post_presenter.py "
              "(references/hands-mode.md → She speaks): that shot with `script` = her words, the others `\"silent\": true`, every cut with its own sound (no `-an`) "
              "and after her last word. No voice-over anywhere")


if __name__ == "__main__":
    import heavylock
    heavylock.acquire("hervoice")
    print(json.dumps(heard(sys.argv[1]), ensure_ascii=False))
