"""Creates today's PIN for every store (valid until midnight in Colombia) and prints the text to send them

Usage: python scripts/daily_pins.py --stage dev      (or prod; "local" talks to a running local_server.py)
"""
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from models.store_pin import COLOMBIA, StorePin, pin_expires_at  # noqa: E402
from security.pin import generate_daily_pins, hash_pin  # noqa: E402


class DailyPins:
    def __init__(self, services):
        self.services = services

    def create(self, now: datetime) -> dict[str, str]:
        """Saves only the hashes and answers {store name: PIN} to send; yesterday's PINs stop working at once"""
        stores = self.services.stores.list_stores()
        pins = generate_daily_pins([store.id for store in stores])
        for store in stores:
            self.services.stores.save_pin(StorePin(store.id, hash_pin(pins[store.id]), pin_expires_at(now)))
        return {store.name: pins[store.id] for store in stores}

    @staticmethod
    def message(pins_by_store: dict[str, str], now: datetime) -> str:
        day = now.astimezone(COLOMBIA).strftime("%d/%m/%Y")
        lines = [f"• {store_name}: *{pin}*" for store_name, pin in pins_by_store.items()]
        return f"🔐 *PIN de hoy* ({day})\n" + "\n".join(lines) + "\n\nSirve hasta la medianoche."


def main() -> None:
    parser = argparse.ArgumentParser(description="Crea el PIN del día de cada tienda")
    parser.add_argument("--stage", required=True, choices=["local", "dev", "prod"])
    stage = parser.parse_args().stage
    if stage == "local":
        from local_environment import LocalEnvironment
        LocalEnvironment().configure()
    else:
        os.environ.update({"STAGE": stage, "PHOTO_BUCKET": "", "TOKEN_SECRET": "not-used-by-pins"})
    from settings import Settings
    from storage.services import Services

    now = datetime.now(timezone.utc)
    pins = DailyPins(Services(Settings.from_environment())).create(now)
    print(DailyPins.message(pins, now))


if __name__ == "__main__":
    main()
