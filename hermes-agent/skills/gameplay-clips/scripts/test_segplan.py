"""segplan: frame-exact layout of Hermes' picks, and the refusals that replace hand math."""
import importlib.util
import json
import os

_spec = importlib.util.spec_from_file_location(
    "segplan", os.path.join(os.path.dirname(os.path.abspath(__file__)), "segplan.py"))
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)

WINS = [(20.12, 21.62), (22.12, 23.88), (24.12, 25.37), (27.88 + 0.23, 35.38), (35.62, 39.88)]


def table(tmp_path, wash=True, rebase=0.0, split=()):
    t = {"src": "/w/src_clean.mp4", "rebase": rebase, "speech_vtt": "/w/src_clean_speech.vtt",
         "windows": [{"n": i, "start": a, "end": b, "dur": round(b - a, 2), **({"split": 0.9} if i in split else {})}
                     for i, (a, b) in enumerate(WINS, 1)]}
    if wash:
        t["wash"] = [[27.85, 28.11]]
    p = tmp_path / "t_windows.json"
    p.write_text(json.dumps(t))
    return str(p)


def run(tmp_path, capsys, *args, **kw):
    rc = sp.main([table(tmp_path, **kw), *args])
    return rc, capsys.readouterr().out


def segs_of(out):
    return json.loads([ln for ln in out.splitlines() if ln.startswith("[")][-1])


def test_zelda_16s_does_not_fit_and_names_the_dur(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, "--dur", "16", "--picks", "W4@31.9:hero,W1,W2,W3,W4,W5")
    assert rc == 1 and "DOES NOT FIT" in out and "15.5 s" in out


def test_zelda_15_5_fits_frame_exact(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@31.9:hero,W1,W2,W3,W4,W5")
    assert rc == 0
    segs = segs_of(out)
    frames = [round(s["dur"] * 30) for s in segs]
    assert sum(frames) == 465 and all(abs(s["dur"] * 30 - f) < 0.01 for s, f in zip(segs, frames))
    assert segs[0]["mode"] == "hero" and segs[0]["in"] >= 31.9
    w4 = segs[4]
    assert w4["in"] >= 28.11 and w4["in"] + w4["dur"] <= 31.9 + 1e-6     # stops at the hero's pin
    last = segs[-1]
    assert last["dur"] >= 4.0 and last["in"] + last["dur"] <= 39.88
    for s in segs:
        a, b = next((a, b) for a, b in WINS if a <= s["in"] < b)
        assert s["in"] >= a and s["in"] + s["dur"] <= b + 1e-6
        assert s["snap"] is False and "audio_in" not in s


def test_old_table_refused_with_rerun_command(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W1", wash=False)
    assert rc == 2 and "windows.py src_clean.mp4 --vtt src_clean_speech.vtt" in out


def test_rebase_sets_master_audio(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, "--dur", "6", "--picks", "W4@31.9:hero,W5", rebase=10.0)
    assert rc == 0
    for s in segs_of(out):
        assert s["audio_src"] == "master" and abs(s["audio_in"] - (s["in"] - 10.0)) < 1e-6


def test_short_end_card(tmp_path, capsys):
    ec = tmp_path / "ec.json"
    ec.write_text(json.dumps({"seg": {"src": "trailer", "in": 150.85, "dur": 1.9, "crop": [533, 301, 892, 440]}}))
    rc, out = run(tmp_path, capsys, "--dur", "12", "--picks", "W4@31.9:hero,W5", "--endcard", str(ec))
    assert rc == 3 and "END CARD TOO SHORT" in out and "0.30 s" in out
    rc, out = run(tmp_path, capsys, "--dur", "8", "--picks", "W4@31.9:hero,W5", "--endcard", str(ec), "--short-card-ok")
    assert rc == 0 and segs_of(out)[-1]["endcard"] is True and abs(segs_of(out)[-1]["dur"] - 1.9) < 1e-6


def test_null_crop_card_needs_wide(tmp_path, capsys):
    ec = tmp_path / "ec.json"
    ec.write_text(json.dumps({"problem": "40 in the title block", "seg": {"src": "trailer", "in": 50.0, "dur": 4.5, "crop": None}}))
    rc, out = run(tmp_path, capsys, "--dur", "10", "--picks", "W4@31.9:hero,W5", "--endcard", str(ec))
    assert rc == 3 and "REFUSED" in out
    rc, out = run(tmp_path, capsys, "--dur", "10", "--picks", "W4@31.9:hero,W5", "--endcard", str(ec), "--endcard-wide")
    last = segs_of(out)[-1]
    assert rc == 0 and last["wide"] is True and "crop" not in last


def test_write_merges_only_segs_and_dur(tmp_path, capsys):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"dur": 20, "fps": 30, "caps": [{"text": "OPEN WORLD"}], "segs": []}))
    rc, _ = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@31.9:hero,W1,W2,W3,W4,W5", "--write", str(plan))
    p = json.loads(plan.read_text())
    assert rc == 0 and p["dur"] == 15.5 and len(p["segs"]) == 6 and p["caps"] == [{"text": "OPEN WORLD"}]


