from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text
from sqlmodel import SQLModel, Session, create_engine, select

from app.config import settings

# Room for active requests, nested sessions and background jobs.
engine = create_engine(settings.database_url, echo=False, pool_size=settings.max_active_requests,
                       max_overflow=settings.max_active_requests + 10)

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
BASELINE_REVISION = "0001"
MIGRATION_LOCK_ID = 7_241_001


def alembic_config(target: Engine = engine) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.attributes["engine"] = target
    return config


@contextmanager
def _migration_lock(target: Engine) -> Iterator[None]:
    """One API instance migrates at a time (Postgres only)."""
    if target.dialect.name != "postgresql":
        yield
        return
    with target.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text("SELECT pg_advisory_lock(:id)"), {"id": MIGRATION_LOCK_ID})
        try:
            yield
        finally:
            connection.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": MIGRATION_LOCK_ID})


def run_migrations(target: Engine = engine) -> None:
    """Upgrade to head; databases predating Alembic are stamped first."""
    config = alembic_config(target)
    with _migration_lock(target):
        existing = inspect(target)
        if existing.has_table("user") and not existing.has_table("alembic_version"):
            command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")
    _require_current_schema(target)


def _require_current_schema(target: Engine) -> None:
    """Fail at startup, not mid-request, when the schema has drifted."""
    existing = inspect(target)
    missing = []
    for table in SQLModel.metadata.sorted_tables:
        columns = {c["name"] for c in existing.get_columns(table.name)} if existing.has_table(table.name) else set()
        missing += [f"{table.name}.{c.name}" for c in table.columns if c.name not in columns]
    if missing:
        raise RuntimeError(f"Database schema is behind the models; add a migration for: {', '.join(missing)}")


def init_db() -> None:
    import app.models  # noqa: F401  (registers every table)

    run_migrations()
    _upgrade_existing_data()


# Old free-text participant types → the four SRS institution types (§10.1).
_INSTITUTION_TYPE_ALIASES = {
    "commercial bank": "Commercial Bank",
    "bank": "Commercial Bank",
    "mobile money": "E-money Issuer",
    "e-money issuer": "E-money Issuer",
    "emi": "E-money Issuer",
    "microfinance": "MFI",
    "microfinance institution": "MFI",
    "mfi": "MFI",
    "sacco": "SACCO",
}


def _upgrade_integrations() -> None:
    """Integration rows from before data sources (REQ-INTG-001): a participant
    may now have several, so the unique index on participant_id becomes a
    plain one; and statuses take the SRS §9.1 words. Enum columns store
    member NAMES, so rows are rewritten in SQL before the ORM ever reads one
    (an old name would not load). Portable SQLite/Postgres; idempotent."""
    insp = inspect(engine)
    if not insp.has_table("integration"):
        return
    for index in insp.get_indexes("integration"):
        if index["name"] == "ix_integration_participant_id" and index.get("unique"):
            with engine.begin() as conn:
                conn.execute(text("DROP INDEX ix_integration_participant_id"))
                conn.execute(text("CREATE INDEX ix_integration_participant_id ON integration (participant_id)"))
    # Compare as text: on a database created fresh, the Postgres enum type
    # has no old labels, and `status = 'connected'` would be an invalid
    # enum literal rather than simply matching nothing.
    status = "CAST(status AS VARCHAR)"
    with engine.begin() as conn:
        # "Connected" said nothing about data received: Healthy only if a
        # transfer ever succeeded, otherwise Pending.
        conn.execute(text(f"UPDATE integration SET status = 'healthy' WHERE {status} = 'connected' AND last_submission_at IS NOT NULL"))
        conn.execute(text(f"UPDATE integration SET status = 'pending' WHERE {status} = 'connected'"))
        for old, new in (("degraded", "warning"), ("disconnected", "failed"), ("maintenance", "paused")):
            conn.execute(text(f"UPDATE integration SET status = '{new}' WHERE {status} = '{old}'"))
        # Pre-data-source rows have no expected schema linked; use the
        # participant's latest ingestion template (what uploads fell back to).
        if insp.has_table("ingestiontemplate"):
            conn.execute(text(
                "UPDATE integration SET template_id = (SELECT t.id FROM ingestiontemplate t"
                " WHERE t.participant_id = integration.participant_id ORDER BY t.version DESC, t.id DESC LIMIT 1)"
                " WHERE template_id IS NULL"
            ))


