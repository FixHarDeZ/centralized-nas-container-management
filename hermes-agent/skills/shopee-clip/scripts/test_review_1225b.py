"""Gates of the second 2026-12-25 review: the voice field, shoes, repeated words, a lost ✅, the board's headline, the outfit's colours, 3D rows."""
import sqlite3

import boardread
import footrule
import hookrule
import insert3d
import liftrule
import literule
import pytest
import repeatrule
import scenefit
import shotbuild
import test_clipjob
import turngate

cj = test_clipjob.cj
CAMP = ('😣 ปัญหาลูกค้า: ขนของหลายรอบเหนื่อยมาก\n'
        '1. [P 6 วิ] {scene} — {field}: "ไปแคมป์ทีไรขนของหลายรอบเหนื่อยมาก เจอรถเข็นพับได้ตัวนี้จบเลย" — มือ: ซ้าย จับขอบ / ขวา จับด้าม · สินค้า ตั้งบนพื้น '
        '— กราฟิก: headline "{head}" — กล้อง: ถอยเร็ว\n')


def camp(scene="มือดึงรถเข็น", field="พูด", head="สายแคมป์ต้องมี"):
    return CAMP.format(scene=scene, field=field, head=head)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for n in ("FOOT_OK", "REPEAT_OK", "HEADLINE_OK", "OUTFIT_OK", "VO_SHORT_OK", "VO_DENSE_OK"):
        monkeypatch.delenv(n, raising=False)


# ---------------------------------------------------------------- 1 the voice field
@pytest.mark.parametrize("field", ["พากย์", "พูด", "พูด (ไทย)", "บทพูด", "เสียงพูด", "พากย์ (post)"])
def test_every_reader_hears_the_same_voice(field):
    b = camp(field=field)
    assert boardread.voice(b) == ["ไปแคมป์ทีไรขนของหลายรอบเหนื่อยมาก เจอรถเข็นพับได้ตัวนี้จบเลย"] == hookrule.vo_lines(b)
    assert cj.board_vo(b)[0]["chars"] > 40 and boardread.unread(b, "presenter") == []


def test_words_in_the_scene_are_no_voice():
    b = camp(scene='พูดกับคนดูแล้วชะงัก "เดี๋ยวนะ" ตาโต')
    assert boardread.voice(b) == boardread.voice(camp()) and "เดี๋ยวนะ" in boardread.drawn(b) and "สายแคมป์ต้องมี" in boardread.drawn(b)
    # the scene part ends at the voice, whatever its name: a word of the voice is no action
    said = '1. [P 6 วิ] ถือเครื่อง — พูด: "ติดตั้งง่าย เสียบปลั๊กแล้วหยิบจากชั้นวางสินค้า" — กล้อง: นิ่ง'
    assert literule.board_hits(said) == [] and liftrule.board_why(said) == ""


@pytest.mark.parametrize("line,mode,bad", [
    ('1. [P 6 วิ] ยิ้ม — คำบรรยาย: "ขนของหลายรอบเหนื่อยมากเลย"', "hands", "คำบรรยาย"), ("1. [P 6 วิ] ยิ้ม — มือ: ซ้าย ถือ", "presenter", "no `— พากย์"),
    ("1. [P 6 วิ] ยิ้ม — (ไม่มีเสียงพูด)", "presenter", None), ("1. [H 6 วิ] ถือ — มือ: ซ้าย ถือ", "hands", None),
    ('1. [H 6 วิ] ถือ — กราฟิก: "ข้อความตัวใหญ่มากกกกก"', "hands", None)])
def test_a_voice_nobody_can_read_is_refused(line, mode, bad):
    got = boardread.unread(line, mode)
    assert (bad in got[0]) if bad else got == []


# ---------------------------------------------------------------- 2 shoes
SHU = 'SHU GUMMIES GLOGS 2.5" MONCHERI รองเท้าแตะมีส้น'


