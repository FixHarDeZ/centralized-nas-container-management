"""cutout_png cut modes + the graphics_layer / autogfx gates that make every image sticker name its cut.

sth-ps5 (2026-12-01): the flood-fill meant for a product on white ate the white PS5 header of the case
cover, so the sticker looked torn at the top."""
import json
import os
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import autogfx as ag  # noqa: E402
import presenter_fx as pfx  # noqa: E402

M = 7 + 14   # cutout_png's canvas margin (outline + 14)


def case_cover(path):
    """A PS5-style case crop: white header band touching the top edge, artwork below, blue side rims."""
    a = np.zeros((380, 300, 3), np.uint8)
    a[:] = (200, 80, 40)                 # orange artwork
    a[:60] = (255, 255, 255)             # white PS5 header, flush with the crop's top edge
    a[:, :4] = a[:, -4:] = (30, 90, 220)  # blue plastic rim on the sides only
    Image.fromarray(a).save(path)


def product_on_white(path):
    a = np.full((300, 300, 3), 255, np.uint8)
    a[80:220, 100:200] = (40, 120, 200)  # the product, white all around it
    Image.fromarray(a).save(path)


def alpha_of(png):
    return np.array(Image.open(png))[..., 3]


def test_flood_eats_the_white_header_of_a_case(tmp_path):
    src, out = tmp_path / "cover.jpg", tmp_path / "s.png"
    case_cover(src)
    pfx.cutout_png(str(src), str(out), 240, cut="flood")
    a = alpha_of(out)[M:-M, M:-M]                # the blue rims run full height, so the box keeps the header rows
    assert (a[:30, 20:-20] < 128).mean() > 0.8   # the header is gone: the defect rect fixes


def test_rect_keeps_the_whole_case(tmp_path):
    src, out = tmp_path / "cover.jpg", tmp_path / "s.png"
    case_cover(src)
    w, h = pfx.cutout_png(str(src), str(out), 240, cut="rect")
    a = alpha_of(out)
    assert (w, h) == (int(300 * 240 / 380) + 2 * M, 240 + 2 * M)
    inner = a[M + 8:-M - 8, M + 8:-M - 8]
    assert inner.min() == 255                   # nothing inside the case is transparent
    rgb = np.array(Image.open(out))[..., :3]
    assert rgb[M + 20, M + 80].min() > 240      # the header is still white
    assert a[2, 2] < 255                        # the outline + rounded corner leave the canvas corner clear


