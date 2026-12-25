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


def test_more_than_two_hands_is_a_warning_with_its_seconds():
    over = [{"s": 1.5, "hands": 3, "where": "มือขวาบน"}, {"s": 2.0, "hands": 3, "where": ""}, {"s": 3.5, "hands": 3, "where": "x"}]
    g = cj.hands_gate({"tiles": 8, "over": over})
    assert g["warn"] and cj.gates_passed({"hands": g}) and "1.5-2.5, 3.5-4" in g["note"] and "มือขวาบน" in g["note"]
    for clean in ({"tiles": 8, "over": []}, {"error": "x"}, None):
        assert cj.hands_gate(clean) is None


def test_the_hand_count_skips_a_child_and_a_shot_with_no_person(monkeypatch):
    monkeypatch.setattr(cj, "scan_sheets", lambda raw, pre: ["/w/a1.jpg", "/w/a2.jpg"])
    seen = []
    monkeypatch.setattr(cj.subprocess, "run", lambda cmd, **k: seen.append(cmd) or types.SimpleNamespace(stdout='{"tiles": 12, "over": []}\n'))
    j = {"mode": "hands", "workdir": "/w"}
    assert cj.hand_count(j, 2, "/w/r.mp4") == {"tiles": 12, "over": []} and seen[0][2:] == ["hands", "/w/a1.jpg", "/w/a2.jpg"]
    assert cj.hand_count({**j, "mode": "product"}, 1, "r") is None and cj.hand_count({**j, "cast": "family"}, 1, "r") is None and len(seen) == 1
