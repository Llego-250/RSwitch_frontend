"""Option 1 compliance controls."""

import hashlib
import hmac
import io
import json
import threading
import zipfile
from contextlib import contextmanager
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from uuid import uuid4

import pytest
from fastapi import FastAPI
from openpyxl import Workbook
from pydantic import ValidationError
from sqlmodel import Session, select

from tests.pipeline_support import (COMPLIANCE, GOOD_ROWS, MANAGEMENT, TECHNICAL, client, csv_bytes, h, make_participant,
                                    make_source, make_template, setup_manual, wait_job)
from tests.pipeline_support import upload as upload_return

from app import main
from app.config import Settings, settings
from app.db import engine
from app.models.admin import AuditEvent, EmailOutbox
from app.models.document import ComplianceDocument, RequiredDocumentType
from app.models.issue import Issue
from app.models.participant import Participant
from app.models.submission import Submission
from app.models.webhook import WebhookDelivery
from app.seeds import network
from app.services import compliance as svc, compliance_jobs, incidents, notify, pipeline_runner, upload_guard, webhooks
from app.services.settings_store import get_setting, put_setting

LEAD = "compliance.lead@rswitch.rw"
LICENCE = "Operating licence"
EMI_ONLY = "Trust account confirmation"
SECRET = "webhook-test-secret-0123456789-abcdefgh"
PDF = b"%PDF-1.4 demo"
NATIONAL_ID = "1 1990 8 0012345 0 12"
CARD = "4111 1111 1111 1111"
PHONE = "+250 788 123 456"
REASON = "The certificate is unreadable on page two."


@contextmanager
def setting(key: str, **values):
    with Session(engine) as s:
        before = get_setting(s, key)
        put_setting(s, key, values)
    try:
        yield
    finally:
        with Session(engine) as s:
            put_setting(s, key, before)


@pytest.fixture
def webhook_url(monkeypatch):
    monkeypatch.setattr(settings, "webhook_url", "http://n8n.test/webhook/rdip")
    monkeypatch.setattr(settings, "webhook_secret", SECRET)
    with Session(engine) as s:
        for row in s.exec(select(WebhookDelivery)).all():
            s.delete(row)
        s.commit()


def type_id(name: str) -> int:
    with Session(engine) as s:
        return s.exec(select(RequiredDocumentType).where(RequiredDocumentType.name == name)).one().id


def expiry(days: int) -> str:
    with Session(engine) as s:
        return (svc.today_for(s) + timedelta(days=days)).isoformat()


def send(participant_id: int, *, name="licence.pdf", content=PDF, doc_type=LICENCE, email=COMPLIANCE, days=400):
    return client().post("/documents/upload", headers=h(email), files={"file": (name, content, "application/octet-stream")},
                         data={"participant_id": str(participant_id), "doc_type_id": str(type_id(doc_type)), "expiry_date": expiry(days)})


def decide(document_id: int, decision: str, email=LEAD, reason=""):
    return client().put(f"/compliance/documents/{document_id}/review", headers=h(email),
                        json={"decision": decision, "rejection_reason": reason})


def approved_document(participant_id: int, **kwargs) -> dict:
    doc = send(participant_id, **kwargs)
    assert doc.status_code == 201, doc.text
    for decision in ("Under Review", "Approved"):
        assert decide(doc.json()["id"], decision).status_code == 200
    return doc.json()


def rows(participant_id: int) -> dict[str, dict]:
    r = client().get(f"/compliance/documents?participant_id={participant_id}", headers=h(MANAGEMENT))
    return {row["doc_type"]: row for row in r.json()}


def deliveries(event: str) -> list[dict]:
    with Session(engine) as s:
        return [d.payload for d in s.exec(select(WebhookDelivery).where(WebhookDelivery.event == event).order_by(WebhookDelivery.id)).all()]


def office_file(marker: str, body: str = "") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(marker, body or "<x/>")
    return out.getvalue()