def two_tables(tmp_path):
    """gta6-codebox-gp2 2026-11-25: hero from the raw clip, windows from two square crops of the vertical clips."""
    raw = {"src": "/w/tr_np20.mp4", "rebase": 0.0, "wash": [], "speech": [], "dur": 19.26,
           "windows": [{"n": 1, "start": 10.38, "end": 13.62, "dur": 3.24}]}
    a = {"src": "/w/winsqa_np20.mp4", "rebase": 0.0, "wash": [], "speech": [], "dur": 19.26,
         "windows": [{"n": 1, "start": 0.0, "end": 7.75, "dur": 7.75}, {"n": 2, "start": 10.25, "end": 13.62, "dur": 3.37}]}
    b = {"src": "/w/winsqa_np19.mp4", "rebase": 0.0, "wash": [], "speech": [[14.0, 19.0]], "dur": 19.0,
         "windows": [{"n": 1, "start": 0.0, "end": 8.0, "dur": 8.0}, {"n": 2, "start": 10.0, "end": 12.4, "dur": 2.4}]}
    out = []
    for name, t in (("raw", raw), ("a", a), ("b", b)):
        p = tmp_path / f"{name}_windows.json"
        p.write_text(json.dumps(t))
        out.append(str(p))
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"trailer": "/w/tr_np20.mp4", "segs": [], "dur": 0}))
    return out, str(plan)


def test_several_tables_set_src_and_audio_per_source(tmp_path, capsys):
    (raw, a, b), plan = two_tables(tmp_path)
    rc = sp.main([raw, a, b, "--dur", "15", "--picks", "A:W1@10.4:hero,B:W1@0.1,B:W1@3.85,C:W1@0.1,C:W2",
                  "--write", plan])
    out = capsys.readouterr().out
    assert rc == 0, out
    segs = json.load(open(plan))["segs"]
    assert segs[0]["src"] == "trailer" and "audio_src" not in segs[0]          # the plan's own trailer
    assert [s["src"] for s in segs[1:]] == ["/w/winsqa_np20.mp4"] * 2 + ["/w/winsqa_np19.mp4"] * 2
    assert segs[1]["audio_src"] == "/w/winsqa_np20.mp4"
    # one source block = one continuous music bed: the second seg's audio picks up where the first ended
    assert abs(segs[2]["audio_in"] - (segs[1]["audio_in"] + segs[1]["dur"])) < 1e-3
    assert segs[3]["audio_in"] == segs[3]["in"]                                # a new block starts at its picture
    assert round(sum(s["dur"] for s in segs) * 30) == 450


def test_continuous_bed_never_runs_into_that_sources_speech(tmp_path, capsys):
    """The block C:W2@10.0 + C:W1 would run its bed from 10.0 into C's speech at 14 s: the bed moves to the first
    speech-free stretch that holds the whole block (0.1), the way Hermes laid gta6's np20 bed by hand."""
    (raw, a, b), plan = two_tables(tmp_path)
    rc = sp.main([raw, a, b, "--dur", "10", "--picks", "A:W1@10.4:hero,C:W2,C:W1@0.1", "--write", plan])
    out = capsys.readouterr().out
    assert rc == 0, out
    segs = json.load(open(plan))["segs"]
    s1, s2 = segs[1], segs[2]
    assert s1["audio_in"] == 0.1 and abs(s2["audio_in"] - (0.1 + s1["dur"])) < 1e-3
    assert "music jump" not in out


