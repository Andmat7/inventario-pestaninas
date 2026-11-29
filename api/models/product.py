"""Product of a set: the internal id (DF0001) is the key; barcodes are data that may be missing or shared"""
import re
from dataclasses import dataclass

from errors import InvalidBarcode

INTERNAL_ID_PATTERN = re.compile(r"^DF\d{4}$")
LEGACY_CODE_PATTERN = re.compile(r"^P\d+$")
BARCODE_PATTERN = re.compile(r"^[0-9]+$")


@dataclass(frozen=True)
class Product:
    id: str
    set_id: str
    name: str
    brand: str
    barcodes: tuple[str, ...] = ()
    legacy_code: str = ""

    @classmethod
    def from_json(cls, data: dict) -> "Product":
        barcodes = tuple(normalize_barcode(barcode) for barcode in data.get("barcodes", []))
        return cls(data["id"], data["set_id"], data["name"], data["brand"], barcodes, data.get("legacy_code", ""))

    def to_json(self) -> dict:
        return {"id": self.id, "barcodes": list(self.barcodes), "legacy_code": self.legacy_code, "name": self.name, "brand": self.brand}


# Scanners may add or drop leading zeros, so 00200117467 and 200117467 must reach the same product
def normalize_barcode(barcode: str) -> str:
    text = str(barcode)
    # Plain 0-9 only: str.isdigit() would also accept digits from other scripts
    if not BARCODE_PATTERN.fullmatch(text):
        raise InvalidBarcode()
    return text.lstrip("0") or "0"


def is_internal_id(code: str) -> bool:
    return bool(INTERNAL_ID_PATTERN.fullmatch(code))


def next_internal_id(last_id: str) -> str:
    if not is_internal_id(last_id):
        raise ValueError(f"{last_id} is not an internal id")
    return f"DF{int(last_id[2:]) + 1:04d}"


def classify_code(code: str) -> tuple[str, str]:
    """Tells what a typed or scanned code is: ("internal_id" | "legacy_code" | "barcode", normalized value)"""
    upper_code = str(code).strip().upper()
    if is_internal_id(upper_code):
        return "internal_id", upper_code
    if LEGACY_CODE_PATTERN.fullmatch(upper_code):
        return "legacy_code", upper_code
    return "barcode", normalize_barcode(upper_code)