def docx(text: str) -> bytes:
    half = len(text) // 2  # Word splits values into runs
    return office_file("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                       f"<w:p><w:r><w:t>{text[:half]}</w:t></w:r><w:r><w:t>{text[half:]}</w:t></w:r></w:p></w:body></w:document>")


def xlsx(value) -> bytes:
    book, out = Workbook(), io.BytesIO()
    book.active.append(["contact", value])
    book.save(out)
    return out.getvalue()


def pdf(text: str) -> bytes:
    from fpdf import FPDF

    document = FPDF()
    document.add_page()
    document.set_font("Helvetica", size=12)
    document.multi_cell(0, 8, text)
    return bytes(document.output())


# ---- applicability and expiry window -----------------------------------------

def test_document_types_apply_by_institution_type():
    bank, emi = make_participant(), make_participant(type="E-money Issuer")
    assert EMI_ONLY not in rows(bank["id"]) and rows(emi["id"])[EMI_ONLY]["expiry_status"] == "Missing"
    r = send(bank["id"], doc_type=EMI_ONLY)
    assert r.status_code == 422 and r.json()["detail"][0]["rule"] == "applicability"
    assert send(emi["id"], doc_type=EMI_ONLY).status_code == 201
    r = client().post("/compliance/requirements", headers=h(COMPLIANCE), json={
        "participant_id": bank["id"], "requirement_name": "Trust account", "regulatory_reference": "Internal rule", "kind": "Document",
        "doc_type_id": type_id(EMI_ONLY), "frequency": "Annual", "due_date": expiry(30)})
    assert r.status_code == 422 and r.json()["detail"][0]["rule"] == "applicability"
    listed = client().get(f"/documents/participant/{bank['id']}", headers=h(MANAGEMENT)).json()
    assert EMI_ONLY not in [row["doc_type"]["name"] for row in listed]
    assert client().get("/documents/participant/999999", headers=h(MANAGEMENT)).status_code == 404


def test_document_type_can_be_edited_by_compliance_only():
    body = {"name": f"Board resolution {uuid4().hex[:6]}", "institution_types": ["SACCO", "MFI", "SACCO"], "is_critical": True}
    created = client().post("/documents/types", headers=h(COMPLIANCE), json=body)
    assert created.status_code == 201 and created.json()["institution_types"] == ["MFI", "SACCO"]
    url = f"/documents/types/{created.json()['id']}"
    assert client().put(url, headers=h(MANAGEMENT), json=body).status_code == 403
    assert client().put(url, headers=h(COMPLIANCE), json={**body, "institution_types": ["Hedge Fund"]}).status_code == 422
    assert client().put(url, headers=h(COMPLIANCE), json={**body, "name": LICENCE}).status_code == 409
    assert client().put(url, headers=h(COMPLIANCE), json={**body, "name": " "}).status_code == 422
    r = client().put(url, headers=h(COMPLIANCE), json={**body, "institution_types": ["SACCO"], "is_critical": False})
    assert r.status_code == 200 and r.json()["institution_types"] == ["SACCO"] and not r.json()["is_critical"]
    assert client().put("/documents/types/999999", headers=h(COMPLIANCE), json=body).status_code == 404


def test_expiry_window_follows_settings():
    participant = make_participant()
    approved_document(participant["id"], days=45)
    assert rows(participant["id"])[LICENCE]["expiry_status"] == "Expiring Soon"
    r = client().put("/settings/compliance", headers=h(TECHNICAL), json={"expiring_soon_days": 30})
    assert r.status_code == 200, r.text
    try:
        assert rows(participant["id"])[LICENCE]["expiry_status"] == "On File"
        for bad in (0, 366, 1.5, "60"):
            assert client().put("/settings/compliance", headers=h(TECHNICAL), json={"expiring_soon_days": bad}).status_code == 422
    finally:
        client().put("/settings/compliance", headers=h(TECHNICAL), json={"expiring_soon_days": 60})


# ---- maker-checker -----------------------------------------------------------

def test_uploader_cannot_review_own_document():
    doc = send(make_participant()["id"]).json()
    r = decide(doc["id"], "Under Review", email=COMPLIANCE)
    assert r.status_code == 403 and r.json()["code"] == "maker_checker" and "another Compliance user" in r.json()["detail"]
    assert decide(doc["id"], "Under Review").status_code == 200
    assert decide(doc["id"], "Approved", email=COMPLIANCE).status_code == 403
    assert decide(doc["id"], "Approved").status_code == 200


def test_uploader_cannot_review_own_return():
    participant, _, _ = setup_manual()
    sub = upload_return(participant["id"], "r.csv", csv_bytes(GOOD_ROWS)).json()["submission"]
    url = f"/compliance/submissions/{sub['id']}/review"
    assert client().put(url, headers=h(COMPLIANCE), json={"decision": "Under Review"}).status_code == 403
    legacy = client().post(f"/submissions/{sub['id']}/review", headers=h(COMPLIANCE), json={"decision": "Under Review"})
    assert legacy.status_code == 403
    assert client().put(url, headers=h(LEAD), json={"decision": "Under Review"}).status_code == 200


def test_maker_checker_can_be_switched_off():
    with setting("compliance", maker_checker=False):
        doc = send(make_participant()["id"]).json()
        assert doc["review_status"] == ""  # no requirement and no second check
    doc = send(make_participant()["id"]).json()
    assert doc["review_status"] == "Submitted"
    with setting("compliance", maker_checker=False):
        assert decide(doc["id"], "Under Review", email=COMPLIANCE).status_code == 200


def test_files_without_uploader_id_are_matched_by_name():
    doc = send(make_participant()["id"]).json()
    with Session(engine) as s:
        row = s.get(ComplianceDocument, doc["id"])
        row.uploaded_by_id = None
        s.add(row)
        s.commit()
    assert decide(doc["id"], "Under Review", email=COMPLIANCE).status_code == 403
    assert decide(doc["id"], "Under Review").status_code == 200


# ---- internal-only email -----------------------------------------------------

def test_internal_only_keeps_email_inside_rdip():
    outside = f"contact-{uuid4().hex[:6]}@example.org"
    participant, template, _ = setup_manual()
    with Session(engine) as s:
        row = s.get(Participant, participant["id"])
        row.primary_contact_email = outside
        s.add(row)
        s.commit()
    r = client().post("/compliance/requirements", headers=h(COMPLIANCE), json={
        "participant_id": participant["id"], "requirement_name": "Monthly return", "regulatory_reference": "Internal rule",
        "kind": "Data Return", "template_id": template["id"], "frequency": "Monthly", "due_date": expiry(5)})
    assert r.status_code == 201, r.text

    def mails() -> int:
        with Session(engine) as s:
            return len(s.exec(select(EmailOutbox).where(EmailOutbox.to_address == outside)).all())

    with setting("email_policy", internal_only=True):
        with Session(engine) as s:
            compliance_jobs.run(s)
            assert notify.dispatch(s, "participant_deadline_reminder", [outside], "Reminder", "Text") == 0
            assert notify.may_email(s, COMPLIANCE.upper()) and not notify.may_email(s, outside)
            assert webhooks.participant_data(s, s.get(Participant, participant["id"]))["contact_email"] is None
        assert mails() == 0
    with Session(engine) as s:
        compliance_jobs.run(s)
    assert mails() == 1
    assert client().put("/settings/email_policy", headers=h(TECHNICAL), json={"internal_only": "yes"}).status_code == 422


# ---- webhooks ----------------------------------------------------------------

def test_document_and_participant_events_are_queued(webhook_url):
    participant = make_participant()
    assert deliveries("participant.created")[-1]["data"]["participant"]["code"] == participant["code"]
    approved_document(participant["id"])
    rejected = send(participant["id"], doc_type="Infosec certification").json()
    decide(rejected["id"], "Under Review")
    assert decide(rejected["id"], "Rejected", reason=REASON).status_code == 200
    assert len(deliveries("document.submitted")) == 2 and len(deliveries("document.approved")) == 1
    data = deliveries("document.rejected")[0]["data"]
    assert data["document"]["rejection_reason"] == REASON and data["document"]["critical"] is True
    assert data["participant"]["contact_email"] == "contact@example.rw"


def test_nothing_is_queued_without_a_webhook_url():
    with Session(engine) as s:
        before = len(s.exec(select(WebhookDelivery)).all())
    make_participant()
    with Session(engine) as s:
        assert len(s.exec(select(WebhookDelivery)).all()) == before
        assert webhooks.deliver_due(s) == 0


def test_delivery_is_signed_and_retried(webhook_url):
    make_participant()
    sent = []

    def sender(status):
        def send_it(url, body, headers):
            sent.append((url, body, headers))
            if status is None:
                raise OSError("connection refused")
            return status
        return send_it

    now = datetime.utcnow() + timedelta(seconds=1)
    with Session(engine) as s:
        assert webhooks.deliver_due(s, now, sender(None)) == 0
        assert webhooks.deliver_due(s, now, sender(200)) == 0  # not due yet
        assert webhooks.deliver_due(s, now + timedelta(minutes=2), sender(200)) == 1
        assert webhooks.deliver_due(s, now + timedelta(days=1), sender(200)) == 0  # sent once
    url, body, headers = sent[-1]
    expected = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    assert url == settings.webhook_url and headers["X-RDIP-Signature"] == f"sha256={expected}"
    assert headers["X-RDIP-Event"] == "participant.created" and json.loads(body)["id"] == headers["X-RDIP-Delivery"]


def test_delivery_gives_up_after_the_last_retry(webhook_url):
    make_participant()
    now, attempts = datetime.utcnow() + timedelta(seconds=1), 0
    with Session(engine) as s:
        for _ in range(8):
            before = attempts

            def refuse(*_):
                nonlocal attempts
                attempts += 1
                return 500

            webhooks.deliver_due(s, now, refuse)
            now += timedelta(hours=3)
            if attempts == before:
                break
        row = s.exec(select(WebhookDelivery)).one()
        assert row.status == "Failed" and row.response_status == 500 and attempts == len(webhooks.RETRY_MINUTES) + 1


def test_redirects_are_not_followed():
    hits = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            hits.append(self.path)
            self.send_response(302 if self.path == "/first" else 200)
            self.send_header("Location", "/second")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        assert webhooks._post(f"{base}/first", b"{}", {}) == 302
        assert webhooks._post(f"{base}/ok", b"{}", {}) == 200
    finally:
        server.shutdown()
        server.server_close()
    assert hits == ["/first", "/ok"]


def test_webhooks_need_a_valid_address_and_strong_secret():
    base = {"_env_file": None, "jwt_secret": "x" * 40}
    assert Settings(**base, webhook_url="http://n8n:5678/webhook/rdip", webhook_secret=SECRET).webhook_url
    for url, secret in (("http://n8n:5678/x", ""), ("http://n8n:5678/x", "short"), ("ftp://n8n/x", SECRET), ("http://", SECRET)):
        with pytest.raises(ValidationError):
            Settings(**base, webhook_url=url, webhook_secret=secret)


def test_expiring_summary_and_its_key_scope():
    participant = make_participant()
    approved_document(participant["id"], days=10)
    r = client().get("/compliance/expiring-summary", headers=h(MANAGEMENT))
    assert r.status_code == 200, r.text
    body = r.json()
    mine = [i for i in body["items"] if i["participant_id"] == participant["id"]]
    assert {i["status"] for i in mine} == {"Expiring Soon", "Missing"} and mine[0]["days_left"] == 10
    assert body["expired"] + body["expiring_soon"] + body["missing"] == len(body["items"])
    for scope, status in (("compliance:read", 200), ("audit:verify", 403)):
        key = client().post("/settings/api-keys", headers=h(TECHNICAL), json={"name": f"n8n {scope}", "scopes": [scope]}).json()["key"]
        assert client().get("/compliance/expiring-summary", headers={"X-API-Key": key}).status_code == status


# ---- upload checks -----------------------------------------------------------

@pytest.mark.parametrize("name, content", [
    ("licence.pdf", b"MZ\x90\x00 program"), ("licence.docx", b"PK\x03\x04 broken"), ("licence.docx", office_file("xl/workbook.xml")),
    ("licence.xlsx", office_file("word/document.xml")), ("licence.csv", PDF), ("licence.csv", b"a,b\n\x00"), ("licence.exe", b"MZ"),
    ("licence", PDF)])
def test_content_must_match_the_file_type(name, content):
    r = send(make_participant()["id"], name=name, content=content)
    assert r.status_code == 422 and r.json()["detail"][0]["field"] == "file"


def test_checksum_and_safe_name_are_stored():
    doc = send(make_participant()["id"], name='..\\..\\lic"ence\r\n.pdf').json()
    assert doc["checksum_sha256"] == hashlib.sha256(PDF).hexdigest()
    assert not set('"\r\n\\/') & set(doc["filename"]) and doc["pii_scan"] == "Not readable"
    r = client().get(f"/documents/{doc['id']}/download", headers=h(COMPLIANCE))
    assert r.status_code == 200 and r.content == PDF


@pytest.mark.parametrize("name, content, kind", [
    ("a.pdf", pdf(f"Holder {NATIONAL_ID} issued"), "national ID"), ("a.docx", docx(f"Holder {NATIONAL_ID}"), "national ID"),
    ("a.xlsx", xlsx(int(NATIONAL_ID.replace(" ", ""))), "national ID"), ("a.csv", f"date,pan\n2026-10-01 {CARD},x".encode(), "payment card")])
def test_identity_and_card_numbers_are_blocked(name, content, kind):
    participant = make_participant()
    r = send(participant["id"], name=name, content=content)
    assert r.status_code == 422, r.text
    error = r.json()["detail"][0]
    assert error["rule"] == "personal_data" and kind in error["message"]
    with Session(engine) as s:
        assert not s.exec(select(ComplianceDocument).where(ComplianceDocument.participant_id == participant["id"])).all()
        event = s.exec(select(AuditEvent).where(AuditEvent.action == "UPLOAD_BLOCKED").order_by(AuditEvent.id.desc())).first()
    for text in (error["message"], event.resource):
        assert "1990" not in text and "4111" not in text


def test_hidden_personal_data_is_found():
    """Values a plain text search would miss."""
    digits = NATIONAL_ID.replace(" ", "")
    escaped = "".join(f"&#{ord(c)};" for c in digits)
    for body in (f"<r><id>{escaped}</id></r>", f'<r id="{escaped}"/>', f"<r><!-- {digits} --></r>", f"<r><id>{digits}</r>"):
        assert upload_guard._scan("xml", body.encode())[0] == {"national_id": 1}, body
    with zipfile.ZipFile(io.BytesIO(xlsx(digits))) as source:
        parts = {n: source.read(n) for n in source.namelist()}
    sheet = "xl/worksheets/sheet1.xml"
    assert b'ref="A1:B1"' in parts[sheet]
    parts[sheet] = parts[sheet].replace(b'ref="A1:B1"', b'ref="A1:A1"')
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as target:
        for name, content in parts.items():
            target.writestr(name, content)
    assert upload_guard._scan("xlsx", out.getvalue())[0] == {"national_id": 1}


def test_pulled_data_with_personal_data_is_not_stored():
    participant = make_participant()
    template = make_template(participant["id"])
    source = make_source(participant["id"], template["id"], integration_mode="Automated API", endpoint_url="http://testserver/feed",
                         auth_type="API Key", credentials={"api_key": "test-key"})
    leaked = csv_bytes([*GOOD_ROWS, f"{NATIONAL_ID.replace(' ', '')},2026-09-04,100,POS"])
    original, pipeline_runner.fetch = pipeline_runner.fetch, lambda *_: (200, "text/csv", leaked)
    try:
        job = wait_job(client().post(f"/integrations/{source['id']}/sync", headers=h(TECHNICAL)).json()["id"])
    finally:
        pipeline_runner.fetch = original
    assert job["status"] == "Failed" and "national ID" in job["summary"] and "1990" not in job["summary"], job
    with Session(engine) as s:
        assert not s.exec(select(Submission).where(Submission.participant_id == participant["id"])).all()


def test_phone_numbers_are_flagged_for_the_reviewer():
    doc = send(make_participant()["id"], name="contacts.xlsx", content=xlsx(PHONE)).json()
    assert doc["pii_findings"] == {"phone": 1} and doc["pii_scan"] == "Flagged"
    with setting("upload_guard", phone="block"):
        assert send(make_participant()["id"], name="contacts.xlsx", content=xlsx(PHONE)).status_code == 422
    assert client().put("/settings/upload_guard", headers=h(TECHNICAL), json={"phone": "ignore"}).status_code == 422


def test_data_returns_are_checked_before_storage():
    participant, _, _ = setup_manual()
    leaked = csv_bytes([*GOOD_ROWS, f"{NATIONAL_ID.replace(' ', '')},2026-09-04,100,POS"])
    assert upload_return(participant["id"], "r.csv", leaked).status_code == 422
    with Session(engine) as s:
        assert not s.exec(select(Submission).where(Submission.participant_id == participant["id"])).all()
    good = csv_bytes(GOOD_ROWS)
    sub = upload_return(participant["id"], "r.csv", good).json()["submission"]
    with Session(engine) as s:
        assert s.get(Submission, sub["id"]).checksum_sha256 == hashlib.sha256(good).hexdigest()


@pytest.mark.parametrize("text, expected", [
    ("1199080012345012", {"national_id": 1}), ("0788123456, 250722123456", {"phone": 2}), ("5555-5555-5555-4444", {"payment_card": 1}),
    ("3782 822463 10005", {"payment_card": 1}), ("4111111111111112", {}), ("TX00012,2026-09-01,1500000.50", {}),
    ("Account 100200300400500", {}), ("1234567890123456", {}), ("0.0788123456", {}), ("ref 1234 4111 1111 1111 1111", {"payment_card": 1})])
def test_personal_data_patterns(text, expected):
    assert dict(upload_guard.find_personal_data(text)) == expected


# ---- automatic incidents -----------------------------------------------------

def test_expired_critical_document_opens_one_incident():
    participant = make_participant()
    doc = approved_document(participant["id"], days=-3)
    approved_document(participant["id"], doc_type="UAT sign-off", days=-3)  # not critical

    def found() -> list[Issue]:
        with Session(engine) as s:
            return list(s.exec(select(Issue).where(Issue.participant_id == participant["id"])).all())

    with Session(engine) as s:
        assert incidents.open_for_expired_documents(s) >= 1
        assert incidents.open_for_expired_documents(s) == 0
        assert s.get(Participant, participant["id"]).status == "Active"
    [incident] = found()
    assert incident.source_document_id == doc["id"] and incident.raised_by_id is None and incident.status.value == "Open"
    approved_document(participant["id"], days=365)
    with Session(engine) as s:
        compliance_jobs.run(s)
    assert len(found()) == 1


# ---- deferred modules --------------------------------------------------------

def test_extended_modules_are_off_by_default():
    assert Settings.model_fields["rdip_enable_extended_modules"].default is False
    core, full = FastAPI(), FastAPI()
    main.include_routers(core, extended=False)
    main.include_routers(full, extended=True)
    core_paths, full_paths = set(core.openapi()["paths"]), set(full.openapi()["paths"])
    assert core_paths < full_paths
    assert {p.split("/")[1] for p in full_paths - core_paths} == {"governance", "alerts", "inclusion", "pipelines"}
    assert {"/pipelines/cron-preview", "/pipelines/settings", "/compliance/expiring-summary"} <= core_paths


# ---- demo network ------------------------------------------------------------

def test_demo_network_is_anonymous_by_default():
    assert Settings.model_fields["demo_anonymize"].default is True
    real, masked, saccos = network.institutions(False), network.institutions(True), network.district_saccos()
    assert len(real) == len(masked) == len({r[0] for r in masked}) == 22 and len({s[0] for s in saccos}) == 30
    assert [r[2] for r in real] == [m[2] for m in masked]
    names = " ".join(m[1] for m in masked).lower()
    assert not any(r[1].lower() in names for r in real)
    client()
    with Session(engine) as s:
        codes = set(s.exec(select(Participant.code)).all())
        assert {row[0] for row in masked + saccos} <= codes
        contacts = s.exec(select(Participant.primary_contact_email).where(Participant.code.in_([m[0] for m in masked]))).all()
        assert all(address.endswith("@example.org") for address in contacts)


def test_real_names_never_get_simulated_documents(monkeypatch):
    client()
    monkeypatch.setattr(settings, "demo_anonymize", False)
    with Session(engine) as s:
        network.seed(s)
        network.seed(s)  # idempotent
        members = s.exec(select(Participant).where(Participant.code.in_([f[0] for f in network.FSPS]))).all()
        try:
            assert len(members) == 22
            assert not s.exec(select(ComplianceDocument).where(ComplianceDocument.participant_id.in_([m.id for m in members]))).all()
        finally:
            for member in members:
                s.delete(member)
            s.commit()

