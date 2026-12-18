#!/usr/bin/env python3
"""The one way to start and close Flow's Chrome (stdlib only, prints one JSON line).

  python3 flow_chrome.py up                # start it, or reuse the one that answers on :9222
  python3 flow_chrome.py down              # close it cleanly and stop the browser daemons it leaves behind
  python3 flow_chrome.py down --for-post   # same, but keep it while a 🤖 shot is at Start or rendering
  python3 flow_chrome.py status

Why a script (2026-12-15): Hermes ends an idle `execute_code` kernel after 30 min and kills every process below it, so
a Chrome started there with `subprocess.Popen(..., start_new_session=True)` died at 35 min with no line in its log
(advice-a298 12-14). This process exits at once, so Chrome belongs to PID 1 whatever tool ran the command.
`down` sends CDP `Browser.close` (profile exit_type stays Normal; `pkill` makes the next launch restore every tab), then
stops the `browser_harness.daemon` processes of that Chrome: 7 were left on 12-15, ~50 MB each in a 4 GB container.
A fresh start brings back every tab of the last run (9 on 12-16: blanks, a /404, an old /edit/ that bills an edit), so `up`
keeps the project tab and closes the rest. A Chrome that already runs keeps its tabs: chips and prompt live in the page.
"""
import argparse
import base64
import contextlib
import glob
import json
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import time
import urllib.request

PORT = 9222
CDP = f"http://127.0.0.1:{PORT}"
BIN = os.environ.get("FLOW_CHROME_BIN", "/opt/data/tools/chromium-1208/chrome-linux64/chrome")
PROFILE = os.environ.get("FLOW_CHROME_PROFILE", "/opt/data/browser-profiles/chrome-flow")
LOGS = os.environ.get("FLOW_CHROME_LOGS", "/opt/data/cache/scratch")
JOBS = os.path.join(os.environ.get("CLIPS_DIR", "/opt/data/clips"), "jobs")
DISPLAY = ":99"
HOME_URL = "https://flow.google.com/"
PROC = "/proc"
# all four are needed here: flow-browser-env.md → Environment says what breaks without each
FLAGS = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--window-size=1280,900", "--no-first-run"]
ENV_KEEP = ("HOME", "PATH", "TZ", "LANG", "LANGUAGE", "USER", "LOGNAME", "TMPDIR", "TMP", "TEMP")  # no bot tokens
BUSY_STATES = ("submitting", "submitted")       # chips + prompt sit in the page / the render is not downloaded yet


def version(timeout=3):
    """/json/version of the Chrome on :9222, or None."""
    try:
        with urllib.request.urlopen(CDP + "/json/version", timeout=timeout) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None


def targets():
    """[(id, url)] of the open tabs."""
    try:
        with urllib.request.urlopen(CDP + "/json/list", timeout=5) as r:
            return [(t["id"], t.get("url", "")) for t in json.load(r) if t.get("type") == "page"]
    except (OSError, ValueError, KeyError):
        return []


def pages():
    return [u for _, u in targets()]


def close_tab(tid):
    with contextlib.suppress(OSError), urllib.request.urlopen(f"{CDP}/json/close/{tid}", timeout=5) as r:
        r.read()


def tab_rank(url, want=None):
    """Lower = the better tab to keep. want = the project id `up <url>` named."""
    path = url.split("?")[0].split("#")[0].rstrip("/")
    if m := re.search(r"/project/([^/]+)$", path):
        return 0 if want in (None, m.group(1)) else 2
    if path == HOME_URL.rstrip("/"):
        return 1 if want is None else 3
    if "/edit/" in path or path.endswith("/404"):
        return 6                             # an open edit page bills a 40+ credit edit on submit
    return 4 if path.startswith("http") else 5


def keep_one_tab(want=None, settle=10):
    """Wait for the restored tabs to show up, then close all but the best one. -> (url kept, tabs closed)"""
    end, last, same = time.time() + settle, None, 0
    while time.time() < end:
        now = targets()
        same = same + 1 if now and now == last else 0
        last = now
        if same >= 2 and min(tab_rank(u, want) for _, u in now) == 0:
            break                            # steady for 2 s and the project is there; else wait the whole time
        time.sleep(1)
    tabs = targets()
    if not tabs:
        return None, 0
    keep = min(tabs, key=lambda t: tab_rank(t[1], want))      # /json/list = newest first, min() keeps the first of equals
    for tid, _ in tabs:
        if tid != keep[0]:
            close_tab(tid)
    end = time.time() + 5
    while len(left := targets()) > 1 and time.time() < end:
        time.sleep(0.3)
    return next((u for i, u in left if i == keep[0]), keep[1]), len(tabs) - len(left)


