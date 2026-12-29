"""Gates of the 2026-12-29 review: model numbers, the right builder, 🔁 on a file Fix sent, a voice line in its own shot."""
import argparse
import json
import sys

import boardread
import modelno
import post_presenter as pp
import product_build as pb
import pytest
import test_clipjob

cj = test_clipjob.cj
COMSET = "COMPUTER SET MKT- 0262 คอมประกอบ RYZEN7 7700X3D / RTX5060TI 16GB / B850 / 32GB DDR5 / M.2 1TB"


# ---------------------------------------------------------------- 3. a model number comes from the listing
@pytest.mark.parametrize("text, bad", [
    ("COMSET MKT-02G2 คอม Ryzen 7 7700X3D", "MKT-02G2"), ("#MKT02G2", "MKT02G2"), ("RTX 4060 Ti 16GB", "RTX 4060"), ("เมนบอร์ด B650", "B650"),
    ("COMSET MKT-0262 Ryzen 7 7700X3D / RTX 5060 Ti 16GB / B850 / 32GB DDR5 #Ryzen77700X3D #RTX5060Ti #MKT0262", None),
    ("SSD 1TB PSU 650W ปี 2026", None), ("#M2NVMe", None)])
def test_a_number_of_the_listings_own_family(text, bad):
    assert [w.strip() for w, _ in modelno.wrong(COMSET, text)] == ([bad] if bad else [])


def test_a_family_the_listing_does_not_name_is_not_judged():
    assert modelno.wrong("หมูแดดเดียว 1 กิโลกรัม", "รุ่น A123 MKT-0262") == []


def job(tmp_path, **kw):
    j = {"job": "comset", "mode": "presenter", "product": "COMSET MKT-02G2 คอม", "link": "https://s.shopee.co.th/abc123", "status": "open", "shots": [], "events": [],
         "workdir": str(tmp_path), "created": cj.iso(), "updated": cj.iso()}
    return {**j, **kw}


def test_rename_takes_only_the_listings_number(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "order_title", lambda j: COMSET)
    j = job(tmp_path)
    with pytest.raises(cj.Refused, match="MKT-0262"):
        cj.rename(j, "COMSET MKT-0626 คอม")
    cj.rename(j, " COMSET  MKT-0262 คอม ")
    assert j["product"] == "COMSET MKT-0262 คอม"
    with pytest.raises(cj.Refused):
        cj.rename({**j, "status": "delivered"}, "COMSET MKT-0262")


def test_board_and_deliver_read_every_place(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "order_title", lambda j: COMSET)
    (tmp_path / "board.txt").write_text("🎬 Storyboard: COMSET MKT-02G2 · 10 วิ", encoding="utf-8")
    j = job(tmp_path)
    with pytest.raises(cj.Refused, match="the board, the job's product name"):
        cj.model_board_check(j)
    spec = tmp_path / "cover_spec.json"
    spec.write_text(json.dumps({"title": ["COMSET MKT-02G2", "x"]}), encoding="utf-8")
    cover = tmp_path / "cover.jpg"
    cover.write_bytes(b"\xff\xd8poster-cover v3 spec=" + str(spec).encode() + b"|hero=x\x00")
    a = argparse.Namespace(caption="COMSET MKT-02G2", post_hook="", comment="", hashtags="#MKT02G2", cover=str(cover), keyword=None)
    said = " ".join(cj.model_deliver_problems(j, a, {"pills": [[0, 1, "Gaming PC"]]}, {}))
    assert all(w in said for w in ("caption", "hashtags", "cover", "search words", "clipjob.py rename"))
    good = argparse.Namespace(**{**vars(a), "caption": "COMSET MKT-0262", "hashtags": "#MKT0262", "cover": ""})
    assert cj.model_deliver_problems({**j, "product": "COMSET MKT-0262"}, good, {}, {}) == []
    monkeypatch.setenv("MODEL_OK", "1")
    assert cj.model_deliver_problems(j, a, {}, {}) == []


# ---------------------------------------------------------------- the slipper's third reason: a range stays whole
def subs(rows):
    import post_presenter as pp
    phr = [{"text": t, "status": "matched", "t0": a, "t1": b} for t, a, b in rows]
    return [" / ".join(e["lines"]) for e in pp.build_events(pp.glue_kept(pp.glue_connectors(pp.glue_numbers(phr))))]


def test_a_range_is_one_subtitle():
    got = subs([("สอง", 5.48, 5.7), ("สวมง่ายแบบสวม", 5.9, 6.7), ("สาม", 6.7, 6.86), ("ไซส์", 7.0, 7.1), ("4", 7.1, 7.34), ("ถึง", 7.42, 7.52), ("7", 7.52, 7.66),
                ("ใส่ได้ทั้งบ้านและเดินเล่น", 7.82, 9.1)])
    assert got == ["สอง สวมง่ายแบบสวม / สาม ไซส์ 4 ถึง 7", "ใส่ได้ทั้งบ้านและเดินเล่น"] or any("ไซส์ 4 ถึง 7" in g for g in got)
    assert not any(g.startswith("7") for g in got), got


