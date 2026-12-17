#!/usr/bin/env python3
"""Set an Omni shot's length in Flow's prompt bar and read it back (0 credits, nothing is submitted).

  uv run -q --no-project --with websocket-client python -I flow_settings.py --seconds 10 [--read]

Prerequisite: Chrome on 127.0.0.1:9222 (`flow_chrome.py up`) with the Flow project page open (/project/<id>, not a clip's
/edit/<id> page). Run it BEFORE typing the prompt. hyundai-pliers-1217: the 10 s slider "never stuck" over several
hand-written CDP calls and Fix took the shot over; the panel only lives inside one evaluate, so this script opens it,
writes the slider (its value is seconds - 3) and reads the `N Sec` label and the `Generating will use N credits` line in
ONE `Runtime.evaluate`. A slider that does not follow falls back to the saved prompt-box settings
(localStorage `flow-prompt-box-settings`.videoDuration) and a reload, then reads the trigger (`Video · 360p · 10s`).
`--read` only reads. Prints one JSON line {"seconds", "label", "credits", "trigger", "how"}; exit 0 = Flow shows the
asked seconds, 2 = it does not (never submit then), 1 = no page / no control (Lite has no length: nothing to set).
"""
import argparse
import json
import re
import sys
import time
import urllib.request

CDP = "http://127.0.0.1:9222"
STORE = "flow-prompt-box-settings"

PANEL_JS = r"""
(async (want) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const trig = document.querySelector('[aria-label="Settings trigger"]');
  if (!trig) return {err: 'no Settings trigger in the prompt bar'};
  const r = trig.getBoundingClientRect();
  if (!r.width) return {err: 'the Settings trigger is 0x0 (this layout renders no panel)'};
  const before = trig.innerText.trim();
  let s = document.querySelector('input.mdc-slider__input');
  const opened = !s;
  if (opened) {
    trig.click();
    for (let i = 0; i < 30 && !(s = document.querySelector('input.mdc-slider__input')); i++) await sleep(100);
  }
  const read = () => {
    const lab = document.querySelector('.duration-slider-value');
    const m = document.body.innerText.match(/Generating will use (\d+) credits/);
    return {label: lab ? lab.innerText.trim() : '', credits: m ? +m[1] : null, value: s ? s.value : null};
  };
  if (!s) { if (opened) trig.click(); return {err: 'no length slider in the panel (Lite, or the button-row rendering)', trigger: before}; }
  if (want) {
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    set.call(s, String(want - 3));
    s.dispatchEvent(new Event('input', {bubbles: true}));
    s.dispatchEvent(new Event('change', {bubbles: true}));
    for (let i = 0; i < 15 && read().label !== want + ' Sec'; i++) await sleep(100);
  }
  const out = {...read(), before};
  trig.click();                                    // close it the way it opened (Escape is not the close)
  await sleep(300);
  out.trigger = trig.innerText.trim();
  return out;
})(%s)
"""

STORE_JS = """
(() => { const o = JSON.parse(localStorage.getItem('%s') || '{}'); o.videoDuration = %d;
         localStorage.setItem('%s', JSON.stringify(o)); return o; })()
"""

TRIGGER_JS = "(() => { const t = document.querySelector('[aria-label=\"Settings trigger\"]'); return t ? t.innerText.trim() : ''; })()"


def pick_tab(targets):
    """The Flow project page (not a clip's /edit/ page). None or several = refuse: the wrong tab would be set."""
    tabs = [t for t in targets if t.get("type") == "page" and "flow.google" in t.get("url", "")
            and "/project/" in t.get("url", "") and "/edit/" not in t.get("url", "")]
    if len(tabs) != 1:
        raise SystemExit(f"need exactly one open Flow project page (/project/<id>), found {len(tabs)}")
    return tabs[0]["webSocketDebuggerUrl"]


def shows(res, seconds):
    """Flow itself shows the asked length: the panel label, else the closed trigger's `… · Ns`."""
    m = re.search(r"·\s*(\d+)s\b", res.get("trigger") or "")       # "Video · 360p · 10s\ncrop_9_16\nx1" (live 12-17)
    return res.get("label") == f"{seconds} Sec" or bool(m and int(m.group(1)) == seconds)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seconds", type=int, required=True)
    ap.add_argument("--read", action="store_true", help="read only, set nothing")
    a = ap.parse_args(argv)
    if not 3 <= a.seconds <= 10:
        raise SystemExit("--seconds is 3-10 (11-15 bill at double rate; clipjob plans 3-10)")
    import websocket  # from `uv run --with websocket-client`
    try:
        url = pick_tab(json.load(urllib.request.urlopen(CDP + "/json/list", timeout=10)))
    except OSError as e:
        print(json.dumps({"error": f"no Chrome on :9222 ({e}); flow_chrome.py up first"}))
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

    try:
        call("Page.bringToFront")
        res = ev(PANEL_JS % ("0" if a.read else a.seconds)) or {"err": "the panel script returned nothing"}
        res["how"] = "read" if a.read else "slider"
        if not a.read and not res.get("err") and not shows(res, a.seconds):
            ev(STORE_JS % (STORE, a.seconds, STORE))       # the slider did not follow: saved settings + reload
            call("Page.reload")
            for _ in range(40):
                time.sleep(0.5)
                if ev(TRIGGER_JS):
                    break
            time.sleep(1)
            res = {**(ev(PANEL_JS % "0") or {}), "how": "localStorage + reload"}
    finally:
        ws.close()
    res["seconds"] = a.seconds
    print(json.dumps(res, ensure_ascii=False))
    if res.get("err"):
        return 1
    return 0 if a.read or shows(res, a.seconds) else 2


if __name__ == "__main__":
    sys.exit(main())
