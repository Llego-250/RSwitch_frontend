"""Append-only, SHA-256 hash-chained audit log (SRS §17.6.4)."""

import threading
from datetime import datetime
from typing import Optional

from fastapi import Request
from sqlalchemy import text
from sqlmodel import Session, select

from app.core.audit_chain import GENESIS_HASH, HASHED_FIELDS, event_digest
from app.db import engine
from app.models.admin import AuditEvent
from app.models.user import User

_CHAIN_LOCK_ID = 7_241_002
_VERIFY_BATCH = 1_000
_chain_lock = threading.Lock()


def _lock_chain(session: Session) -> None:
    """One writer at a time, across threads and API instances."""
    if engine.dialect.name == "postgresql":
        session.connection().execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": _CHAIN_LOCK_ID})
    else:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")


def append(event: AuditEvent) -> None:
    """Seal and store one event in its own transaction."""
    with _chain_lock, Session(engine) as own:
        _lock_chain(own)
        head = own.exec(select(AuditEvent.event_hash).order_by(AuditEvent.id.desc()).limit(1)).first()
        event.prev_hash = head or GENESIS_HASH
        event.event_hash = event_digest(event.model_dump(), event.prev_hash)
        own.add(event)
        own.commit()


def record(
    session: Session,
    action: str,
    resource: str = "",
    user: Optional[User] = None,
    request: Optional[Request] = None,
    status: str = "SUCCESS",
    actor_email: str = "",
) -> None:
    """Append one audit event. Uses its own session so it never commits (or
    expires the objects of) the caller's transaction."""
    name = (user.full_name or user.email) if user else "System"
    role = user.role.value if user else "System"
    api_key = getattr(request.state, "api_key", None) if request else None
    if api_key is not None:
        name = f"{name} (API key: {api_key.name})"
        role = "Automation" if api_key.scopes else role
    append(
        AuditEvent(
            actor_email=user.email if user else actor_email or "system",
            actor_name=name,
            actor_role=role,
            action=action,
            resource=resource,
            ip_address=(request.client.host if request and request.client else ""),
            user_agent=(request.headers.get("user-agent", "")[:300] if request else ""),
            status=status,
        )
    )


def verify_chain(session: Session, anchor: str = "") -> dict:
    """Oldest first; `anchor` is a head hash saved earlier."""
    head, checked, last_id = GENESIS_HASH, 0, None
    anchor_seen = not anchor
    broken_id, reason = None, ""
    query = select(AuditEvent).order_by(AuditEvent.id).execution_options(yield_per=_VERIFY_BATCH)
    for event in session.exec(query):
        checked += 1
        if not event.event_hash:
            broken_id, reason = event.id, "unsealed_event"
        elif event.prev_hash != head:
            broken_id, reason = event.id, "broken_link"
        elif event_digest({name: getattr(event, name) for name in HASHED_FIELDS}, head) != event.event_hash:
            broken_id, reason = event.id, "altered_event"
        if broken_id is not None:
            break
        head, last_id = event.event_hash, event.id
        anchor_seen = anchor_seen or head == anchor
    if broken_id is None and not anchor_seen:
        reason = "anchor_missing"
    return {
        "valid": not reason,
        "events_checked": checked,
        "head_id": last_id,
        "head_hash": head,
        "broken_event_id": broken_id,
        "reason": reason,
        "verified_at": datetime.utcnow(),
    }
