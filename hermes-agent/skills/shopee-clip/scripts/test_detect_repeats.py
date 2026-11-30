"""detect_repeats.py: the repeat signals a full ASR pass hides (deli-trash-can 2026-11-30), no whisper here."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detect_repeats as dr

SCRIPT = ('Audio (Thai voiceover): "ลองใช้มาหนึ่งสัปดาห์ ผลลัพธ์คือ เหยียบปุ๊บฝาเปิดเอง ปิดเบาไม่กระแทก ถังซ้อนสองชั้น '
          'กันสนิม 9 ถึง 20 ลิตร ลิงก์อยู่ใต้คลิปนะ"')


def test_a_standalone_mai_yamok_marks_a_doubled_phrase():
    """whisper small wrote 'ไม่กระแท้ ๆ' and 'ใต้คลิปนะ ๆ' for the two phrases Flow said twice."""
    words = [(" ปิดบ้าว", 4.0, 4.5), ("ไม่กระแท้", 4.5, 5.0), (" ๆ", 5.02, 5.24), (" ทั้ง", 6.04, 6.3),
             (" ใต้คลิปนะ", 8.6, 9.14), (" ๆ", 9.16, 9.34)]
    reps = dr.yamok_repeats(words, dr.script_text(SCRIPT), 10.03)
    assert [(round(r["t0"], 2), round(r["t1"], 2)) for r in reps] == [(5.02, 6.01), (9.16, 10.0)]
    assert all(r["how"] == "ๆ" and r["a_win"][0] < r["t0"] < r["a_win"][1] for r in reps)


def test_a_mai_yamok_the_script_has_is_not_a_repeat():
    words = [(" สเต็ป", 1.0, 1.3), ("ง่าย", 1.3, 1.6), (" ๆ", 1.6, 1.8), (" ทำได้", 1.9, 2.3)]
    assert dr.yamok_repeats(words, "สเต็ปง่ายๆ ทำได้เลย", 5.0) == []


def test_window_repeats_must_read_like_the_script():
    """onikuma-t27: the last window of a shot hallucinated 'สวัสดีครับสวัสดีครับ'."""
    sx = dr.expand_mai_yamok(dr.script_text(SCRIPT))
    assert dr.in_script("ลิงก์อยู่ใต้คลิปนะ", sx) == 1.0
    assert dr.in_script("ลิ้งอยู่ใต้คลิปนะ", sx) >= dr.SCRIPT_MATCH          # ASR spelling still matches
    assert dr.in_script("สวัสดีครับ", sx) < dr.SCRIPT_MATCH


def test_one_repeat_found_by_several_passes_is_one_cut():
    spans = [{"text": "คลิปนะ", "t0": 9.16, "t1": 10.0, "how": "ๆ"},
             {"text": "คลิปนะ", "t0": 9.2, "t1": 9.9, "how": "window"},
             {"text": "กระแท้", "t0": 5.02, "t1": 6.01, "how": "ๆ"}]
    m = dr.merge_spans(spans)
    assert [(r["t0"], r["how"]) for r in m] == [(5.02, "ๆ"), (9.16, "ๆ+window")]


def test_cut_edges_land_in_the_quiet():
    """A cut snapped down to the frame start sat in the repeat's decay (6.042) while the gap ran 6.05-6.21."""
    sr, a = 16000, np.zeros(16000 * 7, np.float32)
    a[int(5.2 * sr):int(6.04 * sr)] = 0.3 * np.sin(np.arange(int(6.04 * sr) - int(5.2 * sr)) * 0.3)
    a[int(6.23 * sr):] = 0.3
    t = dr.quiet_at(a, 6.06, 5.96, 6.2)
    assert 6.04 <= t <= 6.23 and dr.level(a, t) < -60
    assert dr.snap_frame(a, 6.065, 1 / 24, 5.96, 6.2) == 6.083333333333333        # the quiet frame, not 6.042
