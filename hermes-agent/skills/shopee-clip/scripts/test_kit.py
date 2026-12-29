"""What a clip carries is checked by code, not remembered (review 2026-12-26 «ลืมนู่นลืมนี่บ่อยมาก»): kit.py, todo, drop-shot, the turn gate's new cases."""
import json
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import insert3d as i3  # noqa: E402
import kit  # noqa: E402
import test_clipjob as tc  # noqa: E402
import turngate as tg  # noqa: E402

cj = tc.cj
KIRBY = {"image_stickers": [{"image": "cover_crop.jpg", "cut": "rect", "x": 540, "y": 1075, "h": 240, "rot": -6, "start": 1.9, "end": 19.7, "w_est": 148}],
         "avoid": [{"name": "footage", "rect": [0, 190, 720, 910]}]}


@pytest.fixture(autouse=True)
def real_voice(monkeypatch):
    monkeypatch.setattr(cj, "voice_problems", tc.REAL_VOICE)


@pytest.fixture
def says(monkeypatch):
    """Fix's words on the job, [(epoch, text)]."""
    words = []
    monkeypatch.setattr(cj, "job_words", lambda j, since: [(ts, t) for ts, t in words if ts >= since])
    return words


def game(tmp_path, **kw):
    return {**cj.new_job("kirby-switch2", "gameplay", "KIRBY", "https://s.shopee.co.th/x"), "workdir": str(tmp_path), **kw}


def voiced(wd):
    (wd / "vo.mp3").write_bytes(b"x" * 9000)
    (wd / "subs.ass").write_text("Dialogue: 0,0:00:01.00,0:00:02.00,S,,0,0,0,,{\\an2}ปีนได้ ปักดาบได้\n", encoding="utf-8")


# ---------------------------------------------------------------- the 🎬 sticker
def test_a_game_clip_without_its_case_is_refused(tmp_path, says):
    j = game(tmp_path)
    voiced(tmp_path)
    for gfx in ({}, {"headlines": [{"text": "x"}]}, {"image_stickers": [{"image": "c.jpg", "start": 1, "end": 1.6}]}, {"image_stickers": [{"start": 1, "end": 9}]}):
        assert any("game case sticker" in p for p in cj.deliver_problems(j, {"flags": []}, gfx, tc.TAGS)), gfx      # 13:56 went out with no --gfx
    assert cj.deliver_problems(j, {"flags": []}, KIRBY, tc.TAGS) == []                                               # 14:02, after he asked
    assert "product sticker" in " ".join(cj.deliver_problems(j, {"flags": []}, {}, tc.TAGS, footage=True))


@pytest.mark.parametrize("text,off", [("ไม่ต้องใส่แผ่นเกมนะ", True), ("ไม่เอาสติกเกอร์", True), ("เอาแผ่นเกมออก", True), ("อย่าใส่ปกเกม", True),
                                      ("เดี๋ยวนี้ไม่มีทำรูปสินค้าเป็น popup ขยับได้บนคลิปแล้วหรอ เช่น kirby ล่าสุดก็ไม่มีแผ่นเกมให้เห็ยเลย", False),
                                      ("ทำไมไม่ใส่แผ่นเกม", False), ("ทำคลิป shopee gameplay + graphic", False), ("ไม่ต้องใส่แผ่นเกมแล้วหรอ", False)])
def test_only_his_own_words_leave_the_sticker_out(tmp_path, says, text, off, monkeypatch):
    j = game(tmp_path)
    says.append((cj.now(), text))
    monkeypatch.setenv("STICKER_OK", "1")                    # no switch IU can turn herself
    assert (cj.sticker_problems(j, {}) == []) is off


def art(path, seed, size=(360, 590)):
    Image = pytest.importorskip("PIL.Image")
    rnd = random.Random(seed)
    im = Image.new("RGB", (6, 10))
    im.putdata([tuple(rnd.randrange(256) for _ in range(3)) for _ in range(60)])
    im.resize(size, Image.BICUBIC).save(path)


