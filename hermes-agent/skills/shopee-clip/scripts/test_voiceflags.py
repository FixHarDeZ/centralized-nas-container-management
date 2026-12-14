"""voiceflags: what the speech check settles itself and the three things it still asks Fix (2026-12-14)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_presenter as pp  # noqa: E402
import voiceflags as vf  # noqa: E402


def ph(text, t0, t1, status="matched", free="matched", ratio=1.0):
    return {"text": text, "t0": t0, "t1": t1, "status": status, "free_status": free, "ratio": ratio}


# mat-xpe-mom-2 2026-12-14, scene 1 around the lost number (report.json: '2' SKIPPED, free matched)
MAT = [ph("แผ่นนุ่มหนา", 2.2, 3.12), ph("2", 3.12, 3.2, "SKIPPED", "matched", 0.0), ph("ซม.", 3.2, 3.7),
       ph("กันลื่น", 3.9, 4.6)]


def lines(phr):
    return [" ".join(e["lines"]) for e in pp.build_events(pp.glue_connectors(pp.glue_numbers(phr)))]


def test_the_number_is_never_dropped_from_its_unit():
    phr, notes = vf.settle(MAT, [])
    assert "2 ซม." in " ".join(lines(phr)), lines(phr)
    assert any("'2'" in n for n in notes) and not vf.judge(phr, [], 0.04, "แผ่นนุ่มหนา 2 ซม. กันลื่น", "แผ่นนุ่มหนา 2 ซม. กันลื่น")[0]
    neither = [dict(p, free_status="SKIPPED") if p["text"] == "2" else p for p in MAT]
    assert "2 ซม." in " ".join(lines(vf.settle(neither, [])[0]))


def test_a_lost_last_phrase_joins_the_one_before():
    phr, _ = vf.settle([ph("ภาพลื่นสุด", 5, 6), ph("120Hz", 6, 6.6), ph("ค่ะ", 6.6, 6.6, "SKIPPED", "matched")], [])
    assert " ".join(lines(phr)).endswith("120Hz ค่ะ")


def test_decembers_flags_are_notes_now():
    """iphone-duo 57% heard, advice-pc 'ร์ท' 0.26 s, cear-wipes 'โต๊ะ' interpolated: all three were "ส่งเลย"."""
    rows = [ph("ลองจับ", 2.0, 2.6), ph("ดูอันนี้", 2.62, 3.22, "partial", "partial", 0.57), ph("บางมาก", 3.3, 4.0),
            ph("โต๊ะ", 6.38, 6.58, "fallback", "matched", 0.0), ph("ก็สะอาด", 6.6, 7.5)]
    phr, _ = vf.settle(rows, [(4.1, 4.4)])
    flags, notes = vf.judge(phr, [{"asr": "ร์ท", "t0": 4.98, "t1": 5.24}], 0.147, "ลองจับดูอันนี้บางมาก โตะ ก็สะอาด", "x")
    assert not flags and len(notes) == 3 and len(phr) == 5


def test_a_line_flow_never_said_loses_its_sub():
    phr, notes = vf.settle([ph("ปังมาก", 6.0, 7.0, "fallback", "fallback", 0.0)], [(5.9, 7.9)])
    assert phr[0]["status"] == "SKIPPED" and not lines(phr) and "never said" in notes[0]
    phr, _ = vf.settle([ph("เบาแรง", 6.0, 7.0, "fallback", "fallback", 0.0)], [(6.9, 7.9)])
    assert phr[0]["status"] == "fallback"                                  # there is sound: whisper's spelling


def test_what_is_still_his_call():
    ok = [ph("ดีมาก", 0, 1)]
    price = vf.judge(ok, [{"asr": "ราคาแค่ 99 บาท", "t0": 5, "t1": 6}], 0.1, "ดีมาก", "ดีมาก")[0]
    link = vf.judge(ok, [], 0.1, "ดีมาก ลิ้งก์อยู่ใต้คลิป", "ดีมาก")[0]
    other = vf.judge(ok, [], 0.7, "สวัสดีค่ะ วันนี้จะมาแนะนำตัวช่วยสุดเจ๋ง", "ที่วางกล่องหาย")[0]
    assert "price" in price[0] and "link line" in link[0] and "not the script" in other[0]
    unheard = [ph("ก" * 10, 0, 1, "fallback", "fallback"), ph("ข" * 4, 1, 2)]
    assert "not heard" in vf.judge(unheard, [], 0.3, "x", "x")[0][0]
