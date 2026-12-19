"""ytget.py: a bot check is a coin toss per request (2026-12-18: 2 of 6 plain calls), so one failed call is never an answer."""
import json
import os

import ytget as y

BOT = "ERROR: [youtube] x8NW1MIn6S0: Sign in to confirm you’re not a bot. This helps protect our community."
AGE = "ERROR: [youtube] x: Sign in to confirm your age. This video may be inappropriate for some users."


def play(monkeypatch, tmp_path, answers, **kw):
    """answers = [(rc, stdout, stderr)] in call order. -> (result, seconds slept, [client per call])."""
    log = tmp_path / "yt.jsonl"
    monkeypatch.setattr(y, "LOG", str(log))
    slept, calls, t = [], [], [0.0]

    def call(args, timeout):
        calls.append("android_vr" if "youtube:player_client=android_vr" in args else "default")
        t[0] += 4
        return answers[min(len(calls), len(answers)) - 1]
    monkeypatch.setattr(y, "call", call)

    def sleep(s):
        slept.append(s); t[0] += s
    res = y.run(["-J"], "u", "meta", "job-a", sleep=sleep, clock=lambda: t[0], **kw)
    return res, sum(slept), calls, [json.loads(x) for x in log.read_text().splitlines()]


def test_the_messages():
    assert y.outcome(1, BOT, False) == "blocked" and y.outcome(1, "HTTP Error 429: Too Many Requests", False) == "blocked"
    assert y.outcome(1, AGE, False) == "gone" and y.outcome(1, "ERROR: [youtube] a: This video is unavailable", False) == "gone"
    assert y.outcome(0, "", True) == "ok" and y.outcome(0, "", False) == "error" and y.outcome(2, "no such option", False) == "error"


def test_it_keeps_trying_through_a_bot_check(monkeypatch, tmp_path):
    res, slept, calls, rows = play(monkeypatch, tmp_path, [(1, "", BOT)] * 6 + [(0, "{}", "")])
    assert res["result"] == "ok" and res["tries"] == 7 and calls[:4] == ["default", "android_vr"] * 2
    assert rows[-1]["result"] == "ok" and rows[-1]["job"] == "job-a" and rows[-1]["tries"] == 7


def test_blocked_is_said_only_after_every_try_and_inside_the_terminals_limit(monkeypatch, tmp_path):
    res, slept, calls, rows = play(monkeypatch, tmp_path, [(1, "", BOT)])
    assert res["result"] == "blocked" and len(calls) == y.TRIES and slept < 300 and rows[-1]["result"] == "blocked"
    assert y.DEADLINE_S + 60 < 600


def _row(at, result, target="https://www.youtube.com/watch?v=a", kind="get"):
    return json.dumps({"at": at, "job": "itdd", "kind": kind, "target": target, "result": result}) + "\n"


def test_after_a_block_youtube_gets_two_tries_for_an_hour(monkeypatch, tmp_path):
    """itdd 2026-12-19: 24 refusals in three runs, ~17 min, then Dailymotion gave the same trailer in 40 s."""
    log = tmp_path / "yt.jsonl"; monkeypatch.setattr(y, "LOG", str(log))
    calls, at = [], "2026-12-19T01:18:09+0700"
    t = y.datetime.datetime.strptime(at, "%Y-%m-%dT%H:%M:%S%z").timestamp()
    monkeypatch.setattr(y, "call", lambda args, timeout: calls.append(args) or (1, "", BOT))

    def tries(target, wall, rows):
        log.write_text("".join(rows)); calls.clear()
        y.run(["-J"], target, "get", "b", sleep=lambda s: None, clock=lambda: 0.0, wall=lambda: wall)
        return len(calls)
    yt, dm = "https://youtu.be/b", "https://www.dailymotion.com/video/x8gohny"
    blocked = [_row(at, "blocked")]
    assert tries(yt, t + 600, blocked) == 2 and tries("ytsearch8:x", t + 600, blocked) == 2
    assert tries(yt, t + 600, blocked + ["not json\n", _row(at, "ok", dm)]) == 2        # another site says nothing about YouTube
    assert tries(yt, t + 3700, blocked) == y.TRIES and tries(dm, t + 600, blocked) == y.TRIES
    assert tries(yt, t + 600, blocked + [_row(at, "ok")]) == y.TRIES and tries(yt, t + 600, []) == y.TRIES
    assert tries(yt, t + 600, [_row(at, "blocked", kind="subs")]) == y.TRIES          # the subs endpoint 429s on good days
    assert tries(yt, t + 600, blocked + [_row(at, "ok", kind="subs")]) == 2
    log.unlink(); assert y.yt_blocked(t) is False
    assert "Steam" in y.NEXT["blocked"] and "Dailymotion" in y.NEXT["blocked"]


def test_a_dead_video_is_not_retried_unless_only_the_second_client_says_so(monkeypatch, tmp_path):
    assert len(play(monkeypatch, tmp_path, [(1, "", AGE)])[2]) == 1
    res, _, calls, _ = play(monkeypatch, tmp_path, [(1, "", BOT), (1, "", AGE), (0, "{}", "")])
    assert res["result"] == "ok" and len(calls) == 3
    assert len(play(monkeypatch, tmp_path, [(2, "", "no such option: --x")])[2]) == 2


def test_get_writes_the_file_whole_and_flags_a_small_copy(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(y, "LOG", str(tmp_path / "yt.jsonl"))
    out = tmp_path / "main.mp4"

    def call(args, timeout):
        with open(args[args.index("-o") + 1], "wb") as f:
            f.write(b"x")
        return 0, "", ""
    monkeypatch.setattr(y, "call", call)
    monkeypatch.setattr(y, "probe", lambda p: (360, True))
    assert y.main(["get", "u", "-o", str(out), "--job", "a"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["low"] is True and "--hd" in res["next"] and out.exists() and not (tmp_path / "main.part.mp4").exists()
    assert y.main(["get", "u", "-o", str(out), "--job", "a", "--hd"]) == 0
    assert "best this box gets" in json.loads(capsys.readouterr().out)["next"]
    monkeypatch.setattr(y, "call", lambda a, t: (1, "", AGE))
    assert y.main(["get", "u", "-o", str(tmp_path / "b.mp4")]) == 4


def test_the_job_is_read_from_the_workdir(monkeypatch, tmp_path):
    monkeypatch.setattr(y, "WORK", str(tmp_path))
    (tmp_path / "garmin" / "src").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "garmin" / "src"); assert y.job_here() == "garmin"
    monkeypatch.chdir(os.path.dirname(tmp_path)); assert y.job_here() == ""
