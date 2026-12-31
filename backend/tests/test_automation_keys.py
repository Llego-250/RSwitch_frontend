"""python -m app.automation_keys: the three n8n keys, without the browser."""

import pytest
from sqlmodel import Session, select

from tests.pipeline_support import COMPLIANCE, TECHNICAL, client

from app import automation_keys
from app.db import engine
from app.models.admin import ApiKey, AuditEvent


def lines(text: str) -> dict:
    return dict(line.split("=", 1) for line in text.splitlines())


def test_each_key_opens_only_its_own_endpoint(capsys):
    automation_keys.main([COMPLIANCE])
    keys = lines(capsys.readouterr().out)
    assert set(keys) == {"RDIP_COMPLIANCE_KEY", "RDIP_REPORTS_KEY", "RDIP_AUDIT_KEY"}

    def status(path: str, name: str) -> int:
        return client().get(path, headers={"X-API-Key": keys[name]}).status_code

    assert status("/compliance/expiring-summary", "RDIP_COMPLIANCE_KEY") == 200
    assert status("/audit-log/verify", "RDIP_AUDIT_KEY") == 200
    assert status("/compliance/expiring-summary", "RDIP_AUDIT_KEY") == 403
    with Session(engine) as s:
        assert len(s.exec(select(AuditEvent).where(AuditEvent.action == "API_KEY_CREATE")).all()) >= 3


def test_running_it_again_replaces_the_old_keys(capsys):
    automation_keys.main([COMPLIANCE])
    first = lines(capsys.readouterr().out)
    automation_keys.main([COMPLIANCE])
    old = client().get("/audit-log/verify", headers={"X-API-Key": first["RDIP_AUDIT_KEY"]})
    assert old.status_code == 401


@pytest.mark.parametrize("email", [TECHNICAL, "nobody@example.org"])
def test_only_an_active_compliance_user_can_own_the_keys(email):
    with Session(engine) as s:
        before = len(s.exec(select(ApiKey)).all())
    with pytest.raises(SystemExit, match="Compliance"):
        automation_keys.main([email])
    with Session(engine) as s:
        assert len(s.exec(select(ApiKey)).all()) == before
