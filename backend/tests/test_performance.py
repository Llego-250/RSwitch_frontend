"""Behaviour found by the load test (benchmarks/)."""

import asyncio

from sqlalchemy import event
from sqlmodel import Session, select

from app.config import settings
from app.core.request_queue import RequestQueueMiddleware
from app.db import engine
from app.models.compliance import ComplianceRequirement
from app.services import compliance as svc


def test_excess_requests_wait_instead_of_failing():
    active = peak = served = 0

    async def app(scope, receive, send):
        nonlocal active, peak, served
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.001)
        active -= 1
        served += 1

    async def run():
        queue = RequestQueueMiddleware(app, limit=5)
        await asyncio.gather(*(queue({"type": "http", "path": "/x"}, None, None) for _ in range(100)))

    asyncio.run(run())
    assert served == 100 and peak == 5


def test_pool_holds_every_active_request():
    assert engine.pool.size() + engine.pool._max_overflow > settings.max_active_requests


def test_register_rows_need_a_fixed_number_of_queries():
    with Session(engine) as s:
        requirements = s.exec(select(ComplianceRequirement)).all()
        assert len(requirements) > 20
        lk = svc.Lookups(s)
        single = [svc.requirement_out(s, r, lk) for r in requirements]
        queries = []
        event.listen(engine, "before_cursor_execute", count := lambda *a: queries.append(a[2]))
        try:
            assert svc.requirement_rows(s, requirements, lk) == single
        finally:
            event.remove(engine, "before_cursor_execute", count)
    assert len(queries) <= 4, queries
