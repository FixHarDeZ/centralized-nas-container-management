"""opusread.py: the answer is parsed strictly, and every failure is an {"error"}, never a stop."""
import json
import os
import types

import opusread as o
import pytest


os.environ["OPUSREAD_OFF"] = "1"      # no test may call Claude on Fix's subscription: `claude` is on PATH on both machines


def reply(text, **k):
    return "\n".join([json.dumps({"type": "system"}), json.dumps({"type": "result", "result": text, **k})])


@pytest.fixture
def on(monkeypatch, tmp_path):
    monkeypatch.delenv("OPUSREAD_OFF", raising=False)
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "x")
    monkeypatch.setattr(o, "cli", lambda: "claude")
    f = tmp_path / "s.jpg"
    f.write_bytes(b"pic")
    return str(f)


def test_the_picture_and_the_question_go_in_with_no_tools(on):
    seen = {}

    def run(cmd, **k):
        seen.update(cmd=cmd, **k)
        return types.SimpleNamespace(stdout=reply('```json\n{"verdict": "same", "differences": []}\n```'))
    assert o.ask(on, "q", run=run) == {"verdict": "same", "differences": []}
    assert seen["cmd"][seen["cmd"].index("--tools") + 1] == "" and seen["timeout"] == o.TIMEOUT_S
    parts = json.loads(seen["input"])["message"]["content"]
    assert [p["type"] for p in parts] == ["image", "text"] and parts[1]["text"] == "q"


def test_a_login_or_quota_message_is_an_error(on, capsys, monkeypatch):
    monkeypatch.setattr(o, "ask", lambda *a: o.answer_of(reply("Usage limit reached", is_error=True)))
    monkeypatch.setattr(o, "product", lambda s, n: o.ask(s))
    assert o.main(["product", on]) == 0
    assert "Usage limit" in json.loads(capsys.readouterr().out)["error"]


def test_off_means_no_call(on, monkeypatch, capsys):
    monkeypatch.setenv("OPUSREAD_OFF", "1")
    assert o.main(["product", on]) == 0
    assert "off" in json.loads(capsys.readouterr().out)["error"]


def test_product_keeps_three_lines_and_refuses_an_odd_answer():
    got = o.product("s", 2, ask=lambda s, q: {"verdict": "wrong", "differences": ["a  b", "c", "", "d", "e"]})
    assert got == {"verdict": "wrong", "differences": ["a b", "c", "d"]}
    assert o.product("s", ask=lambda s, q: {"verdict": "same", "differences": ["x"]})["differences"] == []
    for bad in ({"verdict": "wrong", "differences": []}, {"verdict": "maybe"}):
        with pytest.raises(RuntimeError):
            o.product("s", ask=lambda s, q, bad=bad: bad)


def test_the_question_says_how_many_panels_are_the_listing():
    asked = []
    for n in (1, 2):
        o.product("s", n, ask=lambda s, q: asked.append(q) or {"verdict": "same"})
    assert "The leftmost panel is" in asked[0] and "The 2 leftmost panels are" in asked[1] and "{" in asked[0]


def test_subs_joins_the_sheets_and_names_one_that_failed():
    def ask(s, q):
        if s == "b.jpg":
            raise RuntimeError("no answer")
        return {"tiles": [{"n": "#3", "text": "マジかよ", "kind": "sub"}, {"n": 4, "kind": "cat"}, "x", {"kind": "sub"}]}
    got = o.subs(["a.jpg", "b.jpg"], ask=ask)
    assert got["tiles"] == [{"n": 3, "text": "マジかよ", "kind": "sub"}]
    assert got["failed"] == ["b.jpg: RuntimeError: no answer"]


def test_hands_over_two_come_back_with_their_second():
    """The second sheet goes on at tile 11 = 5 s; a row that is no count is skipped; nothing read at all is an error, never a clean shot."""
    sheets = {"a": {"tiles": [{"n": 1, "count": 2}, {"n": 4, "count": 3, "extra": " ขอบ  ขวา "}, {"n": "x", "count": 9}]},
              "b": {"tiles": [{"n": "2", "count": "4"}]}}
    assert o.hands(["a", "b"], ask=lambda s, q: sheets[s]) == {"tiles": 3, "over": [{"s": 1.5, "hands": 3, "where": "ขอบ ขวา"},
                                                                                {"s": 5.5, "hands": 4, "where": ""}], "faces": []}
    with pytest.raises(RuntimeError):
        o.hands(["a"], ask=lambda s, q: {"tiles": []})
