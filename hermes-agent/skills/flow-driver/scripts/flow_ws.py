#!/usr/bin/env python3
"""Drive the Flow page over one CDP websocket from a plain script (no browser_exec, no browser_cdp).

Why this exists: browser_exec's default session often sits on about:blank, and browser_cdp opens a
fresh connection per call. A script that holds ONE websocket to the Flow page target does the
prompt insert, the state read and the video egress in one connection.

CRITICAL: connect with suppress_origin=True. Chrome started with the remote-debugging flags rejects
the default Origin header (HTTP 403 "Rejected an incoming WebSocket connection from the
http://127.0.0.1:9222 origin").

Usage (run with uv so websocket-client is present):
  uv run -q --no-project --with websocket-client python -I flow_ws.py targets
  uv run -q --no-project --with websocket-client python -I flow_ws.py eval '<js expression>'
  uv run -q --no-project --with websocket-client python -I flow_ws.py insert <abs path to shotK.txt>
  uv run -q --no-project --with websocket-client python -I flow_ws.py video <abs out.mp4>

`insert` verifies the editor text against the file with whitespace collapsed (the only valid verdict).
`video` writes the mounted <video>'s signed currentSrc to a file; the URL is never printed.
"""
import json
import re
import sys
import time
import urllib.request

import websocket

PORT = 9222


def flow_target():
    """Return the page target whose URL is on flow.google.com (prefer /project/ without /edit/ for prompt work)."""
    pages = [t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list"))
             if t.get("type") == "page" and "flow.google.com" in t.get("url", "")]
    if not pages:
        sys.exit("no flow.google.com page target: run flow_chrome.py up <project url>")
    return pages[0]


class Page:
    def __init__(self, target):
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self._id = 0

    def call(self, method, **params):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                return msg.get("result", msg)

    def evaluate(self, expr):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True)
        return r.get("result", {}).get("value")

    def close(self):
        self.ws.close()


def cmd_targets():
    for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list")):
        print(t.get("type"), t.get("id"), t.get("url", "")[:120])


def cmd_eval(expr):
    p = Page(flow_target())
    print(p.evaluate(expr))
    p.close()


def cmd_insert(path):
    txt = open(path, encoding="utf-8").read()
    want = re.sub(r"\s+", " ", txt).strip()
    p = Page(flow_target())
    p.evaluate("(() => { const pm = [...document.querySelectorAll('div[contenteditable=true]')]"
               ".find(e => e.getBoundingClientRect().width > 0); pm.focus(); "
               "const s = window.getSelection(); s.selectAllChildren(pm); s.collapseToEnd(); return 1 })()")
    p.call("Input.insertText", text=txt)
    time.sleep(2)
    got = p.evaluate("[...document.querySelectorAll('div[contenteditable=true]')]"
                     ".find(e => e.getBoundingClientRect().width > 0).innerText") or ""
    ok = re.sub(r"\s+", " ", got).strip() == want
    chips = p.evaluate("(() => { const b = [...document.querySelectorAll('div[contenteditable=true]')]"
                       ".find(e => e.getBoundingClientRect().width > 0).closest('[class*=prompt-box]'); "
                       "return [...b.querySelectorAll('img')].map(i => i.alt).join('|') })()")
    print("norm_equal", ok, "page_len", len(got), "file_norm_len", len(want))
    print("chips", chips)
    p.close()
    if not ok:
        sys.exit(1)


def cmd_video(out):
    p = Page(flow_target())
    src = p.evaluate("(() => { const v = document.querySelector('video'); return v ? v.currentSrc : '' })()")
    p.close()
    if not src:
        sys.exit("no mounted <video> with a currentSrc: open the tile's /edit/<id> page first")
    data = urllib.request.urlopen(src, timeout=120).read()
    open(out, "wb").write(data)
    print("bytes", len(data))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = sys.argv[1]
    if c == "targets":
        cmd_targets()
    elif c == "eval":
        cmd_eval(sys.argv[2])
    elif c == "insert":
        cmd_insert(sys.argv[2])
    elif c == "video":
        cmd_video(sys.argv[2])
    else:
        sys.exit(__doc__)
