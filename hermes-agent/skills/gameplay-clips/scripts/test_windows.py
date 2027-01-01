"""Unit tests for windows.py's pure parts (span maths + OCR rules); no media, no models."""
import importlib.util
import os
import threading
import time

import pytest

os.environ["OPUSREAD_OFF"] = "1"      # no test may call Claude on Fix's subscription: `claude` is on PATH on both machines
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("windows", os.path.join(HERE, "windows.py"))
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


def hit(text, score=0.9):
    return [{"text": text, "score": score}]


def test_subtract_and_pad():
    assert w.subtract([(0, 10)], [(2, 3), (5, 6)]) == [(0, 2), (3, 5), (6, 10)]
    assert w.subtract([(0, 10)], [(-1, 1), (9, 12)]) == [(1, 9)]
    assert w.pad([(1, 2), (2.2, 3)], 0.15, 0, 10) == [(0.85, 3.15)]


def test_overlay_is_not_text_and_single_chars_are_suspect():
    ocr = {str(t): hit("WB GAMES") for t in range(8)}
    ocr["3"] = hit("WB GAMES") + hit("Every spell")
    ocr["5"] = hit("WB GAMES") + hit("C")
    skip = set(w.overlays(ocr))
    assert skip == {"WBGAMES"}
    assert w.classify(ocr["0"], skip) == ("clean", [])
    assert w.classify(ocr["3"], skip)[0] == "text"
    assert w.classify(ocr["5"], skip) == ("suspect", ["C"])
    assert w.classify(hit("Every spell", 0.3), skip) == ("clean", [])      # low confidence


def test_dirty_span_runs_to_the_neighbouring_clean_samples():
    ocr = {"10.0": [], "11.0": hit("Every story"), "12.0": hit("Every story"), "13.0": [],
           "10.75": [], "13.25": hit("Every story"), "13.5": []}
    # the 0.25 probes say text is still there at 13.25 but gone at 13.5 and absent at 10.75
    assert w.dirty_spans(ocr, set()) == [(10.75, 13.5)]


def test_refine_probes_only_the_run_edges():
    ocr = {"10.0": [], "11.0": hit("TEXT"), "12.0": hit("TEXT"), "13.0": []}
    assert w.refine_times(ocr, set(), 0, 100) == [10.25, 10.5, 10.75, 12.25, 12.5, 12.75]


def test_ocr_grid_covers_both_ends():
    assert w.ocr_grid([(22.3, 24.8)]) == [22.3, 23.3, 24.3, 24.8]


def test_frame_flags_dark_and_cuts():
    times = [i / w.FPS for i in range(12)]
    luma = [80] * 5 + [10, 12] + [80] * 5
    diff = [0, 2, 2, 2, 2, 40, 2, 45, 2, 2, 2, 2]
    dark, cuts, med = w.frame_flags(times, luma, diff)
    assert dark == [(1.125, 1.625)]
    assert cuts == [1.25, 1.75] and med == 2


def test_describe_flags_static_cards():
    times = [i / w.FPS for i in range(20)]
    still = w.describe(0.0, 4.0, times, [60] * 20, [0.3] * 20, [], {}, set())
    moving = w.describe(0.0, 4.0, times, [60] * 20, [9.0] * 20, [], {}, set())
    assert still["static"] and not moving["static"]
    assert still["score"] < moving["score"]
    assert moving["tiles"] == [0.2, 2.0, 3.8]


def test_grab_never_seeks_past_the_last_frame():
    assert w.grab_time(93.89, 93.89) == 93.79
    assert w.grab_time(10.0, 93.89) == 10.0
    assert w.grab_time(0.0, 0.05) == 0.0
    assert w.grab_time(12.5, None) == 12.5


def test_failed_grabs_are_dirty_never_an_overlay():
    failed = [{"text": w.GRAB_FAILED, "score": 1.0}]
    ocr_map = {str(float(t)): failed for t in range(8)}
    assert w.overlays(ocr_map) == []
    assert w.classify(failed, set(w.overlays(ocr_map)))[0] == "text"
    assert w.dirty_spans(ocr_map, set()) == [(-1.0, 8.0)]