@pytest.mark.parametrize("title,yes", [(SHU, True), ("sneakers canvas", True), ("ชั้นวางรองเท้า 5 ชั้น", False), ("เครื่องอบรองเท้า UV", False),
                                       ("shoe rack 4 tier", False), ("Boots Vitamin C Serum", False), ("Anti-Clog shower head", False), ("cracked heels cream", False),
                                       ("hiking boots for men", True), ("สเปรย์ดับกลิ่นรองเท้า", False), ("เก้าอี้แคมป์", False)])
def test_what_a_shoe_is(title, yes):
    assert footrule.is_shoe(title) is yes


def shoe(act="She sits on the bench with both clogs on her feet, the whole body in frame", hand="left: rests on the bench ; right: points at the clog",
         size="as long as her foot, the sole as thick as two fingers"):
    return {"size": size, "shots": [{"actions": [act], "hands": [hand]}]}


def test_a_shoe_stays_down():
    assert footrule.spec_problems(shoe(), SHU) == [] == footrule.spec_problems(shoe(act="She holds it beside her cheek"), "แก้วน้ำ")
    bad = footrule.spec_problems(shoe(act="She holds the clog beside her cheek, at shoulder height", size="held beside her cheek, forearm long"), SHU)
    assert len(bad) == 1 and "holds the shoe up" in bad[0] and "never says" in bad[0] and "against her foot" in bad[0]
    assert footrule.spec_problems(shoe(act="One clog stands on the bench beside her foot, never beside her face"), SHU) == []


@pytest.mark.parametrize("scene,ok", [("นั่งบนม้านั่ง สวมรองเท้าทั้งสองข้าง ชี้ที่ส้น", True), ("รองเท้าวางบนพื้นข้างเท้า มือชี้", True),
                                      ("สวมรองเท้า ยื่นเท้าไปข้างหน้า", True), ("วางรองเท้าบนพื้นตรงหน้า", True), ("สวมรองเท้า แล้วยกอีกข้างแนบหน้า", False),
                                      ("สองมือถือรองเท้ายกขึ้นระดับอก", False), ("ถือรองเท้าข้างแก้ม", False), ("มือถือรองเท้าโชว์", False)])
def test_the_board_says_where_the_shoe_is(scene, ok):
    assert (footrule.board_problems(camp(scene=scene), SHU) == []) is ok


def test_the_cheek_advice_is_not_given_for_a_shoe():
    """`shots` used to order «beside her cheek» for a shoe written at her chest."""
    assert shotbuild.chest_hits(shoe(act="She holds the clog at chest height"))
    assert "holds the shoe up" in footrule.spec_problems(shoe(act="She holds the clog at chest height"), SHU)[0]


def test_the_style_card_does_not_end_on_the_shoe_held_up():
    spec = {**shoe(), "pitch": "รองเท้า", "set": "a cafe bench", "presenter": "the chip", "product": ["a clog"]}
    spec["shots"][0].update(vo="ใส่สบาย", seconds=6)
    held, worn = (shotbuild.build(x, 1, 1, "presenter") for x in (spec, {**spec, "footwear": True}))
    assert footrule.CARD_END in held and footrule.CARD_END not in worn and footrule.CARD_END_SHOE in worn


# ---------------------------------------------------------------- 3 repeats
def test_headlines_and_closes_of_the_last_clips():
    old = [("folding-camp-table", camp(scene="โต๊ะ"))]
    why = repeatrule.problems(camp(), old)[0]
    assert "«สายแคมป์ต้องมี» was on folding-camp-table" in why and "จบเลย» like folding-camp-table" in why
    assert "frame `สาย…ต้อง…`" in repeatrule.problems(camp(head="สายเกมต้องใบนี้"), old)[0]
    new = '1. [P 6 วิ] ก — พูด: "ขนของเที่ยวเดียวจบ รับได้สามร้อยโล" — กราฟิก: headline "ขน 300 โลเที่ยวเดียว"'
    assert repeatrule.problems(new, old) == [] == repeatrule.problems(camp(), [])


