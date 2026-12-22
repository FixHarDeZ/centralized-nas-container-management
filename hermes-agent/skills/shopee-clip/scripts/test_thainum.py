"""thainum (numbers as spoken) and post_presenter's script/ASR alignment of a line with numbers."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_presenter as pp
import thainum as tn


def test_readings():
    assert tn.read_number("175") == "หนึ่งร้อยเจ็ดสิบห้า"
    assert tn.read_number("21") == "ยี่สิบเอ็ด"
    assert tn.read_number("10") == "สิบ"
    assert tn.read_number("1,290") == "หนึ่งพันสองร้อยเก้าสิบ"
    assert tn.read_number("2.5") == "สองจุดห้า"
    assert tn.read_number("97%") == "เก้าสิบเจ็ดเปอร์เซ็นต์"
    assert tn.read_number("2,500,000") == "สองล้านห้าแสน"
    # a comma list (three game counts), not 175 million
    assert tn.read_number("175,225,275") == "หนึ่งร้อยเจ็ดสิบห้าสองร้อยยี่สิบห้าสองร้อยเจ็ดสิบห้า"
    assert tn.digits_to_thai("๑๗๕ เกม") == "หนึ่งร้อยเจ็ดสิบห้า เกม"


def test_merge_digit_tokens_joins_a_split_number_only():
    toks = [("ได", 0, 1), (" 175", 1.5, 2.3), (" 22", 2.3, 2.9), ("5", 2.9, 3.4), (" เก", 4.3, 4.4), ("ม", 4.4, 4.7)]
    assert tn.merge_digit_tokens(toks) == [("ได", 0, 1), (" 175", 1.5, 2.3), (" 225", 2.3, 3.4),
                                           (" เก", 4.3, 4.4), ("ม", 4.4, 4.7)]


def test_norm_keeps_a_number_phrase():
    """ps2-hdd-175-pres: norm('175,225,275') was '' -> zero-width fallback subtitle after the speech."""
    assert pp.norm("175,225,275") == pp.norm("หนึ่งร้อยเจ็ดสิบห้า สองร้อยยี่สิบห้า สองร้อยเจ็ดสิบห้า")
    assert len(pp.norm("175,225,275")) > 30


def chars(words):
    """Whisper-like (text, t0, t1) words -> post_presenter's per-char list (the asr() inner loop)."""
    out = []
    for word, w0, w1 in tn.merge_digit_tokens(words):
        n = pp.norm(word)
        for k, c in enumerate(n):
            out.append((c, w0 + k * (w1 - w0) / len(n), w0 + (k + 1) * (w1 - w0) / len(n)))
    return out


def test_align_times_the_number_phrase_where_it_is_spoken():
    """Real tokens of shot 2 (medium): she says เลือกได้ to ~1.5 s, the numbers 1.54-4.22 s, then เกม."""
    words = [("เล", 0.0, 0.0), ("ื", 0.0, 0.0), ("อก", 0.0, 1.08), ("ได", 1.08, 1.32), ("้", 1.32, 1.54),
             (" 175", 1.54, 2.32), (" 22", 2.32, 2.94), ("5", 2.94, 3.36), (" 27", 3.36, 3.76), ("5", 3.76, 4.22),
             (" เก", 4.36, 4.36), ("ม", 4.36, 4.7), ("ล", 4.7, 4.8), ("ิ", 4.8, 4.8), ("ง", 4.8, 4.92),
             ("ใ", 4.92, 5.02), ("ต", 5.02, 5.08), ("้", 5.08, 5.16), ("ค", 5.16, 5.22), ("ล", 5.22, 5.22),
             ("ิ", 5.22, 5.3), ("ป", 5.3, 5.36), ("เลย", 5.36, 5.64)]
    phr, ins, mode, _, _ = pp.align_script(["เลือกได้", "175,225,275", "เกม", "ลิงก์ใต้คลิปเลย"],
                                           chars(words), (0.0, 5.7))
    assert mode == "aligned" and ins == []
    sel, num = phr[0], phr[1]
    assert num["status"] == "matched" and abs(num["t0"] - 1.54) < 0.1 and abs(num["t1"] - 4.22) < 0.1
    assert sel["t1"] <= 1.6                       # was 4.07: เลือกได้ sat on screen through the numbers


