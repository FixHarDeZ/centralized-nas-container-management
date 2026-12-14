#!/usr/bin/env python3
"""Save the free "720p Upscaled" copy of a 360p clip that is open in Flow (0 credits, ~40 s).

  uv run -q --no-project --with websocket-client python -I flow_upscale.py <out.mp4>

Prerequisite: Chrome on 127.0.0.1:9222 with ONE clip's page open (.../project/<id>/edit/<clip id>).
Flow's own download never reached the Downloads folder in this container (2026-12-14, twice), so the file is fetched
from the signed URL the page itself loads. Prints {"file", "bytes"}; any failure exits non-zero and names the step.
"""
import json
import os
import sys
import time
import urllib.request

CDP = "http://127.0.0.1:9222"
WAIT = 240
URL_JS = ("(() => { const e = performance.getEntriesByType('resource').map(r => r.name)"
          ".filter(n => n.includes('_720p_upsampled')); return e.length ? e[e.length - 1] : ''; })()")
BUTTON_JS = "document.querySelector('button[aria-label=\"Download media\"]')"
ITEM_JS = ("[...document.querySelectorAll('[role=menuitem]')].find(e => /720p/.test(e.innerText)"
           " && /Upscaled/i.test(e.innerText))")


def pick_tab(targets):
    """The one open clip page. Two open clips = refuse: the wrong one would be saved as this shot."""
    tabs = [t for t in targets if t.get("type") == "page" and "flow.google" in t.get("url", "")
            and "/edit/" in t.get("url", "")]
    if len(tabs) != 1:
        raise SystemExit(f"need exactly one open Flow clip page (/edit/<id>), found {len(tabs)}")
    return tabs[0]["webSocketDebuggerUrl"]


def is_mp4(data):
    return len(data) > 100_000 and data[4:8] == b"ftyp"


def main(out):
    import websocket  # from `uv run --with websocket-client`
    ws = websocket.create_connection(pick_tab(json.load(urllib.request.urlopen(CDP + "/json/list", timeout=10))),
                                     timeout=30, suppress_origin=True)
    n = [0]

    def call(method, **params):
        n[0] += 1
        ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == n[0]:
                return msg.get("result", {})

    def ev(expr):
        return call("Runtime.evaluate", expression=expr, returnByValue=True).get("result", {}).get("value")

    def click(js, what):
        for _ in range(20):
            at = ev(f"(() => {{ const e = {js}; if (!e) return null; const r = e.getBoundingClientRect();"
                    " return r.width ? {x: r.x + r.width / 2, y: r.y + r.height / 2} : null; })()")
            if at:
                for t in ("mousePressed", "mouseReleased"):
                    call("Input.dispatchMouseEvent", type=t, x=at["x"], y=at["y"], button="left", clickCount=1)
                return
            time.sleep(0.5)
        raise SystemExit(f"{what} not found on the clip page")

    try:
        # a tab behind another one never opens the menu: advice-a298 2026-12-14 read as "no 720p Upscaled" and went out raw
        call("Page.bringToFront")
        time.sleep(1)
        ev("performance.clearResourceTimings()")
        click(BUTTON_JS, "the 'Download media' button")
        time.sleep(1)
        click(ITEM_JS, "'720p Upscaled' (only a 360p clip has it)")
        end, url = time.time() + WAIT, ""
        while not url and time.time() < end:
            time.sleep(3)
            url = ev(URL_JS) or ""
        if not url:
            raise SystemExit(f"no upscaled file after {WAIT} s; reload the clip page and run this once more (free)")
    finally:
        ws.close()
    data = urllib.request.urlopen(url, timeout=120).read()
    if not is_mp4(data):
        raise SystemExit(f"the upscaled URL returned {len(data)} bytes that are not an mp4")
    with open(out + ".part", "wb") as f:
        f.write(data)
    os.replace(out + ".part", out)
    print(json.dumps({"file": os.path.abspath(out), "bytes": len(data)}))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    main(sys.argv[1])
