"""How big libass draws a text: the one place that turns an ASS Fontsize into pixels.

An ASS Fontsize is the height of the font's cell (OS/2 usWinAscent + usWinDescent), not the em Pillow takes: Itim's cell is 1.2 em,
so `Fontsize 48` draws a 40 px em on lines 48 px apart. Bold=1 thickens the strokes and leaves the advance alone. Until 2026-12-23
the subtitle boxes were em-sized x 1.06 and 58 px a line, 1.27x wider and 1.2x taller than the burned text: subs were shrunk,
called stuck and headlines dropped for overlaps that were not there. Checked against rendered frames (Itim 36 / 48 / 58, bold and
not, FredokaSB 36): within 4 px.

drawtext (pills) takes an em size: do not use this there.
"""
import functools
import struct


@functools.lru_cache(maxsize=None)
def em_scale(path):
    """em px drawn per 1 of Fontsize."""
    with open(path, "rb") as f:
        b = f.read()
    n = struct.unpack(">H", b[4:6])[0]
    at = {b[12 + 16 * i:16 + 16 * i]: struct.unpack(">I", b[20 + 16 * i:24 + 16 * i])[0] for i in range(n)}
    em = struct.unpack(">H", b[at[b"head"] + 18:at[b"head"] + 20])[0]
    return em / sum(struct.unpack(">HH", b[at[b"OS/2"] + 74:at[b"OS/2"] + 78]))


@functools.lru_cache(maxsize=None)
def _font(path):
    from PIL import ImageFont
    return ImageFont.truetype(path, 1000)


def width(text, path, size):
    """Drawn width (px, no outline) of one line at this ASS Fontsize. ImportError without Pillow."""
    return _font(path).getlength(text) * size / 1000 * em_scale(path)
