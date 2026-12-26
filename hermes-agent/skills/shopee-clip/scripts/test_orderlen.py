"""The board is as long as the clip Fix ordered (2026-12-27: «บอกทำคลิป 10 วิ ทำไม storyboard ออกมา 8 วิ»)."""
import json
import re
import time

import pytest
import test_clipjob
import test_review_1226 as r26

cj = test_clipjob.cj
home = r26.home
LINK = "https://s.shopee.co.th/5VXyknVT0l"
ORDER = f"ลองดู แผ่นแปะ 2สูตร (1ซอง2แผ่น) ในราคา ฿38 ที่ Shopee {LINK} ทำคลิป shopee 10 วิ ตัวละครผู้ชาย"


@pytest.fixture(autouse=True)
def no_override(monkeypatch):
    monkeypatch.delenv("ORDER_LEN_OK", raising=False)


def job(home, secs, order=None, mode="presenter", said=()):
    """A job at the board: `secs` = its shot lines, `said` = what he typed after the order."""
    t = time.time() - 600
    (home / "state.db").unlink(missing_ok=True)
    r26.db(home / "state.db", [(t, "user", ORDER, None), *((t + 60 + i, "user", w, None) for i, w in enumerate(said))])
    (home / "board.txt").write_text("🧑 Storyboard: แผ่นแปะ · 8–10 วิ\n" + "\n".join(
        f"{k}. [🧑 {s} วิ] ถือซอง" for k, s in enumerate(secs, 1)) + "\n📊 สรุป\n", encoding="utf-8")
    return {"job": "k", "mode": mode, "product": "แผ่นแปะ", "link": LINK, "workdir": str(home), "created": cj.iso(t + 10),
            "order": {"mode": mode, "seconds": 10} if order is None else order, "status": "open", "shots": [], "events": []}


def test_an_eight_second_board_for_a_ten_second_order_is_refused(home):
    with pytest.raises(cj.Refused, match="add up to 8 s, Fix ordered 10 s"):
        cj.length_board_check(job(home, [8]))
    with pytest.raises(cj.Refused, match="add up to 16 s"):
        cj.length_board_check(job(home, [8, 8]))


@pytest.mark.parametrize("secs,mode", [([10], "presenter"), ([6, 4], "hands"), ([10], "product")])
def test_the_ordered_length_passes(home, secs, mode):
    cj.length_board_check(job(home, secs, mode=mode))


def test_a_length_he_typed_later_counts(home):
    """huawei-pura-x-max 12-23, portable-inverter 12-21: 10 s orders he made 15 s himself."""
    said = ["เปลี่ยนเป็นแบบคลิปมือ 15 วินาทีให้หน่อย"]
    cj.length_board_check(job(home, [8, 7], mode="hands", said=said))
    with pytest.raises(cj.Refused):
        cj.length_board_check(job(home, [8], mode="hands", said=said))


def test_a_quoted_board_does_not_name_a_length(home):
    with pytest.raises(cj.Refused):
        cj.length_board_check(job(home, [8], said=['[Replying to: "บอร์ด แผ่นแปะ · 1 ช็อต 8 วิ"]\n\nแก้ headline']))


def test_no_length_in_the_order_or_on_the_board_is_no_verdict(home):
    cj.length_board_check(job(home, [6, 4], order={"mode": "presenter"}))
    cj.length_board_check(job(home, []))
    cj.length_board_check(job(home, [8], mode="gameplay"))


def test_lite_takes_the_nearest_multiple_of_eight(home, monkeypatch):
    lite = {"mode": "presenter", "seconds": 20, "model": "lite"}
    cj.length_board_check(job(home, [8, 8], order=lite))
    cj.length_board_check(job(home, [8, 8, 8], order=lite))
    with pytest.raises(cj.Refused):
        cj.length_board_check(job(home, [8], order=lite))
    monkeypatch.setattr(cj, "squat_hold", lambda j: 0.73)
    cj.length_board_check(job(home, [8]))


def test_an_odd_order_may_land_one_second_off(home):
    odd = {"mode": "presenter", "seconds": 15}
    cj.length_board_check(job(home, [8, 6], order=odd))
    with pytest.raises(cj.Refused):
        cj.length_board_check(job(home, [8, 4], order=odd))


def test_the_question_says_when_the_board_is_not_the_ordered_length(home):
    assert "สั่ง 10 วิ · บอร์ดนี้ 8 วิ" in cj.approval_question(job(home, [8]))["question"]
    assert "สั่ง" not in cj.approval_question(job(home, [10]))["question"]


@pytest.mark.parametrize("args", [["--check"], ["--hook-id", "home-9"]])
def test_the_board_command_runs_it_first(home, args, capsys, monkeypatch):
    j = job(home, [8])
    cj.save(j)
    monkeypatch.setattr("sys.argv", ["clipjob.py", "board", "k", *args])
    try:
        cj.main()
    except (SystemExit, cj.Refused) as e:
        print(e)
    got = capsys.readouterr()
    assert re.search("Fix ordered 10 s", got.out + got.err)
    assert not (json.load(open(cj.path_of("k"))).get("board") or {}).get("sent")
