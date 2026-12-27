"""Alembic: upgrade, downgrade, adoption of existing databases and drift."""

import os
from datetime import datetime
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlmodel import Session, SQLModel

import app.models  # noqa: F401
from app import db
from app.services import audit

HEAD = "0004"


@pytest.fixture
def fresh_engine(tmp_path):
    """An empty database of the kind the suite runs on."""
    url = make_url(os.environ["DATABASE_URL"])
    if url.get_backend_name() != "postgresql":
        engine = create_engine(f"sqlite:///{tmp_path.as_posix()}/fresh.db")
        yield engine
        engine.dispose()
        return
    name = f"rdip_migrations_{uuid4().hex[:8]}"
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    engine = create_engine(url.set(database=name))
    yield engine
    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name}"))
    admin.dispose()


def revision(engine) -> str | None:
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def columns(engine, table: str) -> set[str]:
    return {c["name"] for c in inspect(engine).get_columns(table)}


def blank(column_type) -> object:
    """A valid filler for a required column of the baseline schema."""
    kind = str(column_type).upper()
    if "BOOL" in kind:
        return False
    if "INT" in kind:
        return 0
    if "JSON" in kind:
        return "[]"
    return datetime(2025, 1, 1) if "TIME" in kind else ""


def seed_baseline(engine) -> None:
    command.upgrade(db.alembic_config(engine), db.BASELINE_REVISION)
    required = {c["name"]: blank(c["type"]) for c in inspect(engine).get_columns("user")
                if not c["nullable"] and c["name"] != "id"}
    names = ", ".join(required)
    insert = text(f'INSERT INTO "user" ({names}) VALUES ({", ".join(f":{n}" for n in required)})')
    with engine.begin() as connection:
        for name in ("compliance", "business", "board", "technical"):
            connection.execute(insert, {**required, "email": f"{name}@old.rw", "role": name})
        for day in (1, 2, 3):
            connection.execute(text(
                "INSERT INTO auditevent (timestamp, actor_email, actor_name, actor_role, action, resource, ip_address, "
                "user_agent, status) VALUES (:at, 'a@old.rw', 'A', 'Business', 'LOGIN', '', '', '', 'SUCCESS')"),
                {"at": datetime(2025, 1, day, 8, 30, 0, 125)})


def roles(engine) -> list[str]:
    with engine.connect() as connection:
        return list(connection.execute(text('SELECT CAST(role AS VARCHAR) FROM "user" ORDER BY id')).scalars())


def test_migrated_schema_matches_the_models(fresh_engine):
    db.run_migrations(fresh_engine)
    assert revision(fresh_engine) == HEAD
    with fresh_engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), SQLModel.metadata) == []


def test_upgrade_converts_roles_and_seals_existing_events(fresh_engine):
    seed_baseline(fresh_engine)
    command.upgrade(db.alembic_config(fresh_engine), "head")
    assert roles(fresh_engine) == ["compliance", "management", "management", "technical"]
    with Session(fresh_engine) as session:
        result = audit.verify_chain(session)
    assert result["valid"] and result["events_checked"] == 3


def test_downgrade_and_upgrade_again(fresh_engine):
    seed_baseline(fresh_engine)
    config = db.alembic_config(fresh_engine)
    command.upgrade(config, "head")
    command.downgrade(config, db.BASELINE_REVISION)
    assert roles(fresh_engine) == ["compliance", "business", "business", "technical"]
    assert not {"prev_hash", "event_hash"} & columns(fresh_engine, "auditevent")
    assert "scopes" not in columns(fresh_engine, "apikey")
    command.upgrade(config, "head")
    assert roles(fresh_engine)[1] == "management"
    command.downgrade(config, "base")
    assert inspect(fresh_engine).get_table_names() == ["alembic_version"]


def test_database_from_before_alembic_is_adopted(fresh_engine):
    seed_baseline(fresh_engine)
    with fresh_engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
    db.run_migrations(fresh_engine)
    assert revision(fresh_engine) == HEAD and roles(fresh_engine)[1] == "management"


def test_schema_behind_the_models_stops_startup(fresh_engine):
    db.run_migrations(fresh_engine)
    with fresh_engine.begin() as connection:
        connection.execute(text("ALTER TABLE apikey DROP COLUMN scopes"))
    with pytest.raises(RuntimeError, match="apikey.scopes"):
        db.run_migrations(fresh_engine)