def test_a_range_keeps_its_unit_and_a_plain_until_stays():
    assert any("10 ถึง 20 นาที" in g for g in subs([("ใช้", 0, .3), ("10", .3, .6), ("ถึง", .6, .8), ("20", .8, 1.0), ("นาที", 1.0, 1.4)]))
    assert "ถึงบ้าน" in "".join(subs([("ส่ง", 0, .3), ("ถึงบ้าน", .3, .8)]))


# ---------------------------------------------------------------- 1. a presenter clip and its builder
ADDA = ('🎬 Storyboard: รองเท้าแตะ ADDA · 10 วิ\n1. [P 10 วิ] น้องพีชยืนทั้งตัว — พากย์: "รองเท้าแตะ ADDA ลายบัตเตอร์แบร์ หนึ่ง พื้น VYLON FLEX นุ่มเท้า" '
        '— กราฟิก: pill "1-VYLON FLEX" → "2-SLIP ON" → "3-SIZE 4-7" — กล้อง: ดันเข้า\n✂️ ตัดต่อ: pill เลข 1 / 2 / 3')


def test_product_build_refuses_a_presenter_job(tmp_path, monkeypatch):
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    (jobs / "adda.json").write_text(json.dumps({"job": "adda", "mode": "presenter"}), encoding="utf-8")
    (jobs / "moo.json").write_text(json.dumps({"job": "moo", "mode": "hands", "board": {"recipe": "rc-8"}}), encoding="utf-8")
    monkeypatch.setenv("CLIPJOB_DIR", str(jobs))
    assert "post_presenter.py" in pb.builder_problem(pb.job_record(str(tmp_path / "adda" / "post")))
    assert pb.builder_problem(pb.job_record(str(tmp_path / "moo"))) == "" and pb.job_recipe(str(tmp_path / "moo")) == "rc-8"
    assert pb.builder_problem(pb.job_record(str(tmp_path / "nobody"))) == ""
    wd = tmp_path / "adda"
    wd.mkdir()
    (wd / "plan.json").write_text(json.dumps({"shots": ["a.mp4"], "vo": "vo.json"}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["product_build.py", str(wd / "plan.json")])
    monkeypatch.setattr("heavylock.acquire", lambda *a, **k: None)
    with pytest.raises(SystemExit, match="over her lips"):
        pb.main()
    monkeypatch.setenv("VOICE_OVER_OK", "1")
    assert pb.builder_problem({"mode": "presenter"}) == ""


def test_deliver_and_todo_refuse_the_other_builders_report(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "job_words", lambda *a, **k: [])
    j = job(tmp_path)
    assert "not from post_presenter.py" in cj.flow_voice_problems(j, {"subs": [[0, 1, "x"]], "engine": "prebuilt", "shot_spans": []})[0]
    assert cj.flow_voice_problems(j, {"subs": [[0, 1, "x"]], "scenes": [{}]}) == []
    assert "no post report yet" in cj.flow_voice_problems(j, {})[0]
    assert cj.flow_voice_problems({**j, "mode": "hands"}, {"subs": [[0, 1, "x"]], "engine": "gemini"}) == []


def test_the_boards_pills_are_on_the_clip(tmp_path, monkeypatch):
    assert boardread.pills(ADDA) == ["1-VYLON FLEX", "2-SLIP ON", "3-SIZE 4-7"]
    assert boardread.pills('1. [✋ 6 วิ] x — กราฟิก: headline "SSD พกพา 1TB"\n2. [✋ 4 วิ] y — กราฟิก: pill "1TB SSD", "USB 3.2", "ประกัน 5 ปี" + สติกเกอร์ "wow"') == ["1TB SSD", "USB 3.2"]
    (tmp_path / "board.txt").write_text(ADDA, encoding="utf-8")
    j = job(tmp_path)
    clip = {"pills": [[0.2, 2.9, "Butterbear"], [3.1, 4.9, "VYLON FLEX"], [5.2, 8.6, "Slip On"]], "scenes": [{}]}
    why = cj.pill_board_problems(j, clip, {})
    assert len(why) == 1 and "«3-SIZE 4-7»" in why[0] and "SLIP" not in why[0]
    assert cj.pill_board_problems(j, {**clip, "headlines": [{"text": "3-SIZE 4-7"}]}, {}) == []          # tried, no room: Fix is told
    assert cj.pill_board_problems(j, clip, {"no_place": [{"text": "3-SIZE 4-7"}]}) == []
    assert cj.pill_board_problems(j, {}, {}) == [] and cj.pill_board_problems({**j, "mode": "gameplay"}, clip, {}) == []
    post = tmp_path / "post"
    post.mkdir()
    assert "3-SIZE" in pp.board_pills_problem(str(post), {"scenes": [{"pills": [{"text": "1-VYLON FLEX"}, {"text": "2-SLIP ON"}]}]})
    assert pp.board_pills_problem(str(post), {"scenes": [{"pills": [{"text": t} for t in ("1-VYLON FLEX", "2-SLIP ON", "3-SIZE 4-7")]}]}) == ""
    monkeypatch.setenv("PILL_OK", "1")
    assert cj.pill_board_problems(j, clip, {}) == [] and pp.board_pills_problem(str(post), {}) == ""


# ---------------------------------------------------------------- 2. 🔁 on the file Fix just sent
def flow_job(tmp_path, state="submitted", via="prompt"):
    shots = [{"k": k, "state": s, "seconds": 6, "model": "omni360", "attempts": a} for k, s, a in
             ((1, state, [{"via": via, "file_in": str(tmp_path / "shot1_a1.mp4")}]), (2, "packed", []))]
    return job(tmp_path, mode="hands", production="prompt", shots=shots)


@pytest.mark.parametrize("state", ["submitted", "approved"])
def test_his_own_file_can_be_turned_down(tmp_path, state):
    j = flow_job(tmp_path, state)
    cj.decide(j, 1, "regen")
    assert j["shots"][0]["state"] == "regen_approved"
    assert cj.pack_targets(j, 1) == [1]


def test_a_shot_still_in_ius_flow_cannot(tmp_path):
    with pytest.raises(cj.Refused, match="nothing to regenerate"):
        cj.decide({**flow_job(tmp_path, via="auto"), "production": "auto"}, 1, "regen")


def test_after_the_redo_his_next_file_goes_in(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "take_file", lambda src, dst: (None, 0))
    monkeypatch.setattr(cj, "rendered_model", lambda *a: None)
    monkeypatch.setattr(cj, "long_file_line", lambda *a: None)
    new = tmp_path / "video_b.mp4"
    new.write_bytes(b"x")
    j = flow_job(tmp_path)
    with pytest.raises(cj.Refused, match="1 regen"):
        cj.ingest(j, 1, str(new))
    cj.decide(j, 1, "regen")
    assert cj.ingest(j, 1, str(new)).endswith("shot1_a2.mp4")
    assert j["shots"][0]["state"] == "submitted" and len(j["shots"][0]["attempts"]) == 2


# ---------------------------------------------------------------- 4. a voice line belongs to its shot
IMOU = ('1. [✋ 6 วิ] การ์ดในมือ — พากย์: "ถ่ายวิดีโอกล้องค้างกระตุกบ่อยไหม การ์ดนี้ 32GB อ่านเร็ว 85MB/s"\n'
        '2. [✋ 4 วิ] เสียบการ์ด — พากย์: "เสียบลงช่องกล้องดู แน่นพอดี บันทึกต่อเนื่อง"')
SPANS = [{"k": 1, "start": 0.0, "end": 6.0}, {"k": 2, "start": 5.96, "end": 10.0}]


def line(*rows):
    return [{"start": a, "end": b, "say": t, "sub": t} for a, b, t in rows]


def test_the_opener_he_passed_is_said():
    said = line((0.25, 3.13, "การ์ดนี้อ่านเร็ว 85MB/s"), (3.73, 5.38, "เสียบใส่กล้องแล้วแน่นพอดี"), (5.93, 7.32, "บันทึกต่อเนื่องได้เลย"))
    assert "«ถ่ายวิดีโอกล้องค้างกระตุกบ่อยไหม»" in pb.opener_problem(IMOU, said)
    assert pb.opener_problem(IMOU, line((0.2, 2.0, "กล้องค้างกระตุกบ่อยไหม"), *[(e["start"], e["end"], e["say"]) for e in said])) == ""
    assert pb.opener_problem("", said) == ""


def test_a_line_waits_for_its_shot():
    early = pb.lead_problem(IMOU, line((0.25, 3.13, "การ์ดนี้อ่านเร็ว 85MB/s"), (3.73, 5.38, "เสียบใส่กล้องแล้วแน่นพอดี"), (5.93, 7.32, "บันทึกต่อเนื่องได้เลย")), SPANS, 9.96)
    assert "«เสียบใส่กล้องแล้วแน่นพอดี»" in early and "add 2.1 s" in early and "words out" not in early
    assert "words out" in pb.lead_problem(IMOU, line((3.5, 6.9, "เสียบใส่กล้องแล้วแน่นพอดี"), (7.4, 9.4, "บันทึกต่อเนื่องได้เลย")), SPANS, 9.96)
    assert pb.lead_problem(IMOU, line((0.2, 3.0, "การ์ดนี้อ่านเร็ว"), (5.2, 7.0, "เสียบใส่กล้องแล้วแน่นพอดี")), SPANS, 9.96) == ""          # a small lead is fine
    assert pb.lead_problem(IMOU.splitlines()[0], line((0, 1, "เสียบใส่กล้องแล้วแน่นพอดี")), SPANS[:1], 6) == ""


def test_a_plan_in_post_finds_the_board_and_the_picture(tmp_path):
    post = tmp_path / "post"
    post.mkdir()
    (tmp_path / "board.txt").write_text(IMOU, encoding="utf-8")
    (tmp_path / "ref1.jpg").write_bytes(b"x")
    assert pb.board_of(str(post)) == IMOU and pb.near(str(post), "ref1.jpg") == str(tmp_path / "ref1.jpg")
    assert pb.near(str(post), "nothing.jpg") is None and pb.board_of(str(tmp_path / "x" / "y")) == ""
