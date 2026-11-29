"""U-11 to U-13: session token signed with HMAC"""
from datetime import datetime, timedelta, timezone

import pytest

from cascade import step
from errors import InvalidToken, SessionExpired
from security.token import create_token, read_token

SECRET = "unit-test-secret"
NOW = datetime(2026, 11, 28, 15, 15, tzinfo=timezone.utc)
CLAIMS = {"store_id": "danubio", "photo_set_ids": ["pestaninas"], "expires_at": "2026-11-29T05:00:00Z"}


@step("U-11")
def test_u11_token_round_trip():
    token = create_token(CLAIMS, SECRET)
    assert read_token(token, SECRET, NOW) == CLAIMS


@step("U-12", "U-11")
def test_u12_expired_token():
    token = create_token(CLAIMS, SECRET)
    with pytest.raises(SessionExpired):
        read_token(token, SECRET, datetime(2026, 11, 29, 5, 0, tzinfo=timezone.utc))
    assert read_token(token, SECRET, datetime(2026, 11, 29, 5, 0, tzinfo=timezone.utc) - timedelta(seconds=1))


@step("U-13", "U-11")
def test_u13_tampered_or_foreign_token():
    token = create_token(CLAIMS, SECRET)
    payload, signature = token.split(".")
    other_store = create_token({**CLAIMS, "store_id": "terreros"}, SECRET).split(".")[0]
    for bad_token in [f"{other_store}.{signature}", f"{payload}.{signature[:-2]}xx", payload, "", create_token(CLAIMS, "other-secret")]:
        with pytest.raises(InvalidToken):
            read_token(bad_token, SECRET, NOW)
