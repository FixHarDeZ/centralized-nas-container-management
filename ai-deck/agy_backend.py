"""Antigravity `agy -p --output-format stream-json` adapter for the chat view.

One `agy` child per turn, resumed with `--conversation <id>` (the same shape
as mimo_backend). agy keeps each conversation as protobuf steps in its own
sqlite file, which is not a format to parse from here, so the chat view keeps
its own plain transcript of the turns it ran (`desk-chat/<id>.jsonl` next to
agy's store). Conversations started in the terminal list from agy's summary
table and show only their opening message when reopened in chat.
"""

import calendar
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import tempfile
import threading
import time

SESSION_ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
MODEL_ID = re.compile(r"^[a-z0-9][a-z0-9.-]{0,127}$")
MODELS_TTL = 600
EXIT_CODE = re.compile(r"exited with code (-?\d+)")
_models_lock = threading.Lock()
_models_cache = (float("-inf"), [])


def data_dir():
    if os.environ.get("AGY_DATA_DIR"):
        return Path(os.environ["AGY_DATA_DIR"])
    return Path.home() / ".gemini" / "antigravity-cli"


def _log_path(session_id):
    return data_dir() / "desk-chat" / (session_id + ".jsonl")


def models():
    """`agy models` prints `id<TAB>label` lines; the effort is part of the id."""
    global _models_cache
    with _models_lock:
        if time.monotonic() - _models_cache[0] < MODELS_TTL:
            return _models_cache[1]
        found = []
        try:
            result = subprocess.run([os.environ.get("AGY_COMMAND", "agy"), "models"],
                                    capture_output=True, text=True, timeout=20,
                                    stdin=subprocess.DEVNULL, cwd=str(Path.home()))
            lines = result.stdout.splitlines() if result.returncode == 0 else []
        except (OSError, subprocess.SubprocessError):
            lines = []
        for line in lines:
            model, _, label = line.strip().partition("\t")
            if MODEL_ID.fullmatch(model) and label.strip():
                found.append({"id": model, "label": label.strip(), "efforts": []})
        menu = [{"id": "", "label": "Default", "efforts": []}] + found
        # A failed probe (signed out, offline) is retried on the next ask.
        _models_cache = (time.monotonic() if found else float("-inf"), menu)
        return menu


def _query(sql, args=()):
    path = data_dir() / "conversation_summaries.db"
    if not path.exists():
        return []
    try:
        # Read-only: agy owns this database and may be writing now.
        with sqlite3.connect("file:" + str(path) + "?mode=ro", uri=True, timeout=2) as db:
            return db.execute(sql, args).fetchall()
    except sqlite3.Error:
        return []


# Top-level conversations whose workspace is this directory. workspace_uris is
# a JSON list of file:// URIs.
_OWN = """COALESCE(parent_conversation_id, '') = '' AND COALESCE(nesting_depth, 0) = 0
  AND EXISTS (SELECT 1 FROM json_each(workspace_uris) WHERE value = ?)"""


def _uri(cwd):
    return "file://" + str(cwd).rstrip("/")


def session_exists(session_id, cwd):
    if not SESSION_ID.fullmatch(session_id or ""):
        return False
    return bool(_query("SELECT 1 FROM conversation_summaries WHERE conversation_id = ? AND " + _OWN,
                       (session_id, _uri(cwd))))


def sessions(cwd, limit=50):
    rows = _query("SELECT conversation_id, title, preview, last_modified_time FROM conversation_summaries"
                  " WHERE " + _OWN + " ORDER BY last_modified_time DESC LIMIT ?", (_uri(cwd), limit))
    items = []
    for sid, title, preview, modified in rows:
        if not SESSION_ID.fullmatch(sid or ""):
            continue
        try:
            # '2026-12-08 05:30:25.246576255+00:00': seconds are enough.
            mtime = calendar.timegm(time.strptime(modified[:19], "%Y-%m-%d %H:%M:%S"))
        except (TypeError, ValueError):
            mtime = 0
        name = " ".join(((title or "").strip() or (preview or "")).split())[:160]
        items.append({"id": sid, "title": name, "mtime": mtime, "size": 0, "provider": "agy"})
    return items


