#!/usr/bin/env python3
"""refshape — the product's outline measured on its reference photo (PIL only: the container has no numpy).

caspace-duo 2026-12-18: the ref showed an iPhone Duo case w/h ≈ 0.73 with its MagSafe ring standing open past the
left edge; IU wrote `about twice as tall as it is wide` (0.5) and `firmly attached to the back`, Flow drew a tall
slab with a ring that came and went. The 12-17 outline rule only asked for a fraction in words, not the right one.

measure(path) -> {"aspect": body w/h, "protrude": how far a part sticks out of the body (share of the body's size),
                  "side": where it sticks out, "why": None}
              or {"aspect": None, "why": "<reason>"} — the caller abstains, never refuses, on a None aspect.
The body = rows / columns where the filled product mask is at least SOLID of its fullest row / column, so a thin
ring, strap or kickstand standing out of the outline is not counted in the outline (it is the protrusion).
"""
import sys

SIZE = 240          # measured at this long side: ~57k pixels, the pure-Python component pass stays well under 1 s
SOLID = 0.6
DOMINANT = 0.7      # the biggest part holds this share of the mask, else a sheet of several items: abstain
TRIM = 0.01         # a 1 px grey frame line round the photo (caspace-duo, slimcase combo) stops the edge flood


def _mask(path):
    from PIL import Image, ImageChops, ImageDraw
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    from presenter_fx import border_bg
    im = Image.open(path).convert("RGB")
    t = max(2, round(min(im.size) * TRIM))
    im = im.crop((t, t, im.width - t, im.height - t))
    s = SIZE / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))))
    pad = 4
    big = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), border_bg(im))
    big.paste(im, (pad, pad))
    ImageDraw.floodfill(big, (0, 0), (255, 0, 255), thresh=38)
    diff = ImageChops.difference(big, Image.new("RGB", big.size, (255, 0, 255))).convert("L")
    diff = diff.crop((pad, pad, pad + im.width, pad + im.height))
    w, h = diff.size
    px = diff.load()
    return [[px[x, y] > 8 for x in range(w)] for y in range(h)], w, h


def _largest(m, w, h):
    seen = [[False] * w for _ in range(h)]
    best, total = [], 0
    for y0 in range(h):
        for x0 in range(w):
            if not m[y0][x0] or seen[y0][x0]:
                continue
            seen[y0][x0] = True
            st, comp = [(y0, x0)], []
            while st:
                y, x = st.pop()
                comp.append((y, x))
                for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= yy < h and 0 <= xx < w and m[yy][xx] and not seen[yy][xx]:
                        seen[yy][xx] = True
                        st.append((yy, xx))
            total += len(comp)
            if len(comp) > len(best):
                best = comp
    return best, total


def measure(path):
    try:
        m, w, h = _mask(path)
        on = [(y, x) for y in range(h) for x in range(w) if m[y][x]]
        if not on:
            return {"aspect": None, "why": "nothing left after the background flood"}
        ys, xs = [p[0] for p in on], [p[1] for p in on]
        if max(xs) - min(xs) + 1 > 0.97 * w and max(ys) - min(ys) + 1 > 0.97 * h:
            return {"aspect": None, "why": "no plain background round the product (gradient / scene)"}
        comp, total = _largest(m, w, h)
        if len(comp) < DOMINANT * total:
            return {"aspect": None, "why": f"several items in the photo (biggest = {len(comp) / total:.0%})"}
        rows, cols = {}, {}
        for y, x in comp:
            a, b = rows.get(y, (x, x))
            rows[y] = (min(a, x), max(b, x))
            a, b = cols.get(x, (y, y))
            cols[x] = (min(a, y), max(b, y))
        # filled = inside its own row span AND its own column span (a clear case's see-through middle counts)
        cnt_x, cnt_y = {}, {}
        for y, (x0, x1) in rows.items():
            for x in range(x0, x1 + 1):
                c = cols.get(x)
                if c and c[0] <= y <= c[1]:
                    cnt_x[x] = cnt_x.get(x, 0) + 1
                    cnt_y[y] = cnt_y.get(y, 0) + 1
        mx, my = max(cnt_x.values()), max(cnt_y.values())
        bx = [x for x, n in cnt_x.items() if n >= SOLID * mx]
        by = [y for y, n in cnt_y.items() if n >= SOLID * my]
        bx0, bx1, by0, by1 = min(bx), max(bx), min(by), max(by)
        bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
        out = {"left": bx0 - min(cols), "right": max(cols) - bx1, "top": by0 - min(rows), "bottom": max(rows) - by1}
        side = max(out, key=out.get)
        protrude = out[side] / (bw if side in ("left", "right") else bh)
        return {"aspect": round(bw / bh, 3), "protrude": round(protrude, 3), "side": side, "why": None,
                "body": [bw, bh]}
    except Exception as e:  # a broken measurement abstains, it never becomes a refusal
        return {"aspect": None, "why": f"measure failed: {type(e).__name__}: {e}"}


FRACTIONS = [(1 / 4, "a quarter"), (1 / 3, "a third"), (1 / 2, "half"), (2 / 3, "two-thirds"),
             (3 / 4, "three-quarters"), (1.0, "")]


def words(aspect):
    """w/h -> the outline in words, nearest listed fraction: 0.73 -> 'about three-quarters as wide as it is tall'."""
    import math
    v, dims = (aspect, ("wide", "tall")) if aspect <= 1 else (1 / aspect, ("tall", "wide"))
    frac = min(FRACTIONS, key=lambda f: abs(math.log(f[0] / v)))[1]
    return f"about {frac + ' ' if frac else ''}as {dims[0]} as it is {dims[1]}"


if __name__ == "__main__":
    import json
    for p in sys.argv[1:]:
        r = measure(p)
        if r.get("aspect"):
            r["words"] = words(r["aspect"])
        print(json.dumps({"file": p, **r}, ensure_ascii=False))
