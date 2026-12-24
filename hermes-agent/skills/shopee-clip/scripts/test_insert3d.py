"""insert3d.py: the 5-6 s 3D look inside a CPU / power supply / power bank, cut into the review clip (Fix 2026-12-24)."""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import autogfx  # noqa: E402
import clipjob  # noqa: E402
import graphics_layer  # noqa: E402
import insert3d as i3  # noqa: E402
import product_build  # noqa: E402

X3D = "AMD CPU (ซีพียู) Ryzen 5 5500X3D 3.0 GHz 6C 12T AM4"
PSU = "POWER SUPPLY (พาวเวอร์ซัพพลาย) CORSAIR CX750 750W 80 PLUS BRONZE (สีดำ)"
BANK = "Orsen by Eloop E29 แบตสำรอง 30000mAh Power Bank ชาร์จเร็ว PD 20W"


@pytest.mark.parametrize("title,scene", [
    (X3D, "chip"), (PSU, "psu"), (BANK, "powerbank"),
    ("CPU INTEL CORE I5-12400F 2.5 GHz", "chip"),
    ("COMPUTER SET คอมประกอบ Ryzen 5 5600 RTX 4060", None),             # a whole PC
    ("CPU COOLER ซิงค์ลม รองรับ Ryzen 5 5600", None),                       # a cooler names the CPUs it fits
    ("โน้ตบุ๊ค Ryzen 7 7700 แรม 16GB", None),
    ("AMD Ryzen 7 9800X3D", None), ("CPU Ryzen 5 5600 / 5600X", None),    # not in the table, two models
    ("เครื่องปั่น 5600 วัตต์", None), ("", None),
    ("CORSAIR POWER SUPPLY (CYBENETICS GOLD) 750W CX750 WHITE (CP-9020329-NA) - A0188032", "psu"),          # Fix's own listings
    ("Cooler Master MWE Gold V4 1000 FM BL W/EU cord (Power Supply)", "psu"),
    ("[CCC] AUKEY PB-Y92 Swivel Mini พาวเวอร์แบงค์ 20000mAh 35W Powerbank ชาร์จเร็ว สาย USB-C ในตัว 2 เส้น Digital Display", "powerbank"),
    ("ประกัน1ปี (CCC)Yoobao PD12 PD22.5W 1/20000mah มีสายในตัว2สายC-L 3.0 Powerbank พาวเวอร์แบงค์ แบตสำรอง", "powerbank"),
    ("NEXT CPU AMD AM4 RYZEN 5 5500X3D (NEXT) - A0182468", "chip"),
    ("CUKTECH BP01 + BF02 พัดลม Jet Fan พัดลมพกพา พร้อมแบตสำรองแบบ Power-Pin 5000mAh ลมแรง 11 m/s", None),
    ("ไฟฉายแรงสูง 4000mAh ใช้เป็น Power Bank ได้", None), ("กระเป๋าใส่พาวเวอร์แบงค์ กันกระแทก", None),
    ("เคสคอมพิวเตอร์ ATX พร้อม Power Supply 550W", None), ("สายต่อ Power Supply 24PIN Extension Cable", None),
    ("Switching Power Supply 12V 10A 120W", None)])
def test_scene_of_a_title(title, scene):
    assert i3.scene_of(title) == scene


def test_offer_reads_the_facts_and_writes_the_board_line():
    o = i3.offer(X3D, "hands")
    assert o["ready"] and "6 คอร์ 12 เธรด" in o["board_line"] and "96 MB" in o["board_line"] and i3.BOARD_RE.search(o["board_line"])
    assert "ความยาวคลิปเท่าเดิม" in i3.offer(X3D, "presenter")["board_line"]
    assert i3.offer(X3D, "gameplay") is None
    p = i3.offer(PSU, "product")["facts"]
    assert (p["watts"], p["eff"], p["colour"]) == (750, "80 PLUS Bronze", "black")
    assert i3.offer("UGREEN 10000mAh Power Bank", "hands")["facts"]["colour"] == ""                          # a brand is no colour
    two = i3.offer("Power Bank 10000mAh / 20000mAh", "product")
    assert not two["ready"] and two["missing"] == ["mah"] and "board_line" not in two


