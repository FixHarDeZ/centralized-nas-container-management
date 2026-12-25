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


# The 2-line subs that shipped broken while pythainlp was missing from the run (11-29..12-03)
SHIPPED_BROKEN = ["เกมนี้ได้เล่นเป็นนักล่าไททัน", "ลุคนี้ใส่ไปไหนก็มีคนถามว่าซื้อที่ไหน", "ต้องการตัวที่เบาและกระชับ",
                  "หูฟังเกมไร้สายตัวนี้ใช้ได้ทั้งมือถือและคอนโซล", "หยิบมาใส่บ่อยที่สุดในสัปดาห์นี้",
                  "แว่นทรงกลมคู่นี้ใส่แล้วเกาหลีเกาใจสุดๆ"]


def _clean(lines):
    return all(pp.safe_break(a, b) for a, b in zip(lines, lines[1:])) and "".join(lines) != ""


def test_split_never_orphans_a_vowel_or_tone_mark_without_pythainlp(monkeypatch):
    monkeypatch.setitem(sys.modules, "pythainlp", None)        # the 11-29..12-03 run: no pythainlp
    monkeypatch.setitem(sys.modules, "pythainlp.tokenize", None)
    for s in SHIPPED_BROKEN:
        lines = pp.split_thai(s)
        assert "".join(lines) == s, lines
        assert _clean(lines), lines


def test_split_is_word_aware_with_pythainlp():
    import pytest
    pytest.importorskip("pythainlp")
    from pythainlp.tokenize import word_tokenize
    for s in SHIPPED_BROKEN:
        lines = pp.split_thai(s)
        assert "".join(lines) == s
        if len(lines) == 2:
            cut, pos = len(lines[0]), 0
            ends = set()
            for w in word_tokenize(s, engine="newmm"):
                pos += len(w)
                ends.add(pos)
            assert cut in ends, (s, lines)


def test_safe_break_rules():
    assert not pp.safe_break("เล่นเป", "็นนักล่า")
    assert not pp.safe_break("ตัวที่เ", "บาและ")
    assert not pp.safe_break("Switch", "2")
    assert pp.safe_break("เกมนี้ได้เล่น", "เป็นนักล่า")


def test_a_model_number_stays_with_the_latin_name_before_it():
    rows = [("บินทะยานได้อิสระ", 2.4, 3.6), ("เนื้อเรื่องครบทั้งซีรีส์", 3.6, 5.0), ("บน", 5.06, 5.2),
            ("Switch", 5.2, 5.62), ("2", 5.62, 5.8), ("วางขายสิบธันวาคม", 5.9, 7.7)]
    out = pp.glue_connectors(pp.glue_numbers(phr(rows)))
    assert [p["text"] for p in out] == ["บินทะยานได้อิสระ", "เนื้อเรื่องครบทั้งซีรีส์", "บน Switch 2", "วางขาย 10 ธันวาคม"]
    ev = texts(pp.build_events(out))
    assert not any(t.endswith("บน") for t in ev), ev
    assert not any("Switch / 2" in t or t.startswith("2") for t in ev), ev


def test_a_count_still_joins_its_unit():
    out = pp.glue_numbers(phr([("ได้", 0.0, 0.4), ("20", 0.5, 0.8), ("กรัมโปรตีน", 0.8, 1.5)]))
    assert [p["text"] for p in out] == ["ได้", "20 กรัมโปรตีน"]


def test_main_refuses_without_pythainlp(monkeypatch, tmp_path):
    import pytest
    monkeypatch.setitem(sys.modules, "pythainlp", None)
    monkeypatch.setattr(sys, "argv", ["post_presenter.py", str(tmp_path / "plan.json")])
    with pytest.raises(SystemExit) as e:
        pp.main()
    assert "pythainlp" in str(e.value.code) and "--with pythainlp" in str(e.value.code)


# aot3-20261115 report.json scene 1 (2026-12-02): "บน Switch" heard as 'ส์บนสวิต', Fix waited 7 min on the flag
AOT3 = [("เกมนี้ได้เล่นเป็นนักล่าไททัน", "matched", 0.0, 2.1), ("บินทะยานได้อิสระ", "matched", 2.5, 3.58),
        ("เนื้อเรื่องครบทั้งซีรีส์", "matched", 3.58, 5.06), ("บน", "fallback", 5.06, 5.2),
        ("Switch", "fallback", 5.2, 5.62), ("2", "matched", 5.62, 5.96), ("วางขายสิบธันวาคม", "matched", 6.36, 7.62)]
AOT3_INS = [{"asr": "ส์บนสวิต", "t0": 5.06, "t1": 5.62}]


def aot3():
    return [{"text": t, "status": s, "t0": a, "t1": b} for t, s, a, b in AOT3]


