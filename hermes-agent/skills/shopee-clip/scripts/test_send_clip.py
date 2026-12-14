import shutil
import subprocess
import sys

import pytest

import post_presenter
import send_clip


def _clip(path, size):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc=s={size}:r=24:d=1", "-pix_fmt", "yuv420p",
                    str(path)], check=True)
    return str(path)


def test_a_clip_shopee_refuses_is_not_sent(tmp_path, monkeypatch):
    """2026-12-14: three reworked clips went out at 360x640; Shopee takes 540p or more."""
    monkeypatch.setattr(send_clip, "read_token", lambda: "t")
    monkeypatch.setattr(send_clip, "append_row", lambda row: None)
    monkeypatch.setattr(send_clip, "post", lambda *a: ({"ok": True, "result": {"message_id": 1}}, None))
    small, ok = _clip(tmp_path / "s.mp4", "360x640"), _clip(tmp_path / "b.mp4", "720x1280")
    monkeypatch.setattr(sys, "argv", ["send_clip.py", small, "c"])
    with pytest.raises(SystemExit, match="REFUSED"):
        send_clip.main()
    monkeypatch.setenv("SMALL_OK", "1")
    assert send_clip.main() == 0
    monkeypatch.delenv("SMALL_OK")
    monkeypatch.setattr(sys, "argv", ["send_clip.py", ok, "c"])
    assert send_clip.main() == 0


def test_the_post_scales_a_raw_360p_scene_and_keeps_the_raw(tmp_path):
    raw, big = _clip(tmp_path / "scene1_raw.mp4", "360x640"), _clip(tmp_path / "b.mp4", "720x1280")
    up = post_presenter.scene_720(raw, str(tmp_path))
    assert up != raw and send_clip.short_side(up) == 720 and send_clip.short_side(raw) == 360
    assert post_presenter.scene_720(big, str(tmp_path)) == big


def test_a_raw_360p_shot_still_reaches_fix_for_review(monkeypatch):
    import clipjob as cj
    seen = []
    monkeypatch.setattr(cj, "run", lambda cmd: seen.append(cmd) or (1, "", "stop here"))
    j = cj.new_job("o-1", "presenter", "Thing", "", 1, ["/tmp/r.jpg"], seconds="8", model="omni360", character="น้องมุก")
    j["shots"][0].update(gates={}, file="/tmp/raw.mp4")
    with pytest.raises(cj.Refused):
        cj.send_review(j, 1)
    assert seen[0][:2] == ["env", "SMALL_OK=1"] and "/tmp/raw.mp4" in seen[0]
