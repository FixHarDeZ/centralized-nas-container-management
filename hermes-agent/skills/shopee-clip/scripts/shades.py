#!/usr/bin/env python3
"""shades.py — the shade table of a multi-shade set (lip tubes 01-07, palette pans, a polish set), from the photo.

Why (moleculogy-lipmask-2 2026-12-03): a 7-shade lip-mask set went to Flow with the shades described from memory;
Fix's render came back with 02 pink, 03 beige and tube 07 missing, and the prompt had to be re-packed with a
SHADE COLOUR LOCK written by hand (two scratch scripts + a vision call, ~25 min). The table is now measured
once from the reference, shown on the board as text + a swatch sheet so Fix can match colour to number on
his phone, and pasted into every shot prompt — clipjob.py board / pack / reserve refuse a set without it.

  uv run --with rapidocr-onnxruntime --with numpy --with pillow python shades.py scan WORKDIR/ref1.jpg --n 7
      # OCR finds the labels 01..07; --x 97,223,… gives the column centres instead (labels unreadable)
      # --band 0.75,0.95 = which part of each item's height is the pure shade (default: the lower cap of a tube)
      -> WORKDIR/shades.json + WORKDIR/shades.jpg (send it WITH the board) + the board line + the prompt block
  python3 shades.py set WORKDIR/shades.json 02="deep chocolate brown"   # Fix corrected a name
  python3 shades.py lock WORKDIR/shades.json      # the SHADE COLOUR LOCK block for clip-prompt.md
  python3 shades.py board WORKDIR/shades.json     # the 🎨 line for board.txt

count(text) is the trigger clipjob uses: set wording + a count + a colour word ("เซต 7 สี", "Set 7 สี", "7 เฉด",
"numbered 01 to 07", "seven shades"). A bare "(6 สี)" is a colour CHOICE of one garment, not a set: past
titles hold 5 of those (yuedpao shirts/pants, a nightwear set) and none may trigger.
"""
import colorsys
import json
import os
import re
import sys

WORDS = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
         "eleven": 11, "twelve": 12}
SET_RES = [
    re.compile(r"(?:เซ็?ต|set|ชุด)\s*\[?\s*(\d{1,2})\s*(?:สี|เฉด|shades?|colou?rs?)", re.I),
    re.compile(r"(\d{1,2})\s*เฉด"),
    re.compile(r"numbered\s+0?1\s*(?:to|-|\u2013|through)\s*0?(\d{1,2})", re.I),
    re.compile(r"\b(\d{1,2}|" + "|".join(WORDS) + r")\s+(?:different\s+)?shades\b", re.I),
]
MIN_SET = 3
LOCK_HEAD = "SHADE COLOUR LOCK"
NUM_RE = re.compile(r"^0?(\d{1,2})$")


def count(text):
    """Shade count of a set named in text, or None (no set wording / fewer than MIN_SET)."""
    best = None
    for rx in SET_RES:
        for m in rx.finditer(text or ""):
            g = m.group(1).lower()
            n = WORDS.get(g) or (int(g) if g.isdigit() else 0)
            if n >= MIN_SET:
                best = max(best or 0, n)
    return best