@pytest.mark.parametrize("a,b,hit", [("ลองตัวนี้เลยค่ะ", "ดูตัวนี้เลย", True), ("ของมันต้องมี!", "ของมันต้องมี", True), ("โหลดเกมลื่นจบเลย", "เก็บงานจุใจจบเลยค่ะ", False),
                                     ("พับเก็บง่าย", "เข็นง่าย", False)])
def test_a_close_is_nine_letters_both_end_on(a, b, hit):
    line = '1. [P 6 วิ] ก — พากย์: "{}"'
    assert bool(repeatrule.problems(line.format(a), [("x", line.format(b))])) is hit


def test_which_boards_count(tmp_path, monkeypatch):
    def job(n, sent, **kw):
        (tmp_path / n).mkdir(exist_ok=True); (tmp_path / n / "board.txt").write_text(n, encoding="utf-8")
        return {"job": n, "mode": "hands", "status": "delivered", "product": n, "workdir": str(tmp_path / n),
                "board": {"sent": f"2026-12-25T{sent}:00+07:00"}, **kw}
    rows = [job("a", "08:00"), job("b", "09:00"), job("gone", "09:30", status="cancelled"), job("same", "09:40", product="Me"), job("tw", "09:50", twin="me"),
            job("late", "12:00")]
    monkeypatch.setattr(cj, "job_records", lambda skip=(): (r for r in rows if r["job"] not in skip))
    me = {**job("me", "11:00", product="me"), "board": {}}
    assert [n for n, _ in cj.recent_boards(me, 10)] == ["late", "b", "a"] and [n for n, _ in cj.recent_boards(me, 1)] == ["late"]
    me["board"] = {"hooks": [{"id": "x-1", "at": "2026-12-25T11:00:00+07:00"}]}              # sent again: a clip that came later does not count
    assert [n for n, _ in cj.recent_boards(me, 10)] == ["b", "a"]


def test_the_board_command_runs_all_three(tmp_path, monkeypatch):
    j = {"job": "x", "mode": "presenter", "workdir": str(tmp_path), "product": "รถเข็น"}
    (tmp_path / "board.txt").write_text(camp(), encoding="utf-8")
    monkeypatch.setattr(cj, "recent_boards", lambda j, n: [("camp-table", camp())])
    with pytest.raises(cj.Refused, match="camp-table"):
        cj.words_board_check(j)
    monkeypatch.setenv("REPEAT_OK", "1")
    cj.words_board_check(j)
    with pytest.raises(cj.Refused, match="footwear"):
        cj.words_board_check({**j, "product": SHU})


# ---------------------------------------------------------------- 4 a ✅ that Hermes dropped
T0 = 1_798_182_300.0                       # 12-25 14:05:00


def inbox(path, rows):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT, role TEXT, content TEXT, tool_calls TEXT, tool_name TEXT, timestamp REAL)")
    c.executemany("INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s', ?, ?, ?)", rows)
    c.commit(); c.close()
    return str(path)


def wagon(state="in_review", **kw):
    return {"job": "camp-wagon", "mode": "hands", "production": "auto", "status": "open", "product": "รถเข็น", "events": [],
            "shots": [{"k": 1, "state": state, "review_sent": cj.iso(T0), "attempts": [], **kw}, {"k": 2, "state": "pending", "attempts": []}]}


OK, NO = "✅ ผ่าน ช็อต 1 · camp-wagon", "Your request was not processed. Send it again if you still want me to carry it out."
ORDER = 'ลองดู SHU GUMMIES ในราคา ฿1,390 ที่ Shopee https://s.shopee.co.th/abc'