def test_ocr_frames_survives_a_bad_grab(monkeypatch, tmp_path):
    monkeypatch.setattr(w, "grab", lambda src, t, out, dur=None: False)
    out = w.ocr_frames("x.mp4", [1.0, 2.0], lambda f: ([], None), str(tmp_path), dur=2.0)
    assert out == {"1.0": [{"text": w.GRAB_FAILED, "score": 1.0}], "2.0": [{"text": w.GRAB_FAILED, "score": 1.0}]}


def test_wash_spans_cut_the_white_flash_with_its_ramp():
    """switch2-oblivion-rd trailer, measured at 30 fps around 78.29 s and 81.59 s."""
    rate = 30.0
    means = [120.0] * 2400
    stds = [40.0] * 2400
    for t, m, sd in ((78.221, 231.9, 5.5), (78.254, 250.3, 1.4), (78.287, 255.0, 0.0), (78.321, 250.6, 1.0),
                     (78.354, 233.9, 3.9), (12.203, 229.9, 20.2)):           # last: bright WITH detail = kept
        i = int(round(t * rate))
        means[i], stds[i] = m, sd
    spans = w.wash_spans(means, stds, rate)
    assert len(spans) == 1
    a, b = spans[0]
    assert 78.0 < a < 78.21 and 78.37 < b < 78.5


def test_asr_extends_vad_tails_and_drops_far_hallucinations():
    vad = [(10.0, 12.0), (30.0, 31.0)]
    asr = [(10.5, 13.1),        # quiet tail under music: VAD stopped 1.1 s early -> extended
           (13.2, 14.0),        # within ASR_NEAR of the VAD span: same speech
           (50.0, 52.0)]        # no VAD near: "do do do" on music -> dropped
    assert w.asr_extend(vad, asr) == [(10.0, 13.1), (13.2, 14.0), (30.0, 31.0)]   # PAD joins the 0.1 s gap later
    assert w.asr_extend([], asr) == []


def test_write_vtt_rebases_to_master_time(tmp_path):
    p = w.write_vtt([(10.0, 14.0), (2.0, 3.0)], str(tmp_path / "s.vtt"), rebase=5.0)
    txt = open(p).read()
    assert txt.startswith("WEBVTT") and "00:00:05.000 --> 00:00:09.000" in txt and "00:00:02" not in txt


def test_ocr_grid_takes_a_finer_step():
    """gta6-codebox-gp2 2026-11-25: an L2 button prompt flashed at 12.5 s between the 1 s samples."""
    assert w.ocr_grid([(10.0, 13.0)], step=0.5) == [10.0, 10.5, 11.0, 11.5, 12.0, 12.5, 13.0]
    assert w.ocr_grid([(10.0, 13.0)]) == [10.0, 11.0, 12.0, 13.0]


def test_song_lyrics_vtt_is_recognised(tmp_path):
    """footage-sourcing §0: lyric cues with [Music] / ♪ and no >> speaker mark = a song, not narration
    (gta6-codebox-gp2 2026-11-25: the "Now Playing" clips' lyrics left 1.5 s of 19 s as speech-free)."""
    song = tmp_path / "s.vtt"
    song.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n[Music]\n\n00:00:04.000 --> 00:00:07.000\n"
                    "I've had nothing but bad luck\n")
    talk = tmp_path / "t.vtt"
    talk.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n>> Welcome to Vice City\n")
    assert w.vtt_is_song(str(song)) and not w.vtt_is_song(str(talk))
    p = w.write_vtt([], str(tmp_path / "none.vtt"))
    assert open(p).read().strip() == "WEBVTT"


def test_a_big_single_glyph_is_typography_not_a_suspect():
    """fate-extra-record-ps5 2026-11-27: '8' / '7' read at 32 % of the frame height in the release-date animation."""
    big = [{"text": "8", "score": 1.0, "h": 0.32}]
    assert w.classify(big, set()) == ("text", ["8"])
    assert w.classify([{"text": "8", "score": 0.65, "h": 0.32}], set())[0] == "suspect"   # unsure read
    assert w.classify([{"text": "8", "score": 1.0, "h": 0.05}], set())[0] == "suspect"    # small: noise
    assert w.classify([{"text": "I", "score": 1.0, "h": 0.4}], set())[0] == "suspect"     # a pole, not a letter
    assert w.classify(hit("C"), set())[0] == "suspect"                                     # no box height: as before


