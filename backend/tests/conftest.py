"""pytest bootstrap: every test module expects a seeded database, so point
the app at a throwaway SQLite file and run the demo seed once per session,
before any test module imports the app. An explicit DATABASE_URL in the
environment is respected (e.g. CI against Postgres)."""

import os
import tempfile

if "DATABASE_URL" not in os.environ:
    _tmp = tempfile.mkdtemp(prefix="rdip-tests-")
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/rdip.db"
    os.environ.setdefault("STORAGE_BACKEND", "local")
    os.environ.setdefault("LOCAL_STORAGE_DIR", f"{_tmp}/storage")
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("JWT_SECRET", "test-only-secret-not-for-production-0123456789")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("RDIP_ENABLE_EXTENDED_MODULES", "true")

# Parallel runs hand each worker a copy of one seeded database.
if os.environ.get("RDIP_TEST_DB_SEEDED") != "1":
    from app import seed_demo  # noqa: E402

    seed_demo.main()
