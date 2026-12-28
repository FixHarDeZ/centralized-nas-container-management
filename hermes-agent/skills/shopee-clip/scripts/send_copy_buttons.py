#!/usr/bin/env python3
"""Send the hashtags + basket link (+ the post hook) as ONE Telegram message with tap-to-copy buttons.

Fix (2026-11-05): "ตอนส่งคลิปอยากได้ปุ่ม copy link แบบเดียวกับ hashtag". Telegram shows no
copy control on a URL inside a code block (tested A/B/C: plain <pre>, <pre> with a language
header, and the Hermes markdown fence, none of them worked for the link). The Bot API
InlineKeyboardButton.copy_text works (Fix confirmed variant D).

Fix (2026-11-26): "อยากได้ปุ่ม copy คำ hook ของคลิปเพิ่มอีกปุ่ม เป็นคำ hook ใหม่ที่ไม่ใช้คำซ้ำเดิมๆ" -> a third
button 🪝 when a hook is given (`clipjob.py deliver --post-hook`, novelty-checked there). A resend of an older
delivery (`clipjob.py mirror`) has no hook and keeps the two buttons.

Fix (2026-11-30): "เพิ่มปุ่ม copy อีกปุ่มสำหรับเอาไว้ไป comment ในคลิปผมเอง เป็นคำชวนคุยกับคนที่มาสนใจโพส" -> a fourth
button 💬 when a comment is given (`clipjob.py deliver --comment`, checked there): Fix pastes it as the first
comment under his own post.

Fix (2026-12-20): "อยากเรียงปุ่มตอนส่งคลิปใหม่เป็น Hook > hashtags > link > comment" -> buttons and text blocks in that
order (no hook / no comment = that row is skipped). It replaces his 12-12 order (hashtags first).

Fix (2026-12-20): five fixed tags on every clip and a set close to 150 characters -> hashtags.py completes whatever is
passed here too, so the close-out without a clip (no `deliver`) gets the same set.

Fix (2026-12-25): "ตอนส่งคลิปมียิงข้อความ keyword สำหรับเอาไป search หาของเพิ่มเข้าตะกร้าให้ด้วย" -> its own message with one copy button
(searchword.py makes the words).

Fix (2026-12-28): "ให้ย้ายปุ่ม Copy comment ไปอยู่ต่อจาก Copy คำค้นในข้อความเดียวกัน" -> the comment goes with --keyword, its button under the
search words; the first message keeps hook > hashtags > link. With no search words there is no second message, so the
caller passes the comment to the first one (`clipjob.copy_steps`).

Usage:
  send_copy_buttons.py --keyword "<search words>" [chat_id] [product label] [comment]
  send_copy_buttons.py "<hashtags>" "<basket link>" [chat_id] [product label] [post hook] [comment]
Exit 0 only when Telegram answers ok:true with a message_id and every button is echoed back.
copy_text is limited to 256 chars; hashtags are capped at 150 by house rule anyway.
"""
import importlib.util, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hashtags  # noqa: E402
spec = importlib.util.spec_from_file_location("send_clip", os.path.join(HERE, "send_clip.py"))
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def build(tags, link, chat, label="", hook="", comment=""):
    """-> (sendMessage body, the copy texts in button order)."""
    tags, link, hook, comment = tags.strip(), link.strip(), (hook or "").strip(), (comment or "").strip()
    if not link.startswith("https://"):
        raise ValueError("link must be https://")
    if max(len(tags), len(link), len(hook), len(comment)) > 256:
        raise ValueError("copy_text max 256 chars")
    # Fix 2026-12-20: hook > hashtags > link > comment, the order he pastes them in; the text blocks follow the same
    # order so the message reads top to bottom like the buttons.
    text = ((f"📋 {label}\n\n" if label else "📋 ") + (f"🪝 Hook:\n{hook}\n\n" if hook else "")
            + f"Hashtags:\n{tags}\n\n" + f"🛒 ปักตะกร้า:\n{link}"
            + (f"\n\n💬 คอมเมนต์ชวนคุย:\n{comment}" if comment else ""))
    rows = (([("🪝 Copy hook", hook)] if hook else []) + [("#️⃣ Copy hashtags", tags)]
            + [("🛒 Copy ลิงก์ตะกร้า", link)] + ([("💬 Copy คอมเมนต์", comment)] if comment else []))
    body = {"chat_id": chat, "text": text, "disable_web_page_preview": True,
            "reply_markup": {"inline_keyboard": [[{"text": t, "copy_text": {"text": c}}] for t, c in rows]}}
    return body, [c for _, c in rows]


def build_keyword(words, chat, label="", comment=""):
    words, comment = " ".join((words or "").split()), (comment or "").strip()
    if not words or len(words) > 256:
        raise ValueError("keyword: 1-256 characters")
    if len(comment) > 256:
        raise ValueError("copy_text max 256 chars")
    rows = [("🔎 Copy คำค้น", words)] + ([("💬 Copy คอมเมนต์", comment)] if comment else [])
    return ({"chat_id": chat, "text": (f"📋 {label}\n\n" if label else "") + f"🔎 คำค้นหาของเพิ่มเข้าตะกร้า:\n{words}"
             + (f"\n\n💬 คอมเมนต์ชวนคุย:\n{comment}" if comment else ""),
             "reply_markup": {"inline_keyboard": [[{"text": t, "copy_text": {"text": c}}] for t, c in rows]}}, [c for _, c in rows])


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == "--keyword":
        try:
            return send(*build_keyword(sys.argv[2], *(sys.argv[3:6] or ["8663614341"])))
        except ValueError as e:
            sys.exit(str(e))
    chat = sys.argv[3] if len(sys.argv) > 3 else "8663614341"
    label = sys.argv[4] if len(sys.argv) > 4 else ""
    hook = sys.argv[5] if len(sys.argv) > 5 else ""
    comment = sys.argv[6] if len(sys.argv) > 6 else ""
    try:
        body, want = build(hashtags.complete(sys.argv[1]), sys.argv[2], chat, label, hook, comment)
    except ValueError as e:
        sys.exit(str(e))
    return send(body, want)


def send(body, want):
    req = urllib.request.Request(f"https://api.telegram.org/bot{sc.read_token()}/sendMessage",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e), "body": getattr(e, "read", lambda: b"")()[:300].decode("utf-8", "replace")}))
        return 1
    kb = r.get("result", {}).get("reply_markup", {}).get("inline_keyboard", [])
    copies = [b[0].get("copy_text", {}).get("text") for b in kb]
    ok = bool(r.get("ok") and r["result"].get("message_id") and copies == want)
    print(json.dumps({"ok": ok, "message_id": r.get("result", {}).get("message_id"), "buttons": copies}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
