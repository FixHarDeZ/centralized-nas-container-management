import pytest

import flow_upscale as fu

CLIP = {"type": "page", "url": "https://flow.google.com/project/p/edit/c", "webSocketDebuggerUrl": "ws://1"}


def test_one_open_clip_page_only():
    grid = {"type": "page", "url": "https://flow.google.com/project/p", "webSocketDebuggerUrl": "ws://0"}
    assert fu.pick_tab([grid, CLIP]) == "ws://1"
    for tabs in ([grid], [CLIP, CLIP]):
        with pytest.raises(SystemExit, match="exactly one"):
            fu.pick_tab(tabs)


def test_an_error_page_is_not_a_video():
    assert fu.is_mp4(b"\0\0\0\x20ftypisom" + b"\0" * 200_000)
    assert not fu.is_mp4(b"<html>expired</html>" * 10_000) and not fu.is_mp4(b"\0\0\0\x20ftypisom")
