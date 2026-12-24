"""ring.py: the ring that opens at a press with a visible result, inside one Flow take (Fix 2026-12-24)."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ring  # noqa: E402


@pytest.fixture
def take(tmp_path):
    """4 s at 24 fps with sound: red, blue from 2 s on."""
    out = tmp_path / "shot1_raw.mp4"
    ring.sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=360x640:r=24:d=2", "-f", "lavfi", "-i", "color=c=blue:s=360x640:r=24:d=2",
             "-f", "lavfi", "-i", "sine=d=4:r=48000", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2:a",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)])
    return str(out)


def pixel(path, frame, x, y):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{frame}),crop=2:2:{x}:{y}", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt",
                        "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return "red" if r.stdout[0] > 180 and r.stdout[2] < 80 else "blue" if r.stdout[2] > 180 and r.stdout[0] < 80 else tuple(r.stdout[:3])


def test_press_keeps_length_and_sound(take, tmp_path):
    out = ring.press(take, 1.96, (360, 600), str(tmp_path / "r.mp4"))         # frame 47 = the last red one
    assert ring.frames_in(out) == ring.frames_in(take) == 96
    streams = ring.sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", out]).decode()
    assert "audio,4." in streams or "audio,3.9" in streams
    assert pixel(out, 46, 360, 600) == "red" == pixel(out, 53, 4, 4)           # outside the ring it is still off, though the take is on
    assert pixel(take, 53, 4, 4) == "blue" == pixel(out, 53, 360, 600) and pixel(out, 47 + 13, 4, 4) == "blue" == pixel(out, 90, 4, 4)
    assert os.path.getsize(tmp_path / "ring.jpg") > 1000
    for t in (0.0, 3.6):
        with pytest.raises(ring.Stop, match="too near"):
            ring.press(take, t, (360, 600), str(tmp_path / "x.mp4"))


def answers(*texts):
    left, asked = list(texts), []

    def call(text, images, timeout):
        asked.append((text, len(images)))
        return left.pop(0)
    return call, asked


YES = 'Off at first.\n```json\n{"event": true, "before": 5, "after": 6, "kind": "light", "what": "purple light"}\n```'


def test_find_reads_the_moment_and_the_finger(take):
    call, asked = answers(YES, '{"on": 6, "finger": [500, 700]}')
    got = ring.find(take, call)
    assert got["event"] and got["at"] == [360, 896] and got["t"] == pytest.approx(4 * 5.5 / 12 + 5 / 11 * 4 / 12, abs=0.01)
    assert [n for _, n in asked] == [12, 12] and "purple light" in asked[1][0]
    assert ring.find(take, None) == got                                        # cached: no second look


@pytest.mark.parametrize("texts,why", [
    (['{"event": false, "before": 11, "after": 0, "kind": "other", "what": "no visible change"}'], "no visible change"),
    (['{"event": true, "before": 3, "after": 4, "kind": "other", "what": "the frother spins"}'], "frother"),      # nothing to see on either side
    ([YES, '{"on": 0, "finger": [500, 700]}'], "not clear"), ([YES, '{"on": 4, "finger": null}'], "no fingertip")])
def test_no_ring_when_there_is_nothing_to_show(take, texts, why):
    got = ring.find(take, answers(*texts)[0])
    assert got["event"] is False and why in got["why"]


def test_a_broken_answer_is_not_cached(take):
    for text in ("sorry", '{"event": true, "before": 7, "after": 6, "kind": "light", "what": "x"}'):
        with pytest.raises(ring.Stop):
            ring.find(take, answers(text)[0])
    assert ring.find(take, answers(YES, '{"on": 6, "finger": [500, 700]}')[0])["event"]


def test_plan_ring_looks_only_at_shots_with_a_press(take, tmp_path, monkeypatch):
    looked = []
    monkeypatch.setattr(ring, "find", lambda s: looked.append(s) or {"event": True, "t": 1.96, "at": [360, 600], "what": "light"})
    wd = str(tmp_path)
    assert ring.plan_ring([take], None, wd) == (None, "") and looked == []      # no prompt beside it
    (tmp_path / "shot1.txt").write_text("two hands hold the box and tilt it")
    assert ring.plan_ring([take], None, wd) == (None, "") and looked == []
    (tmp_path / "shot1.txt").write_text("the right hand presses a button and the purple UV light glows")
    got, why = ring.plan_ring([take], None, wd)
    assert got["shot"] == 0 and got["file"].endswith("shot1_ring.mp4") and os.path.exists(got["file"]) and why == "" and looked == [take]
    assert ring.plan_ring([take], False, wd) == (None, "") and len(looked) == 1
    got, _ = ring.plan_ring([take], {"shot": 1, "t": 1.0, "at": [100, 200]}, wd)
    assert got["t"] == 1.0 and len(looked) == 1
    for bad in ({"shot": 2, "t": 1, "at": [1, 2]}, {"shot": 1}, {"shot": 1, "t": 3.9, "at": [1, 2]}, True):
        got, why = ring.plan_ring([take], bad, wd)
        assert got is None and "without it" in why

    def dead(s):
        raise OSError("timed out")
    monkeypatch.setattr(ring, "find", dead)
    got, why = ring.plan_ring([take], None, wd)
    assert got is None and "timed out" in why                                   # the clip never waits for its ring


def test_press_words():
    for text in ("taps the red switch on the handle", "the index finger presses the button", "lifts the small top lever", "มือขวาแตะปุ่มกลม"):
        assert ring.PRESS_RE.search(text), text
    for text in ("the lamp is already glowing", "a tape measure", "two hands hold the box"):
        assert not ring.PRESS_RE.search(text), text
    assert json.loads(json.dumps(ring.KINDS)) == ["light", "screen", "water"]