def test_flood_still_cuts_a_product_out_of_white(tmp_path):
    src, out = tmp_path / "p.jpg", tmp_path / "s.png"
    product_on_white(src)
    w, h = pfx.cutout_png(str(src), str(out), 240, cut="flood")
    a = alpha_of(out)
    assert h - 2 * M == 240 and abs((w - 2 * M) / 240 - 100 / 140) < 0.04   # cropped to the product, h = its height
    assert a[h // 2, w // 2] == 255 and a[2, 2] == 0


@pytest.mark.parametrize("cut", ["flood", "rect"])
def test_a_png_cut_out_keeps_its_own_alpha(tmp_path, cut):
    src, out = tmp_path / "p.png", tmp_path / "s.png"
    a = np.zeros((300, 300, 4), np.uint8)       # transparent, black underneath (honor-600-gp product_cut.png)
    a[80:220, 100:200] = (40, 120, 200, 255)
    Image.fromarray(a, "RGBA").save(src)
    w, h = pfx.cutout_png(str(src), str(out), 240, cut=cut)
    al = alpha_of(out)
    assert al[h // 2, w // 2] == 255
    assert abs((w - 2 * M) / (h - 2 * M) - 100 / 140) < 0.04   # its own alpha's box; a white card would be square


def test_unknown_cut_is_refused(tmp_path):
    src = tmp_path / "p.jpg"
    product_on_white(src)
    with pytest.raises(ValueError):
        pfx.cutout_png(str(src), str(tmp_path / "s.png"), 240, cut="auto")


def run_layer(tmp_path, sticker):
    plan = tmp_path / "gfx.json"
    plan.write_text(json.dumps({"image_stickers": [sticker]}))
    return subprocess.run([sys.executable, os.path.join(HERE, "graphics_layer.py"), "in.mp4", str(plan),
                           "out.mp4", "--check"], capture_output=True, text=True)


def test_graphics_layer_refuses_a_sticker_without_cut(tmp_path):
    st = {"image": "cover_crop.jpg", "x": 520, "y": 1065, "h": 240, "w_est": 188, "start": 2.5, "end": 20.5}
    r = run_layer(tmp_path, st)
    assert r.returncode != 0 and '"cut": "rect"' in r.stderr and "cover_crop.jpg" in r.stderr
    r = run_layer(tmp_path, dict(st, cut="auto"))
    assert r.returncode != 0 and "got 'auto'" in r.stderr
    r = run_layer(tmp_path, dict(st, cut="rect"))
    assert r.returncode == 0, r.stdout + r.stderr


def test_autogfx_product_sticker_needs_a_cut(tmp_path):
    for f in ("v.mp4", "r.json", "ref.jpg"):
        (tmp_path / f).write_text("{}")
    with pytest.raises(SystemExit) as e:
        ag.main(["gfx", str(tmp_path / "v.mp4"), "--report", str(tmp_path / "r.json"), "--out",
                 str(tmp_path / "g.json"), "--product-sticker", str(tmp_path / "ref.jpg")])
    assert "--sticker-cut" in str(e.value)


# ---- 2026-12-02: the shop's corner badge rode along as a floating island (yuedpao polo / shorts, moleculogy),
# and a light-grey studio background was never removed (blueelephant-andy-2 shipped a grey card).
def badge_photo(path, bg=(255, 255, 255), second=False):
    a = np.zeros((300, 300, 3), np.uint8)
    a[:] = bg
    a[60:260, 90:200] = (40, 40, 40)          # the product
    a[8:22, 240:292] = (20, 20, 20)           # "YUEDPAO"-style corner badge, white all around it
    if second:
        a[150:260, 215:270] = (200, 60, 60)   # a second item beside it (case next to the buds)
    Image.fromarray(a).save(path)


def test_corner_badge_is_dropped_product_kept(tmp_path):
    src, out = str(tmp_path / "p.jpg"), str(tmp_path / "s.png")
    badge_photo(src)
    w, h = pfx.cutout_png(src, out, h=300)
    a = alpha_of(out)
    assert abs((w - 2 * M) / (h - 2 * M) - 110 / 200) < 0.04   # badge gone: the box is the product's alone
    assert a[h // 2, w // 2] == 255                             # product body kept


def test_a_second_item_beside_the_product_is_kept(tmp_path):
    src, out = str(tmp_path / "p.jpg"), str(tmp_path / "s.png")
    badge_photo(src, second=True)
    w, h = pfx.cutout_png(src, out, h=300)
    assert abs((w - 2 * M) / (h - 2 * M) - 180 / 200) < 0.04   # both items in the box (90-270), the badge not


def test_light_grey_studio_background_is_removed(tmp_path):
    src, out = str(tmp_path / "p.jpg"), str(tmp_path / "s.png")
    badge_photo(src, bg=(232, 232, 232))
    w, h = pfx.cutout_png(src, out, h=300)
    assert abs((w - 2 * M) / (h - 2 * M) - 110 / 200) < 0.04   # the grey went: a grey card would be square


def test_busy_border_keeps_the_white_seed():
    img = Image.new("RGB", (100, 100), (30, 30, 30))   # dark / busy photo: no plain light border
    assert pfx.border_bg(img) == (255, 255, 255)


def test_a_thin_product_on_a_square_packshot_is_drawn_at_its_own_height(tmp_path):
    """moleculogy-oil 2026-12-02: a thin bottle in the middle of a 950x950 packshot got h 140 for the PHOTO, so the
    bottle itself showed ~60 % of that and the layout reserved a square for a sliver."""
    a = np.full((950, 950, 3), 255, np.uint8)
    a[190:760, 400:550] = (60, 110, 60)       # bottle: 150 x 570 px
    src, out = str(tmp_path / "ref1.jpg"), str(tmp_path / "s.png")
    Image.fromarray(a).save(src)
    w, h = pfx.cutout_png(src, out, h=140)
    assert h - 2 * M == 140                                     # the bottle is 140 px tall, not 84
    assert abs(pfx.cut_aspect(src) - 150 / 570) < 0.03
    assert abs((w - 2 * M) / 140 - 150 / 570) < 0.04


# ---- punch head verdict (hyundai-keem-pump 2026-12-08: 107 min of hand probes on this question)
def test_punch_verdicts_name_the_case_without_probes():
    punch = [{"start": 4.0, "end": 5.0, "zoom": 1.12, "cx": 360, "cy": 640}]
    insert = [None] * 3 + [[280, 150, 440, 310, 1]] * 2           # hands close-up, then his face (a cut)
    v = pfx.punch_verdicts(punch, [None] * 16 + insert, ss=0.0)
    assert v[0][0] == "ok" and "a cut inside the window" in v[0][1]
    assert pfx.punch_verdicts(punch, [None] * 21)[0][0] == "ok"     # no face at all: an insert
    high = [[300, 40, 420, 160, 1]] * 21                             # head top y -20: Flow framed it cut
    assert pfx.punch_verdicts(punch, high)[0][0] == "info"
    near = [[300, 80, 420, 200, 1]] * 21                             # hair at y 20; the 1.12 zoom shows y >= 68
    got = pfx.punch_verdicts(punch, near)[0]
    assert got[0] == "cut" and "trims the head" in got[1]
    low = [{"start": 4.0, "end": 5.0, "zoom": 1.12, "cx": 360, "cy": 300}]
    assert pfx.punch_verdicts(low, near)[0][0] == "ok"               # centred up: the view starts at y 0


def test_punch_view_matches_the_ffmpeg_crop():
    x0, y0, x1, y1 = pfx.punch_view({"zoom": 1.12, "cx": 360, "cy": 640})
    assert round(x1 - x0) == round(720 / 1.12) and round(y0, 1) == round((640 * 1.12 - 640) / 1.12, 1)
    assert pfx.punch_view({"zoom": 1.12, "cx": 0, "cy": 0})[:2] == (0, 0)