def _read(pid, name):
    try:
        with open(os.path.join(PROC, str(pid), name), "rb") as f:
            return f.read().decode("utf-8", "replace").split("\0")
    except OSError:
        return []


def _pids():
    with contextlib.suppress(OSError):
        return sorted(int(p) for p in os.listdir(PROC) if p.isdigit() and int(p) != os.getpid())
    return []


def chrome_pids():
    """Browser processes on the Flow profile. Whole-argument match: a shell whose command line quotes the path is not one."""
    return [p for p in _pids() if f"--user-data-dir={PROFILE}" in (a := _read(p, "cmdline"))
            and not any(x.startswith("--type=") for x in a)]


def daemons(keep_ws=None):
    """[(pid, socket path)] of browser_harness daemons on :9222. keep_ws = the live Chrome: its own daemons stay."""
    found = []
    for p in _pids():
        if "browser_harness.daemon" not in _read(p, "cmdline"):
            continue
        env = dict(e.split("=", 1) for e in _read(p, "environ") if "=" in e)
        ws = env.get("BU_CDP_WS", "")
        if f":{PORT}" not in ws + env.get("BU_CDP_URL", "") or (keep_ws and ws in ("", keep_ws)):
            continue
        stem = f"bu-{env.get('BU_NAME', 'default')}" if env.get("BH_RUNTIME_DIR_SHARED") else "bu"
        found.append((p, os.path.join(env.get("BH_RUNTIME_DIR", "/nonexistent"), stem + ".sock")))
    return found


def alive(pid):
    return bool(_read(pid, "cmdline")[:1] and _read(pid, "cmdline")[0])      # a zombie has an empty cmdline


def wait_gone(pids, seconds):
    end = time.time() + seconds
    while (left := [p for p in pids if alive(p)]) and time.time() < end:
        time.sleep(0.2)
    return left


def stop_daemons(keep_ws=None):
    """Ask each daemon to shut down over its own socket, SIGTERM what is left. Returns how many are gone."""
    found = daemons(keep_ws)
    for _, sock in found:
        with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            s.connect(sock)
            s.sendall(b'{"meta": "shutdown"}\n')
    pids = [p for p, _ in found]
    for p in wait_gone(pids, 4):
        with contextlib.suppress(OSError):
            os.kill(p, signal.SIGTERM)
    return len(pids) - len(wait_gone(pids, 3))


