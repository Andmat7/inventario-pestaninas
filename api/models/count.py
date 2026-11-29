"""A store's count of one product set on one day; units with a printed barcode and without one are kept apart"""
import re
from dataclasses import dataclass

from errors import InvalidCount

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Expected stock is zero for every product until there is a real source for it
EXPECTED_UNITS = 0


@dataclass(frozen=True)
class CountItem:
    product_id: str
    labeled: int
    unlabeled: int

    def __post_init__(self):
        for units in (self.labeled, self.unlabeled):
            if not isinstance(units, int) or isinstance(units, bool) or units < 0:
                raise InvalidCount("Las unidades deben ser números enteros desde 0")

    @property
    def units(self) -> int:
        return self.labeled + self.unlabeled

    @classmethod
    def from_json(cls, data: dict) -> "CountItem":
        return cls(str(data["product_id"]), data.get("labeled", 0), data.get("unlabeled", 0))

    def to_json(self) -> dict:
        return {"product_id": self.product_id, "labeled": self.labeled, "unlabeled": self.unlabeled,
                "expected": EXPECTED_UNITS, "difference": self.units - EXPECTED_UNITS}


@dataclass(frozen=True)
class Count:
    store_id: str
    set_id: str
    date: str
    items: tuple[CountItem, ...]
    saved_at: str

    def __post_init__(self):
        if not DATE_PATTERN.fullmatch(self.date):
            raise InvalidCount("La fecha debe ser AAAA-MM-DD")

    @property
    def key(self) -> str:
        return f"{self.store_id}#{self.set_id}#{self.date}"

    def summary_json(self, total_products: int) -> dict:
        return {"store_id": self.store_id, "set_id": self.set_id, "date": self.date,
                "counted_products": len(self.items), "total_products": total_products,
                "total_units": sum(item.units for item in self.items),
                "labels_to_print": sum(item.unlabeled for item in self.items), "saved_at": self.saved_at}

    def detail_json(self, product_ids: list[str]) -> dict:
        counted_ids = {item.product_id for item in self.items}
        return {"store_id": self.store_id, "set_id": self.set_id, "date": self.date,
                "items": [item.to_json() for item in self.items],
                "missing_product_ids": [product_id for product_id in product_ids if product_id not in counted_ids],
                "saved_at": self.saved_at}
