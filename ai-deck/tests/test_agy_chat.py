"""Chat view for Antigravity: one `agy -p --output-format stream-json` child per turn."""
import calendar
import json
import os
from pathlib import Path
import sqlite3
import sys

import pytest

import agent_options
import agy_backend
import chat

ROOT = Path(__file__).resolve().parent.parent
STREAM = ROOT / "tests" / "fixtures" / "agy_stream.ndjson"
CID = "41c82a7e-c003-4256-bb8f-4442211bb15b"


@pytest.fixture
def fake_agy(tmp_path, monkeypatch):
    binary = tmp_path / "agy"
    # Replays a turn captured from agy 1.5.25 on the NAS (2026-12-08).
    binary.write_text(f"#!{sys.executable}\n" + f'''
import json, os, sys, time
from pathlib import Path
args = sys.argv[1:]
Path("received.json").write_text(json.dumps({{"args": args, "stdin_tty": sys.stdin.isatty(),
    "stdin": sys.stdin.read(), "oauth": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")}}))
if args[:1] == ["models"]:
    print("Fetching available models...")
    print("gemini-4-neon-high\\tGemini 4 Neon (High)")
    print("claude-opus-5-5-low\\tClaude Opus 5.5 (Low)")
    print("bad id\\tnope")
    sys.exit(0)
prompt = args[0].split("=", 1)[1]
if prompt == "signed out":
    print("Please sign in to use Antigravity.", file=sys.stderr)
    sys.exit(1)
if prompt == "fail":
    print(json.dumps({{"event": "result", "result": {{"conversation_id": "{CID}",
        "status": "ERROR", "error": "model unavailable"}}}}), flush=True)
    sys.exit(1)
for n, line in enumerate(open({str(STREAM)!r})):
    print(line.rstrip(), flush=True)
    if (prompt, n) in (("wait", 6), ("wait tool", 3)):
        time.sleep(60)
''')
    binary.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("AGY_COMMAND", "agy")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "secret")
    monkeypatch.setenv("AGY_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(agy_backend, "_models_cache", (float("-inf"), []))
    return tmp_path


def events_until(channel, kind):
    events = []
    while True:
        event = channel.get(timeout=5)
        events.append(event)
        if event["t"] == kind:
            return events


def summaries(data, rows):
    data.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(data / "conversation_summaries.db")
    db.execute("""CREATE TABLE conversation_summaries (conversation_id text, title text, preview text,
                  last_modified_time text, workspace_uris text, parent_conversation_id text,
                  nesting_depth integer)""")
    db.executemany("INSERT INTO conversation_summaries VALUES (?,?,?,?,?,?,?)", rows)
    db.commit()
    db.close()


def test_turn_streams_tools_and_resumes(fake_agy):
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    prompt = "-x สวัสดี $(touch NEVER)"
    assert agent.send(prompt, model="gemini-4-neon-high", effort="")[0] == 200
    events = events_until(channel, "turn")
    kinds = [e["t"] for e in events if e["t"] in ("say_start", "say_end", "tool", "tool_done")]
    assert kinds == ["tool", "tool_done", "say_start", "say_end"]
    tool = next(e for e in events if e["t"] == "tool")
    assert (tool["name"], tool["detail"]) == ("run_command", "echo hi")
    assert next(e for e in events if e["t"] == "tool_done")["ok"] is True
    assert "".join(e["text"] for e in events if e["t"] == "say") == \
        "The command ran and printed `hi`. It exited cleanly with code 0.\n"
    turn = events[-1]
    assert turn["status"] == "done" and turn["cost"] is None
    # Last response step: input + cache read; outputs add up over steps.
    assert (turn["context"], turn["out"]) == (2238 + 10055, 147 + 45)
    assert agent.session_id == CID
    received = json.loads((fake_agy / "received.json").read_text())
    args = received["args"]
    assert args[0] == "--print=" + prompt
    assert "--dangerously-skip-permissions" in args and "--disable-slash-commands" in args
    assert args[args.index("--output-format") + 1] == "stream-json"
    assert args[args.index("--model") + 1] == "gemini-4-neon-high"
    assert "--conversation" not in args
    assert received["stdin"] == "" and not received["stdin_tty"] and received["oauth"] == ""
    assert not (fake_agy / "NEVER").exists()
    events_until(channel, "busy")
    agent.send("again")
    events_until(channel, "turn")
    args = json.loads((fake_agy / "received.json").read_text())["args"]
    assert args[args.index("--conversation") + 1] == CID


def test_transcript_from_the_desks_own_log(fake_agy):
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    agent.send("hello")
    events_until(channel, "turn")
    summaries(fake_agy / "data", [(CID, "", "hello", "2026-12-08 05:30:25.2+00:00",
                                   json.dumps(["file://" + str(fake_agy)]), "", 0)])
    items = agy_backend.transcript(CID, str(fake_agy))
    assert [i["k"] for i in items] == ["you", "tool", "tool_done", "claude"]
    assert items[0]["text"] == "hello" and items[-1]["text"].startswith("The command ran")
    # Another workspace's conversation is not opened here.
    assert agy_backend.transcript(CID, "/elsewhere") == []
    assert agent.reset(resume=CID)[0] == 200 and agent.session_id == CID
    assert agent.reset(resume="00000000-0000-0000-0000-000000000000")[0] == 404


def test_sessions_list_only_this_workspace(fake_agy):
    here = json.dumps(["file:///work"])
    summaries(fake_agy / "data", [
        ("11111111-1111-1111-1111-111111111111", "", "terminal one", "2026-12-08 05:30:25+00:00", here, "", 0),
        ("22222222-2222-2222-2222-222222222222", "Titled", "x", "2026-12-08 06:00:00+00:00", here, "", 0),
        ("33333333-3333-3333-3333-333333333333", "sub", "x", "2026-12-08 07:00:00+00:00", here,
         "22222222-2222-2222-2222-222222222222", 1),
        ("44444444-4444-4444-4444-444444444444", "other", "x", "2026-12-08 08:00:00+00:00",
         json.dumps(["file:///workspaces/a"]), "", 0),
    ])
    items = agy_backend.sessions("/work")
    assert [(i["title"], i["provider"]) for i in items] == [("Titled", "agy"), ("terminal one", "agy")]
    assert items[0]["mtime"] == calendar.timegm((2026, 12, 8, 6, 0, 0))
    # Started in the terminal: the opening message is all chat can show.
    assert agy_backend.transcript("11111111-1111-1111-1111-111111111111", "/work") == \
        [{"k": "you", "text": "terminal one"}]


def test_models_menu_and_validation(fake_agy):
    menu = agent_options.catalog("agy")["models"]
    assert [m["id"] for m in menu] == ["", "gemini-4-neon-high", "claude-opus-5-5-low"]
    assert agent_options.validate("agy", "gemini-4-neon-high", "")
    assert not agent_options.validate("agy", "gemini-4-neon-high", "high")
    assert not agent_options.validate("agy", "gpt-9", "")


def test_failures_surface(fake_agy):
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    agent.send("fail")
    turn = events_until(channel, "turn")[-1]
    assert turn["status"] == "error" and "model unavailable" in turn["text"]
    events_until(channel, "busy")
    agent.send("signed out")
    turn = events_until(channel, "turn")[-1]
    assert turn["status"] == "error" and "sign in" in turn["text"]
    assert not agent.busy


def test_stop(fake_agy):
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    assert agent.send("wait")[0] == 200
    events_until(channel, "tool_done")
    assert agent.send("second")[0] == 409
    assert agent.interrupt()[0] == 200
    assert events_until(channel, "turn")[-1]["status"] == "stopped"
    assert not agent.busy


def test_chat_routes_agy_to_its_backend(fake_agy, monkeypatch):
    monkeypatch.setattr(chat, "AGENTS", {})
    assert isinstance(chat.agent_for("someone", "agy", cwd=str(fake_agy)), chat.AgyAgent)


def test_reload_mid_turn_finds_question_steps_and_partial(fake_agy):
    summaries(fake_agy / "data", [(CID, "", "earlier", "2026-12-08 05:30:25+00:00",
                                   json.dumps(["file://" + str(fake_agy)]), "", 0)])
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    agent.send("first")
    events_until(channel, "turn")
    events_until(channel, "busy")
    # Second turn, stopped mid-answer: what a reloading page reads.
    agent.send("wait")
    events = events_until(channel, "say")
    while [e["t"] for e in events].count("say") < 2:
        events.append(channel.get(timeout=5))
    snap = agent.snapshot()
    assert snap["partial"] == "The command ran and prin" and snap["tools"] == []
    items = agy_backend.transcript(CID, str(fake_agy))
    assert [i["k"] for i in items[4:]] == ["you", "tool", "tool_done"]
    assert items[4]["text"] == "wait"
    agent.interrupt()
    events_until(channel, "turn")
    assert agent.snapshot()["partial"] == ""
    # The words already shown are kept once the turn is stopped.
    assert agy_backend.transcript(CID, str(fake_agy))[-1] == {"k": "claude", "text": "The command ran and prin"}


def test_running_tool_is_in_the_snapshot_not_the_transcript(fake_agy):
    agent = chat.AgyAgent(cwd=str(fake_agy))
    channel = agent.subscribe()
    agent.send("wait tool")
    events_until(channel, "tool")
    assert agent.snapshot()["tools"] == [{"name": "run_command", "detail": "echo hi"}]
    log = (fake_agy / "data" / "desk-chat" / (CID + ".jsonl")).read_text().splitlines()
    assert [json.loads(line)["k"] for line in log] == ["you"]
    agent.interrupt()
    events_until(channel, "turn")
    assert agent.snapshot()["tools"] == []
