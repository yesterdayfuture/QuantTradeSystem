import hashlib
import hmac
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from typing import Optional

from app.core.config import get_settings


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    return hmac.compare_digest(hash_password(password), password_hash)


def create_token(user_id: int) -> str:
    payload = f"{user_id}:{int(time.time())}"
    signature = hmac.new(get_settings().secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return urlsafe_b64encode(f"{payload}:{signature}".encode("utf-8")).decode("utf-8")


def read_token(token: str) -> Optional[int]:
    try:
        decoded = urlsafe_b64decode(token.encode("utf-8")).decode("utf-8")
        user_id, issued_at, signature = decoded.split(":", 2)
        payload = f"{user_id}:{issued_at}"
        expected = hmac.new(get_settings().secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        return int(user_id)
    except Exception:
        return None
