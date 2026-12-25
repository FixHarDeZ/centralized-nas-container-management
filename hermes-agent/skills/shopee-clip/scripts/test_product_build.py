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


AMAZFIT_SEGS = {"xfade": 0.25, "shots": [f"shot{i}.mp4" for i in range(1, 9)],
                "segs": [{"file": f"shot{i}.mp4", "shows": m} for i, m in enumerate(
                    ["product", "product", "product", "context", "context", "context", "product", "context"], 1)]}
AMAZFIT_DURS = [1.7333, 1.2667, 3.0, 3.0, 3.0, 2.1333, 3.4333, 3.3667]


def test_a_product_film_seg_must_say_whether_it_shows_the_product():
    segs = {**AMAZFIT_SEGS, "segs": [dict(s) for s in AMAZFIT_SEGS["segs"]]}
    del segs["segs"][3]["shows"]
    shots = [f"/w/shot{i}.mp4" for i in range(1, 9)]
    marks, why = pb.film_marks(segs, shots)
    assert marks is None and "shot4.mp4" in why and '"shows"' in why
    assert pb.film_marks(None, shots) == (None, "")                     # 📦 Flow shots: no segs.json
    assert pb.film_marks({"shots": ["a.mp4"]}, shots) == (None, "")     # segs.json of other shots
    marks, why = pb.film_marks(AMAZFIT_SEGS, shots)
    assert why == "" and marks[3] == "context"


def test_amazfit_ring_film_is_flagged_share_last_shot_and_claim_over_context():
    shots = [f"/w/shot{i}.mp4" for i in range(1, 9)]
    marks, _ = pb.film_marks(AMAZFIT_SEGS, shots)
    timeline = [{"start": 0.1, "end": 2.2, "say": "แหวนอัจฉริยะทำแบบนี้ได้ด้วยเหรอ", "sub": "แหวนอัจฉริยะ"},
                {"start": 2.65, "end": 5.0, "say": "หนักไม่ถึงสี่กรัม", "sub": "หนักไม่ถึง 4 กรัม"},
                {"start": 8.2, "end": 10.4, "say": "กันน้ำสิบเอทีเอ็ม", "sub": "กันน้ำ 10 ATM"},
                {"start": 16.2, "end": 17.4, "say": "ใส่แล้วลืมไปเลย", "sub": "ใส่แล้วลืมไปเลย"}]
    flags = " | ".join(pb.film_problems(marks, shots, AMAZFIT_DURS, 0.25, timeline))
    assert "product on screen" in flags and "need 60%" in flags
    assert "last shot (shot8.mp4)" in flags
    assert "กันน้ำ 10 ATM" in flags and "shot5.mp4" in flags
    assert "หนักไม่ถึง" not in flags and "ใส่แล้ว" not in flags   # on a product shot / no claim


def test_a_film_that_shows_its_product_passes():
    segs = {"shots": ["a.mp4", "b.mp4", "c.mp4"],
            "segs": [{"file": "a.mp4", "shows": "product"}, {"file": "b.mp4", "shows": "context"},
                     {"file": "c.mp4", "shows": "product"}]}
    shots = ["a.mp4", "b.mp4", "c.mp4"]
    marks, _ = pb.film_marks(segs, shots)
    tl = [{"start": 3.2, "end": 4.5, "say": "ใช้ได้ทุกวัน", "sub": "ใช้ได้ทุกวัน"},
          {"start": 7.0, "end": 9.0, "say": "แบตอยู่ได้เจ็ดวัน", "sub": "แบตอยู่ได้ 7 วัน"}]
    assert pb.film_problems(marks, shots, [3.0, 2.0, 4.0], 0.25, tl) == []
    assert pb.film_problems(None, shots, [3.0], 0.25, tl) == []


NEXTOOL_ASS = """[Script Info]
PlayResX: 720

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.10,0:00:02.87,Sub,,0,0,0,,พกอันเดียวจบ ประแจ+คีม 12-in-1
Dialogue: 0,0:00:02.97,0:00:04.90,Sub,,0,0,0,,ปรับปากขัน\\Nน็อตลื่นปรื๊ด
"""


