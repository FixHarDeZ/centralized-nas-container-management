"""sub_linecheck verdict: a 2-line Thai event whose marks bridge the rows still passes on its line bodies."""
import importlib.util
import os

_spec = importlib.util.spec_from_file_location(
    "sub_linecheck", os.path.join(os.path.dirname(os.path.abspath(__file__)), "sub_linecheck.py"))
slc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(slc)


def rows(*spans):
    """(y0, y1, n_lit) spans -> lit rows (contiguous rows inside each span)."""
    out = []
    for y0, y1, n in spans:
        out += [(y, n, 200, 200 + n) for y in range(y0, y1 + 1)]
    return sorted(out)


# ps5-discdrive event 3 (2026-11-23): one lit band 722-816, bodies 738-756 / 787-804
BRIDGED = rows((722, 737, 8), (738, 756, 200), (757, 786, 10), (787, 804, 180), (805, 816, 8))


def test_bridged_two_lines_pass():
    ok, note = slc.verdict(BRIDGED, 2)
    assert ok and "bridge" in note and "31px" in note


def test_two_real_bands_pass_without_note():
    assert slc.verdict(rows((728, 756, 150), (766, 804, 160)), 2) == (True, "")


def test_one_body_for_two_lines_fails():
    # the second line was lost (cut/one long line): one band, one dense body
    assert slc.verdict(rows((722, 737, 8), (738, 760, 200), (761, 770, 8)), 2)[0] is False


def test_bodies_too_close_fail():
    ok, note = slc.verdict(rows((738, 756, 200), (757, 763, 10), (764, 780, 190)), 2)
    assert not ok and "apart" in note


def test_extra_band_still_fails():
    # a long line wrapped into 2 bands where 1 was wanted
    assert slc.verdict(rows((728, 756, 150), (766, 804, 160)), 1)[0] is False


def test_gap_sample_empty():
    assert slc.verdict([], 0) == (True, "")
    assert slc.verdict(rows((766, 804, 160)), 0)[0] is False


def test_a_sub_moved_off_the_product_is_read_where_it_was_drawn(tmp_path):
    """matikaili-21v 2026-11-27: post_presenter moved 'ถอดล้อ ถอดน็อต / เจาะรูในบ้าน' to bottom y 672 with its own
    MarginV; read at the style band (680-1060) it counted bands=0 and failed."""
    ass = tmp_path / "subs.ass"
    ass.write_text("[Events]\nDialogue: 0,0:00:00.00,0:00:02.94,Sub,,225,137,608,,ถอดล้อ ถอดน็อต\\Nเจาะรูในบ้าน\n"
                   "Dialogue: 0,0:00:03.07,0:00:03.93,Sub,,0,0,0,,เครื่องเดียวเอาอยู่\n", encoding="utf-8")
    ev = slc.parse_events(str(ass))
    assert [e[3] for e in ev] == [608, 0] and ev[0][2].count("\\N") == 1
    y0, y1 = slc.window(608, 2)
    assert y0 <= 672 - 2 * 58 and y1 >= 672 and y1 <= slc.Y0 + 30     # the moved sub's rows, not the band
    assert slc.window(0, 1) == (slc.Y0, slc.Y1)


def test_a_break_inside_a_thai_cluster_is_caught():
    assert slc.broken_breaks("เกมนี้ได้เล่นเป\\N็นนักล่าไททัน") == ["เกมนี้ได้เล่นเป|็นนักล่าไททัน"]
    assert slc.broken_breaks("ต้องการตัวที่เ\\Nบาและกระชับ") == ["ต้องการตัวที่เ|บาและกระชับ"]
    assert slc.broken_breaks("เกมนี้ได้เล่น\\Nเป็นนักล่าไททัน") == []
    assert slc.broken_breaks("ลิงก์ใต้คลิปเลย") == []
