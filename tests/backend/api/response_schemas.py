"""One JSON Schema per answer in the JSON catalog of tests/README.md (J-xx): the API tests and the README examples must both match"""
ISO_TIME = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"}
TEXT = {"type": "string", "minLength": 1}
INTEGER = {"type": "integer", "minimum": 0}
PRODUCT_ID = {"type": "string", "pattern": r"^DF\d{4}$"}
PHOTO_KEY = {"type": "string", "pattern": r"^DF\d{4}/(wrapped|unwrapped|open|barcode)/\d{8}T\d{6}Z-[0-9a-f]{4}\.(jpg|png|webp|heic)$"}


def strict(properties: dict) -> dict:
    """Every listed field is required and no other field is allowed, so an extra or missing field fails the test"""
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def error(code: str, **extra: dict) -> dict:
    return strict({"error": {"const": code}, "message": TEXT, **extra})


def array_of(schema: dict) -> dict:
    return {"type": "array", "items": schema}


STORE = strict({"id": TEXT, "name": TEXT})
PHOTO_KIND = {"enum": ["wrapped", "unwrapped", "open", "barcode"]}
PHOTO = strict({"kind": PHOTO_KIND, "url": {"type": "string", "pattern": r"^/photos/"}, "uploaded_at": ISO_TIME, "uploaded_by": TEXT})
SKIP = strict({"kind": PHOTO_KIND, "reason": {"enum": ["not_needed", "not_found"]}, "marked_at": ISO_TIME, "marked_by": TEXT})
SESSION = {"expires_at": ISO_TIME, "store": STORE, "photo_set_ids": array_of(TEXT)}
PRODUCT = strict({"id": PRODUCT_ID, "barcodes": array_of({"type": "string", "pattern": r"^[1-9][0-9]*$"}), "legacy_code": {"type": "string"},
                  "name": TEXT, "brand": TEXT, "photos": array_of(PHOTO), "skips": array_of(SKIP)})
COUNT_ITEM = strict({"product_id": PRODUCT_ID, "labeled": INTEGER, "unlabeled": INTEGER, "expected": INTEGER, "difference": {"type": "integer"}})
COUNT_HEADER = {"store_id": TEXT, "set_id": TEXT, "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}}

SCHEMAS = {
    "J-01": strict({"status": {"const": "ok"}, "stage": {"enum": ["local", "dev", "prod"]}}),
    "J-02": strict({"stores": array_of(STORE)}),
    "J-03": strict({"token": TEXT, **SESSION}),
    "J-04": error("wrong_pin", attempts_left={"type": "integer", "minimum": 1, "maximum": 4}),
    "J-05": error("store_locked", locked_until=ISO_TIME),
    "J-06": error("invalid_pin_format"),
    "J-07": error("store_not_found"),
    "J-08": error("pin_expired"),
    "J-09": strict(SESSION),
    "J-10": error("missing_token"),
    "J-11": error("invalid_token"),
    "J-12": error("session_expired"),
    "J-13": strict({"id": TEXT, "name": TEXT, "products": array_of(PRODUCT)}),
    "J-14": strict({"code": TEXT, "matched_by": {"enum": ["barcode", "internal_id", "legacy_code"]},
                    "products": array_of(strict({"id": PRODUCT_ID, "name": TEXT, "brand": TEXT}))}),
    "J-15": strict({"photo_key": PHOTO_KEY,
                    "upload": strict({"url": TEXT, "fields": {"type": "object", "required": ["key", "Content-Type", "policy"], "additionalProperties": {"type": "string"}}}),
                    "expires_in_seconds": INTEGER, "max_size_bytes": INTEGER}),
    "J-16": error("not_your_store"),
    "J-17": error("invalid_photo_kind"),
    "J-18": error("not_an_image"),
    "J-19": error("photo_too_large", max_size_bytes=INTEGER),
    "J-20": error("product_not_found"),
    "J-21": strict({"product_id": PRODUCT_ID, **PHOTO["properties"]}),
    "J-22": error("upload_not_found"),
    "J-23": error("invalid_photo_key"),
    "J-24": strict({"product_id": PRODUCT_ID, "photos": array_of(PHOTO)}),
    "J-25": error("photo_not_found"),
    "J-26": error("count_not_found"),
    "J-28": strict({"product_id": PRODUCT_ID, **SKIP["properties"]}),
    "J-29": error("invalid_skip_reason"),
    "J-27": error("invalid_count"),
    "J-30": strict({**COUNT_HEADER, "counted_products": INTEGER, "total_products": INTEGER, "total_units": INTEGER,
                    "labels_to_print": INTEGER, "saved_at": ISO_TIME}),
    "J-31": strict({**COUNT_HEADER, "items": array_of(COUNT_ITEM), "missing_product_ids": array_of(PRODUCT_ID), "saved_at": ISO_TIME}),
}
