"""Gates of 2026-12-24 around the board, the caption and the final file: her clothes, the listing's PRE-ORDER / GAME KEY CARD, the copy
IU made of the final."""
import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest
import test_clipjob

cj = test_clipjob.cj
SET = "Set: โต๊ะคาเฟ่ไม้สีอ่อน น้องมิ้มใส่เสื้อเชิ้ตลำลองสีครีม นั่งคุยกับกล้อง"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for n in ("OUTFIT_OK", "LISTING_OK"):
        monkeypatch.delenv(n, raising=False)


def outfit(tmp_path, board=SET, product="ไมค์ไร้สาย ไมค์หนีบปกเสื้อ", mode="presenter", **spec):
    (tmp_path / "board.txt").write_text("🎬 Storyboard: x\n" + board + '\n1. พากย์: "เสื้อก็หนีบได้"\n', encoding="utf-8")
    return cj.outfit_problems({"mode": mode, "product": product, "workdir": str(tmp_path)},
                              {"presenter": "The attached character chip, Thai woman", "set": "Warm cafe", "shots": [], **spec})


def test_the_clothes_of_the_board_reach_the_prompt(tmp_path, monkeypatch):
    assert "เสื้อเชิ้ต" in outfit(tmp_path)[0]
    assert not outfit(tmp_path, presenter="Thai woman wearing a casual cream button-up shirt")
    assert not outfit(tmp_path, shots=[{"actions": ["She sits in her cream shirt"]}])
    assert not outfit(tmp_path, board="Set: โต๊ะคาเฟ่ไม้ ใส่ของบนโต๊ะ")                       # no clothes on the board; the voice line is not one
    assert not outfit(tmp_path, product="เสื้อเชิ้ตลินิน") and not outfit(tmp_path, mode="hands")
    monkeypatch.setenv("OUTFIT_OK", "1")
    assert not outfit(tmp_path)


@pytest.mark.parametrize("product,garment", [
    ("เสื้อยืด Arcade", True), ("YUEDPAO กางเกงขากระบอก", True), ("ชุดนอนผ้าไหม", True), ("ไมค์หนีบปกเสื้อ", False),
    ("ราวแขวนเสื้อผ้า", False), ("เตารีดเสื้อ", False), ("ชุดไขควง 32 ชิ้น", False), ("ตู้เสื้อผ้า", False)])
def test_which_product_is_clothing(product, garment):
    assert bool(cj.CLOTHES_PRODUCT_RE.search(product)) is garment


def words(monkeypatch, *rows):
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: list(enumerate(rows)))


LINK = "https://s.shopee.co.th/7AbCdEfG"
JOB = {"mode": "gameplay", "product": "Resident Evil Requiem Switch 2", "link": LINK, "created": "2026-12-23T10:00:00+07:00"}


def said(caption="", hook="", comment=""):
    return SimpleNamespace(caption=caption, post_hook=hook, comment=comment)


def test_a_pre_order_and_a_key_card_are_said(monkeypatch):
    words(monkeypatch, f"[PRE-ORDER] Resident Evil Requiem (GAME KEY CARD) ในราคา ฿1,990 {LINK} ทำคลิป")
    got = cj.listing_problems(JOB, said("ภาคใหม่มาแล้ว"))
    assert len(got) == 2 and "PRE-ORDER" in got[0] and "GAME KEY CARD" in got[1]
    assert len(cj.listing_problems(JOB, said("เปิดพรีออเดอร์แล้ว"))) == 1
    assert not cj.listing_problems(JOB, said("Pre-Order ได้แล้ว", comment="เวอร์ชันนี้เป็น Key Card"))
    assert not cj.listing_problems(JOB, said("พรีฯได้เลยที่ลิงก์", hook="เป็นคีย์การ์ดนะ"))                 # forza-h6-ps5's own words
    assert not cj.listing_problems({**JOB, "mode": "presenter"}, said("x"))
    monkeypatch.setenv("LISTING_OK", "1")
    assert not cj.listing_problems(JOB, said("x"))