def test_vo_subs_are_read_and_their_moments_mapped_to_shots():
    ev = pb.dialogues(NEXTOOL_ASS)
    assert [(round(a, 2), round(b, 2), ln) for _, a, b, ln in ev] == [
        (0.1, 2.87, ["พกอันเดียวจบ ประแจ+คีม 12-in-1"]), (2.97, 4.9, ["ปรับปากขัน", "น็อตลื่นปรื๊ด"])]
    m = pb.moments(ev, [3.0, 8.0], 0.25)                  # shot 2 starts at 2.75 s
    assert m == {0: [(0, 0.25), (0, 1.485), (0, 2.72)], 1: [(1, 0.37), (1, 1.185), (1, 2.0)]}


def test_a_moved_sub_gets_its_own_margins_and_the_rest_stays():
    ev = pb.dialogues(NEXTOOL_ASS)
    out = pb.with_margins(NEXTOOL_ASS, {ev[1][0]: (12, 300, 700)})
    rows = [l for l in out.splitlines() if l.startswith("Dialogue:")]
    assert rows[0].endswith(",Sub,,0,0,0,,พกอันเดียวจบ ประแจ+คีม 12-in-1")
    assert ",Sub,,12,300,700,,ปรับปากขัน\\Nน็อตลื่นปรื๊ด" in rows[1]
    assert pb.dialogues(out)[1][3] == ["ปรับปากขัน", "น็อตลื่นปรื๊ด"]


def test_clear_subs_moves_a_sub_off_the_wrench(monkeypatch):
    """nextool-w20-pro 2026-12-08 0-2 s: the wrench and the hands across the sub band."""
    import post_presenter as pp
    wrench = [120, 600, 560, 900]
    monkeypatch.setattr(pp, "product_boxes", lambda video, ref, times: ([wrench] * len(times), None))
    notes = []
    out, rects = pb.clear_subs(NEXTOOL_ASS, ["s1.mp4"], [10.0], 0.25, "ref1.jpg", notes)
    assert out != NEXTOOL_ASS and any("moved off the product" in n for n in notes)
    assert len(rects) == 2 and all(r[3] <= 700 for r in rects)          # both drawn above the wrench
    moved = [l for l in out.splitlines() if l.startswith("Dialogue:")][1].split(",", 9)
    assert int(moved[7]) > 465                             # climbed above the band: no face in a ✋ shot


RYZEN_OPEN = [7, 245, 711, 965]          # measured on ryzen-5500x3d-hands at 0.15-1.2 s: 0.55 of the frame


def test_a_sub_on_the_opening_close_up_is_said(monkeypatch):
    """ryzen-5500x3d-hands 2026-12-24: the sub sat on the box at 0-1 s, the only note was about later moments."""
    import clipjob
    import post_presenter as pp
    monkeypatch.setattr(pp, "product_boxes", lambda video, ref, times: ([RYZEN_OPEN if t < 1.6 else [269, 550, 492, 640] for t in times], None))
    notes = []
    out, rects = pb.clear_subs(NEXTOOL_ASS, ["s1.mp4"], [10.0], 0.25, "ref1.jpg", notes)
    said = [n for n in notes if "close-up" in n]
    assert len(said) == 1 and "at 0.2, 1.5 s" in said[0] and "55% of the frame" in said[0]
    assert clipjob.report_info({"notes": said}) == []                                 # the recipe's own opening: not a line for Fix
    # the second shot's sub keeps its own seconds when the first shot could not be measured
    monkeypatch.setattr(pp, "product_boxes", lambda video, ref, times: (None, "no hue") if video == "s1.mp4" else ([RYZEN_OPEN] * len(times), None))
    notes = []
    pb.clear_subs(NEXTOOL_ASS, ["s1.mp4", "s2.mp4"], [3.0, 8.0], 0.25, "ref1.jpg", notes)
    assert "at 3.1, 3.9, 4.8 s" in [n for n in notes if "close-up" in n][0]


def test_speech_segments_keep_real_words_and_drop_ambient():
    segs = [("你好，这个纸巾盒很可爱", 0.1), ("...", 0.05), ("ฮืม", 0.2), ("Thank you.", 0.9), ("hello there", 0.3)]
    assert pb.speech_segments(segs) == ["你好，这个纸巾盒很可爱", "hello there"]
    assert pb.speech_segments([]) == []


def test_with_margins_prefixes_a_smaller_sub():
    ass = "[Events]\nDialogue: 0,0:00:00.00,0:00:01.00,Sub,,0,0,0,,สวัสดี\n"
    out = pb.with_margins(ass, {1: (10, 20, 30, subclear_tag())})
    assert out.splitlines()[1] == "Dialogue: 0,0:00:00.00,0:00:01.00,Sub,,10,20,30,,{\\fscx75\\fscy75}สวัสดี"
    assert pb.with_margins(ass, {1: (10, 20, 30)}).splitlines()[1].endswith(",,สวัสดี")


