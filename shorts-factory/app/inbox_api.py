"""The one way a Storyboard Studio export over Telegram's 20 MB reaches the bot.

The bot has no port (docs/adr/0002) and the dashboard may write only /config
(docs/adr/0009), so the dashboard's pack page posts here instead: a private
service published only through authenticated nginx, writing nothing but
`/output/studio-inbox/<token>.mp4`. The poll loop claims the file
(`studio.claim_inbox`). No decoding here: the bot probes the file when it
claims it. This route checks the token's shape, the MP4/MOV `ftyp` box and
the size, and renames into place so the bot never sees half a file.

Split out of the Shop API when /shop was removed on 2026-11-30 (docs/adr/0016).
Browser posts use a same-origin double-submit CSRF token.
"""
from __future__ import annotations

import hmac
import os
import re
import secrets
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import JSONResponse

TOKEN = re.compile(r"^[a-f0-9]{12}$")
LIMIT = 100 * 1024 * 1024
COOKIE = "inbox_csrf"


def create_app(inbox: Path | None = None) -> FastAPI:
    inbox = Path(inbox) if inbox is not None else Path(os.environ.get("STUDIO_INBOX", "/output/studio-inbox"))
    app = FastAPI(title="shorts-factory inbox", docs_url=None, redoc_url=None, openapi_url=None)

    def origin_for(request: Request) -> str | None:
        scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
        if scheme not in ("http", "https"):
            return None
        return f"{scheme}://{request.headers.get('host', '')}"

    @app.middleware("http")
    async def protect(request: Request, call_next):
        if request.url.path.startswith("/inbox/") and request.method not in ("GET", "HEAD", "OPTIONS"):
            expected = origin_for(request)
            origin = request.headers.get("origin", "")
            cookie, token = request.cookies.get(COOKIE, ""), request.headers.get("x-csrf-token", "")
            if (not expected or origin != expected or not cookie or not token
                    or not hmac.compare_digest(cookie.encode(), token.encode())):
                return JSONResponse({"detail": "same-origin CSRF token required"}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    def refuse(detail: str) -> JSONResponse:
        return JSONResponse({"detail": detail}, status_code=422)

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.get("/inbox/session")
    def session(request: Request):
        existing = request.cookies.get(COOKIE, "")
        ok = 32 <= len(existing) <= 128 and all(c.isalnum() or c in "-_" for c in existing)
        token = existing if ok else secrets.token_urlsafe(32)
        response = JSONResponse({"csrf_token": token})
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", path="/inbox",
                            secure=(origin_for(request) or "").startswith("https://"))
        return response

    @app.post("/inbox/{token}", status_code=201)
    def upload(token: str, file: UploadFile = File(...)):
        if not TOKEN.fullmatch(token):
            return refuse("token ไม่ถูกต้อง")
        head = file.file.read(12)
        if len(head) < 12 or head[4:8] != b"ftyp":
            return refuse("ต้องเป็นไฟล์ MP4/MOV ที่ export จาก Flow")
        inbox.mkdir(parents=True, exist_ok=True)
        part = inbox / f"{token}.mp4.part"
        written = len(head)
        with part.open("wb") as out:
            out.write(head)
            while chunk := file.file.read(1 << 20):
                written += len(chunk)
                if written > LIMIT:
                    break
                out.write(chunk)
        if written > LIMIT:
            part.unlink(missing_ok=True)
            return refuse("ไฟล์ใหญ่เกิน 100 MiB")
        part.replace(inbox / f"{token}.mp4")
        return {"ok": True, "bytes": written}

    return app
