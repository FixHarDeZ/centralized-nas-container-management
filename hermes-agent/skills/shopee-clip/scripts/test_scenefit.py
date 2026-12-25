"""scenefit.py: which products are worth a 3D insert. Titles are real listings of 2026-11 / 12."""
import datetime
import json
import sqlite3

import pytest

import clipjob as cj
import insert3d
import scenefit as sf

NOW = datetime.datetime(2026, 12, 25, 12, tzinfo=datetime.timezone(datetime.timedelta(hours=7)))


@pytest.mark.parametrize("title,kind", [
    ("Deli ไขควงไฟฟ้า สว่านไขควงไร้สาย 3.6V มีไฟ LED ใช้งานเอนกประสงค์ Cordless Screwdriver", "tool"),
    ("ประแจไฟฟ้าไร้สาย 3/8 นิ้ว มุมขวา 320N.M ชุด 12 ชิ้น พร้อมไฟLED", "tool"),
    ("คอมประกอบ Advice : Computer Set intel #i441 i7 14700 NO VGA - A0184385", "pcset"),
    ("ACER Notebook Aspire Lite 15 AL15-44P-R4S1/T001 (Lunar Grey)", "notebook"),
    ("พัดลมไฟฟ้า 16 นิ้ว ตั้งโต๊ะและ ใบพัด 5 ใบ ปรับแรงลม 3 ระดับ", "fan"),
    ("Markura เครื่องเป่าลม พัดลมเทอร์โบเจ็ท 500W แบตเตอรี่ลิเธียมแท้ 21V", "turbine"),
    ("อินเวอร์เตอร์พกพา 220V เครื่องแปลงไฟ AC ใช้กับพัดลม ชาร์จมือถือ", "inverter"),
    ("Deli ถ่านกระดุม ถ่านลิเธียม CR2032/CR2025 ถ่านรีโมทรถยนต์ 3V ถ่านนาฬิกา", "cell"),
    ("4G AKAM 12MPกล้องวงจรปิดโซล่าเซลล์2เลนส์3จอ เชื่อมดูผ่านมือถือ", "camera"),
    ("เครื่องตีฟองนมไฟฟ้า แบบมือถือ ไร้สาย ปรับความเร็วได้ 3 ระดับ", "heater"),
    ("WD HDD (ฮาร์ดดิสก์) WD PURPLE 1TB-8TB SATA 5400RPM CMR", "drive"), ("HUAWEI Watch D3 (Mocha) - A0189249", "watch"),
    ("เครื่องล้างแว่น อัลตราซาวนด์ 47KHz 3 ระดับ USB ชาร์จ แปรงแต่งหน้า", "ultrasonic")])
def test_a_kind_without_a_scene_fits(title, kind):
    v = sf.verdict("ลองดู " + title)
    assert (v["fit"], v["kind"]) == ("fits", kind) and v["inside"] and v["near"] in insert3d.SCENES


@pytest.mark.parametrize("title", [
    "1000 โวลต์ VDE 13 ชิ้น ฉนวนไขควงช่างไฟฟ้า (HP302)", "HYUNDAI ไขควงด้ามทะลุ หัวแบนและหัวแฉก เหล็ก Cr-V", "ประแจเลื่อน 6/8/10/12 นิ้ว ด้ามจับกันลื่น",
    "3M Scotch Brite ชุดถังถูพื้น รุ่นคอมแพค แถมผ้าม็อบ 2 ผืน", "ARAREE เคสสำหรับ iPhone Duo AERO FLEX M [เคสกันกระแทก]",
    "Zentor กระเป๋าเป้สะพายหลัง กระเป๋าใส่อุปกรณ์ มีช่องUSB", "UGREEN N52 ที่วางโทรศัพท์ในรถยนต์แบบแม่เหล็ก", "Torriden Dermazing NAD Serum 30ml",
    "Yuedpao Oversized - Christmas 2026 เสื้อยืดโอเวอร์ไซส์", "(PRE-ORDER 12 FEB 27) SW-2: TOMB RAIDER LEGACY OF ATLANTIS  [JP]",
    "ASUS MAINBOARD (1851) ROG STRIX B860-A GAMING WIFI DDR5"])
