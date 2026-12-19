"""Unit tests for source_check.verdict (no network)."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("source_check", os.path.join(HERE, "source_check.py"))
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def meta(title, channel, desc=""):
    return {"title": title, "channel": channel, "description": desc, "webpage_url": "u", "duration": 60}


def test_model_tokens_ignore_spacing_and_case():
    v = sc.verdict(meta("VITURE Pro2 XR Glasses | Official Film", "VITURE"), ["Pro 2 XR"], "viture")
    assert v["ok"] and v["official"] and v["missing_tokens"] == []


def test_wrong_model_fails():
    v = sc.verdict(meta("VITURE Pro XR Glasses launch", "VITURE"), ["Pro 2 XR"], "VITURE")
    assert not v["ok"] and v["missing_tokens"] == ["Pro 2 XR"]


def test_third_party_upload_is_not_official():
    v = sc.verdict(meta("VITURE Pro 2 XR review!!", "TechGuy Reviews"), ["Pro 2 XR"], "VITURE")
    assert not v["ok"] and not v["official"] and v["missing_tokens"] == []


def test_a_dailymotion_copy_of_the_official_trailer_passes():
    """Fix 2026-12-19: «ข้อ 4 ได้» — a re-host on another channel is fine (itdd, uploader Games World)."""
    dm = lambda title, url="https://www.dailymotion.com/video/x8gohny": sc.verdict(            # noqa: E731
        {**meta(title, "Games World"), "webpage_url": url}, ["Into the Dead"], "PikPok")
    v = dm("Into the Dead Our Darkest Days - Official Trailer")
    assert v["ok"] and v["rehost"] and not v["official"]
    assert not dm("Into the Dead trailer REVIEW")["ok"] and not dm("Into the Dead part 3")["ok"]
    assert dm("Into the Dead vs Zombies - Preview Trailer")["ok"]
    assert not dm("Other Game - Official Trailer")["ok"]
    assert not dm("Into the Dead - Official Trailer", "https://www.youtube.com/watch?v=a")["ok"]


def test_model_in_description_counts():
    v = sc.verdict(meta("New washer film", "Samsung Thailand", "Bespoke AI WW12DB8B95GB"), ["WW12DB8B95"], "samsung")
    assert v["ok"]


def test_thai_tokens():
    v = sc.verdict(meta("เครื่องซักผ้า ฝาหน้า 12 กก.", "LG Thailand"), ["12 กก"], "LG")
    assert v["ok"]
