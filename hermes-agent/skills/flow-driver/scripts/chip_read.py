#!/usr/bin/env python3
"""The ONE way to say which pictures hang in Flow's prompt box: find the live box, read the chips inside it, shoot them, name them by pixels.

chashu-hands-10s 2026-12-28: `document.querySelectorAll('img')` with a `top` window took two thumbnails of the media grid (another job's shot 2) for a
"stray vertical chip that survives a reload". Fix was asked twice to delete a picture that was in no box; 37 minutes. The grid uses the same alt text as a chip.

    uv run -q --no-project --with websocket-client,pillow,numpy python -I chip_read.py --out <workdir>/chipsK.json \\
        --expect ref1.jpg [--expect <character>.jpg] [--expect <start frame>] [--pool-dir /opt/data/clips/characters]

Read only: clicks nothing, costs nothing. `clipjob.py reserve --chips` takes this file and no other. The rows and the exit codes are chipcheck.py's:
0 = every expected picture is in the box and nothing else, 1 = a wrong / missing / extra one, 3 = two look too alike, 4 = the chips could not be read.
5 = no live prompt box on the page (wrong tab, an /edit/ page, still loading): that says NOTHING about the chips.
"""
import argparse
import base64
import datetime as dt
import io
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # -I leaves the script's folder out
import chipcheck  # noqa: E402

CDP = os.environ.get("CDP_HTTP", "http://127.0.0.1:9222")
HOST = os.environ.get("FLOW_HOST", "flow.google.com")
READER = "chip_read"
SCALE = 3
# the editor is the anchor: a hidden second editor has no width, the box is an ancestor of the live one, the grid never is
READ_JS = r"""(() => {
  const eds = [...document.querySelectorAll('div.ProseMirror, div[contenteditable=true]')].filter(e => e.getBoundingClientRect().width > 0);
  const boxOf = e => e.closest('flow-prompt-box') || e.closest('flow-base-prompt-box') || e.closest('.base-prompt-box') || e.closest('[class*=prompt-box]');
  const ed = eds.find(boxOf);
  if (!ed) return JSON.stringify({url: location.href, editors: eds.length, box: null});
  const box = boxOf(ed);
  const row = i => { const r = i.getBoundingClientRect(); return {alt: i.alt, src: i.currentSrc || i.src, nw: i.naturalWidth, nh: i.naturalHeight, x: r.x, y: r.y, w: r.width, h: r.height}; };
  const pics = [...box.querySelectorAll('img')].map(row).filter(r => r.w >= 24 && r.h >= 24);
  const other = [...document.querySelectorAll('img')].filter(i => !box.contains(i) && /ingredient image/i.test(i.alt || '') && i.getBoundingClientRect().width > 0).length;
  return JSON.stringify({url: location.href, box: box.tagName.toLowerCase() + (box.className ? '.' + String(box.className).split(' ')[0] : ''), pics, other,
                         text: (ed.innerText || '').trim().length});
})()"""
BYTES_JS = """(async () => { try { const b = await (await fetch(%s)).blob(); if (!/^image/.test(b.type)) return '';
  const a = new Uint8Array(await b.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode(...a.subarray(i, i + 32768));
  return btoa(s); } catch (e) { return ''; } })()"""


class Page:
    def __init__(self, url):
        import websocket
        self.ws, self.n = websocket.create_connection(url, timeout=30, suppress_origin=True), 0

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                return msg.get("result") or {}

    def js(self, expr, wait=False):
        return (self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=wait).get("result") or {}).get("value")


def stop(why):
    print(json.dumps({"reader": READER, "ok": False, "box": None, "next": why}, ensure_ascii=False, indent=1))
    raise SystemExit(5)


def pick_tab(tabs):
    """The project page, never an /edit/ one. Two of them: nobody knows which box Start belongs to."""
    flow = [t for t in tabs if t.get("type") == "page" and HOST in t.get("url", "")]
    good = [t for t in flow if "/project/" in t["url"] and "/edit/" not in t["url"]]
    if len(good) == 1:
        return good[0]
    stop(f"{len(good)} project tabs without /edit/ (Flow pages: {[t['url'][-60:] for t in flow]}): leave exactly one open "
         f"(`curl {CDP}/json/close/<id>`, or Page.navigate the /edit/ tab to its project root), wait 15 s, run this again")


def read(page):
    return json.loads(page.js(READ_JS) or "{}")


def same(a, b):
    return len(a) == len(b) and all(p["src"] == q["src"] and all(abs(p[k] - q[k]) < 1.5 for k in "xywh") for p, q in zip(a, b))


