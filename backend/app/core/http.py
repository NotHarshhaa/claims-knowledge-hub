"""What every request gets: an ID, a size limit, safe headers and a tidy answer on errors."""

import logging
import time
from contextvars import ContextVar
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm.exc import StaleDataError
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("request")
request_id: ContextVar[str] = ContextVar("request_id", default="-")

SAFE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    # Answers contain claim data, so nothing between the server and the user may keep them.
    "Cache-Control": "no-store",
}


class RequestMiddleware:
    def __init__(self, app: ASGIApp, max_body_bytes: int):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        identifier = uuid4().hex[:12]
        token = request_id.set(identifier)
        started = time.perf_counter()
        status_code = 0

        async def send_with_headers(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = identifier
                for name, value in SAFE_HEADERS.items():
                    headers.setdefault(name, value)
            await send(message)

        try:
            await self._answer(scope, receive, send_with_headers)
        except Exception:
            logger.exception("Unexpected error")
            if status_code:
                raise  # Part of the answer is already sent, so it cannot be replaced.
            detail = f"Something went wrong on the server. Quote {identifier} when reporting it."
            await JSONResponse({"detail": detail}, status.HTTP_500_INTERNAL_SERVER_ERROR)(
                scope, receive, send_with_headers
            )
        finally:
            # The query string is left out because searches can contain names.
            if not scope["path"].startswith("/health"):
                elapsed = (time.perf_counter() - started) * 1000
                logger.info(
                    "%s %s %d %.0f ms", scope["method"], scope["path"], status_code, elapsed
                )
            request_id.reset(token)

    async def _answer(self, scope: Scope, receive: Receive, send: Send) -> None:
        too_large = HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "The request is too large.")
        declared = Headers(scope=scope).get("content-length", "0")
        if declared.isdigit() and int(declared) > self.max_body_bytes:
            answer = JSONResponse({"detail": too_large.detail}, too_large.status_code)
            await answer(scope, receive, send)
            return

        received = 0

        async def receive_limited() -> Message:
            # Also counts requests that do not declare their size.
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_body_bytes:
                raise too_large
            return message

        await self.app(scope, receive_limited, send)


def _changed_meanwhile(_: Request, __: StaleDataError) -> JSONResponse:
    detail = "Someone else changed this record at the same time. Reload the page and try again."
    return JSONResponse({"detail": detail}, status.HTTP_409_CONFLICT)


def _database_down(_: Request, error: OperationalError) -> JSONResponse:
    logger.error("Database error: %s", error.orig)
    detail = "The database is not available right now. Try again in a moment."
    return JSONResponse(
        {"detail": detail}, status.HTTP_503_SERVICE_UNAVAILABLE, {"Retry-After": "5"}
    )


def configure_requests(app: FastAPI, max_upload_mb: int) -> None:
    app.add_exception_handler(StaleDataError, _changed_meanwhile)
    app.add_exception_handler(OperationalError, _database_down)
    # One extra megabyte leaves room for the form fields sent along with a file.
    app.add_middleware(RequestMiddleware, max_body_bytes=(max_upload_mb + 1) * 1024 * 1024)
