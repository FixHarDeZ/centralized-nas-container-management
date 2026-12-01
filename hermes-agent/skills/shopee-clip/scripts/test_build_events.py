"""post_presenter.build_events: where one subtitle event ends and the next begins."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_presenter as pp  # noqa: E402

# deli-alcohol 2026-11-30, the matched phrases of the delivered clip
ALCOHOL = [("หลังสังสรรค์ต้องขับกลับบ้าน", 0.0, 1.76), ("ทำไงดี", 1.86, 2.5),
           ("หยิบเครื่องวัดแอลกอฮอล์มาเป่า", 2.74, 4.26), ("จอ", 4.56, 4.84), ("LCD", 4.84, 5.24),
           ("ชัด", 5.3, 5.74), ("แม่นยำ", 5.74, 6.3), ("ชาร์จ", 6.56, 6.82), ("USB", 6.86, 7.26),
           ("พกพาง่าย", 7.4, 8.18), ("ลิงก์อยู่ใต้คลิปนะ", 8.4, 9.3)]


def phr(rows):
    return [{"text": t, "t0": a, "t1": b, "status": "matched"} for t, a, b in rows]


def texts(ev):
    return [" / ".join(e["lines"]) for e in ev]


def test_a_word_said_after_a_pause_and_run_into_the_next_opens_the_next_event():
    """The sub read "หยิบเครื่องวัด / แอลกอฮอล์มาเป่า จอ" then "LCD ชัด แม่นยำ ชาร์จ / USB": she paused before
    จอ and said "จอ LCD" in one breath, so จอ leads the next clause."""
    out = texts(pp.build_events(phr(ALCOHOL)))
    assert not any(t.endswith("จอ") for t in out), out
    assert any(t.startswith("จอ LCD") for t in out), out
    assert not any(t.endswith("/ USB") for t in out), out


def test_phrases_said_in_one_breath_still_share_an_event():
    rows = [("รถเปื้อนแค่ไหน", 0.0, 1.0), ("ดูก่อนกับหลังใช้ตัวนี้", 1.32, 2.62)]
    assert len(pp.build_events(phr(rows))) == 1
