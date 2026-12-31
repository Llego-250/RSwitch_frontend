"""RBAC, tamper-evident audit log, scoped API keys, encryption and headers."""

import re
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlmodel import Session, select

from tests.pipeline_support import COMPLIANCE, MANAGEMENT, TECHNICAL, client, h

from app.config import Settings, settings
from app.core import crypto
from app.core.audit_chain import GENESIS_HASH, event_digest
from app.core.permissions import API_KEY_SCOPES, CAPS, FORBIDDEN
from app.core.security import SELF_SERVICE_PREFIXES
from app.db import engine
from app.main import app
from app.models.admin import AuditEvent
from app.models.enums import READ_ONLY_ROLES, UserRole
from app.models.user import User
from app.services import audit

ROLES_TS = Path(__file__).resolve().parents[2] / "src" / "lib" / "roles.ts"
STRONG = "s" * 40


def operations(*methods: str) -> list[tuple[str, str]]:
    return [(method, re.sub(r"\{[^}]+\}", "1", path))
            for path, item in app.openapi()["paths"].items() for method in item if method in methods]


# ---- RBAC --------------------------------------------------------------------

def test_management_holds_no_write_capability():
    writes = {cap for cap in CAPS if not cap.endswith((".view", ".risk_methodology"))}
    assert all(not CAPS[cap] & READ_ONLY_ROLES for cap in writes)
    assert {cap for cap, roles in CAPS.items() if UserRole.management in roles} >= {"dashboard.view", "reports.view"}


def test_management_is_refused_by_every_write_endpoint():
    writes = [(m, p) for m, p in operations("post", "put", "patch", "delete") if not p.startswith(SELF_SERVICE_PREFIXES)]
    assert len(writes) > 60
    for method, path in writes:
        r = client().request(method.upper(), path, headers=h(MANAGEMENT))
        assert (r.status_code, r.json()["detail"]) == (403, FORBIDDEN), (method, path, r.text)


def test_management_reads_and_manages_only_its_own_account():
    for path in ("/dashboard", "/compliance/dashboard", "/reports/types", "/settings"):
        assert client().get(path, headers=h(MANAGEMENT)).status_code == 200, path
    assert client().get("/users", headers=h(MANAGEMENT)).status_code == 403
    assert client().post("/notifications/read-all", headers=h(MANAGEMENT)).status_code == 200


def test_frontend_matrix_matches_backend():
    source = ROLES_TS.read_text(encoding="utf-8")
    alias = {name: UserRole[role] for name, role in re.findall(r'const (\w): Role = "(\w+)"', source)}
    block = source[source.index("export const ACTIONS"):]
    frontend = {cap: frozenset(alias[r.strip()] for r in roles.split(","))
                for cap, roles in re.findall(r'"([\w.]+)": \[([^\]]*)\]', block)}
    assert frontend == CAPS


# ---- tamper-evident audit log --------------------------------------------------

def verify(email: str = COMPLIANCE, **params) -> dict:
    r = client().get("/audit-log/verify", params=params, headers=h(email))
    assert r.status_code == 200, r.text
    return r.json()


def add_events(count: int = 3) -> list[int]:
    marker = uuid4().hex
    with Session(engine) as s:
        for i in range(count):
            audit.record(s, "CHAIN_TEST", f"{marker}-{i}")
        return list(s.exec(select(AuditEvent.id).where(AuditEvent.resource.startswith(marker)).order_by(AuditEvent.id)))


@pytest.fixture
def restore_audit_log():
    """Tampering is undone so later tests see an intact chain."""
    with Session(engine) as s:
        before = [e.model_dump() for e in s.exec(select(AuditEvent)).all()]
    yield
    with engine.begin() as connection:
        connection.execute(AuditEvent.__table__.delete())
        connection.execute(AuditEvent.__table__.insert(), before)


def tamper(sql: str, **params) -> None:
    with engine.begin() as connection:
        assert connection.execute(text(sql), params).rowcount == 1


def test_events_are_linked_and_verify():
    first, second, third = add_events()
    with Session(engine) as s:
        a, b, c = (s.get(AuditEvent, i) for i in (first, second, third))
        assert (b.prev_hash, c.prev_hash) == (a.event_hash, b.event_hash)
        assert c.event_hash == event_digest(c.model_dump(), b.event_hash) and len(c.event_hash) == 64
    result = verify()
    assert result["valid"] and result["head_hash"] and result["events_checked"] >= 3 and result["reason"] == ""