@pytest.fixture
def two_games(tmp_path, monkeypatch, says):
    """kirby-switch2 with its case on disk, hyrule-aoc-dx being built."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs"))
    out = []
    for name, product, link in (("kirby-switch2", "Kirby and the World Beyond (Switch 2)", "a"),
                                ("hyrule-aoc-dx", "Hyrule Warriors: Age of Calamity DX (Switch 2, game key card)", "b")):
        wd = tmp_path / name
        wd.mkdir()
        out.append({**cj.new_job(name, "gameplay", product, f"https://s.shopee.co.th/{link}"), "workdir": str(wd)})
        cj.save(out[-1])
    art(tmp_path / "kirby-switch2" / "boxart.jpg", 1)
    return out


@pytest.mark.parametrize("said,ok", [("ไม่ต้องพากย์นะ เอาแค่เพลง", True), ("ไม่เอาซับ", True), ("ทำไมไม่มีเสียงพากย์", False), ("ไม่ต้องมีเสียงพากย์แล้วหรอ", False), ("ทำคลิป shopee gameplay", False)])
def test_a_clip_without_a_voice_is_refused(tmp_path, says, said, ok):
    j = game(tmp_path)
    for f in ("aud_cat.m4a", "a1.wav", "subs.en.vtt", "vid_cat.mp4"):                # hyrule-aoc-dx: the trailer's music, no vo*, no .ass
        (tmp_path / f).write_bytes(b"x" * 9000)
    says.append((cj.now(), said))
    assert (cj.voice_problems(j) == []) is ok


def test_either_build_path_counts_as_a_voice(tmp_path, says):
    j = game(tmp_path)
    voiced(tmp_path)
    assert cj.voice_problems(j) == []
    (tmp_path / "vo.mp3").rename(tmp_path / "vo_0.mp3")                              # short_clip_build.py
    assert cj.voice_problems(j) == []
    (tmp_path / "subs.ass").write_text("Dialogue: 0,0:00:01.00,0:00:02.00,S,,0,0,0,,HYRULE WARRIORS\n")
    assert "no Thai subtitles in" in cj.voice_problems(j)[0]
    assert cj.voice_problems({**j, "revision": "x"}) == [] and cj.voice_problems({**j, "workdir": str(tmp_path / "gone")}) == []


SILENT = {"scenes": [{"video": "shot1_a1.mp4", "silent": True}], "flags": [], "subs": [], "v_dur": 9.917, "a_dur": 9.916}
SPOKEN = {"flags": [], "engine": "gemini", "vo_end": 8.4, "subs": [[0.15, 1.9, "น้ำเย็นก็อยาก กาแฟร้อนก็เอา"]], "v_dur": 9.9, "a_dur": 9.9}


def flow_job(tmp_path, mode="hands", **kw):
    j = {**cj.new_job("tixx-water-dispenser-10b", "gameplay", "Tixx ตู้ทำน้ำร้อนน้ำเย็น", "https://s.shopee.co.th/x"), "mode": mode}
    return {**j, "workdir": str(tmp_path), **kw}


@pytest.mark.parametrize("mode", ["hands", "product", "presenter"])
def test_a_flow_clip_without_a_voice_is_refused(tmp_path, says, mode):
    """The report of the ✋ clip of 12-26 23:22, first delivery and revision alike; a clip that speaks passes."""
    j = flow_job(tmp_path, mode)
    for k in (j, {**j, "revision": "add Thai VO + subs"}):
        assert any("no Thai voice-over" in p for p in cj.deliver_problems(k, SILENT, KIRBY, tc.TAGS))
        spoken = {**SPOKEN, "scenes": [{"video": "shot1_a1.mp4"}]} if mode == "presenter" else SPOKEN          # post_presenter.py's report
        assert not any("voice-over" in p for p in cj.deliver_problems(k, spoken, KIRBY, tc.TAGS))
    assert ("product_build.py" in cj.voice_problems(j, SILENT)[0]) is (mode != "presenter")
    says.append((cj.now(), "ทำไม 2 คลิปล่าสุดไม่ใส่เสียงพากให้ผม"))
    assert cj.voice_problems(j, SILENT)
    says.append((cj.now(), "คลิปนี้ไม่ต้องพากย์"))
    assert cj.voice_problems(j, SILENT) == []


def test_todo_names_the_voice_before_the_post(tmp_path, says):
    j = flow_job(tmp_path, shots=[{"k": 1, "state": "approved"}])
    assert "voice + subs" in cj.todo_names(j)                                        # 23:19 it said: graphics, headline, board headline, poster cover
    (tmp_path / "report.json").write_text(json.dumps(SPOKEN, ensure_ascii=False))
    assert "voice + subs" not in cj.todo_names(j)
    assert "product_build.py" in cj.tries_next(j) and "post_presenter.py" in cj.tries_next({**j, "mode": "presenter"})


def test_the_presenter_post_refuses_a_hands_job(tmp_path, says, monkeypatch):
    import post_presenter as pp
    for mode, stops in (("hands", True), ("product", True), ("presenter", False)):
        monkeypatch.setattr(i3, "job_of", lambda wd, m=mode: flow_job(tmp_path, m))
        assert bool(pp.wrong_builder(str(tmp_path))) is stops
    monkeypatch.setattr(i3, "job_of", lambda wd: None)
    assert pp.wrong_builder(str(tmp_path)) is None


def test_a_game_poster_shows_the_case(tmp_path, says):
    j = {**game(tmp_path), "product": "Kirby and the World Beyond (Switch 2, game key card)"}
    spec = {"hero": "hero.jpg", "title": ["Kirby", "x"], "chips": ["Game Key Card"]}
    (tmp_path / "gfx.json").write_text(json.dumps(KIRBY)); (tmp_path / "cover_spec.json").write_text(json.dumps(spec))
    assert "game case on the poster" in [k for k, _ in cj.todo_items(j)] and any("shows its case" in p for p in cj.deliver_problems(j, {"flags": []}, KIRBY, tc.TAGS))
    (tmp_path / "cover_spec.json").write_text(json.dumps({**spec, "circles": [{"image": "cover_crop.jpg", "shape": "card", "label": "x"}]}))
    assert cj.case_cover_problem(j) is None
    (tmp_path / "cover_spec.json").write_text(json.dumps(spec))
    assert cj.case_cover_problem({**j, "product": "Surface Pro 12"}) is None


def test_a_fix_on_the_finished_file_keeps_its_sticker(tmp_path, says):
    j = {**game(tmp_path), "revision": "เสียงเบาไป", "delivery": {"kit": {"image_stickers": 1}}}
    assert cj.sticker_problems(j, {}) == [] and cj.sticker_problems(j, {"headlines": [{"text": "x"}]}) != []
    assert cj.sticker_problems({**j, "delivery": {"kit": {}}}, {}) != []


def test_the_case_of_another_game_is_refused(two_games, tmp_path):
    kirby, j = two_games
    mine = tmp_path / "hyrule-aoc-dx" / "cover_crop.jpg"
    art(mine, 1, (300, 492))                                                        # Kirby's case, saved again at another size
    assert "job kirby-switch2" in " ".join(cj.deliver_problems(j, {"flags": []}, KIRBY, tc.TAGS))
    (tmp_path / "hyrule-aoc-dx" / "gfx.json").write_text(json.dumps(KIRBY))
    assert "own picture" in cj.todo_names(j)
    art(mine, 2)
    assert cj.borrowed_problems(j, KIRBY) == []
    art(tmp_path / "hyrule-aoc-dx" / "box.jpg", 1)
    (tmp_path / "hyrule-aoc-dx" / "cover_spec.json").write_text(json.dumps({"hero": "h.jpg", "circles": [{"image": "box.jpg", "shape": "card"}]}))
    assert "box.jpg is the picture of job kirby-switch2" in cj.borrowed_problems(j, KIRBY)[0]      # on the poster counts too


def test_the_case_is_known_after_the_workdir_is_gone(two_games, tmp_path):
    kirby, j = two_games
    box = tmp_path / "kirby-switch2" / "boxart.jpg"
    kirby["delivery"] = {"sticker_prints": [kit.picture_print(box)]}
    cj.save(kirby)
    os.rename(box, tmp_path / "hyrule-aoc-dx" / "cover_crop.jpg")
    assert "job kirby-switch2" in " ".join(cj.borrowed_problems(j, KIRBY))


def test_the_same_game_may_use_its_case_again(two_games, tmp_path, monkeypatch):
    kirby, j = two_games
    art(tmp_path / "hyrule-aoc-dx" / "cover_crop.jpg", 1)
    assert cj.borrowed_problems({**j, "product": "KIRBY and the World Beyond [ENG] Nintendo Switch 2"}, KIRBY) == []
    monkeypatch.setenv("SAME_PRODUCT", "kirby-switch2")
    assert cj.borrowed_problems(j, KIRBY) == []


@pytest.mark.parametrize("a,b,same", [("Hyrule Warriors: Age of Calamity DX (Switch 2)", "Hyrule Warriors Age of Imprisonment", False),
                                      ("Resident Evil 4 PS5", "Resident Evil Requiem PS5", False), ("Zelda Echoes of Wisdom", "แผ่นเกม Zelda Echoes of Wisdom มือ 1", True),
                                      ("", "Kirby", False)])
def test_same_title(a, b, same):
    assert kit.same_title(a, b) is same


def test_an_unreadable_picture_never_stops_a_clip(tmp_path):
    (tmp_path / "cover_crop.jpg").write_bytes(b"x")
    assert kit.picture_print(tmp_path / "cover_crop.jpg") is None and cj.borrowed_problems(game(tmp_path), KIRBY) == []


def test_flow_clips_do_not_need_the_case_sticker():
    j = tc.approved_job()
    assert cj.sticker_problems(j, {}) == []


# ---------------------------------------------------------------- todo = the list deliver checks
def test_todo_names_what_deliver_would_refuse(tmp_path, says):
    j = game(tmp_path)
    got = cj.cmd_todo(j)
    assert [m["what"] for m in got["missing"]] == ["product sticker", "voice + subs", "poster cover"] and any("--comment" in f for f in got["deliver_needs"])
    (tmp_path / "gfx.json").write_text(json.dumps(KIRBY)); (tmp_path / "cover.jpg").write_bytes(tc.POSTER); voiced(tmp_path)
    assert cj.cmd_todo(j)["missing"] == [] and "deliver` now" in cj.cmd_todo(j)["next"]
    assert "still_missing" not in cj.summary(j)
    os.remove(tmp_path / "gfx.json")
    assert "product sticker" in cj.summary(j)["still_missing"]


def test_todo_before_the_shots_are_approved_lists_nothing(tmp_path):
    j = {**tc.job(2), "workdir": str(tmp_path)}
    assert cj.todo_items(j) == [] and "shot 1 pending" in cj.cmd_todo(j)["note"]
    for s in j["shots"]:
        s["state"] = "approved"
    assert {"graphics", "poster cover"} <= set(cj.todo_names(j))
    assert cj.todo_names({**j, "shots": None, "workdir": None}) == []                       # rides on status: never raises


def test_a_flow_job_in_post_reads_the_board(tmp_path, says):
    j = {**tc.job(1, "hands"), "workdir": str(tmp_path)}
    j["shots"][0]["state"] = "approved"
    (tmp_path / "board.txt").write_text("🧊 แทรก 3D 5-6 วิ: เปิดฝาหัวชาร์จดูข้างใน → จ่ายไฟ 67W\n", encoding="utf-8")
    assert "3D insert" in cj.todo_names(j)
    (tmp_path / "report.json").write_text(json.dumps({"insert3d": {"scene": "charger"}}))
    assert "3D insert" not in cj.todo_names(j)


def test_deliver_names_every_missing_flag_at_once(tmp_path, monkeypatch, capsys):
    """424 refusals 12-20..26, many of them one flag at a time."""
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); os.makedirs(tmp_path / "jobs")
    j = {**tc.approved_job(), "workdir": str(tmp_path)}
    cj.save(j)
    assert cj.main(["deliver", j["job"]]) == 1
    err = capsys.readouterr().err
    for flag in ("--final", "--hashtags", "--cover", "--caption", "--report", "--post-hook", "--comment", "graphics plan is empty"):
        assert flag in err, flag


def test_the_delivery_remembers_what_the_clip_carried():
    assert kit.counts({"pills": [1, 2], "insert3d": {"scene": "ssd"}}, {**KIRBY, "headlines": [{"text": "x"}]}) \
        == {"image_stickers": 1, "headlines": 1, "pills": 2, "insert3d": 1}
    assert kit.counts({}, {}) == {}


# ---------------------------------------------------------------- drop-shot
def gamesir(tmp_path):
    j = {**tc.job(2, "hands", "prompt"), "job": "gamesir-x3-deadpool", "workdir": str(tmp_path)}
    j["shots"][0].update(state="approved", file="/tmp/s1.mp4", attempts=[{"submitted_at": cj.iso(), "credits": 8, "via": "prompt"}])
    j["shots"][1].update(state="packed", attempts=[{"submitted_at": cj.iso(), "credits": 8, "via": "prompt"}])
    cj.log(j, "packed shots [1, 2]")
    return j


def test_flow_refused_the_last_shot_twice_so_the_clip_ends_without_it(tmp_path, says):
    j = gamesir(tmp_path); t = cj.now() + 5
    (tmp_path / "shots.json").write_text(json.dumps({"shots": [{"vo": "a"}, {"vo": "b"}]}))
    with pytest.raises(cj.Refused, match="0 time"):
        cj.drop_shot(j, 2, "copyright")
    says += [(t, "Prompt ไม่ผ่าน"), (t + 0.5, "Prompt ไม่ผ่าน")]                             # one message, two rows in state.db
    j["shots"][1]["attempts"].insert(0, {"failed": "no tile after 18 min", "via": "auto"})     # not a refusal
    with pytest.raises(cj.Refused, match="rewrite its prompt first"):
        cj.drop_shot(j, 2, "copyright")
    says += [(t + 1, "Prompt เดิมไม่ผ่าน แก้ prompt มาให้ผมไป gen ใหม่ยัฃ"), (t + 2, "สร้างไม่ผ่าน @image:/x.jpg")]
    j["shots"][1]["attempts"].pop(0)
    got = cj.drop_shot(j, 2, "copyright")
    assert [s["k"] for s in j["shots"]] == [1] and j["dropped"][0]["k"] == 2 and j["dropped"][0]["dropped"]["refusals"] == 3
    assert "deliver" in got["next"] and cj.assemble_files(j) == ["/tmp/s1.mp4"]
    assert cj.billed_credits(j) == [8, 8]                                                  # spent is spent
    assert len(json.loads((tmp_path / "shots.json").read_text())["shots"]) == 1 and (tmp_path / "shots.full.json").exists()
    assert not any("not approved" in p for p in cj.deliver_problems(j, {"flags": []}, {"headlines": [{"text": "x"}]}, tc.TAGS))


def test_his_own_words_cut_a_shot_and_a_question_does_not(tmp_path, says):
    j = gamesir(tmp_path); says.append((cj.now() + 5, "ตัดช็อต 2 ออกดีไหม"))
    with pytest.raises(cj.Refused):
        cj.drop_shot(j, 2, "x")
    says.append((cj.now() + 6, "เอาแค่ช็อต 1 พอ"))
    assert cj.drop_shot(j, 2, "x")["shots"] == 1


@pytest.mark.parametrize("k,state,why", [(1, "packed", "not the last"), (2, "in_review", "in_review"), (2, "submitted", "submitted")])
def test_drop_shot_refuses(tmp_path, says, k, state, why):
    j = gamesir(tmp_path); says.append((cj.now() + 5, "เอาแค่ช็อต 1"))
    j["shots"][1]["state"] = state
    with pytest.raises(cj.Refused, match=why):
        cj.drop_shot(j, k, "x")
    solo = {**gamesir(tmp_path)}; solo["shots"] = solo["shots"][:1]
    with pytest.raises(cj.Refused):
        cj.drop_shot(solo, 1, "x")


# ---------------------------------------------------------------- 3D: IN unless there is a reason against it
GAN = "GaN AI Charger 67W 45W หัวชาร์จเร็ว USB-C PD ปลั๊กพับได้"


def test_the_clips_own_name_settles_a_listing_with_two_numbers():
    assert not i3.offer(GAN, "hands")["ready"]
    o = i3.offer(GAN, "hands", "หัวชาร์จ 67W GaN", says=("หัวชาร์จ 67W GaN",))
    assert o["ready"] and o["facts"]["out_w"] == 67 and "จ่ายไฟ 67W" in o["board_line"]
    assert not i3.offer(GAN, "hands", says=("หัวชาร์จ 67W 45W",))["ready"] and not i3.offer(GAN, "hands", says=(None, ""))["ready"]
    assert i3.offer(GAN, "hands", says=("หัวชาร์จ GaN", "จอโชว์ 45W ชัดๆ"))["facts"]["out_w"] == 45                 # then the board
    assert not i3.offer(GAN, "hands", says=("หัวชาร์จ 100W",))["ready"]                                              # not on the listing


@pytest.mark.parametrize("title,scene", [("WD 1 TB SSD M.2 SATA BLUE (S100T3B0B)", "ssd"), ("SSD SATA M.2 2280 512GB", "ssd"),
                                         ("HIKSEMI 2 TB SSD SATA CITY E100 - A0153459", None), ("SSD 2.5\" SATA 1TB (ไม่ใช่ M.2)", None),
                                         ("กล่อง SSD M.2 SATA NVMe enclosure", None)])
def test_an_m2_sata_stick_gets_the_ssd_scene(title, scene):
    assert i3.scene_of(title) == scene
    if scene:
        o = i3.offer(title, "hands")
        assert o["ready"] and "PCIe" not in o["board_line"] and "NVMe" not in o["board_line"]


# ---------------------------------------------------------------- the turn gate
def turn(text="", **kw):
    return {"ended": True, "calls": "", "nudged": False, "unanswered": False, "said": [(100.0, text)] if text else [], "fix_at": 100.0, **kw}


def decide(j, t):
    return tg.decide([j], t, {}, lambda x: x if isinstance(x, float) else cj._epoch(x))


NOTICE = ("[IMPORTANT: Background process proc_9ebf934b43b8 completed normally (exit code 0). Command: cd /opt/data/clips/work/kirby-switch2 && "
          "python3 /opt/data/skills/gameplay-clips/scripts/ytget.py get \"https://www.youtube.com/watch?v=x\"")


@pytest.mark.parametrize("t,go", [({"from": NOTICE}, True), ({"from": NOTICE.replace("kirby-switch2", "another-job")}, True),
                                  ({"from": "[IMPORTANT: Background process proc_1 completed. Command: apt list"}, False),
                                  ({"text": "ค้างป่าว"}, True), ({"text": "ยังทำอยู่ไหม"}, True), ({"text": "🏁 จบงาน · pumpkin"}, True),
                                  ({"text": "วันนี้อากาศเป็นไง"}, False)])
def test_a_turn_a_clip_command_started_is_about_the_clip(tmp_path, t, go):
    got = decide(game(tmp_path), turn(**t))
    assert ("continue" in got) is go, got


def test_the_order_to_go_on_says_what_is_missing(tmp_path):
    assert "still lacks: product sticker" in decide({**game(tmp_path), "_todo": ["product sticker"]}, turn("ต่อ"))["continue"]


def test_a_refused_prompt_is_ius_move(tmp_path):
    j = gamesir(tmp_path); ep = cj._epoch; t = cj.now() + 5
    assert tg.refused_prompt(j, [(t, "โอเค เดี๋ยว gen ให้")], ep) is None and tg.iu_step(j) is None
    r = tg.refused_prompt(j, [(t, "Prompt ไม่ผ่าน")], ep)
    assert r["k"] == 2 and r["n"] == 1
    label, order = tg.iu_step({**j, "_refused": r})
    assert "pack gamesir-x3-deadpool --shot 2" in order and "drop-shot" not in order
    r = tg.refused_prompt(j, [(t + 2, "สร้างไม่ผ่าน"), (t, "Prompt ไม่ผ่าน")], ep)
    assert "drop-shot gamesir-x3-deadpool 2" in tg.iu_step({**j, "_refused": r})[1]
    cj.log(j, "packed shots [2]"); j["events"][-1]["ts"] = cj.iso(t + 10)
    assert tg.refused_prompt(j, [(t + 2, "สร้างไม่ผ่าน")], ep) is None                       # a new prompt went out: his move again
    assert tg.refused_prompt({**j, "production": "auto"}, [(t + 20, "gen ไม่ผ่าน")], ep) is None


@pytest.mark.parametrize("text,hit", [("Prompt ไม่ผ่านเหมือนเดิม", True), ("Error เหมือนเดิมเลย กดปุ๊บ error ทันที", True), ("สร้างไม่ผ่าน", True),
                                      ("ไม่ผ่าน", False), ("ส่ง prompt มาเลย", False), ("ทำไม gen มาสินค้าก็ยังไม่ตรง", False)])
def test_flow_said_no(text, hit):
    assert bool(tg.FLOW_NO_RE.search(text)) is hit


def test_a_final_sent_by_media_is_sent_back_to_deliver(tmp_path):
    j = gamesir(tmp_path)
    reply = "ตัดต่อเสร็จแล้วค่ะ\nMEDIA:/opt/data/clips/work/gamesir-x3-deadpool/final.mp4\nMEDIA:/opt/data/clips/work/gamesir-x3-deadpool/cover.jpg"
    got = decide(j, turn("สร้างไม่ผ่าน", calls="gamesir-x3-deadpool", reply=reply))
    assert "copy buttons" in got["continue"] and "drop-shot" in got["continue"]
    assert tg.raw_final(j, reply.replace("final.mp4", "shot1_raw.mp4")) is None
    assert tg.raw_final({**j, "status": "delivered"}, reply) is None and tg.raw_final(j, None) is None
