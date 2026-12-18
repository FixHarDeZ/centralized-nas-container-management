#!/usr/bin/env python3
"""Read the Flow credit balance from the account menu, close the menu, print one JSON line (0 credits, nothing clicked
but the account control and the menu's close).

  uv run -q --no-project --with websocket-client python -I flow_credits.py [--save]

Fix 2026-12-18: "หลังจบงานมีการเข้าไป check credit เพื่อ update ให้ปัจจุบันสุดอยู่เสมอ". `flow_chrome.py down` runs it
with `--save` before it closes a Chrome with a Flow tab (the post build and the end of a job both close it), so every
🤖 job leaves a fresh reading for `deliver` to quote; `--save` writes it with `clipjob.py credits --set`.
The menu recipe is flow-browser-env.md's (account header `Account details` / `.header-user-button`, LAST visible match;
click, then a real mouse press, then keyboard Enter; close with the menu's own close leaf, Escape is not reliable).
Prints {"balance", "reset" (YYYY-MM-DD or null), "text" (the whole menu, so a second figure such as a daily allowance
shows up), "how"} or {"error"}; exit 0 = a balance was read, 1 = not.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
import urllib.request

CDP = "http://127.0.0.1:9222"
CLIPJOB = "/opt/data/skills/shopee-clip/scripts/clipjob.py"
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                       "dec"), 1)}

FIND_JS = r"""
(() => {
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  // the project page labels it `Account details`; the home page has only the `.header-user-button` DIV (12-18)
  const all = [...document.querySelectorAll('[aria-label="Account details"], .header-user-button')].filter(vis);
  if (!all.length) return {err: 'no visible Account details control (not signed in, or the header changed)'};
  const e = all[all.length - 1];
  window.__flowCreditsCtl = e;
  const r = e.getBoundingClientRect();
  return {x: r.x + r.width / 2, y: r.y + r.height / 2, tag: e.tagName};
})()
"""
OVERLAY_JS = "(() => { const o = document.querySelector('.cdk-overlay-container'); return o ? o.innerText : ''; })()"
CLICK_JS = "(() => { window.__flowCreditsCtl.click(); return 1; })()"
KEY_JS = r"""
(() => { const e = window.__flowCreditsCtl; e.focus();
  for (const t of ['keydown', 'keyup']) e.dispatchEvent(new KeyboardEvent(t, {key: 'Enter', code: 'Enter', bubbles: true}));
  return 1; })()
"""
CLOSE_JS = r"""
(() => { const o = document.querySelector('.cdk-overlay-container'); if (!o) return 'none';
  const b = [...o.querySelectorAll('button, [role=button]')].find(x =>
    /^close$/i.test((x.innerText || '').trim()) || /close/i.test(x.getAttribute('aria-label') || ''));
  if (b) { b.click(); return 'close'; }
  document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', code: 'Escape', bubbles: true}));
  return 'escape'; })()
"""


def parse(text, today=None):
    """-> (balance or None, reset YYYY-MM-DD or None, reset HH:MM or None). Live 12-18: `721 Google Flow credits` /
    `Resets Jan 6 at 9:16 PM` (no year: the next such date from today)."""
    m = re.search(r"([\d,]+)\s*(?:Google\s+)?Flow\s+credits", text or "", re.I)
    bal = int(m.group(1).replace(",", "")) if m else None
    today = today or dt.date.today()
    reset = None
    r = re.search(r"Resets?\s+(?:on\s+)?([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:,?\s+(\d{4}))?", text or "", re.I)
    if r and r.group(1).lower() in MONTHS:
        mon, day = MONTHS[r.group(1).lower()], int(r.group(2))
        year = int(r.group(3)) if r.group(3) else today.year
        d = dt.date(year, mon, day)
        if not r.group(3) and d < today:
            d = dt.date(year + 1, mon, day)
        reset = d.isoformat()
    at = None
    h = re.search(r"Resets?\b[^\n]*?\bat\s+(\d{1,2}):(\d{2})\s*([AP]M)?", text or "", re.I)
    if h:
        hh = int(h.group(1)) % 12 + (12 if (h.group(3) or "").upper() == "PM" else 0) if h.group(3) else int(h.group(1))
        at = f"{hh:02d}:{h.group(2)}"
    return bal, reset, at


def pick_tab(targets):
    tabs = [t for t in targets if t.get("type") == "page" and "flow.google" in t.get("url", "")]
    tabs.sort(key=lambda t: "/edit/" in t.get("url", ""))           # a project page first; any Flow page has the header
    if not tabs:
        raise SystemExit(json.dumps({"error": "no Flow tab open in Chrome"}))
    return tabs[0]["webSocketDebuggerUrl"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--save", action="store_true", help="also clipjob.py credits --set N --src <src>")
    ap.add_argument("--src", default="live read", help="what --save records as the source")
    a = ap.parse_args(argv)
    import websocket  # from `uv run --with websocket-client`
    try:
        url = pick_tab(json.load(urllib.request.urlopen(CDP + "/json/list", timeout=10)))
    except OSError as e:
        print(json.dumps({"error": f"no Chrome on :9222 ({e})"}))
        return 1
    ws = websocket.create_connection(url, timeout=30, suppress_origin=True)
    n = [0]

    def call(method, **params):
        n[0] += 1
        ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == n[0]:
                return msg.get("result", {})

    def ev(expr):
        r = call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        return (r.get("result") or {}).get("value")

    def opened(wait=3.0):
        end = time.time() + wait
        while time.time() < end:
            text = ev(OVERLAY_JS) or ""
            if re.search(r"credits", text, re.I):
                return text
            time.sleep(0.2)
        return ""

    res = {}
    try:
        ctl = ev(FIND_JS) or {"err": "the page answered nothing"}
        if ctl.get("err"):
            res = {"error": ctl["err"]}
        else:
            text, how = "", ""
            for how, step in (("click", lambda: ev(CLICK_JS)),
                              ("mouse", lambda: [call("Input.dispatchMouseEvent", type=t, x=ctl["x"], y=ctl["y"],
                                                      button="left", clickCount=1)
                                                 for t in ("mousePressed", "mouseReleased")]),
                              ("enter", lambda: ev(KEY_JS))):
                step()
                text = opened()
                if text:
                    break
            if not text:
                res = {"error": "the account menu did not open (click, mouse and Enter tried)"}
            else:
                bal, reset, at = parse(text)
                res = {"balance": bal, "reset": reset, "reset_time": at, "text": text.strip()[:600], "how": how}
                if bal is None:
                    res["error"] = "the menu has no 'N Google Flow credits' line"
                for _ in range(3):                                  # the menu is an overlay: gone before anything else
                    res["closed_by"] = ev(CLOSE_JS)
                    time.sleep(0.4)
                    if not re.search(r"credits", ev(OVERLAY_JS) or "", re.I):
                        break
                else:
                    res["warning"] = "the account menu is still open: close it before any click in the page"
    finally:
        ws.close()
    if a.save and res.get("balance") is not None:
        cmd = [sys.executable, CLIPJOB, "credits", "--set", str(res["balance"]), "--src", a.src]
        p = subprocess.run(cmd + (["--reset", res["reset"]] if res.get("reset") else []), capture_output=True, text=True)
        res["saved"] = p.returncode == 0
        if at := res.get("reset_time"):
            subprocess.run([sys.executable, CLIPJOB, "credits", "--plan", f"reset_time={at}"], capture_output=True)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("balance") is not None else 1


if __name__ == "__main__":
    sys.exit(main())
