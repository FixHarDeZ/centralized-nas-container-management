"""Unit tests for vo_split (where a whole Gemini take is cut into phrases)."""
import importlib.util
import os

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("vo_split", os.path.join(HERE, "vo_split.py"))
vs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vs)

SR = 16000


def take(layout):
    """layout = [(seconds, loud?)] -> mono float take: noise for speech, near-silence for gaps."""
    rng = np.random.default_rng(0)
    parts = [rng.normal(0, 0.3 if loud else 0.0005, int(s * SR)) for s, loud in layout]
    return np.concatenate(parts)


def test_pauses_finds_runs_and_ignores_edges():
    x = take([(0.2, False), (1.0, True), (0.5, False), (1.0, True), (0.07, False), (1.0, True), (0.3, False)])
    runs = vs.pauses(x, SR)
    assert len(runs) == 2                     # lead/tail silence dropped
    (a0, b0), (a1, b1) = runs
    assert abs(a0 - 1.2) < 0.02 and abs(b0 - 1.7) < 0.02
    assert abs((b1 - a1) - 0.07) < 0.02       # a stop-consonant-sized dip is still a run


def test_dragonsdogma_case_prefers_real_pause_over_nearby_dip():
    # Measured 2026-11-17 on gemini_take2.wav: line pause 3.72-4.16, word-internal dip 4.37-4.43,
    # ASR estimate 4.64. The old +-0.35 s quietest-point snap took the dip (ดรา|ก้อน).
    runs = [(3.72, 4.16), (4.37, 4.43), (7.41, 7.93), (8.18, 8.25)]
    got = vs.pick(runs, [4.64, 8.42])
    assert [round(c, 2) for c, _ in got] == [3.94, 7.67]


def test_full_measured_take():
    runs = [(1.61, 1.77), (3.25, 3.36), (3.72, 4.16), (4.37, 4.43), (4.84, 4.92), (5.8, 5.91),
            (7.41, 7.93), (8.18, 8.25), (8.36, 8.48), (8.88, 9.11), (10.03, 10.34), (12.35, 12.93),
            (13.39, 13.45), (14.41, 14.54), (15.39, 15.68), (16.79, 17.44), (17.59, 17.67),
            (19.42, 19.84), (20.24, 20.3), (21.0, 21.18)]
    got = vs.pick(runs, [4.64, 8.42, 13.26, 17.5, 19.92])
    assert [round(c, 2) for c, _ in got] == [3.94, 7.67, 12.64, 17.12, 19.63]
    assert all(ln >= vs.REAL_PAUSE for _, ln in got)


def test_order_kept_and_no_run_reused():
    runs = [(1.0, 1.6), (2.0, 2.1)]
    got = vs.pick(runs, [1.2, 1.4])          # both estimates near the one big pause
    assert [round(c, 2) for c, _ in got] == [1.3, 2.05]


def test_far_pause_not_used_and_too_few_runs_is_none():
    assert vs.pick([(10.0, 10.6)], [2.0]) is None     # beyond REACH
    assert vs.pick([(1.0, 1.5)], [1.2, 3.0]) is None   # fewer runs than boundaries
    assert vs.pick([], []) == []


