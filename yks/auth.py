"""Şifre işlemleri ve kullanıcı adı doğrulama (yalnızca standart kütüphane)."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

ITERATIONS = 200_000
USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,30}$")

_TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def normalize_username(username: str) -> str:
    return (username or "").strip().translate(_TR_MAP).lower()


def validate_username(username: str) -> str | None:
    if not USERNAME_RE.match(username):
        return "Kullanıcı adı 3-30 karakter olmalı; sadece harf, rakam, nokta, tire ve alt çizgi kullanılabilir."
    return None


def validate_password(password: str) -> str | None:
    if len(password or "") < 6:
        return "Şifre en az 6 karakter olmalı."
    return None


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, AttributeError):
        return False


def check_plain_secret(given: str, expected: str) -> bool:
    """Öğretmen şifresi / kayıt kodu gibi secrets.toml'daki düz değerler için."""
    return bool(expected) and hmac.compare_digest((given or "").encode(), expected.encode())


def normalize_publisher(name: str) -> str:
    """Aynı yayının farklı yazımlarını birleştirmek için boşlukları toparlar."""
    return " ".join((name or "").split())