def browser_close(ws_url, timeout=10):
    """CDP Browser.close over a bare websocket. No Origin header: Chrome answers 403 to one it does not know."""
    host, path = re.match(r"ws://([^/]+)(/.*)", ws_url).groups()
    name, port = host.split(":")
    with socket.create_connection((name, int(port)), timeout=timeout) as s:
        key = base64.b64encode(os.urandom(16)).decode()
        s.sendall((f"GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                   f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            if not (chunk := s.recv(1024)):
                break
            head += chunk
        if b" 101 " not in head.split(b"\r\n")[0] + b" ":
            raise OSError(f"websocket refused: {head[:80]!r}")
        body, mask = b'{"id":1,"method":"Browser.close"}', os.urandom(4)
        s.sendall(struct.pack("!BB", 0x81, 0x80 | len(body)) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(body)))
        with contextlib.suppress(OSError):
            s.recv(1024)                    # the reply, or the socket closing with the browser


def busy_shots(jobs_dir=None):
    """["job shot 2 submitted"] of open 🤖 jobs whose shot still needs the page."""
    out = []
    for f in sorted(glob.glob(os.path.join(jobs_dir or JOBS, "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                j = json.load(fh)
            if j.get("status") == "open" and j.get("production") == "auto":
                out += [f"{j['job']} shot {s.get('k')} {s['state']}" for s in j.get("shots") or []
                        if s.get("state") in BUSY_STATES]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def display_up():
    with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(2)
        s.connect(f"/tmp/.X11-unix/X{DISPLAY[1:]}")
        return True
    return False


def spawn(cmd, log, env):
    with open(log, "wb") as f:
        return subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                start_new_session=True, env=env, cwd="/")


def ensure_display(env):
    if display_up():
        return
    for p in (f"/tmp/.X{DISPLAY[1:]}-lock", f"/tmp/.X11-unix/X{DISPLAY[1:]}"):      # left by a dead Xvfb
        with contextlib.suppress(OSError):
            os.unlink(p)
    log = os.path.join(LOGS, "xvfb-99.log")
    spawn(["Xvfb", DISPLAY, "-screen", "0", "1600x1000x24"], log, env)
    for _ in range(50):
        if display_up():
            return
        time.sleep(0.2)
    raise SystemExit(f"Xvfb {DISPLAY} did not come up: {log}")


def up(url=HOME_URL, wait=45):
    v = version()
    if not v:
        if pids := chrome_pids():
            raise SystemExit(f"Chrome runs (pid {pids[0]}) and does not answer on :{PORT}. Run `flow_chrome.py down`, then `up`")
        os.makedirs(LOGS, exist_ok=True)
        env = {k: os.environ[k] for k in os.environ if k in ENV_KEEP or k.startswith("LC_")} | {"DISPLAY": DISPLAY}
        ensure_display(env)
        for name in ("SingletonLock", "SingletonSocket", "SingletonCookie"):    # no Chrome on the profile = stale
            with contextlib.suppress(OSError):
                os.unlink(os.path.join(PROFILE, name))
        log = os.path.join(LOGS, time.strftime("flow-chrome-%m%d-%H%M%S.log"))
        p = spawn([BIN, *FLAGS, f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}", url], log, env)
        end = time.time() + wait
        while not (v := version(2)):
            if p.poll() is not None or time.time() > end:
                with open(log, encoding="utf-8", errors="replace") as f:
                    tail = f.read()[-400:]
                why = f"exited with {p.returncode}" if p.poll() is not None else f"no answer on :{PORT} in {wait} s"
                raise SystemExit(f"Chrome did not start ({why}), log {log}: {tail}")
            time.sleep(0.5)
        state = {"chrome": "started", "log": log}
    else:
        state = {"chrome": "already up"}
    if "Headless" in v.get("User-Agent", ""):
        raise SystemExit("this Chrome is headless: Flow rejects every submit. `flow_chrome.py down`, then `up`")
    gone = stop_daemons(keep_ws=v.get("webSocketDebuggerUrl"))
    if state["chrome"] == "started":
        m = re.search(r"/project/([^/?#]+)", url)
        state["tab"], state["tabs_closed"] = keep_one_tab(m and m.group(1))
    tabs = pages()
    return {**state, "browser": v.get("Browser"), "tabs": len(tabs), **({"old_daemons_stopped": gone} if gone else {}),
            "next": "drive it from browser_exec" + ("; close the tabs you do not need (never the last one)"
                                                    if len(tabs) > 1 else "")}


CREDITS_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flow_credits.py")


def read_credits(timeout=40):
    """Fix 2026-12-18: the balance is re-read after IU's Flow work. Chrome is closed before every post build (heavylock)
    and at a job's end, so the read rides `down`: one account-menu read with `--save` while a Flow tab is open.
    Never blocks the close: a failure is a line in the result."""
    if os.environ.get("FLOW_CHROME_NO_CREDITS") or not any("flow.google" in u for u in pages()):
        return None
    try:
        p = subprocess.run(["uv", "run", "-q", "--no-project", "--with", "websocket-client", "python", "-I", CREDITS_PY,
                            "--save", "--src", "live read (flow_chrome down)"],
                           capture_output=True, text=True, timeout=timeout)
        res = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1])
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return {"error": f"{type(e).__name__}: {e}"[:160]}
    return {k: res[k] for k in ("balance", "saved", "error") if k in res}


def down(for_post=False):
    v, pids = version(), chrome_pids()
    if for_post and (v or pids) and (busy := busy_shots()):
        return {"chrome": "kept", "why": busy}
    credits = read_credits() if v else None
    how = "was down"
    if v or pids:
        how = "closed"
        if v:
            with contextlib.suppress(OSError, AttributeError, ValueError, KeyError):
                browser_close(v["webSocketDebuggerUrl"])
        steps = [(None, "")] if v else []        # CDP dead: nothing to wait for, go straight to the signals
        for sig, name in (*steps, (signal.SIGTERM, "SIGTERM"), (signal.SIGKILL, "SIGKILL")):
            if sig:
                how = f"closed with {name}"
                for p in chrome_pids():         # the browser process only: its children follow it
                    with contextlib.suppress(OSError):
                        os.kill(p, sig)
            end = time.time() + 10
            while (chrome_pids() or version(1)) and time.time() < end:
                time.sleep(0.3)
            if not chrome_pids() and not version(1):
                break
        else:
            raise SystemExit(f"Chrome still answers on :{PORT} (pids {chrome_pids()})")
    gone = stop_daemons()
    return {"chrome": how, **({"daemons_stopped": gone} if gone else {}), **({"credits": credits} if credits else {})}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("up")
    u.add_argument("url", nargs="?", default=HOME_URL)
    sub.add_parser("down").add_argument("--for-post", action="store_true")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    if a.cmd == "up":
        res = up(a.url)
    elif a.cmd == "down":
        res = down(a.for_post)
    else:
        v = version()
        res = {"chrome": "up" if v else "down", "pids": chrome_pids(), "tabs": pages() if v else [],
               "daemons": len(daemons()), "busy": busy_shots()}
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