def _upgrade_compliance() -> None:
    """Rows from before the SRS compliance lifecycle (§9.2, §9.4). Enum
    columns store member NAMES and are compared as text: a Postgres enum
    type created fresh has no old labels. Portable SQLite/Postgres;
    idempotent (each statement only matches rows still in the old shape).

    - Incidents: the pre-SRS "In Progress" (in_progress) becomes Remediation
      In Progress when the incident has open remediation actions, otherwise
      Under Investigation. Runs before the ORM reads an incident.
    - Submissions recorded before Submission.status existed got the column
      default "Submitted"; their real state comes from result/review_status."""
    insp = inspect(engine)
    status = "CAST(status AS VARCHAR)"
    with engine.begin() as conn:
        if insp.has_table("issue"):
            if insp.has_table("remediationaction"):
                conn.execute(text(
                    f"UPDATE issue SET status = 'remediation_in_progress' WHERE {status} = 'in_progress' AND EXISTS "
                    "(SELECT 1 FROM remediationaction r WHERE r.incident_id = issue.id AND r.status = 'Open')"))
            conn.execute(text(f"UPDATE issue SET status = 'under_investigation' WHERE {status} = 'in_progress'"))
        if insp.has_table("submission"):
            legacy = f"{status} = 'Submitted' AND requirement_id IS NULL"
            result = "CAST(result AS VARCHAR)"
            conn.execute(text(f"UPDATE submission SET status = 'Validation Failed' WHERE {legacy} AND {result} = 'failed'"))
            conn.execute(text(f"UPDATE submission SET status = 'Approved' WHERE {legacy} AND {result} = 'passed' AND review_status = 'Approved'"))
            conn.execute(text(
                f"UPDATE submission SET rejection_reason = review_note WHERE {legacy} AND {result} = 'passed' "
                "AND review_status = 'Rejected' AND (rejection_reason IS NULL OR rejection_reason = '')"))
            conn.execute(text(f"UPDATE submission SET status = 'Rejected' WHERE {legacy} AND {result} = 'passed' AND review_status = 'Rejected'"))

    from app.models.issue import Issue
    from app.models.user import User

    with Session(engine) as session:
        for issue in session.exec(select(Issue).where((Issue.incident_date == None) | ((Issue.owner_id == None) & (Issue.assignee != "")))).all():  # noqa: E711
            if issue.incident_date is None and issue.created_at:
                issue.incident_date = issue.created_at.date()
            if issue.owner_id is None and issue.assignee:
                owner = session.exec(select(User).where((User.full_name == issue.assignee) | (User.email == issue.assignee))).first()
                if owner is not None:
                    issue.owner_id = owner.id
            session.add(issue)
        session.commit()


def _reencrypt_legacy_secrets(session: Session) -> None:
    from app.core import crypto
    from app.models.integration import Integration
    from app.models.user import User

    for user in session.exec(select(User).where(User.mfa_secret != None)).all():  # noqa: E711
        if crypto.is_legacy(user.mfa_secret):
            user.mfa_secret = crypto.encrypt(user.mfa_secret)
            session.add(user)

    for integration in session.exec(select(Integration)).all():
        for name in ("endpoint_url_encrypted", "credentials_encrypted"):
            stored = getattr(integration, name)
            plaintext = crypto.decrypt(stored) if crypto.is_legacy(stored) else ""
            if plaintext:
                setattr(integration, name, crypto.encrypt(plaintext))
                session.add(integration)


def _upgrade_existing_data() -> None:
    """Data fixes an older database needs. Every step is idempotent."""
    from app.models.enums import UserRole
    from app.models.participant import Participant
    from app.models.user import User

    _upgrade_integrations()
    _upgrade_compliance()
    with Session(engine) as session:
        # Participants no longer sign in.
        for user in session.exec(select(User).where(User.role == UserRole.participant, User.is_active == True)).all():  # noqa: E712
            user.is_active = False
            session.add(user)
        _reencrypt_legacy_secrets(session)
        for participant in session.exec(select(Participant)).all():
            canonical = _INSTITUTION_TYPE_ALIASES.get((participant.type or "").strip().lower())
            if canonical and participant.type != canonical:
                participant.type = canonical
                session.add(participant)
            if participant.registration_date is None and participant.created_at:
                participant.registration_date = participant.created_at.date()
                session.add(participant)
            if not participant.short_name:
                participant.short_name = participant.code
                session.add(participant)
            if not participant.is_active and participant.status == "Active":
                participant.status = "Inactive"
                session.add(participant)
        session.commit()


def get_session():
    with Session(engine) as session:
        yield session