@pytest.mark.parametrize("column", ["resource", "actor_email", "status", "ip_address"])
def test_edited_event_is_detected(restore_audit_log, column):
    _, target, _ = add_events()
    tamper(f"UPDATE auditevent SET {column} = 'forged' WHERE id = :id", id=target)
    result = verify()
    assert (result["valid"], result["broken_event_id"], result["reason"]) == (False, target, "altered_event")


def test_deleted_event_is_detected(restore_audit_log):
    _, target, following = add_events()
    tamper("DELETE FROM auditevent WHERE id = :id", id=target)
    result = verify()
    assert (result["valid"], result["broken_event_id"], result["reason"]) == (False, following, "broken_link")


def test_event_inserted_behind_the_service_is_detected(restore_audit_log):
    with Session(engine) as s:
        rogue = AuditEvent(action="FORGED")
        s.add(rogue)
        s.commit()
        rogue_id = rogue.id
    result = verify()
    assert (result["valid"], result["broken_event_id"], result["reason"]) == (False, rogue_id, "unsealed_event")


def test_truncated_log_is_detected_with_a_saved_anchor(restore_audit_log):
    *_, last = add_events()
    anchor = verify()["head_hash"]
    assert verify(anchor=anchor)["valid"]
    tamper("DELETE FROM auditevent WHERE id = :id", id=last)
    assert verify()["valid"], "a shortened chain is consistent on its own"
    assert verify(anchor=anchor)["reason"] == "anchor_missing"


def test_verify_needs_audit_permission():
    assert client().get("/audit-log/verify", headers=h(MANAGEMENT)).status_code == 403
    assert client().get("/audit-log/verify").status_code == 401
    assert verify(TECHNICAL)["valid"]


def test_first_event_links_to_genesis():
    with Session(engine) as s:
        assert s.exec(select(AuditEvent).order_by(AuditEvent.id)).first().prev_hash == GENESIS_HASH


# ---- scoped API keys -------------------------------------------------------------

def make_key(*scopes: str, email: str = COMPLIANCE) -> dict:
    r = client().post("/settings/api-keys", headers=h(email), json={"name": f"n8n {uuid4().hex[:6]}", "scopes": list(scopes)})
    assert r.status_code == 200, r.text
    return {"X-API-Key": r.json()["key"]}


OPEN_TO_SCOPES = {
    "audit:verify": {("get", "/audit-log/verify")},
    "compliance:read": {("get", "/compliance/calendar"), ("get", "/compliance/documents"),
                        ("get", "/compliance/expiring-summary")},
    "reports:generate": {("post", "/reports/generate"), ("get", "/reports/1"), ("get", "/reports/1/download")},
}


def test_scoped_key_reaches_only_its_own_endpoints():
    assert set(OPEN_TO_SCOPES) == set(API_KEY_SCOPES)
    public = {("get", "/health"), ("get", "/settings/organization/logo"), ("get", "/branding")}
    for scope, allowed in OPEN_TO_SCOPES.items():
        key = make_key(scope)
        for method, path in operations("get", "post", "put", "patch", "delete"):
            if (method, path) in public or path.startswith("/auth/") and path != "/auth/me":
                continue
            r = client().request(method.upper(), path, headers=key)
            if (method, path) in allowed:
                assert r.status_code != 403 or r.json().get("code") != "insufficient_scope", (scope, method, path)
            elif client().request(method.upper(), path).status_code == 401:
                assert (r.status_code, r.json().get("code")) == (403, "insufficient_scope"), (scope, method, path, r.text)


def test_scoped_key_generates_only_the_audit_reports():
    key = make_key("reports:generate")
    r = client().post("/reports/generate", headers=key, json={"report": "network_compliance", "format": "xlsx"})
    assert r.status_code == 202, r.text
    run = client().get(f"/reports/{r.json()['id']}", headers=key).json()
    assert run["status"] == "Completed"
    assert client().get(run["download_url"], headers=key).content[:2] == b"PK"
    assert client().post("/reports/generate", headers=key, json={"report": "integration_health"}).status_code == 403


def test_nobody_grants_a_key_more_than_their_own_role():
    def create(email: str, *scopes: str):
        return client().post("/settings/api-keys", headers=h(email), json={"name": "x", "scopes": list(scopes)})

    refused = create(TECHNICAL, "reports:generate")
    assert refused.status_code == 422 and refused.json()["detail"][0]["field"] == "scopes"
    assert create(COMPLIANCE).status_code == 403, "an unrestricted key needs settings.manage"
    assert create(MANAGEMENT, "compliance:read").status_code == 403
    offered = client().get("/settings/api-key-scopes", headers=h(TECHNICAL)).json()
    assert {s["key"] for s in offered} == {"audit:verify", "compliance:read"}


