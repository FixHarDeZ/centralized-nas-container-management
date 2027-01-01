"""Fix 2027-01-01 «Bimosonic เสียงพากผิดไปหมด … ทำไมไม่ใช้เสียงจากต้นฉบับ เสียงพูดเลยไม่ตรงปาก» (bimosonic-10, hanse-uv-10)."""
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
GP = os.path.join(HERE, "..", "..", "gameplay-clips", "scripts")
sys.path[:0] = [HERE, GP]
import clipjob as cj  # noqa: E402
import hervoice  # noqa: E402
import insert3d as i3  # noqa: E402
import post_presenter as pp  # noqa: E402
import product_build as pb  # noqa: E402
import vo_split  # noqa: E402

# what the small model hears in the real files
HER = {"t0": 4.43, "t1": 7.05, "text": "สะอาดหมดจดด้วยระบบอัลตราโซนิคค่ะ"}
SEEN = [x / 2 for x in range(20)]


def job(tmp_path, talks=HER, seen=SEEN, mode="hands"):
    f = tmp_path / "shot1_a1.mp4"
    f.write_bytes(b"v")
    shot = {"k": 1, "state": "approved", "file": str(f), "gates": {"person": {"ok": False, "seen": seen}} if seen else {}}
    if talks is not None:
        shot["talks"] = talks
    return {**cj.new_job("bimosonic-10", "gameplay", "BimoSonic", "https://s.shopee.co.th/x"), "mode": mode, "workdir": str(tmp_path),
            "shots": [shot, {"k": 2, "state": "approved", "gates": {}}]}


VO = {"flags": [], "subs": [[0.1, 3.1, "คราบฝังลึกทั้งหมด"]]}


def test_no_voice_over_goes_on_a_face_that_talks(tmp_path, monkeypatch):
    monkeypatch.delenv("VOICE_OVER_OK", raising=False)
    j = job(tmp_path)
    why = hervoice.problem(j)
    assert "4.4-7.0" in why or "4.4-7.1" in why
    assert "post_presenter.py" in why and "VOICE_OVER_OK" not in why                     # an override in a refusal is an instruction to IU
    assert cj.flow_voice_problems(j, VO) == [why]
    assert cj.flow_voice_problems(j, {**VO, "scenes": [{"video": "scene1_raw.mp4"}]}) == []


@pytest.mark.parametrize("talks,seen,mode", [({}, SEEN, "hands"), (HER, [], "hands"), (HER, [0.0, 0.5, 1.0], "hands"), ({"error": "TimeoutExpired"}, [], "hands"),
                                             (HER, SEEN, "product")])
def test_every_other_hands_clip_keeps_its_voice_over(tmp_path, monkeypatch, talks, seen, mode):
    monkeypatch.setattr(hervoice, "ask", lambda f: {})
    j = job(tmp_path, talks, seen, mode)
    assert hervoice.problem(j) == "" and cj.flow_voice_problems(j, VO) == []


@pytest.mark.parametrize("talks", [None, {"error": "TimeoutExpired"}])
def test_a_check_that_failed_at_ready_runs_again_at_the_build(tmp_path, monkeypatch, talks):
    asked = []
    monkeypatch.setattr(hervoice, "ask", lambda f: asked.append(f) or HER)
    assert hervoice.problem(job(tmp_path, talks)) and asked == [str(tmp_path / "shot1_a1.mp4")]


def test_the_builder_stops_before_it_makes_a_voice(tmp_path, monkeypatch):
    monkeypatch.setenv("CLIPJOB_DIR", str(tmp_path / "jobs"))
    monkeypatch.setenv("HEAVY_LOCK_HELD", "1")
    wd = tmp_path / "bimosonic-10"
    wd.mkdir()
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "bimosonic-10.json").write_text(json.dumps(job(wd), ensure_ascii=False))
    (wd / "plan.json").write_text(json.dumps({"shots": ["shot1_raw_720.mp4"]}))
    monkeypatch.setattr(sys, "argv", ["product_build.py", str(wd / "plan.json")])
    with pytest.raises(SystemExit, match="with her face in the picture"):
        pb.main()