def test_what_only_names_a_machine_or_has_nothing_inside(title):
    v = sf.verdict("ลองดู " + title)
    assert v["fit"] == "no" and v["why"]


def test_a_scene_that_exists_comes_first_and_an_unknown_title_says_so():
    assert sf.verdict("LENOVO จอคอมพิวเตอร์ MONITOR 27'' LOQ 27Q-10 (IPS, HDMI, DP) 180Hz") == {"fit": "scene", "scene": "monitor"}
    assert sf.verdict("พวงกุญแจ Clicker AI") == {"fit": "unknown"} == sf.verdict("")
    # his message was a picture: Hermes' description stands where the title should be
    assert sf.verdict("This image shows a product page", "Anitech พัดลมเทอร์โบ 8 นิ้ว")["kind"] == "fan"
    assert sf.verdict("ปืนยิงตะปูแรงดันสูง", "Matikaili ประแจกระแทกไร้สาย")["fit"] == "unknown"          # the listing wins over a wrong job name


def test_every_kind_is_complete():
    assert len({k["key"] for k in sf.KINDS}) == len(sf.KINDS)
    for k in sf.KINDS:
        assert k["near"] in insert3d.SCENES and k["inside"] and k["number"] and k["num_re"].pattern and k["key"] not in insert3d.SCENES


def job(name, day, title, mode="hands", link=None):
    return {"job": name, "mode": mode, "product": title, "created": f"2026-{day}T10:00:00+07:00", "link": link or f"https://s.shopee.co.th/{name}",
            "workdir": "", "status": "delivered"}


def drills(n=3):
    return [job(f"drill{'abcdef'[i]}", f"12-{10 + i}", f"สว่านไร้สาย {'ABCDEF'[i]} 21V") for i in range(n)]


def test_the_survey_counts_products_not_clips_and_days_not_batches():
    rows = drills() + [job("drilla-2", "12-20", "สว่านไร้สาย A2 21V"), job("drilla-again", "12-21", "สว่านไร้สาย อื่น", link="https://s.shopee.co.th/drilla")]
    rows += [job(f"pc{'abcd'[i]}", "12-14", f"คอมประกอบ {'abcd'[i]}") for i in range(4)] + [job("x", "12-01", "พวงกุญแจ Clicker"), job("m", "12-01", "MONITOR 27'' IPS 180Hz จอคอม")]
    res = sf.survey(rows, {j["job"]: j["product"] for j in rows}, NOW)
    tool, pc = res["kinds"]
    assert (tool["kind"], tool["products"], tool["clips"], tool["days"], tool["recent"]) == ("tool", 3, 5, 5, 2)          # drill b came on 12-11 10:00, 14 days and two hours ago
    assert (pc["kind"], pc["products"], pc["days"], pc["printed"]) == ("pcset", 4, 1, 0) and pc["points"] < tool["points"]
    assert res["scenes"] == {"monitor": 1} and len(res["unknown"]) == 1 and res["clips"] == 11
    said = sf.text(res)
    assert said.index("เครื่องมือช่าง") < said.index("คอมประกอบ") and "ต้องถามฟิกบ่อย" in said and "ยังไม่มีตัวเลขว่าช่วยยอดขาย" in said


