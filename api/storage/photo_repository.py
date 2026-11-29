"""Photo records in DynamoDB: one per product and kind, so saving again replaces the previous one"""
from boto3.dynamodb.conditions import Key

from errors import PhotoNotFound
from models.photo import Photo
from storage.tables import SET_INDEX_NAME, Tables

KIND_LABELS = {"box": "Empacada", "store": "En tienda"}


class PhotoRepository:
    def __init__(self, tables: Tables):
        self.photos = tables.table("photos")

    # set_id is only stored to read a whole set in one query; the Photo model does not carry it
    def save_photo(self, photo: Photo, set_id: str) -> None:
        self.photos.put_item(Item={**photo.to_json(), "set_id": set_id})

    def get_photos(self, product_id: str) -> list[Photo]:
        items = self.photos.query(KeyConditionExpression=Key("product_id").eq(product_id))["Items"]
        return [Photo.from_json(item) for item in items]

    def list_photos_of_set(self, set_id: str) -> dict[str, list[Photo]]:
        items = self.photos.query(IndexName=SET_INDEX_NAME, KeyConditionExpression=Key("set_id").eq(set_id))["Items"]
        photos_by_product: dict[str, list[Photo]] = {}
        for item in items:
            photos_by_product.setdefault(item["product_id"], []).append(Photo.from_json(item))
        return photos_by_product

    def delete_photo(self, product_id: str, kind: str) -> None:
        reply = self.photos.delete_item(Key={"product_id": product_id, "kind": kind}, ReturnValues="ALL_OLD")
        if "Attributes" not in reply:
            raise PhotoNotFound(f"Ese producto no tiene foto «{KIND_LABELS[kind]}»")
