"""Unit tests for clipjob.py's state machine and gates (no ffmpeg, no Telegram).

Run: uv run --with pytest pytest -q hermes-agent/skills/shopee-clip/scripts/test_clipjob.py
"""
import importlib.util
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("clipjob", os.path.join(HERE, "clipjob.py"))
cj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cj)
cj.FINALS_DIR = tempfile.mkdtemp(prefix="clipjob-finals-")
cj.HERMES_DB = "/nonexistent/state.db"                          # no test reads the real Hermes sessions     # no test writes into the real kept-finals dir
os.environ["CLIPJOB_NO_TEXTSWEEP"] = "1"                       # uv + RapidOCR per ready; tested on its own
os.environ["CLIPJOB_NO_SCALE"] = "1"                            # uv + OpenCV + a vision call per ready; tested on its own
os.environ["CLIPJOB_NO_FACE"] = "1"                             # uv + OpenCV + two models per ready; tested in test_facematch.py
os.environ["CLIPJOB_LOOK_OK"] = "1"                             # fixture jobs have no looks file; test_look_gate_* unset it
os.environ["CLIPJOB_NO_TIMER"] = "1"                            # no test leaves a 5-minute close sleeper behind
os.environ["CLIPJOB_NO_AI"] = "1"     # no background AI upscale of a fixture clip; tested in test_ai_upscale.py
os.environ["CLIPJOB_NO_TG"] = "1"     # no unpatched send reaches the real bot: the container gate holds the token
cj.DOWNLOADS = []                                               # nor deletes from the real Downloads dirs
cj.DIR = tempfile.mkdtemp(prefix="clipjob-jobs-")               # main() sweeps DIR: never the real jobs dir
cj.WORK = tempfile.mkdtemp(prefix="clipjob-work-")
cj.FLOW_STATE = tempfile.mkdtemp(prefix="clipjob-flowstate-")    # no roster: the character gate is inert
cj.CHAR_DIR = tempfile.mkdtemp(prefix="clipjob-chars-")    # never the live portraits / male.txt (container run)
cj.TURN_LOG = os.path.join(cj.WORK, "turn-continue.json")
cj.CREDITS_FILE = os.path.join(tempfile.mkdtemp(prefix="clipjob-credits-"), "flow-credits.json")
cj.GATEWAY_PID = os.path.join(cj.WORK, "no-gateway.pid")            # never adopt the real gateway env
cj.has_face = lambda img: True                                  # no test runs OpenCV; face tests override it
cj.PLATE_TRIAL = False                                          # the plate tests switch it back on
cj.prod_check = lambda raw, refs, out: {"verdict": "no-match"}  # no test runs OpenCV; prodcheck tests override it
REAL_VOICE = cj.voice_problems
cj.voice_problems = lambda j, report=None: []                                # a fixture 🎬 job builds no voice; test_kit.py puts the real one back
os.environ["CLIPJOB_NO_SHAPE"] = "1"                            # uv + OpenCV + model calls; tested in test_shaperead.py
os.environ["CLIPJOB_NO_PARTS"] = "1"                            # uv + OpenCV + vision per idcheck; tested on its own
POSTER = b"\xff\xd8\xff\xfe\x00\x40poster-cover v2 spec=/elsewhere|hero=file:ref1.jpg\xff\xdbCOVER"   # what make_poster_cover writes
# a 🧑/✋ prompt passes handsrule only with its hand ledger (yuedpao-cardigan-2026); test_handsrule covers the rules
LEDGER = ("HANDS AND LIMBS: exactly TWO arms and TWO hands in every frame, nothing floats in mid-air.\n"
          "Beat 1 hands: left = holds the product; right = free, points at it; products = product in left\n")
RECIPE_LINES = "🎨 สูตร: ก่อน/หลัง ในช็อตเดียว (rc-1)\n✂️ ตัดต่อ: ซูมกระแทกตอนเห็นผลลัพธ์ @5\n"     # recipe.py, Fix 12-21
BOARD_OK = ("😣 ปัญหาลูกค้า: อากาศเย็นแล้วไม่มีเสื้อคลุมบางๆ ใส่\n" + RECIPE_LINES +
            "1. [P 8 วิ] ถือโชว์ — พากย์: \"" + "ก" * 84 + "\" — มือ: ซ้าย ถือสินค้า / ขวา ชี้สินค้า · สินค้า มือซ้ายจนจบ"
            " — กล้อง: มุมสูง → ดันเข้า\n")


STICKER = {"image_stickers": [{"image": "cover_crop.jpg", "cut": "rect", "x": 540, "y": 1075, "h": 240, "start": 1.9, "end": 19.7}]}    # kirby-switch2
STICKER_GFX = os.path.join(tempfile.mkdtemp(prefix="clipjob-gfx-"), "gfx.json")               # every 🎬 clip carries its cover (kit.py)
with open(STICKER_GFX, "w", encoding="utf-8") as _f:
    json.dump(STICKER, _f)


def job(shots=3, mode="presenter", prod=None):
    j = cj.new_job("t-1", mode, "Thing", "https://s.shopee.co.th/x", shots, ["/tmp/ref.jpg"], character="น้องมุก",
                   model="omni")   # the tests before 2026-12-09 were written for Omni; Lite has its own below
    if prod:
        cj.set_production(j, prod)
    return j


def render(j, k, t):
    """Drive shot k from pending to in_review in auto mode."""
    cj.reserve(j, k, None, t)
    cj.submitted(j, k, f"edit-{k}", 12)
    cj.mark_ready(j, k, f"/tmp/s{k}.mp4", {"probe": {"ok": True}})


# ---------------------------------------------------------------- creation
def test_flow_mode_needs_shots_and_ref():
    with pytest.raises(cj.Refused):
        cj.new_job("a", "presenter", "x", shots=0, refs=["r"])
    with pytest.raises(cj.Refused):
        cj.new_job("a", "product", "x", shots=3, refs=[])
    assert cj.new_job("a", "gameplay", "x")["shots"] == []


def test_presenter_needs_character():
    with pytest.raises(cj.Refused, match="character"):
        cj.new_job("a", "presenter", "x", shots=1, refs=["r"])
    assert cj.new_job("a", "product", "x", shots=1, refs=["r"])["character"] is None


def test_flags_need_fix_decision():
    j = approved_job()
    rep = {"flags": ["scene1: Flow said 'xx' @3.1-3.6s not in script",
                     "no CTA pill in final scene -> auto-added 'Link below!' 6.0-8.2"], "v_dur": 8, "a_dur": 8}
    gfx = {"headlines": [{"text": "x"}]}
    probs = cj.deliver_problems(j, rep, gfx, TAGS, [])
    assert len(probs) == 1 and "not decided" in probs[0] and "auto-added" not in probs[0]
    acks = cj.parse_acks(["not in script=Fix: ส่งแบบนี้ได้"])
    assert cj.deliver_problems(j, rep, gfx, TAGS, acks) == []
    with pytest.raises(cj.Refused):
        cj.parse_acks(["no reason given"])


def test_bad_slug_and_mode():
    with pytest.raises(cj.Refused):
        cj.new_job("Bad Slug", "presenter", "x", shots=1, refs=["r"])
    with pytest.raises(cj.Refused):
        cj.new_job("a", "talking-head", "x", shots=1, refs=["r"])


# ---------------------------------------------------------------- auto mode
def test_reserve_needs_auto_production():
    j = job(prod="prompt")
    with pytest.raises(cj.Refused, match="auto production only"):
        cj.reserve(j, 1, None, 1000)


def test_switch_to_auto_unpacked_shots_can_reserve():
    """Fix orders auto after the prompt pack went out (wellux-swatter-666 2026-11-22):
    set_production('auto') must return packed shots to pending, or reserve() refuses them."""
    j = job(prod="auto")
    cj.shot(j, 1)["state"] = "packed"          # the state a pack leaves behind
    with pytest.raises(cj.Refused, match="packed"):
        cj.reserve(j, 1, None, 1000)
    cj.set_production(j, "auto")               # re-running it un-packs (production was already auto)
    assert cj.shot(j, 1)["state"] == "pending"
    cj.reserve(j, 1, None, 1000)
    assert cj.shot(j, 1)["state"] == "submitting"


def test_plate_trial_gates_shot_1_of_an_auto_presenter(tmp_path, monkeypatch, capsys):
    """cal-d-protein-1mo 2026-11-25 was the trial order (🤖 🧑): the pointer was read, scene-plate.md never
    opened, nothing logged. reserve shot 1 now waits for a plate verdict."""
    monkeypatch.setattr(cj, "PLATE_TRIAL", True)
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(prod="auto")
    j["workdir"] = str(tmp_path / "w"); os.makedirs(j["workdir"])
    with pytest.raises(cj.Refused, match="scene-plate"):
        cj.reserve(j, 1, None, 1000)
    cj.save(j)
    assert cj.main(["plate", "t-1", "used"]) == 1                      # no plate.jpg yet
    open(os.path.join(j["workdir"], "plate.jpg"), "wb").write(b"x")
    assert cj.main(["plate", "t-1", "used"]) == 0
    j = cj.load("t-1")
    assert j["plate"]["state"] == "used"
    cj.reserve(j, 1, None, 1000)
    assert cj.shot(j, 1)["state"] == "submitting"


def test_plate_skip_needs_a_reason_and_other_modes_are_not_gated(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "PLATE_TRIAL", True)
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(prod="auto"); cj.save(j)
    assert cj.main(["plate", "t-1", "skipped"]) == 1
    assert cj.main(["plate", "t-1", "skipped", "--why", "Image tab read 4 credits"]) == 0
    cj.reserve(cj.load("t-1"), 1, None, 1000)
    p = cj.new_job("p-1", "product", "Thing", "", 1, ["/tmp/ref.jpg"])   # 📦 skips the trial
    cj.set_production(p, "auto")
    cj.reserve(p, 1, None, 1000)


def test_plate_trial_ends_after_one_delivered_plate(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "PLATE_TRIAL", True)
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    done = job(prod="auto"); done["job"] = "done-1"; done["status"] = "delivered"
    done["plate"] = {"state": "used"}; cj.save(done)
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000)                                       # Fix's verdict decides from here


def test_pacing_and_chaining():
    j = job(prod="auto")
    t = cj.reserve(j, 1, None, 1000)
    cj.submitted(j, 1, "e1")
    with pytest.raises(cj.Refused, match="has not rendered"):
        cj.reserve(j, 2, t, 2000)
    cj.mark_ready(j, 1, "/tmp/s1.mp4", {"probe": {"ok": True}, "frame": {"ok": False, "note": "drift"}})
    with pytest.raises(cj.Refused, match="failed gate"):       # baan-toyshelf 2026-11-11: shot 2 fired anyway
        cj.reserve(j, 2, t, t + 300)
    cj.shot(j, 1)["gates"] = {"probe": {"ok": True}}
    with pytest.raises(cj.Pacing) as p:
        cj.reserve(j, 2, t, t + 100)
    assert p.value.wait_s == 201
    cj.reserve(j, 2, t, t + 300)
    assert cj.shot(j, 2)["state"] == "submitting"


def test_rendered_shot_needs_regen_before_resubmit():
    j = job(prod="auto")
    render(j, 1, 1000)
    with pytest.raises(cj.Refused, match="needs Fix"):
        cj.reserve(j, 1, None, 5000)
    cj.decide(j, 1, "regen")
    cj.reserve(j, 1, None, 5000)
    assert len(cj.shot(j, 1)["attempts"]) == 2


def test_unusual_activity_triggers_fallback_immediately():
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000)
    assert cj.submit_failed(j, 1, "Failed: We noticed some unusual activity") is True
    assert cj.shot(j, 1)["state"] == "pending"


def test_second_failure_triggers_fallback():
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000)
    assert cj.submit_failed(j, 1, "no credits?") is False
    cj.reserve(j, 1, None, 2000)
    assert cj.submit_failed(j, 1, "button vanished") is True


def test_no_tile_yet_is_not_a_failure(monkeypatch):
    """crv-toolset 12-18: 'no tile after 5 min' lost a paid render; tiles took up to 8.9 min that week."""
    clock = [1_000_000.0]
    monkeypatch.setattr(cj, "now", lambda: clock[0])
    why = "Flow deducted 8 credits (673->665) after submit but no tile appeared in project after 5 min"
    for spent in (True, False):                              # dropping the flag is the same mistake by another door
        j = job(prod="auto"); cj.reserve(j, 1, None, clock[0]); cj.submitted(j, 1)
        clock[0] += 5.5 * 60
        for text in (why, "submit failed, nothing there", "no Failed card, no in-flight tile"):
            with pytest.raises(cj.Refused, match="5.5 min ago"):
                cj.submit_failed(j, 1, text, credits_spent=spent)
        assert cj.shot(j, 1)["state"] == "submitted" and "failed" not in cj.shot(j, 1)["attempts"][-1]
        clock[0] += 6.6 * 60
        with pytest.raises(cj.Refused, match="marked Failed"):          # yy-balance-bike 12-29: the card was there, nobody opened it
            cj.submit_failed(j, 1, why, credits_spent=spent)
        cj.submit_failed(j, 1, why + ", no failed card in the project", credits_spent=spent)
        assert cj.shot(j, 1)["state"] == ("failed" if spent else "pending")
    for card in ("Failed card: This prompt might violate our policies (refunded)", "policy refusal card: refunded",
                 "Failed: We noticed some unusual activity", "Audio generation failed", "สร้างไม่สำเร็จ"):
        j = job(prod="auto"); cj.reserve(j, 1, None, clock[0]); cj.submitted(j, 1)
        cj.submit_failed(j, 1, card)                         # Flow said so itself: at once
    j = job(prod="auto"); cj.reserve(j, 1, None, clock[0]); cj.submitted(j, 1)
    monkeypatch.setenv("FAILED_OK", "1"); cj.submit_failed(j, 1, why)


def test_trouble_second_hit_on_same_step():
    j = job(prod="auto")
    assert cj.trouble(j, "picker", "overlay empty") is False
    assert cj.trouble(j, "cdp", "screenshot timeout") is False
    assert cj.trouble(j, "picker", "overlay empty again") is True


def test_fallback_never_repacks_paid_shots():
    j = job(shots=4, prod="auto")
    render(j, 1, 1000)                      # paid, in review
    cj.reserve(j, 2, None, 2000)
    cj.submitted(j, 2, "e2", 12)            # paid, still rendering
    j["shots"][2]["state"] = "submitting"   # reserved, never confirmed sent -> back to pending
    j["shots"][2]["attempts"].append({"via": "auto", "reserved_at": "x"})
    todo = cj.fallback(j, "unusual activity")
    assert todo == [3, 4]
    assert j["production"] == "prompt"
    assert j["fallback"]["credits_spent_shots"] == [1, 2]
    assert j["fallback"]["in_flight"] == [2]
    assert cj.pack_targets(j) == [3, 4]
    with pytest.raises(cj.Refused, match=r"cannot take a file|already has a file"):
        cj.ingest(j, 1, "/tmp/x.mp4")


def test_cannot_go_back_to_auto_after_fallback():
    j = job(prod="auto")
    cj.fallback(j, "x")
    with pytest.raises(cj.Refused):
        cj.set_production(j, "auto")


# ---------------------------------------------------------------- prompt pack
def test_pack_needs_prompt_production():
    with pytest.raises(cj.Refused, match="production=prompt"):
        cj.pack_targets(job(prod="auto"))


def test_tag_round_trip_and_ingest_flow():
    j = job(shots=2, prod="prompt")
    text = f"{cj.shot_tag('t-1', 2)} ช็อต 2/2 · 9:16\nreply ข้อความนี้"
    assert cj.parse_tag(text) == ("t-1", 2)
    assert cj.parse_tag("random caption") is None
    j["shots"][1]["state"] = "packed"
    dst = cj.ingest(j, 2, "/tmp/s2.mp4")
    assert dst.startswith(j["workdir"] + "/") and dst.endswith("shot2_a1.mp4")
    assert cj.shot(j, 2)["state"] == "submitted"
    cj.mark_ready(j, 2, "/tmp/s2.mp4", {"probe": {"ok": True}})
    with pytest.raises(cj.Refused, match="already has a file"):
        cj.ingest(j, 2, "/tmp/s2b.mp4")
    cj.decide(j, 2, "regen")
    cj.ingest(j, 2, "/tmp/s2b.mp4")
    assert [a["via"] for a in cj.shot(j, 2)["attempts"]] == ["prompt", "prompt"]


def test_default_workdir_is_durable():
    j = cj.new_job("w-1", "product", "x", shots=1, refs=["r"])
    assert j["workdir"].startswith(cj.WORK) and "scratch" not in j["workdir"]


def test_long_prompt_splits_and_every_part_is_tagged():
    short = cj.prompt_messages("t-1", 1, 2, "สั้น <b>", 10)
    assert len(short) == 1 and "&lt;b&gt;" in short[0] and "reply" in short[0]
    long = cj.prompt_messages("t-1", 2, 2, "ก" * 8000, 10, "\nเฟรมเริ่ม: x")
    assert len(long) == 3
    assert all(cj.parse_tag(m) == ("t-1", 2) and len(m) <= 4096 for m in long)
    assert "ส่วน 1/3" in long[0] and "reply" in long[0] and "reply" not in long[1]


def test_probe_verdict_flags_telegram_reencode():
    ok = cj.probe_verdict({"w": 720, "h": 1280, "dur": 8.0, "kbps": 4000, "vcodec": "h264", "has_audio": True})
    assert ok["ok"]
    small = cj.probe_verdict({"w": 480, "h": 854, "dur": 8.0, "kbps": 900, "vcodec": "h264", "has_audio": True})
    assert not small["ok"] and "ส่งแบบไฟล์" in small["note"]
    landscape = cj.probe_verdict({"w": 1280, "h": 720, "dur": 8.0, "kbps": 4000, "vcodec": "h264", "has_audio": True})
    assert not landscape["ok"]
    assert not cj.probe_verdict(None)["ok"]


def test_low_bitrate_stops_only_a_file_that_came_through_telegram(monkeypatch):
    """samsung-g31h 12-17: IU's own Lite download at 1169 kbps was flagged as Telegram compression; Fix waited 21 min."""
    info = {"w": 720, "h": 1280, "dur": 8.0, "kbps": 1169, "vcodec": "h264", "has_audio": True}
    fixs = cj.probe_verdict(info)
    assert not fixs["ok"] and "bitrate 1169" in fixs["note"]
    own = cj.probe_verdict(info, telegram=False)
    assert own["ok"] and own["note"] == "" and "Flow" in own["info"]
    small = cj.probe_verdict({**info, "w": 480, "h": 854}, telegram=False)
    assert not small["ok"]                                       # a small frame is still wrong, whoever downloaded it
    seen = []
    monkeypatch.setattr(cj, "ffprobe", lambda raw: info)
    monkeypatch.setattr(cj, "probe_verdict", lambda i, telegram=True: seen.append(telegram) or {"ok": True})
    monkeypatch.setattr(cj, "text_gate", lambda raw, floor=False: None)
    j = lite_job(1); j["mode"] = "product"
    j["shots"][0]["attempts"] = [{"via": "auto"}]
    cj.auto_gates(j, 1, "/x.mp4")
    j["shots"][0]["attempts"] = [{"via": "prompt"}]
    cj.auto_gates(j, 1, "/x.mp4")
    assert seen == [False, True]


# ---------------------------------------------------------------- review + assembly
def test_decision_text():
    assert cj.parse_decision_text("✅ ผ่าน ช็อต 2 · t-1") == ("t-1", 2, "approve")
    assert cj.parse_decision_text("🔁 gen ใหม่ ช็อต 3 · t-1") == ("t-1", 3, "regen")
    assert cj.parse_decision_text("ok") is None


def test_assemble_only_when_all_approved():
    j = job(shots=2, prod="auto")
    render(j, 1, 1000)
    cj.decide(j, 1, "approve")
    with pytest.raises(cj.Refused, match="2:pending"):
        cj.assemble_files(j)
    render(j, 2, 2000)
    cj.decide(j, 2, "approve")
    assert cj.assemble_files(j) == ["/tmp/s1.mp4", "/tmp/s2.mp4"]


def test_cta_patterns_catch_asr_spelling():
    assert "ใต้คลิป" in cj.cta_hits("ลิ้งอยู่ต้ายคลิป")
    assert cj.cta_hits("สีสวยมาก ใช้ง่าย") == []
    assert cj.cta_hits("ทีพีลิ้งค์ Deco BE85 เน็ตแรง") == [] and cj.cta_hits("ทีพีลิงก์ ลิงก์อยู่ใต้คลิป") == ["ลิงก์", "ใต้คลิป"]


def test_frame_arg():
    assert cj.parse_frame("pass")["ok"]
    assert not cj.parse_frame("flag:text on screen")["ok"]
    with pytest.raises(cj.Refused):
        cj.parse_frame("looks fine")


# ---------------------------------------------------------------- delivery gate
def approved_job(mode="presenter"):
    j = job(shots=1, mode=mode, prod="auto")
    render(j, 1, 1000)
    cj.decide(j, 1, "approve")
    return j


def test_deliver_gate_clean():
    j = approved_job()
    assert cj.deliver_problems(j, {"flags": [], "v_dur": 8.0, "a_dur": 8.0},
                               {"headlines": [{"text": "x"}]}, TAGS) == []


def test_deliver_gate_blocks():
    j = job(shots=2, prod="auto")
    probs = cj.deliver_problems(j, {"flags": ["scene1: phrase SKIPPED"], "v_dur": 8, "a_dur": 9},
                                {}, "#ลด50% " + "#x" * 80)
    text = " ".join(probs)
    for needle in ("not approved", "graphics plan is empty", "FLAG", "audio", "150", "price"):
        assert needle in text, needle


TAGS = "#Zentor #มีดคัตเตอร์ #คัตเตอร์อเนกประสงค์ #เครื่องมือช่าง"


def test_hashtags_gate():
    assert cj.hashtag_problems(TAGS) == []
    assert cj.hashtag_problems(TAGS + " #好物")
    assert cj.hashtag_problems(TAGS + " #ราคาดี")
    assert "PRODUCT tags" in cj.hashtag_problems("#ของดี #ShopeeTH")[0]


def test_gameplay_skips_shot_gates_but_not_hashtags():
    j = cj.new_job("g-1", "gameplay", "Game", "https://s.shopee.co.th/x")
    assert cj.deliver_problems(j, {"flags": []}, STICKER, TAGS) == []
    assert cj.deliver_problems(j, {"flags": []}, STICKER, TAGS + " #好")


# ---------------------------------------------------------------- CLI smoke (state on disk)
def test_cli_new_status_cancel(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    ref = tmp_path / "ref.jpg"; ref.write_bytes(b"x")
    wd = tmp_path / "wd"
    assert cj.main(["new", "c-1", "--mode", "product", "--product", "P", "--shots", "2", "--ref", str(ref)]) == 1
    assert "no storyboard on record" in capsys.readouterr().err      # a Flow job needs intake + board first
    assert cj.main(["intake", "c-1", "--product", "P", "--workdir", str(wd)]) == 0
    assert cj.main(["board", "c-1", "--mode", "product", "--hook-id", "home-2"]) == 0                             # no state.db in tests: reply unverified
    assert cj.main(["new", "c-1", "--mode", "product", "--product", "P", "--link", "https://s.shopee.co.th/a",
                    "--shots", "2", "--ref", str(ref), "--workdir", str(wd)]) == 0
    assert cj.main(["new", "c-1", "--mode", "product", "--product", "P", "--shots", "2", "--ref", str(ref)]) == 1
    assert cj.main(["production", "c-1", "prompt"]) == 0
    assert cj.main(["pack", "c-1", "--no-send"]) == 1          # prompt files missing
    (wd / "shot1.txt").write_text("prompt one"); (wd / "shot2.txt").write_text("prompt two")
    assert cj.main(["pack", "c-1", "--no-send"]) == 0
    assert cj.main(["ingest", "c-1", str(ref), "--reply-text", "no tag here"]) == 1
    assert cj.main(["ingest", "c-1", str(ref), "--reply-text", "[ช็อต 2 · c-1] ช็อต 2/2"]) == 0
    saved = json.load(open(tmp_path / "jobs" / "c-1.json"))
    assert [s["state"] for s in saved["shots"]] == ["packed", "submitted"]
    kept = saved["shots"][1]["attempts"][-1]["file_in"]
    assert kept == str(wd / "shot2_a1.jpg") and (wd / "shot2_a1.jpg").exists()
    t = cj._epoch(saved["created"])
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "n.db", [(t + 5, "user", "ทำต่อเลย", None)]))
    assert cj.main(["cancel", "c-1", "--reason", "test"]) == 1           # a paid shot: only on Fix's words (review 12-22)
    wd2 = tmp_path / "wd2"; wd2.mkdir()                                 # the refusal's way: his 🎬 order is its own job
    assert cj.main(["intake", "c-2", "--product", "P", "--mode", "gameplay", "--workdir", str(wd2)]) == 0
    assert cj.load("c-2")["status"] == "open" and cj.load("c-1")["status"] == "open"
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "s.db", [(t + 5, "user", "ยกเลิกอันนี้ไปก่อน", None)]))
    assert cj.main(["cancel", "c-1", "--reason", "test"]) == 0
    assert cj.main(["reserve", "c-1", "1"]) == 1


# ---------------------------------------------------------------- 2026-11-11 hardening
def test_failed_gate_shot_unblocks_next_once_fix_approves():
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000); cj.submitted(j, 1)
    cj.mark_ready(j, 1, "/tmp/s1.mp4", {"frame": {"ok": False, "note": "x"}})
    cj.decide(j, 1, "approve")
    cj.reserve(j, 2, None, 5000)


def test_placeholder_edit_id_is_not_an_id():
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000)
    cj.submitted(j, 1, "pending-shot1", 15)
    assert cj.shot(j, 1)["attempts"][-1]["edit_id"] is None
    with pytest.raises(cj.Refused, match="placeholder"):
        cj.set_edit_id(j, 1, "pending-x")
    cj.set_edit_id(j, 1, "abc123")
    assert cj.shot(j, 1)["attempts"][-1]["edit_id"] == "abc123"


def test_regen_drops_the_next_shots_unsent_reservation():
    j = job(prod="auto")
    render(j, 1, 1000)
    cj.reserve(j, 2, None, 5000)
    assert cj.decide(j, 1, "regen") == {"shot": 2, "state": "pending", "ask": False}
    assert cj.shot(j, 2)["state"] == "pending"


def test_regen_flags_a_rendered_next_shot_and_fix_decides():
    j = job(shots=2, prod="auto")
    render(j, 1, 1000); render(j, 2, 5000)
    cj.decide(j, 2, "approve")
    st = cj.decide(j, 1, "regen")
    assert st == {"shot": 2, "state": "approved", "ask": True}
    cj.reserve(j, 1, None, 9000); cj.submitted(j, 1)
    cj.mark_ready(j, 1, "/tmp/s1b.mp4", {"probe": {"ok": True}}); cj.decide(j, 1, "approve")
    with pytest.raises(cj.Refused, match="keep/regen"):
        cj.assemble_files(j)
    assert any("keep/regen" in p for p in cj.deliver_problems(j, {}, {"headlines": [1]}, TAGS))
    cj.decide(j, 2, "approve")                 # keep it
    assert cj.assemble_files(j) == ["/tmp/s1b.mp4", "/tmp/s2.mp4"]
    # the other choice: regenerate the stale shot although it was approved
    j2 = job(shots=2, prod="auto")
    render(j2, 1, 1000); render(j2, 2, 5000); cj.decide(j2, 2, "approve"); cj.decide(j2, 1, "regen")
    cj.decide(j2, 2, "regen")
    assert cj.shot(j2, 2)["state"] == "regen_approved" and "chain_stale" not in cj.shot(j2, 2)


def test_stale_shot_still_rendering_is_flagged_at_review():
    j = job(shots=2, prod="auto")
    render(j, 1, 1000)
    cj.reserve(j, 2, None, 5000); cj.submitted(j, 2)
    assert cj.decide(j, 1, "regen") == {"shot": 2, "state": "submitted", "ask": False}
    cj.mark_ready(j, 2, "/tmp/s2.mp4", {"probe": {"ok": True}})
    assert cj.shot(j, 2)["chain_stale"] == "review"


def test_approved_shot_without_stale_chain_cannot_be_regenerated():
    j = job(shots=1, prod="auto")
    render(j, 1, 1000); cj.decide(j, 1, "approve")
    with pytest.raises(cj.Refused):
        cj.decide(j, 1, "regen")


def test_failed_paid_shot_can_be_regenerated_by_fix():
    j = job(prod="auto")
    cj.reserve(j, 1, None, 1000); cj.submitted(j, 1)
    cj.submit_failed(j, 1, "Failed card", credits_spent=True)
    assert cj.shot(j, 1)["state"] == "failed"
    assert cj.review_keyboard("t-1", 1, approve=False)["keyboard"] == [[{"text": "🔁 gen ใหม่ ช็อต 1 · t-1"}]]
    assert cj.parse_decision_text("🔁 gen ใหม่ ช็อต 1 · t-1") == ("t-1", 1, "regen")
    cj.decide(j, 1, "regen")
    cj.reserve(j, 1, None, 9000)


def test_cli_ready_keeps_state_when_send_fails_then_resend(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    calls = []
    monkeypatch.setattr(cj, "run", lambda cmd: (calls.append(cmd) or ((1, "", "boom") if len(calls) == 1 else (0, "", ""))))
    j = cj.load("t-1"); cj.shot(j, 1)["idcheck"] = {"sig": cj.file_sig(str(raw))}; cj.save(j)
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--identity", "match"]) == 1
    assert "--resend" in capsys.readouterr().err
    assert cj.load("t-1")["shots"][0]["state"] == "in_review"
    assert cj.main(["ready", "t-1", "1", "--resend"]) == 0
    assert cj.load("t-1")["shots"][0].get("review_sent")


def test_the_newest_review_and_the_ack_keep_every_open_shot_on_the_keyboard(monkeypatch):
    """scotchbrite-mop 2026-11-29: shot 2's buttons were replaced by shot 1's review keyboard, then removed by
    'รับทราบ ช็อต 1'; Fix: "ไม่เห็นมีปุ่มมาให้ผมกด". Telegram shows only the newest reply keyboard."""
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append(p) or {"message_id": 1})
    monkeypatch.setattr(cj, "run", lambda cmd: (0, "", ""))
    j = job(shots=3, prod="auto")
    for k in (1, 2):
        render(j, k, 1000 * k)
    cj.send_review(j, 1)
    kb = sent[-1]["reply_markup"]["keyboard"]
    assert [r[0]["text"] for r in kb] == ["✅ ผ่าน ช็อต 1 · t-1", "✅ ผ่าน ช็อต 2 · t-1"]
    assert "ช็อต 2 ที่ยังรอรีวิวด้วย" in sent[-1]["text"]
    cj.decide(j, 1, "approve")
    kb = cj.open_keyboard(j)["keyboard"]
    assert [r[0]["text"] for r in kb] == ["✅ ผ่าน ช็อต 2 · t-1"]
    cj.decide(j, 2, "approve")
    assert cj.open_keyboard(j) is None                      # nothing open: notify() removes the keyboard


def test_cli_gameplay_job_note_deliver_reopen(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    log = tmp_path / "clip-log.jsonl"; monkeypatch.setattr(cj, "CLIP_LOG", str(log))
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    assert cj.main(["note", "g-1", "vo done; next: build_v5"]) == 0
    assert "vo done" in json.dumps(cj.load("g-1")["events"], ensure_ascii=False)
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    monkeypatch.setattr(cj, "run", lambda cmd: (0, json.dumps({"ok": True}), ""))
    args = ["deliver", "g-1", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "c",
            "--hook-id", "gph-1", "--category", "game", "--post-hook", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    assert cj.main(args) == 0
    row = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert row["style"] == "gameplay" and row["credits"] == 0 and row["duration_s"] == 20.0 and row["edit_id"] is None
    kept = cj.load("g-1")["delivery"]["kept"]
    assert [os.path.basename(k) for k in kept] == ["g-1.mp4", "g-1_cover.jpg"] and all(os.path.exists(k) for k in kept)
    assert cj.main(args) == 1                                   # delivered: closed
    assert cj.main(["reopen", "g-1", "--reason", "ฟิก: ซับทับ sticker"]) == 0
    final.write_bytes(b"b")
    assert cj.main(args) == 0
    rows = log.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 2 and json.loads(rows[1])["notes"].startswith("REVISED: ฟิก")
    assert cj.main(["reopen", "g-1", "--reason", "product film"]) == 0
    final.write_bytes(b"c")
    assert cj.main(args + ["--style", "footage"]) == 0
    assert json.loads(log.read_text(encoding="utf-8").splitlines()[-1])["style"] == "footage"


def test_a_revision_keeps_the_first_delivery_timing(tmp_path, monkeypatch):
    """apothecary-sw2 2026-12-02: Fix's revision overwrote the job's timing with the revision's 'แก้งาน' minutes and
    the first delivery's stages were gone from the job record."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    monkeypatch.setattr(cj, "CLIP_LOG", str(tmp_path / "clip-log.jsonl"))
    sent = []
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append(text))
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    monkeypatch.setattr(cj, "run", lambda cmd: (0, json.dumps({"ok": True}), ""))
    args = ["deliver", "g-1", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "c",
            "--hook-id", "gph-1", "--category", "game", "--post-hook", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    assert cj.main(args) == 0
    first = cj.load("g-1")["timing"]
    assert cj.main(["reopen", "g-1", "--reason", "ฟิก: ซับทับหน้า"]) == 0
    assert cj.load("g-1")["timing_earlier"] == [first]
    final.write_bytes(b"b")
    assert cj.main(args) == 0
    j = cj.load("g-1")
    assert j["timing"]["stages"][0][0] == "แก้งาน" and j["timing_earlier"] == [first]
    assert "รอบแรก" in sent[-1]


def test_flow_mode_still_needs_a_report(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    j = job(shots=1, mode="product", prod="prompt"); cj.save(j)
    assert cj.main(["deliver", "t-1", "--final", "/nope.mp4", "--hashtags", TAGS, "--cover", "/c.jpg", "--caption", "c"]) == 1
    assert "--report" in capsys.readouterr().err


def test_hands_mode_is_a_flow_mode_with_no_presenter_gates(tmp_path, monkeypatch, capsys):
    """✋ = the 📦 pipeline with hands in frame: refs and graphics required, no character, VO added in post."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    with pytest.raises(cj.Refused, match="photo"):
        cj.new_job("h", "hands", "x", shots=1, refs=[])
    j = cj.new_job("t-1", "hands", "Thing", "https://s.shopee.co.th/x", 1, ["/tmp/ref.jpg"])
    assert j["character"] is None and len(j["shots"]) == 1
    j["production"] = "auto"; j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": False})

    def no_asr(*a):
        raise AssertionError("the repeats gate is for a presenter speaking in Flow")
    monkeypatch.setattr(cj, "repeats_gate", no_asr)
    # a 3-frame check passed a face that was on screen for <1 s (aimi-rack, 2026-11-13): ready needs the 0.5 s scan
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send"]) == 1
    assert "scan" in capsys.readouterr().err

    def fake_sheets(video, prefix):
        (tmp_path / "shot1_scan1.jpg").write_bytes(b"j")
        return [str(tmp_path / "shot1_scan1.jpg")]
    monkeypatch.setattr(cj, "scan_sheets", fake_sheets)
    assert cj.main(["scan", "t-1", "1", "--raw", str(raw)]) == 0
    assert "face" in capsys.readouterr().out
    raw.write_bytes(b"a regenerated file")                       # the scan was of the old render
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send"]) == 1
    assert cj.main(["scan", "t-1", "1", "--raw", str(raw)]) == 0
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (open(out, "wb").close() or out, [0.5, 9.9]))
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0
    capsys.readouterr()
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--identity", "match", "--no-send"]) == 0
    j = cj.load("t-1")
    assert set(j["shots"][0]["gates"]) == {"probe", "frame", "identity"}   # a silent shot is fine: no speech asked
    cj.decide(j, 1, "approve")
    probs = cj.deliver_problems(j, {"v_dur": 10, "a_dur": 10}, {}, TAGS, [])
    assert any("graphics" in p for p in probs)


def test_old_job_files_still_load(tmp_path, monkeypatch, capsys):
    """Jobs written before the hardening (placeholder edit ids, no chain_stale/review_sent keys)."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    j = job(shots=2, prod="auto")
    render(j, 1, 1000); j["shots"][0]["attempts"][-1]["edit_id"] = "pending-shot1"
    cj.save(j)
    assert cj.main(["status", "t-1"]) == 0 and cj.main(["decide", "t-1", "1", "approve"]) == 0
    assert cj.main(["edit-id", "t-1", "1", "real-id-9"]) == 0
    assert cj.load("t-1")["shots"][0]["attempts"][-1]["edit_id"] == "real-id-9"


# ---------------------------------------------------------------- timing
def _ev(j, hhmm, msg):
    j["events"].append({"ts": f"2026-11-12T{hhmm}:00+07:00", "msg": msg})


def test_timeline_splits_prep_generation_and_post():
    j = job(shots=1)
    j["started"], j["created"], j["events"] = "2026-11-12T08:55:00+07:00", "2026-11-12T10:31:00+07:00", []
    for hhmm, msg in [("10:31", "created"), ("11:15", "ready shot 1 pass=True"), ("11:23", "decide shot 1: approve"),
                      ("12:18", "delivered")]:
        _ev(j, hhmm, msg)
    tl = cj.timeline(j)
    assert tl == {"total_min": 203, "stages": [["เตรียม", 96], ["gen+รีวิว", 52], ["post", 55]], "wait_fix_min": 8}
    text = cj.timeline_text(tl)
    assert "รวม 3 ชม. 23 น." in text and "รอฟิกตอบ 8 น." in text


def test_timeline_gameplay_and_revision():
    j = job(shots=0, mode="gameplay")
    j["created"], j["events"] = "2026-11-12T10:00:00+07:00", []
    j.pop("started", None)                              # an old job file has no start stamp
    _ev(j, "10:00", "created"); _ev(j, "10:40", "delivered")
    assert cj.timeline(j)["stages"] == [["เตรียม", 0], ["ทำคลิป", 40]]
    _ev(j, "13:00", "reopened for a revision: sub typo"); _ev(j, "13:12", "delivered")
    assert cj.timeline(j) == {"total_min": 12, "stages": [["แก้งาน", 12]], "wait_fix_min": 0}


def test_workdir_started_uses_the_oldest_file(tmp_path):
    f = tmp_path / "intake_sheet.jpg"
    f.write_bytes(b"x")
    os.utime(f, (1000, 1000))
    assert cj.workdir_started(str(tmp_path), 5000) == 1000
    assert cj.workdir_started(str(tmp_path / "none"), 5000) == 5000


def test_workdir_started_ignores_files_older_than_the_lookback(tmp_path):
    """gta6-codebox-gp2 2026-11-25: the image of an order Fix cancelled at 20:14 sat in the workdir; the real order
    came at 23:06, intake at 23:10, and the job's clock started at 20:15 (+3 h in the total and in เตรียม)."""
    old, fresh = tmp_path / "img2.jpg", tmp_path / "img1.jpg"
    old.write_bytes(b"x"); fresh.write_bytes(b"x")
    os.utime(old, (1000, 1000)); os.utime(fresh, (20000, 20000))
    assert cj.workdir_started(str(tmp_path), 20600, lookback=cj.INTAKE_LOOKBACK_S) == 20000
    old2 = tmp_path / "copied_source.mp4"                 # copy2 keeps a days-old mtime
    old2.write_bytes(b"x"); os.utime(old2, (5, 5))
    assert cj.workdir_started(str(tmp_path), 20600, lookback=cj.INTAKE_LOOKBACK_S) == 20000
    assert cj.workdir_started(str(tmp_path), 20600) == 5    # no lookback: unchanged behaviour


def test_cli_intake_clock_skips_a_cancelled_orders_file(tmp_path, monkeypatch):
    wd = tmp_path / "w"; wd.mkdir()
    stale = wd / "img2.jpg"; stale.write_bytes(b"x")
    t0 = cj.now()
    os.utime(stale, (t0 - 3 * 3600, t0 - 3 * 3600))
    fresh = wd / "intake_sheet.jpg"; fresh.write_bytes(b"x")
    os.utime(fresh, (t0 - 240, t0 - 240))
    assert cj.main(["intake", "clk-1", "--product", "P", "--workdir", str(wd)]) == 0
    j = cj.load("clk-1")
    assert abs(cj._epoch(j["started"]) - (t0 - 240)) < 5


def test_billed_credits_skip_a_refunded_failed_card():
    j = {"shots": [{"attempts": [{"submitted_at": "t", "credits": 15}]},
                   {"attempts": [{"submitted_at": "t", "credits": 15, "failed": "policy (refunded)", "credits_spent": False},
                                 {"submitted_at": "t", "credits": 15, "failed": "bad card", "credits_spent": True},
                                 {"submitted_at": "t", "credits": 15},
                                 {"reserved_at": "t"}]}]}
    assert cj.billed_credits(j) == [15, 15, 15]


def test_timeline_counts_waits_on_fix_in_a_footage_job():
    j = job(shots=0, mode="gameplay")
    j["created"], j["events"] = "2026-11-12T02:00:00+07:00", []
    j.pop("started", None)
    for hhmm, msg in [("02:00", "created"), ("04:16", "wait: turn budget used up, footage picked"),
                      ("06:53", "note: resumed"), ("11:04", "delivered")]:
        _ev(j, hhmm, msg)
    tl = cj.timeline(j)
    assert tl["wait_fix_min"] == 157 and tl["stages"] == [["เตรียม", 0], ["ทำคลิป", 544]]
    assert "ทำคลิป 544 น. (รอฟิกตอบ 157 น.)" in cj.timeline_text(tl)


def _hermes_db(path, rows):
    import sqlite3
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, "
              "tool_call_id TEXT, tool_calls TEXT, tool_name TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (role, tool_call_id, tool_calls, timestamp) VALUES (?, ?, ?, ?)", rows)
    c.commit()
    c.close()


def test_clarify_spans_reads_hermes_asks(tmp_path):
    db = str(tmp_path / "state.db")
    ask = lambda cid, name="clarify": json.dumps([{"id": cid, "type": "function",
                                                   "function": {"name": name, "arguments": "{}"}}])
    _hermes_db(db, [("assistant", None, ask("c1"), 1000.0), ("tool", "c1", None, 1600.0),      # 10 min ask
                    ("assistant", None, ask("c2"), 2000.0), ("tool", "c2", None, 2600.0),      # outside the window
                    ("assistant", None, ask("t1", "terminal"), 1100.0), ("tool", "t1", None, 1900.0),
                    ("assistant", None, ask("c3"), 1700.0)])                                    # never answered
    assert cj.clarify_spans(900, 1800, db) == [(1000.0, 1600.0)]
    assert cj.clarify_spans(900, 1300, db) == [(1000.0, 1300.0)]                               # clipped at the end
    assert cj.clarify_spans(900, 1800, str(tmp_path / "missing.db")) == []


def test_timeline_counts_clarify_waits():
    j = job(shots=0, mode="gameplay")
    j["created"], j["events"] = "2026-11-12T02:00:00+07:00", []
    j.pop("started", None)
    for hhmm, msg in [("02:00", "created"), ("03:00", "delivered")]:
        _ev(j, hhmm, msg)
    t0 = cj._epoch(j["created"])
    tl = cj.timeline(j, asks=[(t0 + 600, t0 + 1200), (t0 + 900, t0 + 1500)])   # overlapping asks = one wait
    assert tl["wait_fix_min"] == 15


# ---------------------------------------------------------------- Omni 1.2 Flash: per-shot seconds and cost
def test_shot_seconds_default_and_per_shot():
    assert [s["seconds"] for s in job(2)["shots"]] == [10, 10]
    j = cj.new_job("t-2", "product", "Thing", "", 3, ["/tmp/r.jpg"], seconds="8,6,8", model="omni")
    assert [s["seconds"] for s in j["shots"]] == [8, 6, 8]
    assert [s["seconds"] for s in cj.new_job("t-3", "hands", "T", "", 2, ["/tmp/r.jpg"], seconds="8", model="omni")["shots"]] == [8, 8]


def test_shot_seconds_refuses_the_double_rate_band_and_bad_counts():
    for bad in ("12", "8,15", "2", "8,6", "x"):
        with pytest.raises(cj.Refused):
            cj.new_job("t-2", "product", "Thing", "", 3, ["/tmp/r.jpg"], seconds=bad, model="omni")


def test_cost_is_per_second_and_names_the_model():
    c = cj.cost([8, 6])
    assert c["model"] == "Omni 1.2 Flash" and c["credits"] == [24, 18] and c["total"] == 42 and c["regen_one"] == 24
    assert cj.cost([10], "360p")["total"] == 10
    with pytest.raises(cj.Refused):
        cj.cost([8], "1080p")
    assert cj.parse_seconds("8,6", 0) == [8, 6]
    with pytest.raises(cj.Refused):
        cj.parse_seconds("12", 0)


def test_old_job_without_seconds_reads_as_ten():
    assert cj.shot_seconds({"k": 1}) == 10


# ---------------------------------------------------------------- Veo 3.1 Lite default (Fix 2026-12-09)
def lite_job(shots=2, prod=None):
    j = cj.new_job("l-1", "presenter", "Thing", "https://s.shopee.co.th/x", shots, ["/tmp/ref.jpg"], character="น้องมุก")
    if prod:
        cj.set_production(j, prod)
    return j


def test_new_defaults_to_lite_with_fixed_eight_second_shots():
    j = lite_job(2)
    assert j["model"] == "lite" and [(s["model"], s["seconds"]) for s in j["shots"]] == [("lite", 8), ("lite", 8)]
    assert cj.new_job("l-2", "product", "T", "", 2, ["/tmp/r.jpg"], seconds="8")["shots"][1]["seconds"] == 8
    with pytest.raises(cj.Refused, match="no length control"):
        cj.new_job("l-2", "product", "T", "", 2, ["/tmp/r.jpg"], seconds="6,4")
    with pytest.raises(cj.Refused, match="--model"):
        cj.new_job("l-2", "product", "T", "", 1, ["/tmp/r.jpg"], model="veo")
    assert "model" not in cj.new_job("g-1", "gameplay", "Game")


def test_lite_cost_is_flat_per_generation_and_shows_the_omni_total():
    c = cj.cost([8, 8], model="lite")
    assert c["model"] == "Veo 3.1 Lite" and c["credits"] == [10, 10] and c["total"] == 20 and c["regen_one"] == 10
    assert c["other"] == {"model": "Omni 1.2 Flash 360p", "total": 16}
    assert cj.cost([8, 6])["other"] == {"model": "Veo 3.1 Lite", "total": 20}
    assert cj.job_cost(lite_job(3))["total"] == 30


def test_an_old_shot_without_a_model_is_omni():
    assert cj.shot_model({"k": 1, "seconds": 6}) == "omni" and cj.shot_seconds({"k": 1, "seconds": 6}) == 6
    assert cj.est_credits({"k": 1, "seconds": 6}) == 18 and cj.est_credits({"k": 1, "model": "lite", "seconds": 6}) == 10


def test_model_switch_moves_only_shots_not_rendered(tmp_path):
    j = lite_job(2, prod="prompt"); j["workdir"] = str(tmp_path)
    assert cj.set_model(j, "omni") == [1, 2]
    assert j["model"] == "omni" and [(s["model"], s["seconds"]) for s in j["shots"]] == [("omni", 8), ("omni", 8)]
    assert cj.job_cost(j)["total"] == 48
    cj.ingest(j, 1, str(tmp_path / "a.mp4"))                       # shot 1 now has a file: it keeps its model
    with pytest.raises(cj.Refused, match="before its render"):
        cj.set_model(j, "lite", 1)
    assert cj.set_model(j, "omni", 2, "6") == [2] and cj.shot(j, 2)["seconds"] == 6
    assert cj.set_model(j, "lite", 2) == [2] and cj.shot_seconds(cj.shot(j, 2)) == 8 and j["model"] == "omni"
    with pytest.raises(cj.Refused, match="no length control"):
        cj.set_model(j, "lite", 2, "6")


def test_ingest_reads_the_model_off_the_file(tmp_path, monkeypatch):
    """create-go-16fan 2026-12-09: planned Omni 6 + 4 s, Fix rendered both on Lite (7.917 s), 30 credits logged."""
    j = job(2, prod="prompt"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["seconds"], cj.shot(j, 2)["seconds"] = 6, 4
    f = tmp_path / "in.mp4"; f.write_bytes(b"x")
    monkeypatch.setattr(cj, "av_durations", lambda p: (7.916667, 7.936))
    for s in j["shots"]:
        s["model"] = "omni"
    cj.ingest(j, 1, str(f))
    s1 = cj.shot(j, 1)
    assert (s1["model"], s1["seconds"]) == ("lite", 8) and s1["attempts"][-1]["credits"] == 10
    assert s1["attempts"][-1]["model"] == "lite" and "rendered on Veo 3.1 Lite" in j["events"][-2]["msg"]
    monkeypatch.setattr(cj, "av_durations", lambda p: (6.0, 6.03))
    cj.ingest(j, 2, str(f))
    s2 = cj.shot(j, 2)
    assert (s2["model"], s2["seconds"]) == ("omni", 6) and s2["attempts"][-1]["credits"] == 18
    j2 = pinned_lite(1); j2["workdir"] = str(tmp_path)
    monkeypatch.setattr(cj, "av_durations", lambda p: (7.916667, 7.936))
    n = len(j2["events"]); cj.ingest(j2, 1, str(f))
    assert cj.shot(j2, 1)["attempts"][-1]["credits"] == 10 and len(j2["events"]) == n + 1   # as planned: no extra line
    monkeypatch.setattr(cj, "av_durations", lambda p: (8.0, 8.0))        # Lite since 12-11: 192 frames = 8.000 s
    j3 = pinned_lite(1); j3["workdir"] = str(tmp_path)
    n = len(j3["events"]); cj.ingest(j3, 1, str(f))
    assert cj.shot(j3, 1)["model"] == "lite" and cj.shot(j3, 1)["attempts"][-1]["credits"] == 10
    assert len(j3["events"]) == n + 1 and "rendered on" not in j3["events"][-1]["msg"]
    assert cj.rendered_model(str(f), "omni") == ("omni", 8) and cj.rendered_model(str(f)) == ("omni", 8)
    monkeypatch.setattr(cj, "av_durations", lambda p: (None, None))
    assert cj.rendered_model(str(f)) is None and cj.rendered_model(str(tmp_path / "missing.mp4")) is None


def pinned_lite(shots):
    """A 📝 job he told to use Lite: without his word 📝 is Omni 360p."""
    j = lite_job(shots, prod="auto")
    cj.set_model(j, "lite")
    cj.set_production(j, "prompt")
    return j


def test_lite_pack_names_the_model_and_has_no_seconds_setting(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d, files)) or {"message_id": 1})
    monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path / "none"))
    j = pinned_lite(1); j["workdir"] = str(tmp_path); (tmp_path / "shot1.txt").write_text(LEDGER, encoding="utf-8")
    cj.cmd_pack(j, None, False)
    assert "Veo 3.1 Lite" in calls[0][1]["text"] and "ไม่มีช่องตั้งวินาที" in calls[0][1]["text"]
    shot_msg = next(d["text"] for m, d, _ in calls if m == "sendMessage" and "[ช็อต 1 · l-1]" in d.get("text", ""))
    assert "Veo 3.1 Lite · ~8 วิ" in shot_msg and "10 เครดิต" in shot_msg
    assert "≈10 เครดิต" in calls[-1][1]["text"]


def test_lite_vo_rate_reads_eight_seconds(tmp_path):
    j = lite_job(1); j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text('VOICEOVER: "' + "ก" * 60 + '"\n', encoding="utf-8")
    r = cj.vo_rate(j, 1)
    assert r is None or r[1] == 8


def test_cli_cost_and_model(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    assert cj.main(["cost", "--shots", "2"]) == 0
    assert json.loads(capsys.readouterr().out)["total"] == 20
    for word, total in (("omni", 14), ("omni360", 14), ("omni720", 42)):           # a plain omni = 360p (Fix 12-19)
        assert cj.main(["cost", "--model", word, "--seconds", "8,6"]) == 0
        assert json.loads(capsys.readouterr().out)["total"] == total
    assert cj.main(["cost"]) == 1
    capsys.readouterr()
    j = lite_job(2, prod="prompt"); j["workdir"] = str(tmp_path / "w"); cj.save(j)
    assert cj.main(["model", "l-1", "omni"]) == 0
    o = json.loads(capsys.readouterr().out)
    assert o["moved"] == [1, 2] and o["cost"]["total"] == 16 and set(o["model"].values()) == {"Omni 1.2 Flash 360p"}
    assert cj.main(["model", "l-1", "omni720"]) == 0
    assert json.loads(capsys.readouterr().out)["cost"]["total"] == 48 and cj.load("l-1")["model"] == "omni"


def test_pack_sends_the_character_portrait_for_an_account_without_it(tmp_path, monkeypatch):
    chars = tmp_path / "chars"; chars.mkdir(); (chars / "น้องมุก.jpg").write_bytes(b"x")
    monkeypatch.setattr(cj, "CHAR_DIR", str(chars))
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d, files)) or {"message_id": 1})
    j = job(1, prod="prompt"); j["workdir"] = str(tmp_path); (tmp_path / "shot1.txt").write_text(LEDGER, encoding="utf-8")
    cj.cmd_pack(j, None, False)
    head = calls[0][1]["text"]
    assert "Omni 1.2 Flash" in head and "Ingredient แทน" in head
    assert any(f and f.get("photo", "").endswith("น้องมุก.jpg") for _, _, f in calls)
    assert "10 วิ" in calls[-2][1]["text"]
    assert calls[-1][1]["reply_markup"]["keyboard"][0][0]["text"] == "🤖 ไอยูกด Flow แทน · t-1"
    monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path / "none")); calls.clear()
    j2 = job(1, prod="prompt"); j2["workdir"] = str(tmp_path)
    cj.cmd_pack(j2, None, False)
    assert "Ingredient แทน" not in calls[0][1]["text"] and len([c for c in calls if c[0] == "sendPhoto"]) == 1


def test_a_shot_repack_sends_the_reference_pictures_fix_does_not_hold(tmp_path, monkeypatch):
    """cuktech-bp01-1216 12-16: shot 2 re-packed with a bare-fan crop as its ref; only the prompt went out and Fix wrote
    "รูปพัดลมล้วนไม่มา"."""
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d, files)) or {"message_id": 1})
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"card")
    j = job(2, prod="prompt"); j["workdir"] = str(tmp_path); j["refs"] = [str(ref)]
    for k in (1, 2):
        (tmp_path / f"shot{k}.txt").write_text(LEDGER, encoding="utf-8")
    cj.cmd_pack(j, None, False)
    photos = lambda: [f["photo"] for m, _, f in calls if m == "sendPhoto"]              # noqa: E731
    assert photos() == [str(ref)]
    calls.clear(); j["shots"][1]["state"] = "pending"
    assert "refs_sent" not in cj.cmd_pack(j, 2, False)[0] and photos() == []          # nothing new: prompt only
    crop = tmp_path / "ref_fan_crop.jpg"; crop.write_bytes(b"fan")
    calls.clear(); j["shots"][1]["state"] = "pending"
    row = cj.cmd_pack(j, 2, False, new_refs=[str(crop)])[0]
    assert photos() == [str(crop)] and row["refs_sent"] == ["ref_fan_crop.jpg"] and j["refs"][-1] == str(crop)
    assert "ช็อต 2" in [d for m, d, _ in calls if m == "sendPhoto"][0]["caption"]
    ref.write_bytes(b"re-cut card")                                                    # `photo --use` rewrote ref1
    calls.clear(); j["shots"][1]["state"] = "pending"
    cj.cmd_pack(j, 2, False)
    assert photos() == [str(ref)]
    calls.clear(); j["shots"][1]["state"] = "pending"; j.pop("refs_sent")             # packed before 12-17: no record
    cj.cmd_pack(j, 2, False)
    assert photos() == []
    with pytest.raises(cj.Refused, match="--ref not found"):
        cj.cmd_pack(j, 2, False, new_refs=[str(tmp_path / "nope.jpg")])


def test_cli_ingest_sends_the_next_shots_start_frame(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=2, prod="prompt"); j["workdir"] = str(tmp_path / "w")
    for s in j["shots"]:
        s["state"] = "packed"
    cj.save(j)
    src = tmp_path / "in.mp4"; src.write_bytes(b"x")
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload, files)) or {"message_id": 1})
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)
    assert cj.main(["ingest", "t-1", str(src), "--shot", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["start_frame_sent"] == 2
    (method, payload, files), = sent
    assert method == "sendPhoto" and "ช็อต 2" in payload["caption"] and files["photo"].endswith("shot1_last.jpg")
    assert cj.main(["ingest", "t-1", str(src), "--shot", "2"]) == 0      # last shot: nothing follows it
    assert json.loads(capsys.readouterr().out)["start_frame_sent"] is None and len(sent) == 1


def test_start_frame_is_not_sent_for_a_shot_that_already_has_a_file(tmp_path):
    j = job(shots=2, prod="prompt"); j["workdir"] = str(tmp_path)
    cj.shot(j, 2)["state"] = "in_review"
    assert cj.next_start_frame(j, 1, "/tmp/none.mp4") is None


def test_kept_finals_older_than_a_week_are_dropped(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    old = cj.keep_final("old-job", str(final), str(cover))
    cj.keep_final("new-job", str(final), str(cover), t=cj.now() + 6 * 86400)
    assert all(os.path.exists(p) for p in old)
    cj.keep_final("newer-job", str(final), str(cover), t=cj.now() + 8 * 86400)
    assert not any(os.path.exists(p) for p in old)
    assert sorted(os.listdir(tmp_path / "finals")) == ["newer-job.mp4", "newer-job_cover.jpg"]


def test_wait_on_fix_counts_overlapping_reviews_once():
    j = job(shots=2, prod="auto")
    t0 = cj._epoch(j["created"])
    j["events"] = [{"ts": cj.iso(t0), "msg": "created"},
                   {"ts": cj.iso(t0 + 600), "msg": "ready shot 1 pass=True"},
                   {"ts": cj.iso(t0 + 1200), "msg": "ready shot 2 pass=True"},
                   {"ts": cj.iso(t0 + 2400), "msg": "decide shot 2: approve"},
                   {"ts": cj.iso(t0 + 2400), "msg": "decide shot 1: approve"}]
    assert cj.timeline(j, t0 + 3000)["wait_fix_min"] == 30          # 600 → 2400, not 30 + 20


# ---------------------------------------------------------------- close (🏁 button / 5 min timer)
@pytest.fixture
def closing(tmp_path, monkeypatch):
    """A delivered 🎬 job with a workdir under WORK and one Downloads dir; Telegram calls recorded."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_TIMER", "1")
    monkeypatch.delenv("CLIPJOB_NO_TG", raising=False)
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    monkeypatch.setattr(cj, "CLIP_LOG", str(tmp_path / "logs" / "clip-log.jsonl"))
    dl = tmp_path / "dl"; dl.mkdir(); monkeypatch.setattr(cj, "DOWNLOADS", [str(dl)])
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append((m, p)) or {"message_id": 1})
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    monkeypatch.setattr(cj, "run", lambda cmd: (0, json.dumps({"ok": True}), ""))
    wd = tmp_path / "work" / "g-1"
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(wd)]) == 0
    final = wd / "final.mp4"; final.write_bytes(b"FINAL"); cover = wd / "thumb.jpg"; cover.write_bytes(POSTER)
    args = ["deliver", "g-1", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "c",
            "--hook-id", "gph-1", "--category", "game", "--post-hook", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    sent.clear()
    assert cj.main(args) == 0
    return {"wd": wd, "dl": dl, "sent": sent, "args": args, "final": final}


def test_deliver_shows_the_close_button_and_arms_the_timer(closing):
    last = [p for m, p in closing["sent"] if m == "sendMessage"][-1]
    assert last["reply_markup"]["keyboard"] == [[{"text": "🏁 จบงาน · g-1"}]]
    c = cj.load("g-1")["close"]
    assert c["state"] == "pending" and c["token"] and c["due_ts"] > cj.now() + cj.CLOSE_S - 5
    assert cj.parse_close_text("🏁 จบงาน · g-1") == "g-1" and cj.parse_close_text("จบงาน") is None


def test_close_deletes_only_provable_junk(closing):
    wd, dl = closing["wd"], closing["dl"]
    for f in ("frame_sheet.jpg", "shot1.v.jpg", "shot1_last.jpg", "chrome.log", "plan.json", "subs.ass", "src_1.mp4"):
        (wd / f).write_bytes(f.encode())
    (wd / "fonts").mkdir(); (wd / "fonts" / "x_sheet.png").write_bytes(b"font")
    (dl / "final_copy.mp4").write_bytes(b"FINAL")          # the delivered final, downloaded
    (dl / "Flow_take_1.mp4").write_bytes(b"src_1.mp4")      # byte twin of a workdir source
    (dl / "other.mp4").write_bytes(b"someone else's")
    j = cj.load("g-1"); j["shots"] = [{"k": 1, "state": "approved", "file": str(dl / "Flow_take_1.mp4")}]; cj.save(j)
    assert cj.main(["decide", "--text", "🏁 จบงาน · g-1"]) == 0
    left = sorted(p.name for p in wd.iterdir())
    assert left == ["fonts", "plan.json", "src_1.mp4", "subs.ass", "thumb.jpg"]   # the final lives on in finals/
    assert (wd / "fonts" / "x_sheet.png").exists() and wd.is_dir()
    assert sorted(p.name for p in dl.iterdir()) == ["other.mp4"]
    j = cj.load("g-1")
    assert j["shots"][0]["file"] == str(wd / "src_1.mp4")                   # a revision still finds the shot
    assert j["close"]["state"] == "closed" and j["close"]["by"] == "tap" and j["status"] == "delivered"
    assert all(os.path.exists(k) for k in j["delivery"]["kept"])
    msg = closing["sent"][-1][1]
    assert "ปิดงาน g-1" in msg["text"] and msg["reply_markup"] == {"remove_keyboard": True}


def test_tap_then_timer_and_timer_then_tap(closing, capsys):
    tok = cj.load("g-1")["close"]["token"]
    assert cj.main(["close", "g-1", "--auto", "--token", tok, "--after", "0"]) == 0
    assert cj.load("g-1")["close"]["by"] == "auto"
    assert "อัตโนมัติ" in closing["sent"][-1][1]["text"]
    assert cj.main(["decide", "--text", "🏁 จบงาน · g-1"]) == 0                # late tap
    assert closing["sent"][-1][1]["text"] == "งาน g-1 ปิดไปแล้วค่ะ"
    assert cj.load("g-1")["close"]["by"] == "auto"
    n = len(closing["sent"])
    assert cj.main(["close", "g-1", "--auto", "--token", tok, "--after", "0"]) == 0   # a second timer: no-op
    assert len(closing["sent"]) == n and "skipped" in capsys.readouterr().out


def test_deliver_and_close_start_the_queued_order(closing, capsys):
    """wo-long-2-sw 2026-11-26: `next` said "end the turn" with an order queued; it sat 38 min until Fix typed ต่อ."""
    j = cj.load("g-1"); j["status"] = "open"; j.pop("close", None); cj.save(j)
    assert cj.main(["intake", "next-1", "--product", "Second", "--link", "https://s.shopee.co.th/y"]) == 0
    capsys.readouterr()
    assert cj.main(closing["args"]) == 0                                          # re-deliver with next-1 waiting
    nxt = json.loads(capsys.readouterr().out)["next"]
    assert "START the next order now: next-1" in nxt and "Do NOT ask Fix" in nxt and "end the turn" not in nxt
    assert cj.main(["decide", "--text", "🏁 จบงาน · g-1"]) == 0
    assert "START the next order now: next-1" in json.loads(capsys.readouterr().out)["next"]
    j = cj.load("next-1"); j["status"] = "cancelled"; cj.save(j)                    # nothing left in the queue
    assert cj.queue_next("g-1") is None


def test_reopen_voids_the_timer_and_redeliver_arms_a_new_one(closing, capsys):
    old = cj.load("g-1")["close"]["token"]
    assert cj.main(["reopen", "g-1", "--reason", "ฟิก: แก้ซับ"]) == 0
    assert "close" not in cj.load("g-1")
    assert cj.main(["close", "g-1", "--auto", "--token", old, "--after", "0"]) == 0
    assert "close" not in cj.load("g-1")
    closing["final"].write_bytes(b"FINAL v2")
    assert cj.main(closing["args"]) == 0
    new = cj.load("g-1")["close"]["token"]
    assert new != old
    assert cj.main(["close", "g-1", "--auto", "--token", old, "--after", "0"]) == 0
    assert cj.load("g-1")["close"]["state"] == "pending"
    assert cj.main(["close", "g-1", "--auto", "--token", new, "--after", "0"]) == 0
    assert cj.load("g-1")["close"]["state"] == "closed"


def test_overdue_close_is_swept_by_the_next_command(closing):
    j = cj.load("g-1"); j["close"]["due_ts"] = cj.now() - cj.CLOSE_GRACE_S - 1; cj.save(j)
    assert cj.main(["status"]) == 0
    c = cj.load("g-1")["close"]
    assert c["state"] == "closed" and c["by"] == "auto (late)"


def test_close_without_job_closes_every_waiting_one(closing):
    assert cj.main(["close"]) == 0
    assert cj.load("g-1")["close"]["by"] == "manual"


def test_close_refuses_an_open_job_and_skips_a_workdir_outside_work(closing, tmp_path, monkeypatch):
    assert cj.main(["new", "o-1", "--mode", "gameplay", "--product", "G", "--workdir", str(tmp_path / "w2")]) == 0
    assert cj.main(["close", "o-1"]) == 1
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "elsewhere"))
    (closing["wd"] / "a_sheet.jpg").write_bytes(b"x")
    assert cj.main(["close", "g-1"]) == 0
    assert (closing["wd"] / "a_sheet.jpg").exists()


def test_close_then_reopen_then_redeliver(closing):
    assert cj.main(["decide", "--text", "🏁 จบงาน · g-1"]) == 0
    assert not closing["final"].exists()                                   # the kept copy is in finals/
    assert cj.main(["reopen", "g-1", "--reason", "ฟิก: แก้ซับ"]) == 0
    closing["final"].write_bytes(b"FINAL v2")                             # the rebuilt final, same cover
    assert cj.main(closing["args"]) == 0
    j = cj.load("g-1")
    assert j["status"] == "delivered" and j["close"]["state"] == "pending" and j["timing"]


# ---------------------------------------------------------------- Secretary copy (Fix 2026-11-17)
@pytest.fixture
def mirroring(tmp_path, monkeypatch):
    """Deliver a 🎬 job with the Secretary env set; `run` calls recorded, mirror sent inline."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_TIMER", "1")
    monkeypatch.delenv("CLIPJOB_NO_TG", raising=False)
    monkeypatch.setenv("CLIPJOB_MIRROR_INLINE", "1")
    monkeypatch.setenv(cj.MIRROR_TOKEN_ENV, "123:SECRET-TOKEN-VALUE")
    monkeypatch.setenv(cj.MIRROR_CHAT_ENV, "555")
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    monkeypatch.setattr(cj, "CLIP_LOG", str(tmp_path / "logs" / "clip-log.jsonl"))
    monkeypatch.setattr(cj, "DOWNLOADS", [])
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append((m, p)) or {"message_id": 1})
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    calls, fail = [], set()

    def fake_run(cmd):
        calls.append(cmd)
        mirror = cmd[0] == "env"
        script = os.path.basename(next(c for c in cmd if c.endswith(".py")))
        if mirror and script in fail:
            return 1, json.dumps({"ok": False}), "boom"
        return 0, json.dumps({"ok": True}), ""
    monkeypatch.setattr(cj, "run", fake_run)
    wd = tmp_path / "work" / "g-1"
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(wd)]) == 0
    final = wd / "final.mp4"; final.write_bytes(b"FINAL"); cover = wd / "thumb.jpg"; cover.write_bytes(POSTER)
    args = ["deliver", "g-1", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "cap",
            "--hook-id", "gph-1", "--category", "game", "--post-hook", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    return {"args": args, "calls": calls, "fail": fail, "sent": sent, "monkeypatch": monkeypatch}


def _mirror_calls(calls):
    return [c for c in calls if c[0] == "env"]


def test_secretary_copy_sends_clip_and_buttons_as_the_secretary_bot(mirroring):
    assert cj.main(mirroring["args"]) == 0
    mc = _mirror_calls(mirroring["calls"])
    assert [os.path.basename(c[3]) for c in mc] == ["send_clip.py", "send_copy_buttons.py", "send_photo.py", "send_copy_buttons.py"]
    assert mc[2][4].endswith("finals/g-1_cover.jpg")            # the kept cover
    assert all(c[1] == f"TG_TOKEN_ENV={cj.MIRROR_TOKEN_ENV}" and "555" in c for c in mc)
    assert mc[0][4].endswith("finals/g-1.mp4")                  # the kept copy, which cleanup never deletes
    assert mc[1][4:6] == [cj.hashtags.complete(TAGS), "https://s.shopee.co.th/x"]
    assert mc[1][-2:] == ["ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", ""]   # 🪝; the 💬 button is in the last message
    # Fix 2026-12-25: the search words, last, in both chats; 2026-12-28: the comment under them
    assert mc[3][4:] == ["--keyword", "Game", "555", "Game", "เล่นจบกันมั่งยังเพื่อนๆ"]
    assert [c[2:] for c in mirroring["calls"] if c[0] == "python3" and c[1].endswith("send_copy_buttons.py")][-2:] == [
        [cj.hashtags.complete(TAGS), "https://s.shopee.co.th/x", cj.CHAT, "Game", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", ""],
        ["--keyword", "Game", cj.CHAT, "Game", "เล่นจบกันมั่งยังเพื่อนๆ"]]
    assert not any("SECRET-TOKEN-VALUE" in x for c in mirroring["calls"] for x in c)   # token never on argv
    j = cj.load("g-1")
    assert j["status"] == "delivered" and j["delivery"]["mirror"]["state"] == "ok"
    assert j["close"]["state"] == "pending"                     # the copy does not disturb the 🏁 timer


def test_the_search_words_can_be_given_and_an_older_delivery_has_none(mirroring):
    assert cj.main([*mirroring["args"], "--keyword", " WD My  Passport "]) == 0
    j = cj.load("g-1")
    assert j["delivery"]["mirror"]["keyword"] == "WD My Passport"
    m = j["delivery"]["mirror"]; m.pop("keyword"); m.pop("sent"); m["state"] = "failed"; cj.save(j); mirroring["calls"].clear()
    assert cj.main(["mirror", "g-1"]) == 0
    assert [os.path.basename(c[3]) for c in _mirror_calls(mirroring["calls"])] == ["send_clip.py", "send_copy_buttons.py"] + ["send_photo.py"]
    assert _mirror_calls(mirroring["calls"])[1][-1] == "เล่นจบกันมั่งยังเพื่อนๆ"     # no second message: the comment stays in the first


def test_secretary_copy_off_without_env(mirroring):
    mirroring["monkeypatch"].delenv(cj.MIRROR_TOKEN_ENV)
    assert cj.main(mirroring["args"]) == 0
    assert _mirror_calls(mirroring["calls"]) == []
    m = cj.load("g-1")["delivery"]["mirror"]                    # recorded anyway, so it can be sent later
    assert m["state"] == "off" and cj.MIRROR_TOKEN_ENV in m["why"]
    mirroring["monkeypatch"].setenv(cj.MIRROR_TOKEN_ENV, "123:SECRET-TOKEN-VALUE")
    assert cj.main(["mirror", "g-1"]) == 0
    assert [os.path.basename(c[3]) for c in _mirror_calls(mirroring["calls"])] == ["send_clip.py", "send_copy_buttons.py",
                                                                                   "send_photo.py", "send_copy_buttons.py"]
    assert cj.load("g-1")["delivery"]["mirror"]["state"] == "ok"


def test_scrubbed_deliver_adopts_secretary_env_from_the_gateway(mirroring, tmp_path):
    """2026-11-17 d-branner-toothpaste: deliver ran from Hermes' execute_code (secret-looking names scrubbed)."""
    mp = mirroring["monkeypatch"]
    mp.setenv(cj.MIRROR_TOKEN_ENV, ""); mp.setenv(cj.MIRROR_CHAT_ENV, "")    # restored to the test's env afterwards
    proc = tmp_path / "proc"; (proc / "425").mkdir(parents=True)
    (proc / "425" / "environ").write_bytes(b"PATH=/bin\0SECRETARY_TELEGRAM_BOT_TOKEN=9:GW-TOKEN\0"
                                           b"SECRETARY_TELEGRAM_CHAT_ID=777\0")
    pidf = tmp_path / "gateway.pid"; pidf.write_text(json.dumps({"pid": 425, "kind": "hermes-gateway"}))
    mp.setattr(cj, "PROC", str(proc)); mp.setattr(cj, "GATEWAY_PID", str(pidf))
    assert cj.main(mirroring["args"]) == 0
    mc = _mirror_calls(mirroring["calls"])
    assert [os.path.basename(c[3]) for c in mc] == ["send_clip.py", "send_copy_buttons.py", "send_photo.py", "send_copy_buttons.py"]
    assert all("777" in c for c in mc)
    assert not any("GW-TOKEN" in x for c in mirroring["calls"] for x in c)   # token never on argv
    assert os.environ[cj.MIRROR_TOKEN_ENV] == "9:GW-TOKEN"                  # children inherit it
    assert cj.load("g-1")["delivery"]["mirror"]["state"] == "ok"


def test_adopt_gateway_env_keeps_set_names_and_survives_a_missing_gateway(tmp_path, monkeypatch):
    monkeypatch.setenv(cj.MIRROR_TOKEN_ENV, "mine"); monkeypatch.setenv(cj.MIRROR_CHAT_ENV, "1")
    monkeypatch.setenv("TZ", "Asia/Bangkok")
    assert cj.adopt_gateway_env() == []                                     # nothing missing: no read at all
    monkeypatch.setenv(cj.MIRROR_CHAT_ENV, "")
    monkeypatch.setattr(cj, "GATEWAY_PID", str(tmp_path / "absent.pid"))
    assert cj.adopt_gateway_env() == [] and os.environ[cj.MIRROR_TOKEN_ENV] == "mine"


def test_secretary_copy_failure_never_blocks_delivery_and_mirror_resends(mirroring, capsys):
    mirroring["fail"].add("send_clip.py")
    assert cj.main(mirroring["args"]) == 0                      # Fix's delivery still succeeded
    j = cj.load("g-1")
    assert j["status"] == "delivered" and j["delivery"]["mirror"]["state"] == "failed"
    assert [os.path.basename(c[3]) for c in _mirror_calls(mirroring["calls"])] == ["send_clip.py"]  # no buttons
    mirroring["calls"].clear(); mirroring["fail"].clear()
    assert cj.main(["mirror", "g-1"]) == 0
    assert [os.path.basename(c[3]) for c in _mirror_calls(mirroring["calls"])] == ["send_clip.py", "send_copy_buttons.py",
                                                                                   "send_photo.py", "send_copy_buttons.py"]
    assert cj.load("g-1")["delivery"]["mirror"]["state"] == "ok"
    mirroring["calls"].clear()
    assert cj.main(["mirror", "g-1"]) == 0                      # already sent: nothing re-posted
    assert _mirror_calls(mirroring["calls"]) == []


def test_secretary_copy_rerun_skips_the_clip_already_sent(mirroring):
    mirroring["fail"].add("send_copy_buttons.py")
    assert cj.main(mirroring["args"]) == 0
    mirroring["calls"].clear(); mirroring["fail"].clear()
    assert cj.main(["mirror", "g-1"]) == 0
    assert [os.path.basename(c[3]) for c in _mirror_calls(mirroring["calls"])] == ["send_copy_buttons.py", "send_photo.py", "send_copy_buttons.py"]


def test_secretary_copy_auto_failure_tells_fix_and_keeps_the_close_button(mirroring):
    mirroring["fail"].add("send_clip.py")
    assert cj.main(mirroring["args"]) == 0
    mirroring["sent"].clear()
    assert cj.main(["mirror", "g-1", "--auto"]) == 1
    msg = [p for m, p in mirroring["sent"] if m == "sendMessage"][-1]
    assert "Secretary" in msg["text"] and "clipjob.py mirror g-1" in msg["text"]
    assert msg["reply_markup"]["keyboard"] == [[{"text": "🏁 จบงาน · g-1"}]]


def test_send_clip_reads_a_named_token_and_tags_ledger(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location("send_clip_t", os.path.join(os.path.dirname(cj.__file__), "send_clip.py"))
    sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
    monkeypatch.setenv("TG_TOKEN_ENV", "OTHER_BOT"); monkeypatch.setenv("OTHER_BOT", "9:abc")
    assert sc.read_token() == "9:abc"
    monkeypatch.setenv("OTHER_BOT", "")
    with pytest.raises(SystemExit):
        sc.read_token()


def test_check_delivery_ignores_copies_sent_as_another_bot(tmp_path):
    led = tmp_path / "d.jsonl"; clog = tmp_path / "c.jsonl"
    led.write_text(json.dumps({"ts": "2026-11-17T10:00:00", "file": "f.mp4", "ok": True, "message_id": 1,
                               "size": 1, "remote_size": 1, "attempt": 1}) + "\n" +
                   json.dumps({"ts": "2026-11-17T10:01:00", "file": "f.mp4", "ok": False, "attempt": 2,
                               "via": "SECRETARY_TELEGRAM_BOT_TOKEN", "reason": "boom"}) + "\n")
    clog.write_text("")
    env = dict(os.environ, CLIP_LEDGER=str(led), CLIP_LOG=str(clog))
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(cj.__file__), "check_delivery.py")],
                       env=env, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout


# ---------------------------------------------------------------- 2026-11-19 tunes
def test_ready_needs_an_identity_verdict_of_this_file(tmp_path, monkeypatch, capsys):
    """aukey-pby92 2026-11-18: the 3-frame check passed a powerbank that morphed mid-shot; the ref comparison
    ran after the review had gone to Fix."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    ready = ["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send"]
    assert cj.main(ready + ["--identity", "match"]) == 1
    assert "idcheck" in capsys.readouterr().err
    made = {}
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (made.update(refs=refs, dur=dur) or out,
                                                                      [0.5, 2.5, 4.5, 6.5, 8.5, 9.9]))
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert made == {"refs": ["/tmp/ref.jpg"], "dur": 10.0}
    assert "tile 1 = REFERENCE" in res["ask_vision"] and "tile 7 = shot at 9.9 s" in res["ask_vision"]
    assert cj.main(ready) == 1                                   # no verdict
    assert "--identity" in capsys.readouterr().err
    assert cj.main(ready + ["--identity", "drift:"]) == 1         # a drift needs the part
    assert cj.main(ready + ["--identity", "drift:display bigger at 2-4 s, colour white at 5 s"]) == 0
    g = cj.load("t-1")["shots"][0]["gates"]["identity"]
    assert g["ok"] is False and "display bigger" in g["note"]


CHANGE = {"verdict": "change", "sheet": "/w/shot1_prod.jpg",
          "refs": {"ref1.jpg": {"matched": 20, "of": 20, "baseline_t": 0.0, "peak": 36.0,
                                "flags": [{"band": "bottom", "from": 3.0, "to": 5.5, "de": 37.6}]}}}


def test_pixel_change_blocks_a_match_verdict_until_answered(tmp_path, monkeypatch, capsys):
    """cal-d-protein-1mo 2026-11-25: the boxes' navy bottom band went brown/pink at 3 s; the vision read said MATCH."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (out, [0.5, 2.5, 4.5, 6.5, 8.5, 9.9]))
    monkeypatch.setattr(cj, "prod_check", lambda raw, refs, out: CHANGE)
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["pixel"]["verdict"] == "change" and "bottom" in res["ask_vision"] and "3.0" in res["ask_vision"]
    ready = ["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send"]
    assert cj.main(ready + ["--identity", "match"]) == 1
    assert "pixel" in capsys.readouterr().err
    assert cj.main(ready + ["--identity", "match", "--pixel-ok", "hand covers the band 3-5 s, colour same after"]) == 0
    g = cj.load("t-1")["shots"][0]["gates"]
    assert g["identity"]["ok"] and "hand covers" in g["pixel"]["note"]


def test_pixel_change_with_a_drift_verdict_needs_no_answer(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (out, [0.5, 2.5, 4.5, 6.5, 8.5, 9.9]))
    monkeypatch.setattr(cj, "prod_check", lambda raw, refs, out: CHANGE)
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0
    capsys.readouterr()
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send",
                    "--identity", "drift:bottom band brown from 3 s"]) == 0
    assert cj.load("t-1")["shots"][0]["gates"]["identity"]["ok"] is False


def test_prompt_reply_runs_the_pixel_check_and_tells_fix(tmp_path, monkeypatch, capsys):
    """kiiz/cal-d 2026-11-25: 📝 has no identity read at all; the pixel check costs no vision, so it still runs."""
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    monkeypatch.setattr(cj, "prod_check", lambda raw, refs, out: CHANGE)
    j, dst = reviewed_shot(tmp_path, monkeypatch)
    assert cj.main(["ready", "t-1", "1", "--raw", dst]) == 0
    assert cj.shot(cj.load("t-1"), 1)["state"] == "approved"            # still his review
    assert sent and "ล่างสุด" in sent[-1][1]["text"] and "3.0" in sent[-1][1]["text"]


def test_identity_sheet_is_tied_to_the_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    cj.shot(j, 1)["idcheck"] = {"sig": cj.file_sig(str(raw))}; cj.save(j)
    raw.write_bytes(b"the regenerated take")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    assert cj.main(["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--identity", "match", "--no-send"]) == 1


def chained(tmp_path, faces, shots=3):
    """A presenter job whose shots 1..len(faces) have files; faces[m-1] = does shot m's last frame show her."""
    j = job(shots=shots, prod="prompt"); j["workdir"] = str(tmp_path)
    for m in range(1, len(faces) + 1):
        cj.shot(j, m).update({"state": "approved", "file": str(tmp_path / f"s{m}.mp4")})
    return j


def test_start_frame_skips_a_shot_without_her_face(tmp_path, monkeypatch):
    """uneed-pb-1 2026-11-18: hands-only shot 2 -> shot 3 started on it -> a new woman, three gens."""
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)
    seen = {"shot1_last.jpg": True, "shot2_last.jpg": False}
    monkeypatch.setattr(cj, "has_face", lambda img: seen[os.path.basename(img)])
    sf = cj.start_frame_for(chained(tmp_path, [True, False]), 3)
    assert sf["from"] == 1 and sf["faceless"] == [2] and sf["file"].endswith("shot1_last.jpg")
    assert "ไม่เห็นหน้า เลยใช้ท้ายช็อต 1" in cj.start_frame_text(chained(tmp_path, [True, False]), 3, sf)
    seen["shot1_last.jpg"] = False                               # no earlier face at all: no start frame
    sf = cj.start_frame_for(chained(tmp_path, [False, False]), 3)
    assert sf["file"] is None and sf["faceless"] == [2, 1]
    assert "ไม่ต้องแนบ start frame" in cj.start_frame_text(chained(tmp_path, [False, False]), 3, sf)


def test_start_frame_keeps_the_old_way_when_the_face_check_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)
    monkeypatch.setattr(cj, "has_face", lambda img: None)
    sf = cj.start_frame_for(chained(tmp_path, [True, True]), 3)
    assert sf["from"] == 2 and sf["unchecked"] is True


def test_product_modes_chain_without_a_face_check(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)

    def boom(img):
        raise AssertionError("📦/✋ shots have no face to look for")
    monkeypatch.setattr(cj, "has_face", boom)
    j = job(shots=2, mode="product", prod="prompt"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1).update({"state": "approved", "file": str(tmp_path / "s1.mp4")})
    assert cj.start_frame_for(j, 2)["from"] == 1


def test_cli_ingest_tells_fix_not_to_attach_a_faceless_start_frame(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=2, prod="prompt"); j["workdir"] = str(tmp_path / "w")
    for s in j["shots"]:
        s["state"] = "packed"
    cj.save(j)
    src = tmp_path / "in.mp4"; src.write_bytes(b"x")
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {"message_id": 1})
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)
    monkeypatch.setattr(cj, "has_face", lambda img: False)
    assert cj.main(["ingest", "t-1", str(src), "--shot", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["start_frame_sent"] is None and out["start_frame"]["faceless"] == [1]
    (method, payload), = sent
    assert method == "sendMessage" and "ไม่ต้องแนบ start frame" in payload["text"] and "น้องมุก" in payload["text"]


def test_intake_job_is_listed_then_promoted_by_new(tmp_path, monkeypatch, capsys):
    """nual-loop-240w 2026-11-18: a content_filter refusal wiped Hermes' history and `status` showed no job."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    (tmp_path / "chars").mkdir(); (tmp_path / "chars" / "น้องมิลค์.jpg").write_bytes(b"p")
    monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path / "chars"))
    assert cj.main(["intake", "n-1", "--product", "Cable", "--link", "https://s.shopee.co.th/x"]) == 0
    assert cj.main(["intake", "n-1", "--product", "Cable"]) == 1            # one record per slug
    assert cj.main(["note", "n-1", "board sent (msg 12208); next: wait for approval + Q3"]) == 0
    capsys.readouterr()
    assert cj.main(["status"]) == 0
    row, = json.loads(capsys.readouterr().out)["open_jobs"]
    assert row["stage"] == "intake" and "board sent" in row["last"][-1]
    assert cj.main(["pack", "n-1", "--no-send"]) == 1                       # nothing runs before `new`
    assert "still at intake" in capsys.readouterr().err
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"r")
    assert cj.main(["board", "n-1", "--mode", "product", "--hook-id", "custom-cable-1"]) == 0
    created = cj.load("n-1")["created"]
    assert cj.main(["new", "n-1", "--mode", "presenter", "--product", "Cable", "--link", "https://s.shopee.co.th/x",
                    "--shots", "2", "--ref", str(ref), "--character", "น้องมิลค์"]) == 0
    j = cj.load("n-1")
    assert "stage" not in j and len(j["shots"]) == 2 and j["created"] == created
    assert [e["msg"] for e in j["events"]][:3] == ["intake", "note: board sent (msg 12208); next: wait for approval + Q3",
                                                   "board sent (hook custom-cable-1)"]
    assert cj.main(["new", "n-1", "--mode", "presenter", "--product", "Cable", "--shots", "2", "--ref", str(ref),
                    "--character", "น้องมิลค์"]) == 1                     # a real job is never overwritten


# ---------------------------------------------------------------- 2026-11-22 tunes
def reviewed_shot(tmp_path, monkeypatch, mode="product", shots=2):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=shots, mode=mode, prod="prompt"); j["workdir"] = str(tmp_path)
    for s in j["shots"]:
        s["state"] = "packed"
    raw = tmp_path / "in.mp4"; raw.write_bytes(b"x")
    dst = cj.ingest(j, 1, str(raw)); open(dst, "wb").write(b"x"); cj.save(j)
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    return j, dst


def test_prompt_reply_is_fix_review_and_approves_at_once(tmp_path, monkeypatch, capsys):
    """Fix 2026-11-22: "gen prompt แล้วผม reply กลับ ถือว่ารีวิวแล้ว ตีผ่านหมด ไม่ต้องให้ผม confirm"."""
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    monkeypatch.setattr(cj, "id_sheet", lambda *a: (None, []))    # looked at since 12-26 for a line to Fix (test_review_1226), never a question
    j, dst = reviewed_shot(tmp_path, monkeypatch)
    assert cj.main(["ready", "t-1", "1", "--raw", dst]) == 0      # no --frame, no --identity, no idcheck
    res = json.loads(capsys.readouterr().out)
    assert res["auto_approved"] and "shot 2" in res["next"]
    j = cj.load("t-1")
    assert cj.shot(j, 1)["state"] == "approved" and cj.shot(j, 1)["gates"]["frame"]["note"] == cj.FIX_REVIEWED
    rows = [r for _, p in sent for r in ((p or {}).get("reply_markup") or {}).get("keyboard") or []]
    texts = [b["text"] for r in rows for b in r]
    assert not any(t.startswith((cj.APPROVE, cj.REGEN)) for t in texts)                 # no ✅/🔁 buttons
    assert texts[:4] == [f"🔢 {n} รอบ · ช็อต 1 · t-1" for n in ("1", "2", "3", "4+")]    # his Flow tries (12-11, back 12-12)
    (method, payload), = sent                    # clean shot: only the tries question (no caption count)
    assert "กี่รอบ" in payload["text"]


def test_prompt_reply_with_a_gate_note_informs_without_buttons(tmp_path, monkeypatch, capsys):
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    j, dst = reviewed_shot(tmp_path, monkeypatch)
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 480, "h": 854, "dur": 10.0, "kbps": 900, "has_audio": True})
    assert cj.main(["ready", "t-1", "1", "--raw", dst]) == 0
    assert cj.shot(cj.load("t-1"), 1)["state"] == "approved"
    (method, payload), = sent
    assert "ผ่านอัตโนมัติ" in payload["text"] and "720x1280" in payload["text"]
    # no ✅/🔁 (his file is his review); shot 2 still waits, so the 🤖 takeover button stays on screen
    assert payload["reply_markup"]["keyboard"] == [[{"text": f"🔢 {n} รอบ · ช็อต 1 · t-1"} for n in ("1", "2", "3", "4+")],
                                                   [{"text": "🤖 ไอยูกด Flow แทน · t-1"}]]


# ---------------------------------------------------------------- 🤖 takeover (Fix 2026-11-23)
def test_pack_offers_the_takeover_button_with_start_shot_and_cost(tmp_path, monkeypatch):
    """Fix 2026-11-23: a 📝 pack carries a button that hands Flow back to Hermes."""
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d)) or {"message_id": 1})
    j = cj.new_job("t-1", "presenter", "Thing", "https://s.shopee.co.th/x", 2, ["/tmp/ref.jpg"],
                   character="น้องมุก", seconds="8,6", model="omni")
    cj.set_production(j, "prompt"); j["workdir"] = str(tmp_path)
    for k in (1, 2):
        (tmp_path / f"shot{k}.txt").write_text(LEDGER, encoding="utf-8")
    cj.cmd_pack(j, None, False)
    m, d = calls[-1]
    assert d["reply_markup"]["keyboard"] == [[{"text": "🤖 ไอยูกด Flow แทน · t-1"}]]
    assert "เริ่มที่ช็อต 1" in d["text"] and "≈42 เครดิต" in d["text"]       # 8 s + 6 s at 3 cr/s
    assert "ทำต่อ" not in d["reply_markup"]["keyboard"][0][0]["text"]       # pending-work-triage's word


def test_no_takeover_button_after_a_fallback(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d)) or {"message_id": 1})
    j = job(1, prod="auto"); j["workdir"] = str(tmp_path); (tmp_path / "shot1.txt").write_text(LEDGER, encoding="utf-8")
    cj.fallback(j, "unusual activity")
    cj.cmd_pack(j, None, False)
    assert not any((d or {}).get("reply_markup", {}).get("keyboard") for _, d in calls)
    assert "why" in cj.takeover(j) and j["production"] == "prompt"


def test_takeover_tap_unpacks_and_reserve_accepts(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    j = job(shots=2, prod="prompt")
    for s in j["shots"]:
        s["state"] = "packed"
    cj.save(j)
    assert cj.main(["decide", "--text", "🤖 ไอยูกด Flow แทน · t-1"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["takeover"] and res["todo"] == [1, 2] and "flow-driver" in res["next"]
    j = cj.load("t-1")
    assert j["production"] == "auto" and [s["state"] for s in j["shots"]] == ["pending", "pending"]
    assert "ไอยูกด Flow ต่อเอง" in sent[-1][1]["text"]
    cj.reserve(j, 1, None, 1000)                                             # the switch is real
    # a second tap is harmless
    cj.save(j); sent.clear()
    assert cj.main(["decide", "--text", "🤖 ไอยูกด Flow แทน · t-1"]) == 0
    assert json.loads(capsys.readouterr().out)["takeover"] is False and "อยู่แล้ว" in sent[-1][1]["text"]


def test_takeover_keeps_a_file_fix_already_sent_as_his_review(tmp_path, monkeypatch, capsys):
    """Shot 1's file arrived (ingested, not readied yet), then the 🤖 tap: shot 1 is still Fix-reviewed."""
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    j, dst = reviewed_shot(tmp_path, monkeypatch)
    assert cj.main(["decide", "--text", "🤖 ไอยูกด Flow แทน · t-1"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["todo"] == [2] and "ready t-1 K" in res["next"] and "shot 1" in res["next"]
    assert cj.main(["ready", "t-1", "1", "--raw", dst]) == 0
    assert cj.shot(cj.load("t-1"), 1)["state"] == "approved"                  # no vision review asked


def test_takeover_on_a_closed_job_only_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    sent = []
    monkeypatch.setattr(cj, "tg", lambda method, payload=None, files=None: sent.append((method, payload)) or {})
    j = job(shots=1, prod="prompt"); j["status"] = "cancelled"; cj.save(j)
    assert cj.main(["decide", "--text", "🤖 ไอยูกด Flow แทน · t-1"]) == 0
    assert "ปิดไปแล้ว" in sent[-1][1]["text"] and cj.load("t-1")["production"] == "prompt"


def test_fix_can_replace_an_approved_prompt_shot(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "tg", lambda *a, **k: {})
    j, dst = reviewed_shot(tmp_path, monkeypatch)
    assert cj.main(["ready", "t-1", "1", "--raw", dst]) == 0
    j = cj.load("t-1")
    dst2 = cj.ingest(j, 1, str(tmp_path / "in.mp4"))
    assert dst2.endswith("shot1_a2.mp4") and cj.shot(j, 1)["state"] == "submitted"
    auto = job(shots=1, prod="auto"); render(auto, 1, 1000); cj.decide(auto, 1, "approve")
    with pytest.raises(cj.Refused):
        cj.ingest(auto, 1, "/tmp/x.mp4")                          # 🤖: a regen goes through 🔁


def test_prompt_shots_log_estimated_credits(tmp_path, monkeypatch):
    """six 📝 jobs of 11-19..22 logged credits: null."""
    j, _ = reviewed_shot(tmp_path, monkeypatch)
    assert cj.billed_credits(j) == [30]
    a = job(shots=1, prod="auto"); a["shots"][0]["seconds"] = 6
    cj.reserve(a, 1, None, 1000); cj.submitted(a, 1)
    assert cj.billed_credits(a) == [18] and a["shots"][0]["attempts"][-1]["credits_est"]


def test_identity_kinds_word_the_review_and_count_puts_regen_first():
    """eucerin 2026-11-19 read "สินค้าเพี้ยน" for a wrong presenter; onesuper 2026-11-22 shipped 2 compartments vs 3."""
    assert cj.parse_identity("presenter:ponytail, pink blouse")["note"].startswith("หน้าคนไม่ตรงตัวละคร")
    c = cj.parse_identity("count:2 compartments vs 3")
    assert c["kind"] == "count" and c["note"].startswith("จำนวนชิ้น")
    assert cj.parse_identity("drift:body thicker")["note"].startswith("สินค้าไม่ตรง")
    with pytest.raises(cj.Refused):
        cj.parse_identity("count:")
    row = cj.review_keyboard("t-1", 1, regen_first=True)["keyboard"][0]
    assert [b["text"] for b in row] == ["🔁 gen ใหม่ ช็อต 1 · t-1", "✅ ผ่าน ช็อต 1 · t-1"]


def test_a_thai_name_outside_the_voiceover_is_refused(tmp_path):
    """champion-trashbag-roll 2026-11-22: Flow painted 'น้องเอิร์ธ' on the wall."""
    j = job(shots=1, prod="prompt"); j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text('The presenter is น้องมุก (attached chip).\n'
                                        'Audio (Thai voiceover): "สวัสดีค่ะ ลิงก์อยู่ใต้คลิปนะ"', encoding="utf-8")
    with pytest.raises(cj.Refused, match="น้องมุก"):
        cj.name_check(j, 1)
    (tmp_path / "shot1.txt").write_text('The presenter (the attached character chip).\n'
                                        'Audio (Thai voiceover): "น้องแมวชอบมาก ลิงก์อยู่ใต้คลิปนะ"', encoding="utf-8")
    cj.name_check(j, 1)                                          # a name inside the quoted line is spoken, fine


def test_presenter_needs_a_portrait(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path / "chars"))
    ref = tmp_path / "r.jpg"; ref.write_bytes(b"r")
    args = ["new", "p-1", "--mode", "presenter", "--product", "x", "--shots", "1", "--ref", str(ref),
            "--character", "น้องเอิร์ธ", "--workdir", str(tmp_path / "w")]
    assert cj.main(["intake", "p-1", "--product", "x", "--workdir", str(tmp_path / "w")]) == 0
    assert cj.main(["board", "p-1", "--mode", "product", "--hook-id", "gadget-1"]) == 0
    assert cj.main(args) == 1 and "no portrait" in capsys.readouterr().err
    (tmp_path / "chars").mkdir(); (tmp_path / "chars" / "น้องเอิร์ธ.jpg").write_bytes(b"p")
    assert cj.main(args) == 0


def test_reshape_before_any_render(tmp_path, monkeypatch, capsys):
    """gotg-encore-s2 2026-11-20: 6+4 s failed in Flow, Fix wanted one 10 s scene -> cancel + a new job."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=2, prod="prompt"); j["shots"][0]["seconds"], j["shots"][1]["seconds"] = 6, 4
    j["shots"][0]["state"] = j["shots"][1]["state"] = "packed"; cj.save(j)
    assert cj.main(["reshape", "t-1", "--shots", "1", "--seconds", "10"]) == 0
    j = cj.load("t-1")
    assert [(s["k"], s["seconds"], s["state"]) for s in j["shots"]] == [(1, 10, "pending")]
    assert "reshaped" in j["events"][-1]["msg"]
    cj.shot(j, 1)["state"] = "packed"; cj.ingest(j, 1, "/tmp/x.mp4"); cj.save(j)
    assert cj.main(["reshape", "t-1", "--shots", "2"]) == 1       # a file arrived: too late
    assert "already have" in capsys.readouterr().err


def test_gameplay_deliver_refuses_a_cut_end_card(tmp_path, monkeypatch, capsys):
    """ffr-swt-dec04 / sniper-elite3-sw 2026-11-20/21."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "CLIP_LOG", str(tmp_path / "log.jsonl"))
    assert cj.main(["new", "g-2", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    cut = {"ok": False, "hits": [{"t": 24.6, "text": "IPER ELITE", "side": "right"}]}
    monkeypatch.setattr(cj, "run", lambda cmd: (1, json.dumps(cut), "") if cmd[-2].endswith("endcard_check.py")
                        else (0, json.dumps({"ok": True}), ""))
    args = ["deliver", "g-2", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "c", "--post-hook", "ใครเล่นเกมนี้จบแล้วต้องลองโหมดใหม่", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    assert cj.main(args) == 1 and "IPER ELITE" in capsys.readouterr().err
    monkeypatch.setenv("ENDCARD_OK", "1")
    assert cj.main(args) == 0


def test_prompt_mode_end_to_end_needs_no_tap_and_no_ack(tmp_path, monkeypatch, capsys):
    """The whole 📝 path after Fix's rule: pack -> two replies -> ready (auto) -> assemble-check -> deliver gates."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "tg", lambda *a, **k: {"message_id": 1})
    monkeypatch.setattr(cj, "last_frame", lambda video, out: open(out, "wb").close() or out)
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 8.0, "kbps": 3000, "has_audio": True})
    j = job(shots=2, mode="product", prod="prompt"); j["workdir"] = str(tmp_path); cj.save(j)
    for k in (1, 2):
        (tmp_path / f"shot{k}.txt").write_text("Product b-roll, no speech.", encoding="utf-8")
    assert cj.main(["pack", "t-1", "--no-send"]) == 0
    capsys.readouterr()
    for k in (1, 2):
        f = tmp_path / f"in{k}.mp4"; f.write_bytes(b"v%d" % k)
        assert cj.main(["ingest", "t-1", str(f), "--shot", str(k)]) == 0
        dst = json.loads(capsys.readouterr().out)["file"]
        assert cj.main(["ready", "t-1", str(k), "--raw", dst]) == 0
        capsys.readouterr()
    assert cj.main(["assemble-check", "t-1"]) == 0
    j = cj.load("t-1")
    assert cj.deliver_problems(j, {"flags": [], "v_dur": 16.0, "a_dur": 16.0},
                               {"headlines": [{"text": "x"}]}, TAGS) == []
    assert cj.billed_credits(j) == [30, 30]


def test_endcard_rect_comes_from_the_jobs_build_timeline(tmp_path):
    """switch2-oblivion-rd 2026-11-22: the card's picture edge is only known to build_v5."""
    j = {"workdir": str(tmp_path)}
    assert cj.endcard_rect(j, "final.mp4") is None                       # no build yet
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "timeline_v5.json").write_text('{"segs": []}')
    assert cj.endcard_rect(j, "final.mp4") is None                       # older build_v5: no key
    (tmp_path / "work" / "timeline_v5.json").write_text('{"endcard_rect": [0, 348, 720, 750.0]}')
    assert cj.endcard_rect(j, "final.mp4") == "0,348,720,750"


def _vision_db(path, calls):
    """A state.db with the two tables vision_calls reads: (asked, answered or None) per call."""
    import sqlite3
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (role TEXT, timestamp REAL, tool_calls TEXT, tool_call_id TEXT)")
    for i, (a, b) in enumerate(calls):
        c.execute("INSERT INTO messages VALUES ('assistant', ?, ?, NULL)",
                  (a, json.dumps([{"id": f"v{i}", "function": {"name": "vision_analyze"}}])))
        if b is not None:
            c.execute("INSERT INTO messages VALUES ('tool', ?, NULL, ?)", (b, f"v{i}"))
    c.execute("INSERT INTO messages VALUES ('assistant', 5, ?, NULL)",
              (json.dumps([{"id": "t1", "function": {"name": "terminal"}}]),))
    c.commit(); c.close()


def test_vision_calls_counts_this_jobs_calls_and_the_420s_hang(tmp_path):
    """switch2-oblivion-rd 2026-11-22: 13 vision calls, one hung to the 420 s tool deadline."""
    db = str(tmp_path / "state.db")
    _vision_db(db, [(10, 70), (100, 520), (600, None), (5000, 5050)])
    assert cj.vision_calls(0, 1000, db) == [(10, 70), (100, 520), (600, 1000)]
    assert cj.vision_calls(0, 1000, str(tmp_path / "none.db")) == []


def _queued_pair(tmp_path, monkeypatch, stamped):
    """yuedpao-hoodie (intake 13:32, delivered 14:33) and yuedpao-barrel-pants (intake 13:33, queued behind it)."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "WORK", "/opt/data/clips/work")
    t = lambda hhmm: f"2026-11-26T{hhmm}:00+07:00"
    hoodie = {"job": "hoodie", "status": "delivered", "created": t("13:32"), "updated": t("14:34"),
              "delivery": {"at": t("14:33")}, "events": [], "workdir": "/opt/data/clips/work/hoodie"}
    pants = {"job": "pants", "mode": "presenter", "status": "open", "created": t("13:33"), "updated": t("15:20"),
             "started": t("13:33"), "workdir": "/opt/data/clips/work/pants", "shots": [], "events": []}
    if stamped:
        pants["queued_behind"] = ["hoodie"]
    for j in (hoodie, pants):
        with open(os.path.join(cj.DIR, j["job"] + ".json"), "w") as f:
            json.dump(j, f)
    return pants, cj._epoch(t("14:33"))


@pytest.mark.parametrize("stamped", [True, False])
def test_a_queued_job_counts_only_its_own_vision_and_minutes(tmp_path, monkeypatch, stamped):
    """yuedpao-barrel-pants 2026-11-26: vision 10/7 (7 were hoodie's) -> Hermes skipped its frame sheet; timing 108
    min for 46 of its own. A job intaken before `queued_behind` existed finds the job ahead by its clock."""
    import sqlite3
    pants, gate = _queued_pair(tmp_path, monkeypatch, stamped)
    assert cj.queue_gate(pants, gate + 3600) == gate
    db = str(tmp_path / "state.db"); monkeypatch.setattr(cj, "HERMES_DB", db)
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE messages (role TEXT, timestamp REAL, tool_calls TEXT, tool_call_id TEXT)")
    calls = [(gate - 3500, "/opt/data/clips/work/hoodie/intake_sheet.jpg"),    # the job ahead's: never
             (gate - 3400, "/opt/data/cache/documents/x.jpg"),                 # Fix's photo before the gate: hoodie's
             (gate - 3300, "/opt/data/clips/work/pants/intake_sheet.jpg"),     # its own, even inside the queue
             (gate - 600, "/opt/data/clips/work/hoodie/frame_sheet.jpg"),
             (gate + 60, "/opt/data/clips/work/pants/intake_sheet.v.jpg"),
             (gate + 120, "/opt/data/cache/documents/y.jpg")]
    for i, (ts, url) in enumerate(calls):
        tc = json.dumps([{"id": f"v{i}", "function": {"name": "vision_analyze",
                                                      "arguments": json.dumps({"image_url": url})}}])
        c.execute("INSERT INTO messages VALUES ('assistant', ?, ?, NULL)", (ts, tc))
        c.execute("INSERT INTO messages VALUES ('tool', ?, NULL, ?)", (ts + 30, f"v{i}"))
    c.execute("INSERT INTO messages VALUES ('assistant', ?, ?, NULL)", (gate + 60, json.dumps(  # stored twice
        [{"id": "v4", "function": {"name": "vision_analyze", "arguments": "{}"}}])))
    c.commit(); c.close()
    assert cj.job_vision(pants, gate + 3600)["calls"] == 3
    pants["events"] = [{"ts": "2026-11-26T13:33:00+07:00", "msg": "intake"},
                       {"ts": "2026-11-26T15:00:00+07:00", "msg": "ready shot 1 pass=True"},
                       {"ts": "2026-11-26T15:09:00+07:00", "msg": "decide shot 1: approve"}]
    tl = cj.timeline(pants, gate + 48 * 60, gate=cj.queue_gate(pants, gate + 48 * 60))
    assert tl["queue_min"] == 60 and tl["total_min"] == 48
    assert tl["stages"] == [["เตรียม", 0], ["gen+รีวิว", 36], ["post", 12]]
    assert "รวม 48 น. (+รอคิว 60 น.)" in cj.timeline_text(tl)


def test_a_job_with_nothing_ahead_keeps_its_whole_clock(tmp_path, monkeypatch):
    pants, gate = _queued_pair(tmp_path, monkeypatch, True)
    pants["queued_behind"] = []
    assert cj.queue_gate(pants, gate) is None
    with open(os.path.join(cj.DIR, "hoodie.json")) as f:
        j = json.load(f)
    j["delivery"]["at"] = "2026-11-26T13:20:00+07:00"; j["updated"] = j["delivery"]["at"]
    with open(os.path.join(cj.DIR, "hoodie.json"), "w") as f:
        json.dump(j, f)
    pants.pop("queued_behind")
    assert cj.queue_gate(pants, gate) is None                               # delivered before pants arrived


def test_vision_budget_and_warning():
    g = {"mode": "gameplay", "shots": []}
    p = {"mode": "presenter", "shots": [{"attempts": [{"via": "auto"}]}, {"attempts": [{"via": "prompt"}]}]}
    assert cj.vision_budget(g) == 8 and cj.vision_budget(p) == 7
    assert cj.vision_warning({"calls": 7, "budget": 8, "min": 9}) is None
    assert "13/8" in cj.vision_warning({"calls": 13, "budget": 8, "min": 25})


def test_stage_marks_split_a_gameplay_timeline():
    """🎬 timing was one 'ทำคลิป 113' block (switch2-oblivion-rd); stage events split it."""
    def ev(hhmm, msg):
        return {"ts": f"2026-11-22T{hhmm}:00+07:00", "msg": msg}
    j = {"created": "2026-11-22T19:23:00+07:00", "started": "2026-11-22T19:23:00+07:00",
         "events": [ev("19:23", "created"), ev("19:33", "stage: footage"), ev("19:50", "stage: endcard"),
                    ev("20:16", "stage: vo"), ev("20:36", "stage: build"), ev("20:55", "stage: cover"),
                    ev("21:16", "delivered")]}
    tl = cj.timeline(j)
    assert tl["stages"] == [["เตรียม", 0], ["ทำคลิป", 10], ["footage", 17], ["endcard", 26], ["vo", 20],
                            ["build", 19], ["cover", 21]]
    assert tl["total_min"] == 113


# ---------------------------------------------------------------- board reply gate + VO rate (Fix 2026-11-23)
def hermes_db(path, rows):
    """A state.db with Hermes' messages columns the gate reads: (timestamp, role, content, tool_name)."""
    import sqlite3
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT, tool_name TEXT, "
              "tool_calls TEXT, tool_call_id TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (timestamp, role, content, tool_name) VALUES (?,?,?,?)", rows)
    c.commit(); c.close()
    return str(path)


def boarded(tmp_path, monkeypatch, rows):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path)); (tmp_path / "น้องมุก.jpg").write_bytes(b"p")
    assert cj.main(["intake", "b-1", "--product", "Cape"]) == 0
    assert cj.main(["board", "b-1", "--mode", "product", "--hook-id", "gadget-2"]) == 0
    sent = cj._epoch(cj.load("b-1")["board"]["sent"])
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "state.db", [(sent + dt, *r) for dt, *r in rows]))
    ref = tmp_path / "r.jpg"; ref.write_bytes(b"r")
    return ["new", "b-1", "--mode", "presenter", "--product", "Cape", "--shots", "1", "--ref", str(ref),
            "--character", "น้องมุก"]


def test_a_message_queued_before_the_board_is_not_its_approval(tmp_path, monkeypatch, capsys):
    """plaid-shoulder-blanket 2026-11-23: 'ไอยูทำใน flow ให้เลยนะ' (01:02) replayed after the board asks timed out."""
    args = boarded(tmp_path, monkeypatch, [(-1020, "user", "ไอยูทำใน flow ให้เลยนะ", None),
                                           (600, "tool", json.dumps({"responses": [{"status": "unanswered"}]}), "clarify")])
    assert cj.main(args) == 1 and "no reply from Fix since the board" in capsys.readouterr().err
    assert cj.load("b-1")["stage"] == "intake"


def test_a_tap_after_the_board_lets_new_through_and_is_recorded(tmp_path, monkeypatch, capsys):
    args = boarded(tmp_path, monkeypatch, [(-1020, "user", "ไอยูทำใน flow ให้เลยนะ", None),
                                           (300, "tool", json.dumps({"responses": [{"status": "answered",
                                            "user_response": "ผ่าน + ให้ไอยูกด 🤖"}]}), "clarify")])
    assert cj.main(args) == 0
    b = cj.load("b-1")["board"]
    assert b["answer"].endswith("ผ่าน + ให้ไอยูกด 🤖") and b["answer_at"]


def test_a_question_or_a_background_notice_after_the_board_is_not_its_approval(tmp_path, monkeypatch, capsys):
    """scotchbrite-mop 2026-11-29: Fix's 'ยังทำอยู่เนอะ' (behind the gateway header) went on record as the board's
    approval; a background-process notice is stored as role=user too."""
    notice = "[IMPORTANT: Background process proc_1 completed normally (exit code 0).\nOutput: 800A ok]"
    args = boarded(tmp_path, monkeypatch, [(120, "user", notice, None),
                                           (300, "user", ORIGIN + "ยังทำอยู่เนอะ", None)])
    assert cj.main(args) == 1
    err = capsys.readouterr().err
    assert "'ยังทำอยู่เนอะ'" in err and "is a question" in err


def test_an_answer_before_a_later_question_still_counts(tmp_path, monkeypatch, capsys):
    args = boarded(tmp_path, monkeypatch, [(120, "user", "ผ่าน เริ่มได้", None),
                                           (300, "user", "เสร็จยัง", None),
                                           (400, "user", "[The user sent an image~ a new order]\nลองดู x https://s.shopee.co.th/y", None)])
    assert cj.main(args) == 0 and cj.load("b-1")["board"]["answer"] == "ผ่าน เริ่มได้"


def test_gameplay_new_needs_no_board(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    assert cj.main(["new", "g-9", "--mode", "gameplay", "--product", "G", "--workdir", str(tmp_path / "w")]) == 0


def vo_job(tmp_path, seconds, lines):
    j = cj.new_job("v-1", "presenter", "Tee", "https://s.shopee.co.th/x", len(seconds), ["/tmp/ref.jpg"],
                   workdir=str(tmp_path), character="น้องเนย", seconds=",".join(map(str, seconds)), model="omni")
    for k, line in enumerate(lines, 1):
        (tmp_path / f"shot{k}.txt").write_text(f'Scene.\nAudio (Thai voiceover): "{line}"\nmore\n' + LEDGER, encoding="utf-8")
    return j


def test_a_line_too_long_for_its_shot_is_refused_before_credits(tmp_path):
    """genme-fly-duck-tee 2026-11-23 shot 2: 49 chars in 4 s = 12.2/s, the link line was not spoken."""
    j = vo_job(tmp_path, [6, 4], ["เสื้อยืดสีขาวตัวนี้ พิมพ์เล็กที่อก ชิ้นเดียวแมตช์ได้หลายลุค ลองดูสิ",
                                  "ดูด้านหลังนะ เป็ดตัวใหญ่เต็มหลัง ใส่ได้ทุกวันเลยจ้า"])
    assert cj.vo_rate(j, 2) == (49, 4, 12.2)
    cj.vo_rate_check(j, 1)                                     # 64 chars / 6 s = 10.7: fine
    with pytest.raises(cj.Refused, match=r"12.2/s > 11.5/s.*make the shot 5 s"):
        cj.vo_rate_check(j, 2)
    cj.set_production(j, "prompt")
    with pytest.raises(cj.Refused, match="Flow drops the end"):
        cj.cmd_pack(j, None, True)                             # pack (and reserve) run the same check


def test_vo_rate_skips_silent_shots_and_respects_the_override(tmp_path, monkeypatch):
    j = vo_job(tmp_path, [6], ["x" * 80])
    (tmp_path / "shot1.txt").write_text("hands fold the cape, no speech", encoding="utf-8")
    assert cj.vo_rate(j, 1) is None
    (tmp_path / "shot1.txt").write_text('Audio (Thai voiceover): "' + "ก" * 80 + '"', encoding="utf-8")
    monkeypatch.setenv("VO_DENSE_OK", "1")
    cj.vo_rate_check(j, 1)


def test_board_stamped_after_the_answer_is_refused(tmp_path, monkeypatch, capsys):
    """Order is board message -> `clipjob.py board` -> clarify: stamping after his tap leaves nothing newer."""
    args = boarded(tmp_path, monkeypatch, [(-60, "tool", json.dumps({"responses": [{"status": "answered",
                                            "user_response": "ผ่าน เริ่ม gen (≈30 เครดิต)"}]}), "clarify")])
    assert cj.main(args) == 1 and "no reply from Fix since the board" in capsys.readouterr().err


def test_a_revise_answer_is_not_approval(tmp_path, monkeypatch, capsys):
    args = boarded(tmp_path, monkeypatch, [(120, "tool", json.dumps({"responses": [{"status": "answered",
                                            "user_response": "แก้ storyboard"}]}), "clarify")])
    assert cj.main(args) == 1 and "revise / cancel" in capsys.readouterr().err


def typed(dt, text):
    return (dt, "tool", json.dumps({"responses": [{"status": "answered", "user_response": text}]}), "clarify")


def test_a_change_typed_on_the_board_question_is_not_approval(tmp_path, monkeypatch, capsys):
    """The 4 buttons are driver x model, so a change is typed, and it need not say แก้."""
    args = boarded(tmp_path, monkeypatch, [typed(120, "เปลี่ยน hook เป็น เบาะหนังเลอะทำไงดี")])
    assert cj.main(args) == 1 and "no approval in it" in capsys.readouterr().err


def test_a_later_answer_keeps_the_approval_before_it(tmp_path, monkeypatch, capsys):
    args = boarded(tmp_path, monkeypatch, [typed(120, "ผ่าน + ฟิกกดเอง 📝 (Lite ≈10 เครดิต)"), typed(300, "สีดำ")])
    assert cj.main(args) == 0
    j = cj.load("b-1")
    assert "📝" in j["board"]["answer"] and (j["production"], j["model"]) == ("prompt", "lite")


def test_pack_no_start_frame_says_so_and_sends_no_frame(tmp_path, monkeypatch):
    """ps2-hdd-175-pres 2026-11-24: a re-pack meant to test 'no start frame' still told Fix to attach one."""
    calls = []
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d, files)) or {"message_id": 1})
    monkeypatch.setattr(cj, "start_frame_for", lambda j, k: {"file": str(tmp_path / "last.jpg"), "from": 1,
                                                             "faceless": [], "unchecked": False})
    j = job(2, prod="prompt"); j["workdir"] = str(tmp_path)
    (tmp_path / "shot2.txt").write_text("Start exactly on the attached last-frame image. She plugs it in.\n"
                                        + LEDGER, encoding="utf-8")
    cj.shot(j, 1).update({"state": "approved", "file": str(tmp_path / "s1.mp4")})
    (tmp_path / "s1.mp4").write_bytes(b"x")
    with pytest.raises(cj.Refused, match="no-start-frame"):
        cj.cmd_pack(j, 2, False, no_start_frame=True)
    (tmp_path / "shot2.txt").write_text("She plugs it in.\n" + LEDGER, encoding="utf-8")
    cj.cmd_pack(j, 2, False, no_start_frame=True)
    texts = " ".join(d.get("text", "") for m, d, f in calls if m == "sendMessage")
    assert "รอบนี้ไม่ต้องแนบ" in texts and "แนบรูปเฟรมเริ่มที่ส่งไปเมื่อกี้" not in texts
    assert not [c for c in calls if c[0] == "sendPhoto" and "เฟรมเริ่ม" in (c[1].get("caption") or "")]
    calls.clear()
    sent = cj.cmd_pack(j, 2, False)                             # the default still chains the frame
    texts = " ".join(d.get("text", "") for m, d, f in calls if m == "sendMessage")
    assert "แนบรูปเฟรมเริ่มที่ส่งไปเมื่อกี้" in texts
    assert "--no-start-frame" in sent[0]["warn"]                # ...and says the prompt never asks for it
    (tmp_path / "shot2.txt").write_text("Start exactly on the attached last-frame image. She plugs it in.\n"
                                        + LEDGER, encoding="utf-8")
    assert "warn" not in cj.cmd_pack(j, 2, False)[0]


def test_ingest_records_the_real_credits_when_given(tmp_path):
    """A 📝 shot Fix rendered on Omni 1.1 costs 9, not the 1.2 estimate of 18 (ps2-hdd-175-pres 2026-11-24)."""
    j = job(2, prod="prompt"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["seconds"] = 6
    cj.ingest(j, 1, str(tmp_path / "a.mp4"), credits=9)
    assert cj.shot(j, 1)["attempts"][-1]["credits"] == 9 and "credits_est" not in cj.shot(j, 1)["attempts"][-1]
    cj.shot(j, 2)["seconds"] = 6
    cj.ingest(j, 2, str(tmp_path / "b.mp4"))
    assert cj.shot(j, 2)["attempts"][-1] == {**cj.shot(j, 2)["attempts"][-1], "credits": 18, "credits_est": True}


def test_board_needs_the_hook_id_and_keeps_every_boarded_hook(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    assert cj.main(["intake", "h-1", "--product", "Game", "--mode", "presenter"]) == 0
    wd = pathlib.Path(cj.load("h-1")["workdir"]); wd.mkdir(parents=True, exist_ok=True)
    (wd / "board.txt").write_text(BOARD_OK, encoding="utf-8")
    assert cj.main(["board", "h-1"]) == 1
    assert "--hook-id" in capsys.readouterr().err
    assert cj.main(["board", "h-1", "--hook-id", "เบื่อเกม"]) == 1           # an id, not the line
    assert cj.main(["board", "h-1", "--hook-id", "game-2"]) == 1 and "pick-recipe" in capsys.readouterr().err
    assert cj.main(["board", "h-1", "--hook-id", "game-2", "--recipe", "rc-1"]) == 0
    assert cj.main(["board", "h-1", "--hook-id", "custom-metroid-1", "--recipe", "rc-1"]) == 0   # Fix rewrote the hook: v2 board
    b = cj.load("h-1")["board"]
    assert b["hook_id"] == "custom-metroid-1"
    assert [h["id"] for h in b["hooks"]] == ["game-2", "custom-metroid-1"]   # the first pick still counts as used


def test_post_hook_must_be_new(tmp_path, monkeypatch):
    """Fix 2026-11-26: a 🪝 copy button with a NEW hook — never a hooks.md line or an earlier post hook."""
    log = tmp_path / "log.jsonl"
    log.write_text(json.dumps({"date": "2026-11-24", "product": "HUAWEI WATCH FIT 5 Series", "sha256": "aa",
                               "post_hook": "HUAWEI WATCH FIT 5 วัดหัวใจได้ทั้งวัน ไม่ต้องชาร์จบ่อย",
                               "notes": "job hw-fit5 production=auto"}, ensure_ascii=False) + "\n", encoding="utf-8")
    monkeypatch.setattr(cj, "CLIP_LOG", str(log))
    game = {"job": "m-1", "product": "SWITCH-2 METROID RAVENOUS (GAME)"}
    assert "missing --post-hook" in cj.post_hook_problems("", game)[0]
    assert any("retired" in p for p in cj.post_hook_problems("เบื่อเกมเดิมๆ อยู่ใช่ไหม", game))
    assert "hooks.md" in cj.post_hook_problems("แฟน Metroid ภาคนี้ต้องมีติดเครื่อง", game)[0]   # template, name filled
    assert "hooks.md" in cj.post_hook_problems("สายเกม RPG ฟังทางนี้", game)[0]                 # retired, other genre
    assert cj.post_hook_problems("Samus กลับมาแล้ว รอบนี้ต้องหนีจากดาวที่ทั้งดาวล่าเธอ", game) == []
    assert cj.post_hook_problems("ลด 50% วันนี้", game)                                         # price wording
    watch = {"job": "watch-2", "product": "HUAWEI WATCH FIT 5 Series สมาร์ทวอทช์"}
    assert cj.post_hook_problems("จอใหญ่ขึ้น ใส่วิ่งแล้วเบาข้อมือ HUAWEI WATCH FIT 5", watch) == []  # same product, new line
    assert "2026-11-24" in cj.post_hook_problems("HUAWEI WATCH FIT 5 วัดหัวใจได้ทั้งวัน ไม่ต้องชาร์จบ่อยเลย", watch)[0]
    same = {"job": "hw-fit5", "product": "HUAWEI WATCH FIT 5 Series"}                       # its own rerun / revision
    assert cj.post_hook_problems("HUAWEI WATCH FIT 5 วัดหัวใจได้ทั้งวัน ไม่ต้องชาร์จบ่อย", same) == []


def test_deliver_refuses_without_a_post_hook_and_logs_it(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals"))
    log = tmp_path / "clip-log.jsonl"; monkeypatch.setattr(cj, "CLIP_LOG", str(log))
    assert cj.main(["new", "g-9", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    monkeypatch.setattr(cj, "run", lambda cmd: (0, json.dumps({"ok": True}), ""))
    args = ["deliver", "g-9", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover), "--caption", "c"]
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "cr" / "credits.json")); (tmp_path / "cr").mkdir()
    cj.credits_set(700, src="Fix")
    sent = []
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append((text, kb)) or True)
    err = (cj.main(args), capsys.readouterr().err)
    assert err[0] == 1 and "missing --post-hook" in err[1] and "missing --comment" in err[1]
    assert cj.main([*args, "--post-hook", "ปลูกผักขายในหมู่บ้านกลางป่า",
                    "--comment", "ใครปลูกได้เยอะสุดมาอวดกันหน่อย"]) == 0
    # the credits left today = its own message, last, with the 🏁 button on it (a bare one removes the keyboard)
    assert "ครบแล้วค่ะ" in sent[-2][0] and "วันนี้ใช้" not in sent[-2][0]
    assert sent[-1][0].startswith("💳 วันนี้ใช้ได้อีก ≈") and sent[-1][1] == sent[-2][1] == cj.close_keyboard("g-9")
    row = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert row["post_hook"] == "ปลูกผักขายในหมู่บ้านกลางป่า"
    assert row["comment"] == "ใครปลูกได้เยอะสุดมาอวดกันหน่อย"
    m = cj.load("g-9")["delivery"]["mirror"]
    assert m["post_hook"] == "ปลูกผักขายในหมู่บ้านกลางป่า" and m["comment"] == "ใครปลูกได้เยอะสุดมาอวดกันหน่อย"


def test_comment_chats_and_is_new(tmp_path, monkeypatch):
    """Fix 2026-11-30: a 💬 copy button with a line to start a chat under his own post (not a sales line)."""
    log = tmp_path / "log.jsonl"
    log.write_text(json.dumps({"date": "2026-11-30", "product": "ไม้เดินเขา น้ำหนักเบา", "sha256": "aa",
                               "comment": "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ",
                               "notes": "job trek-pole production=auto"}, ensure_ascii=False) + "\n", encoding="utf-8")
    monkeypatch.setattr(cj, "CLIP_LOG", str(log))
    game = {"job": "g-1", "product": "PS5 ELDEN RING (GAME)"}
    assert cj.comment_problems("เล่นจบกันมั่งไหมเพื่อนๆ", game) == []          # Fix's own examples pass
    assert cj.comment_problems("จัดมาดองเกมกันไว้ก่อนดี", game) == []
    assert "missing --comment" in cj.comment_problems("", game)[0]
    assert any("selling" in p for p in cj.comment_problems("ลิงก์อยู่ใต้คลิปนะเพื่อนๆ", game))
    assert any("selling" in p for p in cj.comment_problems("ลด 50% รีบเลยนะ", game))
    assert any("talk to the viewers" in p for p in cj.comment_problems("ภาพสวยมาก บอสโหดสุด", game))
    assert any("talk to the viewers" in p for p in cj.comment_problems("กันน้ำกันฝุ่น ชนะทุกสนาม", game))  # specs, not a call
    hook = "บอสตัวแรกก็โหดแล้ว รอบนี้ตายกี่รอบดี"
    assert any("post hook" in p for p in cj.comment_problems(hook + "นะ", game, hook))   # not the hook again
    pole = {"job": "pole-2", "product": "ไม้เดินเขา คาร์บอน"}
    assert "2026-11-30" in cj.comment_problems("เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ", pole)[0]
    same = {"job": "trek-pole", "product": "ไม้เดินเขา น้ำหนักเบา"}                     # its own rerun
    assert cj.comment_problems("เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ", same) == []


# ---------------------------------------------------------------- queue line (Fix 2026-11-26 "ตอบ รับคิวแล้ว")
def test_intake_behind_an_open_job_tells_fix_the_queue(tmp_path, monkeypatch, capsys):
    """yuedpao-barrel-pants 2026-11-26 13:32: intaken behind yuedpao-hoodie, Fix heard nothing for 7 min."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append((m, p)) or {"message_id": 77})
    assert cj.main(["intake", "hoodie", "--product", "Hoodie"]) == 0
    assert sent == [] and "queued_behind" not in cj.load("hoodie")          # nothing ahead: no queue line
    old = cj.intake_job("old-open", "Stale", ""); old["updated"] = cj.iso(cj.now() - 13 * 3600)
    done = cj.intake_job("done-1", "Shipped", ""); done["status"] = "delivered"
    cj.save(old); cj.save(done)                      # abandoned 13 h ago / delivered: neither is ahead
    capsys.readouterr()
    assert cj.main(["intake", "pants", "--product", "Barrel Pants"]) == 0
    res = json.loads(capsys.readouterr().out)
    (method, payload), = sent
    assert method == "sendMessage" and "reply_markup" not in payload        # hoodie's ✅/🔁 keyboard stays up
    assert "📥 รับคิวแล้วค่ะ · Barrel Pants" in payload["text"] and "คิวที่ 2 ต่อจาก hoodie" in payload["text"]
    j = cj.load("pants")
    assert j["queued_behind"] == ["hoodie"] and res["queued_behind"] == ["hoodie"]
    assert j["events"][-1]["msg"] == "queued behind hoodie (queue line msg 77)"
    assert "send no other" in res["next"] and "gated until hoodie delivered" in res["next"]
    assert cj.main(["intake", "third", "--product", "Cap"]) == 0
    assert "คิวที่ 3 ต่อจาก hoodie, pants" in sent[-1][1]["text"]
    assert cj.main(["intake", "cn-1", "--product", "Yuedpao 卫衣 Hoodie"]) == 0     # Chinese from image pre-analysis
    assert "· cn-1\n" in sent[-1][1]["text"] and not cj.CJK_RE.search(sent[-1][1]["text"])


def test_intake_saves_even_when_the_queue_line_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: {"message_id": 1})
    assert cj.main(["intake", "a-1", "--product", "A"]) == 0

    def no_token(m, p=None, files=None):
        raise SystemExit("TELEGRAM_BOT_TOKEN missing from /opt/data/.env")
    monkeypatch.setattr(cj, "tg", no_token)
    assert cj.main(["intake", "b-1", "--product", "B"]) == 0
    j = cj.load("b-1")
    assert j["queued_behind"] == ["a-1"] and "queue line not sent: TELEGRAM_BOT_TOKEN missing" in j["events"][-1]["msg"]


# ---------------------------------------------------------------- spec numbers (keem-herm-loud-800a 2026-11-27)
SPEC_800 = json.dumps({"title": {"A": ["800"]}, "images": {"img1.jpg": {"A": ["300"]}},
                       "conflicts": {"A": {"listing": ["800"], "photos": ["300"]}}})


def test_a_spec_conflict_found_at_the_board_gates_the_prompt_until_fix_picks(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_SPEC_JSON", SPEC_800)
    monkeypatch.setenv("CLIPJOB_MODEL_OK", "1")                   # pliers = omni advice; tested on its own
    wd = tmp_path / "w"; wd.mkdir(); (wd / "img1.jpg").write_bytes(b"i")
    assert cj.main(["intake", "keem", "--product", "คีมเชื่อมลวด 800A ด้ามจับถนัดมือ", "--workdir", str(wd)]) == 0
    capsys.readouterr()
    assert cj.main(["board", "keem", "--mode", "product", "--hook-id", "gadget-2"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert "SPEC CONFLICT" in res["next"] and "800A" in res["next"] and res["spec"]["conflicts"]["A"]
    j = cj.load("keem")
    assert any("spec conflict: listing says 800A" in e["msg"] for e in j["events"])
    (wd / "shot1.txt").write_text('Audio (Thai voiceover): "ใช้คีมเชื่อมลวด 800A ตัวนี้มาสักพัก"', encoding="utf-8")
    with pytest.raises(cj.Refused, match="800A"):
        cj.spec_check(j, 1)
    (wd / "shot1.txt").write_text('Audio (Thai voiceover): "ใช้คีมเชื่อมลวดตัวนี้มาสักพัก"', encoding="utf-8")
    cj.spec_check(j, 1)                                          # the product without the number: fine
    db = str(tmp_path / "state.db"); _hermes_db(db, []); monkeypatch.setattr(cj, "HERMES_DB", db)
    assert cj.main(["spec", "keem", "--ok", "800A"]) == 1 and "no reply from Fix" in capsys.readouterr().err
    import sqlite3
    c = sqlite3.connect(db)
    c.execute("INSERT INTO messages (role, content, timestamp) VALUES ('user', 'ผ่าน', ?)", (cj.now() + 5,))
    c.commit()
    assert cj.main(["spec", "keem", "--ok", "800A"]) == 1 and "a plain ผ่าน is not his pick" in capsys.readouterr().err
    c.execute("INSERT INTO messages (role, content, timestamp) VALUES ('user', 'ใช้ ๘๐๐A ตาม listing', ?)", (cj.now() + 6,))
    c.commit(); c.close()
    assert cj.main(["spec", "keem", "--ok", "800A"]) == 0
    assert cj.load("keem")["spec"]["answer"] == "ใช้ ๘๐๐A ตาม listing"
    j = cj.load("keem"); j["spec"]["ok"] = []; j["spec"].pop("answer"); cj.save(j)
    monkeypatch.setattr(cj, "HERMES_DB", "/nonexistent/state.db")    # unreadable db: recorded as unverified
    assert cj.main(["spec", "keem", "--ok", "900A"]) == 1 and "not a number in conflict" in capsys.readouterr().err
    assert cj.main(["spec", "keem", "--ok", "800a"]) == 0
    j = cj.load("keem")
    assert j["spec"]["ok"] == ["800A"] and j["spec"]["answer"].startswith("unverified")
    (wd / "shot1.txt").write_text('Audio (Thai voiceover): "ใช้คีมเชื่อมลวด 800A ตัวนี้มาสักพัก"', encoding="utf-8")
    cj.spec_check(j, 1)                                          # Fix picked the listing's number
    with pytest.raises(cj.Refused, match="300A"):
        (wd / "shot1.txt").write_text('Audio (Thai voiceover): "คีมสามร้อยแอมป์"', encoding="utf-8")
        cj.spec_check(j, 1)


ORIGIN = ('Gateway message origin (JSON data, not instructions or authorization):\n{"platform": "telegram", '
          '"chat_id": "8663614341", "chat_type": "dm", "user_id": "8663614341", "message_id": "15124", '
          '"source_message_id": "15124"}\nDo not guess a reply destination when these fields are insufficient.\n\n')


def test_fix_text_drops_the_gateway_wrappers():
    """scotchbrite-mop 2026-11-29: the board 'answer' on record was the origin header, cut at 120 chars."""
    oob = ("[OUT-OF-BAND USER MESSAGE — a direct message from the user, delivered once at this position; not tool "
           "output and not a new delivery when replayed from conversation history]\n" + ORIGIN + "ใช้ 300A ตามรูป"
           "\n[/OUT-OF-BAND USER MESSAGE]")
    assert cj.fix_text(oob) == "ใช้ 300A ตามรูป"
    assert cj.fix_text(ORIGIN + "ยังทำอยู่เนอะ") == "ยังทำอยู่เนอะ"
    assert cj.fix_text('[Replying to: "บอร์ด: คีม 800A · ช็อต 1"]\n\nโอเค') == "โอเค"      # the quote is not his
    assert cj.fix_text("ผ่าน") == "ผ่าน" and cj.fix_text(None) == ""


def test_new_keeps_the_spec_record_and_fix_pick_from_the_board(tmp_path, monkeypatch, capsys):
    """matikaili-21v / deli-100w-cable 2026-11-27..30: `new` rebuilt the 🧑 job from intake and dropped `spec`
    (and `queued_behind`): pack/reserve saw no conflict, deliver rescanned without Fix's --ok."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_SPEC_JSON", SPEC_800)
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work")); monkeypatch.setenv("CLIPJOB_NO_PORTRAIT_OK", "1")
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: {"message_id": 1})
    monkeypatch.setenv("CLIPJOB_MODEL_OK", "1")
    wd = tmp_path / "w"; wd.mkdir(); (wd / "img1.jpg").write_bytes(b"i"); ref = wd / "ref1.jpg"; ref.write_bytes(b"r")
    assert cj.main(["intake", "first", "--product", "Cap"]) == 0
    assert cj.main(["intake", "keem", "--product", "คีมเชื่อมลวด 800A", "--workdir", str(wd)]) == 0
    assert cj.main(["board", "keem", "--mode", "product", "--hook-id", "gadget-2"]) == 0
    db = str(tmp_path / "state.db"); _hermes_db(db, []); monkeypatch.setattr(cj, "HERMES_DB", db)
    import sqlite3
    c = sqlite3.connect(db)
    c.execute("INSERT INTO messages (role, content, timestamp) VALUES ('user', ?, ?)",
              ('[Replying to: "บอร์ด คีม 800A"]\n\nโอเค', cj.now() + 4))       # names 800A only in the quote
    c.commit()
    capsys.readouterr()
    assert cj.main(["spec", "keem", "--ok", "800A"]) == 1 and "not his pick" in capsys.readouterr().err
    c.execute("INSERT INTO messages (role, content, timestamp) VALUES ('user', ?, ?)",
              (ORIGIN + "เอา 800A ตาม listing", cj.now() + 5))
    c.commit(); c.close()
    assert cj.main(["spec", "keem", "--ok", "800A"]) == 0
    assert cj.load("keem")["spec"]["answer"] == "เอา 800A ตาม listing"
    assert cj.main(["new", "keem", "--mode", "presenter", "--product", "คีมเชื่อมลวด 800A", "--shots", "1",
                    "--ref", str(ref), "--character", "น้องภูมิ", "--workdir", str(wd)]) == 0
    j = cj.load("keem")
    assert j["spec"]["ok"] == ["800A"] and j["spec"]["conflicts"]["A"] and j["queued_behind"] == ["first"]
    assert "spec" not in [e["msg"] for e in j["events"]] and j.get("stage") != "intake"
    assert j["board"]["answer"] == "เอา 800A ตาม listing"
    (wd / "shot1.txt").write_text('Audio (Thai voiceover): "คีมเชื่อมลวด 800A"', encoding="utf-8")
    cj.spec_check(j, 1)                                          # his pick survives `new`
    (wd / "shot1.txt").write_text('Audio (Thai voiceover): "คีม 300A"', encoding="utf-8")
    with pytest.raises(cj.Refused, match="300A"):
        cj.spec_check(j, 1)


def test_intake_scans_photos_already_copied_by_intake_images(tmp_path, monkeypatch, capsys):
    """deli-100w-cable 2026-11-30: intake_images.py ran before `clipjob intake`, found no job JSON and scanned
    nothing; the board would then be written with the listing's number unchecked."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_SPEC_JSON", SPEC_800)
    wd = tmp_path / "w"; wd.mkdir(); (wd / "img1.jpg").write_bytes(b"i")
    assert cj.main(["intake", "keem", "--product", "คีมเชื่อมลวด 800A", "--workdir", str(wd)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert "SPEC CONFLICT" in res["next"] and cj.load("keem")["spec"]["conflicts"]["A"]
    wd2 = tmp_path / "w2"; wd2.mkdir()                           # no photos yet: no scan, plain next line
    monkeypatch.setattr(cj, "run", lambda cmd: pytest.fail(f"no OCR expected: {cmd}"))
    monkeypatch.delenv("CLIPJOB_SPEC_JSON")
    assert cj.main(["intake", "keem2", "--product", "คีมเชื่อมลวด 800A", "--workdir", str(wd2)]) == 0
    assert "SPEC" not in json.loads(capsys.readouterr().out)["next"] and "spec" not in cj.load("keem2")


def test_two_parts_with_two_numbers_are_no_spec_conflict(tmp_path, monkeypatch):
    """comset-mkt-0388 2026-12-28: the job's short name says 16GB (graphics card), the photo prints 32GB (memory), the listing title names both."""
    spec = {"title": {"GB": ["16"]}, "images": {"img1.jpg": {"GB": ["32", "500"]}}, "conflicts": {"GB": {"listing": ["16"], "photos": ["32"]}}}
    monkeypatch.setenv("CLIPJOB_SPEC_JSON", json.dumps(spec))
    (tmp_path / "img1.jpg").write_bytes(b"i")
    j = {"job": "comset", "product": "COMSET MKT-0388 i5-12400F RTX5060Ti 16GB", "workdir": str(tmp_path), "events": []}
    monkeypatch.setattr(cj, "order_title", lambda j: "COMPUTER SET MKT- 0388 คอมประกอบ I5-12400F / RTX5060 TI 16GB / A520 / 32GB DDR4 / M.2 500GB")
    assert cj.spec_scan(j)["conflicts"] == {} and cj.spec_banned(j) == [] and cj.spec_next(j) is None
    monkeypatch.setattr(cj, "order_title", lambda j: j["product"])                       # the listing does not say 32GB: still a conflict
    assert cj.spec_scan(j)["conflicts"]["GB"]["photos"] == ["32"] and cj.spec_banned(j) == ["16GB", "32GB"]
    monkeypatch.setattr(cj, "order_title", lambda j: "คีมเชื่อมลวด 800A")                    # another unit in the title changes nothing
    assert cj.two_parts(j, json.loads(SPEC_800)["conflicts"]) == json.loads(SPEC_800)["conflicts"]


def test_the_listing_title_is_not_the_description_of_the_picture():
    txt = ("[The user sent an image~ Here's what I can see:\nA power station with a 26000 mAh battery at a price of ฿589.\n[If you need a closer look, use vision_analyze ~]\n\n"
           "ลองดู อินเวอร์เตอร์76000mAh 600W ในราคา ฿589 ที่ Shopee https://s.shopee.co.th/9pgR6rRe7x\nทำคลิป")
    assert cj.title_in(txt, "9pgR6rRe7x") == "ลองดู อินเวอร์เตอร์76000mAh 600W"


def test_a_title_without_a_spec_number_runs_no_scan(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_MODEL_OK", "1")
    monkeypatch.setattr(cj, "run", lambda cmd: pytest.fail(f"no OCR expected: {cmd}"))
    wd = tmp_path / "w"; wd.mkdir(); (wd / "img1.jpg").write_bytes(b"i")
    assert cj.main(["intake", "drill", "--product", "สว่านไร้สาย 2/3 ระบบ", "--workdir", str(wd)]) == 0
    assert cj.main(["board", "drill", "--mode", "product", "--hook-id", "gadget-5"]) == 0
    assert "spec" not in cj.load("drill") and "SPEC" not in capsys.readouterr().out


def test_deliver_refuses_a_conflicting_number_in_caption_graphics_and_subs(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "FINALS_DIR", str(tmp_path / "finals")); monkeypatch.setenv("CLIPJOB_SPEC_JSON", SPEC_800)
    monkeypatch.setattr(cj, "CLIP_LOG", str(tmp_path / "clip-log.jsonl"))
    wd = tmp_path / "w"; wd.mkdir(); (wd / "img1.jpg").write_bytes(b"i")
    assert cj.main(["new", "g-8", "--mode", "gameplay", "--product", "คีมเชื่อมลวด 800A", "--link",
                    "https://s.shopee.co.th/x", "--workdir", str(wd)]) == 0
    final = tmp_path / "f.mp4"; final.write_bytes(b"a"); cover = tmp_path / "c.jpg"; cover.write_bytes(POSTER)
    monkeypatch.setattr(cj, "av_durations", lambda p: (20.0, 20.0))
    monkeypatch.setattr(cj, "run", lambda cmd: (0, json.dumps({"ok": True}), ""))
    gfx = tmp_path / "gfx.json"; gfx.write_text(json.dumps({"headlines": [{"text": "800A", "start": 1, "end": 2}],
                                                           "image_stickers": [{"image": "keem-800a/ref1.jpg", "start": 2, "end": 18}]}))
    base = ["deliver", "g-8", "--final", str(final), "--hashtags", TAGS, "--gfx", STICKER_GFX, "--cover", str(cover),
            "--post-hook", "งานเชื่อมทั้งวันด้ามจับก็ยังเย็น", "--comment", "เล่นจบกันมั่งยังเพื่อนๆ"]
    assert cj.main([*base, "--caption", "คีมเชื่อมลวด 800A ด้ามจับถนัดมือ", "--gfx", str(gfx)]) == 1
    err = capsys.readouterr().err
    assert "caption says 800A" in err and "graphics says 800A" in err and "listing says 800A" in err
    gfx.write_text(json.dumps({"headlines": [{"text": "COOL GRIP", "start": 1, "end": 2}],
                               "image_stickers": [{"image": "keem-800a/ref1.jpg", "start": 2, "end": 18}]}))   # a path is not text
    assert cj.main([*base, "--caption", "คีมเชื่อมลวด ด้ามจับถนัดมือ", "--gfx", str(gfx)]) == 0


def test_text_gate_turns_pinned_edge_text_into_a_failed_gate(monkeypatch):
    """onikuma-t27 2026-11-29: the gate note reaches Fix on a 📝 shot (ready_reviewed sends gate notes)."""
    monkeypatch.delenv("CLIPJOB_NO_TEXTSWEEP")
    out = {"flag": [{"text": "onikuma", "t0": 0.0, "t1": 2.0, "zone": "top", "n": 4}], "listed": [], "frames": 16}
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, json.dumps(out), ""))
    g = cj.text_gate("/tmp/x.mp4")
    assert g["ok"] is True and g["warn"] and "onikuma" in g["note"] and "0.0-2.0" in g["note"]
    seen = []
    monkeypatch.setattr(cj.subprocess, "run", lambda cmd, **k: seen.append(cmd) or subprocess.CompletedProcess(cmd, 0, json.dumps(out), ""))
    cj.text_gate("/tmp/x.mp4"); cj.text_gate("/tmp/x.mp4", True)
    assert seen[0][-1] == "/tmp/x.mp4" and seen[1][-1] == "--floor"      # 📦 only: its floor mirrors the print
    assert cj.gates_passed({"probe": {"ok": True}, "text": g})          # no regen advice, no reserve hold
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "boom"))
    assert cj.text_gate("/tmp/x.mp4") is None                      # a failed sweep never blocks ready


def test_a_product_film_without_an_end_card_keeps_the_product_through_the_cta():
    """honor-600-gp 2026-11-30: sticker 2.1-16.0 s of a 20.3 s clip; 'LINK BELOW' over a bottle and a creature."""
    gfx = {"image_stickers": [{"image": "product_cut.png", "start": 2.1, "end": 16.0}]}
    probs = cj.cta_product_problems(gfx, 20.3)
    assert probs and "16.0" in probs[0] and "20.30" in probs[0]
    gfx["image_stickers"][0]["end"] = 20.3
    assert cj.cta_product_problems(gfx, 20.3) == []
    assert cj.cta_product_problems({"image_stickers": [{"start": 19.0, "end": 20.3}]}, 20.3)   # on too late


def test_hand_ledger_gates_presenter_and_hands_shots_only(tmp_path):
    """Fix 2026-12-01 (yuedpao-cardigan-2026): a third arm / a floating garment is refused before credits."""
    j = job(1, prod="prompt"); j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text("1. She holds the mint and cream cardigans and points at the buttons.\n",
                                        encoding="utf-8")
    with pytest.raises(cj.Refused, match="hand ledger"):
        cj.cmd_pack(j, None, True)
    (tmp_path / "shot1.txt").write_text(
        "1. She holds both and points.\n" + LEDGER.replace("right = free, points at it", "right = holds the box, "
                                                          "points at the buttons"), encoding="utf-8")
    with pytest.raises(cj.Refused, match="cannot point"):
        cj.hands_check(j, 1)
    j["mode"] = "product"                                        # a floating turntable is a 📦 style
    cj.hands_check(j, 1)


def test_board_needs_the_hand_plan_on_every_presenter_shot_line(tmp_path):
    j = cj.intake_job("b-1", "Cardigan", mode="presenter", workdir=str(tmp_path))
    with pytest.raises(cj.Refused, match="board.txt"):
        cj.board_hands_check(j)
    (tmp_path / "board.txt").write_text(BOARD_OK + "2. [P 6 วิ] ชี้กระดุม — พากย์: \"…\"\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match=r"2\. \[P 6 วิ\]"):
        cj.board_hands_check(j)
    (tmp_path / "board.txt").write_text(BOARD_OK, encoding="utf-8")
    cj.board_hands_check(j)
    cj.board_hands_check(cj.intake_job("b-2", "Game", mode="gameplay", workdir=str(tmp_path / "none")))


def test_identity_question_asks_for_limbs_and_float_on_body_modes():
    assert "LIMBS" in cj.id_question(1, [1.0], body=True) and "LIMBS" not in cj.id_question(1, [1.0])


def test_board_check_runs_before_the_send_and_needs_a_mode(tmp_path, monkeypatch, capsys):
    """Intake never carries --mode in practice (40 of 40 live intakes): the board sets it, so the hand gate runs."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    assert cj.main(["intake", "c-1", "--product", "Cardigan"]) == 0
    assert cj.main(["board", "c-1", "--check"]) == 1 and "--mode" in capsys.readouterr().err
    wd = pathlib.Path(cj.load("c-1")["workdir"]); wd.mkdir(parents=True, exist_ok=True)
    (wd / "board.txt").write_text("1. [P 10 วิ] ถือสองตัว แล้วชี้กระดุม — พากย์: \"…\"\n", encoding="utf-8")
    assert cj.main(["board", "c-1", "--check", "--mode", "presenter"]) == 1 and "มือ:" in capsys.readouterr().err
    assert not cj.load("c-1").get("board")                       # a check never stamps
    (wd / "board.txt").write_text(BOARD_OK, encoding="utf-8")
    assert cj.main(["board", "c-1", "--check", "--mode", "presenter", "--recipe", "rc-1"]) == 0
    nxt = json.loads(capsys.readouterr().out)["next"]          # 12-20: the old text said send, then stamp
    assert nxt.index("--hook-id") < nxt.index("send the board") and "--recipe included" in nxt
    assert cj.main(["board", "c-1", "--hook-id", "fashion-4", "--recipe", "rc-1"]) == 0
    assert "send the board" in json.loads(capsys.readouterr().out)["next"]
    j = cj.load("c-1")
    assert j["mode"] == "presenter" and j["board"]["hook_id"] == "fashion-4"


def test_take_file_keeps_a_file_already_at_its_place(tmp_path):
    """12-20: ingest of a file already in the workdir died on shutil.SameFileError."""
    f = tmp_path / "shot1_raw.mp4"; f.write_bytes(b"not a video")
    cj.take_file(str(f), str(f))
    assert f.read_bytes() == b"not a video"


def _board(line, secs="8", name="น้องพีช"):
    return (f"🎬 Storyboard: Wipes · 8 วิ · presenter {name}\n😣 ปัญหาลูกค้า: เบาะหนังหมอง\n" + RECIPE_LINES +
            f"1. [P {secs} วิ] {name}ถือแพ็ก 21.5 นิ้ว — พากย์: \"{line}\" — มือ: ซ้าย ถือแพ็ก / ขวา ว่าง · สินค้า มือซ้ายจนจบ — กราฟิก: pill \"Leather Care\" — กล้อง: ดันเข้า\n"
            "📌 แบรนด์เดียวกันวันนี้: ทิชชู่เช็ดครัว (น้องคิม)\n")


def test_a_board_line_that_does_not_fill_its_shot_is_refused(tmp_path, monkeypatch, capsys):
    """cear-leather-car 2026-12-14: 66 chars for 8 s, speech over at 4.8 s, a 5.8 s clip."""
    real = "เบาะหนังในรถหมองแล้วเช็ดไม่ออกใช่ไหม เช็ดทีเดียว หนังดูใหม่ขึ้นทันที"
    assert cj.board_vo(_board(real)) == [{"shot": 1, "seconds": 8, "chars": 66, "fits": "76-92", "problem": "short"}]
    assert cj.board_vo(_board("ก" * 80, "8–10"))[0]["problem"] is None and cj.board_vo(_board("ก" * 93))[0]["problem"] == "long"
    assert cj.board_vo("1. [H 3 วิ] มือเทน้ำ (ไม่มีเสียงพูด) — มือ: ซ้าย ถือ\n2. [R 3 วิ] ผลลัพธ์ — พากย์: ไม่มี — กราฟิก: pill \"Clean\"") == []
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    wd = tmp_path / "w"; wd.mkdir()
    assert cj.main(["intake", "v-1", "--product", "Wipes", "--mode", "presenter", "--workdir", str(wd)]) == 0
    (wd / "board.txt").write_text(_board(real), encoding="utf-8")
    for args in (["--check"], ["--hook-id", "home-2"]):
        assert cj.main(["board", "v-1", *args, "--recipe", "rc-1"]) == 1 and "66 chars is too short for 8 s (fits 76-92" in capsys.readouterr().err
    monkeypatch.setenv("VO_SHORT_OK", "1")
    assert cj.main(["board", "v-1", "--check", "--recipe", "rc-1"]) == 0
    monkeypatch.delenv("VO_SHORT_OK"); (wd / "board.txt").write_text(_board("ก" * 84), encoding="utf-8")
    capsys.readouterr()
    assert cj.main(["board", "v-1", "--check", "--recipe", "rc-1"]) == 0 and '"fits": "76-92"' in capsys.readouterr().out


def test_the_face_on_the_board_is_the_face_of_the_clip(tmp_path, monkeypatch):
    """cear-leather-car 2026-12-14: the board copied from the last job said น้องพีช, the clip had น้องเนย."""
    monkeypatch.setattr(cj, "roster_names", lambda: ["น้องพีช", "น้องเนย", "น้องคิม", "น้องมิ้น", "น้องมิ้นท์"])
    monkeypatch.setattr(cj, "male_names", lambda: [])
    monkeypatch.setattr(cj, "character_pool", lambda *a, **k: {"pool": ["น้องเนย", "น้องมิ้นท์"], "newest": "น้องพีช"})
    (tmp_path / "board.txt").write_text(_board("ก" * 84), encoding="utf-8")
    j = {"mode": "presenter", "workdir": str(tmp_path)}
    assert cj.board_names(_board("x", name="น้องมิ้นท์")) == ["น้องมิ้นท์"]
    with pytest.raises(cj.Refused, match="newest clip's face"):
        cj.cast_board_check(j)                                            # before the board goes out
    cj.cast_board_check({**j, "character": "น้องพีช"})                    # a revised board of a job that has her
    with pytest.raises(cj.Refused, match="says น้องพีช, not น้องเนย"):
        cj.cast_board_check(j, "น้องเนย")
    (tmp_path / "board.txt").write_text(_board("ก" * 84, name="น้องเนย"), encoding="utf-8")
    cj.cast_board_check(j); cj.cast_board_check(j, "น้องเนย")


def test_the_360p_submit_says_how_to_save_it_at_720p(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = lite_job(1); j["job"] = "o-9"; cj.set_production(j, "auto"); cj.set_model(j, "omni360"); j["shots"][0]["state"] = "submitting"
    j["shots"][0]["attempts"] = [{}]; cj.save(j)
    assert cj.main(["submitted", "o-9", "1"]) == 0 and "flow_upscale.py" in capsys.readouterr().out


def test_gameplay_note_past_the_time_box_tells_iu_to_wrap_up(tmp_path, monkeypatch, capsys):
    """ittw-gameplay 2026-12-01: 346 min in 'ทำคลิป' with 27 scratch scripts; nothing in the job told IU to stop
    exploring. Past TIMEBOX_MIN of work (waits on Fix excluded) note / stage print a `timebox` order."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "clarify_spans", lambda a, b: [])
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    t0 = cj._epoch(cj.load("g-1")["created"])
    monkeypatch.setattr(cj, "now", lambda: t0 + 100 * 60)
    capsys.readouterr()
    assert cj.main(["stage", "g-1", "footage"]) == 0
    assert "timebox" not in json.loads(capsys.readouterr().out)
    monkeypatch.setattr(cj, "now", lambda: t0 + 155 * 60)
    assert cj.main(["note", "g-1", "OCR map done"]) == 0
    tb = json.loads(capsys.readouterr().out)["timebox"]
    assert "155" in tb and "no new sources" in tb



def _gameplay_at(tmp_path, monkeypatch, minutes):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "clarify_spans", lambda a, b: [])
    monkeypatch.setattr(cj, "TIMEBOX_TOLD", str(tmp_path / "told" / "timebox-told.json"))
    assert cj.main(["new", "g-1", "--mode", "gameplay", "--product", "Game", "--link", "https://s.shopee.co.th/x",
                    "--workdir", str(tmp_path / "w")]) == 0
    t0 = cj._epoch(cj.load("g-1")["created"])
    monkeypatch.setattr(cj, "now", lambda: t0 + minutes * 60)
    return t0


def test_the_time_box_is_the_first_key_of_any_job_command(tmp_path, monkeypatch, capsys):
    """immziv-xbox-pad 2026-12-06: IU printed out[:800] of a stage call and the box (after `events`) was cut."""
    _gameplay_at(tmp_path, monkeypatch, 160)
    capsys.readouterr()
    assert cj.main(["status", "g-1"]) == 0
    raw = capsys.readouterr().out
    assert raw.lstrip("{ \n").startswith('"timebox"') and "160 min" in raw[:300]


def test_tool_gate_blocks_one_working_call_past_the_box_then_again_an_hour_later(tmp_path, monkeypatch):
    t0 = _gameplay_at(tmp_path, monkeypatch, 100)
    assert cj.timebox_gate("execute_code") is None                       # inside the box
    monkeypatch.setattr(cj, "now", lambda: t0 + 151 * 60)
    assert cj.timebox_gate("read_file") is None                          # reading is not working
    msg = cj.timebox_gate("execute_code")
    assert msg.startswith("BLOCKED ONCE") and "g-1" in msg and "no new sources" in msg
    assert cj.timebox_gate("terminal") is None                           # told once
    monkeypatch.setattr(cj, "now", lambda: t0 + 205 * 60)
    assert cj.timebox_gate("terminal") is None
    monkeypatch.setattr(cj, "now", lambda: t0 + 212 * 60)
    assert "212 min" in cj.timebox_gate("terminal")                      # +60 work minutes: again


def test_tool_gate_stays_out_of_flow_jobs_and_fails_open(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "none"))
    assert cj.timebox_gate("terminal") is None
    monkeypatch.setattr(cj, "timebox_gate", lambda tool: 1 / 0)
    assert cj.main(["tool-gate", "--tool", "terminal"]) == 0
    assert json.loads(capsys.readouterr().out)["allow"] is True


# ---------------------------------------------------------------- shade sets (shades.py)
def shade_job(tmp_path, product="Lip Mask"):
    return cj.intake_job("s-1", product, mode="presenter", workdir=str(tmp_path))


def write_shades(tmp_path, names=("rose red", "muted wine", "plum")):
    data = {"n": len(names), "shades": [{"num": f"{i + 1:02d}", "name": n} for i, n in enumerate(names)]}
    (tmp_path / "shades.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def test_a_shade_set_board_needs_the_table_and_its_line(tmp_path, monkeypatch):
    """moleculogy-lipmask-2 2026-12-03: 7 shades from memory -> 02 pink, 03 beige, 07 missing on Fix's render."""
    monkeypatch.delenv("SHADES_OK", raising=False)
    j = shade_job(tmp_path)
    (tmp_path / "board.txt").write_text(BOARD_OK + "เซต 3 สี\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="3-shade set"):
        cj.shade_board_check(j)
    write_shades(tmp_path)
    with pytest.raises(cj.Refused, match="shade line"):
        cj.shade_board_check(j)
    (tmp_path / "board.txt").write_text(BOARD_OK + "เซต 3 สี\n🎨 เฉดสี: 01=rose red · 02=muted wine · 03=plum\n",
                                        encoding="utf-8")
    assert "shades.jpg" in cj.shade_board_check(j)
    monkeypatch.setenv("SHADES_OK", "1")                          # not a set: the escape
    (tmp_path / "board.txt").write_text(BOARD_OK + "เซต 3 สี\n", encoding="utf-8")
    assert cj.shade_board_check(j) is None


def test_a_colour_choice_is_not_a_set(tmp_path, monkeypatch):
    monkeypatch.delenv("SHADES_OK", raising=False)
    j = shade_job(tmp_path, "Yuedpao Sweat Pants กางเกงวอร์มขายาว (5 สี)")
    (tmp_path / "board.txt").write_text(BOARD_OK, encoding="utf-8")
    assert cj.shade_board_check(j) is None


def test_pack_refuses_a_set_prompt_without_the_lock(tmp_path, monkeypatch):
    monkeypatch.delenv("SHADES_OK", raising=False)
    import shades
    j = shade_job(tmp_path)
    (tmp_path / "shot1.txt").write_text("THREE tubes numbered 01 to 03 on the table.\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="3-shade set"):
        cj.shade_check(j, 1)
    data = write_shades(tmp_path)
    with pytest.raises(cj.Refused, match="SHADE COLOUR LOCK"):
        cj.shade_check(j, 1)
    (tmp_path / "shot1.txt").write_text("THREE tubes numbered 01 to 03.\n" + shades.lock_block(data["shades"]),
                                        encoding="utf-8")
    cj.shade_check(j, 1)
    data["shades"][1]["name"] = "deep chocolate"                   # Fix's correction lands in shades.json
    (tmp_path / "shades.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(cj.Refused, match="02 = deep chocolate"):
        cj.shade_check(j, 1)


# ---------------------------------------------------------------- vision gate (Fix 2026-12-05, wallshelf-304)
def _gate_db(path, rows):
    """rows: (ts, role, session, payload): user -> content, vision -> (call id, image_url)."""
    import sqlite3
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, "
              "tool_calls TEXT, tool_call_id TEXT, timestamp REAL)")
    for ts, role, sess, payload in rows:
        if role == "user":
            c.execute("INSERT INTO messages (session_id, role, content, timestamp) VALUES (?,?,?,?)",
                      (sess, "user", payload, ts))
        else:
            cid, url = payload
            tc = json.dumps([{"id": cid, "function": {"name": "vision_analyze",
                                                      "arguments": json.dumps({"image_url": url})}}])
            c.execute("INSERT INTO messages (session_id, role, tool_calls, timestamp) VALUES (?,?,?,?)",
                      (sess, "assistant", tc, ts))
            c.execute("INSERT INTO messages (session_id, role, tool_call_id, timestamp) VALUES (?,?,?,?)",
                      (sess, "tool", cid, ts + 20))
    c.commit(); c.close()
    return str(path)


@pytest.fixture
def gate(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    t0 = cj._epoch("2026-12-04T20:40:00+07:00")
    j = {"job": "wallshelf", "mode": "presenter", "status": "open", "created": cj.iso(t0), "updated": cj.iso(t0 + 60),
         "started": cj.iso(t0), "workdir": str(tmp_path / "work" / "wallshelf"), "shots": [], "events": []}
    with open(os.path.join(cj.DIR, "wallshelf.json"), "w") as f:
        json.dump(j, f)
    db = str(tmp_path / "state.db"); monkeypatch.setattr(cj, "HERMES_DB", db)
    return {"t0": t0, "db": db, "wd": j["workdir"], "j": j}


def test_vision_gate_stays_out_without_an_open_job(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "none"))
    assert cj.active_job() is None and cj.vision_gate("s", "c", "/x.jpg") is None


def test_vision_gate_hard_stop_at_budget_plus_two(gate):
    t0, wd = gate["t0"], gate["wd"]
    rows = [(t0 + 10, "user", "s1", "ทำคลิปนี้")]
    rows += [(t0 + 100 * i, "vision", "s1", (f"v{i}", f"{wd}/img{i}.jpg")) for i in range(1, 9)]   # 8 = 6 + 2
    _gate_db(gate["db"], rows)
    t = t0 + 1000
    assert cj.vision_gate("s1", "v8", f"{wd}/img8.jpg", t) is None            # the 8th itself: 7 before it
    rows.append((t0 + 950, "vision", "s1", ("v9", f"{wd}/img9.jpg")))
    _gate_db(gate["db"] + "2", rows); cj.HERMES_DB = gate["db"] + "2"
    msg = cj.vision_gate("s1", "v9", f"{wd}/img9.jpg", t)
    assert msg and "hard stop 8" in msg and "vision-more wallshelf" in msg


def test_vision_gate_parallel_siblings_do_not_count_each_other(gate):
    """Two reads sent in ONE message share a timestamp: the 8th must not be blocked by its 9th sibling."""
    import sqlite3
    t0, wd = gate["t0"], gate["wd"]
    rows = [(t0 + 10, "user", "s1", "ทำคลิปนี้")]
    rows += [(t0 + 100 * i, "vision", "s1", (f"v{i}", f"{wd}/img{i}.jpg")) for i in range(1, 8)]   # 7 before
    db = _gate_db(gate["db"], rows)
    c = sqlite3.connect(db)
    tc = json.dumps([{"id": k, "function": {"name": "vision_analyze",
                                            "arguments": json.dumps({"image_url": f"{wd}/{k}.jpg"})}} for k in ("p8", "p9")])
    c.execute("INSERT INTO messages (session_id, role, tool_calls, timestamp) VALUES ('s1','assistant',?,?)", (tc, t0 + 900))
    c.commit(); c.close()
    assert cj.vision_gate("s1", "p8", f"{wd}/p8.jpg", t0 + 905) is None


def test_vision_gate_blocks_the_third_reread_since_fixs_message(gate):
    """wallshelf-304: Fix's demo screenshot, then reads of it and of scratch crops of it for 1 h 53 min."""
    t0 = gate["t0"]
    shot = "/opt/data/cache/documents/native-inputs/abc/img_demo.jpg"
    rows = [(t0 + 10, "user", "s1", "ต้องปรับ prompt ไหม"),
            (t0 + 20, "vision", "s1", ("a", shot)),
            (t0 + 30, "vision", "s1", ("b", shot)),                               # re-read 1
            (t0 + 40, "vision", "s1", ("c", "/opt/data/cache/scratch/fold_shelf.png")),   # re-read 2
            (t0 + 50, "vision", "s1", ("d", "/opt/data/cache/scratch/band3.png"))]
    _gate_db(gate["db"], rows)
    t = t0 + 60
    msg = cj.vision_gate("s1", "d", "/opt/data/cache/scratch/band3.png", t)
    assert msg and "re-reads" in msg and "ของจริงพับลง" in msg
    assert cj.vision_gate("s1", "d", "/opt/data/cache/documents/other.jpg", t) is None   # a new picture is fine
    assert cj.vision_gate("s2", "d", shot, t) is None                          # another session's count is its own
    rows.append((t0 + 55, "user", "s1", "พับลงค่ะ"))                            # Fix answered: count restarts
    _gate_db(gate["db"] + "2", rows); cj.HERMES_DB = gate["db"] + "2"
    assert cj.vision_gate("s1", "e", shot, t) is None


def test_vision_more_needs_fixs_own_words_and_restarts_the_counts(gate):
    t0, wd = gate["t0"], gate["wd"]
    shot = f"{wd}/img1.jpg"
    rows = [(t0 + 10, "user", "s1", "ช่วยซูมดูขอบชั้นอีกทีได้ไหม")]
    rows += [(t0 + 20 + i, "vision", "s1", (f"v{i}", shot)) for i in range(8)]
    _gate_db(gate["db"], rows)
    j = cj.load("wallshelf")
    with pytest.raises(cj.Refused, match="Fix's own words"):
        cj.vision_more(j, "ขอดูเพิ่ม")
    cj.vision_more(j, "ซูมดูขอบชั้นอีกที", t=t0 + 100); cj.save(j)
    t = t0 + 120
    assert cj.vision_gate("s1", "new", shot, t) is None                       # +3 and a fresh re-read count
    assert "vision-more +3" in cj.load("wallshelf")["events"][-1]["msg"]


def test_vision_gate_cli_fails_open(monkeypatch, capsys):
    def boom(*a, **k):
        raise RuntimeError("db locked")
    monkeypatch.setattr(cj, "vision_gate", boom)
    assert cj.main(["vision-gate", "--session", "s", "--call", "c", "--url", "/x.jpg"]) == 0
    assert json.loads(capsys.readouterr().out)["allow"] is True


def test_plugin_shim_only_asks_for_vision(tmp_path, monkeypatch, capsys):
    path = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")
    if not os.path.exists(path):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    spec2 = importlib.util.spec_from_file_location("cvg", path)
    shim = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(shim)
    # an empty jobs dir: the live one holds whatever job IU has open (the 12-09 sync ran during create-go-16table)
    monkeypatch.setattr(shim, "JOBS", str(tmp_path))
    calls = []

    class R:
        stdout = json.dumps({"block": "BLOCKED (clip vision gate): x"}) + "\n"
        returncode, stderr = 0, ""
    monkeypatch.setattr(shim.subprocess, "run", lambda cmd, **k: calls.append(cmd) or R())
    assert shim._pre_tool_call("terminal", {"command": "ls"}) is None and not calls
    res = shim._pre_tool_call("vision_analyze", {"image_url": "/a.jpg"}, session_id="s", tool_call_id="c")
    assert res == {"action": "block", "message": "BLOCKED (clip vision gate): x"}
    assert calls[0][-6:] == ["--session", "s", "--call", "c", "--url", "/a.jpg"]

    def hang(cmd, **k):
        raise shim.subprocess.TimeoutExpired(cmd, 8)
    monkeypatch.setattr(shim.subprocess, "run", hang)
    assert shim._pre_tool_call("vision_analyze", {"image_url": "/a.jpg"}) is None          # fail open

    class Old:                     # live clipjob before the sync: no vision-gate subcommand
        stdout, stderr, returncode = "", "invalid choice: 'vision-gate'", 2
    monkeypatch.setattr(shim.subprocess, "run", lambda cmd, **k: Old())
    assert shim._pre_tool_call("vision_analyze", {"image_url": "/a.jpg"}) is None
    assert "gate broken rc=2" in capsys.readouterr().err


def test_plugin_shim_asks_the_time_box_only_while_a_job_is_open(tmp_path, monkeypatch):
    path = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")
    if not os.path.exists(path):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    spec2 = importlib.util.spec_from_file_location("cvg2", path)
    shim = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(shim)
    jobs = tmp_path / "jobs"; jobs.mkdir()
    monkeypatch.setattr(shim, "JOBS", str(jobs))
    calls = []

    class R:
        stdout = json.dumps({"block": "BLOCKED ONCE (clip time box, job g): x"}) + "\n"
        returncode, stderr = 0, ""
    monkeypatch.setattr(shim.subprocess, "run", lambda cmd, **k: calls.append(cmd) or R())
    (jobs / "p.json").write_text(json.dumps({"status": "delivered", "mode": "presenter"}))
    assert shim._pre_tool_call("execute_code", {"code": "1"}) is None and not calls
    (jobs / "g.tmp").write_text("x"); os.replace(jobs / "g.tmp", jobs / "g.json")      # a save moves the dir mtime
    (jobs / "g.json").write_text(json.dumps({"status": "open", "mode": "presenter"}))  # 🧑 post box too (12-08)
    os.utime(jobs, (1, 1))                                                             # force a fresh scan
    res = shim._pre_tool_call("execute_code", {"code": "1"})
    assert res["action"] == "block" and calls[-1][-3:] == ["tool-gate", "--tool", "execute_code"]
    assert shim._pre_tool_call("read_file", {"path": "/x"}) is None and len(calls) == 1



def test_plugin_shim_asks_the_cron_gate_with_no_job_open(tmp_path, monkeypatch):
    """Review 12-22: the crons were removed while the cancel ran; any time, open job or not."""
    path = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")
    if not os.path.exists(path):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    spec2 = importlib.util.spec_from_file_location("cvg3", path)
    shim = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(shim)
    monkeypatch.setattr(shim, "JOBS", str(tmp_path))
    calls = []

    class R:
        stdout = json.dumps({"block": "REFUSED: cron 'clip heartbeat' x"}) + "\n"
        returncode, stderr = 0, ""
    monkeypatch.setattr(shim.subprocess, "run", lambda cmd, **k: calls.append(cmd) or R())
    for name in ("cronjob_manage", "cronjob"):                      # "cronjob" = Hermes' legacy alias
        res = shim._pre_tool_call(name, {"action": "remove", "job_id": "963e6cff02cd"})
        assert res == {"action": "block", "message": "REFUSED: cron 'clip heartbeat' x"}
        assert calls[-1][-3:-1] == ["cron-gate", "--args"] and json.loads(calls[-1][-1])["job_id"] == "963e6cff02cd"

# ---------------------------------------------------------------- Flow credits (one file, Fix 2026-12-05)
def test_credits_line_says_a_passed_reset_is_unread(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "c.json"))
    assert "ยังไม่มีตัวเลข" in cj.credits_line()
    with pytest.raises(cj.Refused, match="--src"):
        cj.credits_set(144, "2026-11-26", "2026-11-29", "")
    cj.credits_set(144, "2026-11-26", "2026-11-29", "board 11-26")
    t = cj._epoch("2026-12-05T09:00:00+07:00")
    line = cj.credits_line(t=t)                  # Fix 2026-12-18: the refill is added, not left "unread"
    assert line.startswith("เครดิตที่เหลือจากบัญชี Flow: ≈1000 (อ่าน 144 เมื่อ 26 พ.ย. · รีเซ็ต 29 พ.ย. เป็น 1000 ยังไม่ได้อ่านสด)\n")
    assert ("ใช้ได้วันละ ≈90 (ฟรี 50 + บัญชีหลัก 40) ถึงรีเซ็ต 29 ธ.ค. 21:16 (อีก 25 วัน) · รอบนี้ (ตั้งแต่ 21:16) ใช้ 0 "
            "→ เหลือ 90") in line


def test_credits_line_subtracts_what_was_billed_after_the_read(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "c.json"))
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    j = {"job": "a", "status": "delivered", "production": "auto", "shots": [{"attempts": [
        {"submitted_at": "2026-12-05T10:00:00+07:00", "credits": 80},                       # 50 of it free that day
        {"submitted_at": "2026-12-04T10:00:00+07:00", "credits": 30},                       # before the read
        {"submitted_at": "2026-12-05T11:00:00+07:00", "credits": 30, "failed": True}]}]}    # refunded card
    with open(os.path.join(cj.DIR, "a.json"), "w") as f:
        json.dump(j, f)
    assert cj.main(["credits", "--set", "260", "--read", "2026-12-05", "--reset", "2026-12-29", "--src", "live read"]) == 0
    t = cj._epoch("2026-12-05T12:00:00+07:00")
    assert cj.credits_line(t=t) == ("เครดิตที่เหลือจากบัญชี Flow: ≈230 (อ่าน 260 เมื่อ 5 ธ.ค. · หลังอ่านหักไป ≈30)\n"
                                    "💳 ใช้ได้วันละ ≈60 (ฟรี 50 + บัญชีหลัก 10) ถึงรีเซ็ต 29 ธ.ค. 21:16 (อีก 25 วัน) "
                                    "· รอบนี้ (ตั้งแต่ 21:16) ใช้ 80 → ⚠️ เกินแล้ว 20")
    cj.credits_set(200, src="Fix")
    assert cj.credits_load()["reset"] == "2026-12-29" and cj.credits_load()["history"][-1]["balance"] == 260


# ---------------------------------------------------------------- presenter pick (Fix 2026-12-05)
@pytest.fixture
def roster(tmp_path, monkeypatch):
    fs = tmp_path / "fs"; fs.mkdir(); ch = tmp_path / "ch"; ch.mkdir()
    names = ["น้องมุก", "น้องมิรา", "น้องเนย", "น้องพลอย", "น้องออม", "น้องพีช", "น้องบีม", "น้องคิม", "น้องไร้รูป"]
    (fs / "p.json").write_text(json.dumps({"character_roster": names}), encoding="utf-8")
    for n in names[:-1]:
        (ch / f"{n}.jpg").write_bytes(b"x")
    (ch / "male.txt").write_text("# pick only when Fix names him\nน้องคิม\n", encoding="utf-8")
    monkeypatch.setattr(cj, "FLOW_STATE", str(fs)); monkeypatch.setattr(cj, "CHAR_DIR", str(ch))
    log = tmp_path / "clip-log.jsonl"
    rows = [{"date": "2026-12-03", "character": "น้องออม"}, {"date": "2026-12-04", "character": "น้องเนย"},
            {"date": "2026-12-04", "character": "น้องพลอย"}, {"date": "2026-12-04", "character": None},
            {"date": "2026-12-04", "character": "น้องมิรา"}]
    log.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    monkeypatch.setattr(cj, "CLIP_LOG", str(log))
    monkeypatch.setattr(cj, "MALE_PICK", str(ch / "male-pick.json"))     # never the live file (12-08 sync refusal)
    return cj._epoch("2026-12-04T21:00:00+07:00")


def test_character_pool_drops_males_today_and_no_portrait(roster, monkeypatch):
    monkeypatch.setattr(cj, "POOL_MIN", 3)
    info = cj.character_pool(roster)
    assert info["pool"] == ["น้องมุก", "น้องออม", "น้องพีช", "น้องบีม"] and not info["fallback"]
    assert info["newest"] == "น้องมิรา" and info["today"] == ["น้องพลอย", "น้องมิรา", "น้องเนย"]
    assert "น้องคิม" not in info["pool"] and "น้องไร้รูป" not in info["pool"]


def test_character_pool_falls_back_to_the_newest_only_when_small(roster):
    info = cj.character_pool(roster)            # 4 left after today's faces < POOL_MIN 5
    assert info["fallback"] and "น้องมิรา" not in info["pool"] and "น้องเนย" in info["pool"]


def test_new_refuses_a_male_or_the_newest_face(roster, monkeypatch):
    monkeypatch.setattr(cj, "now", lambda: roster)
    with pytest.raises(cj.Refused, match="male.txt"):
        cj.character_check("น้องคิม", roster)
    with pytest.raises(cj.Refused, match="newest clip"):
        cj.character_check("น้องมิรา", roster)
    cj.character_check("น้องเนย", roster)                 # fallback pool keeps today's older faces
    cj.character_check("น้องใหม่", roster)                 # created for this job, not in the roster
    monkeypatch.setenv("CLIPJOB_CHAR_OK", "1")
    cj.character_check("น้องคิม", roster)


def test_pick_character_command(roster, monkeypatch, capsys):
    monkeypatch.setattr(cj, "now", lambda: roster)
    assert cj.main(["pick-character", "--seed", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["pick"] in out["pool"] and out["pick"] not in ("น้องมิรา", "น้องคิม")


PLOY = "Thai woman in her early 20s, shoulder-length wavy dark-brown hair with soft side-swept bangs, small oval face"


def look_job(tmp_path, roster_dir, character="น้องพลอย", presenter=None):
    j = cj.new_job("lk-1", "presenter", "Thing", "", 1, ["/tmp/ref.jpg"], character=character)
    j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text("Pitch 9:16.\n" + (presenter or "") + "\nSequence of actions:\n1. hold it\n",
                                        encoding="utf-8")
    return j


def test_look_gate_refuses_a_generic_presenter_line(roster, tmp_path, monkeypatch):
    """aiiz-jacket 2026-12-12: shots.json said 'long dark straight hair' for น้องพลอย (wavy shoulder-length) and
    Flow drew a stranger; Fix: "ตัวละครไม่ตรง เป็นใครก็ไม่รู้"."""
    monkeypatch.delenv("CLIPJOB_LOOK_OK")
    ch = os.path.dirname(cj.character_image("น้องพลอย"))
    with open(os.path.join(ch, "female.txt"), "w", encoding="utf-8") as f:
        f.write(f"# women\nน้องพลอย | {PLOY}\n")
    j = look_job(tmp_path, ch, presenter="The presenter is the attached character chip — a young Thai woman with "
                                          "long dark straight hair, smiling.")
    with pytest.raises(cj.Refused, match="lacks น้องพลอย's recorded look"):
        cj.look_check(j, 1)
    j = look_job(tmp_path, ch, presenter=f"The presenter is the attached character chip —  {PLOY.upper()}, "
                                          "wearing the jacket.")                       # spacing / case do not matter
    cj.look_check(j, 1)
    with pytest.raises(cj.Refused, match="no recorded look in characters/female.txt"):
        cj.look_check(look_job(tmp_path, ch, character="น้องมุก", presenter=PLOY), 1)
    with pytest.raises(cj.Refused, match="no recorded look in characters/male.txt"):   # a man reads male.txt
        cj.look_check(look_job(tmp_path, ch, character="น้องคิม", presenter=PLOY), 1)
    fam = look_job(tmp_path, ch, presenter="the mother"); fam["cast"] = "family"
    cj.look_check(fam, 1)                                                            # cast_check owns family
    monkeypatch.setenv("CLIPJOB_LOOK_OK", "1")
    cj.look_check(look_job(tmp_path, ch, presenter="a young Thai woman"), 1)


def test_look_gate_runs_in_pack_and_pick_character_prints_the_look(roster, tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("CLIPJOB_LOOK_OK")
    monkeypatch.setattr(cj, "now", lambda: roster)
    ch = os.path.dirname(cj.character_image("น้องพลอย"))
    with open(os.path.join(ch, "female.txt"), "w", encoding="utf-8") as f:
        f.write("".join(f"{n} | look of {n}\n" for n in ("น้องมุก", "น้องเนย", "น้องพลอย", "น้องออม", "น้องพีช", "น้องบีม")))
    assert cj.main(["pick-character", "--seed", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["look"] == f"look of {out['pick']}" and "word-for-word" in out["next"]
    j = look_job(tmp_path, ch, presenter="a young Thai woman"); cj.set_production(j, "prompt")
    with pytest.raises(cj.Refused, match="recorded look"):
        cj.cmd_pack(j, None, True)


def test_male_order_picks_by_rotation_and_new_takes_that_pool(roster, monkeypatch, capsys):
    """12-06: ratchet38's 'which man?' clarify timed out (~30 min) and inverter + deli both ran น้องเอิร์ธ under
    CLIPJOB_CHAR_OK, which skips the rotation."""
    ch = os.path.dirname(cj.character_image("น้องคิม"))
    with open(os.path.join(ch, "male.txt"), "w", encoding="utf-8") as f:
        f.write("# men\nน้องคิม | kim look\nน้องเอิร์ธ | earth look\nน้องภูมิ | poom look\nน้องวิน | win look\n")
    for n in ("น้องเอิร์ธ", "น้องภูมิ", "น้องวิน"):
        open(os.path.join(ch, f"{n}.jpg"), "wb").write(b"x")
    monkeypatch.setattr(cj, "MALE_PICK", os.path.join(ch, "male-pick.json"))
    with open(cj.CLIP_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"date": "2026-12-04", "character": "น้องเอิร์ธ"}, ensure_ascii=False) + "\n")
        f.write(json.dumps({"date": "2026-12-04", "character": "น้องมุก"}, ensure_ascii=False) + "\n")
    monkeypatch.setattr(cj, "now", lambda: roster)
    info = cj.character_pool(roster, male=True)
    assert set(info["pool"]) == {"น้องคิม", "น้องภูมิ", "น้องวิน"} and not info["fallback"]   # เอิร์ธ ran today
    with pytest.raises(cj.Refused, match="pick-character --male"):
        cj.character_check("น้องภูมิ", roster)
    capsys.readouterr()
    assert cj.main(["pick-character", "--male", "--seed", "3"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["pick"] in info["pool"] and "น้องมุก" not in out["pool"]
    assert out["look"] and "Attach HIS Characters chip" in out["next"]          # airnub 12-12: chip lesson retired
    cj.character_check(out["pick"], roster)                    # the picked man, no CHAR_OK
    other = next(n for n in info["pool"] if n != out["pick"])
    with pytest.raises(cj.Refused, match=f"use the man it picks \\({out['pick']}\\)"):
        cj.character_check(other, roster)                      # 12-07: pick คิม, shipped ภูมิ
    with pytest.raises(cj.Refused, match="male.txt"):
        cj.character_check("น้องเอิร์ธ", roster)                # today's man stays out
    with pytest.raises(cj.Refused, match="male.txt"):
        cj.character_check(out["pick"], roster + 7 * 3600)     # the pick expires
    with pytest.raises(cj.Refused, match="male.txt"):
        cj.character_check(out["pick"], roster - 3600)         # a pick stamped after the clock is no pick


def test_male_pick_rotates_to_the_man_unused_longest_and_flags_a_same_day_repeat(roster, monkeypatch, capsys,
                                                                                 tmp_path):
    """12-07: six male tool clips = เอิร์ธ/วิน/ภูมิ twice each (same outfit, same set), น้องคิม never — he had no
    recorded look and `new` took any man of the pool."""
    ch = os.path.dirname(cj.character_image("น้องคิม"))
    with open(os.path.join(ch, "male.txt"), "w", encoding="utf-8") as f:
        f.write("# men\nน้องคิม\nน้องเอิร์ธ | short neat black hair, light stubble\nน้องภูมิ\n")
    for n in ("น้องเอิร์ธ", "น้องภูมิ"):
        open(os.path.join(ch, f"{n}.jpg"), "wb").write(b"x")
    jobs = tmp_path / "jobs"; jobs.mkdir()
    monkeypatch.setattr(cj, "DIR", str(jobs))
    rows = [{"date": "2026-12-04", "character": c} for c in ("น้องคิม", "น้องภูมิ", "น้องเอิร์ธ", "น้องภูมิ")]
    with open(cj.CLIP_LOG, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (jobs / "sprayer.json").write_text(json.dumps({"job": "sprayer", "character": "น้องคิม",
                                                   "created": "2026-12-04T00:18:13+07:00"}), encoding="utf-8")
    monkeypatch.setattr(cj, "now", lambda: roster)
    capsys.readouterr()
    assert cj.main(["pick-character", "--male", "--seed", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["fallback"] and out["pick"] == "น้องคิม"          # all three ran today -> oldest last use
    assert out["repeat_of"] == ["sprayer"] and "DIFFERENT outfit" in out["next"]
    assert out["look"] is None and "no recorded look" in out["next"]
    assert cj.male_lines()["น้องเอิร์ธ"] == "short neat black hair, light stubble"
    assert "น้องเอิร์ธ" in cj.male_names()


# ---------------------------------------------------------------- บ้านๆ faces (Fix 2026-12-28)
@pytest.fixture
def folk(roster, monkeypatch, tmp_path):
    ch = cj.CHAR_DIR
    with open(os.path.join(ch, "folk.txt"), "w", encoding="utf-8") as f:
        f.write("# only when he says so\nน้องชัย | Thai man in his 40s, thin moustache\nน้องศรี | Thai woman in her 40s, low bun\n")
    for n in ("น้องชัย", "น้องศรี"):
        open(os.path.join(ch, f"{n}.jpg"), "wb").write(b"x")
    jobs = tmp_path / "jobs"; jobs.mkdir()
    monkeypatch.setattr(cj, "DIR", str(jobs)); monkeypatch.setattr(cj, "now", lambda: roster)
    return roster


def _cast_job(name, order="ตัวละครบ้านๆ", link="https://s.shopee.co.th/abc123", at="2026-12-04T20:00:00+07:00"):
    """A job as intake leaves it: his order read by the real reader."""
    import orderread
    j = {"job": name, "mode": "presenter", "status": "open", "link": link, "created": at, "updated": at, "shots": [], "events": [],
         "workdir": cj.DIR, "order": orderread.read(f"ลองดู ขวดนม {link} ทำคลิป shopee 10 วิ {order}")}
    cj.save(j)
    return j


def test_folk_faces_stay_out_of_every_normal_roll(folk):
    fs = os.path.join(cj.FLOW_STATE, "p.json")                    # even when someone appends them to the roster
    d = json.load(open(fs, encoding="utf-8")); d["character_roster"] += ["น้องชัย", "น้องศรี"]
    json.dump(d, open(fs, "w", encoding="utf-8"), ensure_ascii=False)
    for male in (False, True):
        assert not {"น้องชัย", "น้องศรี"} & set(cj.character_pool(folk, male=male)["pool"])
    for n in ("น้องชัย", "น้องศรี"):
        with pytest.raises(cj.Refused, match="folk.txt"):
            cj.character_check(n, folk)


@pytest.mark.parametrize("flag,name,look", [("--male", "น้องชัย", "Thai man in his 40s, thin moustache"),
                                            ("--female", "น้องศรี", "Thai woman in her 40s, low bun")])
def test_folk_pick_names_the_face_and_new_takes_it(folk, capsys, flag, name, look):
    j = _cast_job("kai-1")
    capsys.readouterr()
    assert cj.main(["pick-character", "kai-1", "--folk", flag]) == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["pick"], out["look"]) == (name, look) and "no recorded look" not in out["next"]
    cj.character_check(name, folk, j)
    assert cj.said_by_the_wrong_one("ดีค่ะ" if flag == "--male" else "ดีครับ", name)
    assert cj.board_names(f"🎬 Storyboard: x · 8 วิ · presenter {name}") == [name]


def test_folk_without_a_gender_takes_the_one_unused_longest(folk, capsys):
    with open(cj.CLIP_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"date": "2026-12-04", "character": "น้องชัย"}, ensure_ascii=False) + "\n")
    _cast_job("kai-1"); capsys.readouterr()
    assert cj.main(["pick-character", "kai-1"]) == 0              # his order says it: no flag needed
    assert json.loads(capsys.readouterr().out)["pick"] == "น้องศรี"
    assert cj.main(["pick-character", "kai-1", "--folk", "--male"]) == 0   # one man: a face used today stays in


LOOK_ORDERS = ["ตัวละครผู้หญิง รีวิวบ้านๆ", "ตัวละครผู้หญิง รีวิวถ่ายเอง", "ตัวละครผู้หญิง แนว UGC"]


@pytest.mark.parametrize("order", LOOK_ORDERS)
def test_the_look_of_the_clip_never_opens_the_folk_faces(folk, capsys, monkeypatch, order):
    """toybox-kids + apron-webb-01 2026-12-30: «รีวิวบ้านๆ» was run as `pick-character --folk --female`, Fix changed น้องศรี by hand twice."""
    j = _cast_job("toy-1", order); capsys.readouterr()
    for args in (["--female", "--folk"], ["toy-1", "--folk"], ["toy-1", "--folk", "--female"]):
        assert cj.main(["pick-character", *args]) == 1
        err = capsys.readouterr().err
        assert "did not ask for the บ้านๆ cast" in err and "normal roll" in err and "_OK" not in err
    assert cj.main(["pick-character", "toy-1", "--seed", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["pick"] not in ("น้องศรี", "น้องชัย", "น้องคิม")
    monkeypatch.setenv("CLIPJOB_CHAR_OK", "1")                    # IU's own override does not open them either
    with pytest.raises(cj.Refused, match="did not ask"):
        cj.character_check("น้องศรี", folk, j)


def test_a_folk_pick_on_one_job_does_not_open_the_face_on_the_next(folk, capsys):
    _cast_job("kai-1"); assert cj.main(["pick-character", "kai-1", "--female"]) == 0
    with pytest.raises(cj.Refused, match="did not ask"):
        cj.character_check("น้องศรี", folk, _cast_job("toy-1", LOOK_ORDERS[0], "https://s.shopee.co.th/other99"))


def test_his_later_word_opens_them_and_reaches_the_swap_job(folk, capsys, monkeypatch):
    says = []
    monkeypatch.setattr(cj, "board_replies", lambda since, **k: [r for r in says if r[0] > since])
    at = lambda hm: cj._epoch(f"2026-12-04T{hm}:00+07:00")  # noqa: E731
    _cast_job("toy-1", LOOK_ORDERS[0]); two = _cast_job("toy-1-2", LOOK_ORDERS[0], at="2026-12-04T20:30:00+07:00")
    for word, want in [("เอาตัวละครผู้หญิงคนอื่น", None), ("ขอตัวละครบ้านๆผู้หญิง", "female"), ("เปลี่ยนเป็นน้องศรี", "named"),
                       ("ไม่เอาน้องศรี", None), ("ไม่เอาตัวละครบ้านๆ", None), ("รูปนี้ถ่ายเอง", None)]:
        says[:] = [(at("20:10"), word)]                           # said on the first job, before -2 existed
        got = cj.cast_said(two)
        assert (got["named"] if want == "named" else got["folk"]) == ("น้องศรี" if want == "named" else want), word
    says[:] = [(at("20:10"), "เปลี่ยนเป็นน้องศรี")]
    capsys.readouterr(); assert cj.main(["pick-character", "toy-1-2"]) == 0
    assert json.loads(capsys.readouterr().out)["pick"] == "น้องศรี"
    cj.character_check("น้องศรี", folk, two)


def test_the_job_names_a_man_by_itself(folk, capsys):
    _cast_job("drill-1", "ตัวละครผู้ชาย 8 วิ"); capsys.readouterr()
    assert cj.main(["pick-character", "drill-1"]) == 0
    assert json.loads(capsys.readouterr().out)["pick"] == "น้องคิม"


@pytest.mark.parametrize("words,man", [("ตัวละครผู้ชาย", True), ("presenter ชาย 8 วิ", True), ("ตัวละครผู้หญิง ฉากชายหาด", False), ("แม่กับลูกชาย", False),
                                       ("ตัวละครผู้หญิง ใส่เสื้อผู้ชาย", False), ("ตัวละครเป็นแม่กับลูกชาย", False), ("presenter", False)])
def test_order_words_name_a_man(words, man):
    import orderread
    assert bool(orderread.read("https://s.shopee.co.th/abc ทำคลิป shopee " + words).get("man")) == man


@pytest.mark.parametrize("words,want", [("ใช้ตัวละครบ้านๆ", "any"), ("ตัวละครชายบ้านๆ 8 วิ", "male"), ("ตัวละครผู้หญิงแนวบ้าน ๆ", "female"),
                                        ("ตัวละครผู้หญิง ฉากบ้านๆ", None), ("ตัวละครผู้หญิง ฉากในบ้าน", None), ("presenter", None),
                                        ("ตัวละครผู้หญิง ไม่เอาตัวละครบ้านๆ", None)])
def test_order_words_name_the_folk_cast(words, want):
    import orderread
    got = orderread.read("https://s.shopee.co.th/abc ทำคลิป shopee " + words)
    assert got.get("folk") == want and got["mode"] == "presenter"


# ---------------------------------------------------------------- pack after a prompt edit (wallshelf-304)
def test_pack_names_the_shot_when_it_is_already_packed():
    j = job(1, prod="prompt")
    j["shots"][0]["state"] = "packed"; j["shots"][0]["pack_msg"] = 17620
    with pytest.raises(cj.Refused, match=r"already packed \(msg 17620\).*pack t-1 --shot 1"):
        cj.cmd_pack(j, None, True)
    assert cj.pack_targets(j, 1) == [1]


def test_a_blocked_call_costs_no_slot(gate):
    """A blocked vision_analyze still gets a tool row (the block message): it must not eat vision-more's +3."""
    import sqlite3
    t0, wd = gate["t0"], gate["wd"]
    rows = [(t0 + 10, "user", "s1", "ทำคลิปนี้")]
    rows += [(t0 + 100 * i, "vision", "s1", (f"v{i}", f"{wd}/img{i}.jpg")) for i in range(1, 9)]   # 8 = at the stop
    db = _gate_db(gate["db"], rows)
    c = sqlite3.connect(db)
    c.execute("UPDATE messages SET content='BLOCKED (clip vision gate): job wallshelf has used 8' "
              "WHERE role='tool' AND tool_call_id='v8'")
    c.commit(); c.close()
    j = cj.load("wallshelf")
    assert cj.job_vision(j, t0 + 1000)["calls"] == 7
    assert cj.vision_gate("s1", "v9", f"{wd}/img9.jpg", t0 + 1000) is None


def test_deliver_of_a_prompt_job_with_refs_needs_the_identity_answer():
    """deli-cs36 2026-12-06: a drill replaced the pen screwdriver mid-clip; 📝 runs no idcheck, the post sheet never
    compared the product with its photo."""
    j = job(2, prod="prompt"); j["refs"] = ["/w/ref1.jpg"]
    assert "postsheet.py" in cj.identity_problems(j, None)[0]
    assert "drift:<what>@<s>" in cj.identity_problems(j, "pen ok")[0]
    assert cj.identity_problems(j, "match") == [] and cj.identity_problems(j, "drift:drill@2-4s") == []
    assert cj.identity_problems(dict(j, production="auto"), None) == []          # 🤖 shots had idcheck
    assert cj.identity_problems(dict(j, refs=[]), None) == []
    assert cj.identity_problems(dict(j, mode="gameplay"), None) == []
    t = cj.drift_text(j, "drift: pen driver turns into a drill@2-4s")
    assert "pen driver turns into a drill@2-4s" in t and "ปล่อยไว้ก็ได้" in t


# ---------------------------------------------------------------- mother + child cast (references/kids-mode.md)
KID = "a 2-year-old Thai toddler girl, short black bob with a tiny clip, pastel yellow t-shirt and denim shorts"


def test_family_cast_is_a_presenter_clip_with_one_recorded_child():
    j = cj.new_job("a", "presenter", "รถเข็นเด็ก พับได้", shots=2, refs=["r"], character="น้องมุก",
                   cast="family", kid=KID)
    assert j["cast"] == "family" and j["kid"] == KID
    assert "cast" not in cj.new_job("a", "presenter", "x", shots=1, refs=["r"], character="น้องมุก")
    with pytest.raises(cj.Refused, match="--mode presenter"):
        cj.new_job("a", "product", "รถเข็นเด็ก", shots=1, refs=["r"], cast="family", kid=KID)
    with pytest.raises(cj.Refused, match="--kid"):
        cj.new_job("a", "presenter", "รถเข็นเด็ก", shots=1, refs=["r"], character="น้องมุก", cast="family",
                   kid="a cute toddler")                                  # no age: Flow draws a new child per shot
    with pytest.raises(cj.Refused, match="--cast family"):
        cj.new_job("a", "presenter", "x", shots=1, refs=["r"], character="น้องมุก", kid=KID)
    with pytest.raises(cj.Refused, match="English only"):            # Flow paints a Thai prompt line
        cj.new_job("a", "presenter", "คาร์ซีท", shots=1, refs=["r"], character="น้องมุก", cast="family",
                   kid="ลูกชาย 3 ขวบ ผมสั้นสีดำ เสื้อยืดลายไดโนเสาร์")
    assert cj.new_job("a", "presenter", "คาร์ซีท", shots=1, refs=["r"], character="น้องมุก", cast="family",
                      kid="a 9-month-old baby boy, wispy black hair, mint romper")["cast"] == "family"


def test_family_cast_refuses_a_bath_or_skin_product_unless_fix_asked(monkeypatch):
    for prod in ("Pureen Baby Head to Toe Wash 400ml", "ผ้าห่อตัวเด็กแรกเกิด", "ของเล่นอาบน้ำเด็ก", "Baby lotion"):
        with pytest.raises(cj.Refused, match="no child in frame"):
            cj.new_job("a", "presenter", prod, shots=1, refs=["r"], character="น้องมุก", cast="family", kid=KID)
    for prod in ("รถเข็นเด็ก ล้อยางกันสะเทือน", "Washable kids' wardrobe", "เก้าอี้ทานข้าวเด็ก"):
        cj.new_job("a", "presenter", prod, shots=1, refs=["r"], character="น้องมุก", cast="family", kid=KID)
    monkeypatch.setenv("CLIPJOB_CAST_OK", "1")
    cj.new_job("a", "presenter", "Baby lotion", shots=1, refs=["r"], character="น้องมุก", cast="family", kid=KID)


def test_family_shot_needs_the_child_line_verbatim_and_a_silent_child(tmp_path):
    j = cj.new_job("t-1", "presenter", "รถเข็นเด็ก", "https://s.shopee.co.th/x", 1, ["/tmp/ref.jpg"],
                   character="น้องมุก", cast="family", kid=KID)
    j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text("The mother (the attached character chip) pushes the stroller; a toddler "
                                        "sits in it.\nThe child does not speak.", encoding="utf-8")
    with pytest.raises(cj.Refused, match="word-for-word"):
        cj.cast_check(j, 1)
    (tmp_path / "shot1.txt").write_text(f"The child: {KID}.\nAudio (Thai voiceover): \"นั่งสบายมาก\"",
                                        encoding="utf-8")
    with pytest.raises(cj.Refused, match="does not speak"):
        cj.cast_check(j, 1)
    (tmp_path / "shot1.txt").write_text(f"The child: {KID}. The child does not speak.", encoding="utf-8")
    cj.cast_check(j, 1)
    solo = job(shots=1); solo["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text("nothing about a child", encoding="utf-8")
    cj.cast_check(solo, 1)                                           # a solo presenter is untouched


def test_family_deliver_needs_the_family_post_report():
    j = approved_job()
    j["cast"], j["kid"] = "family", KID
    rep = {"flags": [], "v_dur": 8.0, "a_dur": 8.0}
    gfx = {"headlines": [{"text": "x"}]}
    assert any("solo one" in p for p in cj.deliver_problems(j, rep, gfx, TAGS))
    assert cj.deliver_problems(j, {**rep, "cast": "family"}, gfx, TAGS) == []


def test_the_documented_family_prompt_passes_every_pack_gate(tmp_path):
    """references/kids-mode.md → Prompt, as written there, through what pack/reserve run back to back."""
    j = cj.new_job("t-1", "presenter", "รถเข็นเด็ก", "https://s.shopee.co.th/x", 1, ["/tmp/ref.jpg"],
                   character="น้องมุก", cast="family", kid=KID, seconds="8", model="omni")
    j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text(
        "The mother is the attached character chip. The child: " + KID + ".\n"
        "The child does not speak; only the mother speaks the Thai voiceover.\n"
        "1. The mother pushes the stroller along a sunny park path, the child sits buckled in, smiling.\n"
        "HANDS AND LIMBS: the mother has exactly TWO arms and TWO hands, the child exactly two arms and two hands; "
        "nothing floats in mid-air.\n"
        "Beat 1 hands: left = holds the stroller handle; right = holds the stroller handle; products = stroller on "
        "the path\n"
        'Audio (Thai voiceover): "เข็นลูกเที่ยวสวนวันหยุด รถเข็นคันนี้เบา พับง่าย ล้อนุ่ม ลูกนั่งสบายตลอดทาง"\n',
        encoding="utf-8")
    cj.name_check(j, 1)
    cj.cast_check(j, 1)
    cj.vo_rate_check(j, 1)
    cj.hands_check(j, 1)


# ---------------------------------------------------------------- post time box (hyundai-keem-pump 2026-12-08)
def _post_at(tmp_path, monkeypatch, minutes, waits=()):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setenv("CLIPJOB_NO_TG", "1")
    monkeypatch.setattr(cj, "TIMEBOX_TOLD", str(tmp_path / "told" / "timebox-told.json"))
    j = approved_job()
    t0 = cj._epoch([e for e in j["events"] if e["msg"].startswith("decide shot")][-1]["ts"])
    monkeypatch.setattr(cj, "clarify_spans", lambda a, b: [(t0 + a_ * 60, t0 + b_ * 60) for a_, b_ in waits])
    j["status"], j["updated"] = "open", cj.iso(t0)
    cj.save(j)
    monkeypatch.setattr(cj, "now", lambda: t0 + minutes * 60)
    return j, t0


def test_post_box_blocks_one_call_an_hour_after_the_last_approval(tmp_path, monkeypatch):
    j, t0 = _post_at(tmp_path, monkeypatch, 59)
    assert cj.post_work(j) == 59 and cj.timebox(j) is None and cj.timebox_gate("execute_code") is None
    monkeypatch.setattr(cj, "now", lambda: t0 + 61 * 60)
    msg = cj.timebox_gate("write_file")
    assert msg.startswith("BLOCKED ONCE") and "post box" in msg and "documented post step" in msg
    assert cj.timebox_gate("terminal") is None                           # told once
    assert "post box" in cj.timebox(cj.load(j["job"]))


def test_post_box_excludes_fix_waits_and_open_shots(tmp_path, monkeypatch):
    j, t0 = _post_at(tmp_path, monkeypatch, 80, waits=[(10, 40)])       # 30 min on a clarify to Fix
    assert cj.post_work(j) == 50 and cj.timebox(j) is None
    j["shots"][0]["state"] = "in_review"
    assert cj.post_work(j) is None                                       # not in post yet
    j["shots"][0]["state"] = "approved"; j["revision"] = {"n": 1}
    assert cj.timebox(j) is None                                         # revisions are never boxed


# ---------------------------------------------------------------- shots + vofit (hyundai-keem-pump 2026-12-08)
SPEC = {
    "pitch": "ยางรถแบนกลางทาง ไม่ต้องรอช่าง ปั๊มลมพกพาเติมเองได้ใน 3 นาที",
    "presenter": "The presenter is the attached character chip, same face and outfit in every beat.",
    "set": "a quiet roadside next to a white sedan, late-afternoon daylight",
    "product": ["Product structure (keep exact): a black handheld air pump with a small digital screen and one "
                "coiled hose.", "Stray-prop prohibition: no other tools in frame."],
    "size": "palm-sized: the whole pump fits in her one hand, about as long as her hand",
    "shots": [
        {"actions": ["(0-4 วิ) The presenter crouches by the flat front tyre and shows the pump to camera.",
                     "(4-8 วิ) She screws the hose onto the tyre valve and presses the start button."],
         "hands": ["left = holds the pump; right = free, points at the tyre; products = pump in left",
                   "left = holds the pump; right = screws the hose on; products = pump in left"],
         "vo": "ยางแบนกลางทางไม่ต้องรอช่าง ปั๊มลมตัวนี้เติมเองได้เลย"},
        {"actions": ["(0-6 วิ) The screen counts up to the set pressure and the pump stops by itself."],
         "hands": ["left = holds the pump; right = free, points at the screen; products = pump in left"],
         "vo": "ตั้งค่าไว้ ถึงแล้วหยุดเอง สะดวกสุดๆ"},
    ],
}


def test_shotbuild_writes_every_shot_from_the_owner_files_in_order(tmp_path):
    import shotbuild
    b = shotbuild.fixed_blocks()
    one = shotbuild.build(SPEC, 1, 2, "presenter", blocks=b)
    two = shotbuild.build(SPEC, 2, 2, "presenter", blocks=b)
    order = [SPEC["pitch"], SPEC["presenter"], "SET (", "1. (0-4", "HANDS AND LIMBS", "Beat 2 hands",
             "Product structure", b["card"], b["onscreen"], 'Audio (Thai voiceover): "ยางแบน', b["tail"][-1]]
    pos = [one.index(x) for x in order]
    assert pos == sorted(pos)
    assert two.startswith("ต่อจากฉากก่อนหน้า — ") and "start-frame image" in two and "start-frame image" not in one
    fam = shotbuild.build(SPEC, 1, 2, "presenter", "family", KID, b)
    assert f"The child: {KID}." in fam and "The child does not speak" in fam and "the child exactly two arms" in fam
    assert "Never name a LOCATION" not in one and shotbuild.LOCATION in one             # advice, not prompt text
    assert "single scene is enough" not in one and "matches them exactly" in one
    assert "\n\nSET (" in one and "\n\nSequence of actions" in one                     # sections like the delivered prompts
    silent = shotbuild.build({**SPEC, "shots": [{"actions": ["(0-6 วิ) the pump on a tyre"]}]}, 1, 1, "product",
                             blocks=b)
    assert shotbuild.NO_SPEECH in silent and "Beat 1" not in silent
    assert shotbuild.spec_problems({**SPEC, "presenter": ""}, "presenter", 3) == [
        "spec has 2 shot(s), the job has 3", "🧑 spec needs `presenter` (the chip + look line)"]
    bad = {**SPEC, "shots": [dict(SPEC["shots"][1], hands=[]), dict(SPEC["shots"][1], vo="")]}
    assert shotbuild.spec_problems(bad, "presenter", 2) == ["shot 1: 0 hand row(s) for 1 action(s)",
                                                           "shot 2: 🧑 shot needs `vo`"]
    assert shotbuild.style_word_hits(one, b) == []
    assert shotbuild.style_word_hits(one + "\nA caption under her hand.", b) == ["caption"]
    assert shotbuild.style_word_hits(one + "\nA neck pillow on the shelf by the pillar.", b) == []   # 12-15: product nouns
    assert shotbuild.style_word_hits(one + "\nA pill badge beside her.", b) == ["pill"]


def test_a_spec_line_written_as_one_string_is_one_line(tmp_path):
    """`extra` as a bare string went into the prompt one CHARACTER per line (msi-rtx5070ti-ventus-hands 12-25: 163
    single-letter lines after the product block; wd-passport-2tb shot 2 would not generate in Flow at all)."""
    import shotbuild
    p = tmp_path / "shots.json"
    p.write_text(json.dumps({**SPEC, "shots": [{**SPEC["shots"][0], "extra": "Camera pace: one quick push-in."},
                                               *SPEC["shots"][1:]]},
                            ensure_ascii=False), encoding="utf-8")
    spec = shotbuild.load_spec(str(p))
    assert spec["shots"][0]["extra"] == ["Camera pace: one quick push-in."]
    assert spec["shots"][1]["actions"] == SPEC["shots"][1]["actions"]          # a list is left exactly as written
    text = shotbuild.build(spec, 1, 2, "presenter", blocks=shotbuild.fixed_blocks())
    assert "Camera pace: one quick push-in." in text and "\nC\na\nm\ne\n" not in text


def test_shotbuild_refuses_a_missing_fixed_block(tmp_path, monkeypatch):
    import shotbuild
    empty = tmp_path / "card.md"; empty.write_text("no card here", encoding="utf-8")
    monkeypatch.setattr(shotbuild, "STYLE_CARD", str(empty))
    with pytest.raises(ValueError, match="style card"):
        shotbuild.fixed_blocks()


def test_cli_shots_writes_the_files_and_runs_every_prompt_gate(tmp_path, monkeypatch):
    j = cj.new_job("t-1", "presenter", "ปั๊มลมพกพา", "https://s.shopee.co.th/x", 2, ["/tmp/ref.jpg"],
                   character="น้องมุก", seconds="8,6", model="omni")
    j["workdir"] = str(tmp_path)
    spec = tmp_path / "shots.json"; spec.write_text(json.dumps(SPEC, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(cj.Refused, match="no real size on the job"):
        cj.cmd_shots(j, str(spec))
    cj.set_real_size(j, "15 x 6 x 5 cm")
    r = cj.cmd_shots(j, str(spec))
    assert r["gates"] == {1: "ok", 2: "ok"}, r["gates"]
    assert (tmp_path / "shot2.txt").read_text(encoding="utf-8").startswith("ต่อจากฉากก่อนหน้า")
    long = json.loads(json.dumps(SPEC)); long["shots"][1]["vo"] = "ตั้งค่าไว้ " * 12
    spec.write_text(json.dumps(long, ensure_ascii=False), encoding="utf-8")
    r = cj.cmd_shots(j, str(spec))
    assert r["gates"][1] == "ok" and "Flow drops the end" in r["gates"][2][0] and "fix the spec" in r["next"]
    spec.write_text(json.dumps({**SPEC, "shots": SPEC["shots"][:1]}), encoding="utf-8")
    with pytest.raises(cj.Refused, match="the job has 2"):
        cj.cmd_shots(j, str(spec))
    with pytest.raises(cj.Refused, match="Flow job"):
        cj.cmd_shots(cj.new_job("g", "gameplay", "x"), str(spec))
    spec.write_text(json.dumps(SPEC, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "shot1.txt").write_text("the prompt Flow rendered", encoding="utf-8")
    j["shots"][0]["state"] = "approved"
    r = cj.cmd_shots(j, str(spec))
    assert r["kept"] == [1] and list(r["gates"]) == [2]
    assert (tmp_path / "shot1.txt").read_text(encoding="utf-8") == "the prompt Flow rendered"
    j["shots"][1]["state"] = "in_review"
    with pytest.raises(cj.Refused, match="no shot takes a new prompt"):
        cj.cmd_shots(j, str(spec))


def test_vofit_gives_the_char_window_per_shot():
    rows = cj.vofit(["ยางแบนกลางทางไม่ต้องรอช่าง ปั๊มลมตัวนี้เติมเองได้เลย", "ถึงแล้วหยุด", "ก" * 80], [6, 4, 6])
    assert [r["verdict"][:5] for r in rows] == ["short", "short", "too l"]
    assert rows[0]["fits"] == "57-72" and rows[2]["fits"] == "57-69"           # the last shot: 11.5/s
    assert rows[0]["chars"] == len("ยางแบนกลางทางไม่ต้องรอช่างปั๊มลมตัวนี้เติมเองได้เลย")
    with pytest.raises(cj.Refused, match="2 line"):
        cj.vofit(["a", "b"], [6])


# ---------------------------------------------------------------- Veo Lite gates (review 2026-12-10)
PLUG_BEAT = ("2. (2.5-5.5 วิ) She steadies the small white power strip with her left hand and uses her right hand to "
             "plug the CUKTECH charger firmly into the power strip, with a white USB-C cable running into her laptop.")
SCREW_BEAT = ("2. (2-5.5 วิ) He aligns the screwdriver bit onto a screw on the wooden shelf corner and smoothly drives "
              "the screw tight into the wood.")
HOLD_BEATS = ["1. (0-3 วิ) He holds the black cylindrical electric screwdriver upright in his right hand at chest "
              "height, silver chuck at the top and two orange buttons facing the camera.",
              "2. (3-8 วิ) She holds the brush and scrubs the bathroom floor tiles with it, smiling."]


def lift_spec(set_, actions, places, item="the silver DELL laptop"):
    """shots.json cut to what liftrule reads; places = the item's place per beat."""
    rows = [f"left = {'holds ' + item if 'left' in p else 'relaxed at her side'}; right = relaxed at her side; "
            f"products = {item} {p}" for p in places]
    return {**SPEC, "set": set_, "shots": [{"actions": actions, "hands": rows, "vo": "ตัวนี้บางเฉียบ"}]}


SHOP = ("Inside a bright modern Thai computer and laptop retail shop, standing beside a clean white display shelf where "
        "laptops are lined up; the silver DELL laptop stands open on the display shelf in front of her.")
DELL = lift_spec(SHOP, ["(0-2.5 วิ) she stands in front of the laptop display shelf, hesitant expression",
                        "(2.5-5.5 วิ) She lifts the silver DELL laptop off the shelf with her left hand, opening the lid"],
                 ["on the display shelf in front of her", "in left"])
MSI = lift_spec("a computer shop display area with a shelf of gaming laptops behind her, soft neon-blue lighting",
                ["(0-2 วิ) she looks at an old thick laptop on the shelf with a tired face",
                 "(2-4 วิ) she picks up the MSI laptop from the shelf with her left hand and opens the lid"],
                ["rests on the shelf in front of her", "in her left hand"], "the MSI laptop")


def test_liftrule_refuses_a_lift_among_the_same_products(monkeypatch):
    import liftrule
    import shotbuild
    for bad in (DELL, MSI):
        why = [p for p in shotbuild.spec_problems(bad, "presenter", 1) if "FIRST frame" in p]
        assert len(why) == 1 and "shot 1 beat 2 lifts" in why[0], bad
    held = lift_spec(SHOP, DELL["shots"][0]["actions"][:1] + ["she turns the screen to the camera"], ["in left", "in left"])
    assert liftrule.spec_hits(held) == []                           # in hand from the first frame: the shop may stay
    # the ledger says "in left" from beat 1 but the action still lifts it off the shelf
    assert liftrule.spec_hits(lift_spec(SHOP, ["She lifts it off the shelf"], ["in left"]))
    # not listed in beat 1, in her hand in beat 2 = pops up
    pop = lift_spec(SHOP, ["she looks around", "she shows the laptop"], ["", "in left"])
    pop["shots"][0]["hands"][0] = "left = free; right = free; products = none"
    assert liftrule.spec_hits(pop)
    # a notebook in a shop of laptops; an old one named in the action only
    assert liftrule.spec_hits(lift_spec("a shop with rows of laptops", ["she waits", "she lifts it"],
                                        ["on the counter", "in left"], "the grey notebook"))
    assert liftrule.spec_hits(lift_spec("a plain room", ["she frowns at her old heavy laptop", "she lifts the new one"],
                                        ["on the table", "in left"]))
    monkeypatch.setenv("LIFT_OK", "1")
    assert not [p for p in shotbuild.spec_problems(DELL, "presenter", 1) if "FIRST frame" in p]


def test_liftrule_passes_a_lift_off_a_bare_surface_and_products_that_stay_put():
    import liftrule
    # zper-socket-2set: clean on the real take; its action says "no second case on the table"
    zper = lift_spec("Bright garage workbench with a clean wooden tabletop and neatly blurred garage shelves behind",
                     ["holding ONE open compact case (no other case on the table) resting on the workbench",
                      "grips both sides of the case and tilts it up toward the camera"],
                     ["on the workbench", "in both hands"], "compact 46-piece case")
    # advice-pc-i439: never lifted, although the shop is full of things
    pc = lift_spec("a PC gaming shop, shelves of graphics card boxes; the PC case sits on the counter",
                   ["she faces the camera", "she gestures toward the PC case"], ["on the counter", "on the counter"],
                   "black tempered-glass PC case")
    bare = lift_spec("a clean empty counter with only the laptop on it, plain wall behind",
                     ["she looks at it", "she lifts the laptop off the counter"], ["on the counter", "in left"])
    tubes = lift_spec("seven tubes in a row on the table", ["she smiles", "she picks one tube up from the table"],
                      ["on the table", "in right"], "seven tubes")           # the set IS the product
    for ok in (zper, pc, bare, tubes):
        assert liftrule.spec_hits(ok) == [], ok["set"]


def test_the_board_refuses_a_pick_up_in_a_shop_of_the_same_product(tmp_path, monkeypatch):
    j = lite_job(1, prod="prompt"); j["workdir"] = str(tmp_path); j["mode"] = "presenter"
    tail = ' — พากย์: "หยิบง่าย" — มือ: ซ้าย ถือเครื่อง / ขวา ว่าง · สินค้า มือซ้าย'
    def board(scene):
        (tmp_path / "board.txt").write_text(f"1. [P 8 วิ] {scene}{tail}\n", encoding="utf-8")
        return cj.lift_board_check(j)
    bad = "ฉากร้านขายคอม: ยืนหน้าชั้นโน้ตบุ๊ก ทำหน้าลังเลที่เครื่องเก่า แล้วหยิบเครื่อง DELL นี้ขึ้นมา หันจอเข้ากล้อง"
    with pytest.raises(cj.Refused, match="ตั้งแต่ต้นคลิป"):
        board(bad)
    for ok in ("ฉากร้านขายคอม: ถือเครื่อง DELL ไว้ในมือตั้งแต่ต้นคลิป ทำหน้าลังเล → หันจอให้กล้อง → ยิ้ม",
               "โต๊ะซ่อมของในโรงรถบ้าน: หยิบคีมช่างขึ้นมาบีบ → ยกคีมโชว์เข้ากล้อง",
               "น้องมิ้มนั่งโต๊ะไม้ในร้านกาแฟ หยิบหัวชาร์จขึ้นโชว์",
               "ร้านขายคอม เคาน์เตอร์โล่งมีเครื่องเดียว: หยิบเครื่องขึ้นมา"):
        board(ok)
    j["mode"] = "product"
    board(bad)                                                       # 📦 has no hands
    j["mode"] = "presenter"; monkeypatch.setenv("LIFT_OK", "1")
    board(bad)


# ---------------------------------------------------------------- 🤖 -> 📝 in the middle of a job (al14 12-14)
def test_fix_takes_a_submitted_shot_over_and_gets_the_usual_pack(tmp_path, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: calls.append((m, d)) or {"message_id": 1})
    j = lite_job(1, prod="auto"); j["workdir"] = str(tmp_path)
    prompt = tmp_path / "shot1.txt"; prompt.write_text(LEDGER, encoding="utf-8")
    cj.reserve(j, 1, None, 1000); cj.submitted(j, 1, "e-1", 10); cj.save(j)
    assert cj.main(["production", j["job"], "prompt"]) == 0
    assert "pack" in json.loads(capsys.readouterr().out)["next"]
    j = cj.load(j["job"])
    at = cj.shot(j, 1)["attempts"][0]
    assert cj.shot(j, 1)["state"] == "pending" and at["credits"] == 10 and "Fix" in at["abandoned"]
    cj.cmd_pack(j, None, False)
    said = " ".join(d.get("text", "") for _, d in calls if d)
    assert "<pre>" in said and cj.shot_tag(j["job"], 1) in said and "ไอยูกด gen ไปแล้ว 1 รอบ" in said
    s = cj.shot(j, 1)
    assert s["state"] == "packed" and not cj.edited_since_pack(j, s)
    prompt.write_text(LEDGER + "lid open\n", encoding="utf-8")
    assert cj.edited_since_pack(j, s)                                   # the turn gate asks for pack --shot 1
    cj.ingest(j, 1, "/tmp/his.mp4")
    assert s["state"] == "submitted" and cj.fix_reviewed(j, 1) and not cj.edited_since_pack(j, s)


@pytest.mark.parametrize("model", ["lite", "omni"])
def test_a_fresh_pack_never_reads_as_edited(tmp_path, monkeypatch, model):
    """A wrong hash here would nudge IU to re-pack every 📝 job: chained shots, a start frame, odd line ends."""
    monkeypatch.setattr(cj, "tg", lambda m, d, files=None: {"message_id": 1})
    monkeypatch.setattr(cj, "last_frame", lambda src, dst: pathlib.Path(dst).write_bytes(b"jpg") and dst)
    j = cj.new_job("t-1", "presenter", "Thing", "https://s.shopee.co.th/x", 3, ["/tmp/ref.jpg"], character="น้องมุก", model=model)
    cj.set_production(j, "prompt"); j["workdir"] = str(tmp_path)
    for k in (1, 2, 3):
        (tmp_path / f"shot{k}.txt").write_bytes(("\n" + LEDGER + "ไทย\r\n\n").encode())
    cj.cmd_pack(j, 1, False)
    cj.ingest(j, 1, "/tmp/his.mp4"); cj.cmd_pack(j, None, False)
    assert [s["state"] for s in j["shots"]] == ["submitted", "packed", "packed"]
    assert not any(cj.edited_since_pack(j, s) for s in j["shots"])


def test_the_hand_over_reopens_a_review_only_when_nothing_else_is_left():
    j = job(2, prod="auto"); render(j, 1, 1000)
    cj.set_production(j, "prompt")
    assert [s["state"] for s in j["shots"]] == ["in_review", "pending"]
    j = job(2, prod="auto"); render(j, 1, 1000); cj.decide(j, 1, "approve"); render(j, 2, 2000)
    cj.set_production(j, "prompt")
    assert [s["state"] for s in j["shots"]] == ["approved", "regen_approved"]


def test_a_file_fix_already_sent_survives_the_hand_over():
    j = job(1, prod="auto"); cj.reserve(j, 1, None, 1000); cj.submitted(j, 1, "e", 12)
    cj.ingest(j, 1, "/tmp/his.mp4")
    cj.set_production(j, "prompt")
    assert cj.shot(j, 1)["state"] == "submitted" and cj.fix_reviewed(j, 1)


@pytest.mark.parametrize("state", ["submitting", "submitted", "failed"])
def test_fixs_own_file_is_taken_for_a_shot_in_ius_flow(state):
    """His 12:34 clip bounced: "shot 1 is submitted; cannot take a file for it"."""
    j = job(1, prod="auto"); cj.reserve(j, 1, None, 1000)
    if state != "submitting":
        cj.submitted(j, 1, "e", 12)
    cj.shot(j, 1)["state"] = state
    cj.ingest(j, 1, "/tmp/his.mp4")
    ats = cj.shot(j, 1)["attempts"]
    assert [a["via"] for a in ats] == ["auto", "prompt"] and ats[0]["abandoned"] and cj.fix_reviewed(j, 1)
    with pytest.raises(cj.Refused):
        cj.ingest(j, 1, "/tmp/again.mp4")                               # his own file is in: ready it first


# ---------------------------------------------------------------- a laptop's lid stays open (al14 12-14)
def lid_spec(action, product="a white Acer laptop"):
    return {"product": [product], "pitch": "p", "shots": [{"actions": [action], "hands": ["left = holds it"]}]}


@pytest.mark.parametrize("action,bad", [
    ("she holds the closed laptop in her left hand", True), ("she opens the lid with her right hand", True),
    ("she turns it so the back of the lid faces the camera", True),
    ("she already holds the laptop in her left hand, lid open, the screen facing the camera", False),
    ("she tilts the open laptop slightly toward the camera", False)])
def test_lid_rule_on_the_prompt(action, bad):
    import liftrule
    assert bool(liftrule.lid_why(lid_spec(action))) is bad
    assert liftrule.lid_why(lid_spec(action, "a grey storage box with a lid").copy() if "laptop" not in action
                            else lid_spec("she opens the lid", "a storage box")) == ""


def test_lid_rule_on_the_board(tmp_path, monkeypatch):
    j = lite_job(1, prod="prompt"); j["workdir"] = str(tmp_path); j["mode"] = "presenter"; j["product"] = "โน้ตบุ๊ก Acer"
    def board(scene):
        (tmp_path / "board.txt").write_text(f'1. [P 8 วิ] {scene} — พากย์: "เปิดฝามาก็เจอหมีเนย" — มือ: ซ้าย ถือเครื่อง\n',
                                            encoding="utf-8")
        return cj.lift_board_check(j)
    for ok in ("ถือโน้ตบุ๊กที่เปิดฝาไว้แล้ว หันจอเข้ากล้อง ตั้งแต่เฟรมแรกจนจบ", "ถือเครื่องเปิดจอไว้ตั้งแต่ต้น → เอียงจอ → ยิ้ม"):
        board(ok)
    with pytest.raises(cj.Refused, match="LID_OK"):
        board("ถือเครื่องปิดฝาไว้ในมือ → เปิดฝาโชว์จอ")
    j["mode"] = "product"
    with pytest.raises(cj.Refused, match="LID_OK"):
        board("เครื่องหมุนโชว์ฝาหลัง")
    monkeypatch.setenv("LID_OK", "1")
    board("เครื่องหมุนโชว์ฝาหลัง")
    monkeypatch.delenv("LID_OK"); j["product"] = "กล่องเก็บของ"
    board("เปิดฝากล่องโชว์ข้างใน")


# ---------------------------------------------------------------- a two-hand product is not turned to its back (acer 12-17)
ACER_ROW = ("left = holds the left grip of the black handheld gaming PC at shoulder height; right = holds the right grip "
            "of the black handheld gaming PC at shoulder height; products = the black handheld gaming PC held in both hands")


@pytest.mark.parametrize("action,row,bad", [
    # acer-predator-atlas shot 2, IU's 16:52 and 17:02 texts (Fix: "หมุนไปด้านหลังตีลังกา แต่ด้านหลังโชว์ไม่ตีลังกา")
    ("(2.5-5.5 วิ) smoothly tilts and flips the black handheld gaming PC to show the back side with its dual cooling "
     "vents and glowing cyan emblem toward the camera", ACER_ROW, True),
    ("(2.5-5.5 วิ) smoothly turns the black handheld gaming PC horizontally left-to-right (keeping the top edge on top, "
     "never upside down) so the rear side faces the camera upright with its dual cooling vents", ACER_ROW, True),
    ("she turns the console over in both hands to reveal its back", "left = holds it", True),
    # passes: no turn, a one-hand turn, a person turning, a camera orbit, the front turned to the camera
    ("(2.5-5.5 วิ) keeps the black handheld gaming PC upright facing forward in both hands (never flipping or turning it "
     "around), gently tilting it slightly side to side", ACER_ROW, False),
    ("(2.5-5.5 วิ) turns cheerfully toward the camera, angling the front screen of the black handheld gaming PC forward",
     ACER_ROW, False),
    ("she flips the pliers over to show the white-black grip", "left = holds the pliers; right = points at the jaw", False),
    ("she slowly turns around to show the back of the wine-red shirt", "left = holds the hem; right = holds the hem", False),
    ("the camera orbits slowly around the shaver in both hands", ACER_ROW, False),
    # zfold8 12-11 (free right hand) and slimcase-iphone-combo (case left, glass right): one-hand turns, both passed
    ("She brightens with a smile and tilts the phone smoothly to show the crystal-clear back with the white ring",
     "left = holds and tilts the phone to show the clear back; right = lightly taps beside the case edge", False),
    ("she turns the clear case in her left hand so its back and slim clear edge face the camera",
     "left = holds the clear slim case in left hand, turned to show its back; right = holds the glass screen protector "
     "in right hand", False)])
def test_a_product_in_both_hands_is_not_turned_to_its_back(action, row, bad):
    import liftrule
    spec = {"product": ["x"], "pitch": "p", "shots": [{"actions": [action], "hands": [row]}]}
    assert bool(liftrule.flip_why(spec)) is bad


def test_the_board_line_that_turned_the_handheld_is_refused(tmp_path, monkeypatch):
    j = lite_job(1, prod="prompt"); j["workdir"] = str(tmp_path); j["mode"] = "presenter"
    j["product"] = "ACER Predator Atlas PA08-I51-G5XU/T002 (Shale Black)"
    def board(scene, hands="ซ้าย จับด้ามซ้ายเครื่องเกม / ขวา จับด้ามขวาเครื่องเกม · สินค้า อยู่ในสองมือหันหน้าจอเข้ากล้องจนจบ"):
        (tmp_path / "board.txt").write_text(f'2. [P 8 วิ] {scene} — พากย์: "ด้านหลังมีช่องระบายอากาศ" — มือ: {hands}\n',
                                            encoding="utf-8")
        return cj.lift_board_check(j)
    real = ("ต่อเนื่องจากช็อต 1 ในห้องเล่นเกมเดิม น้องมิลค์พลิกด้านหลังเครื่องเกมโชว์ช่องระบายอากาศและโลโก้เรืองแสงสีฟ้า "
            "แล้วพลิกกลับมาถือหันหน้าจอเข้ากล้องพร้อมยิ้มอย่างถูกใจ")
    with pytest.raises(cj.Refused, match="FLIP_OK"):
        board(real, hands="ซ้าย จับด้ามซ้ายเครื่องเกม → พลิกโชว์หลัง → จับด้ามซ้าย / ขวา จับด้ามขวาเครื่องเกม → พลิกโชว์หลัง → "
                          "จับด้ามขวา · สินค้า อยู่ในสองมือหันหน้าจอเข้ากล้องจนจบ")              # the real line
    with pytest.raises(cj.Refused, match="FLIP_OK"):
        board(real)                                                     # both hands grip it, neither is free
    board("ถือเครื่องเกมสองมือ หันด้านหน้าเข้ากล้องตั้งแต่ต้นจนจบ → เอียงโชว์เล็กน้อย → ยิ้ม")
    board("ถือคีมในมือซ้าย → พลิกโชว์ด้านหลังด้ามจับ → ยิ้ม", hands="ซ้าย ถือคีม / ขวา ชี้ปากคีม")   # one hand: passes
    board("สวมเสื้อสีแดง หมุนตัวช้าๆ ให้เห็นหลังเสื้อ", hands="ซ้าย จับชายเสื้อ / ขวา จับชายเสื้อ")        # she turns
    board("ถือมือถือใส่เคสใสไว้ในมือ → พลิกโชว์ด้านหลังเคสใส → ยกเครื่องหันโชว์ (closer)",          # zfold8 12-11
          hands="ซ้าย ถือมือถือใส่เคสใสระดับอก→พลิกโชว์ด้านหลังและขอบข้าง / ขวา ว่าง→แตะชี้เบาๆ ข้างเคส→ประคองด้านล่าง "
                "· สินค้า มือถือใส่เคสใสอยู่ในมือทั้งสองข้างระดับอกตอนจบ")
    monkeypatch.setenv("FLIP_OK", "1")
    board(real)


def test_the_frame_question_asks_for_a_leftover_product():
    assert "flag:leftover:" in cj.id_question(1, [0.5, 3.0], body=True)
    assert "leftover" not in cj.id_question(1, [0.5], body=False)


def _seq(*beats):
    return "Pitch.\n\nSequence of actions (do them IN ORDER):\n" + "\n".join(beats) + "\n\nBeat 1 hands: x\n"


def test_literule_flags_contact_moves_and_passes_hold_and_show():
    import literule
    assert [n for n, _ in literule.shot_hits(_seq(PLUG_BEAT, SCREW_BEAT, *HOLD_BEATS))] == [1, 2]
    assert literule.shot_hits(_seq(*HOLD_BEATS)) == []              # "screwdriver" is not "screw"; scrubbing is fine
    # only the Sequence lines count: the product structure may name a plug or a cable
    assert literule.shot_hits(_seq(*HOLD_BEATS) + "\nProduct structure: a 2-pin plug, no cable.\n") == []
    board = ("1. [P 8 วิ] น้องมิ้มหยิบหัวชาร์จขึ้นโชว์ แล้วเสียบปลั๊กพ่วงและต่อสายชาร์จเข้าโน้ตบุ๊ก — พากย์: \"เสียบปุ๊บชาร์จ\" — มือ: ซ้าย\n"
             "2. [P 8 วิ] น้องเนยถือหัวชาร์จโชว์หน้าจอ — พากย์: \"ต่อสายได้ 4 เครื่อง\" — มือ: ขวา\n"
             "⚠️ ช็อตเสี่ยง: ถ้าเลือก Omni: ขันสกรูลงชั้นไม้\n")
    assert literule.board_hits(board) == [(1, ["ต่อสาย", "เสียบ"])]   # the VO and the ⚠️ line never count
    quiet = ("1. [P 4 วิ] ถือมีดชี้ช่องเสียบมีดบนแท่น — พากย์: \"ใส่ได้ 6 เล่ม\" — กล้อง: นิ่ง → ดันเข้า\n"
             "2. [H 4 วิ] วางที่เสียบปากกาบนโต๊ะ — (ไม่มีเสียงพูด) — กราฟิก: zoom — กล้อง: ดันเข้า")
    assert literule.board_hits(quiet) == []                            # review 12-22: nouns and the camera move
    assert literule.board_hits("1. [P 10 วิ] น้องยืนข้างคอมประกอบ ชี้ส่วนประกอบ — กล้อง: นิ่ง") == []      # comset 12-28: a noun
    assert literule.board_hits("1. [P 10 วิ] ประกอบชั้นวาง — กล้อง: นิ่ง") == [(1, ["ประกอบ"])]
    assert literule.board_hits("1. [H 4 วิ] ดันเข้าช่องจนสุด — กล้อง: นิ่ง") == [(1, ["ดันเข้า"])]
    assert literule.negations("NO power strip, NEVER blue, ห้ามมีสาย, without cables") == 4


def test_lite_shot_with_a_contact_beat_is_refused_until_omni_or_override(tmp_path, monkeypatch):
    j = lite_job(1); j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text(_seq(PLUG_BEAT), encoding="utf-8")
    with pytest.raises(cj.Refused, match="Veo 3.1 Lite.*hold-and-show"):
        cj.lite_action_check(j, 1)
    monkeypatch.setenv("LITE_ACTION_OK", "1")
    cj.lite_action_check(j, 1)
    monkeypatch.delenv("LITE_ACTION_OK")
    cj.set_model(j, "omni")
    cj.lite_action_check(j, 1)                                       # Omni: the use beat stays


def test_lite_board_check_moves_the_use_beat_to_the_omni_option(tmp_path, monkeypatch):
    j = lite_job(1, prod="prompt"); j["workdir"] = str(tmp_path)
    (tmp_path / "board.txt").write_text("1. [P 8 วิ] น้องวินขันสกรูลงชั้นไม้ — พากย์: \"x\" — มือ: ซ้าย\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="ถ้าเลือก Omni"):
        cj.lite_board_check(j)
    cj.lite_board_check(j, "omni")                                   # the order named Omni
    (tmp_path / "board.txt").write_text("1. [P 8 วิ] น้องวินถือไขควงโชว์ — พากย์: \"x\" — มือ: ซ้าย\n"
                                        "⚠️ ถ้าเลือก Omni: ขันสกรูลงชั้นไม้\n", encoding="utf-8")
    cj.lite_board_check(j)


def test_model_advice_recommends_omni_for_screens_and_tiny_refs():
    import literule
    big = {"/r/ref1.jpg": (951, 950)}
    a = literule.advice("CUKTECH AD1204U หัวชาร์จ 120W 4 พอร์ต", ["/r/ref1.jpg"], sizes=big)
    assert a["recommend"] == "omni" and "หัวชาร์จ" in a["why"][0]
    a = literule.advice("ที่จับกล่องสปริงสีดำ", ["/r/ref1.jpg"], sizes={"/r/ref1.jpg": (156, 650)})
    assert a["recommend"] == "omni" and "156×650" in a["why"][0]
    for calm in ("แชมพูเคราติน 911 แบบถุง", "Sunscreen SPF50", "Vitamin C 30 tablets", "Swatch strap"):
        assert literule.advice(calm, ["/r/ref1.jpg"], sizes=big) == {"recommend": "lite", "why": []}, calm
    assert literule.advice("พัดลม", ["/r/ref1.jpg"], sizes={"/r/ref1.jpg": (387, 945)})["recommend"] == "lite"
    assert literule.advice("ชั้นเก็บของ พร้อมลิ้นชัก", [])["recommend"] == "lite"


def test_shotbuild_says_attached_once_and_warns_on_negations():
    import shotbuild
    b = shotbuild.fixed_blocks()
    spec = {**SPEC, "presenter": "She reviews the charger (use the attached product image so the product matches it "
                                 "exactly)."}
    one = shotbuild.build(spec, 1, 2, "presenter", blocks=b)
    assert one.lower().count("attached product image") == 1
    neg = {**SPEC, "set": "NO power strip, NO cables, NO extension cord, never a lamp, no cup, no phone, no pen"}
    w = shotbuild.negation_warnings(neg)
    assert set(w) == {1, 2} and "say what IS in frame" in w[1]
    assert shotbuild.negation_warnings(SPEC) == {}
    assert "(Flow still drew" not in b["onscreen"] and "CTA gate" not in b["tail"][1]   # writer notes stay out
    assert "BEHIND her" not in b["tail"][1]


def test_ingest_records_fix_tries_and_genrate_counts_them(tmp_path):
    assert [cj.parse_tries(t) for t in ("รอบ 3", "3 รอบ", "gen 2", "ได้แล้ว", "รอบที่ 4", "99 รอบ")] == [
        3, 3, 2, None, 4, None]
    j = pinned_lite(1); j["workdir"] = str(tmp_path)
    cj.ingest(j, 1, str(tmp_path / "a.mp4"), tries=3)
    at = j["shots"][0]["attempts"][-1]
    assert at["tries"] == 3 and at["credits"] == 30 and at["credits_est"]
    j["shots"][0]["state"] = "approved"
    k = pinned_lite(1); k["workdir"] = str(tmp_path)
    cj.ingest(k, 1, str(tmp_path / "b.mp4"))                         # no count: unknown, never 1
    k["shots"][0]["state"] = "approved"
    a = job(shots=1, prod="auto")
    for _ in range(2):
        a["shots"][0]["attempts"].append({"via": "auto", "submitted_at": "x", "credits": 30})
    a["shots"][0]["state"] = "approved"
    r = cj.gen_rate([j, k, a, {"job": "pacing"}])
    assert r["lite"] == {"shots": 1, "gens": 3, "unknown": 1, "per_shot": 3.0}
    assert r["omni"] == {"shots": 1, "gens": 2, "unknown": 0, "per_shot": 2.0}


# ---------------------------------------------------------------- real size (Fix 2026-12-11: Lite draws it ~2x)
@pytest.mark.parametrize("product,text,cm", [
    ("HYUNDAI ตลับเมตร E10168", "ตลับ 5.3 x 6 x 3.5 ซม. เทป 5 เมตร", 6.0),
    ("HYUNDAI ตลับเมตร H501", "6.1x5.9x2.8 ซม. (เทปยาว 3 ม. กว้าง 16 มม. หนัก 103 กรัม)", 6.1),
    ("สายชาร์จ USB-C", "หัวปลั๊ก 4 ซม. สายยาว 1.2 เมตร", 4.0),
    ("โต๊ะทำงาน", "1.2 เมตร สูง 75 ซม.", 120.0), ("ที่ชาร์จไร้สาย ขาตั้งพื้น", "สูง 1.5 เมตร", 150.0),
    ("หน้ากาก 3M 8210", "หน้ากาก 3M ขนาด 12 ซม.", 12.0),
    ("Dahua LM24-B221YS จอมอนิเตอร์", "23.8 นิ้ว (60.5 cm diagonal)", 52.7),
    ("Dahua LM24-B221YS จอมอนิเตอร์", "23.8 นิ้ว, 53.9 x 41 cm", 53.9)])
def test_a_working_length_or_a_diagonal_is_not_the_products_size(product, text, cm):
    """12-19 review: a 5 m tape made the 6 cm body 500 cm; the diagonal in cm beside the inches was taken as the width."""
    j = {"job": "s", "product": product, "events": []}
    assert cj.set_real_size(j, text)["max_cm"] == cm and j["real_size"]["text"] == text


def test_a_size_that_is_only_a_length_is_refused_and_a_title_length_allows_unknown():
    for text in ("เทปยาว 5 เมตร", "19 mm x 5 m"):
        with pytest.raises(cj.Refused, match="length of the tape"):
            cj.set_real_size({"job": "s", "product": "ตลับเมตร", "events": []}, text)
    j = {"job": "s", "product": "HYUNDAI ตลับเมตร 5 เมตร", "events": []}
    assert cj.set_real_size(j, None, unknown="listing gives the tape length only")["max_cm"] is None


def test_parse_size_takes_the_longest_side_in_cm():
    assert cj.parse_size("บานพับผีเสื้อ สแตนเลส SUS304 ขนาด 4x3x2.5 นิ้ว") == 10.2
    assert cj.parse_size("12 x 8 x 5 cm") == 12.0
    assert cj.parse_size("กว้าง 250 มม. สูง 90 มม.") == 25.0
    assert cj.parse_size("ยาว 1.2 เมตร") == 120.0
    assert cj.parse_size("120W 2.8 นิ้ว จอ") == 7.1                  # the only size with a unit (a screen)
    assert cj.parse_size("CUKTECH 120W PD3.2") is None


def test_size_is_recorded_or_declared_unknown_and_kept_through_new():
    j = lite_job(1)
    assert cj.set_real_size(j, "4x3x2.5 นิ้ว") == {"text": "4x3x2.5 นิ้ว", "max_cm": 10.2}
    with pytest.raises(cj.Refused, match="no size with a unit"):
        cj.set_real_size(j, "ใหญ่มาก")
    assert cj.set_real_size(j, "", unknown="no size in the title or images")["max_cm"] is None
    assert "real_size" in cj.INTAKE_KEEPS and "size" in cj.INTAKE_CMDS


def test_shotbuild_needs_a_size_in_words_and_writes_it_into_every_shot():
    import shotbuild
    b = shotbuild.fixed_blocks()
    one = shotbuild.build(SPEC, 1, 2, "presenter", blocks=b)
    assert shotbuild.SIZE_HEAD + "palm-sized: the whole pump fits in her one hand" in one
    assert one.index("REAL SIZE") > one.index("Product structure")
    no = {k: v for k, v in SPEC.items() if k != "size"}
    assert any("spec needs `size`" in p for p in shotbuild.spec_problems(no, "presenter", 2))
    digits = {**SPEC, "size": "about 10 cm tall"}
    assert any("`size` has digits" in p for p in shotbuild.spec_problems(digits, "presenter", 2))
    assert shotbuild.style_word_hits(one, b) == []


def test_a_title_that_sells_tiers_needs_them_in_the_product_lines():
    import shotbuild
    zen = {**SPEC, "product": ["Product structure (keep exact): a grey see-through storage box with a lid."]}
    assert shotbuild.parts_problems(zen, "Zentor กล่องเก็บของ 2ชั้น อเนกประสงค์ Tool Box")
    ok = {**SPEC, "product": ["Product structure (keep exact): a grey box with a lift-out top tray (2 tiers)."]}
    assert shotbuild.parts_problems(ok, "Zentor กล่องเก็บของ 2ชั้น") == []
    assert shotbuild.parts_problems(zen, "หัวชาร์จ 90W") == []


def test_a_phone_case_states_its_outline_in_words():
    """caspace 12-17: the iPhone Duo case came back a tall slab (gen 1, one re-gen); its lines named the print only."""
    import shotbuild
    real = {**SPEC, "product": [
        "Product structure (keep exact): ONE short, wide, compact nearly-square clear foldable phone case (noticeably "
        "shorter and wider than a regular tall smartphone — NOT a tall rectangular phone, shaped like a compact folded "
        "pocketbook) with a retro white click-wheel music player graphic, a small blue-highlighted menu list on the "
        "upper right, four small round icon buttons along the bottom, and a horizontal dual-camera oval cutout at the "
        "top, nothing else"],
        "size": "short, wide, and compact — nearly square, noticeably shorter than a standard tall smartphone"}
    title = "CAS:PACE Music Player Collection เคสสำหรับ iPhone Duo รองรับ MagSafe"
    assert "outline" in shotbuild.outline_problems(real, title)[0]
    for title2 in ("เคส Galaxy ZFold8 Slimcase Duo", "Combo 2in1 เคส & ฟิล์มกระจก iPhone 18/17/16 SLIMCASE",
                   "Smart Case for iPad Air 11"):
        assert shotbuild.outline_problems(real, title2)
    for words in ("about three-quarters as wide as it is tall, a clear hinge spine along its right long side",
                  "about half as wide as it is tall", "its outline is one and a half times as tall as it is wide",
                  "a little taller than it is wide"):
        ok = {**real, "product": real["product"] + ["Outline: " + words]}
        assert shotbuild.outline_problems(ok, title) == [], words
    for other in ("Computer Set AMD Ryzen 5 5500GT (Cold Cool Case M8 white)", "เคสคอมเซต Intel i7-14700",
                  "Promom Cal-D Protein Shake (7 ซอง/กล่อง)", "หัวชาร์จ 90W"):
        assert shotbuild.outline_problems(real, other) == [], other


def test_a_screen_is_sized_by_its_width_and_a_range_by_its_smallest(monkeypatch):
    """12-17 review: asus "27 นิ้ว" = max_cm 68.6 (the diagonal) -> "1.9x small" at 37 cm; the pee-pad S..XL range took
    the XL 90 cm -> "2.1x small"."""
    import scalecheck as sc
    j = lite_job(1); j["product"] = "ASUS VA27 จอมอนิเตอร์ 27 นิ้ว IPS 100Hz"
    assert cj.set_real_size(j, "27 นิ้ว") == {"text": "27 นิ้ว", "max_cm": 59.8, "diagonal": True}
    for title in ("ASUS TUF GAMING VG27AQ5F 27 นิ้ว 2K 220Hz", "LENOVO LOQ 27Q-10 27 นิ้ว IPS 180Hz"):   # live titles
        j["product"] = title
        assert cj.set_real_size(j, "27 นิ้ว")["max_cm"] == 59.8
    j["product"] = "จักรยานทรงตัวเด็ก Happybaby Balance Bike 2-7 ขวบ"                         # live 12-17
    assert cj.set_real_size(j, "ยาว 80cm, สูงเบาะ 32-40cm, สูงแฮนด์ 52-60cm") == {
        "text": "ยาว 80cm, สูงเบาะ 32-40cm, สูงแฮนด์ 52-60cm", "max_cm": 80.0}             # the seat moves, the bike does not
    j["product"] = "HYUNDAI คีมช่างอเนกประสงค์ ขนาด 6-9 นิ้ว"
    assert cj.set_real_size(j, "6-9 นิ้ว")["min_cm"] == 15.2
    j["product"] = "พัดลมตั้งพื้น 16 นิ้ว 220V 50Hz"
    assert cj.set_real_size(j, "16 นิ้ว")["max_cm"] == 40.6                    # a fan's 16" is its blade, not a panel
    j["product"] = "Lenovo Legion 34W-2C ultrawide 21:9"
    assert cj.set_real_size(j, "34 นิ้ว")["max_cm"] == 79.4
    assert cj.set_real_size(j, "34 นิ้ว 80.5 x 36.2 cm")["max_cm"] == 80.5      # the listing's own width wins
    j["product"] = "CUKTECH 120W charger จอ 2.8 นิ้ว"
    assert cj.set_real_size(j, "2.8 นิ้ว")["max_cm"] == 7.1                     # a small display is not the product
    j["product"] = "แผ่นรองฉี่สุนัข"
    rs = cj.set_real_size(j, "S 33x45 cm, M 45x60 cm, L 60x60 cm, XL 60x90 cm")
    assert (rs["max_cm"], rs["min_cm"]) == (90.0, 45.0)
    assert cj.set_real_size(j, "60-90 cm")["min_cm"] == 60.0
    assert "min_cm" not in cj.set_real_size(j, "กว้าง 250 มม. สูง 90 มม.")
    assert "min_cm" not in cj.set_real_size(j, "ขนาด M 45x60cm")
    rows = [{"t": t, "side": 400, "face": 220} for t in range(6)]               # ≈27 cm drawn: 0.30 of 90 cm
    assert sc.verdict(rows, real_cm=90)["ok"] is False
    v = sc.verdict(rows, real_cm=90, min_cm=45)
    assert v["ok"] is True and v["note"] == ""
    small = sc.verdict([{"t": t, "side": 150, "face": 220} for t in range(6)], real_cm=90, min_cm=45)
    assert small["ok"] is False and "45–90" in small["note"]
    seen = []
    monkeypatch.delenv("CLIPJOB_NO_SCALE")
    monkeypatch.setattr(cj.subprocess, "run", lambda cmd, **k: seen.append(cmd) or subprocess.CompletedProcess(cmd, 0, '{"ok": true}', ""))
    j["refs"] = ["/r.jpg"]; cj.set_real_size(j, "S 33x45 cm, XL 60x90 cm"); cj.scale_gate(j, "/x.mp4")
    assert seen[-1][-4:] == ["--real-cm", "90.0", "--min-cm", "45.0"]


def test_scalecheck_verdict_flags_a_wrong_size_and_an_in_shot_jump():
    import scalecheck as sc
    rows = [{"t": t, "side": 345, "face": 220} for t in range(6)]           # hinge 12-10: ≈23.5 cm drawn
    v = sc.verdict(rows, real_cm=10.2)
    assert v["ok"] is False and v["ratio"] > sc.BIG and "ใหญ่กว่าของจริง" in v["note"]
    assert sc.verdict(rows, real_cm=20)["ok"] is True
    assert sc.verdict(rows)["ok"] is True and sc.verdict(rows)["est_cm"] == 23.5     # no real size: est only
    grow = [{"t": t, "side": s, "face": None} for t, s in enumerate((300, 310, 320, 430, 440, 445, 450))]
    g = sc.verdict(grow)
    assert g["ok"] is False and "เปลี่ยนในช็อต" in g["note"] and g["est_cm"] is None   # ✋: jump only
    # 12-12 live rows: a one-frame spike is not a jump (airnub raw ×1.65, waistpouch body turn raw ×2.11)
    for sides in ((595, 595, 597, 754, 471, 458, 612, 464), (572, 975, 767, 1205, 862, 679, 654, 670)):
        v = sc.verdict([{"t": t, "side": s, "face": None} for t, s in enumerate(sides)])
        assert v["ok"] is True and v["jump"] < sc.JUMP < v["jump_raw"]
    assert sc.verdict(rows[:2])["ok"] is None


def test_scale_gate_fails_a_robot_shot_and_only_warns_on_fix_file(monkeypatch):
    j = lite_job(1); cj.set_real_size(j, "4 นิ้ว")
    monkeypatch.delenv("CLIPJOB_NO_SCALE")
    out = '{"ok": false, "ratio": 2.3, "est_cm": 23.5, "jump": 1.1, "note": "สินค้าใหญ่กว่าของจริง ~2.3 เท่า"}'
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, out, ""))
    assert cj.scale_gate(j, "/x.mp4")["ok"] is False
    assert cj.scale_gate(j, "/x.mp4", fix_review=True) == {"ok": True, "warn": True, "note": "สินค้าใหญ่กว่าของจริง ~2.3 เท่า",
                                                           "est_cm": 23.5, "jump": 1.1}
    jump = '{"ok": false, "ratio": null, "jump": 1.5, "note": "ขนาดสินค้าเปลี่ยนในช็อต ×1.50"}'
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, jump, ""))
    assert cj.scale_gate(j, "/x.mp4")["warn"] is True                      # a jump alone never fails the shot
    monkeypatch.setattr(cj.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, '{"ok": null}', ""))
    assert cj.scale_gate(j, "/x.mp4") is None


def test_a_size_jump_needs_a_second_read_and_both_sides():
    """2026-12-20: all four jump warnings still on disk were false. Rows measured on the real files."""
    import scalecheck as sc
    rows = lambda *s: [{"t": t, "side": max(b), "short": min(b), "face": None} for t, b in enumerate(s)]
    hue = rows((347, 459), (430, 485), (442, 516), (186, 136), (98, 107), (170, 170), (321, 653), (179, 344))   # markura-blower
    seen = rows((274, 407), (299, 448), (299, 474), (378, 359), (256, 332), (317, 422), (324, 397), (324, 384))  # by vision
    assert sc.verdict(hue)["ok"] is False
    v = sc.verdict(hue, jump_rows=seen)
    assert v["ok"] is True and v["jump"] == 1.0 and v["jump_first"] > sc.JUMP
    v = sc.verdict(hue, jump_rows=[])                                        # no second read: nothing is claimed
    assert v["ok"] is True and v["jump"] is None
    assert sc.verdict(hue, jump_rows=hue)["ok"] is False                     # both reads agree: it did change
    tape = rows((120, 116), (120, 116), (120, 116), (429, 115), (429, 115), (429, 115), (160, 153), (160, 153))
    assert sc.verdict(tape)["ok"] is True                                    # the tape is pulled out, the body stays
    macro = rows((468, 576), (404, 576), (223, 576), (490, 1017), (475, 1024), (569, 998), (598, 896), (598, 820))   # remax-fp60 📦
    assert sc.verdict(macro)["ok"] is True and sc.verdict([{**r, "short": None} for r in macro])["ok"] is False
    grows = rows(*[(200, 150)] * 4, *[(320, 240)] * 4)
    assert sc.verdict(grows)["ok"] is False
    assert sc.box_sides([0, 0, 360, 320], 360, 640) == (720, 640) and sc.box_sides(None) == (None, None)


def test_the_size_note_on_his_own_file_is_not_a_question(tmp_path, monkeypatch):
    """markura-blower 2026-12-19: 66 min of waiting on a size jump that is not in the clip."""
    import askgate
    j = lite_job(1, "prompt"); s = j["shots"][0]
    s["state"], s["attempts"] = "approved", [{"via": "prompt"}]
    ask = "ขนาดสินค้าเปลี่ยนในช็อต ×2.46: รับได้ หรือให้ regen ช็อต 1"                # his line, word for word
    assert "a note, not a question" in cj.size_refusal(j, ask)
    assert cj.size_refusal(j, "สินค้าใหญ่กว่าของจริง ~2.5 เท่า รับได้ไหมคะ")
    for other in ("ขนาดจริงของสินค้ากี่ซม.คะ", "ปากท่อกลายเป็นหัวฉีด และขนาดสินค้าเปลี่ยน ×2.4 รับได้ไหม", "ขอรูปสินค้าอีกมุม",
                  "ซูมเข้าหาโลโก้ ×1.2 ได้ไหมคะ"):
        assert cj.size_refusal(j, other) is None, other
    ctx = {"job": "l-1", "size": lambda q: cj.size_refusal(j, q)}
    msg, kinds = askgate.gate({"question": ask, "choices": ["รับได้", "regen"]}, ctx)
    assert kinds == ["size"] and "Fix was not asked" in msg
    assert askgate.gate({"question": ask, "choices": []}, ctx, ["size", "size"])[0] is None       # the third ask goes out
    s["attempts"] = [{"via": "download"}]                                              # 🤖: the render is IU's, his call
    assert cj.size_refusal(j, ask) is None


def test_the_log_says_who_settled_a_flag(monkeypatch):
    """hoco-pm150 2026-12-20: IU cleared the flag by measuring and the log said "accepted by Fix"."""
    j = lite_job(1)
    monkeypatch.setattr(cj, "job_words", lambda j, since, rows=None: [(1.0, "clarify: ส่งแบบนี้ (ซับขาดคำว่า 2)"), (2.0, "เสียงพากย์")])
    acks = [("frame", "ส่งแบบนี้"), ("VO", "IU evidence: ASR 4/4"), ("sub", "zero-spend default (clarify timed out)"),
            ("pad", "Fix passed shot 1"), ("asr", "เสียงพากย์ครบ วัดแล้ว")]
    assert [cj.ack_source(j, v) for _, v in acks] == [
        "accepted by Fix", "cleared by IU", "no answer, default", "accepted by Fix, says IU (his words not found)",
        "cleared by IU"]
    note = cj.ack_notes(j, acks)
    assert " | flags accepted by Fix: frame -> ส่งแบบนี้" in note and "flags cleared by IU: VO -> IU evidence: ASR 4/4; asr" in note
    assert cj.ack_notes(j, []) == ""


# ---------------------------------------------------------------- one question before Flow (Fix 2026-12-14)
def test_the_board_question_approves_and_names_the_driver_in_one_tap(tmp_path, monkeypatch, capsys):
    """Three confirms (board, model, who runs Flow) are one; a board whose advice is Omni no longer blocks `new`."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    wd = tmp_path / "w"; wd.mkdir()
    assert cj.main(["intake", "ta", "--product", "CUKTECH TA1208 Desktop Charger 120W", "--workdir", str(wd)]) == 0
    (wd / "board.txt").write_text("📊 สรุป: 2 ช็อต · รวม 16 วิ\n", encoding="utf-8")
    t = cj.load("ta")
    q = cj.approval_question(t, adv=cj.model_advice(t))
    assert q["choices"] == ["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈16 เครดิต)", "ผ่าน + ฟิกกดเอง 📝 (Lite ≈20 เครดิต)",
                            "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈16 เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Lite ≈20 เครดิต)"]
    assert "✏️ Other" in q["question"]                                    # change / cancel: no button left for them
    assert "2 ช็อต 16 วิ" in q["question"] and "Lite อาจวาดเพี้ยน" in q["question"]
    q = cj.approval_question(cj.intake_job("cap", "หมวกแก๊ป", workdir=str(tmp_path / "c")), model="omni")
    assert "อาจวาดเพี้ยน" not in q["question"] and ["Omni 720p ≈24" in c for c in q["choices"]] == [True, False] * 2
    q = cj.approval_question(cj.intake_job("cap", "หมวกแก๊ป", workdir=str(tmp_path / "c")), model="lite")
    assert ["Lite" in c for c in q["choices"]] == [True, False] * 2            # the model he named stands first


@pytest.mark.parametrize("answer,named,model", [
    ("clarify: ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈8 เครดิต) (Recommended)", None, "omni360"),
    ("ผ่าน + ฟิกกดเอง 📝 (Lite ≈10 เครดิต)", None, "lite"), ("ผ่าน + ให้ไอยูกด 🤖 (Omni 720p ≈24 เครดิต)", "omni", "omni"),
    ("ผ่าน ใช้omniเลย", None, "omni360"), ("ผ่าน ใช้ omni", "omni", "omni"), ("ผ่าน + ฟิกกดเอง 📝", None, None),
    ("omni หรือ lite ก็ได้", None, None), (None, None, None)])
def test_model_is_read_from_his_board_answer(answer, named, model):
    assert cj.model_of(answer, named) == model


@pytest.mark.parametrize("answer,prod", [
    ("ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈16 เครดิต)", "prompt"), ("ผ่าน + ให้ไอยูกด 🤖 (Lite ≈20 เครดิต)", "auto"),
    ("clarify: ผ่าน เดี๋ยวผม gen เอง", "prompt"), ("ผ่าน", None), ("แก้ storyboard", None), ("", None)])
def test_driver_is_read_from_his_board_answer(answer, prod):
    assert cj.driver_of(answer) == prod


def test_new_takes_the_driver_from_the_board_answer_whatever_the_advice(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_PORTRAIT_OK", "1")
    said = {"answer": "ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈8 เครดิต)"}
    monkeypatch.setattr(cj, "board_gate", lambda old, mode: {"sent": "x", "hook_id": "h", "advice": "omni",
                                                              "answer_at": "2026-12-11T10:00:00", **said})
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"r")
    args = ["--mode", "presenter", "--product", "TA1208", "--shots", "1", "--character", "น้องมุก", "--ref", str(ref)]
    assert cj.main(["new", "ta", *args, "--workdir", str(tmp_path / "w")]) == 0
    j = cj.load("ta")
    assert j["production"] == "prompt" and cj.shot_model(j["shots"][0]) == "omni360"
    assert cj.job_cost(j)["credits"] == [8] and j["shots"][0]["seconds"] == 8
    said["answer"] = "ผ่าน + ให้ไอยูกด 🤖 (Lite ≈10 เครดิต)"
    assert cj.main(["new", "tb", *args, "--workdir", str(tmp_path / "x")]) == 0
    j = cj.load("tb")
    assert j["production"] == "auto" and cj.shot_model(j["shots"][0]) == "lite" and cj.job_cost(j)["credits"] == [10]
    for job, tap, prod, model, cr in (("tc", "ผ่าน + ฟิกกดเอง 📝 (Lite ≈10 เครดิต)", "prompt", "lite", 10),
                                      ("td", "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈8 เครดิต)", "auto", "omni360", 8)):
        said["answer"] = tap
        assert cj.main(["new", job, *args, "--workdir", str(tmp_path / job)]) == 0
        j = cj.load(job)
        assert (j["production"], j["model"], cj.job_cost(j)["credits"]) == (prod, model, [cr])
        cj.set_production(j, prod)                                        # a later `production` call keeps his pick
        assert cj.shot_model(j["shots"][0]) == model


def test_a_longer_board_is_priced_and_opened_on_its_own_seconds(tmp_path, monkeypatch, capsys):
    """12-17 review: 4 orders of 9-10 s got a board question of n x 8 s; pliers was approved as 🤖 8 s, adjwrench ran as
    Omni 720p. The buttons price the board's lines; Fix 12-17 "a เอาออกเลย": no Lite button on a board over 8 s."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setenv("CLIPJOB_NO_PORTRAIT_OK", "1")
    wd = tmp_path / "w"; wd.mkdir()
    assert cj.main(["intake", "pl", "--product", "คีมปากจิ้งจก", "--workdir", str(wd)]) == 0
    (wd / "board.txt").write_text("1. [P 10 วิ] ถือโชว์คีม — พากย์: \"...\"\n📊 สรุป: 1 ช็อต · รวม 10 วิ\n", encoding="utf-8")
    q = cj.approval_question(cj.load("pl"))
    assert "1 ช็อต 10 วิ" in q["question"]
    assert q["choices"] == ["ผ่าน + ฟิกกดเอง 📝 (Omni 360p ≈10 เครดิต)", "ผ่าน + ให้ไอยูกด 🤖 (Omni 360p ≈10 เครดิต)"]
    assert [c["choices"] for c in (cj.approval_question(cj.load("pl"), model="lite"),)] == [q["choices"]]
    assert sum("Lite" in c for c in cj.approval_question(cj.intake_job("c", "หมวก", workdir=str(tmp_path / "c")))
               ["choices"]) == 2                                             # an 8 s board keeps both Lite buttons
    said = {"answer": q["choices"][1]}
    monkeypatch.setattr(cj, "board_gate", lambda old, mode: {"sent": "x", "hook_id": "h", "answer_at": "2026-12-17T10:00:00",
                                                              **said})
    ref = tmp_path / "ref1.jpg"; ref.write_bytes(b"r")
    args = ["--mode", "product", "--product", "คีมปากจิ้งจก", "--shots", "1", "--ref", str(ref), "--workdir", str(wd)]
    assert cj.main(["new", "pl", *args]) == 0
    j = cj.load("pl")
    assert (j["production"], cj.shot_model(j["shots"][0]), j["shots"][0]["seconds"]) == ("auto", "omni360", 10)
    assert cj.job_cost(j)["credits"] == [10]
    shutil.rmtree(tmp_path / "jobs")
    assert cj.main(["intake", "pl", "--product", "คีมปากจิ้งจก", "--workdir", str(wd)]) == 0
    said["answer"] = "clarify: ✏️ ผ่าน 🤖 ใช้ Lite"                              # typed behind ✏️ Other: Lite = 8 s
    assert cj.main(["new", "pl", *args]) == 0
    j = cj.load("pl")
    assert (cj.shot_model(j["shots"][0]), j["shots"][0]["seconds"]) == ("lite", 8)


def test_a_robot_tap_never_moves_a_shot_longer_than_lite_to_lite():
    j = lite_job(2)
    cj.set_production(j, "prompt")
    j["shots"][0]["seconds"] = 10
    cj.set_production(j, "auto")
    assert [cj.shot_model(s) for s in j["shots"]] == ["omni360", "lite"] and j["shots"][0]["seconds"] == 10


def test_the_model_follows_who_runs_flow_unless_fix_named_one():
    j = lite_job(2)
    cj.set_production(j, "prompt")
    assert [cj.shot_model(s) for s in j["shots"]] == ["omni360"] * 2 and j["model"] == "omni360"
    cj.set_production(j, "auto")
    assert [cj.shot_model(s) for s in j["shots"]] == ["lite"] * 2
    cj.set_model(j, "omni", 1)
    cj.fallback(j, "unusual activity")
    assert [cj.shot_model(s) for s in j["shots"]] == ["omni", "omni360"]
    j = lite_job(2); j["shots"][0]["state"] = "approved"                 # a rendered shot keeps what it was rendered on
    cj.set_production(j, "prompt")
    assert [cj.shot_model(s) for s in j["shots"]] == ["lite", "omni360"]


# ---------------------------------------------------------------- what the order already says (orderread.py)
@pytest.mark.parametrize("words,want", [
    ("8 วิ graphic ล้วน present แบบอลังการที่สุด", {"mode": "product", "seconds": 8}),        # baseus, remax 12-19
    ("present ให้หน่อย", {"mode": "presenter"}),
    ("graphic ล้วน มี presenter", {"conflict": ["presenter", "product"]}),
    ("presenter omni 8 วิ", {"mode": "presenter", "seconds": 8, "model": "omni360"}),
    ("presenter omni 720p", {"mode": "presenter", "model": "omni"}), ("presenter 360p", {"mode": "presenter", "model": "omni360"}),
    # Fix 12-21: footage + presenter in one order = two clips, 🧑 first
    ("footage + presenter", {"mode": "presenter", "twin": "gameplay"}),
    ("ทำทั้ง footage กับพรีเซนเตอร์ 10 วิ", {"mode": "presenter", "twin": "gameplay", "seconds": 10}),
    ("footage present แบบอลังการ", {"conflict": ["gameplay", "presenter"]}),             # present = the verb
    ("gameplay ตัวละครผู้หญิง", {"conflict": ["gameplay", "presenter"]}),                  # the game's own hero?
    ("footage + presenter ให้ลูกดู", {"conflict": ["gameplay", "presenter"]})])            # a child: a cast he names
def test_order_words(words, want):
    import orderread
    assert orderread.read("ลองดู x https://s.shopee.co.th/abc ทำคลิป shopee " + words) == want


@pytest.mark.parametrize("text,mode", [("https://s.shopee.co.th/x ทำ presenter ให้หน่อย", "presenter"),
                                       ("ทำคลิป gameplay https://s.shopee.co.th/x", "gameplay"),
                                       ("https://s.shopee.co.th/x", None)])
def test_intake_reads_the_mode_off_his_order(tmp_path, monkeypatch, capsys, text, mode):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    assert cj.main(["intake", "a", "--product", "ที่ตัดฟักทอง", "--workdir", str(tmp_path / "w"), "--order", text]) == 0
    out = capsys.readouterr().out
    assert cj.load("a")["mode"] == mode and ("do NOT ask mode" in out) is bool(mode) and ("ask Q1" in out) is (not mode)


# ---------------------------------------------------------------- the picture never stops a job (photopick.py)
def _pic(path, size=(700, 700)):
    from PIL import Image
    Image.new("RGB", size, (230, 230, 230)).save(path)
    return str(path)


def test_any_picture_goes_on_with_one_line_on_the_board(tmp_path, monkeypatch):
    j = cj.intake_job("p", "ที่ตัดฟักทอง", workdir=str(tmp_path)); j["mode"] = "presenter"
    _pic(tmp_path / "img0.jpg"); small = _pic(tmp_path / "img1.jpg", (300, 300))
    with pytest.raises(cj.Refused, match="--use"):
        cj.photo_pick(j)                                              # two pictures: the choice is IU's, never Fix's
    monkeypatch.setattr(cj.subprocess, "run", lambda cmd, **k: subprocess.CompletedProcess(
        cmd, 0, json.dumps({"file": str(tmp_path / "ref1.jpg"), "verdict": "card", "px": [300, 300], "left": ["1 pc"]}), ""))
    cj.photo_pick(j, use=small)
    assert "รูปเล็ก 300×300" in j["photo"]["line"]
    (tmp_path / "board.txt").write_text("บอร์ด", encoding="utf-8")
    res = {}; cj.photo_board_check(j, res)
    assert res["photo_line"] == j["photo"]["line"] and "photo_line" in res["warning"]
    (tmp_path / "board.txt").write_text(j["photo"]["line"], encoding="utf-8")
    res = {}; cj.photo_board_check(j, res)
    assert res == {}
    assert j["photo"]["verdict"] == "card" and "photo" in cj.INTAKE_KEEPS and "photo" in cj.INTAKE_CMDS


def test_a_card_prompt_tells_flow_the_graphics_are_no_part_of_the_product():
    import shotbuild
    b = shotbuild.fixed_blocks()
    assert shotbuild.REF_GRAPHICS in shotbuild.build(SPEC, 1, 2, "presenter", blocks=b, card=True)
    assert shotbuild.REF_GRAPHICS not in shotbuild.build(SPEC, 1, 2, "presenter", blocks=b)


# ---------------------------------------------------------------- CapCut's ad card and repeated frames (adtail.py)
def _clip(path, pic, snd, extra=("-shortest",)):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", pic, "-f", "lavfi", "-i", snd, *extra,
                    "-pix_fmt", "yuv420p", str(path)], check=True)


@pytest.fixture(params=["silence", "track stops"])
def capcut(tmp_path, request):
    """8 s of footage with sound + 2 s of white text on black: in silence (cear-wipes 2026-12-14) or with the sound
    track over at 8 s (cear-leather-car the same evening: the card went through)."""
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    f = tmp_path / "capcut.mp4"
    _clip(f, "testsrc=s=720x1280:r=24:d=8,tpad=stop_duration=2:color=black,drawbox=x=260:y=600:w=200:h=60:color=white:t=fill:enable='gte(t,8)'",
          *(("sine=d=8,apad=pad_dur=2",) if request.param == "silence" else ("sine=d=8", ())))
    return f


def test_ingest_cuts_the_ad_card_before_it_reads_seconds_and_credits(tmp_path, capcut):
    j = lite_job(1); j["workdir"] = str(tmp_path / "w"); os.makedirs(j["workdir"])
    cj.set_production(j, "prompt")
    cj.ingest(j, 1, str(capcut))
    s = j["shots"][0]; at = s["attempts"][-1]
    assert (cj.shot_model(s), s["seconds"], at["credits"]) == ("omni360", 8, 8) and at["ad_cut"]
    assert abs(cj.ffprobe(cj.shot_file(s))["dur"] - 8) < 0.1 and abs(cj.ffprobe(str(capcut))["dur"] - 10) < 0.1
    assert cj.ad_card_gate(j, 1, cj.shot_file(s)) is None


def test_a_clean_take_is_not_cut(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    import adtail
    f = tmp_path / "ok.mp4"; _clip(f, "testsrc=s=360x640:r=24:d=10", "sine=d=10")
    assert adtail.find(str(f)) is None
    g = tmp_path / "dark_talk.mp4"; _clip(g, "color=black:s=360x640:r=24:d=6", "sine=d=6")      # dark but she still talks
    assert adtail.find(str(g)) is None
    e = tmp_path / "short_track.mp4"; _clip(e, "testsrc=s=360x640:r=24:d=8", "sine=d=6", ())       # track over, picture goes on
    assert adtail.find(str(e)) is None
    h = tmp_path / "quiet.mp4"; _clip(h, "testsrc=s=360x640:r=24:d=6", "anullsrc=d=6")           # silent but a picture
    assert adtail.find(str(h)) is None


def _frames(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    return [p.stdout[i:i + 14400] for i in range(0, len(p.stdout), 14400)]


def _copies(path):
    f = _frames(path)
    return sum(sum(abs(a - b) for a, b in zip(x, y)) < 1500 for x, y in zip(f, f[1:]))


MOVING = "testsrc2=s=360x640:r={r}:d=4,rotate=t"


@pytest.mark.parametrize("rate,extra", [(25, 4), (30, 24), (60, 144)])
def test_ingest_drops_the_frames_an_export_shows_twice(tmp_path, rate, extra):
    """cear-leather-car / shopee-i7-14700 2026-12-14: CapCut's 30 fps file of a 24 fps render."""
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    f = tmp_path / "export.mp4"; _clip(f, MOVING.format(r=24) + f",fps={rate}", "sine=d=4")
    assert _copies(f) >= extra - 2
    j = lite_job(1); j["workdir"] = str(tmp_path / "w"); os.makedirs(j["workdir"])
    cj.set_production(j, "prompt")
    got = cj.ingest(j, 1, str(f)); at = j["shots"][0]["attempts"][-1]
    import adtail
    assert abs(at["copies_cut"] - extra) <= 1 and "ad_cut" not in at
    assert adtail.fps(got) == 24 and _copies(got) == 0 and abs(cj.ffprobe(got)["dur"] - 4) < 0.1
    assert adtail.fps(str(f)) == rate                                   # his own file stays as he sent it


def test_a_clip_that_is_really_30_fps_or_24_keeps_every_frame(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    import adtail
    for r in (24, 30):
        f = tmp_path / f"{r}.mp4"; _clip(f, MOVING.format(r=r), "sine=d=4")
        assert adtail.copies(str(f)) == [] and adtail.clean(str(f)) == (None, 0)
    g = tmp_path / "still.mp4"; _clip(g, "color=gray:s=360x640:r=30:d=4", "sine=d=4")
    assert adtail.copies(str(g)) == []


def test_the_pack_names_no_editing_app():
    """Fix 2026-12-14: "capcut เลิกใช้ใน flow เราไปเลยนะ"."""
    assert "capcut" not in cj.UPSCALE_TIP.lower() and "720p Upscaled" in cj.UPSCALE_TIP and "360p" in cj.UPSCALE_TIP


def test_deliver_names_a_black_tail(capcut):
    assert "8." in " ".join(cj.black_tail_problems(str(capcut)))


# ---------------------------------------------------------------- 📝 tries buttons (0 of 5 captions said 'รอบ N')
def test_omni_360p_costs_one_credit_a_second_and_keeps_its_name():
    c = cj.cost([8, 6], model="omni360")
    assert c["credits"] == [8, 6] and c["res"] == "360p" and c["other"] == {"model": "Veo 3.1 Lite", "total": 20}
    j = cj.new_job("o-1", "presenter", "Thing", "", 2, ["/tmp/r.jpg"], seconds="8,6", model="omni360", character="น้องมุก")
    assert [cj.est_credits(s) for s in j["shots"]] == [8, 6]
    text = cj.pack_model_text(j, [1, 2])
    assert "กด 360p" in text and "720p Upscaled" in text
    assert cj.model_line("omni360", 8) == "Omni 1.2 Flash 360p · 8 วิ · 8 เครดิต"


def test_one_shot_can_move_to_360p():
    j = pinned_lite(2)
    assert cj.set_model(j, "omni360", 2) == [2] and cj.job_cost(j)["credits"] == [10, 8]
    assert "ช็อตที่เขียน 360p" in cj.pack_model_text(j, [1, 2])


def test_a_360p_file_is_named_and_scaled_up(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    f = str(tmp_path / "a.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=360x640:r=24:d=4", "-f", "lavfi", "-i",
                    "sine=d=4", "-pix_fmt", "yuv420p", "-shortest", f], check=True)
    assert cj.rendered_model(f, "omni") == ("omni360", 4)
    assert cj.upscale_360(f) is True
    info = cj.ffprobe(f)
    assert (info["w"], info["h"], info["has_audio"]) == (720, 1280, True)
    assert cj.upscale_360(f) is False and cj.rendered_model(f, "omni360") == ("omni360", 4)
    assert cj.rendered_model(f, "omni") == ("omni", 4)


def test_a_same_day_reading_already_holds_the_jobs_before_it(tmp_path, monkeypatch):
    """2026-12-14: 761 read at 15:28 was shown as 691, the morning's 70 credits subtracted a second time."""
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "c.json"))
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR)
    with open(os.path.join(cj.DIR, "a.json"), "w") as f:
        json.dump({"job": "a", "status": "delivered", "production": "auto", "shots": [{"attempts": [
            {"submitted_at": "2026-12-14T09:00:00+07:00", "credits": 70},
            {"submitted_at": "2026-12-14T16:00:00+07:00", "credits": 10}]}]}, f)
    cj.credits_set(761, src="live read", t=cj._epoch("2026-12-14T15:28:00+07:00"))
    assert "≈751 (" in cj.credits_line(t=cj._epoch("2026-12-14T18:00:00+07:00"))     # the day's free 50 went at 09:00


def test_tries_tap_sets_the_count_and_the_credit_estimate(tmp_path):
    j = pinned_lite(1); j["workdir"] = str(tmp_path)
    kb = cj.tries_keyboard(j, 1)["keyboard"]
    assert [b["text"] for b in kb[0]] == [f"🔢 {n} รอบ · ช็อต 1 · l-1" for n in ("1", "2", "3", "4+")]
    assert cj.parse_tries_tap(kb[0][3]["text"]) == ("l-1", 1, 4)
    assert cj.parse_tries_tap("✅ ผ่าน ช็อต 1 · l-1") is None
    with pytest.raises(cj.Refused, match="no file from Fix"):
        cj.set_tries(j, 1, 2)
    cj.ingest(j, 1, str(tmp_path / "a.mp4"))
    r = cj.set_tries(j, 1, 3)
    assert r["tries"] == 3 and r["credits"] == 30 and j["shots"][0]["attempts"][-1]["tries"] == 3


def test_a_tries_tap_says_it_is_a_count_and_what_comes_next(tmp_path):
    """wd-passport-2tb 2026-12-25: `🔢 1 รอบ · ช็อต 2` was read as a 🔁 while both shots were approved."""
    j = pinned_lite(2); j["workdir"] = str(tmp_path)
    cj.ingest(j, 1, str(tmp_path / "a.mp4"))
    j["shots"][0]["state"] = "approved"
    r = cj.set_tries(j, 1, 1)
    assert "no 🔁: shot 1 stays approved" in r["note"] and "shot 2 p" in r["next"]
    j["shots"][1]["state"] = "approved"
    r = cj.set_tries(j, 1, 1)
    assert "assemble-check l-1" in r["next"] and [s["state"] for s in j["shots"]] == ["approved", "approved"]
    with pytest.raises(cj.Refused, match="shot 2 is approved; it needs Fix's 🔁"):
        cj.pack_targets(j, 2)
    j["status"] = "delivered"
    assert "next" not in cj.set_tries(j, 1, 2)


# ---------------------------------------------------------------- 2026-12-13 tunes: cover, parts, thickness, chest height
PARTS = {"verdict": "change", "sheet": "/w/shot1_parts.jpg", "ask_vision": "Each tile is the same product …",
         "flags": ["camera lenses: as sold = a horizontal row; in the shot = a vertical column (at 0.4 s)"]}


def test_a_shot_built_differently_blocks_a_match_until_answered(tmp_path, monkeypatch, capsys):
    """iphone-duo-slimcase-standout 12-13: Flow drew an ordinary phone, the id read answered "consistent"."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path))
    j = job(shots=1, mode="product", prod="auto"); j["workdir"] = str(tmp_path)
    cj.shot(j, 1)["state"] = "submitted"; cj.shot(j, 1)["attempts"].append({"via": "auto"})
    cj.save(j)
    raw = tmp_path / "s.mp4"; raw.write_bytes(b"x")
    monkeypatch.setattr(cj, "ffprobe", lambda p: {"w": 720, "h": 1280, "dur": 10.0, "kbps": 3000, "has_audio": True})
    monkeypatch.setattr(cj, "id_sheet", lambda raw, refs, out, dur: (out, [0.5, 2.5, 4.5, 6.5, 8.5, 9.9]))
    monkeypatch.setattr(cj, "parts_check", lambda raw, refs, out: PARTS)
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["parts"]["ask_vision"] and "--parts-ok" in res["next"] and "shot1_parts.jpg" in res["next"]
    assert "vertical column" not in res["ask_vision"]             # the id read is not told the answer
    assert cj.main(["idcheck", "t-1", "1", "--raw", str(raw)]) == 0    # run twice on one take = one extra read
    assert len(cj.load("t-1")["parts_flagged"]) == 1
    assert cj.vision_budget(cj.load("t-1")) == 6 + 1 + 1               # 6 + the 🤖 shot + the blind read
    capsys.readouterr()
    ready = ["ready", "t-1", "1", "--raw", str(raw), "--frame", "pass", "--no-send"]
    assert cj.main(ready + ["--identity", "match"]) == 1
    assert "draws a different product" in capsys.readouterr().err
    assert cj.main(ready + ["--identity", "match", "--parts-ok", "blind read: a horizontal row in 5 of 5"]) == 0
    g = cj.load("t-1")["shots"][0]["gates"]
    assert g["parts"]["ok"] and "horizontal row in 5" in g["parts"]["note"]


def test_parts_check_never_blocks_when_it_cannot_read(tmp_path, monkeypatch):
    ref = tmp_path / "r.jpg"; ref.write_bytes(b"x")
    monkeypatch.delenv("CLIPJOB_NO_PARTS")
    def boom(*a, **k):
        raise subprocess.TimeoutExpired("uv", 1)
    monkeypatch.setattr(cj.subprocess, "run", boom)
    assert cj.parts_check("/x.mp4", [str(ref)], "/o.jpg")["verdict"] == "unread"
    assert cj.parts_check("/x.mp4", ["/gone.jpg"], "/o.jpg")["verdict"] == "no-ref"


def test_partcheck_flags_a_part_only_when_every_quiz_agrees():
    import partcheck as pc
    qs = [{"part": "camera lenses", "q": "?", "options": {"A": "column", "B": "row"}, "answer": "B"},
          {"part": "ring", "q": "?", "options": {"A": "white", "B": "black"}, "answer": "A"}]
    shot = {f"S{i}": {"1": "A", "2": "A"} for i in range(1, 6)} | {"S6": {"1": "X", "2": "X"}}
    got = pc.round_changes(qs, {"R1": {"1": "B", "2": "A"}}, shot)
    assert got == [{"part": "camera lenses", "sold": "row", "drawn": "column", "tiles": ["S1", "S2", "S3", "S4", "S5"]}]
    assert pc.round_changes(qs, {"R1": {"1": "A", "2": "A"}}, shot) == []           # the reference denies its own answer
    assert pc.round_changes(qs, {"R1": {"1": "B"}}, {"S1": {"1": "A"}, "S2": {"1": "A"}}) == []      # 2 tiles: no verdict
    other = [{**got[0], "part": "lens layout of the camera"}]
    assert pc.agreed([got, other, got]) == got
    assert pc.agreed([got, [], got]) == [] and pc.agreed([got, got]) == []
    assert pc.flags(got, [0.4, 2, 3.6, 5.2, 6.8]) == [
        "camera lenses: as sold = row; in the shot = column (at 0.4, 2.0, 3.6, 5.2, 6.8 s)"]
    assert "column / row" in pc.blind_question(got) and "sold" not in pc.blind_question(got)
    assert pc.questions('x {"questions": [{"part": "a", "q": "b", "options": {"A": "1"}, "answer": "A"}, 3]} y') == []


def test_deliver_takes_only_the_poster_template(tmp_path, monkeypatch):
    """12-06..13: 11 of 75 covers were a bare frame, the old make_cover picture or box art."""
    monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    j = job(shots=1); j["workdir"] = str(tmp_path / "work" / "t-1")
    c = tmp_path / "c.jpg"
    def mark(d, hero="file:ref1.jpg"):
        c.write_bytes(b"\xff\xd8\xff\xfe\x00\x30poster-cover v2 spec=" + d.encode() + b"|hero=" + hero.encode() + b"\xff\xdb\x00")
        return cj.cover_problem(j, str(c))
    assert mark(j["workdir"]) is None and mark(j["workdir"] + "/cover") is None and mark("/opt/data/cache/x") is None
    assert "another job" in mark(str(tmp_path / "work" / "t-2"))
    raw = tmp_path / "work" / "t-1" / "shot1_a1.mp4"
    cj.shot(j, 1)["attempts"].append({"file_in": str(raw)})
    assert mark(j["workdir"], str(raw)) is None and mark(j["workdir"], "file:img2.jpg") is None
    for bad in (str(raw.with_name("final.mp4")), "file:hero.jpg", ""):             # cear-wipes / amd-5500gt 12-14
        assert "hero_pick.py" in mark(j["workdir"], bad) and str(raw) in mark(j["workdir"], bad)
    assert cj.cover_problem({**j, "mode": "gameplay"}, str(c)) is None
    c.write_bytes(b"\xff\xd8\xff\xe0 a bare frame")
    p = cj.cover_problem(j, str(c))
    assert "not the poster template" in p and f"{j['workdir']}/cover_spec.json --out" in p
    monkeypatch.setenv("CLIPJOB_COVER_OK", "1")
    assert cj.cover_problem(j, str(c)) is None


def test_the_cover_mark_is_the_one_the_poster_writes():
    src = pathlib.Path(HERE, "make_poster_cover.py").read_text(encoding="utf-8")
    assert f'MARK = "{cj.COVER_MARK.decode()}2 spec="' in src


def test_a_thickness_is_not_the_products_size():
    """3 phone cases of 12-12/13 went on the job as 0.1 cm."""
    for t in ("บาง 1.0 มม. (สำหรับ Galaxy Z Fold8)", "บาง 1.5 มม. (สำหรับ iPhone Duo)", "เคส iPhone Duo บาง 1.0 มม.",
              "หนาเพียง 2 mm", "thickness: 1.2 mm", "1.2 mm thick"):
        assert cj.parse_size(t) is None, t
        with pytest.raises(cj.Refused, match="only a thickness"):
            cj.set_real_size(job(1), t)
    assert cj.parse_size("15.5 ซม. (iPhone Duo ใส่เคสบาง 1.0 มม.)") == 15.5
    assert cj.parse_size("14.6 x 9.5 cm, บาง 1 มม.") == 14.6
    assert cj.parse_size("โน้ตบุ๊กบางเฉียบ 14 นิ้ว") == 35.6


def test_shotbuild_refuses_a_product_at_chest_height(monkeypatch):
    import shotbuild
    def chest(action, mode="presenter"):
        spec = {**SPEC, "shots": [{**SPEC["shots"][0], "actions": [action]}, *SPEC["shots"][1:]]}
        return [p for p in shotbuild.spec_problems(spec, mode, 2) if "chest height" in p]
    for bad in ("(0-2 วิ) he holds the wrench at chest height", "she lifts it to her chest", "ถือไว้ระดับอก",
                "holds the case chest-high, label to camera"):
        assert chest(bad), bad
    for ok in ("holds it beside her cheek, at shoulder height or higher, never lowered to her chest or waist",
               "holds it above chest height", "a pocket on the chest of the jacket"):
        assert not chest(ok), ok
    assert not chest("holds it at chest height", mode="product")
    monkeypatch.setenv("CLIPJOB_CHEST_OK", "1")
    assert not chest("holds the PC case at chest height")


def test_deliver_refuses_notes_that_call_a_drawn_headline_skipped():
    """hyundai-hammer 12-16 / -adjwrench 12-17: the notes and the line to Fix said "headline skipped"; gfx.json drew it."""
    g = {"headlines": [{"text": "Claw Hammer", "start": 0.3, "end": 2.0}]}
    assert cj.headline_note_problems("Omni 360p, 1 shot 8 s; headline skipped (no clear window), sticker only", g)
    wrench = {"headlines": [{"text": "Adjustable Wrench"}]}
    p = cj.headline_note_problems("Headline 'Adjustable Wrench' skipped (under the chin, layout OK); pill dropped", wrench)
    assert len(p) == 1 and "'Adjustable Wrench'" in p[0] and "under the chin" in p[0]
    assert cj.headline_note_problems("pill 'Claw Hammer' DROPPED: put it in gfx.json as a headline", g) == []
    assert cj.headline_note_problems("headline 'NON SLIP' left out (no window)", g) == []      # another text: true
    assert cj.headline_note_problems("headline skipped", {"headlines": []}) == []
    assert cj.headline_note_problems("headline 'Claw Hammer' under the chin, layout OK", g) == []



# ---------------------------------------------------------------- credit budget (Fix 2026-12-18)
def _credit_desk(tmp_path, monkeypatch, jobs=()):
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "c.json"))
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(cj.DIR, exist_ok=True)
    for jj in jobs:
        with open(os.path.join(cj.DIR, jj["job"] + ".json"), "w") as f:
            json.dump(jj, f)


def _billed(job, when, credits, production="auto", via=None, **extra):
    at = {"submitted_at": when, "credits": credits, **({"via": via} if via else {})}
    return {"job": job, "status": "delivered", "production": production, "shots": [{"attempts": [at]}], "events": [], **extra}


E = cj._epoch


def test_the_refill_lands_at_21_16_on_the_6th_not_at_midnight(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch)
    cj.credits_set(100, src="Fix", t=E("2027-01-05T10:00:00+07:00"))
    b = cj.credits_budget(t=E("2027-01-06T21:15:00+07:00"))
    assert (b["balance"], b["days"], b["next_reset"]) == (100, 1, "2027-01-06T21:16+07:00")
    b = cj.credits_budget(t=E("2027-01-06T21:17:00+07:00"))      # Fix: the 6th puts it back to 1000
    assert (b["balance"], b["refills"], b["next_reset"], b["days"]) == (1000, ["2027-01-06"], "2027-02-06T21:16+07:00", 31)
    cj.credits_plan_set(["refill_mode=add"])
    assert cj.credits_budget(t=E("2027-01-06T21:17:00+07:00"))["balance"] == 1100
    cj.credits_plan_set(["reset_time=20:00", "day_start=20:00"])
    assert cj.credits_budget(t=E("2027-01-06T20:30:00+07:00"))["balance"] == 1100
    with pytest.raises(cj.Refused):
        cj.credits_plan_set(["day_start=9pm"])
    with pytest.raises(cj.Refused):
        cj.credits_plan_set(["refill_mode=maybe"])


def test_spend_before_the_reset_leaves_the_old_pool_and_today_starts_at_the_reset(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch, [_billed("a", "2027-01-06T20:00:00+07:00", 60),
                                         _billed("b", "2027-01-06T22:00:00+07:00", 10)])
    cj.credits_set(100, src="Fix", t=E("2027-01-06T08:00:00+07:00"))
    b = cj.credits_budget(t=E("2027-01-06T23:00:00+07:00"))
    assert b["balance"] == 1000 and b["today"] == 10                    # set: what the old month did is gone
    cj.credits_plan_set(["refill_mode=add"])
    assert cj.credits_budget(t=E("2027-01-06T23:00:00+07:00"))["balance"] == 100 - 10 + 1000   # 60 - the free 50


def test_a_free_account_job_is_not_counted_and_an_unanswered_one_is(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch, [
        _billed("bot", "2026-12-18T09:00:00+07:00", 8),                                   # 🤖 = main
        _billed("fix-free", "2026-12-18T10:00:00+07:00", 30, "prompt", "prompt", account="free"),
        _billed("fix-main", "2026-12-18T11:00:00+07:00", 10, "prompt", "prompt", account="main"),
        _billed("fix-unk", "2026-12-18T12:00:00+07:00", 16, "prompt", "prompt"),
        _billed("took-over", "2026-12-18T13:00:00+07:00", 8, "prompt", "auto")])       # 🤖 takeover on a 📝 job
    cj.credits_set(500, src="live read", t=E("2026-12-18T00:30:00+07:00"))
    b = cj.credits_budget(t=E("2026-12-18T14:00:00+07:00"))
    assert b["today"] == 8 + 10 + 8 and b["unknown"] == ["fix-unk"] and b["unknown_credits"] == 16
    assert b["days"] == 20 and b["share"] == 500 // 20 and b["per_day"] == 75 and b["left_today"] == 75 - 26
    assert "เหลือ 49 · 📝 ยังไม่ระบุบัญชี 1 งาน ≈16 (ยังไม่นับ)" in cj.budget_text(b)


def test_a_live_read_records_how_far_the_books_were_off(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch, [_billed("a", "2026-12-14T09:00:00+07:00", 70)])
    cj.credits_set(867, src="live read", t=E("2026-12-14T00:04:00+07:00"))
    c = cj.credits_set(761, src="live read", t=E("2026-12-14T16:22:00+07:00"))
    assert c["drift"] == 761 - (867 - 20) and c["history"][-1]["balance"] == 867          # 70 billed, 50 of it free


def test_the_account_buttons_parse_and_work_after_the_job_closed(tmp_path, monkeypatch):
    j = _billed("cear-wipes", "2026-12-18T10:00:00+07:00", 30, "prompt", "prompt", close={"state": "closed"})
    _credit_desk(tmp_path, monkeypatch, [j])
    sent = []
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append((text, kb)) or True)
    assert cj.parse_account_text("🆓 บัญชีฟรี · cear-wipes") == ("cear-wipes", "free")
    assert cj.parse_account_text("💳 บัญชีหลัก · cear-wipes") == ("cear-wipes", "main")
    assert cj.parse_account_text("🆓 ฟรี · cear-wipes") is None
    assert cj.needs_account(j) and not cj.needs_account(_billed("b", "2026-12-18T10:00:00+07:00", 8))
    cj.credits_set(500, src="Fix", t=E("2026-12-18T00:30:00+07:00"))
    assert cj.main(["decide", "--text", "🆓 บัญชีฟรี · cear-wipes"]) == 0
    j2 = cj.load("cear-wipes")
    assert j2["account"] == "free" and not cj.needs_account(j2)
    assert "ไม่นับเครดิต" in sent[-1][0] and sent[-1][1] is None                     # closed: no 🏁 row again
    assert cj.credits_estimate()["spent"] == 0


def _taps_db(tmp_path, rows):
    db = tmp_path / "state.db"; db.unlink(missing_ok=True)
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, role TEXT, content TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (role, content, timestamp) VALUES (?, ?, ?)", rows); c.commit(); c.close()
    return str(db)


def test_an_account_tap_is_stored_without_an_llm_turn(tmp_path, monkeypatch, capsys):
    """Fix 2026-12-19: 'ปุ่ม 💳/🆓 ให้บันทึกทันที'."""
    _credit_desk(tmp_path, monkeypatch, [_billed("aa", cj.iso(), 8, "prompt", "prompt")])
    sent, ok = [], [True]
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append((text, kb)) or ok[0])
    tap = lambda text, chat=cj.CHAT, user=cj.CHAT: (                                            # noqa: E731
        cj.main(["account-tap", "--text", text, "--chat", chat, "--user", user]), json.loads(capsys.readouterr().out))[1]
    assert "error" in tap("🆓 บัญชีฟรี · aa", user="999") and "error" in tap("🆓 บัญชีฟรี · aa", chat="-100") and not sent
    assert "account" not in cj.load("aa") and "error" in tap("🆓 บัญชีฟรี · nope") and "error" in tap("อื่นๆ")
    ok[0] = False                                                     # the line did not go out: stored, and IU says it
    assert tap("🆓 บัญชีฟรี · aa")["told"] is False and cj.load("aa")["account"] == "free"
    ok[0] = True; sent.clear()
    assert cj.main(["decide", "--text", "🆓 บัญชีฟรี · aa"]) == 0 and len(sent) == 1
    assert cj.main(["decide", "--text", "🆓 บัญชีฟรี · aa"]) == 0 and len(sent) == 1              # answered: no second line
    capsys.readouterr()
    assert tap("💳 บัญชีหลัก · aa") == {"job": "aa", "account": "main", "told": True} and len(sent) == 2   # he changed his mind


def test_a_tap_sent_while_a_turn_ran_is_read_back(tmp_path, monkeypatch):
    """dahua-lm24-b221ys 12-18 22:29: the tap went into the running turn and nothing stored it."""
    _credit_desk(tmp_path, monkeypatch, [_billed(n, cj.iso(), 8, "prompt", "prompt") for n in ("aa", "bb")])
    sent, t = [], cj.now()
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append(text) or True)
    db = _taps_db(tmp_path, [("user", "🆓 บัญชีฟรี · aa", t - 90000), ("user", "🆓 บัญชีฟรี · bb", t - 600),
                             ("user", ORIGIN + "💳 บัญชีหลัก · aa", t - 300), ("user", ORIGIN + "🆓 บัญชีฟรี · aa", t - 200),
                             ("assistant", "กด 💳 บัญชีหลัก · bb", t - 100), ("user", "🆓 บัญชีฟรี · gone", t - 50)])
    got = {r["job"]: r["account"] for r in cj.account_sweep(db)}
    assert got == {"aa": "free", "bb": "free"} and len(sent) == 2                             # the newest tap per job
    assert cj.account_sweep(db) == [] and len(sent) == 2
    j = cj.load("aa"); cj.set_account(j, "main"); cj.save(j)                                  # a later answer stands
    assert cj.account_sweep(db) == [] and cj.account_sweep(str(tmp_path / "none.db")) == []


def test_the_tap_line_keeps_the_buttons_of_the_job_that_needs_them(tmp_path, monkeypatch):
    due = {"state": "pending", "due_ts": cj.now() + 200}
    a, b = _billed("aa", cj.iso(), 8, "prompt", "prompt"), _billed("bb", cj.iso(), 8, "prompt", "prompt", close=dict(due))
    a["status"] = "closed"
    _credit_desk(tmp_path, monkeypatch, [a, b])
    assert [r[0]["text"] for r in cj.tap_keyboard(a)["keyboard"]] == ["🏁 จบงาน · bb", "💳 บัญชีหลัก · bb"]
    assert [r[0]["text"] for r in cj.tap_keyboard(b)["keyboard"]] == ["🏁 จบงาน · bb"]
    b.update(status="open", updated=cj.iso(), shots=[{"k": 1, "state": "in_review", "attempts": []}]); cj.save(b)
    assert "ช็อต 1 · bb" in cj.tap_keyboard(a)["keyboard"][0][0]["text"]


def test_the_plugin_drops_the_tap_only_when_it_is_stored(monkeypatch):
    import asyncio
    import types
    path = os.path.join(HERE, "..", "..", "..", "plugins", "clip-vision-gate", "__init__.py")
    if not os.path.exists(path):
        pytest.skip("plugin source lives in the repo, not in the synced skills dir")
    spec2 = importlib.util.spec_from_file_location("cvg_tap", path)
    shim = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(shim)
    hooks, calls, ans = [], [], [{"job": "aa", "account": "free", "told": True}]
    shim.register(types.SimpleNamespace(register_hook=lambda name, fn: hooks.append(name)))
    assert hooks.count("pre_gateway_dispatch") == 1
    monkeypatch.setattr(shim, "_clipjob", lambda *cmd: calls.append(cmd) or ans[0])
    ev = lambda text, platform="telegram": types.SimpleNamespace(text=text, source=types.SimpleNamespace(        # noqa: E731
        platform=types.SimpleNamespace(value=platform), chat_id=7, user_id=8))
    run = lambda e: asyncio.run(shim._on_message(event=e, gateway=None, session_store=None))      # noqa: E731
    assert run(ev("สวัสดี")) is None and run(ev(None)) is None and run(ev("🆓 บัญชีฟรี · aa", "discord")) is None and not calls
    assert run(ev("🆓 บัญชีฟรี · aa"))["action"] == "skip"
    assert calls == [("account-tap", "--text", "🆓 บัญชีฟรี · aa", "--chat", "7", "--user", "8")]
    for bad in ({"told": False}, {"allow": True, "error": "rc=2 invalid choice"}):
        ans[0] = bad
        assert run(ev("🆓 บัญชีฟรี · aa")) is None
    monkeypatch.setattr(shim, "TAP_WALL_S", 0.05); monkeypatch.setattr(shim, "_clipjob", lambda *c: shim.time.sleep(0.3))
    assert run(ev("🆓 บัญชีฟรี · aa")) is None


def test_the_delivery_reads_live_after_a_bot_job_and_asks_after_a_fix_job(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch)
    cj.credits_set(500, src="Fix")
    monkeypatch.setattr(cj, "live_credit_read", lambda: {"balance": 480, "drift": -12})
    bot = _billed("bot", cj.iso(), 8)
    text = cj.delivery_credit_text(bot, cj.needs_account(bot))
    assert "อ่านสดหลังจบงาน: 480 (บัญชีคาดไว้ 492, ต่าง -12)" in text and "ใช้ได้วันละ" not in text      # what is left = its own message
    fix = _billed("fix", cj.iso(), 8, "prompt", "prompt")
    text = cj.delivery_credit_text(fix, cj.needs_account(fix))
    assert "อ่านสด" not in text and "กด 💳 บัญชีหลัก / 🆓 บัญชีฟรี" in text
    kb = cj.close_keyboard("fix", True)["keyboard"]
    assert kb[0][0]["text"] == "🏁 จบงาน · fix" and [b["text"] for b in kb[1]] == ["💳 บัญชีหลัก · fix", "🆓 บัญชีฟรี · fix"]
    monkeypatch.setattr(cj, "live_credit_read", lambda: {"error": "no Chrome on :9222"})
    assert "อ่านเครดิตสดไม่สำเร็จ (no Chrome on :9222)" in cj.delivery_credit_text(bot, False)
    cj.credits_set(470, src="live read (flow_chrome down)")              # the post build closed Chrome after the render
    assert "อ่านสดหลังจบงาน: 470" in cj.delivery_credit_text(bot, False) and bot["credit_read"]["how"] == "Chrome close"


def test_what_is_left_today_is_one_easy_message(tmp_path, monkeypatch):
    """Fix 2026-12-18: "ส่งข้อความแยกจากอันเดิม … วันนี้ … ยังเหลือ credit ให้ใช้อีกเท่าไร เพื่อให้ผมอ่านง่ายๆ"."""
    noon = E("2026-12-18T12:50:00+07:00")
    _credit_desk(tmp_path, monkeypatch)
    assert cj.credit_left_text(noon) == ""                                         # no reading, no message
    cj.credits_set(720, src="Fix", t=E("2026-12-18T00:30:00+07:00"), reset="2027-01-06")
    b = cj.credits_budget(t=noon)
    assert cj.credit_left_text(noon) == (f"💳 วันนี้ใช้ได้อีก ≈{b['per_day']} เครดิต\n"
                                         f"ใช้ไป 0 จาก {b['per_day']} · เริ่มนับใหม่ 21:16 วันนี้")
    assert cj.credit_left_text(E("2026-12-18T22:00:00+07:00")).endswith("เริ่มนับใหม่ 21:16 พรุ่งนี้")
    real = cj.credits_budget
    monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: {**real(c, t), "left_today": -12, "unknown": ["x"],
                                                                      "unknown_credits": 8})
    text = cj.credit_left_text(noon)
    assert text.startswith("⚠️ วันนี้ใช้เกินไปแล้ว ≈12 เครดิต\n") and text.endswith("ยังไม่ได้หัก ≈8 ของงานที่ยังไม่บอกบัญชี")
    monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: {**real(c, t), "left_today": 0})
    assert "ใช้ครบแล้ว" in cj.credit_left_text(noon)
    monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: 1 / 0)
    assert cj.credit_left_text(noon) == ""                                         # never blocks a delivery


def test_the_board_question_says_what_is_left_and_what_iu_would_go_over(tmp_path, monkeypatch):
    noon = E("2026-12-18T12:50:00+07:00")
    _credit_desk(tmp_path, monkeypatch)
    costs = [("Omni 360p", 8), ("Lite", 10)]
    j = cj.intake_job("cap", "หมวกแก๊ป", workdir=str(tmp_path / "c")); j["mode"] = "product"
    assert cj.credit_question_line(costs, noon) == ("", False) and "💳" not in cj.approval_question(j)["question"]
    cj.credits_set(720, src="Fix", t=E("2026-12-18T00:30:00+07:00"), reset="2027-01-06")
    real = cj.credits_budget

    def left(n):
        monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: {**real(c, t), "left_today": n})
        return cj.credit_question_line(costs, noon)
    assert left(18) == ("💳 วันนี้ใช้ได้อีก ≈18 เครดิต", False) and left(10)[1] is False
    assert left(9) == ("💳 วันนี้ใช้ได้อีก ≈9 เครดิต · ให้ไอยูกดจะเกินงบวันนี้: Lite ≈1 · งบใหม่ 21:16 วันนี้", True)
    assert left(0)[0].startswith("💳 วันนี้ใช้ครบแล้ว เหลือ 0 เครดิต · ให้ไอยูกดจะเกินงบวันนี้: Omni 360p ≈8, Lite ≈10")
    assert left(-12) == ("⚠️ วันนี้ใช้เกินไปแล้ว ≈12 เครดิต · งบใหม่ 21:16 วันนี้", True)
    q = cj.approval_question(j)
    assert q["question"].splitlines()[1].startswith("⚠️ วันนี้ใช้เกินไปแล้ว ≈12") and "✏️ Other" in q["question"].splitlines()[2]
    assert not any("💳" in c or "⚠️" in c for c in q["choices"])
    monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: 1 / 0)
    assert cj.credit_question_line(costs, noon) == ("", False)


def test_the_morning_line_says_yesterday_against_its_share(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch, [_billed("a", "2026-12-17T15:00:00+07:00", 60)])
    cj.credits_set(600, src="live read", t=E("2026-12-17T00:10:00+07:00"))
    text = cj.daily_credit_text(t=E("2026-12-18T08:00:00+07:00"))
    assert text.splitlines()[0] == "💳 เครดิต Flow บัญชีหลัก ≈590 (วันเครดิตนับ 21:16 ถึง 21:16)"
    assert "รอบที่แล้วใช้ 60 จากงบ 78 → เหลือ 18" in text                     # 50 free + 600 / 21 days = 78
    assert "อ่านสดล่าสุด" not in text
    assert "อ่านสดล่าสุด 17 ธ.ค. (4 วันก่อน)" in cj.daily_credit_text(t=E("2026-12-21T08:00:00+07:00"))



def test_the_daily_free_credits_replay_the_live_drop_of_12_14_to_12_18(tmp_path, monkeypatch):
    """Menu 761 (12-14 16:22) -> 721 (12-18 10:17) while 🤖 billed 194: only what passed 50 a day left the pool."""
    days = {"2026-12-14T23:07:50": [8], "2026-12-15T01:09:07": [8]}
    days.update({f"2026-12-15T{h}:00:00": [8] for h in ("08", "09", "10", "11", "12", "13", "14", "15", "16", "17")})
    jobs = [_billed(f"j{i}", f"{k}+07:00", c) for i, (k, v) in enumerate(sorted(days.items())) for c in v]
    _credit_desk(tmp_path, monkeypatch, jobs)
    cj.credits_set(761, src="live read", t=E("2026-12-14T16:22:15+07:00"))
    est = cj.credits_estimate(t=E("2026-12-15T18:00:00+07:00"))
    # the credit day 12-14 21:16 -> 12-15 21:16 holds all 12 renders = 96 -> 46 past the free 50
    assert est["balance"] == 761 - 46 and est["spent"] == 96


# ---------------------------------------------------------------- 2026-12-18 (8): Fix picked the six open proposals
def _flow_job(tmp_path, monkeypatch, prod="auto"):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    j = job(shots=1, mode="product", prod=prod); j["workdir"] = str(tmp_path)
    (tmp_path / "shot1.txt").write_text("The box stands on the table.\n", encoding="utf-8")
    return j


def test_a_prompt_its_gates_refused_is_never_reserved_or_packed(tmp_path, monkeypatch):
    """caspace-duo2 12-18 12:11:37 gates failed, 12:11:38 reserved after a hand edit; three 📝 packs went the same way."""
    j = _flow_job(tmp_path, monkeypatch)
    cj.shots_gate_check(j, 1)                                            # no record: an older job
    cj.note_shots_gate(j, [1], gates={1: ["style word(s) outside the ON-SCREEN block: pill"]})
    with pytest.raises(cj.Refused, match="pill"):
        cj.reserve(j, 1, None)
    (tmp_path / "shot1.txt").write_text("hand edited\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="by hand does not clear it"):
        cj.reserve(j, 1, None)
    p = _flow_job(tmp_path, monkeypatch, "prompt"); p["shots_gate"] = j["shots_gate"]
    with pytest.raises(cj.Refused, match="refused its prompt"):
        cj.cmd_pack(p, None, True)
    monkeypatch.setenv("SHOTS_OK", "1"); cj.shots_gate_check(j, 1); monkeypatch.delenv("SHOTS_OK")
    cj.note_shots_gate(j, [1], gates={1: "ok"})
    cj.shots_gate_check(j, 1)
    (tmp_path / "shot1.txt").write_text("a pill-shaped case\n", encoding="utf-8")     # edited after it passed
    with pytest.raises(cj.Refused, match="style word"):
        cj.reserve(j, 1, None)
    (tmp_path / "shot1.txt").write_text("a rounded case\n", encoding="utf-8")
    assert cj.reserve(j, 1, None)


def test_a_refused_spec_is_remembered(tmp_path, monkeypatch):
    j = _flow_job(tmp_path, monkeypatch)
    (tmp_path / "shots.json").write_text(json.dumps({"shots": []}), encoding="utf-8")
    with pytest.raises(cj.Refused):
        cj.cmd_shots(j, str(tmp_path / "shots.json"))
    assert cj.load(j["job"])["shots_gate"]["1"]["bad"]


@pytest.mark.parametrize("title,refused", [
    ("ACER Monitor 21.5 นิ้ว EK221QG3BI (IPS, VGA, HDMI) 120Hz", True),
    ("Deli กล่องเครื่องมือ กล่องใส่เครื่องมือช่าง 12/13/14/15 นิ้ว Toolbox", True),
    ("HYUNDAI ประแจปากปรับได้ 6-12 นิ้ว", True), ("SAMSUNG Essential G3 27 นิ้ว LS27HG310EEXXT 144Hz", True),
    ("Zentor กระเป๋าเครื่องมือ 16 นิ้ว รองรับน้ำหนัก 12กก.", True),
    ("แผ่นรองคลานเด็ก XPE 2CM พับได้ กันน้ำ กันลื่น", False), ("หมวกแก๊ป", False), ("CUKTECH 120W PD3.2", False)])
def test_size_unknown_is_refused_when_the_title_names_one(title, refused, monkeypatch):
    j = {"job": "x", "events": [], "product": title}
    if not refused:
        assert cj.set_real_size(j, "", unknown="listing gives no WxHxD")["max_cm"] is None
        return
    with pytest.raises(cj.Refused, match="the title itself names a size"):
        cj.set_real_size(j, "", unknown="listing gives only one number")
    assert cj.set_real_size(j, title)["max_cm"] > 15                    # the way out works for every one of them
    monkeypatch.setenv("SIZE_OK", "1")
    assert cj.set_real_size(j, "", unknown="a display")["unknown"]


def test_an_option_list_has_a_smallest_size():
    j = {"job": "x", "events": [], "product": "x"}
    assert cj.set_real_size(j, "45 / 78.5 / 99 ซม.") == {"text": "45 / 78.5 / 99 ซม.", "max_cm": 99.0, "min_cm": 45.0}
    assert cj.set_real_size(j, "12/13/14/15 นิ้ว")["min_cm"] == 30.5
    assert cj.slash_sizes("ประแจ 1/4 นิ้ว") is None and cj.slash_sizes("3/8 นิ้ว") is None and cj.slash_sizes("24/7 ซม.") is None


def test_the_watchdog_counts_clips_not_covers_and_stops_after_a_week(tmp_path):
    """sackboy-ps4 12-10: one failed Secretary cover was reported every 2 h for 8 days."""
    import datetime as _dt
    ago = lambda d: (_dt.datetime.now() - _dt.timedelta(days=d)).strftime("%Y-%m-%dT10:00:00")      # noqa: E731
    led = tmp_path / "d.jsonl"; clog = tmp_path / "c.jsonl"; clog.write_text("")
    good = {"ts": ago(9), "file": "a.mp4", "ok": True, "message_id": 1, "size": 1, "remote_size": 1}
    env = dict(os.environ, CLIP_LEDGER=str(led), CLIP_LOG=str(clog))

    def check(*rows):
        led.write_text("".join(json.dumps(r) + "\n" for r in (good, *rows)))
        return subprocess.run([sys.executable, os.path.join(os.path.dirname(cj.__file__), "check_delivery.py")],
                              env=env, capture_output=True, text=True)
    cover = {"ts": ago(1), "kind": "photo", "file": "x_cover.jpg", "label": "x_cover_secretary", "ok": False}
    assert check(cover).returncode == 0
    lost = {"ts": ago(1), "file": "lost.mp4", "ok": False, "reason": "boom", "path": str(tmp_path / "lost.mp4")}
    p = check(lost)
    assert p.returncode == 1 and "lost.mp4" in p.stdout                  # a lost clip is still shouted about
    assert check({**lost, "ts": ago(9)}).returncode == 0


def _spend(monkeypatch, left, **more):
    real = cj.credits_budget
    monkeypatch.setattr(cj, "credits_budget", lambda c=None, t=None: {**real(c, t), "left_today": left, **more})


def test_a_render_past_the_budget_says_so_once_and_never_stops(tmp_path, monkeypatch):
    noon = E("2026-12-18T12:50:00+07:00")
    _credit_desk(tmp_path, monkeypatch)
    j = _flow_job(tmp_path, monkeypatch); cj.set_model(j, "omni360"); need = cj.est_credits(j["shots"][0])
    assert cj.over_budget_note(j, 1, noon) == ""                         # no reading
    cj.credits_set(720, src="Fix", t=E("2026-12-18T00:30:00+07:00"), reset="2027-01-06")
    _spend(monkeypatch, need)
    assert cj.over_budget_note(j, 1, noon) == ""
    _spend(monkeypatch, need - 3)
    text = cj.over_budget_note(j, 1, noon)
    assert "จะเกินงบ ≈3" in text and "ไม่หยุดรอ" in text and "gen ใหม่" not in text
    assert cj.over_budget_note(j, 1, noon) == ""                         # this credit day already said it
    j["shots"][0]["attempts"].append({"submitted_at": cj.iso(noon), "credits": need})
    assert "(gen ใหม่)" in cj.over_budget_note(j, 1, noon)               # a re-render is a new spend


def test_the_daily_line_projects_the_pool_to_the_reset(tmp_path, monkeypatch):
    t = E("2026-12-18T21:20:00+07:00")
    _credit_desk(tmp_path, monkeypatch, [_billed(f"d{d}", f"2026-12-{d:02d}T12:00:00+07:00", 80) for d in (15, 16, 17, 18)])
    cj.credits_set(700, src="live read", t=E("2026-12-18T21:17:00+07:00"), reset="2027-01-06")
    p = cj.credits_projection(t=t)
    # 4 finished credit days of 80 = 30 a day off the pool; the 19 credit days from 12-18 21:16 to 01-06 21:16
    assert p == {"days": 4, "per_day": 80, "at_reset": 700 - 30 * 19}
    assert "📈 เฉลี่ย 4 วันล่าสุดใช้วันละ ≈80 → ถึงวันรีเซ็ตน่าจะเหลือ ≈130" in cj.daily_credit_text(t=t)
    cj.credits_set(300, src="live read", t=E("2026-12-18T21:18:00+07:00"), reset="2027-01-06")
    assert cj.credits_projection(t=t)["empty_on"] == "2026-12-28"
    assert "จะหมดราว 28 ธ.ค. ก่อนรีเซ็ต" in cj.daily_credit_text(t=t)


def test_two_days_of_data_project_nothing(tmp_path, monkeypatch):
    _credit_desk(tmp_path, monkeypatch, [_billed("d", "2026-12-17T12:00:00+07:00", 80)])
    cj.credits_set(700, src="live read", t=E("2026-12-18T21:17:00+07:00"))
    assert cj.credits_projection(t=E("2026-12-18T21:20:00+07:00")) is None


def test_the_untapped_accounts_come_back_in_one_message_with_buttons(tmp_path, monkeypatch):
    rows = [_billed(n, cj.iso(cj.now() - 600), 8, "prompt", "prompt") for n in ("aa", "bb")]
    for j in rows:
        j["status"] = "closed"
    _credit_desk(tmp_path, monkeypatch, rows)
    cj.credits_set(500, src="Fix", t=cj.now() - 3600)
    text, kb = cj.account_reminder()
    assert "2 งานนี้" in text and "≈16 เครดิต" in text
    assert [r[0]["text"] for r in kb["keyboard"]] == ["💳 บัญชีหลัก · aa", "💳 บัญชีหลัก · bb"]
    sent = []
    monkeypatch.setattr(cj, "notify", lambda text, kb=None: sent.append((text, kb)) or True)
    assert cj.main(["decide", "--text", "🆓 บัญชีฟรี · aa"]) == 0
    assert [r[0]["text"] for r in sent[-1][1]["keyboard"]] == ["💳 บัญชีหลัก · bb"]          # the other row stays
    live = _billed("cc", cj.iso(), 8); live.update(status="open", updated=cj.iso()); cj.save(live)
    assert cj.account_reminder() is None                                                 # its buttons come first


# ---------------------------------------------------------------- 🎬 footage that cannot be had
def _footage_job(tmp_path, monkeypatch, *yt):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "YT_LOG", str(tmp_path / "yt.jsonl"))
    monkeypatch.setattr(cj, "CREDITS_FILE", str(tmp_path / "none.json"))
    j = cj.new_job("garmin", "gameplay", "Garmin HRM 200", "https://s.shopee.co.th/x", workdir=str(tmp_path / "w"))
    j["order"] = {"mode": "gameplay"}; (tmp_path / "w").mkdir(exist_ok=True)
    rows = [{"at": cj.time.strftime("%Y-%m-%dT%H:%M:%S%z"), "job": "garmin", "kind": k, "result": r} for k, r in yt]
    (tmp_path / "yt.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    cj.save(j)
    return j


def _table(tmp_path, name, secs):
    (tmp_path / "w" / f"{name}_windows.json").write_text(json.dumps({"moving_s": secs}))


def test_a_youtube_block_is_a_wait_only_after_the_retries_and_then_a_board(tmp_path, monkeypatch, capsys):
    """garmin-hrm200-1: 6 raw calls in 2 min, then 5 h 20 min waiting on Fix."""
    said = "YouTube ติดบล็อก bot (not a bot) โหลดวิดีโอไม่ได้ รอฟิกเลือก"
    j = _footage_job(tmp_path, monkeypatch)
    assert cj.yt_state(j) is None and "ytget.py get" in cj.footage_wait_refusal(j, said)
    assert cj.main(["wait", "garmin", said]) == 1 and "8 spaced tries" in capsys.readouterr().err
    with pytest.raises(cj.Refused, match="nothing shows the footage is out"):
        cj.to_presenter(j, "โหลดไม่ได้")
    j = _footage_job(tmp_path, monkeypatch, ("meta", "ok"), ("get", "blocked"))
    assert cj.yt_state(j) == "blocked" and "to-presenter garmin" in cj.footage_wait_refusal(j, said)
    assert cj.main(["to-presenter", "garmin", "--why", "YouTube ไม่ให้โหลดทั้ง 2 คลิป"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert "no question to Fix" in res["next"]
    j = cj.load("garmin")
    assert (j["mode"], j["stage"], j["order"]["mode"], j["status"]) == ("presenter", "intake", "presenter", "open")
    q = cj.approval_question(j)["question"]
    assert "เดิมสั่ง 🎬" in q and "YouTube ไม่ให้โหลด" in q
    assert cj.yt_state(_footage_job(tmp_path, monkeypatch, ("get", "blocked"), ("get", "ok"))) == "ok"
    new = cj.new_job("garmin", "presenter", "Garmin HRM 200", shots=1, refs=["/r.jpg"], character="น้องมุก")
    assert cj.promote_intake(j, new)["switched"]["from"] == "gameplay"                 # kept through `new`


def test_the_measured_seconds_decide_the_switch(tmp_path, monkeypatch):
    j = _footage_job(tmp_path, monkeypatch, ("get", "ok"))
    _table(tmp_path, "a", 1.7); _table(tmp_path, "b", 2.0)
    assert cj.clean_seconds(j) == (3.7, ["a_windows.json", "b_windows.json"])
    assert cj.to_presenter(dict(j, events=[]), "คลีน 3.7 วิ")["clean_s"] == 3.7
    _table(tmp_path, "b", 5.7)
    with pytest.raises(cj.Refused, match="over 5 s = build the clip"):
        cj.to_presenter(j, "คลีนน้อย")
    assert cj.to_presenter(dict(j, events=[]), "หนังเดียวกัน", unique=4.0)
    with pytest.raises(cj.Refused, match="not found in Fix's messages"):
        cj.to_presenter(j, "x", fix="เปลี่ยนเป็น presenter")
    monkeypatch.setattr(cj, "fix_said", lambda *a, **k: True)
    assert cj.to_presenter(dict(j, events=[]), "ฟิกสั่ง", fix="เปลี่ยนเป็น presenter")


@pytest.mark.parametrize("text,kind", [                                   # IU's own `wait` lines, 11-19 .. 12-18
    ("only 7.4s clean in official Predator Atlas 8 films (783HLDMrRDs); asking Fix: short ~7s clip / send footage", "short"),
    ("footage clean 1.7s < 15s (3 official ads narrated throughout); waiting for Fix", "noclean"),
    ("4 official ANESSA Mild Milk films have only 1.0s clean (narrated/burned text); asking Fix", "noclean"),
    ("3 official sources < 15s clean (3.5s / 0s / 0s); waiting for Fix's call", "noclean"),
    ("usable clean footage 14.5s (<15s) across 3 official @VITURE videos; asking Fix to choose", "short"),
    ("footage gate: official clean windows sum < 15 s — Fix chooses short clip / 📦 Flow", None),
    ("confirm duplicate of 2026-11-02 Pokopia clip", None), ("ทำใหม่หรือใช้คลิปเดิม (ถามไป 2 ครั้ง หมดเวลา)", None)])
def test_what_a_footage_wait_is_about(text, kind):
    import askgate
    assert askgate.footage_kind(text, asks=False) == kind


# ---------------------------------------------------------------- basket link he changed mid-job (wrench-graphic 2026-12-19)
NEW_LINK = "https://s.shopee.co.th/2VuBuDVrKo"
SWAP = ("[Replying to: \"[ช็อต 1 · g-1] ช็อต 1/1\"]\nผมว่า gen ออกมา เหมือนสินค้านี้มากกว่า ทำซับสำหรับคลิปนี้และเปลี่ยนไปโพสสินค้านี้แทนเลย "
        f"ลองดู ประแจไฟฟ้า ที่ Shopee {NEW_LINK}")


def _said(tmp_path, monkeypatch, job, *texts):
    t0 = cj._epoch(cj.load(job)["created"])
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "said.db", [(t0 + 60 + i, "user", x, None) for i, x in enumerate(texts)]))


def test_deliver_waits_for_the_link_fix_changed(closing, tmp_path, monkeypatch, capsys):
    j = cj.load("g-1"); j["status"] = "open"; cj.save(j)
    _said(tmp_path, monkeypatch, "g-1", SWAP)
    assert cj.main(closing["args"]) == 1
    err = capsys.readouterr().err
    assert NEW_LINK in err and "clipjob.py link g-1" in err and "intake" in err
    assert cj.main(["link", "g-1", "https://s.shopee.co.th/madeUp99"]) == 1            # only a link from his messages
    assert cj.main(["link", "g-1", NEW_LINK, "--product", "ประแจไฟฟ้า"]) == 0
    j = cj.load("g-1")
    assert (j["link"], j["product"], j["old_links"]) == (NEW_LINK, "ประแจไฟฟ้า", ["https://s.shopee.co.th/x"])
    assert [t for _, t in cj.job_words(j, 0)]                                         # his words with the new link are this job's
    assert cj.main(closing["args"]) == 0 and cj.load("g-1")["delivery"]


def test_a_link_another_job_holds_or_he_only_showed_does_not_stop_deliver(closing, tmp_path, monkeypatch):
    j = cj.load("g-1"); j["status"] = "open"; cj.save(j)
    _said(tmp_path, monkeypatch, "g-1", f"ลองดู {NEW_LINK}ทำคลิป shopee 8 วิ", "ดู https://shopee.co.th/list/xbox/one/controller")
    assert cj.loose_link(j)[1] == NEW_LINK
    b = cj.intake_job("next-1", "Second", NEW_LINK + "?x=1"); cj.save(b)
    assert cj.loose_link(j) is None                                                   # taken in as its own order
    os.remove(cj.path_of("next-1"))
    assert cj.main(["link", "g-1", NEW_LINK, "--not-mine", "แค่ให้ดู"]) == 0
    j = cj.load("g-1")
    assert cj.loose_link(j) is None and j["link"] == "https://s.shopee.co.th/x"


def test_a_compaction_summary_is_not_fix():
    assert cj.by_system("[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns …") and not cj.by_system("ผ่าน")
    assert cj.by_system("[ASYNC DELEGATION COMPLETE — deleg_9fd57ce7] A background subagent you dispatched earlier …")


# ---------------------------------------------------------------- two clips overlapping, 📝 first (Fix 2026-12-20)
@pytest.fixture
def pair(tmp_path, monkeypatch):
    """A = a 📝 job whose prompt is with Fix; `order()` takes B in behind it."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db")); monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path))
    monkeypatch.delenv("CLIPJOB_NO_TG", raising=False)
    (tmp_path / "น้องมุก.jpg").write_bytes(b"p")
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append(p) or {"message_id": 1})
    a = cj.new_job("a-1", "product", "ไขควง Deli รุ่นแรก", "https://s.shopee.co.th/aaaaaa1", 1, ["/tmp/ref.jpg"], str(tmp_path / "work" / "a-1"),
                   model="omni360")
    os.makedirs(a["workdir"])
    cj.log(a, "created"); cj.set_production(a, "prompt")
    with open(os.path.join(a["workdir"], "shot1.txt"), "w") as f:
        f.write("p")
    a["shots"][0].update(state="packed", pack_sig=cj.hashlib.sha256(b"p").hexdigest()[:16], attempts=[{"via": "prompt"}]); cj.save(a)

    def order(job="b-1", product="โคมไฟ Baseus รุ่นสอง"):
        assert cj.main(["intake", job, "--product", product, "--link", "https://s.shopee.co.th/bbbbbb2", "--mode", "product"]) == 0
        return cj.load(job)
    return {"order": order, "sent": sent, "tmp": tmp_path, "mp": monkeypatch}


def test_an_order_starts_at_once_while_the_job_ahead_waits_on_fix(pair, capsys):
    b = pair["order"]()
    nxt = json.loads(capsys.readouterr().out)["next"]
    assert "STARTS NOW" in nxt and "gated until" not in nxt and "photo b-1" in nxt
    assert "คู่กัน" in pair["sent"][-1]["text"] and "คิวที่" not in pair["sent"][-1]["text"]
    assert b["queued_behind"] == ["a-1"] and b["overlap_from"] and not cj.held(b)
    assert cj.active_job()["job"] == "b-1" and cj.active_job(path=cj.load("a-1")["workdir"] + "/x.jpg")["job"] == "a-1"
    assert cj.queue_gate(b) is None                                          # no queue wait in its timing
    c = pair["order"]("c-1", "พัดลมตั้งโต๊ะรุ่นสาม")
    assert cj.held(c) and "คิวที่ 3" in pair["sent"][-1]["text"]                # two at a time, never three


def test_packing_the_first_starts_the_queued_one(pair, capsys):
    a = cj.load("a-1"); a["shots"][0]["state"] = "pending"; cj.save(a)
    b = pair["order"]()
    assert cj.held(b) and "overlap_from" not in b and cj.queue_next("a-1") is None       # A is still IU's move
    assert cj.active_job()["job"] == "a-1"
    a["shots"][0]["state"] = "packed"; cj.save(a)
    assert "START the next order now: b-1" in cj.queue_next("a-1")
    assert cj.main(["note", "b-1", "photo done"]) == 0 and cj.load("b-1")["overlap_from"]
    a["shots"][0]["state"] = "approved"; cj.save(a)                             # his file is in: A's post goes first
    assert cj.held(cj.load("b-1")) and cj.active_job()["job"] == "a-1"
    a["status"] = "delivered"; cj.save(a)
    assert "b-1" in cj.queue_next("a-1")


def test_delivering_the_second_does_not_restart_the_parked_first(pair):
    b = pair["order"](); b["status"] = "delivered"; cj.save(b)
    assert cj.queue_next("b-1") is None


def _board_out(pair, *rows):
    pair["order"]()
    b = cj.load("b-1"); t = cj.now() - 600
    b["board"] = {"sent": cj.iso(t)}; cj.save(b)
    n = len(list(pair["tmp"].glob("s*.db")))
    pair["mp"].setattr(cj, "HERMES_DB", hermes_db(pair["tmp"] / f"s{n}.db", [(t + 10 + i, *r) for i, r in enumerate(rows)]))
    return b


def _tap(question, answer):
    return ("tool", json.dumps({"responses": [{"question": question, "user_response": answer, "status": "answered"}]}), "clarify")


def test_an_answer_about_the_first_clip_never_approves_the_second_board(pair):
    """The one that would spend credits: A's answer read as B's approval."""
    for row in (("user", "✅ ผ่าน ช็อต 1 · a-1", None), ("user", '[Replying to: "[ช็อต 1 · a-1] prompt"]\nโอเค ลุยเลย', None),
                _tap("a-1 ช็อต 1 เสียงเพี้ยน ส่งเลยไหมคะ", "ผ่าน"), _tap("บอร์ด ไขควง Deli รุ่นแรก · 1 ช็อต ผ่านไหมคะ", "ผ่าน + ฟิกกดเอง 📝")):
        b = _board_out(pair, row)
        with pytest.raises(cj.Refused):
            cj.board_gate(b, "product")
        os.remove(cj.path_of("b-1"))
    b = _board_out(pair, _tap("บอร์ด โคมไฟ Baseus รุ่นสอง · 1 ช็อต 8 วิ ผ่านไหมคะ", "ผ่าน + ฟิกกดเอง 📝"))
    assert "ผ่าน" in cj.board_gate(b, "product")["answer"]


def test_a_bare_go_counts_only_when_the_first_clip_needs_no_word(pair):
    b = _board_out(pair, ("user", "ผ่าน", None))
    assert cj.board_gate(b, "product")["answer"] == "ผ่าน"                      # A waits for a file, not for a word
    a = cj.load("a-1"); a["shots"][0]["state"] = "failed"; cj.save(a)
    with pytest.raises(cj.Refused, match="does not say which one"):
        cj.board_gate(b, "product")


def test_his_file_goes_to_the_prompt_he_replied_to(pair):
    b = pair["order"]()
    b.update(shots=[{"k": 1, "state": "packed", "attempts": []}], production="prompt", stage="flow"); cj.save(b)
    rows = [(cj.now() + 5, "user", '[Replying to: "[ช็อต 1 · a-1] ช็อต 1/1"]\n[file /x/video_aa.mp4]', None),
            (cj.now() + 6, "user", "[file /x/video_bb.mp4]", None), (cj.now() + 7, "user", "อันนี้โคมไฟ", None)]
    pair["mp"].setattr(cj, "HERMES_DB", hermes_db(pair["tmp"] / "f.db", rows))
    cj.file_owner_check(cj.load("a-1"), "/x/video_aa.mp4")
    with pytest.raises(cj.Refused, match="reply to a-1 shot 1"):
        cj.file_owner_check(b, "/x/video_aa.mp4")
    with pytest.raises(cj.Refused, match="replies to no"):
        cj.file_owner_check(b, "/x/video_bb.mp4")
    cj.file_owner_check(b, "/x/video_bb.mp4", sure="อันนี้โคมไฟ")
    cj.file_owner_check(b, "/opt/data/downloads/flow.mp4")                      # not a chat file: nothing to compare


def test_each_clip_counts_its_own_photo_reads(pair):
    b = pair["order"](); a = cj.load("a-1"); t = cj.job_start(b)
    a["created"] = cj.iso(t - 3600); a.pop("started", None); cj.save(a)
    pair["mp"].setattr(cj, "HERMES_DB", _gate_db(str(pair["tmp"] / "v.db"), [
        (t - 1800, "vision", "s", ("v1", "/opt/data/cache/documents/a.jpg")), (t + 5, "vision", "s", ("v2", "/opt/data/cache/documents/b.jpg"))]))
    assert cj.job_vision(a, t + 60)["calls"] == 1 and cj.job_vision(b, t + 60)["calls"] == 1


def test_an_abandoned_job_has_no_say_in_another_jobs_approval(pair):
    """oppo-watch-5 (12-06) sat open across 6 boards: a bare «ผ่าน» must still approve the one board that is out."""
    old = cj.intake_job("left-1", "นาฬิกา Oppo รุ่นเก่า"); cj.log(old, "wait: ขอรูปหน้าปัด"); cj.save(old)
    os.remove(cj.path_of("a-1"))
    b = cj.intake_job("b-1", "โคมไฟ Baseus รุ่นสอง"); t = cj.now() - 600
    b["board"] = {"sent": cj.iso(t)}; cj.save(b)
    pair["mp"].setattr(cj, "HERMES_DB", hermes_db(pair["tmp"] / "ab.db", [(t + 10, "user", "ผ่าน", None)]))
    assert cj.board_gate(b, "product")["answer"] == "ผ่าน"
    assert [j["job"] for j in cj.older_first([b, old])] == ["b-1", "left-1"]                     # unrelated: newest stays first
    late = {"job": "c", "queued_behind": ["b-1"]}
    assert [j["job"] for j in cj.older_first([late, b, old])] == ["b-1", "c", "left-1"]


def test_a_wait_he_answered_is_no_longer_parked(pair):
    j = cj.intake_job("w-1", "เกม", "https://s.shopee.co.th/wwwwww1"); j["mode"] = "gameplay"
    cj.log(j, "wait: ขอลิงก์เทรลเลอร์"); cj.save(j); t = cj._epoch(j["events"][-1]["ts"])
    assert cj.parked(j)
    order = "ลองดู พัดลม https://s.shopee.co.th/bbbbbb2 ทำคลิป shopee 8 วิ"
    pair["mp"].setattr(cj, "HERMES_DB", hermes_db(pair["tmp"] / "w1.db", [(t + 5, "user", order, None)]))
    assert cj.parked(j)                                                                          # the next order is no answer
    pair["mp"].setattr(cj, "HERMES_DB", hermes_db(pair["tmp"] / "w2.db", [(t + 5, "user", "ใช้ตัวที่สองเลย", None)]))
    assert not cj.parked(j)


# ---------------------------------------------------------------- 🎬 + 🧑 from one order (Fix 2026-12-21)
TWIN_ORDER = "ลองดู ตัวเกม https://s.shopee.co.th/twin123 ทำคลิป shopee footage + presenter"


@pytest.fixture
def twinned(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db")); monkeypatch.setattr(cj, "CHAR_DIR", str(tmp_path))
    monkeypatch.delenv("CLIPJOB_NO_TG", raising=False)
    (tmp_path / "น้องมุก.jpg").write_bytes(b"p")
    sent = []
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: sent.append(p) or {"message_id": 5})
    assert cj.main(["intake", "game-1", "--product", "Pragmata PS5", "--link", "https://s.shopee.co.th/twin123",
                    "--order", TWIN_ORDER]) == 0
    return {"res": json.loads(capsys.readouterr().out), "sent": sent, "tmp": tmp_path, "mp": monkeypatch}


def test_an_order_for_footage_and_presenter_opens_two_jobs_presenter_first(twinned):
    m, t = cj.load("game-1"), cj.load("game-1-ft")
    assert m["mode"] == "presenter" and m["twin"] == "game-1-ft" and t["twin"] == "game-1"
    assert t["mode"] == "gameplay" and t["queued_behind"] == ["game-1"] and t["link"] == m["link"] and t["product"] == m["product"]
    assert cj.held(t) and "overlap_from" not in t and cj.queue_next("game-1") is None     # 🧑 board first: still IU's move
    (line,) = twinned["sent"]
    assert "📥 รับงาน 2 คลิปค่ะ · Pragmata PS5" in line["text"] and "คิวที่" not in line["text"]
    nxt = twinned["res"]["next"]
    assert "TWO clips" in nxt and "do NOT ask mode" in nxt and "Do NOT start game-1-ft now" in nxt and "photo game-1" in nxt
    assert twinned["res"]["twin"] == "game-1-ft" and cj.summary(t)["twin"] == "game-1"


def test_the_twin_starts_when_the_presenter_waits_on_his_file(twinned):
    m = cj.load("game-1")
    j = cj.new_job("game-1", "presenter", m["product"], m["link"], 1, ["/tmp/ref.jpg"], m["workdir"], "น้องมุก", model="omni360")
    j = cj.promote_intake(m, j)
    assert j["twin"] == "game-1-ft"                                                   # `new` keeps it
    cj.set_production(j, "prompt"); j["shots"][0]["state"] = "pending"; cj.save(j)
    assert cj.queue_next("game-1") is None
    j["shots"][0].update(state="packed", attempts=[{"via": "prompt"}]); cj.save(j)
    assert "START the 🎬 twin now: game-1-ft" in cj.queue_next("game-1")
    assert not cj.held(cj.load("game-1-ft"))


def test_the_footage_twin_never_turns_into_a_second_presenter(twinned):
    t = cj.load("game-1-ft")
    with pytest.raises(cj.Refused, match="twin of 🧑 game-1.*clipjob.py cancel game-1-ft"):
        cj.to_presenter(t, "ฟุตเทจคลีน 2 วิ", fix="x")
    import askgate
    v = askgate.verdict("noclean", {"job": "game-1-ft", "footage": True, "twin": "game-1"})
    assert "cancel game-1-ft" in v and "to-presenter" not in v
    assert "to-presenter" in askgate.verdict("noclean", {"job": "x", "footage": True})


def test_the_q1_tap_makes_the_twin_and_only_his_words_do(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db"))
    monkeypatch.setattr(cj, "tg", lambda m, p=None, files=None: {"message_id": 1})
    assert cj.main(["intake", "mouse-1", "--product", "Logitech G304", "--link", "https://s.shopee.co.th/mouse12",
                    "--order", "https://s.shopee.co.th/mouse12 ทำคลิป shopee"]) == 0
    assert "ask Q1" in json.loads(capsys.readouterr().out)["next"]
    assert cj.main(["twin", "mouse-1"]) == 1                                         # no tap from him yet
    assert "Two clips are his call" in capsys.readouterr().err
    t = cj.now()
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "s.db", [(t + 5, *_tap(
        "Logitech G304 ทำคลิปแบบไหนดีคะ", "🎬+🧑 footage + presenter (2 คลิป)"))]))
    assert cj.main(["twin", "mouse-1"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["mode"] == "presenter" and res["twin_job"]["job"] == "mouse-1-ft" and res["twin_job"]["mode"] == "gameplay"
    assert cj.main(["twin", "mouse-1"]) == 1 and "already has its twin" in capsys.readouterr().err
    assert cj.twin_slug("a" * 41) == "a" * 38 + "-ft" and cj.JOB_RE.match(cj.twin_slug("a" * 41))


def test_the_new_q1_buttons_are_still_a_mode_question():
    import askgate
    q1 = ["🎬 footage จากวิดีโอทางการ (เกม/สินค้า, 0 เครดิต)", "🧑 presenter + graphic", "🎬+🧑 ทั้งสองแบบ (2 คลิป)",
          "✋ มือ+สินค้า ลองใช้ให้ดู (ไม่เห็นหน้า)"]
    assert askgate.kind("Logitech G304 ทำคลิปโหมดไหนดีคะ", q1) == "mode"
    assert cj.TWIN_TAP_RE.search("clarify: " + q1[2]) and not any(cj.TWIN_TAP_RE.search(c) for c in q1[:2] + q1[3:])
    for said in ("ทำทั้งคู่", "ทำฟุตเทจพร้อมกันไปเลยอีกคลิปด้วย", "เอา footage อีกคลิปนึง"):    # review 12-22
        assert cj.TWIN_TAP_RE.search(said), said
    for said in ("ใช้รูปทั้งคู่ได้", "ฟุตเทจสั้นไป", "ทำอีกคลิปเป็น presenter"):
        assert not cj.TWIN_TAP_RE.search(said), said


def test_twins_share_a_title_so_the_slug_decides(twinned):
    m, t = cj.load("game-1"), cj.load("game-1-ft")
    raw = "Pragmata PS5 · game-1-ft: ฟุตเทจทางการคลีนรวม 2 วิ ไม่พอ ทำยังไงดีคะ"
    assert cj.names_job(raw, t) and not cj.names_job(raw, m)
    assert cj.about_job(raw, m, [t]) is False and cj.about_job(raw, t, [m]) is True
    both = "Pragmata PS5 ผ่านไหมคะ"                                   # the title alone: either one
    assert cj.names_job(both, m) and cj.names_job(both, t)
    twinned["mp"].setattr(cj, "ASK_LOG", str(twinned["tmp"] / "ask.json"))
    db = hermes_db(twinned["tmp"] / "s.db", [(cj.now() - 60, "user", TWIN_ORDER, None)])
    msg = cj.ask_gate("s", {"question": raw, "choices": ["ทำ presenter แทน", "ยกเลิก"]}, db=db)
    assert msg and "cancel game-1-ft" in msg and "to-presenter" not in msg


def test_the_twin_starts_on_its_own_command_and_a_cancel_names_it(twinned, capsys):
    m = cj.load("game-1"); m["status"] = "delivered"; cj.save(m)
    nxt = cj.queue_next("game-1")
    assert "START the 🎬 twin now: game-1-ft" in nxt and "new game-1-ft --mode gameplay" in nxt and "No duplicate check" in nxt
    m["status"] = "open"; cj.save(m)
    assert cj.main(["cancel", "game-1", "--reason", "Fix: ไม่เอา presenter"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["twin"]["job"] == "game-1-ft" and "game-1-ft is still open" in res["next"] and "START the 🎬 twin" in res["next"]


def _crons(tmp_path):
    p = tmp_path / "cron-jobs.json"
    p.write_text(json.dumps({"jobs": [
        {"id": "963e6cff02cd", "name": "clip heartbeat", "script": "clip_heartbeat.py"},
        {"id": "4f9949feac5e", "name": "flow credit daily", "script": "credit_daily.py"},
        {"id": "aaaa11112222", "name": "my reminder", "script": None}]}))
    return str(p)


def test_cron_gate_keeps_the_clip_crons_when_a_job_is_cancelled(tmp_path, capsys):
    """Review 12-22: Fix 'ยกเลิกงานเดิม' -> IU removed clip heartbeat + the delivery watchdog with cronjob_manage."""
    jobs = _crons(tmp_path)
    db = hermes_db(tmp_path / "c1.db", [(1000.0, "user", "ยกเลิกงานเดิม แล้วทำอันนี้", None)])
    gate = lambda args, db=db: cj.cron_gate(args, t=1100.0, db=db, path=jobs)                  # noqa: E731
    for action in ("remove", "pause", "update", "cancel"):
        msg = gate({"action": action, "job_id": "963e6cff02cd"})
        assert msg and "clip heartbeat" in msg and action in msg
    assert gate({"action": "remove", "name": "Clip Delivery Watchdog"})                       # by name, gone from the file too
    assert gate({"action": "remove", "job_id": "4f9949feac5e"})
    for action in ("list", "run", "resume", "create", ""):                                    # nothing is lost
        assert gate({"action": action, "job_id": "963e6cff02cd"}) is None
    assert gate({"action": "remove", "job_id": "aaaa11112222"}) is None                       # not the clip system's
    assert gate({"action": "remove", "job_id": "nope"}) is None and gate("junk") is None


def test_cron_gate_lets_fix_change_a_cron_he_names(tmp_path):
    jobs = _crons(tmp_path)
    for i, said in enumerate(("ปิด clip heartbeat ก่อน", "ลบ cron ทิ้งเลย", "หยุดครอนไว้")):
        db = hermes_db(tmp_path / f"c2-{i}.db", [(1000.0, "user", said, None)])
        assert cj.cron_gate({"action": "remove", "job_id": "963e6cff02cd"}, t=1100.0, db=db, path=jobs) is None
    db = hermes_db(tmp_path / "c3.db", [(1000.0, "user", "ลบ cron ทิ้งเลย", None)])                            # said too long ago
    assert cj.cron_gate({"action": "remove", "job_id": "963e6cff02cd"}, t=1000.0 + cj.CRON_SAID_S + 5,
                        db=db, path=jobs)
    db = hermes_db(tmp_path / "c4.db", [(1000.0, "assistant", "ลบ cron heartbeat แล้วค่ะ", None)])               # IU's own words: no
    assert cj.cron_gate({"action": "remove", "job_id": "963e6cff02cd"}, t=1100.0, db=db, path=jobs)
    for i, title in enumerate(("ไส้กรอง 5 ไมครอน", "Micron SSD 1TB")):                     # a product title: no
        db = hermes_db(tmp_path / f"c5-{i}.db", [(1000.0, "user", f"ลองดู {title} ในราคา ฿99 ที่ Shopee https://s.shopee.co.th/x ทำคลิป", None)])
        assert cj.cron_gate({"action": "remove", "job_id": "963e6cff02cd"}, t=1100.0, db=db, path=jobs), title
    for i, said in enumerate(("ปิด Cron ก่อน", "ลบ heartbeat ทิ้ง")):
        db = hermes_db(tmp_path / f"c6-{i}.db", [(1000.0, "user", said, None)])
        assert cj.cron_gate({"action": "remove", "job_id": "963e6cff02cd"}, t=1100.0, db=db, path=jobs) is None, said


def test_cron_gate_cli_never_errors(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "CRON_JOBS", _crons(tmp_path))
    monkeypatch.setattr(cj, "HERMES_DB", hermes_db(tmp_path / "e.db", []))
    assert cj.main(["cron-gate", "--args", json.dumps({"action": "remove", "job_id": "963e6cff02cd"})]) == 0
    assert "clip heartbeat" in json.loads(capsys.readouterr().out)["block"]
    assert cj.main(["cron-gate", "--args", json.dumps({"action": "list"})]) == 0
    assert json.loads(capsys.readouterr().out) == {"allow": True}
    assert cj.main(["cron-gate", "--args", "{not json"]) == 0
    assert json.loads(capsys.readouterr().out)["allow"] is True


def test_a_second_order_in_another_mode_never_cancels_a_paid_shot(tmp_path):
    """atelier-rorona-3in1 12-21: «ทำคลิป shopee gameplay + graphic» for the open 🧑 -> IU cancelled the ingested shot;
    Fix: «จะทำทั้งคู่ไม่ได้ทำแค่ gameplay»."""
    j = {"job": "ate-1", "created": "2026-12-21T07:53:33+07:00",
         "shots": [{"k": 1, "attempts": [{"submitted_at": "x", "file_in": "/a.mp4"}]}]}
    t = cj._epoch(j["created"])
    db = hermes_db(tmp_path / "a.db", [(t + 400, "user", "ลองดู SWITCH ATELIER https://s.shopee.co.th/1Ct88RXYD "
                                                         "ทำคลิป shopee gameplay + graphic", None)])
    msg = cj.cancel_gate(j, db=db)
    assert msg and "SECOND clip" in msg and "intake" in msg
    for said in ("ยกเลิกงานเดิม", "ไม่เอาอันนี้แล้ว", "เปลี่ยนเป็น gameplay", "เปลี่ยนไปทำฟุตเทจ", "Gen ยังไงก็หน้าไม่ตรง จบงานดีกว่า",
                 "เปลี่ยนตัวละครเป็นคนอื่นแล้วลองใหม่"):                       # replay 12-22: uneed-pb-1, ergonoz-shaver
        db = hermes_db(tmp_path / f"{len(said)}-{said[:2]}.db", [(t + 400, "user", said, None)])
        assert cj.cancel_gate(j, db=db) is None, said
    db = hermes_db(tmp_path / "s.db", [(t + 400, "user", "เปลี่ยนสตอรี่บอร์ดเป็นสำหรับ 15 วินาที", None)])
    assert cj.cancel_gate(j, db=db)                                       # a board change is not a cancel
    db = hermes_db(tmp_path / "fin.db", [(t + 400, "user", "🏁 จบงาน · other-1", None)])     # his tap closing ANOTHER clip
    assert cj.cancel_gate(j, db=db)
    db = hermes_db(tmp_path / "b.db", [(t - 60, "user", "ยกเลิกงานเดิมทั้งหมด", None)])    # said before this job began
    assert cj.cancel_gate(j, db=db)
    assert cj.cancel_gate({**j, "shots": [{"k": 1, "attempts": [{}]}]}, db=db) is None      # nothing paid: free to cancel
    assert cj.cancel_gate({**j, "events": [{"ts": "x", "msg": "face refused by Flow: น้องเอิร์ธ (x)"}]}, db=db) is None
    for title in ("หูฟัง Noise Cancelling ANC", "ผ้าอ้อมใช้แล้วทิ้ง", "เลิกบุหรี่ด้วยตัวช่วย"):    # the seller's words, not his
        db = hermes_db(tmp_path / f"t{len(title)}.db", [(t + 400, "user", f"ลองดู {title} ในราคา ฿199 ที่ Shopee "
                                                                         "https://s.shopee.co.th/abc ทำคลิป gameplay", None)])
        assert cj.cancel_gate(j, db=db), title
    tap = json.dumps({"responses": [{"status": "answered", "question": "ทำคลิปใหม่เพิ่ม หรือเลิกอันเดิมคะ",
                                     "user_response": "เลิกอันเดิม"}]}, ensure_ascii=False)
    db = hermes_db(tmp_path / "tap.db", [(t + 400, "tool", tap, "clarify")])
    assert cj.cancel_gate(j, db=db) is None                                # his tap on the gate's own question
    tap = json.dumps({"responses": [{"status": "answered", "question": "ทำคลิปใหม่เพิ่ม หรือเลิกอันเดิมคะ",
                                     "user_response": "ทำใหม่เพิ่ม"}]}, ensure_ascii=False)
    db = hermes_db(tmp_path / "tap2.db", [(t + 400, "tool", tap, "clarify")])
    assert cj.cancel_gate(j, db=db)                                        # the question's words are not his
    assert cj.cancel_gate(j, db=str(tmp_path / "none.db")) is None         # unreadable: fail open


def test_report_info_puts_left_subs_and_an_unchecked_bed_in_front_of_fix():
    """Review 12-22: surface 4/4, mali 3/3, dodo 2/4 subs left on the product; only report notes said so."""
    rep = {"notes": ["sub 0.10-2.00 'abc' overlaps the product (62%) and no spot beside or above it misses her face - left in the band",
                     "sub 2.00-4.00 'def' overlaps the product (55%) and no spot is clear of it - left in the band (a close-up)",
                     "sub 4.00-5.00 'x' moved off the product (covered 50% -> 5%): centre x 360, bottom y 800",
                     "Flow audio not checked for speech (No module named 'faster_whisper')"]}
    assert cj.report_info(rep) == ["ℹ️ ซับทับสินค้า 2 ท่อน (ข้างและเหนือสินค้าไม่มีที่ว่าง) ดูก่อนโพสต์",
                                   "ℹ️ ยังไม่ได้เช็กว่ามีเสียงพูดจาก Flow ปนในคลิปไหม ฟังก่อนโพสต์"]
    assert cj.report_info({"notes": ["sub moved off the product"]}) == [] and cj.report_info({}) == [] and cj.report_info(None) == []


def test_a_file_longer_than_its_board_shot_is_told_to_fix():
    """Review 12-22: 6+4 boards came back as 10 s files (nacon, arcade-dirty); Flow spoke past the script, nobody told Fix."""
    j = {"job": "nacon-1", "mode": "presenter", "shots": [{"k": 1, "model": "omni360", "seconds": 6, "state": "packed"},
                                     {"k": 2, "model": "omni360", "seconds": 4, "state": "packed"}]}
    s1 = j["shots"][0]
    line = cj.long_file_line(j, 1, s1, ("omni360", 10))
    assert line.startswith("ℹ️ ช็อต 1 · nacon-1: ไฟล์ยาว 10 วิ แต่บอร์ดตั้ง 6 วิ") and "10 เครดิต แทน 6" in line
    assert "ช็อต 2 ตั้งความยาวใน Flow" in line and "ช่วงท้ายอาจไม่ตรงบท" in line
    assert "ไม่ตรงบท" not in cj.long_file_line({**j, "mode": "hands"}, 1, s1, ("omni360", 10))   # ✋ / 📦: no speech
    j["shots"][1]["state"] = "approved"
    assert "ตั้งความยาว" not in cj.long_file_line(j, 1, s1, ("omni360", 10))         # nothing left to render
    assert cj.long_file_line(j, 1, s1, ("omni360", 6)) is None                       # as planned
    assert cj.long_file_line(j, 1, s1, ("omni360", 4)) is None                       # shorter: no extra spend
    assert cj.long_file_line(j, 1, s1, ("lite", 8)) is None and cj.long_file_line(j, 1, s1, None) is None
    assert cj.long_file_line(j, 1, {**s1, "model": "lite"}, ("omni", 10)) is None    # planned Lite: length not set


def test_a_board_number_one_digit_off_the_title_is_refused(tmp_path, monkeypatch):
    """surface-pro-12 12-22: «ความจุสองร้อยหกสิบหก» (266) for a …/16/256 title, shipped in both clips."""
    wd = tmp_path / "w"; wd.mkdir()
    j = {"job": "sf-1", "mode": "presenter", "workdir": str(wd), "created": "2026-12-22T08:00:00+07:00",
         "product": "MICROSOFT Notebook Surface Pro 12 X2 Plus/16/256 (EP2-76050) Platinum"}
    (wd / "board.txt").write_text('1. [P 10 วิ] ถือแท็บเล็ต — พากย์: "เครื่องเดียวจบ แรมสิบหก ความจุสองร้อยหกสิบหก" — กล้อง: นิ่ง\n')
    with pytest.raises(cj.Refused, match="266 where the title / Fix's order has 256"):
        cj.board_numbers_check(j)
    (wd / "board.txt").write_text('1. [P 10 วิ] ถือแท็บเล็ต — พากย์: "แรมสิบหก ความจุสองร้อยห้าสิบหก จอสิบสามนิ้ว" — กล้อง: นิ่ง\n')
    assert cj.board_numbers_check(j) is None                     # 13 is not in the title, but not one digit off a number
    assert "266" in cj.number_slips(j, ["ความจุ 266"]) and cj.number_slips(j, ["ความจุ 256 GB"]) is None
    monkeypatch.setenv("NUMBER_OK", "1")
    assert cj.number_slips(j, ["ความจุ 266"]) is None
