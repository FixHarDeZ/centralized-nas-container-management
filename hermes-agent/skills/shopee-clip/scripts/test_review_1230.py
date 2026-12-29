"""Gates of the 2026-12-29 night (review 12-30): Flow's refusal read as one, a child Flow refuses, the 3D insert only Fix drops, a ✋ board without a
voice, and a cover that promises what the listing does not say."""
import json
import os

import boardread
import claimrule
import insert3d
import kit
import pytest
import test_clipjob as tc
import turngate as tg

cj = tc.cj


@pytest.fixture
def says(monkeypatch):
    words = []
    monkeypatch.setattr(cj, "job_words", lambda j, since, rows=None: [(ts, t) for ts, t in words if ts >= since])
    return words


def flow_job(tmp_path, name, mode, product, shots=1):
    return {**cj.new_job(name, "gameplay", product, "https://s.shopee.co.th/x"), "mode": mode, "workdir": str(tmp_path),
            "shots": [{"k": k, "state": "pending", "attempts": []} for k in range(1, shots + 1)]}


def gigabyte(tmp_path, t0):
    """gigabyte-rx9070gre 12-29: both shots packed at once, shot 1 back and approved within one second, shot 2 refused by Flow."""
    j = {**flow_job(tmp_path, "gigabyte-rx9070gre", "hands", "RX 9070 GRE", 2), "production": "prompt"}
    j["shots"][0].update(state="approved"); j["shots"][1].update(state="packed")
    j["events"] = [{"ts": cj.iso(t0 + s), "msg": m} for s, m in ((0, "packed shots [1, 2]"), (300, "ingest shot 1: a.mp4 -> shot1_a1.mp4"),
                                                                 (340, "ready shot 1 pass=True"), (340, "decide shot 1: approve"))]
    return j


# ---------------------------------------------------------------- 1. «ไม่ผ่าน» with a prompt out and no clip back
def test_a_file_for_shot_1_does_not_answer_the_refusal_of_shot_2(tmp_path):
    t0 = cj.now() - 3600; j = gigabyte(tmp_path, t0)
    r = tg.refused_prompt(j, [(t0 + 500, "Gigabytes prompt shot 2 ไม่ผ่าน")], cj._epoch)
    assert r["k"] == 2 and r["n"] == 1 and r["last"]
    order = tg.iu_step({**j, "_refused": r})[1]
    assert "never ask him what is wrong with it" in order and "refused gigabyte-rx9070gre 2 --card" in order


def test_a_bare_no_counts_only_while_he_holds_the_prompt(tmp_path):
    t0 = cj.now() - 3600; j = gigabyte(tmp_path, t0)
    his = [(t0 + 700, "ไม่ผ่านเหมือนเดิม"), (t0 + 500, "Gigabytes prompt shot 2 ไม่ผ่าน")]
    assert tg.refused_prompt(j, his, cj._epoch)["n"] == 2
    ev = [(cj._epoch(e["ts"]), e["msg"]) for e in j["events"]]
    assert tg.refusals([(t0 + 320, "ไม่ผ่าน")], ev, 1) == []                              # shot 1 is back: his verdict on a clip
    assert tg.refusals([(t0 + 340.5, "ไม่ผ่าน")], [*ev, (t0 + 340, "ready shot 1 pass=True")], 2) == []       # shot 1 in review: about that one
    assert tg.refusals([(t0 + 500, "shot 1 ไม่ผ่าน")], ev, 2) == []
    for t in ("ไม่ผ่าน มือเกินมาข้างนึง", "ผ่าน", "สินค้าไม่ผ่าน อย. หรอ"):
        assert tg.refusals([(t0 + 500, t)], ev, 2) == [], t


@pytest.mark.parametrize("q,hit", [
    ("ช็อต 2 ไม่ผ่านตรงไหนคะ ไอยูจะแก้ให้ตรงจุด", True), ("ยังไม่ผ่านเหมือนเดิม ไอยูอยากรู้จุดที่ผิดใน prompt ช็อต 2 ค่ะ บอกสั้นๆ ว่าพบอะไร", True),
    ("ขอให้ฟิกช่วยระบุจุดเดียว (หรือส่งคลิปช็อต 2 ที่ไม่ผ่านมาให้ดูได้เลยค่ะ)", True), ("Flow ไม่รับช็อต 2 จะเอาแค่ช็อต 1 หรือยกเลิกคะ", False),
    ("บอร์ด GIGABYTE RX 9070 GRE · 2 ช็อต 10 วิ ผ่านไหมคะ", False)])
