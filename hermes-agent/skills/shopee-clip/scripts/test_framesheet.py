"""framesheet.py: layout keeps labels off the pictures; a real sheet from a generated clip."""
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import framesheet as fs  # noqa: E402


def test_label_gutter_never_touches_a_tile():
    w, h, spots = fs.layout(6, 4, 300, 533)
    assert w == fs.PAD + 4 * (300 + fs.PAD)
    for x, yl, yt in spots:
        assert yt - (yl + fs.GUTTER) == fs.GAP > 0                  # gap between the label strip and the frame
    assert spots[4][1] > spots[0][2] + 533                          # row 2 starts below row 1's tiles


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_sheet_from_a_clip_fits_vision_size(tmp_path):
    v = str(tmp_path / "c.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=720x1280:rate=10:duration=2",
                    "-pix_fmt", "yuv420p", v], check=True)
    out = str(tmp_path / "s.jpg")
    fs.main([v, "--at", "0.5=hook", "--at", "1.5", "--zoom", "1.0=0,395,170,515", "--out", out])
    from PIL import Image
    im = Image.open(out)
    assert max(im.size) <= fs.MAX_SIDE and im.format == "JPEG"
