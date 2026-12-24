"""Unit tests for autogfx.py's layout maths (numpy only: no ffmpeg, no OpenCV).

Run: uv run --with pytest --with numpy pytest -q hermes-agent/skills/shopee-clip/scripts/test_autogfx.py
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("autogfx", os.path.join(HERE, "autogfx.py"))
ag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ag)

FACE = [250, 300, 470, 560]


def wall(free):
    """A 180x320 busy mask that is busy everywhere except the rect `free` (720x1280 px coords)."""
    m = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    m[free[1] // ag.S:free[3] // ag.S, free[0] // ag.S:free[2] // ag.S] = 0
    return m


def test_hook_card_stays_inside_the_wall_with_its_slide_and_border():
    c = ag.hook_fit([500, 260, 720, 640], aspect=0.55)
    w = 0.55 * c["h"] + 42
    assert c["x"] - w / 2 >= 500 and c["x"] + w / 2 <= 715
    top = c["y"] - (c["h"] + 42) / 2
    assert top - 6 >= 260 and top + c["h"] + 42 + 46 <= 640
    assert ag.hook_fit([600, 260, 720, 640], aspect=1.0) is None        # 115 px of wall: the width binds
    assert ag.hook_fit(None, 0.55) is None


def test_hook_takes_the_last_window_that_still_fits():
    big, small = [480, 260, 720, 640], [640, 260, 720, 640]
    probes = [{"window": [0, 1.4], "empty_left": None, "empty_right": big},
              {"window": [0, 2.0], "empty_left": None, "empty_right": big},
              {"window": [0, 2.5], "empty_left": None, "empty_right": small},
              {"window": [0, 3.0], "empty_left": None, "empty_right": big}]     # after a miss nothing counts
    dur, card = ag.pick_hook(probes, 0.55)
    assert dur == 2.0 and card["h"] >= ag.HOOK_MIN_H
    assert ag.pick_hook(probes[2:], 0.55) is None


def test_windows_keep_clear_of_the_seam_and_the_end():
    wins = ag.scene_windows({"v_dur": 15.83, "scenes": [{"global_start": 0.0}, {"global_start": 7.79}]})
    assert [w[0] for w in wins] == [0, 0, 0, 1, 1, 1]
    assert wins[2][2] <= 7.49 and wins[3][1] >= 8.09 and wins[-1][2] <= 15.33
    assert all(c1 - c0 <= ag.CHUNK + 0.01 for _, c0, c1 in wins)


def test_sticker_goes_on_free_wall_and_never_on_the_face():
    spot = ag.free_spot(wall([480, 280, 720, 480]), [ag.pad(FACE, 30)], FACE)
    assert 528 <= spot[0] <= 672 and 328 <= spot[1] <= 432
    assert ag.free_spot(wall([0, 0, 0, 0]), [ag.pad(FACE, 30)], FACE) is None       # a real room: no wall at all
    x, y = ag.side_spot([100, 300, 320, 560])                                       # then: the roomier side
    assert x > 320 and ag.ZONE[1] <= y <= ag.ZONE[3]


def test_plan_has_an_avoid_per_window_and_no_cta_arrow_at_the_end():
    wins = [{"scene": 0, "t0": 0.1, "t1": 2.5, "face": FACE, "busy": wall([480, 280, 720, 680])},
            {"scene": 0, "t0": 2.5, "t1": 5.0, "face": None, "busy": wall([480, 280, 720, 680])},
            {"scene": 1, "t0": 8.1, "t1": 10.5, "face": FACE, "busy": wall([0, 0, 0, 0])},      # product fills it
            {"scene": 1, "t0": 10.5, "t1": 15.3, "face": FACE, "busy": wall([0, 440, 200, 700])}]
    plan, skipped = ag.plan_gfx(wins)
    assert any("8.1-10.5s: no free wall" in s for s in skipped) and len(plan["stickers"]) == 3
    assert len(plan["avoid"]) == 4 and plan["avoid"][1]["rect"] == plan["avoid"][0]["rect"]   # inherited box
    assert any("no face" in s for s in skipped)
    assert all(st["kind"] != "arrow" for st in plan["stickers"])          # Fix 2026-12-04: no link CTA
    for st in plan["stickers"]:
        r = (st["x"] - 28, st["y"] - 28, st["x"] + 28, st["y"] + 28)
        for av in plan["avoid"]:
            assert not (st["start"] < av["end"] and av["start"] < st["end"] and ag.overlap(r, av["rect"]))
    assert all("busy" not in str(plan) and "_face" not in w for w in wins)


def test_a_sticker_keeps_off_the_hook_card_while_it_shows():
    wins = [{"scene": 0, "t0": 0.1, "t1": 2.5, "face": FACE, "busy": wall([480, 280, 720, 680])},
            {"scene": 0, "t0": 2.5, "t1": 5.0, "face": FACE, "busy": wall([480, 280, 720, 680])},
            {"scene": 0, "t0": 5.0, "t1": 7.5, "face": FACE, "busy": wall([480, 280, 720, 680])}]
    hook = {"end": 2.4, "rect": [480, 280, 720, 520]}
    plan, _ = ag.plan_gfx(wins, hook)
    first = plan["stickers"][0]
    assert not ag.overlap((first["x"] - 28, first["y"] - 28, first["x"] + 28, first["y"] + 28), hook["rect"])


def test_nothing_measured_free_means_no_sticker_and_a_warning():
    wins = [{"scene": 0, "t0": 0.1, "t1": 2.5, "face": FACE, "busy": wall([0, 0, 0, 0])},
            {"scene": 0, "t0": 2.5, "t1": 5.0, "face": FACE, "busy": wall([0, 0, 0, 0])}]
    plan, skipped = ag.plan_gfx(wins)
    assert plan["stickers"] == [] and "NO sticker on free wall" in skipped[-1]
    plan, _ = ag.plan_gfx([{"scene": 0, "t0": 0.1, "t1": 2.5, "face": [100, 300, 320, 560], "busy": None}])
    assert plan["stickers"][0]["x"] > 360                               # unmeasured: beside the face



def test_no_free_spot_forces_one_sticker_over_the_frame_never_on_the_face():
    # advice-aira-5060ti 2026-12-15: the product filled the frame, the plan came back empty and the job waited 5 h
    # on a question; Fix: overlap is fine in that case, do not ask
    face = [200, 280, 520, 620]
    wins = [{"scene": 0, "t0": 0.1, "t1": 2.5, "face": face, "busy": wall([0, 0, 0, 0])},
            {"scene": 0, "t0": 2.5, "t1": 6.0, "face": face, "busy": wall([0, 0, 0, 0])}]
    st, note = ag.forced_sticker(wins)
    assert st["forced"] and "FORCED sticker" in note and "do not ask" in note
    assert 2.5 <= st["start"] < st["end"] <= 6.0                       # the longest window
    r = (st["x"] - 28, st["y"] - 28, st["x"] + 28, st["y"] + 28)
    assert not ag.overlap(r, ag.pad(face, 30)) and not ag.overlap(r, ag.RAIL)
    assert st["y"] == ag.ZONE[1] + 10                                   # top rows first
    hook = {"end": 9.0, "rect": [0, 0, 720, 400]}
    st2, _ = ag.forced_sticker(wins, hook)
    assert st2["y"] - 28 >= 400                                         # off the hook card
    assert ag.forced_sticker([]) == (None, "forced sticker: no window")
    big = [{"scene": 0, "t0": 0, "t1": 3, "face": [0, 0, 720, 1280], "busy": None}]
    st3, note3 = ag.forced_sticker(big)
    assert st3 and "check the frame" in note3                           # a face over everything: still one, flagged

# ---- board-named beats / elements (huawei-watchfit5 2026-11-23: 73 min of hand geometry)
def test_parse_span_and_spread():
    assert ag.parse_span("4.4-6.4:product") == (4.4, 6.4, "product")
    assert ag.parse_span("4.4-6.4", "auto") == (4.4, 6.4, "auto")
    (c, far) = ag.spread([(100, 100), (110, 100), (100, 120)])
    assert c == (100, 100) and round(far) == 20
    try:
        ag.parse_span("6-4")
        assert False
    except ValueError:
        pass


def test_image_fits_on_free_wall_first():
    fit = ag.fit_image(wall([440, 262, 720, 700]), FACE, 1.0, [ag.RAIL])
    h, cx, cy, how = fit
    r = ag.image_rect(cx, cy, h, 1.0)
    assert how == "free wall" and r[0] >= 440 and r[3] <= ag.SUB_TOP and r[1] >= ag.PILL_BOTTOM
    assert not ag.overlap(r, ag.RAIL)


def test_image_goes_beside_the_face_in_a_busy_room():
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    h, cx, cy, how = ag.fit_image(busy, FACE, 1.0, [ag.RAIL])
    r = ag.image_rect(cx, cy, h, 1.0)
    assert how == "beside face" and h >= 110
    assert not ag.overlap(r, ag.pad(FACE, 20)) and not ag.overlap(r, [FACE[0] - 20, FACE[1], FACE[2] + 20, ag.H])
    assert r[3] <= ag.SUB_TOP


def test_no_room_means_no_sticker():
    face = [60, 300, 660, 640]                     # a close-up: the face fills the band
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    assert ag.fit_image(busy, face, 1.0, [ag.RAIL]) is None
    entry, note = ag.place_product_sticker([{"t0": 11.1, "t1": 13.7, "face": face, "busy": busy}],
                                           "ref.jpg", 1.0, 11.0, 20.0)
    assert entry is None and "left out" in note


def test_product_sticker_picks_the_window_where_it_is_biggest():
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    wins = [{"t0": 11.1, "t1": 13.7, "face": [60, 300, 660, 640], "busy": busy},
            {"t0": 13.7, "t1": 16.3, "face": FACE, "busy": busy},
            {"t0": 2.0, "t1": 4.6, "face": [500, 300, 700, 500], "busy": busy}]       # outside --sticker-at
    entry, note = ag.place_product_sticker(wins, "ref.jpg", 1.0, 11.0, 20.0)
    assert entry["start"] == 13.9 and entry["end"] == 16.3 and entry["w_est"] == entry["h"]


def rect_fn(text, size, y):
    w = len(text) * size * 0.5
    return (360 - w / 2, y, 360 + w / 2, y + size * 1.3 + 12)


def test_headline_clears_face_pill_and_sub_bands():
    faces = [(8.0, 10.5, [200, 150, 540, 580])]
    entry, note = ag.place_headline("No Phone", 8.5, 10.4, faces, [[8.0, 9.0, "x"]], [[8.4, 10.0, "s"]], rect_fn)
    r = rect_fn(entry["text"], entry["size"], entry["y"])
    assert not ag.overlap(r, faces[0][2]) and r[1] >= 262 and r[3] <= 700


def test_headline_left_out_when_nothing_fits():
    faces = [(0, 5, [80, 192, 592, 832])]
    entry, note = ag.place_headline("No Phone", 1, 3, faces, [], [], rect_fn)
    assert entry is None and "left out" in note


def test_headline_avoids_a_placed_sticker():
    taken = [(8.0, 11.0, (80, 192, 592, 400))]
    entry, _ = ag.place_headline("No Phone", 8.5, 10.4, [], [], [], rect_fn, taken)
    assert entry["y"] >= 400


def test_knit_read_as_a_face_gives_no_beside_face_spot():
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    assert not ag.plausible_face([300, 992, 460, 1157])
    assert ag.fit_image(busy, [300, 992, 460, 1157], 1.0, [ag.RAIL]) is None


def test_cut_out_stays_off_the_product_on_screen():
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    free = ag.fit_image(busy, FACE, 1.0, [ag.RAIL])
    r = ag.image_rect(free[1], free[2], free[0], 1.0)
    prod = [int(r[0]), int(r[1]), int(r[2]), int(r[3])]           # the product sits exactly there
    again = ag.fit_image(busy, FACE, 1.0, [ag.RAIL, prod])
    assert again is None or not ag.overlap(ag.image_rect(again[1], again[2], again[0], 1.0), prod)


def _gl():
    spec = importlib.util.spec_from_file_location("graphics_layer", os.path.join(HERE, "graphics_layer.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_cta_handed_over_by_post_must_be_in_the_plan():
    gl = _gl()
    report = {"pills": [], "subs": [], "headlines": [{"text": "Link below!", "start": 7.6, "end": 9.8}]}
    probs = list(gl.layout_check({"headlines": []}, report, gl.FONTS))
    assert any("handed 'Link below!'" in p for p in probs)
    plan = {"headlines": [{"text": "Link below!", "start": 7.6, "end": 9.8, "y": 400, "style": "pop", "size": 52}]}
    assert not any("handed" in p for p in gl.layout_check(plan, report, gl.FONTS))


def test_headline_avoids_the_held_product_and_a_moved_sub():
    """decker-cordless-drill 2026-11-27: '2 BATTERIES' went across the drill in his hand."""
    held = [(5.0, 7.0, (60, 192, 660, 520))]
    entry, _ = ag.place_headline("2 BATTERIES", 5.1, 6.4, [], [], [], rect_fn, (), held)
    assert entry["y"] >= 520
    subs, moved = [[5.0, 6.5, "s"]], [[60, 520, 580, 650]]          # the sub sits higher than the band
    entry, _ = ag.place_headline("2 BATTERIES", 5.1, 6.4, [], [], subs, rect_fn, (), held, moved)
    r = rect_fn("2 BATTERIES", entry["size"], entry["y"])
    assert not ag.overlap(r, moved[0]) and not ag.overlap(r, held[0][2])


def test_the_cut_out_stays_off_a_sub_moved_up_off_the_product():
    free = np.zeros((ag.H // ag.S, ag.W // ag.S), np.uint8)
    wins = [{"t0": 0.0, "t1": 2.6, "face": None, "busy": free}]
    assert ag.place_product_sticker(wins, "ref.jpg", 1.0, 0.0, 2.6)[0]
    sub = [(0.5, 2.0, (0, 262, ag.W, 700))]                      # a sub between chin and product filling the zone
    assert ag.place_product_sticker(wins, "ref.jpg", 1.0, 0.0, 2.6, None, sub)[0] is None


def _hsv_frame(w, h, bg=(0, 0, 200)):
    import cv2
    hsv = np.zeros((h, w, 3), np.uint8); hsv[:] = bg
    return hsv, lambda img: cv2.cvtColor(img, cv2.COLOR_HSV2BGR)


def test_hue_box_finds_a_muted_product_and_all_its_parts():
    import pytest
    pytest.importorskip("cv2")
    ref, bgr = _hsv_frame(300, 400)
    ref[60:340, 60:240] = (97, 190, 200)                      # the ad's vivid teal drill
    md = ag.hue_model(bgr(ref))
    assert md["hue"] in range(94, 101) and md["sat"] == ag.HUE_SAT
    frame, bgr = _hsv_frame(ag.W, ag.H, (20, 40, 170))        # beige room
    frame[150:420, 250:470] = (10, 120, 200)                  # skin
    frame[400:560, 100:260] = (97, 85, 110)                   # the drill on video: muted, darker
    frame[640:700, 130:250] = (97, 85, 110)                   # its battery accent, held lower
    box = ag.product_box(bgr(frame), md)
    assert box[0] <= 100 and box[1] <= 400 and box[2] >= 260 and box[3] >= 700
    assert box[2] < 470                                        # the face is not part of it


def test_a_skin_like_product_hue_does_not_match_an_orange_vest():
    import pytest
    pytest.importorskip("cv2")
    ref, bgr = _hsv_frame(300, 400)
    ref[60:340, 60:240] = (2, 220, 200)                       # red handle
    md = ag.hue_model(bgr(ref))
    assert md["tol"] == ag.HUE_TOL_SKIN and md["sat"] == ag.HUE_SAT_SKIN
    frame, bgr = _hsv_frame(ag.W, ag.H)
    frame[500:1000, 150:570] = (14, 230, 240)                 # hi-vis orange vest
    assert ag.product_box(bgr(frame), md) is None
    frame[300:600, 60:120] = (2, 220, 200)                    # the red handle in his hand
    box = ag.product_box(bgr(frame), md)
    assert box and box[2] < 200


def test_a_black_product_has_no_hue_model():
    import pytest
    pytest.importorskip("cv2")
    ref, bgr = _hsv_frame(300, 400)
    ref[60:340, 60:240] = (0, 0, 30)                          # black screwdriver
    ref[100:110, 100:110] = (12, 220, 230)                    # a tiny orange button
    assert ag.hue_model(bgr(ref)) is None


def test_vision_boxes_answer_is_parsed_into_pixel_boxes():
    """2026-11-30: a ref with no hue (deli cable, onikuma case, socket12 case) is located by one vision call."""
    ans = '```json\n{"1": [168, 343, 517, 642], "2": null, "3": [0, 0, 1000, 1000], "4": [500, 500, 501, 900], "5": "x"}\n```'
    b = ag.parse_vision_boxes(ans, 6)
    assert b[0] == [int(168 * 0.72), int(343 * 1.28), int(517 * 0.72), int(642 * 1.28)]
    assert b[1] is None and b[2] == [0, 0, 720, 1280] and b[3] is None and b[4] is None and b[5] is None
    assert ag.parse_vision_boxes("I cannot see it", 2) == [None, None]


def test_vision_boxes_batches_frames_and_counts_calls(monkeypatch, tmp_path):
    cv2 = __import__("pytest").importorskip("cv2")
    ref = tmp_path / "ref.jpg"
    cv2.imwrite(str(ref), np.zeros((40, 40, 3), np.uint8))
    asked = []

    def call(ref_img, frames):
        asked.append(len(frames))
        return "{" + ", ".join(f'"{i}": [100, 100, 300, 300]' for i in range(1, len(frames) + 1)) + "}"
    monkeypatch.setattr(ag, "VISION_BATCH", 4)
    boxes, calls, _ = ag.vision_boxes("v.mp4", str(ref), [0.5 * k for k in range(9)],
                                      grab=lambda v, t: np.zeros((1280, 720, 3), np.uint8), call=call)
    assert asked == [4, 4, 1] and calls == 3 and len(boxes) == 9 and boxes[0] == [72, 128, 216, 384]


def test_a_small_colour_accent_is_not_a_hue_model():
    """deli-alcohol 2026-11-30: a silver breathalyzer whose only colour is its yellow LCD (9 % of the ref) got a
    yellow hue model, the locator boxed the warm lamps behind her, and the sub sat on the device she held up.
    An accent that small goes to the vision locator instead."""
    import pytest
    pytest.importorskip("cv2")
    ref, bgr = _hsv_frame(300, 400)
    ref[60:340, 100:200] = (0, 0, 170)                        # silver body
    ref[150:180, 110:190] = (30, 200, 230)                    # yellow LCD, ~9 % of the foreground
    assert ag.hue_model(bgr(ref)) is None
    ref[60:340, 100:200] = (30, 200, 230)                     # the same device all yellow: located by hue
    assert ag.hue_model(bgr(ref))["hue"] in range(26, 35)


def test_a_tall_thin_product_sticker_gets_more_height():
    """moleculogy-oil 2026-12-02: a bottle (w/h 0.21 once cropped to itself) capped at 220 px is a 46 px sliver."""
    busy = np.ones((ag.H // ag.S, ag.W // ag.S), np.uint8)
    wins = [{"t0": 7.1, "t1": 9.7, "face": FACE, "busy": busy}]
    thin, _ = ag.place_product_sticker(wins, "ref1.jpg", 0.21, 7.0, 10.0)
    square, _ = ag.place_product_sticker(wins, "ref1.jpg", 1.0, 7.0, 10.0)
    assert thin["h"] > 220 >= square["h"] and thin["w_est"] == round(0.21 * thin["h"])
    r = ag.image_rect(thin["x"], thin["y"], thin["h"], 0.21)
    assert r[1] >= ag.PILL_BOTTOM and r[3] <= ag.SUB_TOP and not ag.overlap(r, ag.pad(FACE, 20))


def test_a_headline_that_repeats_the_sub_under_it_is_named():
    # clip-coppexton-disc 2026-12-07: headline `ตัดเนียนไม่แตก` over the sub saying the same words
    gl = _gl()
    report = {"pills": [], "subs": [[5.26, 8.13, "ตัดเนียนไม่แตก\nกินเนื้อเหล็กได้"]]}
    echo = {"headlines": [{"text": "ตัดเนียน\\Nไม่แตก", "start": 5.4, "end": 7.0, "y": 400}]}
    assert any("repeats the sub" in p for p in gl.echo_problems(echo, report))
    later = {"headlines": [{"text": "ตัดเนียนไม่แตก", "start": 8.5, "end": 9.5, "y": 400}]}
    other = {"headlines": [{"text": "ใบไม่บิ่น", "start": 5.4, "end": 7.0, "y": 400}]}
    assert list(gl.echo_problems(later, report)) == [] and list(gl.echo_problems(other, report)) == []
    assert list(gl.echo_problems(echo, None)) == []


def test_face_items_cover_every_element_but_the_watermark_cover():
    gl = _gl()
    plan = {"headlines": [{"text": "ใช้ได้หลายงาน", "start": 7.15, "end": 7.9, "y": 431, "size": 58}],
            "callouts": [{"label": "Soft Tip", "tx": 420, "ty": 520, "lx": 200, "ly": 380, "start": 3, "end": 5}],
            "badges": [{"n": 1, "x": 120, "y": 300, "start": 3, "end": 5}],
            "image_stickers": [{"image": "a/ref1.jpg", "cut": "flood", "x": 642, "y": 458, "h": 150, "w_est": 94,
                                "start": 4.96, "end": 7.09}],
            "endcard": {"image": "p.jpg", "start": 17, "end": 19, "y": 330, "w": 380, "x": 360},
            "cover": {"x": 650, "y": 1190}}
    names = [n for n, *_ in gl.face_items(plan, gl.FONTS)]
    assert names == ["headline 'ใช้ได้หลายงาน'", "callout 'Soft Tip'", "badge 1", "image sticker 'ref1.jpg'", "endcard"]


def test_headline_keeps_off_her_chin_and_neck():
    """hyundai-hand-saw 2026-12-08: a close-up face box y 180-491, the sub band from 687 - the headline landed at
    y 502 right under the chin. The chest between the neck and the sub band still holds it."""
    faces = [(0.1, 2.45, [243, 180, 502, 491]), (2.45, 4.8, [240, 175, 510, 493])]
    subs, rects = [[0.13, 2.63, "s"]], [[127, 687, 513, 815]]
    entry, note = ag.place_headline("SK5 BLADE", 1.5, 2.6, faces, [], subs, rect_fn, sub_rects=rects)
    r = rect_fn("SK5 BLADE", entry["size"], entry["y"])
    assert not any(ag.overlap(r, ag.neck(f[2])) for f in faces) and r[3] <= 687 and "chin" not in note


def test_no_room_below_the_neck_falls_back_under_the_chin_with_a_note():
    faces = [(0, 5, [200, 180, 520, 560])]                    # neck zone to y 656: nothing fits above the subs
    subs, rects = [[0, 5, "s"]], [[100, 660, 560, 815]]
    entry, note = ag.place_headline("EASY GRIP", 1, 3, faces, [], subs, rect_fn, sub_rects=rects)
    assert entry is not None and "under the chin" in note


def test_a_held_product_box_from_the_frame_top_is_a_leaked_hue():
    """zentor-toolbag 2026-12-12: every hue box was [0, 0, ~620, ~900] (the backdrop matched the bag), 0.45-0.71 of
    the frame, so post_presenter read a close-up and moved no sub; vision boxed the bag at 72-547 x 473-1062."""
    leak = [[0, 0, 619, 886], [0, 0, 644, 1014], None, [0, 0, 465, 889], [72, 473, 547, 1062]]
    assert ag.hue_leaked(leak)
    assert not ag.hue_leaked([[63, 609, 633, 1143], [74, 758, 695, 1264], [0, 0, 300, 300]])   # 1 of 3
    assert not ag.hue_leaked([None, None]) and not ag.hue_leaked([])
    yoole = [[0, 312, 720, 1207]] * 9 + [[180, 420, 520, 900]]                       # 2026-12-24: the ad card's hue, edge to edge
    assert ag.hue_leaked(yoole) and not ag.hue_leaked([[0, 400, 600, 900], [90, 400, 720, 900]])


def test_boxes_held_falls_back_to_vision_on_a_leak(monkeypatch):
    import argparse
    import sys
    import types
    monkeypatch.setitem(sys.modules, "cv2", types.SimpleNamespace(imread=lambda p: None))
    monkeypatch.setattr(ag, "hue_model", lambda img: {"hue": 10})
    monkeypatch.setattr(ag, "lp", lambda: types.SimpleNamespace(frame=lambda v, t: None))
    monkeypatch.setattr(ag, "product_box", lambda img, md: [0, 0, 620, 900])
    monkeypatch.setattr(ag, "vision_boxes", lambda v, r, ts: ([[72, 473, 547, 1062]] * len(ts), 1, 9.4))
    monkeypatch.delenv("NO_VISION_BOXES", raising=False)
    a = argparse.Namespace(video="v.mp4", product="r.jpg", at="0.5,1.5", held=True)
    d = ag.cmd_boxes(a)
    assert d["how"] == "vision" and "backdrop" in d["why"] and d["boxes"][0][1] == [72, 473, 547, 1062]
    monkeypatch.setattr(ag, "vision_boxes", lambda *k: (_ for _ in ()).throw(OSError("no key")))
    d = ag.cmd_boxes(a)                                         # the backdrop's boxes are no answer: "not checked", said why
    assert d["model"] is None and "vision fallback failed" in d["why"]
    a.held = False                                              # ✋ / 📦 / scalecheck: hue boxes as before
    assert "how" not in ag.cmd_boxes(a) and ag.cmd_boxes(a)["boxes"][0][1] == [0, 0, 620, 900]


def test_an_ad_card_is_never_read_by_its_hue(monkeypatch, tmp_path):
    import argparse
    import json
    import sys
    import types
    monkeypatch.setitem(sys.modules, "cv2", types.SimpleNamespace(imread=lambda p: None))
    monkeypatch.setattr(ag, "hue_model", lambda img: {"hue": 25})
    monkeypatch.setattr(ag, "lp", lambda: types.SimpleNamespace(frame=lambda v, t: None))
    monkeypatch.setattr(ag, "product_box", lambda img, md: [10, 10, 50, 50])
    monkeypatch.setattr(ag, "vision_boxes", lambda v, r, ts: ([[1, 2, 3, 4]] * len(ts), 1, 9.4))
    monkeypatch.delenv("NO_VISION_BOXES", raising=False)
    monkeypatch.setenv("CLIPJOB_DIR", str(tmp_path))
    ref = tmp_path / "ref1.jpg"
    (tmp_path / "pacing.json").write_text("[1]")
    a = argparse.Namespace(video="v.mp4", product=str(ref), at="0.5", held=True)
    for verdict, how in (("card", "vision"), ("clean", None)):
        (tmp_path / "y-1.json").write_text(json.dumps({"photo": {"file": str(ref), "verdict": verdict}}))
        assert ag.cmd_boxes(a).get("how") == how


def test_an_opencv_without_the_face_cascade_names_the_pin(monkeypatch):
    """12-15: opencv 5 has no CascadeClassifier; the bare traceback was noted as 'autogfx cannot run on a 📦 clip'."""
    import sys
    import types

    import pytest
    monkeypatch.setitem(sys.modules, "cv2", types.ModuleType("cv2"))
    s = importlib.util.spec_from_file_location("layout_probe_nocascade", os.path.join(HERE, "layout_probe.py"))
    lp = importlib.util.module_from_spec(s)
    s.loader.exec_module(lp)
    with pytest.raises(SystemExit, match="opencv-python-headless<4.11"):
        lp.faces(np.zeros((8, 8, 3), np.uint8))


def test_a_ref_with_no_hue_gets_vision_boxes_and_the_headline_stays_off_the_tool(monkeypatch, tmp_path):
    """hyundai-adjwrench 12-17 / -hammer 12-16: a silver tool = no hue = no product box, so "Adjustable Wrench" went
    under his chin, across the wrench in his hand, and the notes called it skipped. Vision finds the tool now, the
    headline is placed off it (or left out) and gfx.json carries the boxes for graphics_layer --check."""
    import json
    import sys
    import types
    monkeypatch.setitem(sys.modules, "cv2", types.SimpleNamespace(imread=lambda p: None))
    monkeypatch.setattr(ag, "hue_model", lambda img: None)
    free = np.zeros((ag.H // ag.S, ag.W // ag.S), np.uint8)
    monkeypatch.setattr(ag, "lp", lambda: types.SimpleNamespace(probe=lambda v, t0, t1, st: {"busy": free, "face": None},
                                                                frame=lambda v, t: None))
    monkeypatch.setattr(ag, "detail_mask", lambda img: free)
    tool = [160, 380, 560, 900]
    asked = []
    monkeypatch.setattr(ag, "vision_boxes", lambda v, r, ts: asked.append(ts) or ([tool] * len(ts), 1, 3.0))
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"scenes": [{"global_start": 0}], "v_dur": 3.0, "pills": [], "subs": []}))
    a = types.SimpleNamespace(report=str(report), product="ref1.jpg", product_sticker=None, video="out.mp4", fx1=None,
                              headline=["Adjustable Wrench@0.2-2.0"], sticker_at=None, sticker_cut=None)
    plan, skipped = ag.cmd_gfx(a)
    assert asked and any("vision read" in n for n in skipped)
    assert plan["product_boxes"] and plan["product_boxes"][0]["rect"] == tool
    for h in plan.get("headlines", []):
        assert not ag.overlap(ag.graphics_layer().text_rect(h["text"], h["size"], 360, h["y"]), tool)
    gl = _gl()
    on_tool = {**plan, "headlines": [{"text": "Adjustable Wrench", "start": 0.2, "end": 2.0, "y": 512, "size": 58}]}
    assert any("sits on the product" in p for p in gl.product_problems(on_tool, gl.FONTS))
    assert list(gl.product_problems(plan, gl.FONTS)) == []
    monkeypatch.setenv("NO_VISION_BOXES", "1"); asked.clear()
    plan, _ = ag.cmd_gfx(a)
    assert not asked and "product_boxes" not in plan


def test_a_hue_that_covers_part_of_the_tool_gets_vision_too(monkeypatch, tmp_path):
    """12-17 replay: the adjwrench (hue share 0.23) and hammer (0.39) refs DO have a hue, so the no-hue vision read
    never ran on the two jobs it was written for; the hue boxed the blue grip in 20/20 and 14/15 frames and the
    headline sat on the silver head. A hue under half the ref, or boxes in under half the frames = vision too."""
    import json
    import sys
    import types
    monkeypatch.setitem(sys.modules, "cv2", types.SimpleNamespace(imread=lambda p: None))
    monkeypatch.setattr(ag, "hue_model", lambda img: {"hue": 15, "share": 0.6})
    free = np.zeros((ag.H // ag.S, ag.W // ag.S), np.uint8)
    n = iter(range(100))
    monkeypatch.setattr(ag, "lp", lambda: types.SimpleNamespace(probe=lambda v, t0, t1, st: {"busy": free, "face": None},
                                                                frame=lambda v, t: next(n)))
    monkeypatch.setattr(ag, "detail_mask", lambda img: free)
    handle, tool = [300, 700, 380, 800], [160, 380, 560, 900]
    asked = []
    monkeypatch.setattr(ag, "vision_boxes", lambda v, r, ts: asked.append(ts) or ([tool] * len(ts), 1, 3.0))
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"scenes": [{"global_start": 0}], "v_dur": 3.0, "pills": [], "subs": []}))
    a = types.SimpleNamespace(report=str(report), product="ref1.jpg", product_sticker=None, video="out.mp4", fx1=None,
                              headline=["Hammer@0.2-2.0"], sticker_at=None, sticker_cut=None)
    monkeypatch.setattr(ag, "product_box", lambda img, md: handle if img % 5 == 0 else None)     # 1 frame in 5
    plan, skipped = ag.cmd_gfx(a)
    assert asked and any("hue found it in 1/5 frames" in s for s in skipped)
    rects = [b["rect"] for b in plan["product_boxes"]]
    assert handle in rects and tool in rects
    asked.clear()
    monkeypatch.setattr(ag, "product_box", lambda img, md: handle)                                # every frame
    plan, skipped = ag.cmd_gfx(a)
    assert not asked and not any("vision" in s for s in skipped)
    monkeypatch.setattr(ag, "hue_model", lambda img: {"hue": 101, "sat": 45, "share": 0.23})       # adjwrench
    plan, skipped = ag.cmd_gfx(a)
    assert asked and any("the hue is 23% of the ref" in s for s in skipped)
    assert tool in [b["rect"] for b in plan["product_boxes"]]