def test_the_seconds_before_a_date_are_dirty():
    """fate: windows 175.62-180.38 and 180.62-184.64 sat right before the 'JAN 28, 2027' card at 185."""
    ocr = {"174.5": hit("11") + hit("12"), "176.0": [], "180.0": hit("G"), "185.0": hit("JAN 28,2") + hit("2027"),
           "185.5": hit("JAN 28,") + hit("2027"), "100.0": hit("WINGS OF EMBER")}
    assert w.date_leads(ocr, set()) == [(175.0, 185.5)]
    assert w.date_leads(ocr, {"2027", "JAN28", "JAN282"}) == []                    # a persistent overlay is not a reveal
    assert w.date_leads({"5.0": hit("MARVEL 2"), "6.0": hit("LEVEL 20"), "7.0": hit("1952"), "8.0": hit("1.5-10 m")},
                        set()) == []
    assert w.date_leads({"20.0": hit("coming october 27"), "30.0": hit("12/03/2027")}, set()) == [(10.0, 30.0)]


def test_ocr_frames_keeps_each_boxs_height(monkeypatch, tmp_path):
    def fake_grab(src, t, out, dur=None):
        open(out, "wb").write(b"png")
        return True
    monkeypatch.setattr(w, "grab", fake_grab)
    monkeypatch.setattr(w, "frame_size", lambda png: (1920, 1000))
    found = [([[0, 100], [50, 100], [50, 420], [0, 420]], "8", 0.99), ([[0, 0], [9, 0], [9, 9], [0, 9]], " ", 0.9)]
    out = w.ocr_frames("x.mp4", [1.0], lambda f: (found, None), str(tmp_path), dur=2.0)
    assert out == {"1.0": [{"text": "8", "score": 0.99, "h": 0.32}]}
    assert w.box_h(None, 1000) == {} and w.box_h([[0, 0]] * 4, None) == {}


def test_hud_ok_lets_short_small_game_labels_through():
    """Fix 2026-11-27: real gameplay with HUD (the fate TGS capture) beats an 8 s clean cinematic cut."""
    lab = [{"text": "Saber Lv. 3", "score": 0.95, "h": 0.03}, {"text": "MP 11/11", "score": 0.9, "h": 0.025}]
    assert w.classify(lab, set())[0] == "text"                                    # default: HUD is text
    assert w.classify(lab, set(), hud=True) == ("hud", ["Saber Lv. 3", "MP 11/11"])
    line = [{"text": "Judging by the red gate at its", "score": 0.95, "h": 0.045}]
    assert w.classify(line, set(), hud=True)[0] == "text"                         # a dialogue line
    banner = [{"text": "ENEMY TURN", "score": 0.95, "h": 0.098}]
    assert w.classify(banner, set(), hud=True)[0] == "text"                       # a banner: too tall
    assert w.classify([{"text": "JAN 28", "score": 0.9, "h": 0.03}], set(), hud=True)[0] == "text"   # a date
    assert w.classify(hit("Lv. 3"), set(), hud=True)[0] == "text"                 # no box height: never HUD
    assert w.classify([{"text": "8", "score": 1.0, "h": 0.32}], set(), hud=True)[0] == "text"        # big glyph
    ocr = {"10.0": [], "11.0": lab, "12.0": lab + line, "13.0": lab, "14.0": []}
    assert w.dirty_spans(ocr, set()) == [(10.0, 14.0)]
    assert w.dirty_spans(ocr, set(), hud=True) == [(11.0, 13.0)]                  # only the dialogue frame


def test_a_recorder_timer_is_text_even_with_hud_ok():
    """rs3-destinies-gp 2026-11-29: a TGS booth capture's "● 55:54/60:00" passed as HUD and shipped for 3 s."""
    for t in ("55:54/60:00", "55 : 54 / 60 : 00", "REC 12:03"):
        assert w.classify([{"text": t, "score": 0.95, "h": 0.03}], set(), hud=True)[0] == "text", t
    lap = [{"text": "LAP 1:23.456", "score": 0.95, "h": 0.03}, {"text": "MP 11/11", "score": 0.9, "h": 0.025}]
    assert w.classify(lap, set(), hud=True)[0] == "hud"                           # a lap time / MP stays HUD