def test_a_typed_fact_must_be_printed_somewhere():
    facts = {"mah": 30000, "ports": [["USB-C", 20], ["USB-A", 0]]}
    with pytest.raises(i3.Stop, match="USB-C"):
        i3.check_facts("powerbank", facts, [BANK])
    asked = []
    i3.check_facts("powerbank", facts, [BANK], ["img1.jpg", "img2.jpg"], lambda p: asked.append(p) or "USB-C / USB-A output")
    assert asked == ["img1.jpg"]                                             # stops reading when nothing is open
    with pytest.raises(i3.Stop, match="850W"):
        i3.check_facts("psu", {"watts": 850}, [PSU])
    for scene, bad in (("psu", {"watts": 750, "rpm": 1}), ("chip", {"model": "9800X3D"}), ("powerbank", {}),
                       ("powerbank", {"mah": 1, "ports": [["HDMI", 0]]})):
        with pytest.raises(i3.Stop):
            i3.check_facts(scene, bad, [PSU, BANK])


CHIP = {"model": "5500X3D"}
TALK = [(0.1, 2.3), (2.65, 5.35), (5.7, 7.25), (7.6, 9.65), (10.05, 11.9)]


def test_window_follows_the_voice():
    t0, t1, beats = i3.window("chip", CHIP, {"core": 2, "stack": 3, "cache": [3, 1.1]}, TALK)
    assert t0 == pytest.approx(4.7) and t1 == pytest.approx(10.0) and beats == {"core": 5.7, "stack": 7.6, "cache": pytest.approx(8.7)}
    assert t1 < TALK[4][0]                                                   # the cut never lands in the next phrase
    for steps, why in (({"core": 2, "cache": 3}, "stack is missing"), ({"core": 2, "stack": 3, "cache": [3, 0.3]}, "gets 0.3 s"),
                       ({"core": 9, "stack": 3, "cache": 3}, "phrases 0-4"), ({"core": 2, "stack": 3, "cache": [3, 1.9]}, "before the end"),
                       ({"core": 2, "stack": 3, "cache": [3, 1.1], "ports": 4}, "no such step")):
        with pytest.raises(i3.Stop, match=why):
            i3.window("chip", CHIP, steps, TALK)
    assert i3.scene_steps("chip", {"model": "5600"}) == ["core", "cache"]    # no slab on a part without one
    assert i3.scene_steps("psu", {"watts": 750}) == ["power"]
    with pytest.raises(i3.Stop, match="fewer"):
        i3.check_secs(7.4)


def test_lay_shots():
    a = i3.lay_shots([8, 8], 0.04, 1, 4.7, 10.0)                              # the long first shot is trimmed to the seam
    assert a == {"cut": pytest.approx(4.74), "start": 4.7, "resume": None}
    b = i3.lay_shots([4, 8], 0.04, 1, 4.7, 10.0)                              # a little short: the insert opens earlier
    assert b["cut"] == 4 and b["start"] == pytest.approx(3.96)
    c = i3.lay_shots([8], 0.04, 1, 4.7, 10.0)                                 # one shot: split, and it goes on where it stopped
    assert c["resume"] == c["cut"]
    for durs, after, t0, why in (([3, 8], 1, 4.7, "end at"), ([8, 8], 1, 0.5, "would keep"), ([5], 1, 4.7, "never last"), ([8], 2, 3, "1 shot")):
        with pytest.raises(i3.Stop, match=why):
            i3.lay_shots(durs, 0.04, after, t0, 10.0)


