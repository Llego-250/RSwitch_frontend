"""Create or replace the n8n keys: python -m app.automation_keys <compliance user's email>"""

import sys

from sqlmodel import Session, select

from app.core.security import find_user_by_email
from app.db import engine
from app.models.admin import ApiKey
from app.models.enums import UserRole
from app.services import audit
from app.services.api_keys import new_key

KEYS = {"RDIP_COMPLIANCE_KEY": "compliance:read", "RDIP_REPORTS_KEY": "reports:generate", "RDIP_AUDIT_KEY": "audit:verify"}


def main(arguments: list[str]) -> None:
    if len(arguments) != 1:
        raise SystemExit("Usage: python -m app.automation_keys <compliance user's email>")
    with Session(engine) as session:
        owner = find_user_by_email(session, arguments[0])
        if owner is None or not owner.is_active or owner.role != UserRole.compliance:
            raise SystemExit("Name an active Compliance user; the keys act with that user's access.")
        created = {variable: new_key(f"n8n {scope}", [scope], owner) for variable, scope in KEYS.items()}
        names = [key.name for key, _ in created.values()]
        for old in session.exec(select(ApiKey).where(ApiKey.name.in_(names), ApiKey.is_active == True)).all():  # noqa: E712
            old.is_active = False
            session.add(old)
        session.add_all(key for key, _ in created.values())
        session.commit()
        for name in names:
            audit.record(session, "API_KEY_CREATE", f"{name} (created on the server)", owner)
    for variable, (_, plaintext) in created.items():
        print(f"{variable}={plaintext}")


if __name__ == "__main__":
    main(sys.argv[1:])
