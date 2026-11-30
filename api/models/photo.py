"""Product photo: four per product (wrapped, unwrapped, open to show the brush, barcode); the original file is kept as is"""
import re
from dataclasses import dataclass
from datetime import datetime

from errors import InvalidPhotoKey, InvalidPhotoKind, NotAnImage, PhotoTooLarge

PHOTO_KIND_LABELS = {"wrapped": "Con envoltorio", "unwrapped": "Sin envoltorio", "open": "Destapada", "barcode": "Código de barras"}
PHOTO_KINDS = tuple(PHOTO_KIND_LABELS)
IMAGE_EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic"}
MAX_PHOTO_BYTES = 15 * 1024 * 1024
PHOTO_KEY_PATTERN = re.compile(r"(DF\d{4})/(wrapped|unwrapped|open|barcode)/\d{8}T\d{6}Z-[0-9a-f]{4}\.(jpg|png|webp|heic)")


def validate_photo_kind(kind: str) -> str:
    if kind not in PHOTO_KINDS:
        raise InvalidPhotoKind()
    return kind


def validate_upload(content_type: str, size_bytes: int) -> None:
    if content_type not in IMAGE_EXTENSIONS:
        raise NotAnImage()
    if size_bytes > MAX_PHOTO_BYTES:
        raise PhotoTooLarge(max_size_bytes=MAX_PHOTO_BYTES)


def parse_photo_key(photo_key: str) -> tuple[str, str]:
    """Answers (product_id, kind) and refuses anything that is not a key this API made"""
    match = PHOTO_KEY_PATTERN.fullmatch(str(photo_key))
    if not match:
        raise InvalidPhotoKey()
    return match.group(1), match.group(2)


@dataclass(frozen=True)
class PhotoUpload:
    product_id: str
    kind: str
    content_type: str
    size_bytes: int

    def __post_init__(self):
        validate_photo_kind(self.kind)
        validate_upload(self.content_type, self.size_bytes)

    # Time + random suffix make every replacement a new file: CloudFront never serves the old one from cache,
    # and two stores changing the same photo in the same second never overwrite each other's file
    def key_at(self, moment: datetime, suffix: str) -> str:
        return f"{self.product_id}/{self.kind}/{moment.strftime('%Y%m%dT%H%M%SZ')}-{suffix}.{IMAGE_EXTENSIONS[self.content_type]}"


@dataclass(frozen=True)
class Photo:
    product_id: str
    kind: str
    key: str
    uploaded_at: str
    uploaded_by: str

    @classmethod
    def from_json(cls, data: dict) -> "Photo":
        return cls(data["product_id"], data["kind"], data["key"], data["uploaded_at"], data["uploaded_by"])

    def to_json(self) -> dict:
        return {"product_id": self.product_id, "kind": self.kind, "key": self.key, "uploaded_at": self.uploaded_at, "uploaded_by": self.uploaded_by}

    def public_json(self, url: str) -> dict:
        return {"kind": self.kind, "url": url, "uploaded_at": self.uploaded_at, "uploaded_by": self.uploaded_by}