@pytest.mark.parametrize("rows,found", [
    ([("user", OK, 36), ("assistant", NO, 49), ("user", ORDER, 46)], True), ([("user", ORDER, 46)], False),
    ([("user", OK, -60)], False),                                                                            # a tap on the take before
    ([("user", OK, 36), ("user", "🔁 gen ใหม่ ช็อต 1 · camp-wagon", 60)], False), ([("user", "🔁 gen ใหม่ ช็อต 1 · camp-wagon", 36), ("user", OK, 60)], True),
    ([("user", OK, 36), ("user", "gen ใหม่", 60)], False), ([("user", OK, 36), ("user", "มือเกินมาข้างนึงนะ", 60)], False),
    ([("user", OK, 36), ("user", "[The user sent an image] เปลี่ยนสี", 60)], True), ([("user", OK, 36), ("user", "หยุดก่อน", 60)], False), ([("user", OK, 36), ("user", "แก้ช็อต 1 หน่อย camp-wagon", 60)], False),
    ([("user", f"[CONTEXT COMPACTION] ... `{OK}` → เตรียมช็อต 2", 36)], False), ([("user", "✅ ผ่าน ช็อต 2 · camp-wagon", 36)], False),
    ([("user", "✅ ผ่าน ช็อต 1 · other-job", 36)], False), ([("user", "🏁 จบงาน · camp-wagon", 36), ("assistant", NO, 40)], False)])
def test_the_lost_tap_is_found(tmp_path, monkeypatch, rows, found):
    monkeypatch.setattr(cj, "open_jobs", lambda t=None: [])
    db = inbox(tmp_path / "s.db", [(r, x, T0 + dt) for r, x, dt in rows])
    got = cj.lost_tap(wagon(), db)
    assert (got == {"k": 1, "at": T0 + next(dt for _, x, dt in reversed(rows) if x == OK)}) if found else got is None


def test_a_decided_shot_has_no_lost_tap(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "open_jobs", lambda t=None: [])
    db = inbox(tmp_path / "s.db", [("user", OK, T0 + 36)])
    assert cj.lost_tap(wagon("approved"), db) is None and cj.lost_tap(wagon(chain_stale="review"), db) is None
    assert cj.lost_tap(wagon(), str(tmp_path / "none.db")) is None and cj.lost_tap({**wagon(), "status": "cancelled"}, db) is None


def test_the_gate_orders_his_own_tap_recorded():
    turn = {"ended": True, "calls": "intake shu-gummies", "nudged": False, "unanswered": False, "said": [(200.0, ORDER)], "fix_at": 200.0}
    j = {**wagon(), "_tap": {"k": 1, "at": 1.0}, "events": [{"ts": "300", "msg": "wait: ✅ ช็อต 1"}]}
    got = turngate.decide([j], turn, {}, float)
    assert "decide camp-wagon 1 approve" in got["continue"] and "ยังไม่ได้บันทึก" in got["tell"]
    assert turngate.decide([{**j, "_tap": None}], turn, {}, float)["allow"]
    assert turngate.decide([j], {**turn, "said": [(201.0, "หยุดก่อน"), *turn["said"]]}, {}, float)["allow"]


# ---------------------------------------------------------------- 5 the board's headline
def test_the_clip_has_the_headline_he_passed(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "order_title", lambda j: "ที่นอนเป่าลม PVC")
    (tmp_path / "board.txt").write_text(camp(head="นุ่มสบายพกง่าย"), encoding="utf-8")
    j = {"job": "air", "mode": "presenter", "workdir": str(tmp_path), "product": "ที่นอนเป่าลม"}
    H = lambda *t: {"headlines": [{"text": x} for x in t]}                                   # noqa: E731
    assert "«นุ่มสบายพกง่าย» is not on the clip" in cj.headline_board_problems(j, {}, {})[0] and cj.undrawn_headlines(j, {}, {}) == ["นุ่มสบายพกง่าย"]
    assert cj.headline_board_problems(j, {}, H("นุ่มสบาย\\Nพกง่าย")) == [] == cj.headline_board_problems(j, {"pills": [[0, 1, "นุ่มสบายพกง่าย"]]}, {})
    extra = cj.headline_board_problems(j, {}, H("นุ่มสบายพกง่าย", "ของแรงประจำบ้าน", "Easy Pack"))
    assert len(extra) == 1 and "«ของแรงประจำบ้าน» is not on the board" in extra[0]
    hands = {**j, "mode": "hands"}                                                            # ✋ by the same rule, 📦 / 🎬 not
    assert "is not on the clip" in cj.headline_board_problems(hands, {}, {})[0] and "ของแรง" in cj.headline_board_problems(hands, {}, H("นุ่มสบายพกง่าย", "ของแรงประจำบ้าน"))[0]
    assert cj.headline_board_problems(hands, {}, H("นุ่มสบายพกง่าย")) == [] == cj.headline_board_problems({**j, "mode": "product"}, {}, {})
    monkeypatch.setenv("HEADLINE_OK", "1")
    assert cj.headline_board_problems(j, {}, {}) == [] and cj.undrawn_headlines(j, {}, {})             # Fix still hears of it


