"""pilltime.py: the pure aligner (no whisper)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pilltime as pt  # noqa: E402


def norm(s):
    return "".join(c for c in s.lower() if c.isalpha())


def chars_of(words):
    """[(word, t0, t1)] -> char list the way post_presenter.asr spreads a word over its chars."""
    out = []
    for w, t0, t1 in words:
        n = norm(w)
        step = (t1 - t0) / len(n)
        out += [(c, t0 + k * step, t0 + (k + 1) * step) for k, c in enumerate(n)]
    return out


POLO = chars_of([("ใส่สบาย", 0.4, 1.2), ("ทรง", 1.3, 1.6), ("Oversize", 4.5, 5.2), ("ผ้าฟลีซ", 5.4, 6.0),
                 ("ลิงก์ใต้คลิป", 8.6, 9.5)])


def test_fuzzy_key_and_latin_alt():
    rows, link = pt.plan_pills(POLO, [("Oversized Fit", ["โอเวอร์ไซส์", "oversize"])], norm)
    r = rows[0]
    assert r["heard"] == "oversize" and r["start"] == 4.4 and r["end"] == 5.5 and link is None


def test_miss_reports_the_best_ratio():
    rows, _ = pt.plan_pills(POLO, [("Waterproof", ["กันน้ำ"])], norm)
    assert rows[0]["miss"] and rows[0]["best"] < pt.HIT


def test_final_scene_pulls_back_to_the_link_line_and_marks_short():
    rows, link = pt.plan_pills(POLO, [("Fleece", ["ผ้าฟลีซ"]), ("Comfy", ["ใส่สบาย"])], norm, final=True)
    assert link == 8.6
    fleece, comfy = rows
    assert fleece["end"] == 6.3 and "short" not in fleece             # 5.3-6.3, ends before 8.4
    late = chars_of([("ผ้าดี", 7.9, 8.3), ("ลิงก์", 8.6, 9.0)])
    rows, link = pt.plan_pills(late, [("Soft", ["ผ้าดี"])], norm, final=True)
    assert rows[0]["end"] == 8.4 and rows[0]["short"]                  # 7.8-8.4 = 0.6 s: post would drop it


def test_parse_pill():
    assert pt.parse_pill("Air Flow=ระบายอากาศ|airflow") == ("Air Flow", ["ระบายอากาศ", "airflow"])


def test_a_skipped_opening_is_read_again_without_the_prompt():
    """yuedpao-sweatpant-2 2026-12-02: the prompted pass began at 3.06 s; the hook (0.20-2.66) was missing."""
    r = {"text": "กางเกงวอร์มขายาว", "segments": [(3.06, 10.0, "กางเกงวอร์มขายาว")], "chars": chars_of([("กางเกง", 3.1, 3.6)])}
    seen = []

    def head(t):
        seen.append(t)
        return {"text": "ลุคนี้ใส่ไปไหน", "segments": [(0.2, 2.66, "ลุคนี้ใส่ไปไหน")],
                "chars": chars_of([("ลุคนี้", 0.2, 0.9)])}
    out = pt.with_head(r, head)
    assert seen == [3.06]
    assert out["segments"][0] == (0.2, 2.66, "ลุคนี้ใส่ไปไหน") and out["chars"][0][1] == 0.2
    assert out["chars"][-1][1] >= 3.1


def test_an_opening_already_heard_is_not_read_twice():
    r = {"text": "x", "segments": [(0.3, 2.0, "x")], "chars": []}
    assert pt.with_head(r, lambda t: (_ for _ in ()).throw(AssertionError("no head pass"))) is r
