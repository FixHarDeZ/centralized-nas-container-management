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
    assert [r[0]["text"] for r in kb] == ["#️⃣ Copy hashtags", "🪝 Copy hook", "🛒 Copy ลิงก์ตะกร้า"]
    assert want == ["#a #b", "ใครเล่นจบแล้วต้องลองโหมดใหม่", LINK]
    assert "🪝 Hook:\nใครเล่นจบแล้วต้องลองโหมดใหม่" in body["text"]


def test_comment_adds_a_fourth_button():
    body, want = scb.build("#a", LINK, "1", "Pole", "เบาจนลืมว่าถือ", "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ")
    kb = body["reply_markup"]["inline_keyboard"]
    # Fix 2026-12-12: hashtags => hook => link => comment
    assert [r[0]["text"] for r in kb] == ["#️⃣ Copy hashtags", "🪝 Copy hook", "🛒 Copy ลิงก์ตะกร้า", "💬 Copy คอมเมนต์"]
    t = body["text"]
    assert t.index("Hashtags:") < t.index("🪝 Hook:") < t.index("🛒 ปักตะกร้า:") < t.index("💬 คอมเมนต์")
    assert want[-1] == "เบาจนลืมไว้บนภูเขาพอเลย ระวังนะเพื่อนๆ" and "💬" in body["text"]
    with pytest.raises(ValueError):
        scb.build("#a", LINK, "1", "", "h", "ก" * 257)


def test_no_hook_keeps_the_two_buttons():
    """`clipjob.py mirror` resends deliveries made before the hook button."""
    body, want = scb.build("#a", LINK, "1")
    assert want == ["#a", LINK] and "Hook" not in body["text"]


def test_limits():
    with pytest.raises(ValueError):
        scb.build("#a", "http://x", "1")
    with pytest.raises(ValueError):
        scb.build("#a", LINK, "1", "", "ก" * 257)
