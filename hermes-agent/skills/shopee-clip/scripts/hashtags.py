"""The hashtag set of a Shopee clip: the fixed tags, the product tags, filled up to the 150-character limit.

Fix (2026-12-20): "hashtags อยากให้ใส่มาให้ใกล้ๆ 150 ตัวอักษรกว่านี้ บางทีขาดเยอะเลย และอยากให้ยืนพื้น hashtag
พวกนี้" + the five tags in FIXED. The 100 clips before that had a median of 87 characters: the gate only knew the
maximum. Counting Thai characters is the code's job: IU passes product tags, complete() does the rest.
"""
from itertools import combinations

# Fix's own list, on every clip of every mode. #HappyNewYear is seasonal: it goes only when he says so.
FIXED = ("#ShopeeTH", "#ShopeeVideo", "#HappyNewYear", "#ของดีบอกต่อ", "#ของมันต้องมี")
# True for any product. Kept short on purpose: it closes the last gap, it does not replace product tags.
FILL = ("#รีวิวของดี", "#ป้ายยาของดี", "#ป้ายยา", "#รีวิว")
MAX, MIN = 150, 135


def complete(tags):
    """-> the tags in the order given (strongest first; one that does not fit is left out), filler, the fixed five.
    Running it on its own output changes nothing."""
    fixed = {t.lower() for t in FIXED}
    out, room = [], MAX - len(" ".join(FIXED))
    for t in (tags or "").split():
        if t.startswith("#") and len(t) > 1 and t.lower() not in fixed | {o.lower() for o in out} and len(t) < room:
            out.append(t)
            room -= len(t) + 1
    left = [t for t in FILL if t not in out]
    fits = [c for n in range(len(left) + 1) for c in combinations(left, n) if sum(len(t) + 1 for t in c) <= room]
    return " ".join([*out, *max(fits, key=lambda c: sum(len(t) + 1 for t in c)), *FIXED])


def problems(tags):
    """What complete() cannot repair by itself."""
    out = []
    bad = [t for t in (tags or "").split() if not t.startswith("#") or len(t) == 1 or "#" in t[1:]]
    if bad:
        out.append("not a hashtag (a tag has no space inside, one space between tags): " + " ".join(bad))
    n = len(complete(tags))
    if n < MIN:
        out.append(f"only {n} of {MAX} characters with the fixed tags and filler added: add about {MAX - n} characters "
                   "of PRODUCT tags (type in Thai and English, brand, model, use, who it is for)")
    return out
