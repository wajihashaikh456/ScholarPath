from datetime import UTC, datetime, timedelta
import hashlib
import hmac
import re
import secrets
import uuid

import jwt

from .config import setting
from .storage import create_user, find_user, user_exists


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = encoded.split("$", 2)
        if algorithm != "scrypt":
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def _secret() -> str:
    secret = setting("JWT_SECRET")
    if len(secret) < 32:
        raise RuntimeError("Set JWT_SECRET to a random value of at least 32 characters")
    return secret


def register(email: str, password: str) -> dict:
    normalized = email.strip().casefold()
    if not EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Enter a valid email address")
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Password must be 12 to 128 characters")
    student_id = str(uuid.uuid4())
    create_user(student_id, normalized, hash_password(password))
    return issue_token(student_id, normalized)


def login(email: str, password: str) -> dict:
    user = find_user(email.strip().casefold())
    if not user or not verify_password(password, user["password_hash"]):
        raise ValueError("Email or password is incorrect")
    return issue_token(user["student_id"], user["email"])


def issue_token(student_id: str, email: str) -> dict:
    now = datetime.now(UTC)
    token = jwt.encode({"sub": student_id, "email": email, "iat": now, "exp": now + timedelta(hours=24)}, _secret(), algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": 86400}


def decode_token(token: str) -> str:
    payload = jwt.decode(token, _secret(), algorithms=["HS256"])
    student_id = payload.get("sub")
    if not student_id or len(student_id) > 128:
        raise jwt.InvalidTokenError("Invalid subject")
    if not user_exists(student_id):
        raise jwt.InvalidTokenError("Account no longer exists")
    return student_id


def authentication_required() -> bool:
    return setting("APP_ENV", "development").casefold() == "production"
