"""Photo slots in DynamoDB: one record per product and kind, holding either a photo or the reason it has none,
so saving a photo clears the reason and marking a reason clears the photo"""
from boto3.dynamodb.conditions import Key

from errors import PhotoNotFound
from models.photo import PHOTO_KIND_LABELS, Photo
from models.photo_skip import PhotoSkip
from storage.tables import SET_INDEX_NAME, Tables


class PhotoRepository:
    def __init__(self, tables: Tables):
        self.photos = tables.table("photos")

    # set_id is only stored to read a whole set in one query; the models do not carry it
    def save_photo(self, photo: Photo, set_id: str) -> None:
        self.photos.put_item(Item={**photo.to_json(), "set_id": set_id})

    def save_skip(self, skip: PhotoSkip, set_id: str) -> None:
        self.photos.put_item(Item={**skip.to_json(), "set_id": set_id})

    def get_photos(self, product_id: str) -> list[Photo]:
        items = self.photos.query(KeyConditionExpression=Key("product_id").eq(product_id))["Items"]
        return [slot for slot in map(read_slot, items) if isinstance(slot, Photo)]

    def list_slots_of_set(self, set_id: str) -> dict[str, list[Photo | PhotoSkip]]:
        items = self.photos.query(IndexName=SET_INDEX_NAME, KeyConditionExpression=Key("set_id").eq(set_id))["Items"]
        slots_by_product: dict[str, list[Photo | PhotoSkip]] = {}
        for item in items:
            slots_by_product.setdefault(item["product_id"], []).append(read_slot(item))
        return slots_by_product

    def delete_photo(self, product_id: str, kind: str) -> None:
        """Clears the slot, whether it held a photo or a reason"""
        reply = self.photos.delete_item(Key={"product_id": product_id, "kind": kind}, ReturnValues="ALL_OLD")
        if "Attributes" not in reply:
            raise PhotoNotFound(f"Ese producto no tiene foto «{PHOTO_KIND_LABELS[kind]}»")


def read_slot(item: dict) -> Photo | PhotoSkip:
    return Photo.from_json(item) if "key" in item else PhotoSkip.from_json(item)
