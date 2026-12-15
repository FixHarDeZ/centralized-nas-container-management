import json
import os
import signal
import socket
import sys
import threading

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flow_chrome as fc  # noqa: E402

WS = "ws://127.0.0.1:9222/devtools/browser/"


@pytest.fixture
def box(tmp_path, monkeypatch):
    """A fake /proc, profile, log and job folder; nothing on :9222."""
    for name in ("proc", "profile", "logs", "jobs"):
        (tmp_path / name).mkdir()
    for name, d in (("PROC", "proc"), ("PROFILE", "profile"), ("LOGS", "logs"), ("JOBS", "jobs")):
        monkeypatch.setattr(fc, name, str(tmp_path / d))
    monkeypatch.setattr(fc, "version", lambda timeout=3: None)
    monkeypatch.setattr(fc, "pages", lambda: [])
    monkeypatch.setattr(fc, "ensure_display", lambda env: None)
    return tmp_path


def proc(box, pid, argv, env=None):
    d = box / "proc" / str(pid)
    d.mkdir()
    (d / "cmdline").write_bytes("\0".join(argv).encode() + b"\0")
    (d / "environ").write_bytes("\0".join(f"{k}={v}" for k, v in (env or {}).items()).encode())


def kills(box, monkeypatch, deaf=()):
    """os.kill on the fake /proc: the process is gone unless the signal is in `deaf`."""
    sent = []

    def kill(pid, sig):
        sent.append((pid, sig))
        if sig not in deaf:
            for f in (box / "proc" / str(pid)).iterdir():
                f.unlink()
            (box / "proc" / str(pid)).rmdir()
    monkeypatch.setattr(fc.os, "kill", kill)
    return sent


def job(box, name, state, production="auto", status="open"):
    (box / "jobs" / f"{name}.json").write_text(json.dumps(
        {"job": name, "status": status, "production": production, "shots": [{"k": 1, "state": state}]}))


def test_only_the_browser_process_counts(box):
    flag = f"--user-data-dir={box}/profile"
    proc(box, 10, ["/x/chrome", "--no-sandbox", flag])
    proc(box, 11, ["/x/chrome", "--type=renderer", flag])
    proc(box, 12, ["bash", "-c", f"chrome {flag}"])          # the terminal tool's own shell quotes the path
    assert fc.chrome_pids() == [10]


def test_daemons_of_the_live_chrome_stay(box):
    d = ["python3", "-m", "browser_harness.daemon"]
    proc(box, 20, d, {"BU_CDP_WS": WS + "old", "BU_NAME": "flow", "BH_RUNTIME_DIR": "/r", "BH_RUNTIME_DIR_SHARED": "1"})
    proc(box, 21, d, {"BU_CDP_WS": WS + "live"})
    proc(box, 22, d, {"BU_CDP_WS": "wss://cloud.example/x"})     # another browser is never ours to stop
    proc(box, 23, d, {"BU_CDP_URL": "http://127.0.0.1:9222"})
    assert fc.daemons(keep_ws=WS + "live") == [(20, "/r/bu-flow.sock")]
    assert [p for p, _ in fc.daemons()] == [20, 21, 23]


def test_a_daemon_that_ignores_its_socket_gets_sigterm(box, monkeypatch):
    proc(box, 20, ["python3", "-m", "browser_harness.daemon"], {"BU_CDP_WS": WS + "old"})
    monkeypatch.setattr(fc, "wait_gone", lambda pids, s: [p for p in pids if fc.alive(p)])
    sent = kills(box, monkeypatch)
    assert fc.stop_daemons() == 1 and sent == [(20, signal.SIGTERM)]


@pytest.mark.parametrize("state,production,status,busy", [
    ("submitting", "auto", "open", True), ("submitted", "auto", "open", True),
    ("approved", "auto", "open", False), ("in_review", "auto", "open", False),
    ("submitted", "prompt", "open", False),          # Fix renders on his phone: IU's Chrome is not needed
    ("submitting", "auto", "cancelled", False)])
