"""facematch.py's verdict and clipjob's face gate, on the scores of real clips (2026-12-19); no OpenCV, no model."""
import hashlib
import io
import json
import types

import facematch as fm
import pytest
import test_clipjob

cj = test_clipjob.cj


def test_the_verdict_takes_the_best_frame_for_the_portrait_and_the_median_for_the_pair():
    wrench1 = [0.314, 0.30, 0.28, 0.28, 0.25]
    assert fm.judge(wrench1, [])["portrait"]["ok"] is False
    v = fm.judge([0.556, 0.40, 0.39, 0.30], [0.41, 0.42, 0.57, 0.40])
    assert v["portrait"]["ok"] is True and v["prev"]["ok"] is False
    assert fm.judge([0.02, 0.01, 0.60], [0.55, 0.60, 0.73]) == {"portrait": {"best": 0.6, "median": 0.02, "ok": True},
                                                               "prev": {"median": 0.6, "ok": True}}
    assert fm.judge([0.1, 0.1], [0.1]) == {}                       # two frames with a face are no reading


def test_a_model_is_fetched_once_and_pinned(tmp_path):
    body, calls = b"onnx", []
    spec = ("m.onnx", "dir/", hashlib.sha256(body).hexdigest())
    def opener(url, timeout):
        calls.append(url); return io.BytesIO(body)
    p = fm.model(spec, str(tmp_path), opener)
    assert p == fm.model(spec, str(tmp_path), opener) and len(calls) == 1 and calls[0].endswith("/dir/m.onnx")
    with pytest.raises(ValueError, match="sha256"):
        fm.model(("n.onnx", "dir/", "0" * 64), str(tmp_path), opener)
    assert [f.name for f in tmp_path.iterdir()] == ["m.onnx"]


@pytest.fixture
def two(tmp_path, monkeypatch):
    monkeypatch.delenv("CLIPJOB_NO_FACE")
    monkeypatch.setattr(cj, "character_image", lambda n: "/p.jpg")
    j = test_clipjob.job(2, prod="auto"); j["workdir"] = str(tmp_path)
    for k in (1, 2):
        f = tmp_path / f"s{k}.mp4"; f.write_bytes(b"x"); j["shots"][k - 1]["file"] = str(f)
    said = {}
    def fake(cmd, **kw):
        said["cmd"] = cmd
        return types.SimpleNamespace(stdout=json.dumps(said["out"]), returncode=0)
    monkeypatch.setattr(cj.subprocess, "run", fake)
    return j, said


def test_another_face_fails_the_auto_gate(two):
    j, said = two
    said["out"] = {"portrait": {"best": 0.314, "median": 0.28, "ok": False}, "frames": 8}
    g = cj.face_gate(j, 1, j["shots"][0]["file"])
    assert g["ok"] is False and "หน้าไม่เหมือนน้องมุก (0.31" in g["note"] and "--prev" not in said["cmd"]
    said["out"] = {"portrait": {"best": 0.556, "median": 0.4, "ok": True}, "prev": {"median": 0.414, "ok": False}, "frames": 8}
    g = cj.face_gate(j, 2, j["shots"][1]["file"])
    assert g["ok"] is False and g["note"].startswith("คนละหน้ากับช็อต 1 (0.41") and "--prev" in said["cmd"]
    said["out"] = {"portrait": {"best": 0.6, "median": 0.5, "ok": True}, "prev": {"median": 0.7, "ok": True}}
    assert cj.face_gate(j, 2, "x") == {"ok": True, "note": "", "sim": said["out"]}


def test_a_face_fix_kept_is_the_face_from_there_on(two):
    j, said = two
    j["shots"][0].update(state="approved", gates={"face": {"ok": False, "sim": {"portrait": {"ok": False}}}})
    said["out"] = {"portrait": {"best": 0.2, "median": 0.2, "ok": False}, "prev": {"median": 0.7, "ok": True}}
    assert cj.face_gate(j, 2, "x")["ok"] is True
    sf = {"file": "/w/shot1_last.jpg", "from": 1, "faceless": []}
    assert "leave the character chip OUT" in cj.start_frame_next(j, 2, sf)


def test_his_own_file_gets_a_note_about_the_two_shots_only(two):
    j, said = two
    said["out"] = {"portrait": {"best": 0.2, "median": 0.2, "ok": False}}
    assert cj.face_gate(j, 1, "x", fix_review=True) is None
    said["out"]["prev"] = {"median": 0.41, "ok": False}
    g = cj.face_gate(j, 2, "x", fix_review=True)
    assert g["ok"] and g["warn"] and "คนละหน้า" in g["note"] and "ไม่เหมือน" not in g["note"]


def test_what_cannot_be_read_never_blocks(two, monkeypatch):
    j, said = two
    said["out"] = {"frames": 1}
    assert cj.face_gate(j, 1, "x") is None
    assert cj.face_gate({**j, "mode": "hands"}, 1, "x") is None
    monkeypatch.setattr(cj, "character_image", lambda n: None)
    assert cj.face_gate({**j, "cast": "family"}, 2, "x") is None
    def broken(*a, **k):
        raise OSError("no uv")
    monkeypatch.setattr(cj.subprocess, "run", broken)
    assert cj.face_gate(j, 2, "x") is None
