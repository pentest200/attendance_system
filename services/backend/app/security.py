import hashlib
import json
import secrets

from .config import SECRET_KEY


def sign_token(raw: str) -> str:
    digest = hashlib.sha256(f"{raw}:{SECRET_KEY}".encode("utf-8")).hexdigest()
    return f"{raw}.{digest[:16]}"


def verify_token(token: str) -> bool:
    try:
        raw, signature = token.split(".", 1)
    except ValueError:
        return False
    expected = hashlib.sha256(f"{raw}:{SECRET_KEY}".encode("utf-8")).hexdigest()
    return signature == expected[:16]


def generate_session_token() -> str:
    return sign_token(secrets.token_urlsafe(16))


def serialize_json(value: object) -> str:
    return json.dumps(value, separators=(",", ":"))
