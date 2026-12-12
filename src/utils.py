"""Validation and code generation for short links."""

import ipaddress
import re
import secrets
import string
from urllib.parse import urlsplit

ALPHABET = string.ascii_letters + string.digits
CODE_PATTERN = re.compile(r"^[A-Za-z0-9]{1,32}$")
RESERVED_CODES = {"shorten"}


def generate_code(length: int = 7) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def valid_code(value: object) -> bool:
    return isinstance(value, str) and bool(CODE_PATTERN.fullmatch(value)) and value.lower() not in RESERVED_CODES


def valid_url(value: object) -> bool:
    if not isinstance(value, str) or not value or len(value) > 2048:
        return False
    if any(ord(char) <= 32 or ord(char) == 127 or char == "\\" for char in value):
        return False
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            return False
        if parsed.username is not None or parsed.password is not None or not parsed.hostname:
            return False
        host = parsed.hostname
        if any(ord(char) > 127 for char in host):
            return False
        if ":" in host:
            ipaddress.IPv6Address(host)
        elif not re.fullmatch(r"[A-Za-z0-9.-]+", host) or ".." in host or host.startswith(".") or host.endswith("."):
            return False
        _ = parsed.port
        return True
    except ValueError:
        return False
