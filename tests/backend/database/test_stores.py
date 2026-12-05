"""D-01 to D-06: stores, their daily PIN and the failed attempts that lock them"""
from datetime import datetime, timezone

import pytest

from cascade import step
from errors import StoreNotFound
from models.store_pin import LOCK_DURATION, StorePin, pin_expires_at
from security.pin import hash_pin

pytestmark = pytest.mark.usefixtures("clean_data")

NOW = datetime(2026, 11, 28, 15, 15, tzinfo=timezone.utc)
STORE_ID = "danubio"


def record_failures(services, times: int) -> None:
    for _ in range(times):
        services.stores.update_attempts(services.stores.get_pin(STORE_ID).with_failure(NOW))


@step("D-01")
def test_d01_get_store_by_id(services):
    assert services.stores.get_store("danubio").name == "Danubio"
    with pytest.raises(StoreNotFound):
        services.stores.get_store("bosa")


@step("D-02")
def test_d02_list_stores_sorted_by_name(services):
    names = [store.name for store in services.stores.list_stores()]
    assert names == ["Danubio", "San Mateo", "Soacha Centro", "Soacha Parque", "Terreros"]


@step("D-03")
def test_d03_save_pin_keeps_hash_and_expiry(services):
    expires_at = pin_expires_at(NOW)
    services.stores.save_pin(StorePin("terreros", hash_pin("2468"), expires_at))
    saved = services.stores.get_pin("terreros")
    assert saved.pin_hash != "2468"
    assert saved.pin_hash.startswith("pbkdf2$")
    assert saved.expires_at == expires_at


@step("D-04", "D-03")
def test_d04_failures_count_and_fifth_locks(services):
    record_failures(services, 1)
    assert services.stores.get_pin(STORE_ID).failed_attempts == 1
    record_failures(services, 3)
    assert not services.stores.get_pin(STORE_ID).is_locked(NOW)
    record_failures(services, 1)
    assert services.stores.get_pin(STORE_ID).locked_until == NOW + LOCK_DURATION


@step("D-05", "D-04")
def test_d05_correct_login_resets_failures(services):
    record_failures(services, 2)
    services.stores.update_attempts(services.stores.get_pin(STORE_ID).with_success())
    assert services.stores.get_pin(STORE_ID).failed_attempts == 0


@step("D-06", "D-04")
def test_d06_new_daily_pin_clears_attempts_and_lock(services):
    record_failures(services, 5)
    services.stores.save_pin(StorePin(STORE_ID, hash_pin("2468"), pin_expires_at(NOW)))
    fresh = services.stores.get_pin(STORE_ID)
    assert fresh.failed_attempts == 0
    assert not fresh.is_locked(NOW)