def test_another_order_or_a_past_date_asks_nothing(monkeypatch):
    words(monkeypatch, "[PRE-ORDER] เกมอื่น https://s.shopee.co.th/zzzzzzz", f"Resident Evil Requiem {LINK} มีคนถามเรื่อง pre-order ไหม")
    assert not cj.listing_problems(JOB, said("x"))
    words(monkeypatch, f"PRE-ORDER 12 Feb 2024 Resident Evil {LINK}")
    assert not cj.listing_problems(JOB, said("x"))
    words(monkeypatch, f"PRE-ORDER 12 Feb 2099 Resident Evil {LINK}")
    assert cj.listing_problems(JOB, said("x"))
    words(monkeypatch, f"[The user sent an image~ a cover that says PRE-ORDER]\n\nResident Evil Requiem {LINK}")
    assert not cj.listing_problems(JOB, said("x"))                                          # Hermes' reading of the picture is not the title
    monkeypatch.setattr(cj, "board_replies", lambda since, **kw: None)                      # state.db unreadable
    assert not cj.listing_problems(JOB, said("x"))
    assert cj.listing_problems({**JOB, "product": "The Duskbloods PRE-ORDER"}, said("x"))   # the name on the job says it too


# ---- verify-clip.py: a copy IU made of the final is not an earlier clip
@pytest.fixture
def dl(tmp_path):
    """-> run(*args): verify-clip.py on a real clip.mp4 with its two download dirs inside tmp_path."""
    code = open(os.path.join(cj.HERE, "verify-clip.py"), encoding="utf-8").read()
    a, b = tmp_path / "a", tmp_path / "b"; a.mkdir(); b.mkdir()
    final = tmp_path / "final.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=720x1280:d=4:r=24", "-f", "lavfi", "-i",
                    "sine=d=4:r=48000", "-ac", "2", "-movflags", "+faststart", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(final)], check=True)
    tool = tmp_path / "vc.py"
    lines = code.split("\n")
    at = next(i for i, x in enumerate(lines) if x.startswith("def sha256"))
    tool.write_text("\n".join([*lines[:at], f"DIRS = [{str(a)!r}, {str(b)!r}]", f"CANONICAL = {str(b)!r}", *lines[at:]]), encoding="utf-8")

    def run(*args):
        p = subprocess.run([sys.executable, str(tool), str(final), *map(str, args)], capture_output=True, text=True)
        return json.loads((p.stdout.strip() or p.stderr.strip()).splitlines()[-1])
    return run, a, final, tmp_path / "log.jsonl"


def test_a_copy_of_the_final_is_not_an_earlier_clip(dl):
    run, a, final, log = dl
    twin = a / "pomelo_final.mp4"; twin.write_bytes(final.read_bytes())
    assert run("--log", log).get("copies") == [str(twin)]                                   # made after the final, never delivered
    assert run()["reason"].startswith("byte-identical")                                     # by hand, no log: as before
    log.write_text(json.dumps({"sha256": cj.sha256(str(final))}) + "\n", encoding="utf-8")
    assert run("--log", log)["ok"] is False                                                 # this very clip was delivered before
    assert run("--log", log, "--again").get("ok") is not False                              # the same delivery run once more
    log.write_text("", encoding="utf-8"); old = time.time() - 3600; os.utime(twin, (old, old))
    assert run("--log", log)["ok"] is False                                                 # there before the final: an earlier download


closing = test_clipjob.closing


def test_a_rerun_after_a_failed_send_is_not_refused_over_its_own_row(closing, monkeypatch):
    """The first run logs the row, then the send fails: the second one tells verify-clip.py that the row is its own."""
    assert cj.main(["reopen", "g-1", "--reason", "ฟิก: ซับทับ"]) == 0
    closing["final"].write_bytes(b"FINAL 2")
    checks, fail = [], [True]

    def run(cmd):
        if "verify-clip.py" in cmd[1]:
            checks.append(cmd[3:])
        if "send_clip.py" in cmd[1] and fail.pop():
            return 1, "", "timeout"
        return 0, json.dumps({"ok": True}), ""
    monkeypatch.setattr(cj, "run", run)
    assert cj.main(closing["args"]) == 1
    fail[:] = [False]
    assert cj.main(closing["args"]) == 0
    assert checks == [["--log", cj.CLIP_LOG], ["--log", cj.CLIP_LOG, "--again"]]
