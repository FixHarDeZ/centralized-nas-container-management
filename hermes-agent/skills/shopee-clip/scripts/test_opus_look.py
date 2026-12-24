"""opus_look (Opus 5.6 on the identity sheet, 2026-12-24): a line for Fix under the shot, never a stop."""
import subprocess
import types

from test_clipjob import cj, roster  # noqa: F401


def job(look):
    return {"job": "t", "shots": [{"k": 1, "state": "submitted", "idcheck": {"look": look}}]}


def test_wrong_warns_with_two_lines_and_minor_is_one_info_line():
    d = ["ของจริงเป็นแท่ง ในวิดีโอเป็นปืน", "b", "c"]
    g = cj.look_gate(job({"verdict": "wrong", "differences": d}), 1)
    assert g["warn"] and cj.gates_passed({"look": g}) and d[0] in g["note"] and "/ b" in g["note"] and "/ c" not in g["note"]
    g = cj.look_gate(job({"verdict": "minor", "differences": d}), 1)
    assert g["info"] and not g.get("warn") and g["note"].endswith(d[0])


def test_same_an_error_and_an_older_job_say_nothing():
    for look in ({"verdict": "same", "differences": []}, {"error": "TimeoutExpired"}, {}, None):
        assert cj.look_gate(job(look), 1) is None


def test_the_helper_is_called_with_the_sheet_and_a_failure_is_an_error(monkeypatch):
    seen = []

    def run(cmd, **k):
        seen.append(cmd)
        return types.SimpleNamespace(stdout='note\n{"verdict": "same", "differences": []}\n')
    monkeypatch.setattr(cj.subprocess, "run", run)
    assert cj.opus_look("/w/shot1_id.jpg", 2)["verdict"] == "same"
    assert cj.os.path.exists(seen[0][1]) and seen[0][2:] == ["product", "/w/shot1_id.jpg", "--refs", "2"]

    def late(cmd, **k):
        raise subprocess.TimeoutExpired(cmd, 90)
    monkeypatch.setattr(cj.subprocess, "run", late)
    assert cj.opus_look("/w/s.jpg", 1) == {"error": "TimeoutExpired"}
