"""Gemini answers with a WAV file and a C2PA chunk behind the sound: neither the header nor the chunk may be heard."""
import array
import math
import os
import shutil
import struct
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vo_gates  # noqa: E402

NOISE = bytes((i * 197 + i * i * 31) % 256 for i in range(7708))


def wav(seconds=6.5):
    n = int(24000 * seconds)
    pcm = array.array("h", [int(6000 * math.sin(i / 9)) if i < n - 4800 else 0 for i in range(n)]).tobytes()
    chunk = b"C2PA" + struct.pack("<I", len(NOISE)) + NOISE
    fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, 24000, 48000, 2, 16)
    body = b"WAVE" + fmt + b"data" + struct.pack("<I", len(pcm)) + pcm + chunk
    return b"RIFF" + struct.pack("<I", len(body)) + body, seconds


def frames(raw, fmt):
    return subprocess.run(["ffmpeg", "-v", "error", *fmt, "-i", "pipe:0", "-ar", "48000", "-ac", "2", "-f", "s16le", "pipe:1"],
                          input=raw, capture_output=True, check=True).stdout


def tail_peak(fr):
    return max(abs(x) for x in array.array("h", fr[-int(0.15 * 48000) * 4:]))


def test_input_args():
    assert vo_gates.gemini_input(b"RIFF....WAVE", "audio/L16;codec=pcm;rate=24000") == []
    assert vo_gates.gemini_input(b"\0\1" * 9, "audio/L16;rate=16000") == ["-f", "s16le", "-ar", "16000", "-ac", "1"]
    assert vo_gates.gemini_input(b"\0\1" * 9, "")[3] == "24000"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="no ffmpeg")
@pytest.mark.parametrize("seconds", [1.0, 6.5, 8.09, 16.4])
def test_take(seconds):
    raw, s = wav(seconds)
    good = frames(raw, vo_gates.gemini_input(raw, "audio/L16;rate=24000"))
    assert abs(len(good) / 4 / 48000 - s) < 0.01 and tail_peak(good) < 50
    assert vo_gates.unwrap_take(good) == good
    old = frames(raw, ["-f", "s16le", "-ar", "24000", "-ac", "1"])          # how takes were read until 12-24
    assert tail_peak(old) > 9000
    fixed = vo_gates.unwrap_take(old)
    assert abs(len(fixed) / 4 / 48000 - s) < 0.01 and tail_peak(fixed) < 600      # below TH, what trim_level calls silence
    cut = old[:-int(0.5 * 48000) * 4]                                       # somebody cut the end off by hand: keep all of the rest
    assert vo_gates.unwrap_take(cut) == cut[22 * 8:]


def test_short_or_silent_take_is_left_alone():
    assert vo_gates.unwrap_take(b"") == b"" and vo_gates.unwrap_take(b"\0" * 4000) == b"\0" * 4000