def test_spelled_number_before_a_unit_shows_as_digits():
    """promom-cal-d-kiiz 2026-11-25: the sub read "หนึ่งปีขึ้นไป" under a "1 ปีขึ้นไป" label."""
    assert tn.display_numbers("หนึ่งปีขึ้นไป") == "1 ปีขึ้นไป"
    assert tn.display_numbers("ยี่สิบกรัมโปรตีน") == "20 กรัมโปรตีน"
    assert tn.display_numbers("แคลเซียมสามพันมิลลิกรัม") == "แคลเซียม 3,000 มิลลิกรัม"
    assert tn.display_numbers("ใช้ได้สองแบบ") == "ใช้ได้ 2 แบบ"
    assert tn.display_numbers("วัยแปดปีขึ้นไป") == "วัย 8 ปีขึ้นไป"


def test_display_numbers_leaves_words_that_only_contain_a_digit_word():
    for s in ["ความสามารถ", "พันธุ์ดี", "สองคนนี้หรือ", "หนึ่งเดียว", "ร้อยแปดพันเก้า", "ลิงก์อยู่ใต้คลิปนะ", "20 กรัม"]:
        if s == "สองคนนี้หรือ":
            assert tn.display_numbers(s) == "2 คนนี้หรือ"      # คน is a unit: a count reads fine as a digit
            continue
        assert tn.display_numbers(s) == s, s


def test_a_number_glued_inside_a_word_is_not_a_digit():
    """bwb-mist 2026-12-05: the burned sub read "5 มลืมฉีดมิสต์ตัวนี้" — ห้า matched with the มล unit
    lookahead sitting inside the word ห้าม. Only a reading that is its own word (or a run of whole
    words) converts; the pipeline that burns subtitles refuses to run without pythainlp, so skip there."""
    import pytest
    pytest.importorskip("pythainlp")
    for s in ["ก่อนออกจากบ้านห้ามลืมฉีดมิสต์ตัวนี้", "ห้ามลืมฉีดมิสต์ตัวนี้", "โปรตีนห้ามพลาด", "วิธีใช้ห้ามกลืน"]:
        assert tn.display_numbers(s) == s, s
    assert tn.display_numbers("หนึ่งปีขึ้นไป") == "1 ปีขึ้นไป"
    assert tn.display_numbers("วางขายสิบธันวาคม") == "วางขาย 10 ธันวาคม"


def test_a_number_phrase_glues_to_the_next_phrase():
    """cal-d-protein-1mo 2026-11-25: "…8 ปีขึ้นไป 20" then "กรัมโปรตีน" in the next sub event."""
    phr = [{"text": "โปรตีนเชค", "status": "matched", "t0": 3.0, "t1": 3.6},
           {"text": "วัย", "status": "matched", "t0": 3.7, "t1": 3.9},
           {"text": "8", "status": "matched", "t0": 4.0, "t1": 4.3},
           {"text": "ปีขึ้นไป", "status": "matched", "t0": 4.3, "t1": 4.9},
           {"text": "20", "status": "partial", "t0": 5.0, "t1": 5.4},
           {"text": "กรัมโปรตีน", "status": "matched", "t0": 5.4, "t1": 6.2},
           {"text": "หนึ่งปีขึ้นไป", "status": "matched", "t0": 6.3, "t1": 7.0}]
    out = pp.glue_numbers(phr)
    assert [p["text"] for p in out] == ["โปรตีนเชค", "วัย", "8 ปีขึ้นไป", "20 กรัมโปรตีน", "1 ปีขึ้นไป"]
    assert out[3]["t0"] == 5.0 and out[3]["t1"] == 6.2 and out[3]["status"] == "partial"
    assert [p["text"] for p in phr][4] == "20"                   # the report keeps the script's phrases
    skipped = [{"text": "20", "status": "SKIPPED", "t0": 1, "t1": 1}, {"text": "กรัม", "status": "matched", "t0": 1, "t1": 2}]
    assert [p["text"] for p in pp.glue_numbers(skipped)] == ["20", "กรัม"]