def test_a_long_source_is_cut_into_parts():
    """rs3-destinies-gp 2026-11-29: 1641.8 s in one pass = 2 h 48 m; parts are scanned until enough is found."""
    plan = w.part_plan(1641.8, 300)
    assert [p[0] for p in plan] == [0.0, 300.0, 600.0, 900.0, 1200.0] and plan[-1] == (1200.0, 441.8)
    assert sum(n for _, n in plan) == 1641.8
    assert w.part_plan(700, 300) == [(0.0, 300.0), (300.0, 400.0)]          # a 100 s tail joins the last part
    assert w.part_plan(1200, 300)[-1] == (900.0, 300.0) and w.part_plan(1160, 300)[-1] == (900.0, 260.0)
    assert w.LONG_SRC > 292                                                 # a normal trailer / the fate capture: one pass


def test_seam_ratio_finds_a_split_screen_divider():
    """ittw-gameplay 2026-12-01: co-op split-screen footage, the centre crop framed neither player and nothing in
    the table said so. Two unrelated halves meet at the centre column; a single picture has no seam there."""
    import numpy as np
    rng = np.random.default_rng(1)
    H, W = w.SPLIT_H, w.SPLIT_W
    smooth = np.cumsum(rng.normal(0, 2, (6, H, W)), axis=2)           # a picture: columns correlate
    single = (smooth - smooth.min()) / (np.ptp(smooth) + 1e-6) * 200
    split = single.copy()
    split[:, :, W // 2:] = single[:, ::-1, W // 2:] * 0.5 + 60        # right half = a different view
    assert all(r > w.SPLIT_EDGE for r in w.seam_ratio(split))
    assert all(r < w.SPLIT_EDGE for r in w.seam_ratio(single))
    flat = np.full((3, H, W), 10.0)
    assert list(w.seam_ratio(flat)) == [0.0, 0.0, 0.0]                  # black / flat frames never count


def test_split_share_of_a_window():
    times = [i / w.SPLIT_FPS for i in range(20)]
    ratio = [4.0] * 10 + [1.0] * 10
    assert w.split_share(0.0, 4.5, times, ratio) == 1.0
    assert w.split_share(5.0, 9.5, times, ratio) == 0.0


# dqm-withered-ps5 2026-12-02: YouTube rolling auto-captions (first 28 s, verbatim). Unioning cue bodies marked
# the whole trailer as speech (0 usable s) - the [music] cue alone runs 13.10-21.27.
DQM_ROLLING = 'WEBVTT\nKind: captions\nLanguage: en\n\n00:00:03.200 --> 00:00:06.230 align:start position:0%\n \nPrepare<00:00:03.760><c> for</c>\n\n00:00:06.230 --> 00:00:06.240 align:start position:0%\nPrepare for\n \n\n00:00:06.240 --> 00:00:09.230 align:start position:0%\nPrepare for\nan<00:00:06.560><c> all</c><00:00:06.920><c> new</c>\n\n00:00:09.230 --> 00:00:09.240 align:start position:0%\nan all new\n \n\n00:00:09.240 --> 00:00:13.090 align:start position:0%\nan all new\nmonster<00:00:09.880><c> filled</c><00:00:10.240><c> adventure.</c>\n\n00:00:13.090 --> 00:00:13.100 align:start position:0%\n \n \n\n00:00:13.100 --> 00:00:21.270 align:start position:0%\n \n&gt;&gt; [music]\n\n00:00:21.270 --> 00:00:21.280 align:start position:0%\n \n \n\n00:00:21.280 --> 00:00:23.310 align:start position:0%\n \n&gt;&gt; Two<00:00:21.520><c> girls</c><00:00:21.960><c> find</c><00:00:22.200><c> themselves</c><00:00:22.640><c> lost</c><00:00:23.120><c> in</c><00:00:23.200><c> the</c>\n\n00:00:23.310 --> 00:00:23.320 align:start position:0%\n&gt;&gt; Two girls find themselves lost in the\n \n\n00:00:23.320 --> 00:00:26.830 align:start position:0%\n&gt;&gt; Two girls find themselves lost in the\nkingdom<00:00:23.760><c> of</c><00:00:23.920><c> Witherwood.</c>\n\n00:00:26.830 --> 00:00:26.840 align:start position:0%\n \n \n\n00:00:26.840 --> 00:00:28.550 align:start position:0%\n \nThere<00:00:27.200><c> they</c><00:00:27.360><c> gain</c><00:00:27.600><c> the</c><00:00:27.720><c> power</c><00:00:28.160><c> to</c><00:00:28.320><c> turn</c>\n\n00:00:28.550 --> 00:00:28.560 align:start position:0%\nThere they gain the power to turn\n \n'


def test_rolling_auto_captions_use_word_timestamps(tmp_path):
    p = tmp_path / "subs.en.vtt"
    p.write_text(DQM_ROLLING, encoding="utf-8")
    words = w.vtt_words(DQM_ROLLING)
    assert words[0] == (3.2, "Prepare") and (21.28, "Two") in words      # untagged first word = cue start
    assert not any("music" in x.lower() or "&gt" in x for _, x in words)
    spans = w.vtt_spans(str(p))
    assert not any(a < 17.0 < b for a, b in spans), spans                # the [music] stretch stays free
    assert not any(a < 12.0 < b for a, b in spans), spans                # cue 9.24-13.09 ends at 10.24 + hold
    assert spans[0][0] < 3.2 < spans[0][1]


def test_manual_captions_keep_cue_spans(tmp_path):
    p = tmp_path / "manual.en.vtt"
    p.write_text("WEBVTT\n\n00:00:04.037 --> 00:00:05.805\nThe letter arrived.\n\n"
                 "00:00:07.874 --> 00:00:09.609\nThe wand chose.\n", encoding="utf-8")
    assert w.vtt_spans(str(p)) == [(4.037, 5.805), (7.874, 9.609)]


def test_an_escaped_speaker_mark_is_not_a_song(tmp_path):
    p = tmp_path / "subs.en.vtt"
    p.write_text(DQM_ROLLING, encoding="utf-8")        # [music] cues + "&gt;&gt; Two girls ..."
    assert not w.vtt_is_song(str(p))
    q = tmp_path / "song.en.vtt"
    q.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n[Music]\n\n00:00:04.000 --> 00:00:06.000\n♪ la la ♪\n",
                 encoding="utf-8")
    assert w.vtt_is_song(str(q))