def test_key_loses_rights_when_its_creator_does():
    email = f"key-{uuid4().hex[:8]}@rswitch.rw"
    with Session(engine) as s:
        s.add(User(email=email, full_name="Key Owner", role=UserRole.compliance, hashed_password="x"))
        s.commit()
    key = make_key("reports:generate", "audit:verify", email=email)
    body = {"report": "incidents", "format": "csv"}
    assert client().post("/reports/generate", headers=key, json=body).status_code == 202
    with Session(engine) as s:
        owner = s.exec(select(User).where(User.email == email)).one()
        owner.role = UserRole.technical
        s.add(owner)
        s.commit()
    assert client().post("/reports/generate", headers=key, json=body).status_code == 403
    assert client().get("/audit-log/verify", headers=key).status_code == 200


def test_creator_lists_and_revokes_only_their_own_keys():
    mine, theirs = make_key("compliance:read"), make_key("compliance:read", email=TECHNICAL)
    listed = client().get("/settings/api-keys", headers=h(COMPLIANCE)).json()
    assert listed and {k["owner"] for k in listed} == {COMPLIANCE}
    everything = client().get("/settings/api-keys", headers=h(TECHNICAL)).json()
    other = next(k["id"] for k in everything if k["owner"] == TECHNICAL and k["is_active"])
    assert client().delete(f"/settings/api-keys/{other}", headers=h(COMPLIANCE)).status_code == 404
    assert client().delete(f"/settings/api-keys/{listed[0]['id']}", headers=h(COMPLIANCE)).status_code == 200
    assert client().get("/compliance/documents", headers=mine).status_code == 401
    assert client().get("/compliance/documents", headers=theirs).status_code == 200


def test_scoped_key_is_named_in_the_audit_log():
    client().post("/reports/generate", headers=make_key("reports:generate"), json={"report": "incidents"})
    with Session(engine) as s:
        event = s.exec(select(AuditEvent).where(AuditEvent.action == "REPORT_GENERATE").order_by(AuditEvent.id.desc())).first()
    assert event.actor_role == "Automation" and "API key: n8n" in event.actor_name


def test_unknown_scope_is_rejected_and_unscoped_key_acts_as_creator():
    bad = client().post("/settings/api-keys", headers=h(TECHNICAL), json={"name": "x", "scopes": ["everything"]})
    assert bad.status_code == 422 and bad.json()["detail"][0]["field"] == "scopes"
    assert client().get("/users", headers=make_key(email=TECHNICAL)).status_code == 200


# ---- encryption, secrets, headers ------------------------------------------------

def test_encryption_round_trip_uses_a_fresh_nonce():
    first, second = crypto.encrypt("https://bank.example/api"), crypto.encrypt("https://bank.example/api")
    assert first != second and first.startswith(crypto.PREFIX)
    assert crypto.decrypt(first) == crypto.decrypt(second) == "https://bank.example/api"


def test_altered_ciphertext_is_rejected():
    sealed = crypto.encrypt("secret")
    index = len(crypto.PREFIX) + 20
    altered = sealed[:index] + ("A" if sealed[index] != "A" else "B") + sealed[index + 1:]
    assert crypto.decrypt(altered) == "" and crypto.decrypt("v2:not-base64!") == ""


def test_values_from_the_old_scheme_still_decrypt():
    import base64
    import hashlib

    from cryptography.fernet import Fernet

    secret = settings.encryption_key or settings.jwt_secret
    old = Fernet(base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())).encrypt(b"legacy").decode()
    assert crypto.is_legacy(old) and crypto.decrypt(old) == "legacy"


@pytest.mark.parametrize("secret", ["", "change-me", "change-me-to-a-random-string-of-length-40", "short"])
def test_weak_jwt_secret_stops_startup(secret):
    with pytest.raises(ValidationError, match="JWT_SECRET must be a random value"):
        Settings(jwt_secret=secret)
    assert Settings(jwt_secret=STRONG).jwt_secret == STRONG


def test_security_headers_on_every_response():
    for path in ("/health", "/users"):
        headers = client().get(path).headers
        assert headers["x-content-type-options"] == "nosniff" and headers["x-frame-options"] == "DENY"
        assert headers["content-security-policy"].startswith("default-src 'none'")
    assert "cdn.jsdelivr.net" in client().get("/docs").headers["content-security-policy"]
    assert "strict-transport-security" in client().get("/health", headers={"X-Forwarded-Proto": "https"}).headers
