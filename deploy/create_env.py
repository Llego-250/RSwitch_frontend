"""Write a production .env with fresh secrets: python deploy/create_env.py rdip.example.rw"""

import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "deploy" / "production.env.example"
SECRETS = ("BOOTSTRAP_ADMIN_PASSWORD", "POSTGRES_PASSWORD", "N8N_DB_PASSWORD", "JWT_SECRET", "ENCRYPTION_KEY",
           "WEBHOOK_SECRET", "N8N_ENCRYPTION_KEY", "BACKUP_PASSPHRASE")


def _secret(name: str) -> str:
    if name == "BOOTSTRAP_ADMIN_PASSWORD":
        return f"{secrets.token_urlsafe(18)}-Aa1!"
    return secrets.token_urlsafe(48)


def create(target: Path, host: str) -> None:
    values = {name: _secret(name) for name in SECRETS} | {"RDIP_HOST": host, "APP_BASE_URL": f"https://{host}"}
    lines = [f"{name}={values[name]}" if (name := line.split("=", 1)[0]) in values else line
             for line in TEMPLATE.read_text(encoding="utf-8").splitlines()]
    try:
        with target.open("x", encoding="utf-8", newline="\n") as file:
            target.chmod(0o600)
            file.write("\n".join(lines) + "\n")
    except FileExistsError:
        raise SystemExit(f"{target} already exists; it was not changed.") from None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python deploy/create_env.py <host name>")
    create(ROOT / ".env", sys.argv[1])
    print("Wrote .env. Move ENCRYPTION_KEY and BACKUP_PASSPHRASE to the password vault as well.")
