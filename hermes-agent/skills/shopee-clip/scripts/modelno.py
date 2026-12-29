#!/usr/bin/env python3
"""A model number in our words against the listing title. comset-mkt-02g2 2026-12-28: the ad card's block letters were read as MKT-02G2, the listing Fix
sent says MKT-0262, and the wrong one went out on the cover, in the caption and in the search words. A number is wrong when the title has another one of
the same family (same letters in front: MKT, RTX, B) and not ours. A number whose family the title does not name is not judged. Stdlib only.

  modelno.py "<listing title>" "<our text>"
"""
import re
import sys

# letters, then the number: MKT- 0262, RTX 5060, SM-G991, B850. The number starts with a digit and has 3 characters or more
FAMILY = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]{1,8})(\s*-\s*|\s)?(\d[0-9A-Za-z]{2,})(?![A-Za-z0-9])")
# spec units are speccheck.py's: 5000mAh, 100W; a year is no model
UNIT = re.compile(r"^\d+(?:gb|tb|mb|mah|wh|w|v|hz|khz|ghz|mhz|mm|cm|ml|kg|g|m|k|p|rpm|nits|dpi|lm|pa|btu|pcs|fps|in|inch)$|^(?:19|20)\d\d$", re.I)
WORDS = {"up", "to", "for", "the", "and", "in", "of", "over", "size", "pack", "set", "only", "max", "from", "x", "with", "at", "by", "no"}


def flat(text):
    return re.sub(r"[\W_]+", "", str(text or "")).lower()


def numbers(text):
    """-> [(family, number, as written)]"""
    out = []
    for m in FAMILY.finditer(str(text or "")):
        fam, num = m.group(1).lower(), m.group(3)
        if fam in WORDS or UNIT.match(num) or len(re.findall(r"\d", num)) < 2 or len(fam) == 1 and m.group(2):     # #M2NVMe is no model
            continue
        out.append((fam, num.lower(), m.group(0)))
    return out


def wrong(title, text):
    """-> [(what our text says, what the listing says)], each once"""
    listed, whole, out = numbers(title), flat(title), {}
    for fam, num, raw in numbers(text):
        if fam + num in whole:
            continue
        theirs = [r for f, n, r in listed if f == fam]
        if theirs and raw not in out:
            out[raw] = " / ".join(dict.fromkeys(re.sub(r"\s*-\s*", "-", r) for r in theirs))
    return list(out.items())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(wrong(*sys.argv[1:]))