def test_the_question_about_a_picture_he_never_got(q, hit):
    assert bool(tg.WHAT_WRONG_RE.search(q)) is hit


def test_ask_gate_stops_that_question(tmp_path, monkeypatch):
    t0 = cj.now() - 3600; j = gigabyte(tmp_path, t0)
    monkeypatch.setattr(cj, "open_jobs", lambda t=None: [j])
    said = [(t0 + 700, "ไม่ผ่านเหมือนเดิม")]
    monkeypatch.setattr(cj, "turn_state", lambda s, db=None: {"said": said, "src": [(t, False) for _, t in said]})
    got = cj.ask_gate("s", {"questions": [{"question": "ช็อต 2 ไม่ผ่านตรงไหนคะ", "choices": ["มือ", "การ์ด"]}]})
    assert "FLOW refused the prompt" in got and "drop-shot" not in got


# ---------------------------------------------------------------- 2. a refusal over a child
CARD = "Failed: this prompt might violate our policies about harmful content involving minors"


def test_minors_on_the_card_stops_the_shot(tmp_path, says):
    j = tc.job(shots=2, prod="auto"); j["workdir"] = str(tmp_path)
    j["shots"][0]["state"] = "approved"; j["shots"][1].update(state="submitted", attempts=[{"via": "auto", "submitted_at": cj.iso(cj.now() - 60)}])
    assert cj.submit_failed(j, 2, CARD) is False                                         # never the same prompt again by Fix's hand
    label, order = tg.iu_step(j)
    assert "«เอาแค่ช็อต 1»" in order and "No other wording" in order and "เด็ก" in label
    p = tmp_path / "shot2.txt"
    p.write_text("The mother walks behind the 3-year-old small child on the bike.")
    says.append((cj.now() + 5, "ส่งรอบ3"))
    with pytest.raises(cj.Refused, match="still has"):
        cj.minors_check(j, 2)
    p.write_text("The balance bike stands on the path. No people or children in frame.")
    cj.minors_check(j, 2)
    says.clear()
    with pytest.raises(cj.Refused, match="not chosen yet"):
        cj.minors_check(j, 2)
    says.append((cj.now() + 5, "จบที่ shot แรกพอ gen ยังไงก็ไม่ผ่าน"))                       # 22:50, he had to say it again at 22:51
    assert cj.drop_shot(j, 2, "Flow: minors")["shots"] == 1


@pytest.mark.parametrize("card,hit", [(CARD, True), ("เนื้อหาที่เป็นอันตรายเกี่ยวกับผู้เยาว์", True), ("นโยบายความปลอดภัยของเด็ก", True), ("a minor difference in colour", False),
                                      ("This prompt might violate our policies on prominent people", False), ("no 4s tile for the mother + child shot", False)])
def test_what_names_minors(card, hit):
    assert tg.names_minors(card) is hit


def test_the_card_off_his_screenshot(tmp_path):
    j = gigabyte(tmp_path, cj.now() - 3600)
    with pytest.raises(cj.Refused, match="approved"):
        cj.card_refused(j, 1, CARD)
    with pytest.raises(cj.Refused, match="as his screenshot"):
        cj.card_refused(j, 2, "ไม่ผ่าน")
    assert "pack gigabyte-rx9070gre --shot 2" in cj.card_refused(j, 2, "This prompt might violate our policies on third-party content")
    assert tg.minors_shot(j) is None
    assert "No other wording" in cj.card_refused(j, 2, CARD) and tg.minors_shot(j)["k"] == 2
    cj.card_settled(j["shots"][1])
    assert tg.minors_shot(j) is None and j["shots"][1]["no_child"]


# ---------------------------------------------------------------- 3. his word about the 3D insert
@pytest.mark.parametrize("texts,word", [
    (["clarify: ใส่พากย์ไทย + ซับ + แทรก 3D"], "yes"), (["ข้าม 3d ไปก่อน"], "no"), (["ทำแทรก 3D", "ตัดท่อน 3D ออก"], "no"), (["ไม่เอา 3D", "ใส่ 3D ด้วยดีกว่า"], "yes"),
    (["งาน mainboard ล่าสุดไม่มี 3d เพราะเรายังไม่ได้ทำไว้ใช่ไหม งั้นทำเลย"], None), (["ผ่าน Ryzen 7 7700X3D"], None), (["เอาท่อน 3D ออก"], "no"), ([], None)])