# Whisper "small" word tokens of the real ps2-hdd-175 Gemini take (2026-11-24), numbers split over tokens.
PS2_TAKE = [
    ("โ", 0.2, 0.4), ("อ", 0.4, 0.5), ("้", 0.5, 0.62), ("โ", 0.62, 0.62), ("ห", 0.62, 0.82),
    (" เด", 1.4, 1.5), ("ี", 1.5, 1.56), ("๋", 1.56, 1.58), ("ย", 1.58, 1.58), ("ว", 1.58, 1.6), ("น", 1.6, 1.66),
    ("ี้", 1.66, 1.74), ("เล", 1.74, 1.84), ("่", 1.84, 1.84), ("น", 1.84, 1.92), ("เก", 1.92, 2.0), ("ม", 2.0, 2.12),
    ("ได", 2.12, 2.24), ("้", 2.24, 2.32), ("ง", 2.32, 2.36), ("่", 2.36, 2.42), ("าย", 2.42, 2.74), ("ๆ", 2.74, 2.74),
    ("แ", 2.74, 2.84), ("บ", 2.84, 2.86), ("บ", 2.86, 2.98), ("น", 2.98, 3.0), ("ี้", 3.0, 3.1), ("เลย", 3.1, 3.3),
    (" เส", 3.6, 3.72), ("ี", 3.72, 3.82), ("ย", 3.82, 3.86), ("ป", 3.86, 3.98), ("ุ", 3.98, 4.04), ("๊", 4.04, 4.16),
    ("บ", 4.16, 4.16), ("เล", 4.16, 4.32), ("่", 4.32, 4.36), ("น", 4.36, 4.4), ("ได", 4.4, 4.46), ("้", 4.46, 4.54),
    ("เลย", 4.54, 4.68),
    ("เล", 5.04, 5.24), ("ื", 5.24, 5.3), ("อก", 5.3, 5.4), ("ได", 5.4, 5.52), ("้", 5.52, 5.8),
    (" 175", 5.8, 6.26), (" 22", 6.26, 7.2), ("5", 7.2, 7.84), (" 27", 7.84, 8.34), ("5", 8.34, 8.88),
    (" เก", 8.92, 9.02), ("ม", 9.02, 9.22),
    (" ล", 9.54, 9.66), ("ิ", 9.66, 9.68), ("่", 9.68, 9.68), ("ง", 9.68, 9.76), ("ใ", 9.76, 9.76), ("ต", 9.76, 9.84),
    ("้", 9.84, 9.94), ("ค", 9.94, 9.96), ("ล", 9.96, 10.02), ("ิ", 10.02, 10.06), ("ป", 10.06, 10.12),
    ("เลย", 10.12, 10.24),
]
PS2_SAY = ["โอ้โห เดี๋ยวนี้เล่นเกมได้ง่ายๆ แบบนี้เลย", "เสียบปุ๊บ เล่นได้เลย",
           "เลือกได้ หนึ่งร้อยเจ็ดสิบห้า สองร้อยยี่สิบห้า สองร้อยเจ็ดสิบห้า เกม", "ลิงก์ใต้คลิปเลย"]


def test_estimates_count_numbers_as_spoken():
    """The `say` line spells 175 in Thai words, Whisper writes digits: each estimate must still land within
    REACH of its real pause (3.30-3.60, 4.68-5.04, 9.22-9.54) so pick() can choose it. Counting raw characters
    put the first estimate in the opening words and the subtitle ended at 1.38 s."""
    est = vs.estimate_bounds(PS2_TAKE, PS2_SAY)
    for e, (a, b) in zip(est, [(3.30, 3.60), (4.68, 5.04), (9.22, 9.54)]):
        assert a - 0.5 <= e <= b + 0.5, est


def test_estimates_digit_say_lines_too():
    """A `say` written with digits counts the same as one written in words."""
    words = vs.estimate_bounds(PS2_TAKE, PS2_SAY)
    digits = vs.estimate_bounds(PS2_TAKE, [*PS2_SAY[:2], "เลือกได้ 175 225 275 เกม", PS2_SAY[3]])
    assert digits == words


def test_a_phrase_spoken_twice_is_found_and_a_clean_take_is_not():
    """oppo-watch-5 2026-12-06: Gemini read the hook twice (whisper heard it at 0.0 and 3.56 s); the clip shipped and
    Fix heard it. Calibrated on 15 real takes: only that one trips, at 10, 12 and 14 letters."""
    says = ["ดูช็อตนี้ก่อน แล้วจะรู้ว่าทำไมคนพูดถึงสมาร์ทวอทช์", "จอ AMOLED แบตอยู่ได้ สิบ วัน"]
    hook = [(" ดูชอดนี้ก่อน", 0.0, 0.8), (" แล้วจะรู้ว่าทำไม", 0.8, 1.9), ("คนพูดถึง", 1.9, 2.5), (" Smartwatch", 2.5, 3.2)]
    again = [(w, a + 3.56, b + 3.56) for w, a, b in hook]
    tail = [(" จอ AMOLED", 7.2, 8.0), (" แบตอยู่ได้", 8.0, 8.8), (" 10", 8.8, 9.1), (" วัน", 9.1, 9.4)]
    rep = vs.repeats(hook + again + tail, says)
    assert len(rep) == 1 and rep[0]["at"] == [0.0, 3.56] and rep[0]["text"].startswith("ดูชอดนีกอน")
    assert vs.repeats(hook + tail, says) == []
    assert vs.repeats(hook + again + tail, [says[0], says[0], says[1]]) == []        # the script says it twice too


