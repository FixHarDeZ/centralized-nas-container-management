"""Unit tests for product_build.py pure helpers. Run with pytest."""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("product_build", os.path.join(HERE, "product_build.py"))
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)


def test_fit_holds_short_footage_and_flags_long_holds():
    total, hold, flags = pb.fit(18.0, 17.0, 1.6)
    assert total == 18.6 and hold == 0.6 and flags == []
    _, hold, flags = pb.fit(12.0, 17.0, 1.6)
    assert hold == 6.6 and "shorter" in flags[0]
    _, hold, flags = pb.fit(30.0, 17.0, 1.6)
    assert hold == 0 and "past the VO" in flags[0]


def test_pill_rules():
    ok = [{"text": "Soft Tip", "start": 0.4, "end": 2.0}, {"text": "Easy Grip", "start": 16, "end": 18}]
    assert pb.check_pills(ok, 18.6) == []
    assert "points at the link" in " ".join(pb.check_pills([{"text": "Link below!", "start": 16, "end": 18}], 18.6))
    bad = [{"text": "Super Soft Tip", "start": 0, "end": 2}, {"text": "50% off", "start": 1, "end": 3},
           {"text": "ดีมาก", "start": 5, "end": 25}]
    text = " ".join(pb.check_pills(bad, 18.6))
    for needle in ("<=2 words", "money", "overlap", "outside"):
        assert needle in text, needle


def test_set_marginv_only_touches_style():
    ass = ("[V4+ Styles]\nStyle: Sub,Itim,48,&H0066D1FF,&H0066D1FF,&H00203050,&H60203050,1,0,0,0,100,100,0,0,1,5,2.5,2,50,50,290,1\n"
           "Dialogue: 0,0:00:00.10,0:00:01.00,Sub,,0,0,0,,สวัสดี\n")
    out = pb.set_marginv(ass, 465)
    assert ",50,50,465,1" in out and "สวัสดี" in out


def test_a_link_line_in_the_vo_is_named():
    """Fix 2026-12-04: no clip ends on 'ลิงก์อยู่ใต้คลิป'."""
    assert pb.link_said('{"phrases": [{"text": "ใช้ง่ายมาก"}, {"text": "ลิงก์อยู่ใต้คลิปนะ"}]}') == ["ลิงก์", "ใต้คลิป"]
    assert pb.link_said('{"vo_link": "x", "phrases": [{"text": "ของมันต้องมี"}]}') == []


def test_build_xfade_must_match_the_one_cut_segs_sliced_the_bed_for():
    segs = {"shots": ["shot1.mp4", "shot2.mp4"], "xfade": 0.25}
    assert pb.segs_problem(["shot1.mp4", "shot2.mp4"], 0.25, segs) == ""
    assert "xfade 0.4" in pb.segs_problem(["/w/shot1.mp4", "/w/shot2.mp4"], 0.4, segs)
    assert pb.segs_problem(["a.mp4"], 0.4, segs) == ""          # not the shots cut_segs made
    assert pb.segs_problem(["shot1.mp4"], 0.4, None) == ""


def test_pill_time_maps_to_its_source_shot_frame():
    durs, xf = [2.0, 3.0, 2.5], 0.25
    assert pb.shot_at(durs, xf, 0.5) == (0, 0.5)
    assert pb.shot_at(durs, xf, 1.9) == (1, pytest.approx(0.15))         # inside the fade = the incoming shot
    assert pb.shot_at(durs, xf, 5.0) == (2, pytest.approx(0.5))
    assert pb.shot_at(durs, xf, 9.0) == (2, pytest.approx(2.45))         # past the footage: the held last frame


def test_a_pill_over_a_face_moves_below_it_or_flags():
    """oppo-watch-5 2026-12-06: AMOLED / iOS Android drawn over the models' eyes at y 210."""
    assert pb.place_pill("AMOLED", []) == (pb.PILL_Y, None)
    assert pb.place_pill("AMOLED", [[0, 600, 200, 900]]) == (pb.PILL_Y, None)          # face elsewhere
    y, why = pb.place_pill("AMOLED", [[260, 150, 460, 380]])
    assert y == 380 + pb.PILL_UP + 8 and "moved" in why
    assert not pb._hits(pb.pill_rect("AMOLED", y), [260, 150, 460, 380])
    y, why = pb.place_pill("iOS Android", [[0, 0, 611, 1053]])
    assert y is None and "no band is free" in why
