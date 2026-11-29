"""U-09, U-10 and U-19: when a PIN ends, and how failed attempts lock a store"""
from datetime import datetime, timedelta, timezone

from cascade import step
from models.store_pin import LOCK_DURATION, StorePin, pin_expires_at

NOW = datetime(2026, 11, 28, 15, 15, tzinfo=timezone.utc)


def store_pin(expires_at: datetime = NOW + timedelta(hours=8)) -> StorePin:
    return StorePin("danubio", "pbkdf2$00$00", expires_at)


@step("U-09")
def test_u09_pin_expires_exactly_at_its_time():
    pin = store_pin(expires_at=NOW)
    assert not pin.is_expired(NOW - timedelta(seconds=1))
    assert pin.is_expired(NOW)
    assert pin.is_expired(NOW + timedelta(seconds=1))


@step("U-10")
def test_u10_fifth_failure_locks_for_15_minutes():
    pin = store_pin()
    for expected_left in [4, 3, 2, 1]:
        pin = pin.with_failure(NOW)
        assert pin.attempts_left == expected_left
        assert not pin.is_locked(NOW)
    pin = pin.with_failure(NOW)
    assert pin.locked_until == NOW + LOCK_DURATION
    assert pin.is_locked(NOW + timedelta(minutes=14, seconds=59))
    assert not pin.is_locked(NOW + LOCK_DURATION)
    assert pin.with_success().attempts_left == 5


@step("U-19", "U-09")
def test_u19_pin_ends_at_next_midnight_in_colombia():
    morning_in_bogota = datetime(2026, 11, 28, 15, 15, tzinfo=timezone.utc)  # 10:15 in Colombia
    assert pin_expires_at(morning_in_bogota) == datetime(2026, 11, 29, 5, 0, tzinfo=timezone.utc)
    late_night_in_bogota = datetime(2026, 11, 29, 4, 30, tzinfo=timezone.utc)  # 23:30 of the 28th in Colombia
    assert pin_expires_at(late_night_in_bogota) == datetime(2026, 11, 29, 5, 0, tzinfo=timezone.utc)