def test_a_latin_word_heard_in_thai_between_matched_phrases_is_auto_ok():
    okp, oki, notes = pp.auto_ok(aot3(), AOT3_INS)
    assert okp == {3, 4} and oki == {0}
    assert "auto-ok" in notes[0] and "Switch" in notes[0] and "ส์บนสวิต" in notes[0]


def test_without_speech_there_the_flag_stays():
    assert pp.auto_ok(aot3(), []) == (set(), set(), [])                        # Flow may never have said it
    rows = aot3()
    rows[5]["status"] = "fallback"                                              # "2" unmatched too: no anchor
    rows[6]["status"] = "partial"
    assert pp.auto_ok(rows, AOT3_INS)[0] == set()
    thai = aot3()
    thai[4]["text"] = "สวิตช์"                                                  # a Thai word is not excused
    assert pp.auto_ok(thai, AOT3_INS)[0] == set()


def test_a_lite_scene_loses_its_dead_tail():
    """create-go-16fan 2026-12-09 scene 2: a 4 s VO on a 7.83 s Veo 3.1 Lite shot, speech ends 4.42 s."""
    rows = phr([("ปรับแรงลม", 0.1, 0.9), ("3", 0.9, 1.2), ("ระดับ", 1.2, 1.7), ("ส่ายซ้ายขวาก้มเงยได้", 2.1, 3.79),
                ("ดี๊ดี", 3.85, 4.42)])
    assert pp.tail_cut(7.833, rows, [("ด", 4.0, 4.4)], last=True) == (5.42, 4.42)
    assert pp.tail_cut(7.833, rows, [("ด", 4.0, 4.4)])[0] == 5.02
    assert pp.tail_cut(7.833, rows, [("ด", 5.9, 6.2)])[1] == 6.2     # ASR heard more (an ad-lib): never cut it


def test_a_scene_that_ends_on_its_line_or_a_guessed_line_keeps_its_length():
    rows = phr([("ลมแรงเย็นทั่วถึง", 5.2, 6.58)])                     # scene 1: 1.34 s left = kept
    assert pp.tail_cut(7.917, rows, []) == (7.917, None)
    rows[-1]["status"] = "fallback"
    assert pp.tail_cut(9.9, rows, []) == (9.9, None)
    rows[-1]["status"] = "SKIPPED"
    assert pp.tail_cut(9.9, rows, []) == (9.9, None)
    assert pp.tail_cut(9.9, [], []) == (9.9, None)


def test_a_count_a_negation_and_a_version_stay_on_one_line():
    """akam-4g-solar-cam 2026-12-24 shipped "…นอกบ้านแต่ไม่ / อยากเดินสายไฟ" and "…4G 2 / เลนส์ 3 จอ"; wireless-mic-amp "บลูทูธ" / "5.4 …"."""
    import thainum
    bad = [("แต่ไม่", "อยากเดินสายไฟ"), ("กล้องโซล่าเซลล์ 4G 2", "เลนส์ 3 จอ"), ("ไร้สาย บลูทูธ", "5.4 เสียงดังใส"), ("ไอออนลบ 200", "ล้าน"),
           ("MSI RTX 5070", "Ti สามพัดลมครบ"), ("RTX 5070", "Tiครบ"), ("จัดเซตนี้จบเลย i5", "14400F การ์ดจอ"), ("Ryzen 5", "5500GT"), ("RTX", "5070 Ti")]
    fine = [("คอมประกอบ AMD", "Ryzen 5 5500GT"), ("Asus", "Mini PC"), ("ของแท้", "Pro 2"), ("Switch", "Pro Controller"), ("Nintendo", "Project X"),
            ("ใช่หรือไม่", "ลองดู"), ("ซ็อกเก็ต LGA 1700", "กล่องนี้เลย"), ("PlayStation 5", "เลยค่ะ"), ("คุณแม่", "ใช้ได้"), ("", "จอ"), ("สีขาว", "750 วัตต์")]
    assert all(thainum.keep_together(*p) for p in bad) and not any(thainum.keep_together(*p) for p in fine)
    out = pp.glue_kept(phr([("ลองชุดลำโพง", 0.0, 1.0), ("บลูทูธ", 1.0, 1.5), ("5.4 เสียงดังใส", 1.6, 2.4)]))
    assert [p["text"] for p in out] == ["ลองชุดลำโพง", "บลูทูธ 5.4 เสียงดังใส"] and out[1]["t1"] == 2.4


def test_split_moves_the_break_off_a_count():
    import pytest
    pytest.importorskip("pythainlp")
    import thainum
    for s in ("ติดกล้องนอกบ้านแต่ไม่อยากเดินสายไฟใช่ไหม", "กล้องโซล่าเซลล์ 4G 2 เลนส์ 3 จอ"):
        a, b = pp.split_thai(s)
        assert not thainum.keep_together(a, b) and max(pp.text_w(a), pp.text_w(b)) <= pp.SUB_ROOM, (a, b)