def test_gen_vo_refuses_a_say_whose_numbers_differ_from_its_sub(tmp_path):
    """surface-pro-12-gp 12-22: say 266 under the sub 256. Refused before any TTS call."""
    import json, subprocess, sys
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"engine": "edge", "phrases": [{"say": "แรมสิบหก ความจุสองร้อยหกสิบหก",
                                                                "sub": "แรม 16 ความจุ 256"}]}, ensure_ascii=False))
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_vo_natural.py")
    r = subprocess.run([sys.executable, script, str(plan), "--probe"], capture_output=True, text=True)
    assert r.returncode == 1 and "GATE FAIL" in r.stderr and "[16, 266]" in r.stderr


def test_gen_vo_refuses_keys_it_does_not_read(tmp_path):
    """12-23: `show` for `sub` in 4 clips burned «ยูเอสบี» on screen, `gap` for `gap_after` left 12 plans on the default pause."""
    import json, subprocess, sys
    import vo_gates
    p = vo_gates.plan_problems({"lead_silence": 0.2, "phrases": [{"say": "ยูเอสบีซี", "show": "USB-C", "gap": 0.3}]})
    assert len(p) == 4 and "write `lead`" in p[0] and "write `sub`" in p[1] and "write `gap_after`" in p[2] and "no `sub`" in p[3]
    ok = {"master": "m.sh", "segs": [], "lead": 0.1, "phrases": [{"say": "ก", "sub": "ก", "mood": "x", "rate": "+1%", "pitch": "+1Hz",
                                                                  "gap_after": 0.3, "_note": "hook"}]}
    assert vo_gates.plan_problems(ok) == []
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"engine": "edge", "phrases": [{"say": "ก", "show": "ก"}]}, ensure_ascii=False))
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_vo_natural.py")
    r = subprocess.run([sys.executable, script, str(plan), "--probe"], capture_output=True, text=True)
    assert r.returncode == 1 and "write `sub`" in r.stderr


# Whisper "small" on the ryzen-5500x3d-hands test take (2026-12-24): English and numbers heard shorter than written.
RYZEN_SAY = ["อัปคอม เอเอ็มโฟร์ ให้เฟรมนิ่งขึ้น", "ไรเซน ห้า ห้าห้าศูนย์ศูนย์ เอ็กซ์สามดี", "ข้างในหกคอร์ สิบสองเธรด",
             "ซ้อนแคชเพิ่ม รวมเก้าสิบหกเม็ก", "แคชใหญ่ เล่นเกมลื่น"]
RYZEN_TAKE = [("UP.", 0.0, 0.14), ("com.", 0.34, 0.48), ("am", 0.56, 0.68), ("4", 0.68, 1.04), (" ให้", 1.06, 1.28), (" Frame", 1.28, 1.58),
              (" นิ่ง", 1.62, 1.84), ("คืน", 1.84, 2.26), (" ราย", 2.3, 2.6), ("เส้น", 2.6, 2.84), (" 5", 2.84, 3.1), (" 550", 3.1, 3.8),
              ("X", 3.8, 4.48), ("3", 4.48, 4.72), ("DE", 4.72, 4.94), ("ข้าง", 4.94, 5.44), ("ใน", 5.44, 5.64), (" 6", 5.64, 5.78),
              ("X", 5.78, 6.06), ("12", 6.06, 6.52), (" Thread", 6.52, 6.88), (" สอน", 7.18, 7.32), (" Cash", 7.32, 7.58), (" เพิ่ม", 7.72, 8.14),
              (" ร่วม", 8.26, 8.42), (" 96", 8.42, 8.74), ("M,", 8.74, 9.1), (" Cash", 9.42, 9.68), (" ใหญ่", 9.84, 10.26), (" เล่น", 10.26, 10.52),
              ("เกม", 10.52, 10.78), (" ลื่น", 10.9, 11.18)]
