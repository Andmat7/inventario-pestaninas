"""U-07, U-08 and U-14: PIN format, hash and the daily PIN generator"""
import pytest

from cascade import step
from errors import InvalidPinFormat
from security.pin import TRIVIAL_PINS, generate_daily_pins, hash_pin, validate_pin_format, verify_pin

STORE_IDS = ["danubio", "san_mateo", "soacha_centro", "soacha_parque", "terreros"]


@step("U-07")
def test_u07_validate_pin_format():
    assert validate_pin_format("4821") == "4821"
    for invalid_pin in ["482", "48a1", "48210", "", "4821\n", "٤٨٢١", 4821]:
        with pytest.raises(InvalidPinFormat):
            validate_pin_format(invalid_pin)


@step("U-08", "U-07")
def test_u08_hash_pin_and_verify_pin():
    pin_hash = hash_pin("4821")
    assert verify_pin("4821", pin_hash)
    assert not verify_pin("4822", pin_hash)
    assert "4821" not in pin_hash
    assert hash_pin("4821") != pin_hash, "each hash has its own salt"


@step("U-14", "U-07")
def test_u14_generate_daily_pins_gives_different_non_trivial_pins():
    for _ in range(200):
        pins = generate_daily_pins(STORE_IDS)
        assert sorted(pins) == sorted(STORE_IDS)
        assert len(set(pins.values())) == len(STORE_IDS)
        for pin in pins.values():
            assert validate_pin_format(pin) and pin not in TRIVIAL_PINS