def test_his_last_word_on_the_insert(texts, word):
    assert insert3d.his_word(texts) == word


# ---------------------------------------------------------------- 4. a ✋ board without a voice
SILENT = ('🎬 Storyboard: X\n1. [✋ 6 วิ] เมนบอร์ดจ่อเต็มจอ — พากย์: (ไม่มีเสียงพูด) — มือ: ซ้าย รองบอร์ด — กราฟิก: headline "ซ็อกเก็ต AM5" · pill "AM5 DDR5"\n'
          '2. [✋ 4 วิ] ฉากเดิม — พากย์: (ไม่มีเสียงพูด) — กล้อง: ดันเร็ว\n🧊 แทรก 3D 5-6 วิ: x — พากย์: "ข้างในมีแรมดีดีอาร์ห้า" / "เสียบการ์ดจอได้"\n')


def test_a_headline_is_no_voice_line():
    assert boardread.voice(SILENT) == ["ข้างในมีแรมดีดีอาร์ห้า", "เสียบการ์ดจอได้"] and boardread.silent(SILENT) and "ซ็อกเก็ต AM5" in boardread.drawn(SILENT)
    one = SILENT.replace("พากย์: (ไม่มีเสียงพูด) — กล้อง", 'พากย์: "ใส่แรมได้สี่แถวเลยค่ะ" — กล้อง')
    assert not boardread.silent(one) and not boardread.silent("🎬 Storyboard: X\n")


@pytest.mark.parametrize("order,mode,ok", [("ทำคลิป shopee 10 วิ คลิปมือ", "hands", False), ("คลิปมือ ไม่ต้องมีเสียงพูด", "hands", True), ("คลิปมือ ไม่ต้องพากย์", "hands", True),
                                           ("คลิปมือ ตัวละครไม่ต้องพูด", "hands", False), ("คลิปสินค้า", "product", True),
                                           ("ลองดู พัดลมไม่มีเสียง เงียบ ในราคา ฿9 ที่ Shopee ทำคลิปมือ", "hands", False)])
def test_a_silent_hands_board_needs_his_order(tmp_path, says, monkeypatch, order, mode, ok):
    monkeypatch.setattr(cj, "recent_boards", lambda j, n: [])
    j = flow_job(tmp_path, "dark-hero", mode, "ROG X870E", 2)
    (tmp_path / "board.txt").write_text(SILENT, encoding="utf-8")
    says.append((cj.now() + 1, order))
    if ok:
        return cj.words_board_check(j)
    with pytest.raises(cj.Refused, match="no shot has a voice line"):
        cj.words_board_check(j)


# ---------------------------------------------------------------- 5. what the cover and a new voice line promise
YY = "⭐️Y&YToys Kids⭐ รถขาไถ รถบาลานซ์เด็ก จักรยานสมดุล จักรยานทรงตัว ลายน่ารัก มีเพลง มีไฟ"
FAN = "CUKTECH BF02 + BC01 พัดลม Jet Fan พัดลมพกพา พร้อมสายต่อพ่วงแม่เหล็ก Power-Pin ลมแรง 11 m/s จ่ายไฟสูงสุด 33W -1Y"


@pytest.mark.parametrize("title,text,bad", [
    (YY, "ล้อใหญ่ไม่ลื่น ล้อกันลื่น", "ไม่ลื่น"), (YY, "ล้อใหญ่ ขับลื่น มั่นคง มีเพลง มีไฟ", None), (FAN, "ลม 11 m/s USB-C", "USB-C"), (FAN, "ลมแรงพอใช้ทั้งวันเลยค่ะ", "ทั้งวัน"),
    (FAN + " USB Type-C 4000mAh", "ใช้ทั้งวัน ชาร์จ USB-C", None), ("รองเท้าแตะ ADDA", "ใส่สบายทั้งวัน!", None), (FAN, "จ่ายไฟสูงสุด 33W", None)])
def test_the_listing_says_it_or_it_goes(title, text, bad):
    got = claimrule.listing_problems([("cover", text)], title)
    assert (bad in got[0]) if bad else got == []


