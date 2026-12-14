import io
import json
import sys
import types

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


def test_the_clip_tab_comes_to_the_front_before_the_first_click(tmp_path, monkeypatch):
    """advice-a298 2026-12-14: behind another tab the Download menu never opened, so the free 720p copy was missed."""
    sent, mp4 = [], b"\0\0\0\x20ftypisom" + b"\0" * 200_000

    class Ws:
        def send(self, raw):
            sent.append(json.loads(raw))

        def recv(self):
            m = sent[-1]; e = m["params"].get("expression", "")
            v = "https://x/a_720p_upsampled" if e == fu.URL_JS else {"x": 1, "y": 1} if "getBoundingClientRect" in e else None
            return json.dumps({"id": m["id"], "result": {"result": {"value": v}}})

        def close(self):
            pass

    monkeypatch.setitem(sys.modules, "websocket", types.SimpleNamespace(create_connection=lambda *a, **k: Ws()))
    monkeypatch.setattr(fu.time, "sleep", lambda s: None)
    monkeypatch.setattr(fu.urllib.request, "urlopen",
                        lambda url, timeout=0: io.BytesIO(json.dumps([CLIP]).encode() if "json/list" in url else mp4))
    fu.main(str(tmp_path / "o.mp4"))
    order = [m["method"] for m in sent]
    assert order.index("Page.bringToFront") < order.index("Input.dispatchMouseEvent")
    assert (tmp_path / "o.mp4").read_bytes() == mp4
