"""Head placement of make_poster_cover.py (no Raqm needed, so it also runs on the Mac)."""
import make_poster_cover as mp
import pytest
from PIL import Image


def test_the_crop_moves_just_enough_to_keep_the_head():
    im = Image.new("RGB", (720, 1280))
    head = mp.head_of((250, 160, 470, 380), im)
    assert head[1] == 160 - 0.45 * 220 and head[3] > 380
    _, s, _, top = mp.place_hero(im, 820, 500, 0.5, 0.42)
    assert top > head[1] * s                                   # the old crop cut the head
    _, s, _, top = mp.place_hero(im, 820, 500, 0.5, 0.42, head)
    assert top <= head[1] * s and head[3] * s <= top + 500
    plain = mp.place_hero(im, 820, 1060, 0.5, 0.05)
    low = mp.place_hero(im, 820, 1060, 0.5, 0.05, (200, 300, 500, 700))
    assert plain[1:] == low[1:]                                # a head already inside moves nothing


def test_a_head_bigger_than_the_hero_is_refused():
    with pytest.raises(mp.Bad, match="head fills the hero"):
        mp.place_hero(Image.new("RGB", (720, 1280)), 820, 420, 0.5, 0.4, (100, 100, 640, 900))


def test_no_opencv_means_no_face_not_a_crash(monkeypatch, capsys):
    def boom(*a, **k):
        raise FileNotFoundError("uv")
    monkeypatch.setattr(mp.subprocess, "run", boom)
    assert mp.find_face(Image.new("RGB", (720, 1280))) is None
    assert "face not checked" in capsys.readouterr().err
