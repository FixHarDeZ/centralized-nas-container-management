import importlib.util, os, sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ctarule
import post_presenter as pp
import test_clipjob as tc
cj = tc.cj

LINK = "กลิ่นก็มีให้เลือกเพียบ ลิงก์อยู่ใต้คลิปนะจ๊ะ ไปดูรายละเอียดกันได้เลย"
GOOD = "หอมมาก สดชื่นทั้งวัน กลิ่นก็มีให้เลือกเพียบ"


def test_any_link_line_is_named():
    """Fix 2026-12-04: no clip ends on 'ลิงก์อยู่ใต้คลิป' any more — the line is refused wherever it sits."""
    why = ctarule.problem(LINK)
    assert "ลิงก์อยู่ใต้คลิปนะจ๊ะ" in why and "ไปดูรายละเอียดกันได้เลย" in why and "กลิ่น" not in why
    assert ctarule.problem("พิกัดลิงก์ใต้คลิปนะจ๊ะ! รีบเลยนะ")
    assert ctarule.problem("สนใจกดดูได้เลยนะ")                     # the call to action alone counts too
    assert ctarule.problem(GOOD) == ""
    assert ctarule.problem("สั่งงานด้วยเสียง ดูหนังได้ทั้งวัน") == ""      # ordinary สั่ง / ดู is not a CTA


def test_a_brand_called_link_is_not_a_link_line():
    """tplink-deco-be85 12-18: refused twice at the board, flagged in the post report."""
    for t in ("ทีพีลิงก์ Deco BE85 เน็ตแรง", "TP-Link Deco เร็วมาก", "TP Link Deco", "เราเตอร์ D-Link ตัวนี้"):
        assert ctarule.problem(t) == "" and ctarule.link_span(ctarule.phrases(t)) is None, t
        assert ctarule.pill_problem(t) == "", t
    why = ctarule.problem("ทีพีลิงก์ ตัวนี้ดี ลิงก์อยู่ใต้คลิป")
    assert "ลิงก์อยู่ใต้คลิป" in why and "ทีพี" not in why
    assert ctarule.link_span(["TP", "Link", "ตัวนี้", "กดดูได้เลย"]) == (3, 3)
    assert ctarule.problem("ของดี ลิงก์อยู่ตรงนี้") and ctarule.problem("ทีพีลิงก์อยู่ใต้คลิป") and ctarule.pill_problem("Link below")


def test_voiceover_block_is_read_from_a_prompt():
    prompt = 'Scene…\nAudio (Thai voiceover): "%s"\nON-SCREEN TEXT: NONE' % LINK
    assert ctarule.voiceover(prompt) == LINK
    assert ctarule.link_span(ctarule.phrases(LINK)) == (1, 2)
    assert ctarule.voiceover("NO link / CTA wording in this shot.\nON-SCREEN TEXT: NONE") == ""   # silent shot


def test_pills_pointing_at_the_link_are_named():
    for t in ("Link below!", "LINK IN BIO", "Tap the cart", "ลิงก์ใต้คลิป"):
        assert ctarule.pill_problem(t), t
    for t in ("Soft Tip", "Easy Pump", "OPEN WORLD"):
        assert ctarule.pill_problem(t) == "", t


@pytest.fixture(autouse=True)
def _no_prompt_left_behind():
    yield                                         # test_clipjob's jobs share one workdir
    for f in os.listdir(cj.WORK) if os.path.isdir(cj.WORK) else []:
        d = os.path.join(cj.WORK, f)
        for n in os.listdir(d) if os.path.isdir(d) else []:
            if n.startswith("shot") and n.endswith(".txt"):
                os.remove(os.path.join(d, n))


def cj_ledger():
    return ("HANDS AND LIMBS: exactly TWO arms and TWO hands, nothing floats.\n"
            "Beat 1 hands: left = holds the product; right = free, points at it; products = product in left\n")


def _prompt(j, script, k=None):
    os.makedirs(j["workdir"], exist_ok=True)
    k = k or len(j["shots"])
    open(os.path.join(j["workdir"], f"shot{k}.txt"), "w", encoding="utf-8").write(
        'x\nAudio (Thai voiceover): "%s"\n' % script + cj_ledger())
    return k


def test_reserve_refuses_a_link_line_in_the_final_shot_before_credits(monkeypatch):
    j = tc.job(shots=1, prod="auto")
    k = _prompt(j, LINK)
    with pytest.raises(cj.Refused, match="ห้ามมีประโยคลิงก์"):
        cj.reserve(j, k, None, 1000.0)
    monkeypatch.setenv("CTA_OK", "1")                             # Fix asked for a link line in this clip
    cj.reserve(j, k, None, 1000.0)


def test_reserve_passes_a_script_without_a_link_line():
    j = tc.job(shots=1, prod="auto")
    cj.reserve(j, _prompt(j, GOOD), None, 1000.0)


def test_pack_refuses_a_link_line_in_any_shot():
    j = tc.job(shots=2, prod="prompt")
    _prompt(j, GOOD, 2)
    _prompt(j, LINK, 1)
    with pytest.raises(cj.Refused, match="shot 1 .*ห้ามมีประโยคลิงก์"):
        cj.cmd_pack(j, None, True)


def test_an_old_point_down_ending_copied_into_a_prompt_is_refused():
    """110 delivered shot files end on ท่าชี้ลง + wink, and new prompts are copied from the last one."""
    j = tc.job(shots=1, prod="auto")
    k = _prompt(j, GOOD)
    path = os.path.join(j["workdir"], f"shot{k}.txt")
    open(path, "a", encoding="utf-8").write("4. wink + points down next to the product\n")
    with pytest.raises(cj.Refused, match="points down"):
        cj.reserve(j, k, None, 1000.0)
    assert ctarule.gesture_problem("จังหวะคลิป: ... → ท่าชี้ลง + ยิ้มขยิบตาตอนจบ")
    assert ctarule.gesture_problem("she holds the product up to the camera and smiles, a wink") == ""
    assert ctarule.gesture_problem("no pointing down. จบด้วยถือสินค้า (ไม่มีท่าชี้ลง)") == ""      # negated = fine


def test_deliver_names_link_text_on_screen():
    report = {"pills": [[0.4, 2.0, "Soft Tip"], [7.6, 9.8, "Link below!"]]}
    gfx = {"headlines": [{"text": "LINK IN BIO", "start": 1, "end": 2}], "stickers": [{"kind": "star"}]}
    probs = cj.link_text_problems(report, gfx)
    assert len(probs) == 2 and "Link below!" in probs[0] and "LINK IN BIO" in probs[1]
    assert cj.link_text_problems({"pills": [[0, 1, "Soft Tip"]]}, {}) == []


def test_a_cut_up_brand_name_is_one_word_again():
    known = {"ครีม", "อาบน้ำ", "กุ", "บุ", "โฉมใหม่", "ก็", "ดี"}
    assert pp.glue_names(["ครีม", "อาบน้ำ", "โช", "กุ", "บุ", "สซึ", "โฉมใหม่"], known) == \
        ["ครีม", "อาบน้ำ", "โชกุบุสซึ", "โฉมใหม่"]
    assert pp.glue_names(["ก็", "ดี", "ครีม"], known) == ["ก็", "ดี", "ครีม"]      # short known words stay apart
