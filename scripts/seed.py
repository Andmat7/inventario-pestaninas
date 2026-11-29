"""Loads stores, product sets and products from data/catalog.json; PINs are not seeded here (see daily_pins.py)

Usage: python scripts/seed.py --stage dev
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from models.product import Product  # noqa: E402
from models.product_set import ProductSet  # noqa: E402
from models.store import Store  # noqa: E402


class CatalogSeeder:
    def __init__(self, services):
        self.services = services

    def seed(self, catalog_path: Path) -> dict:
        catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        for store in catalog["stores"]:
            self.services.stores.save_store(Store.from_json(store))
        for product_set in catalog["product_sets"]:
            self.services.products.save_product_set(ProductSet.from_json(product_set))
        for product in catalog["products"]:
            self.services.products.save_product(Product.from_json(product))
        return {name: len(rows) for name, rows in catalog.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Carga el catálogo en DynamoDB")
    parser.add_argument("--stage", required=True, choices=["dev", "prod"])
    stage = parser.parse_args().stage
    os.environ.update({"STAGE": stage, "PHOTO_BUCKET": "", "TOKEN_SECRET": "not-used-by-seed"})
    from settings import Settings
    from storage.services import Services

    totals = CatalogSeeder(Services(Settings.from_environment())).seed(ROOT / "data" / "catalog.json")
    print(f"Catálogo cargado en {stage}: {totals}")


if __name__ == "__main__":
    main()