def test_post_keeps_chrome_only_for_a_shot_that_needs_the_page(box, monkeypatch, state, production, status, busy):
    job(box, "j1", state, production, status)
    (box / "jobs" / "broken.json").write_text("{")
    proc(box, 10, ["/x/chrome", f"--user-data-dir={box}/profile"])
    sent = kills(box, monkeypatch)
    got = fc.down(for_post=True)
    assert (got["chrome"] == "kept") is busy and bool(sent) is not busy
    if busy:
        assert got["why"] == [f"j1 shot 1 {state}"]
        assert fc.down()["chrome"].startswith("closed")      # a plain `down` is IU's own decision


def test_down_with_nothing_running(box):
    assert fc.down(for_post=True) == {"chrome": "was down"}


def test_a_wedged_chrome_gets_sigterm_then_sigkill(box, monkeypatch):
    proc(box, 10, ["/x/chrome", f"--user-data-dir={box}/profile"])
    sent = kills(box, monkeypatch, deaf=(signal.SIGTERM,))
    t = [0.0]
    monkeypatch.setattr(fc.time, "time", lambda: t[0])
    monkeypatch.setattr(fc.time, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    assert fc.down() == {"chrome": "closed with SIGKILL"}
    assert sent == [(10, signal.SIGTERM), (10, signal.SIGKILL)]


def test_browser_close_speaks_websocket_without_an_origin():
    srv = socket.create_server(("127.0.0.1", 0))
    got = {}

    def serve():
        c, _ = srv.accept()
        with c:
            head = b""
            while b"\r\n\r\n" not in head:
                head += c.recv(1024)
            c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n\r\n")
            f = c.recv(1024)
            got.update(head=head.decode(), op=f[0], msg=bytes(b ^ f[2:6][i % 4] for i, b in enumerate(f[6:6 + (f[1] & 127)])))
    th = threading.Thread(target=serve)
    th.start()
    fc.browser_close(f"ws://127.0.0.1:{srv.getsockname()[1]}/devtools/browser/x", timeout=5)
    th.join(5)
    srv.close()
    assert got["op"] == 0x81 and json.loads(got["msg"])["method"] == "Browser.close"
    assert "origin" not in got["head"].lower() and got["head"].startswith("GET /devtools/browser/x ")


def test_up_starts_detached_without_tokens_and_clears_stale_locks(box, monkeypatch):
    monkeypatch.setenv("HERMES_TELEGRAM_BOT_TOKEN", "t")
    os.symlink("oldhost-999", box / "profile" / "SingletonLock")
    started = {}

    class P:
        returncode = None

        def poll(self):
            return None

    def popen(cmd, **kw):
        started.update(cmd=cmd, **kw)
        monkeypatch.setattr(fc, "version", lambda timeout=3: {"Browser": "Chrome/145", "User-Agent": "Chrome/145",
                                                              "webSocketDebuggerUrl": WS + "live"})
        return P()
    monkeypatch.setattr(fc.subprocess, "Popen", popen)
    assert fc.up()["chrome"] == "started"
    assert started["start_new_session"] and started["env"]["DISPLAY"] == ":99"
    assert "HERMES_TELEGRAM_BOT_TOKEN" not in started["env"] and "PATH" in started["env"]
    assert {"--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", f"--user-data-dir={box}/profile"} <= set(started["cmd"])
    assert not any("headless" in a for a in started["cmd"])
    assert not os.path.lexists(box / "profile" / "SingletonLock")
    assert fc.up()["chrome"] == "already up"


def test_up_refuses_a_wedged_or_headless_chrome(box, monkeypatch):
    proc(box, 10, ["/x/chrome", f"--user-data-dir={box}/profile"])
    with pytest.raises(SystemExit, match="down"):
        fc.up()
    monkeypatch.setattr(fc, "version", lambda timeout=3: {"User-Agent": "HeadlessChrome/145"})
    with pytest.raises(SystemExit, match="headless"):
        fc.up()


def test_up_reports_why_chrome_died(box, monkeypatch):
    monkeypatch.setattr(fc, "BIN", "/bin/sh")
    monkeypatch.setattr(fc, "FLAGS", ["-c", "echo the profile is broken; exit 7"])
    with pytest.raises(SystemExit, match="exited with 7.*the profile is broken"):
        fc.up()