def test_fix_is_told_what_she_says_next_to_her_face(tmp_path, monkeypatch):
    j = job(tmp_path, None)
    face = cj.her_voice(j, 1, {"ok": False, "note": "คลิปมือแต่เห็นหน้าคน วินาทีที่ 0-10", "seen": SEEN}, HER)
    assert "เธอพูดว่า «สะอาดหมดจด" in face["note"] and "ใช้เสียงเธอ" in face["note"] and j["shots"][0]["talks"] == HER
    assert cj.her_voice(j, 1, {"note": "n", "seen": SEEN}, {})["note"] == "n"


def test_todo_and_the_tap_name_the_builder_that_keeps_her_voice(tmp_path, monkeypatch):
    """Without a report `todo` sent IU to gen_vo_natural.py: one of ten TTS requests a day, for a voice the build then refuses."""
    monkeypatch.setattr(cj, "job_words", lambda *a, **k: [])
    j = job(tmp_path)
    for said in (cj.voice_problems(j)[0], cj.tries_next(j)):
        assert "post_presenter.py" in said and "gen_vo_natural" not in said
    quiet = job(tmp_path, {})
    for said in (cj.voice_problems(quiet)[0], cj.tries_next(quiet)):
        assert "gen_vo_natural" in said


def test_a_script_nobody_speaks_is_a_flag():
    """wrong_builder lets a ✋ plan with a `script` in: on a silent shot post_presenter itself must stop it."""
    import voiceflags
    said = {"text": HER["text"], "status": "SKIPPED", "free_status": "SKIPPED", "ratio": 0, "t0": 0, "t1": 1}
    flags, _ = voiceflags.judge([said], [], 1.0, "", HER["text"])
    assert any("most of the line is not the script" in f for f in flags)


def test_the_speech_check_gives_up_soon_when_another_heavy_job_runs(monkeypatch):
    seen = {}

    def run(cmd, **kw):
        seen.update(kw)
        return subprocess.CompletedProcess(cmd, 75, "", "BUSY")
    monkeypatch.setattr(hervoice.subprocess, "run", run)
    assert hervoice.ask("x.mp4") == {"error": "IndexError"} and seen["env"]["HEAVY_WAIT_S"] == "20" and seen["timeout"] <= 90


def test_the_presenter_post_takes_a_hands_clip_that_speaks(tmp_path, monkeypatch):
    """It refused every ✋ job, so the one builder that keeps her voice was closed."""
    monkeypatch.setattr(cj, "job_words", lambda *a, **k: [])
    monkeypatch.setattr(i3, "job_of", lambda wd: job(tmp_path))
    quiet = {"video": "s2.mp4", "silent": True}
    assert pp.wrong_builder(str(tmp_path), [quiet, quiet]) and pp.wrong_builder(str(tmp_path))
    assert pp.wrong_builder(str(tmp_path), [{"video": "s1.mp4", "script": HER["text"]}, quiet]) is None


# ---------------------------------------------------------------- the style tag read aloud
SAYS = ["คราบฝังลึกทั้งหมด ล้างด้วยคลื่นเสียง", "ละเอียดถึงซอกมุม ไม่ต้องขัดเองแล้ว", "คุ้มมาก ลองดูเลยค่ะ"]
STYLE = ["Cheerful", " Casual", " Like", " Telling", " A", " Friend"]
THAI = ["ครับ", "ฟัง", "ลึก", "ทั้งหมด", " ลาง", "ด้วย", "คลื่น", "เสียง", " ละเอียด", "ถึง", "ซอก", "บุ่ม", "ไม่ต้อง", "ขัด", "เอง", "แล้ว", " คุ้มมาก", " ลองดู", "เลยค่ะ"]


def at(words, t0=0.0):
    return [(w, t0 + 0.4 * i, t0 + 0.4 * i + 0.4) for i, w in enumerate(words)]


