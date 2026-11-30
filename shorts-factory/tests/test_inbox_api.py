"""The inbox service: Storyboard Studio exports over 20 MB (docs/adr/0016)."""
import io

import pytest
from fastapi.testclient import TestClient

import app.inbox_api as inbox_api

MP4_HEAD = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 100


@pytest.fixture
def client(tmp_path):
    return TestClient(inbox_api.create_app(tmp_path / "inbox"))


def browser(client):
    session = client.get("/inbox/session").json()
    return {"Origin": "http://testserver", "X-CSRF-Token": session["csrf_token"]}


def test_accepts_an_mp4_for_a_token(client, tmp_path):
    token = "a1b2c3d4e5f6"
    reply = client.post(f"/inbox/{token}", headers=browser(client),
                        files={"file": ("x.mp4", io.BytesIO(MP4_HEAD), "video/mp4")})
    assert reply.status_code == 201 and reply.json()["bytes"] == len(MP4_HEAD)
    inbox = tmp_path / "inbox"
    assert (inbox / f"{token}.mp4").read_bytes() == MP4_HEAD
    assert not list(inbox.glob("*.part"))


def test_refuses_bad_token_bad_media_and_no_csrf(client, tmp_path):
    headers = browser(client)
    files = {"file": ("x.mp4", io.BytesIO(MP4_HEAD), "video/mp4")}
    assert client.post("/inbox/../../etc", headers=headers, files=files).status_code in (404, 405, 422)
    assert client.post("/inbox/ZZZZZZZZZZZZ", headers=headers, files=files).status_code == 422
    assert client.post("/inbox/a1b2c3d4e5f6", headers=headers,
                       files={"file": ("x.mp4", io.BytesIO(b"not a video at all"), "video/mp4")}).status_code == 422
    assert client.post("/inbox/a1b2c3d4e5f6",
                       files={"file": ("x.mp4", io.BytesIO(MP4_HEAD), "video/mp4")}).status_code == 403
    assert client.post("/inbox/a1b2c3d4e5f6", headers={**headers, "Origin": "http://evil"},
                       files={"file": ("x.mp4", io.BytesIO(MP4_HEAD), "video/mp4")}).status_code == 403
    assert not (tmp_path / "inbox" / "a1b2c3d4e5f6.mp4").exists()


def test_refuses_a_file_over_the_cap(client, tmp_path, monkeypatch):
    monkeypatch.setattr(inbox_api, "LIMIT", 64)
    reply = client.post("/inbox/a1b2c3d4e5f6", headers=browser(client),
                        files={"file": ("x.mp4", io.BytesIO(MP4_HEAD), "video/mp4")})
    assert reply.status_code == 422
    inbox = tmp_path / "inbox"
    assert not (inbox / "a1b2c3d4e5f6.mp4").exists()
    assert not list(inbox.glob("*.part"))