def test_titles_in_one_pass_are_the_titles_of_the_board_gate(tmp_path, monkeypatch):
    db = tmp_path / "state.db"
    c = sqlite3.connect(db); c.execute("CREATE TABLE messages (role, content, timestamp, tool_name)")
    t0 = cj._epoch("2026-12-10T10:00:00+07:00")
    c.executemany("INSERT INTO messages VALUES ('user', ?, ?, NULL)", [
        ("ลองดู สว่านไร้สาย A 21V ในราคา ฿990 https://s.shopee.co.th/drilla", t0 - 60), ("https://s.shopee.co.th/drillb", t0 + 86000), ("ผ่าน", t0 + 5)])
    c.commit(); c.close()
    monkeypatch.setattr(cj, "HERMES_DB", str(db))
    rows = drills()
    got = sf.titles(rows)
    assert got == {"drilla": "ลองดู สว่านไร้สาย A 21V", "drillb": "สว่านไร้สาย B 21V", "drillc": "สว่านไร้สาย C 21V"}
    assert got == {j["job"]: cj.order_title(j) for j in rows}
    assert sf.titles([]) == {}


BOARD = ("🎬 Storyboard: Drill · 6 วิ\n🎨 สูตร: จ่อ ถอย ดัน แล้วตัดฉับ (rc-8)\n1. [H 6 วิ] สองมือจับสว่านจ่อเต็มจอ → กล้องถอยเร็ว → กล้องดันเร็ว — พากย์: \"เจาะผนังทีไรเมื่อยมือ\" — "
         "มือ: ซ้าย ถือตัวเครื่อง / ขวา จับด้าม · สินค้า อยู่ในมือจนจบ — กราฟิก: pill \"21V\" — กล้อง: ถอยเร็ว → ดันเร็ว\n✂️ ตัดต่อ: ตัดฉับ @6\n")


def test_board_check_offers_the_line_once_a_week_and_never_stops_a_board(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cj, "DIR", str(tmp_path / "jobs")); monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db"))
    for gate in ("recipe_board_check", "hook_board_check"):
        monkeypatch.setattr(cj, gate, lambda *a, **k: None)
    (tmp_path / "jobs").mkdir()
    today = cj.iso()
    for j in drills(2):
        (tmp_path / "jobs" / f"{j['job']}.json").write_text(json.dumps({**j, "created": today}), encoding="utf-8")

    def new(name):
        wd = tmp_path / name; wd.mkdir()
        assert cj.main(["intake", name, "--product", f"สว่านไร้สาย {name} 21V", "--mode", "hands", "--workdir", str(wd)]) == 0
        (wd / "board.txt").write_text(BOARD, encoding="utf-8")
        return wd / "board.txt"

    def check(name):
        capsys.readouterr()
        assert cj.main(["board", name, "--check"]) == 0, capsys.readouterr().err
        return json.loads(capsys.readouterr().out)

    board = new("drillq")
    line = check("drillq")["scene3d_hint"]["line"]
    assert line.startswith(sf.MARK) and "🧊" not in line and "3 ตัว" in line
    board.write_text(BOARD + line + "\n", encoding="utf-8")
    assert "scene3d_hint" not in check("drillq") and cj.load("drillq")["scene3d_told"]["kind"] == "tool"
    assert cj.insert_problems(cj.load("drillq"), {}) == []                              # deliver: no promise was made
    new("drillz")
    assert "scene3d_hint" not in check("drillz")                                        # told this week
    j = cj.load("drillq"); j["scene3d_told"]["at"] = "2026-01-01T00:00:00+07:00"; cj.save(j)
    assert "4 ตัว" in check("drillz")["scene3d_hint"]["line"]

    monkeypatch.setattr(sf, "jobs_so_far", lambda: 1 / 0)
    assert "scene3d_hint" not in check("drillz")                                        # a broken hint is no broken board


def test_a_one_off_kind_is_not_mentioned(tmp_path, monkeypatch):
    monkeypatch.setattr(cj, "DIR", str(tmp_path)); monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db"))
    for j in drills(2):
        (tmp_path / f"{j['job']}.json").write_text(json.dumps(j), encoding="utf-8")
    assert sf.board_hint(drills(1)[0], NOW) is None
