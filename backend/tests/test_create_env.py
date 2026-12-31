"""deploy/create_env.py fills in the secrets of a production .env."""

import importlib.util
from pathlib import Path

import pytest
from sqlmodel import Session

from app.core.security import password_policy, password_problems
from app.db import engine

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("create_env", ROOT / "deploy" / "create_env.py")


def script():
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def values(path: Path) -> dict:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    return dict(line.split("=", 1) for line in lines)


def test_every_secret_is_filled_in_with_a_different_value(tmp_path):
    target = tmp_path / ".env"
    module = script()
    module.create(target, host="rdip.example.org")
    env = values(target)
    secrets = [env[name] for name in module.SECRETS]
    assert all(len(value) >= 24 for value in secrets) and len(set(secrets)) == len(secrets)
    assert env["RDIP_HOST"] == "rdip.example.org" and env["APP_BASE_URL"] == "https://rdip.example.org"


def test_the_first_password_meets_the_policy(tmp_path):
    target = tmp_path / ".env"
    script().create(target, host="rdip.example.org")
    with Session(engine) as session:
        assert not password_problems(values(target)["BOOTSTRAP_ADMIN_PASSWORD"], password_policy(session))


def test_an_existing_file_is_never_replaced(tmp_path):
    target = tmp_path / ".env"
    target.write_text("KEEP=1", encoding="utf-8")
    with pytest.raises(SystemExit):
        script().create(target, host="rdip.example.org")
    assert target.read_text(encoding="utf-8") == "KEEP=1"
