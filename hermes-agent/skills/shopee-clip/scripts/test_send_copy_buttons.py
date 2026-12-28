import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("send_copy_buttons", os.path.join(HERE, "send_copy_buttons.py"))
scb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scb)

LINK = "https://s.shopee.co.th/abc"


def test_hook_adds_a_third_button_and_a_text_block():
    body, want = scb.build("#a #b", LINK, "1", "Game", "ใครเล่นจบแล้วต้องลองโหมดใหม่")
    kb = body["reply_markup"]["inline_keyboard"]
    assert [r[0]["text"] for r in kb] == ["🪝 Copy hook", "#️⃣ Copy hashtags", "🛒 Copy ลิงก์ตะกร้า"]
    assert want == ["ใครเล่นจบแล้วต้องลองโหมดใหม่", "#a #b", LINK]
    assert "🪝 Hook:\nใครเล่นจบแล้วต้องลองโหมดใหม่" in body["text"]


def test_comment_adds_a_fourth_button():
    body, want = scb.build("#a", LINK, "1", "Pole", "เบาจนลืมว่าถือ", "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ")
    kb = body["reply_markup"]["inline_keyboard"]
    # Fix 2026-12-20: hook > hashtags > link > comment
    assert [r[0]["text"] for r in kb] == ["🪝 Copy hook", "#️⃣ Copy hashtags", "🛒 Copy ลิงก์ตะกร้า", "💬 Copy คอมเมนต์"]
    t = body["text"]
    assert t.index("🪝 Hook:") < t.index("Hashtags:") < t.index("🛒 ปักตะกร้า:") < t.index("💬 คอมเมนต์")
    assert want[-1] == "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ" and "💬" in body["text"]
    with pytest.raises(ValueError):
        scb.build("#a", LINK, "1", "", "h", "ก" * 257)


def test_the_comment_sits_under_the_search_words():
    """Fix 2026-12-28: one message, 🔎 then 💬."""
    c = "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ"
    body, want = scb.build_keyword("ไม้เดินเขา", "1", "Pole", f" {c} ")
    assert [r[0]["text"] for r in body["reply_markup"]["inline_keyboard"]] == ["🔎 Copy คำค้น", "💬 Copy คอมเมนต์"]
    assert want == ["ไม้เดินเขา", c] and body["text"].index("🔎") < body["text"].index("💬 คอมเมนต์ชวนคุย:\n" + c)
    with pytest.raises(ValueError):
        scb.build_keyword("x", "1", "", "ก" * 257)


def test_main_passes_the_comment_with_the_search_words(monkeypatch):
    got = []
    monkeypatch.setattr(scb, "send", lambda body, want: got.append((body["chat_id"], want)) or 0)
    monkeypatch.setattr(scb.sys, "argv", ["x", "--keyword", "ไม้เดินเขา", "555", "Pole", "ลองกันยัง"])
    assert scb.main() == 0
    monkeypatch.setattr(scb.sys, "argv", ["x", "--keyword", "ไม้เดินเขา"])
    assert scb.main() == 0
    assert got == [("555", ["ไม้เดินเขา", "ลองกันยัง"]), ("8663614341", ["ไม้เดินเขา"])]


def test_no_hook_keeps_the_two_buttons():
    """`clipjob.py mirror` resends deliveries made before the hook button."""
    body, want = scb.build("#a", LINK, "1")
    assert want == ["#a", LINK] and "Hook" not in body["text"]


def test_limits():
    with pytest.raises(ValueError):
        scb.build("#a", "http://x", "1")
    with pytest.raises(ValueError):
        scb.build("#a", LINK, "1", "", "ก" * 257)


def test_main_completes_the_tags(monkeypatch):
    """The close-out without a clip calls this script directly, so `deliver` never saw the tags."""
    sent = {}
    monkeypatch.setattr(scb.sc, "read_token", lambda: "t")

    def fake(req, timeout):
        sent.update(scb.json.loads(req.data))
        raise OSError("offline")
    monkeypatch.setattr(scb.urllib.request, "urlopen", fake)
    monkeypatch.setattr(scb.sys, "argv", ["x", "#REMAX #PowerBank", LINK])
    assert scb.main() == 1
    assert "#ShopeeVideo #HappyNewYear #ของดีบอกต่อ #ของมันต้องมี" in sent["text"]


def test_the_search_words_are_their_own_message_with_one_button():
    body, want = scb.build_keyword(" WD 2 TB  EXT HDD ", "1", "WD")
    assert want == ["WD 2 TB EXT HDD"] and body["text"].endswith("WD 2 TB EXT HDD") and body["text"].startswith("📋 WD")
    assert body["reply_markup"]["inline_keyboard"] == [[{"text": "🔎 Copy คำค้น", "copy_text": {"text": "WD 2 TB EXT HDD"}}]]
    with pytest.raises(ValueError):
        scb.build_keyword("  ", "1")
