"""Single-user, same-origin UI and API. Bind only to IPv4 loopback."""

import secrets
import time
import threading
from collections import deque
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from app.session import KEY, issue
from app.core import ROOT, Index, ask

SITE = ROOT / "docs"
ORIGIN = "http://127.0.0.1:8765"
ASSETS = {
    "site.css",
    "site.js",
    "corpus.json",
    "results.json",
    "index.html",
    "lab.js",
    "lab.css",
    "lab.json",
    "probe.json",
    "strict.json",
    "verified.json",
    "gated.json",
    "qa.html",
}
POLICY = (
    "default-src 'self'; object-src 'none'; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'none'; connect-src 'self'"
)


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=2, max_length=360)


def error(code, message):
    return JSONResponse({"error": message}, status_code=code)


def create_app(factory=Index, infer=ask, key_path=KEY):
    @asynccontextmanager
    async def lifespan(app):
        app.state.index = factory()
        app.state.control = issue(key_path)
        try:
            yield
        finally:
            app.state.index = None
            if key_path.exists() and key_path.read_text() == app.state.control:
                key_path.unlink()

    api = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    browser_key = None
    absolute_expiry = idle_expiry = 0.0
    ticket = None
    expires = 0.0
    gate = threading.Lock()
    times = deque()

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(422, "Cần một câu hỏi từ 2 đến 360 ký tự.")

    @api.middleware("http")
    async def boundary(request: Request, call_next):
        response = await guard(request, call_next)
        response.headers.update(
            {
                "Content-Security-Policy": POLICY,
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Cache-Control": "no-store",
                "Cross-Origin-Resource-Policy": "same-origin",
            }
        )
        return response

    async def guard(request, call_next):
        h = request.headers
        if (
            h.getlist("host") != ["127.0.0.1:8765"]
            or h.getlist("origin") not in ([], [ORIGIN])
            or h.getlist("sec-fetch-site") not in ([], ["none"], ["same-origin"])
        ):
            return error(403, "Chỉ truy cập từ giao diện cục bộ.")
        if request.method not in ("GET", "POST"):
            return error(405, "Phương thức không hợp lệ.")
        if request.method == "POST":
            nonlocal ticket, expires, browser_key, absolute_expiry, idle_expiry
            if request.url.query:
                return error(400, "Không nhận tham số trong URL.")
            if request.url.path in ("/v1/ticket", "/v1/session") and (
                "transfer-encoding" in h
                or h.getlist("content-length") not in ([], ["0"])
            ):
                return error(400, "Không nhận nội dung khi cấp phiên.")
            auth = h.get("authorization", "").encode()
            if len(h.getlist("authorization")) != 1:
                return error(401, "Cần phiên mới.")
            if request.url.path == "/v1/session":
                if (
                    not ticket
                    or time.monotonic() >= expires
                    or h.get("origin") != ORIGIN
                    or not secrets.compare_digest(auth, b"Bearer " + ticket.encode())
                ):
                    return error(401, "Mở lại ứng dụng để lấy phiên mới.")
                ticket = None
                now = time.monotonic()
                browser_key = secrets.token_urlsafe(32)
                absolute_expiry = now + 3600
                idle_expiry = now + 900
                return JSONResponse({"key": browser_key})
            owner = secrets.compare_digest(
                auth, b"Bearer " + api.state.control.encode()
            )
            if owner and request.url.path == "/v1/ticket":
                ticket = secrets.token_urlsafe(32)
                expires = time.monotonic() + 45
                return JSONResponse({"ticket": ticket})
            if request.url.path != "/v1/ask":
                return error(404, "Không tìm thấy.")
            if not owner and (
                not browser_key
                or time.monotonic() >= min(absolute_expiry, idle_expiry)
                or h.get("origin") != ORIGIN
                or not secrets.compare_digest(auth, b"Bearer " + browser_key.encode())
            ):
                return error(401, "Cần phiên mới.")
            if (
                len(h.getlist("content-type")) != 1
                or h.get("content-type", "").split(";")[0].strip().lower()
                != "application/json"
            ):
                return error(415, "Chỉ nhận JSON.")
            size = h.get("content-length", "")
            if (
                "transfer-encoding" in h
                or len(h.getlist("content-length")) != 1
                or not size.isascii()
                or not size.isdecimal()
                or len(size) > 4
                or int(size) > 2048
            ):
                return error(413, "Dữ liệu quá lớn hoặc thiếu độ dài.")
            now = time.monotonic()
            while times and now - times[0] >= 60:
                times.popleft()
            if len(times) >= 12:
                return error(429, "Hãy thử lại sau một phút.")
            if not owner:
                idle_expiry = now + 900
            times.append(now)
        return await call_next(request)

    @api.get("/")
    async def home():
        html = (SITE / "qa.html").read_text(encoding="utf8")
        html = html.replace(
            'class="name" href="./"', 'class="name" href="./index.html"'
        )
        return HTMLResponse(html.replace('data-session=""', 'data-session="local"', 1))

    @api.get("/health")
    async def health():
        return {"index": "ready"}

    @api.post("/v1/ask")
    async def query(body: Query):
        def run():
            if not gate.acquire(blocking=False):
                return error(429, "Mô hình đang bận.")
            try:
                return infer(api.state.index, body.question)
            except Exception:
                return error(503, "Kiểm tra mô hình và máy chủ LM Studio.")
            finally:
                gate.release()

        return await run_in_threadpool(run)

    @api.get("/{name}")
    async def asset(name: str):
        if name not in ASSETS:
            return error(404, "Không tìm thấy.")
        return FileResponse(SITE / name)

    return api


app = create_app()