RYZEN_RUNS = [(2.09, 2.19), (2.27, 2.37), (3.2, 3.45), (4.2, 4.29), (4.37, 4.43), (5.06, 5.26), (5.76, 5.9), (6.86, 7.09), (7.65, 7.72),
              (7.98, 8.2), (8.41, 8.48), (8.9, 8.97), (9.14, 9.45), (10.01, 10.24)]


def test_the_words_heard_beat_a_longer_pause_inside_a_phrase():
    """Letters alone put boundary 0 inside "ไรเซน ห้า | ห้าห้า" (0.25 s) and boundary 2 after "ซ้อนแคชเพิ่ม"."""
    est = [2.6, 5.52, 7.58, 9.68]                                    # what the take measured
    assert [round(c, 2) for c, _ in vs.pick(RYZEN_RUNS, est)][0] == 3.33
    got = vs.pick(RYZEN_RUNS, est, vs.text_fit(RYZEN_RUNS, RYZEN_TAKE, RYZEN_SAY))
    assert [c for c, _ in got] == [pytest.approx(t, abs=0.01) for t in (2.32, 5.16, 6.975, 9.295)]


def test_a_match_one_word_away_does_not_win():
    """re-requiem-anniv-sw2 (shipped 12-23): Whisper heard "สำหรับสวิตช์ทู" as "จัดเต็ม". The old cut (6.55) sent those words
    into the next phrase; comparing 8 letters in one go put it at 6.94, inside them."""
    says = ["เรซิเดนท์ อีวิล เรควีเอ็ม ชุดฉลอง 30 ปี สำหรับสวิตช์ทู", "รวมเกมหลัก เนื้อเรื่องเสริม"]
    words = [("Resident", 3.46, 3.9), (" Evil", 3.9, 4.2), (" Requiem", 4.2, 4.88), (" ชุด", 5.04, 5.22), ("ชะหล่อง", 5.22, 5.54),
             (" 30", 5.54, 5.88), (" ตี", 5.9, 6.36), ("จัด", 6.58, 6.96), ("เต็ม", 6.96, 7.3), (" ร่วม", 7.6, 7.8), ("เกม", 7.8, 8.06),
             ("ลัก", 8.06, 8.38), ("เนื้อ", 8.38, 8.8), ("เรื่อง", 8.8, 9.1), ("เสริม", 9.1, 9.5)]
    runs = [(5.15, 5.21), (5.96, 6.09), (6.37, 6.74), (6.85, 7.03), (7.33, 7.53), (7.8, 7.86), (8.24, 8.52)]
    assert vs.pick(runs, [6.96])[0][0] == pytest.approx(6.555)
    assert vs.pick(runs, [6.96], vs.text_fit(runs, words, says))[0][0] == pytest.approx(7.43)


def test_a_weak_text_match_changes_nothing():
    """cm-mwe-gold-v4-1000: "เลย | เกรดโกลด์" heard as "1000W Grade Go". 0.06 against 0.02 moved the cut into เกรด|โกลด์."""
    says = ["พาวเวอร์ซัพพลายหนึ่งพันวัตต์เลย", "เกรดโกลด์สุดๆ"]
    words = [("Power", 0.2, 0.5), (" Supply", 0.5, 1.0), (" 1000", 1.06, 1.42), ("W", 1.42, 1.68), (" Grade", 1.68, 2.56), (" Go", 2.56, 2.92),
             (" สุดสุด", 2.94, 3.72)]
    runs = [(0.75, 0.83), (1.7, 1.77), (2.13, 2.42), (2.61, 2.77), (3.38, 3.5)]
    assert vs.pick(runs, [2.92], vs.text_fit(runs, words, says))[0][0] == pytest.approx(2.275)


