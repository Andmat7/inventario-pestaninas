"""A photo slot closed without a photo: the store says it is not needed for this product, or it did not find the product"""
from dataclasses import dataclass

from errors import InvalidSkipReason
from models.photo import validate_photo_kind

SKIP_REASONS = ("not_needed", "not_found")


def validate_skip_reason(reason: str) -> str:
    if reason not in SKIP_REASONS:
        raise InvalidSkipReason()
    return reason


@dataclass(frozen=True)
class PhotoSkip:
    product_id: str
    kind: str
    reason: str
    marked_at: str
    marked_by: str

    def __post_init__(self):
        validate_photo_kind(self.kind)
        validate_skip_reason(self.reason)

    @classmethod
    def from_json(cls, data: dict) -> "PhotoSkip":
        return cls(data["product_id"], data["kind"], data["reason"], data["marked_at"], data["marked_by"])

    def to_json(self) -> dict:
        return {"product_id": self.product_id, **self.public_json()}

    def public_json(self) -> dict:
        return {"kind": self.kind, "reason": self.reason, "marked_at": self.marked_at, "marked_by": self.marked_by}