def test_the_magnet_is_on_the_cable():
    assert "«สายต่อพ่วง»" in claimrule.magnet_problems(FAN, [("cover", "พัดลมพกพาหนีบได้ ตัวหนีบแม่เหล็ก")])[0]
    assert claimrule.magnet_problems(FAN, [("cover", "สายแม่เหล็ก Power-Pin")]) == [] == claimrule.magnet_problems("เคสแม่เหล็ก", [("cover", "เคสแม่เหล็ก")])
    assert claimrule.magnet_problems("พัดลมหนีบโต๊ะ", [("cover", "ฐานแม่เหล็ก")]) == []            # the title gives it to nothing: not judged


def test_deliver_holds_the_cover_to_the_listing_not_to_the_board(tmp_path, monkeypatch):
    import argparse
    j = flow_job(tmp_path, "yy", "presenter", "Y&Y ล้อใหญ่ไม่ลื่น")
    (tmp_path / "board.txt").write_text('1. [H 6 วิ] x — พากย์: "ล้อใหญ่ไม่ลื่นเลยค่ะ" — กราฟิก: headline "ล้อใหญ่ไม่ลื่น"\n', encoding="utf-8")
    monkeypatch.setattr(cj, "order_title", lambda j: YY)
    monkeypatch.setattr(cj, "cover_words", lambda c: c)
    gfx = {"headlines": [{"text": "ล้อใหญ่ไม่ลื่น"}]}

    def run(cover, notes="", subs=()):
        a = argparse.Namespace(cover=cover, notes=notes, caption="", comment="")
        return cj.claim_deliver_problems(j, a, {"subs": [[0, 1, s] for s in subs]}, gfx)
    assert "the cover" in run("ล้อกันลื่น")[0] and run("ล้อใหญ่ ขับลื่น") == []                        # the headline is on the board Fix passed
    assert run("รถขาไถ", subs=["ล้อใหญ่ไม่ลื่นเลยค่ะ"]) == []                                       # so is this line
    (tmp_path / "vo_plan.json").write_text(json.dumps({"phrases": [{"say": "เล่นได้ทั้งวันเลยค่ะ", "sub": "สนุก"}]}), encoding="utf-8")
    assert "voice line that is not on the board" in run("รถขาไถ")[0]
    monkeypatch.setenv("CLAIM_OK", "1")
    assert run("ล้อกันลื่น") and run("ล้อกันลื่น", "คำว่ากันลื่นกับเล่นได้ทั้งวันอยู่บนรูปในลิสต์ติ้ง") == []


def test_the_voice_read_is_the_one_on_the_clip(tmp_path):
    """cuktech 12-30: the voice was tuned as vo_plan2.json, deliver judged the line of vo_plan.json that is not on the clip."""
    j = {"workdir": str(tmp_path)}
    old, new = ({"phrases": [{"say": "หนีบโต๊ะ", "sub": "หนีบโต๊ะ"}, {"say": s, "sub": u}]} for s, u in (("ใช้ทั้งวัน", "ขอบโต๊ะ"), ("จ่ายไฟสามสิบสามวัตต์", "จ่ายไฟ 33W")))
    report = {"subs": [[0, 1, "หนีบโต๊ะ"], [1, 2, "จ่ายไฟ 33W"]]}
    for first, second in (("vo_plan2.json", "vo_plan.json"), ("vo_plan.json", "vo_plan2.json")):            # whichever was written last
        (tmp_path / first).write_text(json.dumps(new), encoding="utf-8"); os.utime(tmp_path / first, (1, 1))
        (tmp_path / second).write_text(json.dumps(old), encoding="utf-8")
        assert cj.new_voice(j, report, "") == ["หนีบโต๊ะ", "จ่ายไฟสามสิบสามวัตต์"]
    (tmp_path / "vo_plan.json").unlink(); (tmp_path / "vo_plan2.json").write_text(json.dumps(old), encoding="utf-8")
    assert cj.new_voice(j, report, "") == ["หนีบโต๊ะ", "จ่ายไฟ 33W"]                                       # no plan of this voice: the subs


def test_kit_reads_his_cut():
    assert kit.cut_words(["จบที่ shot แรกพอ gen ยังไงก็ไม่ผ่าน"]) and not kit.cut_words(["ช็อตแรกได้แล้ว"])
