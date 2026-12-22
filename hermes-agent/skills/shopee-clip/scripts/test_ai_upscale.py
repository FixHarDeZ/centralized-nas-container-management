"""AI upscale of a raw 360p file (ai_upscale.py) and how clipjob starts it, waits for it and gives up on it.

No model runs here: `work` takes a stand-in net. Run: uv run --with pytest --with numpy pytest -q test_ai_upscale.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ai_upscale as ai  # noqa: E402
import turngate  # noqa: E402

spec = importlib.util.spec_from_file_location("clipjob_ai", os.path.join(HERE, "clipjob.py"))
cj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cj)
ENV = {"CLIPJOB_NO_TEXTSWEEP": "1", "CLIPJOB_NO_SCALE": "1", "CLIPJOB_NO_FACE": "1", "CLIPJOB_LOOK_OK": "1", "CLIPJOB_NO_TIMER": "1", "CLIPJOB_NO_TG": "1",
       "CLIPJOB_NO_PARTS": "1"}


def clip(path, s=1, size="360x640"):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=24:d={s}", "-f", "lavfi", "-i",
                    f"sine=d={s}", "-pix_fmt", "yuv420p", "-shortest", str(path)], check=True)
    return str(path)


@pytest.fixture
def box(tmp_path, monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("CLIPJOB_NO_AI", raising=False)
    monkeypatch.setattr(ai, "LOCK", str(tmp_path / "ai.lock"))
    monkeypatch.setattr(ai, "LOG", str(tmp_path / "ai.log"))
    monkeypatch.setattr(ai.time, "sleep", lambda s: None)
    for name in ("DIR", "WORK", "FINALS_DIR", "FLOW_STATE", "CHAR_DIR"):
        monkeypatch.setattr(cj, name, str(tmp_path / name)); os.makedirs(tmp_path / name)
    monkeypatch.setattr(cj, "DOWNLOADS", [])
    monkeypatch.setattr(cj, "HERMES_DB", "/nonexistent/state.db")
    monkeypatch.setattr(cj, "GATEWAY_PID", "/nonexistent/pid")
    return tmp_path


def queued(box, s=1):
    """A plain 720p at `dst`, its raw file and an AI job nobody works on yet."""
    raw, dst = clip(box / "raw.mp4", s), str(box / "out.mp4")
    shutil.copy2(raw, dst)
    cj.upscale_360(dst)
    n, rate = ai.frames_of(raw)
    ai.write(dst, state="queued", raw=raw, frames=n, rate=rate, done=0, asked=time.time())
    return dst


def net(x):
    return x.repeat(4, 0).repeat(4, 1)


def sha(p):
    with open(p, "rb") as f:
        return f.read()


def test_done_replaces_the_plain_clip_whole(box):
    pytest.importorskip("numpy")
    dst = queued(box); before = sha(dst)
    ai.work(dst, net)
    st, info = ai.state(dst), cj.ffprobe(dst)
    assert st["state"] == "done" and st["done"] == 24 and st["ended"] >= st["asked"] and sha(dst) != before
    assert (info["w"], info["h"], info["has_audio"]) == (720, 1280, True) and ai.frames_of(dst)[0] == 24
    assert not os.path.exists(ai.part(dst))


def test_every_other_way_out_leaves_the_plain_clip(box, monkeypatch):
    pytest.importorskip("numpy")

    def broken(x):
        raise MemoryError("no room")
    dst = queued(box); before = sha(dst)
    ai.work(dst, broken)
    assert ai.state(dst)["state"] == "failed" and "no room" in ai.state(dst)["why"] and sha(dst) == before

    ai.write(dst, state="queued"); seen = []

    def skipped_midway(x):
        seen.append(1)
        if len(seen) == 3:
            ai.skip(dst, "Fix is in a hurry")
        return net(x)
    ai.work(dst, skipped_midway)
    assert len(seen) == 3 and ai.state(dst)["state"] == "skipped" and sha(dst) == before

    ai.work(dst, broken)                                          # given up on before its turn came: never touched
    assert ai.state(dst)["state"] == "skipped"

    ai.write(dst, state="queued"); monkeypatch.setattr(ai, "MAX_S", -1)
    ai.work(dst, net)
    assert "over" in ai.state(dst)["why"] and sha(dst) == before and not os.path.exists(ai.part(dst))


def test_a_silent_worker_is_dead(box):
    dst = queued(box)
    assert ai.state(dst)["state"] == "queued" and ai.state(dst)["left_min"] >= 1
    st = ai.read(dst); st["beat"] -= ai.STALE_S + 1
    with open(ai.sidecar(dst), "w") as f:
        json.dump(st, f)
    st["pgid"] = os.getpgid(0)                                    # slow, not dead: a busy NAS, one frame takes minutes
    with open(ai.sidecar(dst), "w") as f:
        json.dump(st, f)
    assert ai.state(dst)["state"] == "queued"
    st["beat"] -= ai.STUCK_S
    with open(ai.sidecar(dst), "w") as f:
        json.dump(st, f)
    assert ai.state(dst)["state"] == "failed" and ai.wait(dst)["state"] == "failed"
    ai.write(dst, state="queued", pgid=None, ended=None)
    st = ai.read(dst); st["beat"] -= ai.STALE_S + 1
    with open(ai.sidecar(dst), "w") as f:
        json.dump(st, f)
    assert ai.state(dst)["state"] == "failed"


# ---------------------------------------------------------------- clipjob
@pytest.fixture
def job(box, monkeypatch):
    """A 📝 one-shot job; spawn only writes the state a worker would start from."""
    said = []

    def spawn(raw, dst):
        n, rate = ai.frames_of(raw)
        return ai.write(dst, state="queued", raw=raw, frames=n, rate=rate, done=0, asked=time.time()) and ai.state(dst)
    monkeypatch.setattr(ai, "spawn", spawn)
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: said.append(text) or True)
    monkeypatch.setattr(cj, "repeats_gate", lambda raw, script: ({"ok": True, "note": ""}, raw, ""))
    monkeypatch.setattr(cj, "prod_check", lambda *a: {"verdict": "no-match"})
    j = cj.new_job("a-1", "presenter", "Thing", "", 1, ["/tmp/ref.jpg"], seconds="4", model="omni360", character="น้องมุก")
    cj.set_production(j, "prompt")
    j["workdir"] = str(box / "w"); os.makedirs(j["workdir"])
    (box / "w" / "shot1.txt").write_text("x", encoding="utf-8")
    cj.save(j)
    return said


def run(capsys, *a):
    rc = cj.main(list(a)); o = capsys.readouterr()
    return rc, o.out, o.err


def take(capsys, f, *extra):
    rc, o, e = run(capsys, "ingest", "a-1", f, "--shot", "1", *extra)
    assert rc == 0, e
    d = json.loads(o)
    assert run(capsys, "ready", "a-1", "1", "--raw", d["file"])[0] == 0
    return d


def test_ingest_starts_it_and_the_assembly_waits(box, job, capsys):
    d = take(capsys, clip(box / "in.mp4", 4))
    f = d["file"]
    assert "ai-wait a-1" in d["ai_upscale"] and cj.ffprobe(f)["w"] == 720              # usable at once
    assert cj.is_360(ai.read(f)["raw"]) and "เอาเร็ว" in job[0] and "นาที" in job[0]
    rc, _, e = run(capsys, "assemble-check", "a-1")
    assert rc == 1 and "ai-wait a-1" in e and "ai-skip a-1" in e
    ai.write(f, state="done", took_min=24.0)
    assert json.loads(run(capsys, "ai-wait", "a-1")[1])["next"].startswith("clipjob.py assemble-check")
    assert run(capsys, "assemble-check", "a-1")[:2] == (0, f + "\n")
    assert any("AI upscale done in 24.0 min" in x["msg"] for x in cj.load("a-1")["events"])


def test_a_failed_one_goes_on_with_the_plain_clip(box, job, capsys):
    f = take(capsys, clip(box / "in.mp4", 4))["file"]
    ai.write(f, state="failed", why="killed")
    rc, o, e = run(capsys, "assemble-check", "a-1")
    assert rc == 0 and o == f + "\n" and "plain 720p" in e and "killed" in e


def test_a_hurry_skips_it(box, job, capsys):
    f = take(capsys, clip(box / "in.mp4", 4))["file"]
    assert json.loads(run(capsys, "ai-skip", "a-1")[1])["stopped_shots"] == [1]
    assert ai.state(f)["state"] == "skipped" and run(capsys, "assemble-check", "a-1")[0] == 0
    d = take(capsys, clip(box / "in2.mp4", 4))                     # the hurry holds for the job's next file too
    assert "ai_upscale" not in d and cj.ffprobe(d["file"])["w"] == 720


@pytest.mark.parametrize("cap,started", [("เอาเร็ว", False), ("ขอด่วนนะ", False), ("ไม่รีบ", True), ("ไม่ต้องรีบครับ", True), ("รอบ 2", True)])
def test_his_caption_decides(box, job, capsys, cap, started):
    assert ("ai_upscale" in take(capsys, clip(box / "in.mp4", 4), "--caption", cap)) is started


def test_a_720p_file_needs_none(box, job, capsys):
    assert "ai_upscale" not in take(capsys, clip(box / "in.mp4", 4, "720x1280")) and job == [x for x in job if "ขยาย" not in x]


def test_a_newer_file_and_a_cancel_stop_the_work(box, job, capsys, monkeypatch):
    a = take(capsys, clip(box / "in.mp4", 4))["file"]
    b = take(capsys, clip(box / "in2.mp4", 4))["file"]
    assert a != b and ai.state(a)["state"] == "skipped" and ai.state(b)["state"] == "queued"
    monkeypatch.setattr(cj, "cancel_gate", lambda j, db=None: None)     # Fix's ยกเลิก (a paid shot needs his words)
    assert run(capsys, "cancel", "a-1", "--reason", "x")[0] == 0 and ai.state(b)["state"] == "skipped"


def test_a_repeat_cut_is_made_again_from_the_ai_file(box, job, capsys, monkeypatch):
    def cut(raw, script):
        out = raw[:-4] + "_cut.mp4"
        shutil.copy2(raw, out)
        return {"ok": True, "note": "cut"}, out, ""
    monkeypatch.setattr(cj, "repeats_gate", cut)
    f = take(capsys, clip(box / "in.mp4", 4))["file"]
    approved = cj.load("a-1")["shots"][0]["file"]
    assert approved.endswith("_cut.mp4")
    with open(f, "ab") as h:
        h.write(b"sharper")
    ai.write(f, state="done", took_min=1)
    assert run(capsys, "assemble-check", "a-1")[0] == 0 and sha(approved).endswith(b"sharper")


def test_the_turn_may_end_only_with_a_waiter(box, job, capsys):
    take(capsys, clip(box / "in.mp4", 4))
    j = cj.load("a-1")
    j["_ai"] = {"left": 20, "waiter": False}
    assert "ai-wait a-1" in turngate.iu_step(j)[1]
    j["_ai"]["waiter"] = True
    assert turngate.iu_step(j) is None
    j["_ai"] = None
    assert "deliver a-1" in turngate.iu_step(j)[1]
    assert cj.ai_waiter(j) is False
    open(cj.ai_marker(j), "w").close()
    assert cj.ai_waiter(j) is True


def test_the_ai_minutes_are_not_post_work(box, job, capsys):
    f = take(capsys, clip(box / "in.mp4", 4))["file"]
    j, t = cj.load("a-1"), cj.now()
    ai.write(f, state="done", asked=t, ended=t + 25 * 60)
    assert cj.post_work(j, t + 30 * 60) in (4, 5)
    stages = dict(cj.timeline(j, t + 30 * 60)["stages"])
    assert stages["ขยายภาพ AI"] == 25 and stages["post"] == 5