def transcript(session_id, cwd):
    if not session_exists(session_id, cwd):
        return []
    items = []
    try:
        with open(_log_path(session_id), encoding="utf-8") as log:
            for line in log:
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                if isinstance(item, dict) and item.get("k") in ("you", "claude", "tool", "tool_done"):
                    items.append(item)
    except OSError:
        pass
    if items:
        return items
    # Started in the terminal: agy's own steps are protobuf, so only the
    # opening message is shown.
    rows = _query("SELECT preview FROM conversation_summaries WHERE conversation_id = ?", (session_id,))
    preview = (rows[0][0] or "").strip() if rows else ""
    return [{"k": "you", "text": preview}] if preview else []


def _record(session_id, items):
    if not session_id or not items:
        return
    path = _log_path(session_id)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as log:
            for item in items:
                log.write(json.dumps(item, ensure_ascii=False) + "\n")
    except OSError:
        pass  # the turn itself already happened; only reopening loses it


def _tool_detail(info):
    given = (info or {}).get("parameters") or {}
    if not isinstance(given, dict):
        return ""
    for key in ("CommandLine", "AbsolutePath", "TargetFile", "FilePath", "Path",
                "SearchPath", "Query", "Pattern", "Url"):
        if given.get(key):
            return str(given[key])[:90]
    return ""


def _tool_ok(state, info):
    if state != "DONE":
        return False
    match = EXIT_CODE.search(str((info or {}).get("output") or ""))
    return not match or match.group(1) == "0"


