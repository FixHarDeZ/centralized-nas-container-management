import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hashtags as h

# rows of the clip log, 2026-12-18..20
SENT = ["#Zentor #มีดคัตเตอร์ #คัตเตอร์อเนกประสงค์ #มีดอเนกประสงค์ #ของมันต้องมี #ของดีบอกต่อ #รีวิวของดี #ShopeeTH",
        "#HOCO #PM150 #PowerBank #พาวเวอร์แบงค์ #แบตสำรอง #ชาร์จเร็ว #มีสายในตัว #ShopeeTH",
        "#IntoTheDead #OurDarkestDays #NintendoSwitch2 #Switch2 #เกมสยองขวัญ #เกมเอาชีวิตรอด #เกมเมอร์ #ของดีบอกต่อ",
        "#เคสไอโฟน #CASPACE #เคสMagSafe #รีวิวเคส #ป้ายยาของดี"]


def test_fixed_tags_are_fixs_own_list():
    assert h.FIXED == ("#ShopeeTH", "#ShopeeVideo", "#HappyNewYear", "#ของดีบอกต่อ", "#ของมันต้องมี")


def test_real_sets_get_the_fixed_tags_and_come_close_to_150():
    for raw in SENT:
        out = h.complete(raw)
        assert h.problems(raw) == [] and h.MIN <= len(out) <= h.MAX, out
        assert out.split()[-5:] == list(h.FIXED) and out.split()[0] == raw.split()[0]
        assert len({t.lower() for t in out.split()}) == len(out.split())
        assert h.complete(out) == out            # a revision passes the logged set again


def test_too_many_tags_lose_the_last_ones_never_a_fixed_one():
    out = h.complete(" ".join(f"#สินค้าตัวที่{n:02d}" for n in range(20)))
    assert len(out) <= h.MAX and "#สินค้าตัวที่00" in out and "#สินค้าตัวที่19" not in out
    assert set(h.FIXED) <= set(out.split())


def test_a_fixed_tag_in_another_case_is_not_doubled():
    assert h.complete("#shopeeth #A").lower().split().count("#shopeeth") == 1


def test_refusals_name_what_is_missing():
    assert "PRODUCT tags" in h.problems("#REMAX #PowerBank #แบตสำรอง #ShopeeTH")[0]
    assert "ergonomic" in h.problems(SENT[0] + " #คีย์บอร์ด ergonomic")[0]
    assert h.problems("") and h.problems(SENT[0] + " #a#b")