def shoot(page, tries=4):
    """-> (what the box holds, [one picture per chip]). The rects are read before AND after the capture: a box that moves in between gives a wrong crop."""
    from PIL import Image
    for _ in range(tries):
        got = read(page)
        if not got.get("box"):
            time.sleep(1.5)
            continue
        pics = got["pics"]
        if not pics:
            return got, []
        x0, y0 = min(p["x"] for p in pics) - 4, min(p["y"] for p in pics) - 4
        x1, y1 = max(p["x"] + p["w"] for p in pics) + 4, max(p["y"] + p["h"] for p in pics) + 4
        data = page.call("Page.captureScreenshot", format="png", clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0, "scale": SCALE}).get("data")
        if data and same(pics, read(page).get("pics") or []):
            im = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
            s = im.width / (x1 - x0)
            return got, [im.crop((round((p["x"] - x0) * s), round((p["y"] - y0) * s), round((p["x"] - x0 + p["w"]) * s), round((p["y"] - y0 + p["h"]) * s))) for p in pics]
        page.call("Page.bringToFront")
        time.sleep(1)
    if not got.get("box"):
        stop(f"no live prompt box on {got.get('url')} (editors with a width: {got.get('editors', 0)}): the page is still loading, a picker covers it or it is another "
             "page. Wait 10 s and run this again; it says nothing about the chips")
    return got, None


def own_bytes(page, src):
    """The chip's picture itself, when its crop matched nothing (a cover over it, a dark frame)."""
    from PIL import Image
    try:
        return Image.open(io.BytesIO(base64.b64decode(page.js(BYTES_JS % json.dumps(src), wait=True) or ""))).convert("RGB")
    except (OSError, ValueError):
        return None


def judge(page, got, crops, expect, pool):
    """chipcheck.check on the crops; a chip that is not `match` gets a second look at its own bytes."""
    chips = [(f"chip{i + 1}", chipcheck.trim_dark(im)) for i, im in enumerate(crops)]
    res, rc = chipcheck.check(chips, expect, pool)
    if rc and chips:
        own = set()
        for i, r in enumerate(res["chips"]):
            if r["verdict"] in ("no-match", "unsure") and (im := own_bytes(page, got["pics"][i]["src"])):
                chips[i] = (chips[i][0], im)
                own.add(i)
        res, rc = chipcheck.check(chips, expect, pool)
        # chipcheck reads "nothing matched" as a crop that is off. These pictures come from the box itself: with their own bytes read they are strays
        if rc == 4 and own == set(range(len(chips))):
            rc, res["next"] = 1, "every picture in the box is a stray: remove each with its cancel icon (hover, real click), attach the expected files, run this again"
        elif rc == 4:                       # a character chip's address answers a page, not a picture: nobody has its bytes
            res["next"] = "no picture in the box matches an expected file and its own bytes cannot be read: ONE vision read of the box, then fix the attach or go on"
    return res, rc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--expect", action="append", required=True, help="every file that must be in the box")
    ap.add_argument("--pool", action="append", default=[])
    ap.add_argument("--pool-dir")
    ap.add_argument("--out", help="chipsK.json for `clipjob.py reserve --chips`")
    a = ap.parse_args(argv)
    if a.out and os.path.exists(a.out):     # exit 5, a crash: the answer of an earlier box must not stand there for `reserve`
        os.remove(a.out)
    pool = list(a.pool)
    if a.pool_dir:
        pool += sorted(os.path.join(a.pool_dir, f) for f in os.listdir(a.pool_dir)
                       if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not f.startswith("_"))
    try:
        with urllib.request.urlopen(CDP + "/json/list", timeout=10) as r:
            tabs = json.load(r)
    except OSError as e:
        stop(f"Chrome does not answer on {CDP} ({e}): flow_chrome.py up <project url>")
    page = Page(pick_tab(tabs)["webSocketDebuggerUrl"])
    got, crops = shoot(page)
    if crops is None:
        res, rc = {"ok": False, "chips": [], "next": "the box kept moving or could not be captured: close the picker / settings panel, run this again"}, 4
    else:
        res, rc = judge(page, got, crops, [os.path.abspath(p) for p in a.expect], [os.path.abspath(p) for p in pool])
    for r, p in zip(res["chips"], got["pics"]):
        r.update(alt=p["alt"], at=[round(p[k]) for k in "xywh"], size=[p["nw"], p["nh"]])
    out = {"reader": READER, "box": got["box"], "in_box": len(got["pics"]), "grid_pictures_ignored": got.get("other", 0), "url": got["url"],
           "read_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **res}
    if not got["pics"]:
        out["next"] = ("the prompt box holds NO picture: there is nothing to delete, whatever the page shows below it (the media grid keeps other jobs' pictures). "
                       "Attach the expected files, run this again")
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
