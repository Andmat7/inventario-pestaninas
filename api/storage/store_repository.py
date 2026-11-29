"""Stores and their daily PIN in DynamoDB"""
from boto3.dynamodb.conditions import Attr

from errors import PinExpired, StoreNotFound
from models.store import Store
from models.store_pin import StorePin
from storage.tables import Tables


class StoreRepository:
    def __init__(self, tables: Tables):
        self.stores = tables.table("stores")
        self.pins = tables.table("store_pins")

    def get_store(self, store_id: str) -> Store:
        item = self.stores.get_item(Key={"id": str(store_id)}).get("Item")
        if not item:
            raise StoreNotFound()
        return Store.from_json(item)

    def list_stores(self) -> list[Store]:
        stores = [Store.from_json(item) for item in self.stores.scan()["Items"]]
        return sorted(stores, key=lambda store: store.name)

    def save_store(self, store: Store) -> None:
        self.stores.put_item(Item=store.to_json())

    def get_pin(self, store_id: str) -> StorePin:
        """A store without a PIN record is treated like one whose PIN already ended"""
        item = self.pins.get_item(Key={"store_id": store_id}).get("Item")
        if not item:
            raise PinExpired()
        return StorePin.from_json(item)

    def save_pin(self, store_pin: StorePin) -> None:
        self.pins.put_item(Item=store_pin.to_json())

    def update_attempts(self, store_pin: StorePin) -> None:
        """Only the counters change, so a new daily PIN written meanwhile is never overwritten by an old hash"""
        self.pins.update_item(
            Key={"store_id": store_pin.store_id},
            UpdateExpression="SET failed_attempts = :failed, locked_until = :locked",
            ConditionExpression=Attr("pin_hash").eq(store_pin.pin_hash),
            ExpressionAttributeValues={":failed": store_pin.failed_attempts, ":locked": store_pin.locked_until.isoformat()},
        )
