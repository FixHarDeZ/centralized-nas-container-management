"""cut_segs.py: frame-exact seg lengths, bed offsets, layouts, refusals; one real cut when ffmpeg exists."""
import importlib.util
import json
import os
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cut_segs", os.path.join(HERE, "cut_segs.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)


def test_bed_offsets_leave_no_hole_at_the_seams():
    durs = [2.4, 2.4, 1.8667]
    assert cs.bed_offsets(durs, 0.25) == [0.0, 2.15, 4.3]          # = huawei-freeclip2s-2's cut_meta offsets
    assert cs.footage(durs, 0.25) == round(2.4 + 2.4 + 1.8667 - 0.5, 4)
    assert cs.frame_dur(5.4, 7.27, 30) == round(56 / 30, 4)


def test_layout_and_filter():
    assert cs.layout(1080, 1920) == "portrait" and cs.layout(1920, 880) == "band"
    f = cs.video_filter(1920, 1080, 30)
    assert "overlay=(W-w)/2:280" in f and "boxblur=24:2,eq=brightness=-0.12" in f
    assert "force_original_aspect_ratio=increase,crop=720:1280" in f      # cover-fit, not a stretch
    assert "overlay" not in cs.video_filter(1080, 1920, 30)


def probe_of(table):
    return lambda p, audio=False: table.get(p)


def test_refusals():
    pr = probe_of({"a.mp4": (1920, 1080, 10.0), "bed.m4a": (0, 0, 5.0)})
    plan = {"bed": "bed.m4a", "xfade": 0.25, "segs": [{"src": "a.mp4", "in": 1, "out": 4}, {"src": "a.mp4", "in": 5, "out": 8}]}
    assert any("bed bed.m4a is 5.00 s" in p for p in cs.check(plan, pr))         # needs 2.75 + 3
    plan["segs"][1]["out"] = 12
    assert any("outside a.mp4" in p for p in cs.check(plan, pr))
    assert any("not found" in p for p in cs.check({**plan, "segs": [{"src": "x.mp4", "in": 0, "out": 1}]}, pr))
    assert any('"bed"' in p for p in cs.check({"xfade": 0.25, "segs": [{"src": "a.mp4", "in": 0, "out": 1}]}, pr))
    ok = {"bed": "bed.m4a", "xfade": 0.25, "segs": [{"src": "a.mp4", "in": 1, "out": 3}, {"src": "a.mp4", "in": 5, "out": 7}]}
    assert cs.check(ok, pr) == []


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_a_real_cut_writes_shots_and_the_record(tmp_path):
    def gen(args, out):
        subprocess.run(["ffmpeg", "-y", "-v", "error", *args, str(tmp_path / out)], check=True)
    gen(["-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=4"], "wide.mp4")
    gen(["-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=4"], "tall.mp4")
    gen(["-f", "lavfi", "-i", "sine=frequency=440:duration=8", "-c:a", "aac"], "bed.m4a")
    plan = {"bed": "bed.m4a", "xfade": 0.25, "fps": 30,
            "segs": [{"src": "wide.mp4", "in": 0.5, "out": 2.5}, {"src": "tall.mp4", "in": 1.0, "out": 2.5}]}
    (tmp_path / "segs.json").write_text(json.dumps(plan))
    assert cs.main([str(tmp_path / "segs.json")]) == 0
    rec = json.loads((tmp_path / "segs.json").read_text())
    assert rec["shots"] == ["shot1.mp4", "shot2.mp4"] and rec["recipe"] == cs.RECIPE
    assert [s["layout"] for s in rec["segs"]] == ["band", "portrait"]
    assert rec["segs"][1]["bed_offset"] == 1.75
    for f, d in (("shot1.mp4", 2.0), ("shot2.mp4", 1.5)):
        w, h, dur = cs.ffprobe(str(tmp_path / f))
        assert (w, h) == (720, 1280) and abs(dur - d) < 0.05
        assert cs.ffprobe(str(tmp_path / f), audio=True) is not None
