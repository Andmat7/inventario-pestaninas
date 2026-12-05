"""Store PINs: format check, salted hash (the PIN itself is never stored) and the daily PIN generator"""
import hashlib
import hmac
import re
import secrets

from errors import InvalidPinFormat

PIN_PATTERN = re.compile(r"[0-9]{4}")
HASH_ITERATIONS = 120_000
# Easy to guess, so they are never handed out
TRIVIAL_PINS = {"0000", "1111", "2222", "3333", "4444", "5555", "6666", "7777", "8888", "9999", "1234", "4321", "0123", "9876"}


def validate_pin_format(pin: str) -> str:
    if not isinstance(pin, str) or not PIN_PATTERN.fullmatch(pin):
        raise InvalidPinFormat()
    return pin


def hash_pin(pin: str) -> str:
    salt = secrets.token_hex(16)
    return f"pbkdf2${salt}${_derive(pin, salt)}"


def verify_pin(pin: str, pin_hash: str) -> bool:
    _, salt, expected = pin_hash.split("$")
    return hmac.compare_digest(_derive(pin, salt), expected)


def generate_daily_pins(store_ids: list[str]) -> dict[str, str]:
    """One different, non-trivial PIN per store"""
    pins: dict[str, str] = {}
    while len(pins) < len(store_ids):
        candidate = f"{secrets.randbelow(10_000):04d}"
        if candidate not in TRIVIAL_PINS and candidate not in pins.values():
            pins[store_ids[len(pins)]] = candidate
    return pins


def _derive(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), HASH_ITERATIONS).hex()