def test_a_block_that_fits_nowhere_follows_the_pictures(tmp_path, capsys):
    (raw, a, b), plan = two_tables(tmp_path)
    from pathlib import Path
    t = json.loads(Path(b).read_text()); t["speech"] = [[3.0, 4.0], [9.0, 10.0], [12.5, 14.0]]
    Path(b).write_text(json.dumps(t))
    rc = sp.main([raw, a, b, "--dur", "10", "--picks", "A:W1@10.4:hero,C:W2,C:W1@0.1", "--write", plan])
    out = capsys.readouterr().out
    assert rc == 0 and "music jump inside segs 1-2" in out
    segs = json.load(open(plan))["segs"]
    assert segs[1]["audio_in"] == segs[1]["in"] and segs[2]["audio_in"] == segs[2]["in"]


def test_one_table_keeps_the_old_output(tmp_path, capsys):
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "A:W4@31.9:hero,W1,W2,W3,W4,W5")
    assert rc == 0 and all(s["src"] == "trailer" and "audio_in" not in s for s in segs_of(out))


def test_unknown_table_letter(tmp_path, capsys):
    import pytest
    with pytest.raises(SystemExit, match="table B"):
        run(tmp_path, capsys, "--dur", "15.5", "--picks", "B:W1")


def test_audio_override_keeps_one_bed_across_the_raw_and_its_crop(tmp_path, capsys):
    """gta6's hand plan: the hero (raw np20) and the np20 crop's windows ran ONE bed on master_np20; np19 its own."""
    (raw, a, b), plan = two_tables(tmp_path)
    rc = sp.main([raw, a, b, "--dur", "15", "--picks", "A:W1@10.4:hero,B:W1@0.1,B:W1@3.85,C:W1@0.1,C:W2",
                  "--audio", "B=master", "--audio", "C=/w/master_np19.mp4", "--write", plan])
    assert rc == 0, capsys.readouterr().out
    segs = json.load(open(plan))["segs"]
    assert segs[1]["audio_src"] == "master" and segs[1]["src"] == "/w/winsqa_np20.mp4"
    # hero + 2 windows = 9.5 s does not fit after 10.4 in a 19.26 s clip: one bed from 0.1, as in his hand plan
    assert segs[0]["audio_in"] == 0.1 and abs(segs[1]["audio_in"] - (0.1 + segs[0]["dur"])) < 1e-3
    assert abs(segs[2]["audio_in"] - (segs[1]["audio_in"] + segs[1]["dur"])) < 1e-3
    assert segs[3]["audio_src"] == "/w/master_np19.mp4" and segs[3]["audio_in"] == segs[3]["in"]
    assert abs(segs[4]["audio_in"] - (segs[3]["audio_in"] + segs[3]["dur"])) < 1e-3


def test_a_source_without_audio_is_refused(tmp_path, capsys, monkeypatch):
    (raw, a, b), plan = two_tables(tmp_path)
    monkeypatch.setattr(sp, "has_audio", lambda p: p != "/w/winsqa_np19.mp4")
    rc = sp.main([raw, a, b, "--dur", "12", "--picks", "A:W1@10.4:hero,C:W1@0.1", "--write", plan])
    out = capsys.readouterr().out
    assert rc == 4 and "NO AUDIO" in out and "--audio C=" in out


def test_a_split_screen_window_picked_without_an_offset_is_named(tmp_path, capsys):
    """ittw-gameplay 2026-12-01: split-screen windows went into the plan centre-cropped, both players cut."""
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@31.9:hero,W1,W2,W3,W4,W5", split=(2, 4))
    assert rc == 0 and "SPLIT-SCREEN" in out and "W2" in out and "W4@31.9:hero" in out
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@31.9:hero+hero_x=480,W1,W2+win_x=-420,W3,W4+wide,W5",
                  split=(2, 4))
    assert rc == 0 and "SPLIT-SCREEN" not in out


def test_two_picks_of_one_window_on_the_same_start_are_refused(tmp_path, capsys):
    """immziv-xbox-pad 2026-12-06: a pin at the window start + an unpinned pick of the same window both got the
    window's `in` -> the same footage twice in the clip."""
    import pytest
    with pytest.raises(SystemExit, match="same footage twice"):
        run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@28.11:hero,W1,W2,W4,W5")
    rc, out = run(tmp_path, capsys, "--dur", "15.5", "--picks", "W4@31.9:hero,W1,W2,W3,W4,W5")
    assert rc == 0
