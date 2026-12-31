"""Production start-up rules, readiness and secrets at rest."""

import socket
import time

import pyotp
import pytest
from pydantic import ValidationError
from sqlmodel import Session, SQLModel, create_engine, select

from tests.pipeline_support import client

from app import main, seed_demo, storage
from app.config import Settings, settings
from app.core import crypto, ratelimit
from app.core.security import create_access_token, hash_password, verify_password
from app.db import _reencrypt_legacy_secrets, engine
from app.models.user import User

STRONG = "s" * 40
PRODUCTION = {
    "app_env": "production", "jwt_secret": STRONG, "encryption_key": "e" * 40,
    "storage_backend": "minio", "minio_access_key": "rdip-prod", "minio_secret_key": "m" * 40,
}


def production(**overrides) -> Settings:
    return Settings(_env_file=None, **{**PRODUCTION, **overrides})


@pytest.fixture
def empty_database(monkeypatch):
    database = create_engine("sqlite://")
    SQLModel.metadata.create_all(database)
    monkeypatch.setattr(main, "engine", database)
    return database


def only_user(database) -> User:
    with Session(database) as s:
        return s.exec(select(User)).one()


def new_user(email: str, **fields) -> None:
    with Session(engine) as s:
        s.add(User(email=email, hashed_password=hash_password("Correct-Horse-42!"), **fields))
        s.commit()


def stored(email: str) -> User:
    with Session(engine) as s:
        return s.exec(select(User).where(User.email == email)).one()


@pytest.mark.parametrize("overrides", [
    {"encryption_key": ""},
    {"encryption_key": STRONG},
    {"minio_secret_key": "rdip-secret"},
])
def test_production_refuses_sample_or_shared_secrets(overrides):
    assert production().is_production
    with pytest.raises(ValidationError):
        production(**overrides)


def test_environment_is_production_unless_development_is_chosen(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    without_env = {k: v for k, v in PRODUCTION.items() if k != "app_env"}
    assert Settings(_env_file=None, **without_env).is_production
    assert production(app_env=" Production ").is_production
    assert not production(app_env="development").is_production
    with pytest.raises(ValidationError):
        production(app_env="prod")


def test_readiness_counts_towards_the_rate_limit():
    assert "/health/ready" not in ratelimit.EXEMPT_PATHS


def test_storage_check_gives_up_quickly(monkeypatch):
    with socket.create_server(("127.0.0.1", 0)) as silent:
        endpoint = f"127.0.0.1:{silent.getsockname()[1]}"
        monkeypatch.setattr(storage, "_probe", storage.minio_client(endpoint, timeout=0.3, retries=False))
        started = time.perf_counter()
        with pytest.raises(Exception):
            storage.check_storage()
        assert time.perf_counter() - started < 3


def test_production_needs_a_password_for_the_first_administrator(monkeypatch, empty_database):
    monkeypatch.setattr(settings, "app_env", "production")
    for weak in ("", "short", seed_demo.DEMO_PASSWORD):
        monkeypatch.setattr(settings, "bootstrap_admin_password", weak)
        with pytest.raises(RuntimeError, match="BOOTSTRAP_ADMIN_PASSWORD"):
            main._seed_admin()


def test_first_administrator_comes_from_the_environment(monkeypatch, empty_database):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "bootstrap_admin_email", "Ops@RSwitch.rw")
    monkeypatch.setattr(settings, "bootstrap_admin_password", "Chosen-By-Rswitch-1!")
    main._seed_admin()
    main._seed_admin()
    admin = only_user(empty_database)
    assert admin.email == "ops@rswitch.rw" and verify_password("Chosen-By-Rswitch-1!", admin.hashed_password)


def test_demo_data_is_refused_in_production(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(SystemExit, match="production"):
        seed_demo.main()


def test_readiness_checks_the_database_and_the_file_store(monkeypatch):
    ready = client().get("/health/ready")
    assert (ready.status_code, ready.json()) == (200, {"status": "ready", "checks": {"database": "ok", "storage": "ok"}})

    def down():
        raise OSError("connection refused to 10.0.0.5")

    monkeypatch.setattr(main, "check_storage", down)
    broken = client().get("/health/ready")
    assert broken.status_code == 503
    assert broken.json() == {"status": "unavailable", "checks": {"database": "ok", "storage": "failed"}}


def test_mfa_secret_is_encrypted_at_rest():
    email = "mfa.atrest@example.org"
    new_user(email)
    headers = {"Authorization": f"Bearer {create_access_token(email)}"}
    secret = client().post("/auth/mfa/setup", headers=headers).json()["secret"]
    assert secret not in stored(email).mfa_secret and crypto.decrypt(stored(email).mfa_secret) == secret
    enabled = client().post("/auth/mfa/enable", headers=headers, json={"code": pyotp.TOTP(secret).now()})
    assert enabled.status_code == 200, enabled.text
    login = client().post("/auth/login", json={"email": email, "password": "Correct-Horse-42!"}).json()
    code = {"mfa_token": login["mfa_token"], "code": pyotp.TOTP(secret).now()}
    assert client().post("/auth/mfa/verify", json=code).status_code == 200


def test_unreadable_mfa_secret_never_accepts_a_code():
    email = "mfa.unreadable@example.org"
    new_user(email, mfa_secret=crypto.PREFIX + "broken", mfa_enabled=True)
    login = client().post("/auth/login", json={"email": email, "password": "Correct-Horse-42!"}).json()
    r = client().post("/auth/mfa/verify", json={"mfa_token": login["mfa_token"], "code": pyotp.TOTP("").now()})
    assert r.status_code == 401


def test_older_mfa_secrets_are_encrypted_at_startup():
    email, secret = "mfa.legacy@example.org", pyotp.random_base32()
    new_user(email, mfa_secret=secret, mfa_enabled=True)
    with Session(engine) as s:
        _reencrypt_legacy_secrets(s)
        s.commit()
    sealed = stored(email).mfa_secret
    assert sealed.startswith(crypto.PREFIX) and crypto.decrypt(sealed) == secret