def test_every_table_cpu_has_a_scene():
    for m, c in i3.CPUS.items():
        assert i3.cpu_of(c["name"]) == m and c["threads"] >= c["cores"] and c["l3"] > c["base_l3"]
        assert (c["base_l3"] > 0) == m.endswith("X3D") and (not c.get("p") or c["p"] + c["e"] == c["cores"])
        beats = {s: 6.0 for s in i3.scene_steps("chip", {"model": m})}
        s = i3.scene_spec("chip", {"model": m}, beats, 5.0, 5.5, 30)
        assert s["facts"]["name"] == c["name"] and s["theme"] in ("red", "blue")
    for f in ("index.html", "three.min.js", "LICENSE-three.txt", "lib.js", "kit.js", "chip.js", "psu.js", "powerbank.js"):
        assert os.path.getsize(os.path.join(i3.ASSETS, f)) > 100, f


# ---------------------------------------------------------------- make, without a renderer
def fake(tmp_path, monkeypatch, plan, ins, title=X3D):
    (tmp_path / "plan.json").write_text(json.dumps(plan)); (tmp_path / "insert.json").write_text(json.dumps(ins))
    (tmp_path / "subs.timeline.json").write_text(json.dumps([{"start": a, "end": b} for a, b in TALK]))
    monkeypatch.setattr(i3, "job_of", lambda wd: None)
    monkeypatch.setattr(i3, "sources", lambda j, wd: ([title, title], []))
    monkeypatch.setattr(i3, "ffdur", lambda p: 8.0)
    cuts = []
    monkeypatch.setattr(i3, "cut_file", lambda *a: cuts.append(a))
    monkeypatch.setattr(i3, "render", lambda d, spec, w: {"state": "done", "file": os.path.join(d, "insert3d.mp4")})
    monkeypatch.setattr(product_build, "job_recipe", lambda wd: None)
    return i3.make(str(tmp_path / "plan.json"), str(tmp_path / "insert.json")), cuts


STEPS = {"core": 2, "stack": 3, "cache": [3, 1.1]}


def test_make_writes_a_plan_product_build_takes(tmp_path, monkeypatch):
    plan = {"shots": ["a.mp4", "b.mp4"], "from_take": "t.wav", "xfade": 0.04}
    got, cuts = fake(tmp_path, monkeypatch, plan, {"after_shot": 1, "steps": STEPS})
    out = json.load(open(got["plan"]))
    ins3 = out["insert3d"]
    assert [os.path.basename(s) for s in out["shots"]] == ["shot1_a.mp4", "insert3d.mp4", "b.mp4"] and ins3["index"] == 1 and len(cuts) == 1
    durs = [cuts[0][3], ins3["dur"], 8.0]
    tl = json.load(open(tmp_path / "subs.timeline.json"))
    assert product_build.insert_problem(ins3, out["shots"], durs, 0.04, tl, []) == ""
    assert "pill" in product_build.insert_problem(ins3, out["shots"], durs, 0.04, tl, [{"text": "AM4", "start": 5, "end": 6}])
    assert "again" in product_build.insert_problem(ins3, out["shots"], durs, 0.04, [*tl[:-1], {"start": 10, "end": 13.0}], [])
    assert "again" in product_build.insert_problem(ins3, out["shots"], [3.0, *durs[1:]], 0.04, tl, [])
    assert "first or the last" in product_build.insert_problem(ins3, out["shots"][:2], durs[:2], 0.04, tl, [])