def test_a_weak_multi_char_read_is_listed_never_silent():
    # huawei-freeclip2s-2 2026-12-04: the Thai legal line read as Latin gibberish at 0.52-0.59 and vanished
    ocr = {"4.0": [], "5.0": hit("wmsuuunI asus unosiw aw", 0.587), "6.0": hit("O", 0.5), "7.0": hit("ab", 0.55)}
    assert w.classify(ocr["5.0"], set()) == ("clean", [])                # still not dirty on its own
    assert w.weak_reads(ocr["5.0"], set()) == ["wmsuuunI asus unosiw aw"]
    assert w.weak_reads(ocr["6.0"], set()) == [] and w.weak_reads(ocr["7.0"], set()) == []   # 1-2 chars
    assert w.weak_reads(hit("garbage", 0.3), set()) == []                # under WEAK_MIN
    d = w.describe(4.0, 7.0, [4.0, 5.0, 6.0, 7.0], [100] * 4, [5.0] * 4, [], ocr, set())
    assert d["weak"] == ["wmsuuunI asus unosiw aw"]
    assert "weak" not in w.describe(4.0, 7.0, [4.0, 5.0], [100] * 2, [5.0] * 2, [], {"4.0": []}, set())


def test_over_five_clean_seconds_is_built_without_asking():
    # Fix 2026-12-18: "ช่วงคลีนมากกว่า 5 วิสามารถทำได้เลยไม่ต้องมาถาม confirm"; acer-gp 12-17 asked over 7 s
    assert [w.verdict_of(s) for s in (0.0, 5.0, 5.1, 7.4, 14.9, 15.0)] == ["STOP", "STOP", "SHORT", "SHORT", "SHORT", "USABLE"]
    assert "do not ask Fix" in w.advice(7.4) and "to-presenter" in w.advice(0.0) and w.advice(21.5) == ""


