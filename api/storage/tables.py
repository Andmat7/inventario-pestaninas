"""DynamoDB tables: one schema list used to create them locally; infra/template.yaml declares the same keys (checked by test E-03)"""
import boto3

# (attribute, key type); every key is a string
TABLE_SCHEMAS = {
    "stores": {"keys": [("id", "HASH")]},
    "store_pins": {"keys": [("store_id", "HASH")]},
    "product_sets": {"keys": [("id", "HASH")]},
    "products": {"keys": [("id", "HASH")], "set_index": "set_id"},
    "barcodes": {"keys": [("barcode", "HASH"), ("product_id", "RANGE")]},
    "photos": {"keys": [("product_id", "HASH"), ("kind", "RANGE")], "set_index": "set_id"},
    "counts": {"keys": [("count_key", "HASH"), ("product_id", "RANGE")]},
}
SET_INDEX_NAME = "set_index"


class Tables:
    def __init__(self, stage: str):
        self.stage = stage
        self.resource = boto3.resource("dynamodb")

    def table(self, name: str):
        return self.resource.Table(self.table_name(name))

    def table_name(self, name: str) -> str:
        if name not in TABLE_SCHEMAS:
            raise KeyError(f"Unknown table {name}")
        return f"difer-{self.stage}-{name}"

    def create_all(self) -> None:
        """Local and tests only: in AWS the tables come from infra/template.yaml"""
        for name, schema in TABLE_SCHEMAS.items():
            self.resource.create_table(TableName=self.table_name(name), BillingMode="PAY_PER_REQUEST", **_key_definitions(schema))

    def delete_all(self) -> None:
        for name in TABLE_SCHEMAS:
            self.table(name).delete()


def _key_definitions(schema: dict) -> dict:
    attributes = [attribute for attribute, _ in schema["keys"]]
    definitions = {
        "KeySchema": [{"AttributeName": attribute, "KeyType": key_type} for attribute, key_type in schema["keys"]],
    }
    if "set_index" in schema:
        attributes.append(schema["set_index"])
        definitions["GlobalSecondaryIndexes"] = [{
            "IndexName": SET_INDEX_NAME,
            "KeySchema": [{"AttributeName": schema["set_index"], "KeyType": "HASH"}],
            "Projection": {"ProjectionType": "ALL"},
        }]
    definitions["AttributeDefinitions"] = [{"AttributeName": attribute, "AttributeType": "S"} for attribute in attributes]
    return definitions