def test_make_splits_a_one_shot_clip_and_needs_the_voice_first(tmp_path, monkeypatch):
    got, cuts = fake(tmp_path, monkeypatch, {"shots": ["a.mp4"], "from_take": "t.wav", "xfade": 0.04}, {"after_shot": 1, "steps": STEPS})
    assert [os.path.basename(s) for s in json.load(open(got["plan"]))["shots"]] == ["shot1_a.mp4", "insert3d.mp4", "shot1_b.mp4"]
    assert cuts[0][3] == cuts[1][2]                                           # no footage lost or shown twice
    for plan, ins, why in (({"shots": ["a.mp4"]}, {"after_shot": 1, "steps": STEPS}, "voice comes first"),
                           ({"shots": ["a.mp4"], "from_take": "t"}, {"after": 1}, "not read"),
                           ({"shots": ["a.mp4"], "insert3d": {}}, {"after_shot": 1}, "without the insert")):
        with pytest.raises(i3.Stop, match=why):
            fake(tmp_path, monkeypatch, plan, ins)
    with pytest.raises(i3.Stop, match="no 3D scene"):
        fake(tmp_path, monkeypatch, {"shots": ["a.mp4"], "from_take": "t"}, {"after_shot": 1}, title="พัดลมตั้งโต๊ะ")


def test_make_for_a_presenter_lies_over_her_voice(tmp_path, monkeypatch):
    rep = {"scenes": [{"dur_s": 12.0, "phrases": [{"t0": a, "t1": b} for a, b in TALK]}]}
    (tmp_path / "report.json").write_text(json.dumps(rep))
    plan = {"scenes": [{"file": "s1.mp4"}]}
    got, cuts = fake(tmp_path, monkeypatch, plan, {"scene": 1, "steps": STEPS})
    out = json.load(open(got["plan"]))
    assert out["scenes"] == plan["scenes"] and out["insert3d"]["scene"] == 1 and out["insert3d"]["start"] == pytest.approx(4.7) and cuts == []
    rep["scenes"][0]["dur_s"] = 10.2                                          # it would run into her last second
    (tmp_path / "report.json").write_text(json.dumps(rep))
    with pytest.raises(i3.Stop, match="opens and closes"):
        fake(tmp_path, monkeypatch, plan, {"scene": 1, "steps": STEPS})


def test_a_plan_in_the_post_folder_finds_its_job(tmp_path, monkeypatch):
    """corsair-cx750-white: 🧑 plans sit in <workdir>/post, the listing photo that prints the number in <workdir>."""
    monkeypatch.setattr(clipjob, "load", lambda n: {"job": "cx"} if n == "cx" else (_ for _ in ()).throw(clipjob.Refused("no job")))
    post = tmp_path / "cx" / "post"
    post.mkdir(parents=True); (post / "ref1.jpg").touch(); (post / "cover.jpg").touch(); (tmp_path / "cx" / "img1.jpg").touch()
    j = i3.job_of(str(post))
    assert j == {"job": "cx"} == i3.job_of(str(tmp_path / "cx")) and i3.job_of(str(tmp_path)) is None
    monkeypatch.setattr(clipjob, "order_title", lambda j: ""); monkeypatch.setattr(clipjob, "job_start", lambda j: 0)
    monkeypatch.setattr(clipjob, "fix_texts", lambda t: ["อินเวอร์เตอร์ Type-C https://s.shopee.co.th/OTHER1234", "ลองดู ORSEN https://s.shopee.co.th/ABC12345x"])
    j["link"] = "https://s.shopee.co.th/ABC12345x"
    assert [t for t in i3.sources(j, str(post))[0] if t] == ["ลองดู ORSEN https://s.shopee.co.th/ABC12345x"]       # not the other order
    assert [os.path.basename(p) for p in i3.sources(j, str(post))[1]] == ["ref1.jpg", "img1.jpg"]
    assert [os.path.basename(p) for p in i3.sources(j, str(tmp_path / "cx"))[1]] == ["img1.jpg"]