# stokke-bedbox 2026-12-31: Whisper "small" gave one letter 10.6 s and nothing for the rest; subs 2-4 came 3-4 s after the voice
def test_a_stretch_the_asr_lost_is_measured():
    heard = [("ก", i * 0.3, i * 0.3 + 0.3) for i in range(20)]                            # 0-6 s
    assert vs.lost([*heard, ("้", 6.0, 16.9), ("เลย", 17.0, 17.4)], 17.4) >= 10
    assert vs.lost(heard, 10.0) == 4.0 and vs.lost(heard, 10.0, [(6.0, 9.8)]) < 0.5       # silence is not lost voice
    assert vs.lost([("ก", 6.0, 6.5)], 6.5) == 6.0                                         # the opening dropped


def test_lines_read_at_unlike_speeds_are_measured():
    says = ["ก" * 40, "ข" * 40, "เดี๋ยวนะ"]
    assert vs.spread([3.0, 6.0], 10.0, says) == 1.0                                       # the drawn-out short line is not judged
    assert vs.spread([6.0, 7.5], 10.0, says) == 4.0


def test_gen_vo_reads_a_lost_take_again_and_refuses_when_it_stays_lost(tmp_path):
    """The real script, with a Whisper that loses the take on the first reading."""
    import json, shutil, subprocess, sys, wave
    import numpy as np
    import pytest
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    sr, lines = 48000, [(0.2, 2.2), (2.8, 4.8), (5.4, 7.4)]
    t = np.arange(int(7.6 * sr)) / sr
    x = np.sin(2 * np.pi * 220 * t) * 9000 * sum(((t >= a) & (t < b)) for a, b in lines)
    with wave.open(str(tmp_path / "take.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.astype("<i2").tobytes())
    says = ["เดินทางกับลูกทีไรเหนื่อยทุกที", "ตัวนี้ลูกขี่ได้ลากได้เลยนะ", "แปลงเป็นเตียงให้ลูกนอนได้ด้วย"]
    (tmp_path / "plan.json").write_text(json.dumps({"engine": "gemini", "phrases": [{"say": s, "sub": s, "gap_after": 0.3} for s in says]}, ensure_ascii=False))
    (tmp_path / "stub").mkdir()
    (tmp_path / "stub" / "faster_whisper.py").write_text("import os, types\nN = types.SimpleNamespace\nSAYS, AT = " + repr((says, lines)) + """
def word(w, a, b): return N(word=w, start=a, end=b)
GOOD = [word(c, a + (b - a) * i / len(s), a + (b - a) * (i + 1) / len(s)) for s, (a, b) in zip(SAYS, AT) for i, c in enumerate(s)]
LOST = GOOD[:10] + [word('x', GOOD[9].end, 7.4)]
class WhisperModel:
    def __init__(self, *a, **k): pass
    def transcribe(self, *a, **k): return [N(words=GOOD if 'temperature' in k and not os.environ.get('DEAF') else LOST)], None
""")
    script = os.path.join(HERE, "gen_vo_natural.py")

    def go(**env):
        return subprocess.run([sys.executable, script, "plan.json", "--from-take", "take.wav"], cwd=tmp_path, capture_output=True, text=True,
                              env={**os.environ, "PYTHONPATH": str(tmp_path / "stub"), "HEAVY_LOCK_HELD": "1", **env})
    r = go(DEAF="1")
    assert r.returncode == 1 and "twice" in r.stderr and not (tmp_path / "subs.ass").exists(), r.stdout + r.stderr
    r = go()
    assert r.returncode == 0 and "ASR read again" in r.stdout, r.stdout + r.stderr
    tl = json.loads((tmp_path / "subs.timeline.json").read_text())
    assert [round(e["end"] - e["start"]) for e in tl] == [2, 2, 2]