# ---------------------------------------------------------------- 6 the outfit
@pytest.mark.parametrize("line,bare", [
    ("Thai woman, dark-brown hair, wearing a cream oversized cotton t-shirt and comfortable lounge pants, natural makeup", ["comfortable lounge pants"]),
    ("Thai woman, wearing a clean casual smart-tech polo shirt in soft cream", []), ("Thai man wearing a plain dark work shirt and jeans", []),
    ("She wears a casual cream-white ribbed top and light beige linen trousers.", []), ("Thai woman, bright wide smile", []),
    ("wearing a casual earth-tone outdoor top and jeans", []), ("wearing a neat blouse", ["a neat blouse"])])
def test_every_garment_of_two_shots_has_its_colour(line, bare):
    assert cj.colourless(line) == bare
    j = {"mode": "presenter"}
    assert bool(cj.outfit_colour_problems(j, {"presenter": line, "shots": [{}, {}]})) is bool(bare)
    assert cj.outfit_colour_problems({**j, "product": "กางเกงวอร์ม"}, {"presenter": line, "shots": [{}, {}]}) == []         # look_check's own
    assert cj.outfit_colour_problems(j, {"presenter": line, "shots": [{}]}) == [] == cj.outfit_colour_problems({"mode": "hands"}, {"presenter": line, "shots": [{}, {}]})


# ---------------------------------------------------------------- 7 3D
@pytest.mark.parametrize("title,fit", [
    ("ที่นอนเป่าลม PVC ผิวกำมะหยี่ เตียงเป่าลมสำหรับบ้าน", "no"), ("เก้าอี้ทรงพระจันทร์พับได้", "no"), ("โต๊ะพับกลางแจ้ง โต๊ะแคมป์ปิ้ง 90 ซม.", "no"),
    ("เครื่องเป่าลมไร้สาย 21V", "scene"), ("เครื่องดูดฝุ่นที่นอน 12000Pa", "fits"), ("พัดลมตั้งโต๊ะ 8 นิ้ว", "scene"), ("โคมไฟตั้งโต๊ะ LED", "unknown"),
    ("เก้าอี้นวดไฟฟ้า", "unknown")])
def test_camp_furniture_is_not_for_3d(title, fit):
    assert scenefit.verdict(title)["fit"] == fit


@pytest.mark.parametrize("title,scene", [
    ("Seagate FireCuda Forge 8TB External HDD USB4 | Alkemi Technology | รองรับ NVMe SSD | รุ่น STNS8000400", "hdd"),
    ("Enclosure External HDD USB4 | รองรับ NVMe SSD | สูงสุด 8TB", None), ("External HDD USB4 | รองรับ NVMe SSD | ใส่ได้ 8TB", None),
    ("กล่อง 8TB External HDD | รองรับ NVMe SSD", None), ("8TB External HDD NVMe SSD", None)])
def test_a_drive_with_a_cache_slot_is_a_drive(title, scene):
    assert insert3d.scene_of(title) == scene
