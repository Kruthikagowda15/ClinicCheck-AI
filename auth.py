"""Authentication helpers for the CLINCHECK AI academic prototype."""
import base64, hashlib, hmac, os, re

ITERATIONS = 310_000

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"

def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, rounds, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256": return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(rounds))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

def valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email.strip()))

def password_issue(password: str):
    if len(password) < 10: return "Use at least 10 characters."
    if not re.search(r"[A-Z]", password): return "Add at least one uppercase letter."
    if not re.search(r"[a-z]", password): return "Add at least one lowercase letter."
    if not re.search(r"[0-9]", password): return "Add at least one number."
    if not re.search(r"[^A-Za-z0-9]", password): return "Add at least one special character."
    return None
