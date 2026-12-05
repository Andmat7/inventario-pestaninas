"""Daily counts in DynamoDB: one row per product under the key store#set#date, so sending again replaces instead of adding"""
from boto3.dynamodb.conditions import Key

from errors import CountNotFound
from models.count import Count, CountItem
from storage.tables import Tables


class CountRepository:
    def __init__(self, tables: Tables):
        self.counts = tables.table("counts")

    def save_count(self, count: Count) -> None:
        previous_ids = {row["product_id"] for row in self._rows(count.key)}
        with self.counts.batch_writer() as batch:
            for item in count.items:
                batch.put_item(Item={"count_key": count.key, "product_id": item.product_id, "labeled": item.labeled,
                                     "unlabeled": item.unlabeled, "saved_at": count.saved_at})
            for product_id in previous_ids - {item.product_id for item in count.items}:
                batch.delete_item(Key={"count_key": count.key, "product_id": product_id})

    def get_count(self, store_id: str, set_id: str, date: str) -> Count:
        rows = self._rows(f"{store_id}#{set_id}#{date}")
        if not rows:
            raise CountNotFound()
        items = tuple(CountItem(row["product_id"], int(row["labeled"]), int(row["unlabeled"])) for row in rows)
        return Count(store_id, set_id, date, items, max(row["saved_at"] for row in rows))

    def _rows(self, count_key: str) -> list[dict]:
        return self.counts.query(KeyConditionExpression=Key("count_key").eq(count_key))["Items"]
