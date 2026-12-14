"""hero_pick ranking: sharpest wins, skin breaks a tie, dark/flash frames never win."""
import importlib.util
import os

import numpy as np

_spec = importlib.util.spec_from_file_location(
    "hero_pick", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hero_pick.py"))
hp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hp)


def row(sharp, skin, bad=""):
    return {"sharp": sharp, "skin": skin, "bad": bad}


def test_sharpest_wins():
    assert hp.rank([row(100, 0.1), row(300, 0.3), row(150, 0.0)]) == 1


def test_tie_goes_to_less_skin():
    assert hp.rank([row(300, 0.40), row(280, 0.05), row(100, 0.0)]) == 1


def test_bad_frames_never_win():
    assert hp.rank([row(900, 0.0, "flash"), row(100, 0.2)]) == 1
    assert hp.rank([row(900, 0.0, "dark")]) is None


def test_sharpness_and_skin_measures():
    flat = np.full((64, 64), 128, np.float32)
    noisy = flat + np.random.default_rng(0).normal(0, 30, flat.shape).astype(np.float32)
    assert hp.sharpness(noisy) > 100 * (hp.sharpness(flat) + 1)
    skin = np.zeros((10, 10, 3), np.uint8)
    skin[:] = (224, 172, 150)
    wall = np.zeros((10, 10, 3), np.uint8)
    wall[:] = (90, 140, 200)
    assert hp.skin(skin) > 0.9 and hp.skin(wall) < 0.05


def test_the_poster_reads_the_video_a_hero_came_from(tmp_path, monkeypatch):
    """cear-wipes / amd-5500gt 2026-12-14: the hero was cut out of the finished clip, subtitle and pill included."""
    from PIL import Image

    import make_poster_cover as mp
    monkeypatch.setattr(hp, "probe_dur", lambda p: 8.0)
    monkeypatch.setattr(hp, "grab", lambda src, t, out: Image.effect_noise((90, 160), 60).convert("RGB").copy()
                        if not open(out, "w").close() else None)
    raw, out = str(tmp_path / "shot1_a1.mp4"), str(tmp_path / "hero.jpg")
    assert hp.main([raw, "--times", "1,2", "--out", out]) == 0
    assert mp.hero_source(out) == os.path.realpath(raw)
    with Image.open(out) as im:
        im.crop((0, 0, 80, 80)).save(tmp_path / "crop.jpg")               # a PIL crop of it is still that frame
    assert mp.hero_source(str(tmp_path / "crop.jpg")) == os.path.realpath(raw)
    Image.new("RGB", (90, 160)).save(tmp_path / "frame.jpg")
    assert mp.hero_source(str(tmp_path / "frame.jpg")) == "file:frame.jpg"