def test_a_take_that_reads_its_style_aloud_is_heard():
    assert "Telling A Friend" in vo_split.read_aloud(at(STYLE + THAI), SAYS)
    assert vo_split.read_aloud(at(THAI), SAYS) == "" and vo_split.read_aloud([], SAYS) == ""
    assert vo_split.read_aloud(at(["เชียร์ฟูล", "แคชชวล", "ไลค์เทลลิ่ง", "อะเฟรนด์"] + THAI), SAYS)                    # the ASR may spell it in Thai
    assert vo_split.read_aloud(at(["Socket", " AM", "5", " ใส่ได้", "ทั้ง", " DDR", "5"]), ["ซ็อกเก็ต AM5 ใส่ได้ทั้ง DDR5 ตัวนี้เลยอะ"]) == ""      # asus-x870e


STUB = """import base64, io, json, os, types, urllib.request
N = types.SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
def opened(req, timeout=0):
    with open(os.path.join(HERE, 'asked'), 'a') as f:
        f.write(json.loads(req.data)['contents'][0]['parts'][0]['text'].split(chr(10))[0] + chr(10))
    wav = base64.b64encode(open(os.path.join(HERE, '..', 'take.wav'), 'rb').read()).decode()
    return io.BytesIO(json.dumps({'candidates': [{'content': {'parts': [{'inlineData': {'data': wav, 'mimeType': 'audio/wav'}}]}}]}).encode())
urllib.request.urlopen = opened
"""


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="no ffmpeg")
@pytest.mark.parametrize("stays", [False, True])
def test_the_take_is_asked_for_again_without_the_style(tmp_path, stays):
    """The real script: a Gemini that answers with one tone, a Whisper that hears the style on the first take (or on every take)."""
    import wave
    np = pytest.importorskip("numpy")
    sr, lines = 48000, [(0.2, 2.2), (2.8, 4.8), (5.4, 7.4)]
    t = np.arange(int(7.6 * sr)) / sr
    x = np.sin(2 * np.pi * 220 * t) * 9000 * sum(((t >= a) & (t < b)) for a, b in lines)
    with wave.open(str(tmp_path / "take.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.astype("<i2").tobytes())
    (tmp_path / "plan.json").write_text(json.dumps({"engine": "gemini", "style": "cheerful, casual", "phrases": [{"say": s, "sub": s, "gap_after": 0.3} for s in SAYS]},
                                                   ensure_ascii=False))
    stub = tmp_path / "stub"
    stub.mkdir()
    (stub / "faster_whisper.py").write_text(STUB + f"SAYS, AT, STAYS = {SAYS!r}, {lines!r}, {stays!r}\n" + """
def word(w, a, b): return N(word=w, start=a, end=b)
GOOD = [word(c, a + (b - a) * i / len(s), a + (b - a) * (i + 1) / len(s)) for s, (a, b) in zip(SAYS, AT) for i, c in enumerate(s)]
class WhisperModel:
    def __init__(self, *a, **k): pass
    def transcribe(self, *a, **k):
        first = open(os.path.join(HERE, 'asked')).read().count(chr(10)) == 1
        return [N(words=([word('Cheerful casual like', 0.0, 0.2)] if first or STAYS else []) + GOOD)], None
""")
    (stub / "sitecustomize.py").write_text("import faster_whisper\n")
    r = subprocess.run([sys.executable, os.path.join(GP, "gen_vo_natural.py"), "plan.json"], cwd=tmp_path, capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(stub), "HEAVY_LOCK_HELD": "1", "GEMINI_API_KEY": "x"})
    asked = (stub / "asked").read_text().splitlines()
    assert [a.startswith("[cheerful, casual]") for a in asked] == [True, False], r.stdout + r.stderr
    if stays:
        assert r.returncode == 1 and "GATE FAIL: the take says «Cheerful casual like" in r.stderr and not list(tmp_path.glob("*.ass"))
    else:
        assert r.returncode == 0 and "TAKE AGAIN" in r.stdout and list(tmp_path.glob("*.timeline.json")), r.stdout + r.stderr