def test_norm_drops_silent_letters_and_tone_marks():
    """deli-foam-2l 2026-12-01: Whisper wrote บาร์ as บาท and วาล์ว as วาว; the karan letter is silent and tone
    marks vary between the script and ASR, so the match saw 50 % and Fix was asked about a word she said."""
    assert pp.norm("บาร์") == pp.norm("บา")
    assert pp.norm("วาล์ว") == pp.norm("วาว")
    assert pp.norm("ลิงก์") == pp.norm("ลิ้ง")
    assert pp.norm("พันธุ์") == pp.norm("พัน")
    assert pp.norm("เปื้อน") == pp.norm("เปือน")          # tone mark only
    assert pp.norm("บาท") != pp.norm("บา")                 # a spoken final consonant still counts


def test_a_loanword_ending_in_a_silent_letter_is_not_flagged():
    """deli-foam-2l real ASR around the flag: 'อัดแรงดัน 3 บาท ชีทโฟม' for 'อัดแรงดัน 3 บาร์ ฉีดโฟม'."""
    words = [(" อัดแรงดัน", 3.1, 3.8), (" 3", 3.8, 4.0), (" บาท", 4.14, 4.54), ("ชีทโฟม", 4.62, 5.3),
             ("ค้นทั่วคัน", 5.3, 5.88)]
    phr, _, mode, _, _ = pp.align_script(["อัดแรงดัน", "3", "บาร์", "ฉีดโฟมข้นทั่วคัน"], chars(words), (3.1, 5.9))
    assert mode == "aligned"
    assert phr[2]["status"] == "matched", phr[2]


def test_a_spelled_day_before_a_month_shows_as_digits():
    """aot3 2026-12-02: the sub read "วางขายสิบธันวาคม"."""
    assert tn.display_numbers("วางขายสิบธันวาคม") == "วางขาย 10 ธันวาคม"
    assert tn.display_numbers("ยี่สิบห้ากุมภาพันธ์นี้") == "25 กุมภาพันธ์นี้"
    assert tn.display_numbers("เริ่มสามสิบเอ็ดมีนาคม") == "เริ่ม 31 มีนาคม"
    for s in ["กุมภาพันธ์", "เดือนธันวาคม", "หนึ่งเดียว", "สี่สิบสองธันวาคม"]:
        assert tn.display_numbers(s) == s, s


def test_values_read_digits_and_exact_thai_readings():
    """Number gate, review 12-22 (surface-pro-12: 266 spoken for a …/16/256 title)."""
    assert tn.values("แรมสิบหก ความจุสองร้อยหกสิบหก") == {16, 266}
    assert tn.values("Surface Pro 12 X2 Plus/16/256 (EP2-76050)") == {12, 16, 256, 76050}
    assert tn.values("ร้อยยี่สิบเฮิรตซ์ 4,585 บาท 175,225,275") == {120, 4585, 175, 225, 275}
    assert tn.values("ร้อยสาย พันธุ์ดี สองสามวัน เก้าอี้ ยี่ห้อ หกล้ม 1.2.3") == set()


def test_near_misses_and_say_sub():
    assert tn.near_misses({16, 266}, {12, 16, 256, 76050}) == [(266, 256)]
    assert tn.near_misses({20500, 65, 13}, {10000, 120, 12}) == []  # two digits off / two-digit: left alone
    assert tn.near_misses({20000}, {10000}) == [(20000, 10000)]
    assert tn.say_sub_mismatch("แรมสิบหก ความจุสองร้อยหกสิบหก", "แรม 16 ความจุ 256") == ({16, 266}, {16, 256})
    assert tn.say_sub_mismatch("แรมสิบหก ความจุสองร้อยห้าสิบหก", "แรม 16 ความจุ 256") is None
    assert tn.say_sub_mismatch("จอใหญ่ร้อยห้าสิบสองนิ้ว คมชัดหนึ่งพันสองร้อยพี", "จอใหญ่ 152 นิ้ว คมชัด 1200p 120Hz") is None
    assert tn.say_sub_mismatch("รุ่นใหม่ล่าสุด", "แรม 16") is None and tn.say_sub_mismatch("ความจุ 256", "") is None