def colour_name(rgb):
    """Plain English for a prompt / Fix: hue family + depth. Rough on purpose — Fix corrects it on the board."""
    r, g, b = (c / 255 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h *= 360
    if v < 0.18:
        return "near-black"
    if s < 0.15:
        return "white" if v > 0.88 else "grey" if v < 0.6 else "light grey"
    if 20 <= h < 50 and s < 0.45:
        fam = "beige nude" if v > 0.6 else "brown"
    elif (h >= 330 or h < 20) and s >= 0.3:
        return lip_name(h, s, v)
    elif h < 45:
        fam = "brown" if v < 0.6 else "orange"
    elif h < 70:
        fam = "yellow" if v > 0.6 else "olive"
    elif h < 170:
        fam = "green"
    elif h < 250:
        fam = "blue"
    elif h < 290:
        fam = "purple"
    elif h < 325:
        fam = "plum" if v < 0.55 else "magenta"
    else:
        fam = "wine" if v < 0.5 else "pink" if s < 0.6 else "rose pink"
    depth = "deep " if v < 0.4 else "dark " if v < 0.55 else "bright " if s > 0.7 and v > 0.75 else \
        "soft " if s < 0.4 and v > 0.7 else ""
    return (depth + fam).strip()


# the red / pink family a lip or nail set lives in: hue bucket x depth (moleculogy 01-07 all fell in 335-001°)
LIP = {"berry": ("plum", "berry", "raspberry pink"), "rose": ("wine", "rose red", "rose pink"),
       "red": ("burgundy", "red", "coral red"), "brick": ("brown red", "brick red", "terracotta")}


def lip_name(h, s, v):
    bucket = "berry" if 330 <= h < 342 else "rose" if 342 <= h < 352 else "brick" if 8 <= h < 20 else "red"
    name = LIP[bucket][0 if v < 0.5 else 1 if v < 0.7 else 2]
    return ("muted " if s < 0.5 else "") + name


def name_set(rgbs):
    """Names for a whole set: distinct where the colours are, + 'the darkest' / 'the lightest' of the set."""
    names = [colour_name(c) for c in rgbs]
    vals = [colorsys.rgb_to_hsv(*(x / 255 for x in c))[2] for c in rgbs]
    for name in set(names):
        idx = [i for i, n in enumerate(names) if n == name]
        if len(idx) > 1:                                  # still a clash: order the clashing ones by depth
            for rank, i in enumerate(sorted(idx, key=lambda i: vals[i])):
                names[i] = f"{name} ({'deeper' if rank < len(idx) / 2 else 'lighter'} {rank + 1}/{len(idx)})"
    if len(rgbs) >= MIN_SET:
        names[vals.index(min(vals))] += ", the darkest of the set"
        names[vals.index(max(vals))] += ", the lightest of the set"
    return names


def hexof(rgb):
    return "#{:02x}{:02x}{:02x}".format(*(int(c) for c in rgb))


def is_bg(p, bg=235):
    return min(p) >= bg


def sample(im, x, half=None, band=(0.75, 0.95)):
    """Median colour of the item standing at column x: its rows that are not background, the `band` part of its
    height (default the lower cap of a tube), over a strip x±half. -> (r, g, b) or None."""
    im = im.convert("RGB")
    w, h = im.size
    half = half or max(3, w // 60)
    px = im.load()
    rows = [y for y in range(h) if not is_bg(px[x, y])]
    if len(rows) < 10:
        return None
    top, bot = rows[0], rows[-1]
    y0, y1 = int(top + (bot - top) * band[0]), int(top + (bot - top) * band[1])
    vals = [px[xx, y] for y in range(y0, y1 + 1) for xx in range(max(0, x - half), min(w, x + half + 1))
            if not is_bg(px[xx, y])]
    if not vals:
        return None
    return tuple(sorted(c[i] for c in vals)[len(vals) // 2] for i in range(3))


def label_columns(path, n):
    """OCR the number labels 1..n -> {num: x centre}. Labels read as '01', '1', 'O1' -> normalised."""
    from rapidocr_onnxruntime import RapidOCR
    found, _ = RapidOCR()(path)
    out = {}
    for box, txt, score in found or []:
        t = txt.strip().upper().replace("O", "0").replace(" ", "")
        m = NUM_RE.match(t)
        if m and 1 <= int(m.group(1)) <= n and float(score) >= 0.5:
            out.setdefault(int(m.group(1)), int(sum(p[0] for p in box) / 4))
    return out


def table(im, xs, band=(0.75, 0.95)):
    """xs: {num: x} -> [{num:'01', x, hex, rgb, name}] in number order (None rgb = nothing sampled)."""
    out = []
    for num in sorted(xs):
        rgb = sample(im, xs[num], band=band)
        out.append({"num": f"{num:02d}", "x": xs[num], "rgb": list(rgb) if rgb else None,
                    "hex": hexof(rgb) if rgb else None, "name": None})
    got = [o for o in out if o["rgb"]]
    for o, name in zip(got, name_set([tuple(o["rgb"]) for o in got])):
        o["name"] = name
    return out


def lock_block(shades):
    lines = [f"{LOCK_HEAD} (critical — copy each colour from the reference item BY ITS NUMBER, never reshuffle them):",
             "; ".join(f"{s['num']} = {s['name']}" for s in shades) + ".",
             "Each number keeps ITS OWN colour exactly as the attached reference shows for that number: never swap two "
             "shades, never make them all the same colour, never drop a number — all "
             f"{len(shades)} are present, in the reference order {shades[0]['num']} → {shades[-1]['num']}."]
    return "\n".join(lines)


def board_line(shades):
    return "🎨 เฉดสี (เทียบรูป shades.jpg): " + " · ".join(f"{s['num']}={s['name']}" for s in shades)


def lock_problems(prompt, shades):
    """pack / reserve: the prompt must carry the lock with every number = its (possibly Fix-corrected) name."""
    if LOCK_HEAD not in prompt:
        return [f"no '{LOCK_HEAD}' block"]
    miss = [f"{s['num']} = {s['name']}" for s in shades if f"{s['num']} = {s['name']}" not in prompt]
    return [f"missing {', '.join(miss)}"] if miss else []


def swatch_sheet(im, shades, out):
    from PIL import Image, ImageDraw
    im = im.convert("RGB")
    w, h = im.size
    col = max(60, w // max(len(shades), 1))
    th = min(h, 360)
    canvas = Image.new("RGB", (col * len(shades), th + 120), "white")
    d = ImageDraw.Draw(canvas)
    for i, s in enumerate(shades):
        x0 = max(0, s["x"] - col // 2)
        strip = im.crop((x0, 0, min(w, x0 + col), h)).resize((col, th))
        canvas.paste(strip, (i * col, 0))
        if s["rgb"]:
            d.rectangle((i * col + 4, th + 6, (i + 1) * col - 4, th + 60), fill=tuple(s["rgb"]))
        d.text((i * col + 6, th + 66), s["num"], fill="black")
        d.text((i * col + 6, th + 84), (s["name"] or "?").split(",")[0].split(" (")[0][:18], fill="black")
        d.text((i * col + 6, th + 100), s["hex"] or "", fill="grey")
    canvas.save(out, quality=90)
    return out


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        sys.exit(__doc__)
    cmd = argv.pop(0)
    if cmd == "scan":
        from PIL import Image
        ref = argv.pop(0)
        opts = dict(zip(argv[::2], argv[1::2]))
        n = int(opts.get("--n", 0))
        band = tuple(float(x) for x in opts.get("--band", "0.75,0.95").split(","))
        if opts.get("--x"):
            xs = {i: int(x) for i, x in enumerate(opts["--x"].split(","), 1)}
            n = n or len(xs)
        else:
            if not n:
                sys.exit("scan needs --n <count> (or --x with one column per shade)")
            xs = label_columns(ref, n)
            miss = [f"{i:02d}" for i in range(1, n + 1) if i not in xs]
            if miss:
                sys.exit(f"labels not read: {', '.join(miss)} (found {xs}) — give every column: --x x1,x2,… "
                         f"(left to right = 01..{n:02d}), measured on {ref}")
        im = Image.open(ref)
        shades = table(im, xs, band)
        empty = [s["num"] for s in shades if not s["rgb"]]
        if empty:
            sys.exit(f"nothing sampled at {', '.join(empty)} — check --x / --band on {ref}")
        wd = os.path.dirname(os.path.abspath(ref))
        data = {"n": n, "ref": os.path.basename(ref), "band": list(band), "shades": shades}
        save(os.path.join(wd, "shades.json"), data)
        sheet = swatch_sheet(im, shades, os.path.join(wd, "shades.jpg"))
        print(f"-> {os.path.join(wd, 'shades.json')} + {sheet}")
        print(board_line(shades))
        print(lock_block(shades))
        print("NEXT: put the 🎨 line in board.txt and send shades.jpg WITH the board — Fix corrects a name there "
              "(shades.py set … NN=\"name\"); the lock block goes into every shot prompt")
        return 0
    path = argv.pop(0)
    data = load(path)
    if cmd == "set":
        for kv in argv:
            num, name = kv.split("=", 1)
            num = f"{int(num):02d}"
            hit = [s for s in data["shades"] if s["num"] == num]
            if not hit:
                sys.exit(f"no shade {num} in {path}")
            hit[0]["name"] = name.strip().strip('"')
            hit[0]["fixed_by"] = "Fix"
        save(path, data)
        print(board_line(data["shades"]))
        return 0
    if cmd == "lock":
        print(lock_block(data["shades"]))
        return 0
    if cmd == "board":
        print(board_line(data["shades"]))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
