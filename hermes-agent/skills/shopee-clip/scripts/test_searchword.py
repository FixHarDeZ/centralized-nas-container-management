"""searchword.py on real product names and listing titles (Fix 2026-12-25)."""
import pytest
import searchword as w


def test_the_example_fix_gave():
    """«งาน HDD ก็ยิงว่า WD 2 TB EXT HDD 2.5 My Passport», from the listing title and from the job's name."""
    for t in ("ลองดู WD 2 TB EXT HDD 2.5'' MY PASSPORT BLACK (BG6U0020BBK - A0187777", "WD 2 TB EXT HDD 2.5'' MY PASSPORT BLACK (BG6U0020BBK)"):
        assert w.keyword(t).lower() == "wd 2 tb ext hdd 2.5 my passport"


@pytest.mark.parametrize("name, words", [
    ("ชั้นรถเข็น 4 ชั้น พับเก็บได้ พร้อมล้อเลื่อน+ที่จับ", "ชั้นรถเข็น 4 ชั้น พับเก็บได้"),
    ("SAMSUNG Essential G3 27 นิ้ว LS27HG310EEXXT 144Hz", "SAMSUNG Essential G3 27 นิ้ว 144Hz"),
    ("MSI GeForce RTX 5070 Ti VENTUS 3X OC 16GB GDDR7", "MSI GeForce RTX 5070 Ti VENTUS 3X OC 16GB GDDR7"),
    ("ASUS ROG STRIX RTX5070TI OC 16GB GDDR7", "ASUS ROG STRIX RTX5070TI OC 16GB GDDR7"),
    ("WD HDD ฮาร์ดดิสก์ 3.5 นิ้ว 1TB/2TB/3TB/4TB", "WD HDD ฮาร์ดดิสก์ 3.5 นิ้ว"),
    ("โต๊ะพับกลางแจ้ง โต๊ะแคมป์ปิ้ง 90/120 ซม.", "โต๊ะพับกลางแจ้ง โต๊ะแคมป์ปิ้ง"),
    ("Resident Evil Requiem Anniversary Edition (PS5)", "Resident Evil Requiem Anniversary Edition PS5"),
    ("SWITCH-2 THE DUSKBLOODS (R2/JP) (ENG) PRE-ORDER 18 MAR 2027", "SWITCH-2 THE DUSKBLOODS"),
    ("MICROSOFT Notebook Surface Pro 12 X2 Plus/16/256 (EP2-76050) Platinum", "MICROSOFT Notebook Surface Pro 12 X2 Plus"),
    ("【100% ไม่ติดขัด】ปืนยิงตะปู 🔥 ลดเสียงรบกวน", "ปืนยิงตะปู ลดเสียงรบกวน"),
    ("Game", "Game")])
def test_codes_options_and_selling_words_go(name, words):
    assert w.keyword(name) == words


def test_a_name_that_leaves_nothing_falls_to_the_title_and_a_long_one_is_cut_at_a_word():
    assert w.keyword("(H)", "ลองดู เข็มขัดยางยืด") == "เข็มขัดยางยืด"
    assert w.keyword("", "") == ""
    s = w.keyword("กล่อง " * 40)
    assert len(s) <= w.MAX and s.endswith("กล่อง")
