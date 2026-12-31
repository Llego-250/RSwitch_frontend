import secrets

from app.core.security import hash_api_key
from app.models.admin import ApiKey
from app.models.user import User


def new_key(name: str, scopes: list[str], owner: User) -> tuple[ApiKey, str]:
    """The row to store and the plaintext, which is never stored."""
    plaintext = "rdip_" + secrets.token_urlsafe(32)
    return ApiKey(name=name, prefix=plaintext[:9], key_hash=hash_api_key(plaintext), user_id=owner.id, scopes=scopes), plaintext
