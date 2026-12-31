"""Pure hashing rules of the tamper-evident audit log (SRS §17.6.4)."""

import hashlib
import json
from collections.abc import Mapping
from datetime import datetime
from typing import Any

GENESIS_HASH = "0" * 64
HASHED_FIELDS = (
    "timestamp", "actor_email", "actor_name", "actor_role", "action", "resource", "ip_address", "user_agent", "status",
)


def event_digest(event: Mapping[str, Any], prev_hash: str) -> str:
    payload = {name: event[name] for name in HASHED_FIELDS}
    if isinstance(payload["timestamp"], datetime):
        payload["timestamp"] = payload["timestamp"].isoformat(timespec="microseconds")
    payload["prev_hash"] = prev_hash
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode()).hexdigest()
