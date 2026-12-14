"""photopick.py: what counts as a price, and the badge under it goes with it (no wedge of its colour left behind)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import photopick as pp  # noqa: E402


@pytest.mark.parametrize("text,hit", [("฿1,290", True), ("B1,290", True), ("6,990.-", True), ("50% OFF", True), ("SALE", True),
                                      ("ส่วนลด 10", True), ("99.9%", False), ("10,000", False), ("BPA FREE", False),
                                      ("120 pcs", False), ("B12", False), ("B760", False), ("RTX 4060", False)])
def test_only_a_price_or_a_promo_is_painted(text, hit):
    assert pp.promo(text) is hit


def test_the_whole_badge_goes_and_the_product_stays(tmp_path):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    im = np.full((600, 600, 3), 240, np.uint8)
    im[200:500, 250:350] = (60, 60, 60)                                   # the product
    im[40:120, 400:580] = (40, 60, 238)                                   # a red badge
    cv2.putText(im, "SALE", (425, 95), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 3)
    src, out = str(tmp_path / "a.png"), str(tmp_path / "ref1.jpg")
    cv2.imwrite(src, im)
    pp.paint(src, {"boxes": [{"box": [425, 62, 540, 98], "text": "SALE"}]}, out)
    got = cv2.imread(out).astype(int)
    assert np.abs(got[30:130, 390:590] - 240).max() < 25                  # nothing of the badge is left
    assert np.abs(got[220:480, 270:330] - 60).max() < 12
