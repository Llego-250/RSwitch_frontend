"""Signed outgoing events: queued with the change, delivered by the scheduler."""

import hashlib
import hmac
import http.client
import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from typing import Callable, Optional
from uuid import uuid4

from sqlmodel import Session, select, update

from app.config import settings
from app.models.document import ComplianceDocument, RequiredDocumentType
from app.models.participant import Participant
from app.models.webhook import WebhookDelivery
from app.services.settings_store import get_setting

log = logging.getLogger("rdip.webhooks")

DOCUMENT_SUBMITTED = "document.submitted"
DOCUMENT_APPROVED = "document.approved"
DOCUMENT_REJECTED = "document.rejected"
PARTICIPANT_CREATED = "participant.created"

PENDING, DELIVERED, FAILED = "Pending", "Delivered", "Failed"
RETRY_MINUTES = (1, 5, 30, 120)
TIMEOUT_SECONDS = 10
BATCH = 20

Sender = Callable[[str, bytes, dict], int]


def sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def enqueue(session: Session, event: str, data: dict) -> None:
    """Queue an event; the caller commits."""
    if not settings.webhook_url:
        return
    event_id = str(uuid4())
    payload = {"id": event_id, "event": event, "occurred_at": f"{datetime.utcnow().isoformat(timespec='seconds')}Z", "data": data}
    session.add(WebhookDelivery(event_id=event_id, event=event, payload=payload))


def participant_data(session: Session, participant: Participant) -> dict:
    """Shares the contact address only if RDIP may email it."""
    internal_only = get_setting(session, "email_policy")["internal_only"]
    return {
        "id": participant.id, "code": participant.code, "name": participant.name, "institution_type": participant.type,
        "contact_email": None if internal_only else participant.primary_contact_email or None,
    }


def enqueue_document(session: Session, event: str, document: ComplianceDocument) -> None:
    if not settings.webhook_url:
        return
    doc_type = session.get(RequiredDocumentType, document.doc_type_id)
    enqueue(session, event, {
        "participant": participant_data(session, session.get(Participant, document.participant_id)),
        "document": {
            "id": document.id, "ref": f"DOC-{document.id}", "type": doc_type.name if doc_type else "",
            "critical": bool(doc_type and doc_type.is_critical), "status": document.review_status,
            "expiry_date": document.expiry_date.isoformat() if document.expiry_date else None,
            "uploaded_by": document.uploaded_by, "reviewed_by": document.reviewed_by,
            "rejection_reason": document.rejection_reason, "pii_scan": document.pii_scan,
            "replaces_document_id": document.replaces_document_id,
        },
    })


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # a signed event must not travel elsewhere


_opener = urllib.request.build_opener(_NoRedirect)


def _post(url: str, body: bytes, headers: dict) -> int:
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with _opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def _claim(session: Session, delivery: WebhookDelivery, now: datetime) -> bool:
    """One API instance sends a delivery at a time."""
    claimed = session.exec(
        update(WebhookDelivery)
        .where(WebhookDelivery.id == delivery.id, WebhookDelivery.status == PENDING, WebhookDelivery.attempts == delivery.attempts)
        .values(attempts=delivery.attempts + 1, next_attempt_at=now + timedelta(minutes=RETRY_MINUTES[0]))
    ).rowcount
    session.commit()
    session.refresh(delivery)
    return claimed == 1


def deliver_due(session: Session, now: Optional[datetime] = None, send: Sender = _post) -> int:
    """Send every due event, oldest first. Returns how many arrived."""
    if not settings.webhook_url:
        return 0
    now = now or datetime.utcnow()
    due = session.exec(select(WebhookDelivery).where(WebhookDelivery.status == PENDING, WebhookDelivery.next_attempt_at <= now)
                       .order_by(WebhookDelivery.id).limit(BATCH)).all()
    delivered = 0
    for delivery in due:
        if not _claim(session, delivery, now):
            continue
        body = json.dumps(delivery.payload, separators=(",", ":"), ensure_ascii=False).encode()
        headers = {"Content-Type": "application/json", "X-RDIP-Event": delivery.event, "X-RDIP-Delivery": delivery.event_id,
                   "X-RDIP-Signature": sign(body, settings.webhook_secret)}
        try:
            delivery.response_status, delivery.error = send(settings.webhook_url, body, headers), ""
        except (OSError, http.client.HTTPException) as exc:
            delivery.response_status, delivery.error = None, str(exc)[:300]
        if delivery.response_status is not None and 200 <= delivery.response_status < 300:
            delivery.status, delivery.delivered_at = DELIVERED, now
            delivered += 1
        elif delivery.attempts > len(RETRY_MINUTES):
            delivery.status = FAILED
            log.error("Webhook %s (%s) failed after %d attempts", delivery.event_id, delivery.event, delivery.attempts)
        else:
            delivery.next_attempt_at = now + timedelta(minutes=RETRY_MINUTES[delivery.attempts - 1])
        session.add(delivery)
        session.commit()
    return delivered