def subclear_tag():
    import subclear
    return subclear.SMALL_TAG


def test_a_bed_that_cannot_be_checked_is_muted():
    """ugreen-n52-mount 12-23: built without faster-whisper, shipped with Flow's voice under the VO."""
    def broken(_):
        raise RuntimeError("No module named 'faster_whisper'")
    mute, note = pb.bed_verdict(["a.mp4"], broken)
    assert mute and note.startswith("Flow audio not checked for speech") and note.endswith("bed muted")
    assert pb.bed_verdict(["a.mp4"], lambda s: []) == (False, None)
    mute, note = pb.bed_verdict(["a.mp4"], lambda s: [("a.mp4", "th", "ยูกรีน")])
    assert mute and "had speech" in note


def test_the_speech_check_gets_its_own_whisper(monkeypatch):
    import subprocess, sys
    seen = []
    monkeypatch.setitem(sys.modules, "faster_whisper", None)              # import raises ImportError
    monkeypatch.setattr(pb.subprocess, "run", lambda cmd, **k: seen.append(cmd) or subprocess.CompletedProcess(
        cmd, 0, 'noise\n[["a.mp4", "th", "ยูกรีน"]]\n', ""))
    assert pb.checked_speech(["a.mp4"]) == [("a.mp4", "th", "ยูกรีน")]
    assert "faster-whisper" in seen[0] and seen[0][-2:] == ["--bed-speech", "a.mp4"]


def test_a_standing_recipe_job_is_cut_hard(tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("CLIPJOB_DIR", str(tmp_path)); monkeypatch.delenv("RECIPE_OK", raising=False)
    (tmp_path / "pura.json").write_text(json.dumps({"job": "pura", "board": {"recipe": "rc-8"}}))
    assert pb.job_recipe("/w/pura") == pb.job_recipe("/w/pura/post") == "rc-8" and pb.job_recipe("/w/zzz") is None
    assert pb.seam({}, "rc-8") == (0.04, "") and pb.seam({"xfade": 0.25}, None) == (0.25, "") and pb.seam({}, None) == (0.25, "")
    assert "hard cut" in pb.seam({"xfade": 0.25}, "rc-8")[1]


LONG_ASS = """[V4+ Styles]
Style: Sub,Itim,48,&H0066D1FF,&H0066D1FF,&H00203050,&H60203050,1,0,0,0,100,100,0,0,1,5,2.5,2,50,50,465,1
[Events]
Dialogue: 0,0:00:00.50,0:00:04.04,Sub,,0,0,0,,ขับรถแล้วมือถือหล่นบ่อย อาจเพราะที่วางเดิมไม่แน่น
Dialogue: 0,0:00:07.85,0:00:09.36,Sub,,0,0,0,,แปะมือเดียวจบเลยค่ะ
"""


def test_a_sentence_sub_is_boxed_as_the_rows_it_is_drawn_in(monkeypatch):
    import post_presenter as pp
    monkeypatch.setattr(pp, "product_boxes", lambda video, ref, times: ([None] * len(times), None))
    out, rects = pb.clear_subs(LONG_ASS, ["s1.mp4"], [10.0], 0.25, "ref1.jpg", [])
    rows = pb.dialogues(out)
    assert rows[0][3] == ["ขับรถแล้วมือถือหล่นบ่อย", "อาจเพราะที่วางเดิมไม่แน่น"] and len(rows[1][3]) == 1
    assert ",Sub,,0,0,0,,ขับรถ" in out                                            # stays in the band, the style's own margins
    assert rects[0][0] >= 50 and rects[0][2] <= 670 and sum(rects[0][::2]) == 720 and rects[0][3] - rects[0][1] == 108
    monkeypatch.setattr(pp, "product_boxes", lambda video, ref, times: ([[100, 650, 620, 900]] * len(times), None))
    out, rects = pb.clear_subs(LONG_ASS, ["s1.mp4"], [10.0], 0.25, "ref1.jpg", [])
    assert all(r[0] >= 60 and r[2] <= 580 and r[3] <= 660 for r in rects)          # moved: inside the safe box, off the product
