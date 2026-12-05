"""Local stand-in for AWS: moto (fake DynamoDB + S3) in this process, the env vars the API reads, and the test seed"""
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

# Fake PINs that only exist locally; San Mateo keeps yesterday's PIN so "pin_expired" can be tried
TEST_PINS = {"danubio": "4821", "soacha_parque": "3917", "soacha_centro": "6054", "terreros": "7289", "san_mateo": "5136"}
EXPIRED_PIN_STORES = {"san_mateo"}
PHOTO_BUCKET = "difer-local-photos"


class LocalEnvironment:
    def __init__(self, moto_port: int = 5000, web_port: int = 8000):
        self.moto_url = f"http://127.0.0.1:{moto_port}"
        self.web_url = f"http://127.0.0.1:{web_port}"
        self.moto_port = moto_port
        self.moto_server = None

    def start(self) -> "LocalEnvironment":
        from moto.server import ThreadedMotoServer

        # moto logs every request; only real problems are worth showing
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        self.configure()
        self.moto_server = ThreadedMotoServer(port=self.moto_port, verbose=False)
        self.moto_server.start()
        self.reset()
        return self

    # Points boto3 at moto before any client exists, so nothing here can ever reach the real AWS account
    def configure(self) -> None:
        os.environ.update({
            "STAGE": "local", "PHOTO_BUCKET": PHOTO_BUCKET, "TOKEN_SECRET": "local-secret-not-for-aws",
            "AWS_ENDPOINT_URL": self.moto_url, "AWS_ACCESS_KEY_ID": "local", "AWS_SECRET_ACCESS_KEY": "local",
            "AWS_DEFAULT_REGION": "us-east-1", "UPLOAD_URL": f"{self.web_url}/s3/{PHOTO_BUCKET}",
        })
        os.environ.pop("AWS_PROFILE", None)

    def reset(self) -> None:
        """Empty tables and bucket, then the catalog and the test PINs again: every run starts clean"""
        import boto3
        import requests

        from seed import CatalogSeeder

        requests.post(f"{self.moto_url}/moto-api/reset", timeout=10)
        services = self.services()
        services.tables.create_all()
        boto3.client("s3").create_bucket(Bucket=PHOTO_BUCKET)
        CatalogSeeder(services).seed(ROOT / "data" / "catalog.json")
        self._save_test_pins(services)

    def load_production_snapshot(self) -> dict:
        """Replaces the test catalog with the prod copy from production_snapshot.py; the test PINs stay"""
        from production_snapshot import ProductionSnapshot

        return ProductionSnapshot().restore("local", PHOTO_BUCKET)

    def services(self):
        from settings import Settings
        from storage.services import Services

        return Services(Settings.from_environment())

    def stop(self) -> None:
        if self.moto_server:
            self.moto_server.stop()

    def _save_test_pins(self, services) -> None:
        from models.store_pin import StorePin, pin_expires_at
        from security.pin import hash_pin

        now = datetime.now(timezone.utc)
        for store_id, pin in TEST_PINS.items():
            expires_at = now - timedelta(hours=1) if store_id in EXPIRED_PIN_STORES else pin_expires_at(now)
            services.stores.save_pin(StorePin(store_id, hash_pin(pin), expires_at))