class AgyMixin:
    """Use Agent's SSE replay ring; one `agy -p` child per turn resumes its conversation."""

    def send(self, text, model=None, effort=None):
        with self.lock:
            if self.busy:
                return 409, "still working"
            self.model = self.model if model is None else model
            self.effort = self.effort if effort is None else effort
            # `--print=` keeps a message that starts with a dash the message.
            args = [os.environ.get("AGY_COMMAND", "agy"), "--print=" + text,
                    "--output-format", "stream-json", "--dangerously-skip-permissions",
                    "--disable-slash-commands"]
            if self.model:
                args += ["--model", self.model]
            if self.session_id:
                args += ["--conversation", self.session_id]
            env = dict(os.environ, CLAUDE_CODE_OAUTH_TOKEN="")
            errors = tempfile.TemporaryFile(mode="w+")
            try:
                self.proc = subprocess.Popen(args, cwd=self.cwd, stdin=subprocess.DEVNULL,
                                             stdout=subprocess.PIPE, stderr=errors, env=env,
                                             text=True, start_new_session=True)
            except OSError:
                errors.close()
                return 503, "Antigravity could not start. Sign in from Terminal (agy) first."
            self.busy = True
            self._interrupted = False
            # The transcript gets each item as it completes, so a page that
            # reloads mid-turn reads the question and the finished steps from
            # it; `partial` and `open_tools` carry only what is still running.
            self._unlogged = []
            self._note({"k": "you", "text": text})
            self.emit(t="busy", on=True)
            threading.Thread(target=self._read_agy, args=(self.proc, errors),
                             daemon=True).start()
            return 200, "ok"

    def interrupt(self):
        with self.lock:
            if not self.busy or not self.running():
                return 409, "nothing running"
            self._interrupted = True
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            threading.Thread(target=self._reap_agy, args=(self.proc,), daemon=True).start()
            return 200, "ok"

    @staticmethod
    def _reap_agy(proc):
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def reset(self, resume=""):
        with self.lock:
            if self.busy:
                return 409, "still working"
            # `--conversation` opens any conversation; the workspace check is ours.
            if resume and not session_exists(resume, self.cwd):
                return 404, "Antigravity conversation not found in this workspace"
            self.session_id = resume or None
            self.spent = 0.0
            self.partial = ""
            self.open_tools = []
            self.context, self.window = 0, 0
            self.emit(t="reset", session_id=resume, context=0, window=0)
            self.emit(t="busy", on=False)
            return 200, "ok"

    def context_of(self, session_id):
        return 0, 0

    def _note(self, item):
        # The first turn learns its conversation id from agy's first event.
        if not self.session_id:
            self._unlogged.append(item)
            return
        _record(self.session_id, self._unlogged + [item])
        self._unlogged = []

    def _read_agy(self, proc, errors):
        context, out, failure, status = 0, 0, "", ""
        saying = None                    # step index of the open bubble
        tools = {}                       # tool step index -> (name, detail)

        def close_say():
            nonlocal saying
            if saying is not None:
                text, self.partial = self.partial, ""
                if text.strip():
                    self._note({"k": "claude", "text": text})
                self.emit(t="say_end")
            saying = None

        try:
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                cid = event.get("conversation_id") or (event.get("result") or {}).get("conversation_id")
                if cid and SESSION_ID.fullmatch(cid) and not self.session_id:
                    self.session_id = cid
                    if self._unlogged:
                        _record(cid, self._unlogged)
                        self._unlogged = []
                kind = event.get("event")
                if kind == "step_update":
                    step = event.get("step_update") or {}
                    index, state = step.get("step_index"), step.get("state")
                    if step.get("step_type") == "agent_response":
                        delta = step.get("text_delta") or ""
                        if delta:
                            if saying != index:
                                close_say()
                                saying = index
                                self.partial = ""
                                self.emit(t="say_start")
                            self.partial += delta
                            self.emit(t="say", text=delta)
                        if state != "ACTIVE":
                            if saying == index:
                                close_say()
                            usage = step.get("usage") or {}
                            if usage:
                                # Each step re-sends the conversation: the last input is the context.
                                context = (usage.get("input_tokens") or 0) + (usage.get("cache_read_tokens") or 0)
                                out += usage.get("output_tokens") or 0
                    elif step.get("step_type") == "tool":
                        close_say()
                        info = step.get("tool_info") or {}
                        if index not in tools:
                            pill = {"name": str(step.get("tool_name") or info.get("name") or "tool"),
                                    "detail": _tool_detail(info)}
                            tools[index] = pill
                            self.open_tools.append(pill)
                            self.emit(t="tool", **pill)
                        if state != "ACTIVE" and tools[index] in self.open_tools:
                            ok = _tool_ok(state, info)
                            self.open_tools.remove(tools[index])
                            self._note({"k": "tool", **tools[index]})
                            self._note({"k": "tool_done", "ok": ok})
                            self.emit(t="tool_done", ok=ok)
                elif kind == "result":
                    close_say()
                    result = event.get("result") or {}
                    status = str(result.get("status") or "")
                    if status != "SUCCESS":
                        failure = str(result.get("error") or result.get("response") or status
                                      or "Antigravity turn failed")
            close_say()
            code = proc.wait()
            if not status and not self._interrupted:
                errors.seek(0)
                failure = errors.read()[-1500:].strip() or (
                    "Antigravity exited before completing the turn (exit %s)" % code)
        except (OSError, ValueError) as exc:
            failure = str(exc)
        finally:
            errors.close()
            proc.stdout.close()
            stopped = self._interrupted or status in ("CANCELED", "CANCELLED", "INTERRUPTED")
            if self.partial.strip():
                self._note({"k": "claude", "text": self.partial})
            with self.lock:
                self.busy = False
                self.partial = ""
                self.open_tools = []
                if context:
                    self.context = context
                self.emit(t="turn", status="stopped" if stopped else "error" if failure else "done",
                          reason=failure, text="" if stopped else failure, cost=None, total=None,
                          context=self.context, window=self.window, out=out, ms=0)
                self.emit(t="busy", on=False)
