from __future__ import annotations

from collections.abc import Callable

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

GENERATION_ENDPOINTS = frozenset({
    "/v1/images/generations",
    "/v1/images/edits",
    "/v1/chat/completions",
    "/v1/responses",
    "/v1/messages",
    "/v1/search",
})


class GenerationAdmissionMiddleware:
    def __init__(self, app: ASGIApp, limit: Callable[[], int]) -> None:
        self.app = app
        self.limit = limit
        self.inflight = 0

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"].rstrip("/") not in GENERATION_ENDPOINTS
        ):
            await self.app(scope, receive, send)
            return

        # ASGI handles admission in the event loop before reading the request body.
        if self.inflight >= self.limit():
            response = JSONResponse(
                {"error": {
                    "message": "The generation service is busy. Please retry shortly.",
                    "type": "rate_limit_error",
                    "code": "generation_concurrency_limit",
                }},
                status_code=429,
                headers={"Retry-After": "5"},
            )
            await response(scope, receive, send)
            return

        self.inflight += 1
        try:
            await self.app(scope, receive, send)
        finally:
            self.inflight -= 1
