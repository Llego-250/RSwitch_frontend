"""Queues extra requests, so the database pool never runs dry."""

import asyncio

from starlette.types import ASGIApp, Receive, Scope, Send

EXEMPT_PATHS = {"/health"}


class RequestQueueMiddleware:
    def __init__(self, app: ASGIApp, limit: int):
        self.app = app
        self._slots = asyncio.Semaphore(limit)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return
        async with self._slots:
            await self.app(scope, receive, send)