def test_render_keeps_its_frames_for_the_same_spec_only(tmp_path):
    spec = i3.scene_spec("psu", {"watts": 750}, {"power": 6.0}, 5.0, 5.0, 30)
    d = str(tmp_path / "insert3d")
    i3.start(d, spec)
    os.makedirs(os.path.join(d, "frames")); open(os.path.join(d, "insert3d.mp4"), "w").close()
    i3.start(d, spec)
    assert os.path.exists(os.path.join(d, "insert3d.mp4")) and os.path.isdir(os.path.join(d, "frames"))
    i3.start(d, {**spec, "dur": 5.2})
    assert not os.path.exists(os.path.join(d, "insert3d.mp4")) and not os.path.isdir(os.path.join(d, "frames"))


# ---------------------------------------------------------------- the gates around it
def test_the_board_promises_it_and_deliver_wants_it(tmp_path, monkeypatch):
    j = {"mode": "hands", "workdir": str(tmp_path), "product": X3D}
    monkeypatch.setattr(clipjob, "order_title", lambda j: j["product"])
    board = tmp_path / "board.txt"
    board.write_text("🎬 Storyboard: X\n", encoding="utf-8")
    with pytest.raises(clipjob.Refused, match="🧊"):
        clipjob.insert_board_check(j)
    with monkeypatch.context() as m:
        m.setenv("INSERT_OK", "1")
        clipjob.insert_board_check(j)
    line = i3.offer(X3D, "hands")["board_line"]
    board.write_text("🎬 Storyboard: X\n" + line + "\n", encoding="utf-8")
    assert clipjob.insert_board_check(j)["scene"] == "chip"
    with pytest.raises(clipjob.Refused, match="no scene fits"):
        clipjob.insert_board_check({**j, "product": "พัดลมตั้งโต๊ะ"})
    assert clipjob.insert_problems(j, {}) and clipjob.insert_problems(j, {"insert3d": {"start": 5}}) == []
    monkeypatch.setenv("INSERT_OK", "1")
    assert clipjob.insert_problems(j, {}) == []


WIN = {"start": 4.7, "end": 10.0}


def test_a_moved_subtitle_goes_back_to_its_band_at_the_cut():
    """ryzen-5500x3d test build: «Ryzen 5 5500X3D», moved up off the box, stayed there over the insert's own title."""
    row = "Dialogue: 0,0:00:0{},0:00:0{},Sub,,{},,{}"
    before, cross, late = (row.format("0.10", "2.54", "95,173,738", "ก"), row.format("2.77", "5.67", "155,239,908", "{\\fscx75\\fscy75}Ryzen 5, ข"),
                           row.format("4.60", "6.00", "155,239,908", "ค"))
    inside = row.format("5.90", "7.73", "0,0,0", "ง")
    got = i3.band_subs("\n".join(["Style: x", before, cross, inside]) + "\n", 4.91, 10.0).splitlines()
    assert got == ["Style: x", before, row.format("2.77", "4.91", "155,239,908", "{\\fscx75\\fscy75}Ryzen 5, ข"),
                   row.format("4.91", "5.67", "0,0,0", "Ryzen 5, ข"), inside]
    assert i3.band_subs(late, 4.8, 10.0) == row.format("4.60", "6.00", "0,0,0", "ค") + "\n"      # no 0.2 s flash off its band
    assert i3.band_subs(cross, 5.55, 10.0).count("Dialogue") == 1                              # nor on it


def test_no_graphics_inside_the_insert():
    wins = autogfx.scene_windows({"v_dur": 16.0, "scenes": [{"global_start": 0.0}], "insert3d": WIN})
    assert wins and all(b <= 4.5 or a >= 10.2 for _, a, b in wins)
    plan = {"headlines": [{"text": "AM4", "start": 1, "end": 3}, {"text": "Big Cache", "start": 9, "end": 11}],
            "stickers": [{"kind": "spark", "start": 5, "end": 6}], "endcard": {"start": 9.5}}
    assert len(list(graphics_layer.insert_problems(plan, {"insert3d": WIN}))) == 3
    assert list(graphics_layer.insert_problems(plan, {})) == [] and list(graphics_layer.insert_problems(plan, None)) == []