# ---------------------------------------------------------------- subtitles the OCR cannot read (re-requiem-anniv 2026-12-24)
def quad(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


SUBBED = {"5.0": [(quad(699, 987, 1224, 1032), "情報正限", 0.98)], "9.5": [(quad(761, 986, 1158, 1034), "最想定", 1.0)]}   # as measured


def raws(frames):
    return {t: [w.raw_box(b, x, sc, 1920, 1080) for b, x, sc in f] for t, f in frames.items()}


def test_japanese_text_is_text():
    assert w.classify(hit("情報正限", 0.98), set())[0] == "text"
    assert w.classify(hit("公", 0.86), set()) == ("suspect", ["公"])                   # one glyph is a texture as often as not
    assert not w.DATE_RE.search("2021年2月東欧")          # a story caption: text, but its 10 s lead is no date reveal


def test_an_unread_line_in_the_subtitle_band_is_text():
    bands = w.sub_bands(raws(SUBBED))
    assert len(bands) == 1 and abs(bands[0][0] - 0.935) < 0.01
    raw = raws({"45.9": [(quad(857, 980, 1023, 1038), "", 0.0)], "58.2": [(quad(900, 988, 975, 1032), "<", 0.97)],
                "47.2": [(quad(1738, 889, 1804, 950), "茶", 0.28)], "57.6": [(quad(1243, 864, 1265, 886), "公", 0.53)]})
    m = {t: [] for t in raw}
    assert w.unread_subs(m, raw, bands) == 2
    assert [w.classify(m[t], set())[0] for t in ("45.9", "58.2", "47.2", "57.6")] == ["text", "text", "clean", "clean"]
    assert w.unread_subs(m, raw, bands) == 0                                             # once per frame


def test_no_band_without_two_different_lines():
    one = {str(t): SUBBED["5.0"] for t in range(6)}
    assert w.sub_bands(raws(one)) == [] and w.sub_bands(raws({"1": [(quad(100, 987, 500, 1032), "LEFT ONE", 0.9)],
                                                              "2": [(quad(100, 987, 500, 1032), "LEFT TWO", 0.9)]})) == []


def test_the_map_keeps_only_what_the_ocr_default_kept(monkeypatch, tmp_path):
    monkeypatch.setattr(w, "grab", lambda *a, **k: True)
    monkeypatch.setattr(w, "frame_size", lambda png: (1920, 1080))
    raw = {}
    found = [(quad(0, 0, 9, 9), "NOISE", 0.3), (quad(857, 980, 1023, 1038), "", 0.0), (quad(0, 0, 90, 90), "TITLE", 0.9)]
    out = w.ocr_frames("x.mp4", [1.0], lambda f: (found, None), str(tmp_path), 9.0, raw)
    assert [i["text"] for i in out["1.0"]] == ["TITLE"] and len(raw["1.0"]) == 3


def test_seed_times_take_the_longest_speech_first():
    assert w.seed_times([(0, 1), (10, 14), (20, 22)], 2) == [12.0, 21.0]


# ---- Opus reads the clean windows for burned text (2026-12-24: Japanese subs in 4 of 7 windows of the re-requiem trailer)
def test_look_times_cover_every_window_and_stay_under_the_cap():
    ts, step = w.look_times([{"start": 10.0, "end": 12.0}, {"start": 20.0, "end": 20.4}])
    assert ts == [10.25, 10.75, 11.25, 11.75, 20.2] and step == w.LOOK_STEP
    wins = [{"start": i * 20.0, "end": i * 20.0 + 15} for i in range(20)]
    ts, step = w.look_times(wins)
    assert len(ts) <= w.LOOK_MAX and step > w.LOOK_STEP and all(any(x["start"] < t < x["end"] for t in ts) for x in wins)


def test_only_subs_and_titles_cut_a_window():
    tiles = [{"n": n, "text": t, "kind": k} for n, t, k in ((1, "マジかよ", "sub"), (3, "x", "logo"), (3, "HP", "hud"), (4, "IN-GAME FOOTAGE", "title"),
                                                           (99, "x", "sub"))]
    assert w.look_spans([0.5, 1.0, 1.5, 2.0, 2.5], 0.5, tiles, {"INGAMEFOOTAGE"}) == [(0.5, 1.5)]


def test_look_text_reads_sheets_and_reports(monkeypatch, tmp_path):
    monkeypatch.delenv("OPUSREAD_OFF", raising=False)
    from PIL import Image

    def fake(src, t, out, dur=None):
        Image.new("RGB", (640, 360), "gray").save(out)
        return True
    monkeypatch.setattr(w, "look_sheets", lambda src, times, stem, dur, f=w.look_sheets: f(src, times, stem, dur, grab=fake))
    seen = []

    def read(files):
        seen.extend(Image.open(f).size for f in files)
        return {"tiles": [{"n": 13, "text": "くそ…", "kind": "sub"}], "failed": ["x"]}
    r = w.look_text("s.mp4", [{"start": 0.0, "end": 8.0}], str(tmp_path / "s"), read=read)
    assert seen == [(1536, 4 * 316), (1536, 2 * 316)] and not list(tmp_path.iterdir())
    assert r["spans"] == [(6.25, 7.25)] and r["hits"][0]["t"] == 6.75 and "1 of 2" in r["error"]


def test_look_text_off_or_without_windows_changes_nothing():
    assert w.look_text("s", [{"start": 0, "end": 2}], "s") == {"error": "off"}
    assert w.look_text("s", [], "s") == {"spans": [], "hits": []}


# ---- several frames at a time (2027-01-01: one after the other was 205 of the 254 s of a scan)
@pytest.fixture
def four(monkeypatch):
    monkeypatch.setattr(w, "frame_jobs", lambda src: 4)


def _grab(src, t, out, dur=None):
    time.sleep(0.05 if t == 0 else 0)       # the first frame is the last one ready
    with open(out, "w") as f:
        f.write(str(t))
    return t != 3


def _text(f):
    with open(f) as fh:
        return fh.read()


def test_each_frame_keeps_the_order_and_leaves_nothing(four, tmp_path):
    times = [0, 1, 2, 3, 2, 5, 6, 7, 8, 9]      # 2 comes twice, 3 has no frame
    got = w.each_frame("x", times, str(tmp_path / "_win_"), _text, grab=_grab)
    assert got == [None if t == 3 else str(t) for t in times]
    assert not list(tmp_path.iterdir())


def test_the_first_error_stops_the_rest(four, tmp_path):
    seen = []

    def use(f):
        seen.append(f)
        time.sleep(0.01)
        raise RuntimeError("ocr died")
    with pytest.raises(RuntimeError, match="ocr died"):
        w.each_frame("x", range(1, 60), str(tmp_path / "_win_"), use, grab=_grab)
    assert len(seen) < 30
    assert not list(tmp_path.iterdir())


def test_an_engine_reads_one_frame_at_a_time(four, monkeypatch, tmp_path):
    class Engine:
        def __init__(self):
            self.lock = threading.Lock()

        def __call__(self, f):
            assert self.lock.acquire(blocking=False), "two frames in one engine"
            time.sleep(0.002)
            self.lock.release()
            return [([[0, 0], [9, 0], [9, 9], [0, 9]], "t" + _text(f), 0.9)], None
    monkeypatch.setattr(w, "grab", _grab)
    monkeypatch.setattr(w, "frame_size", lambda f: (1920, 1080))
    raw = {}
    out = w.ocr_frames("x", list(range(20)), w.Readers(Engine), str(tmp_path), raw=raw)
    assert list(out) == [str(t) for t in range(20)]
    assert out["3"][0]["text"] == w.GRAB_FAILED and "3" not in raw
    assert all(out[str(t)][0]["text"] == f"t{t}" for t in range(20) if t != 3)


@pytest.mark.parametrize("probe, jobs", [("1920,1080\n", 4), ("720,1280\n", 4), ("3840,2160\n", 1), ("", 1)])
def test_a_4k_source_is_read_one_frame_at_a_time(monkeypatch, probe, jobs):
    monkeypatch.setattr(w.subprocess, "run", lambda *a, **k: type("P", (), {"stdout": probe})())
    assert w.frame_jobs("x.mp4") == jobs
