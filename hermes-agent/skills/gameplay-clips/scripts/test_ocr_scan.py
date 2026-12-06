"""ocr_scan.py: the per-hit edge-persistence verdict (pure part, synthetic frames, no OCR model)."""
import importlib.util
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ocr_scan", os.path.join(HERE, "ocr_scan.py"))
oc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oc)

W, H = 320, 120
BOX = (20, 40, 300, 80)


def scene(seed):
    """A busy picture that changes every frame (moving shot)."""
    rnd = random.Random(seed)
    im = Image.new("L", (W, H), 90)
    d = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d.ellipse((x, y, x + rnd.randrange(8, 30), y + rnd.randrange(8, 30)), fill=rnd.randrange(0, 255))
    return im


def with_caption(im):
    im = im.copy()
    d = ImageDraw.Draw(im)
    for k in range(10):                          # glyph-like strokes at a fixed place = a burned line
        x = 30 + k * 26
        d.rectangle((x, 50, x + 3, 70), fill=255)
        d.rectangle((x, 50, x + 14, 53), fill=255)
    return im


def test_burned_line_over_a_moving_shot_is_text():
    frames = [with_caption(scene(s)) for s in range(9)]
    p = oc.persistence(frames, BOX)
    assert p >= oc.PERSIST_TEXT and oc.verdict(p) == "TEXT"


def test_moving_scene_without_a_caption_is_not_text():
    frames = [scene(s) for s in range(9)]
    p = oc.persistence(frames, BOX)
    assert p < oc.PERSIST_SCENE and oc.verdict(p) == "MOVING"


def test_a_still_shot_reads_still_and_goes_to_the_sheet():
    """immziv-xbox-pad 2026-12-06: a static pad shot's buttons read TEXT and never reached the sheet read."""
    frames = [scene(1)] * 9                     # nothing moves: TEXT by persistence, but the whole frame is still
    p, still = oc.persistence(frames, BOX), oc.frame_still(frames)
    assert oc.verdict(p) == "TEXT" and still >= oc.STILL_FRAME and oc.verdict_in_shot(p, still) == "STILL"


def test_a_burned_line_over_a_moving_shot_stays_text_in_shot():
    frames = [with_caption(scene(s)) for s in range(9)]
    still = oc.frame_still(frames)
    assert still < oc.STILL_FRAME and oc.verdict_in_shot(oc.persistence(frames, BOX), still) == "TEXT"


def test_an_empty_box_cannot_be_judged_the_sheet_decides():
    frames = [Image.new("L", (W, H), 128)] * 5
    assert oc.persistence(frames, BOX) is None and oc.verdict(None) == "BORDER"


def test_a_caption_that_fades_in_counts_only_where_it_is_up():
    # freeclip RS 9.6: the line was up in 6 of 9 frames; 80 % of ALL frames zeroed it
    blank = [scene(s) for s in range(3)]
    for im in blank:
        ImageDraw.Draw(im).rectangle(BOX, fill=90)                  # nothing in the box yet
    frames = blank + [with_caption(scene(s)) for s in range(3, 9)]
    assert oc.verdict(oc.persistence(frames, BOX)) == "TEXT"


def test_box_and_probe_times():
    assert oc.box_of([[984, 993], [1308, 997], [1308, 1027], [984, 1022]]) == (980, 989, 1312, 1031)
    assert oc.box_of([[2, 3], [9, 3], [9, 8], [2, 8]]) == (0, 0, 13, 12)
    ts = oc.probe_times(5.1, 4.6, 11.4, dur=20.0)
    assert len(ts) == oc.PERSIST_N and ts[0] == 4.6 and ts[-1] == 5.6
    assert oc.probe_times(0.2, 0, 3, dur=20.0)[0] == 0.075          # never before 0
    assert max(oc.probe_times(19.9, 19, 20, dur=20.0)) <= 20.0      # never past the end


def test_verdict_bands_match_the_calibration():
    assert oc.verdict(0.671) == "TEXT" and oc.verdict(0.818) == "TEXT"     # the Thai legal line, moving shots
    assert oc.verdict(0.0) == "MOVING"                                      # the big '96' scene reads
    assert oc.verdict(0.446) == "BORDER"                                    # the line over a still shot
