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


def close(tmp_path, monkeypatch, title, mode="hands", others=(), report=None):
    """The 🏁 message Fix gets for this product."""
    d = tmp_path / "jobs"; d.mkdir(exist_ok=True)
    monkeypatch.setattr(cj, "DIR", str(d)); monkeypatch.setattr(cj, "HERMES_DB", str(tmp_path / "none.db"))
    said = []
    monkeypatch.setattr(cj, "notify", lambda text, keyboard=None: said.append(text) or True)
    wd = tmp_path / "w"; wd.mkdir(exist_ok=True)
    if report is not None:
        (wd / "report.json").write_text(json.dumps(report), encoding="utf-8")
    base = {"shots": [], "events": [], "production": "auto", "delivery": {"at": cj.iso()}, "updated": cj.iso()}
    for j in (*others, {**job("me", "12-25", title, mode), "workdir": str(wd)}):
        (d / f"{j['job']}.json").write_text(json.dumps({**base, **j}), encoding="utf-8")
    assert cj.main(["close", "me"]) == 0
    assert len(said) == 1 and said[0].startswith("🏁 ปิดงาน me") and cj.load("me")["close"]["state"] == "closed"
    return said[0]


def test_every_clip_ends_with_a_word_on_3d(tmp_path, monkeypatch):
    say = lambda title, **k: close(tmp_path, monkeypatch, title, **k)          # noqa: E731
    worth = say("สว่านไร้สาย ME 21V", others=drills(2))
    assert "ควรทำฉากเก็บไว้" in worth and "ทำมาแล้ว 3 ตัว" in worth and worth.endswith('พิมพ์ว่า "ทำฉาก 3D เครื่องมือช่างไร้สาย"')
    assert "ยังไม่ต้องทำฉาก · เครื่องโกนหนวดไฟฟ้า เพิ่งเคยทำ 1 ตัว" in say("AirNub Mini Electric Shaver")
    assert "ไม่ต้องทำ · " + sf.SKIN in say("เสื้อยืด Oversize 100% Heavy Cotton")
    assert "ยังไม่รู้จัก" in say("พวงกุญแจ Clicker AI")
    psu = "CORSAIR POWER SUPPLY 750W CX750"
    assert "มีฉากพร้อมใช้ แต่คลิปนี้ไม่ได้ใส่" in say(psu) and say(psu, report={"insert3d": {"start": 3}}).endswith("🧊 3D: คลิปนี้ใส่แล้ว")


def test_a_game_clip_hears_nothing_of_3d(tmp_path, monkeypatch):
    assert "3D" not in close(tmp_path, monkeypatch, "Resident Evil Requiem Anniversary Edition (PS5)", mode="gameplay")
    assert "3D" not in close(tmp_path, monkeypatch, "PS5 GUNDAM ROGUE ORBIT (R3/ASIA) (GAME) (ENG)", mode="gameplay")
    assert "มีฉากพร้อมใช้" in close(tmp_path, monkeypatch, "CORSAIR POWER SUPPLY 750W CX750", mode="gameplay")


def test_broken_advice_still_closes_the_job(tmp_path, monkeypatch):
    monkeypatch.setattr(sf, "verdict", lambda *a: 1 / 0)
    assert "3D" not in close(tmp_path, monkeypatch, "สว่านไร้สาย ME 21V")


def test_a_watch_says_what_may_not_be_shown(tmp_path, monkeypatch):
    watches = [job(f"w{'ab'[i]}", "12-20", f"HUAWEI WATCH {'AB'[i]}") for i in range(2)]
    assert "⚠️ ห้ามโชว์ค่าวัดสุขภาพ" in (said := close(tmp_path, monkeypatch, "HUAWEI Watch D3 (Mocha)", others=watches))
    assert said.endswith('"ทำฉาก 3D สมาร์ทวอทช์"')
