"""Product sets, products and the barcode index in DynamoDB"""
from boto3.dynamodb.conditions import Attr, Key

from errors import ProductNotFound, ProductSetNotFound
from models.product import Product
from models.product_set import ProductSet
from storage.tables import SET_INDEX_NAME, Tables


class ProductRepository:
    def __init__(self, tables: Tables):
        self.product_sets = tables.table("product_sets")
        self.products = tables.table("products")
        self.barcodes = tables.table("barcodes")

    def get_product_set(self, set_id: str) -> ProductSet:
        item = self.product_sets.get_item(Key={"id": str(set_id)}).get("Item")
        if not item:
            raise ProductSetNotFound()
        return ProductSet.from_json(item)

    def list_product_sets(self) -> list[ProductSet]:
        return sorted((ProductSet.from_json(item) for item in self.product_sets.scan()["Items"]), key=lambda product_set: product_set.id)

    def get_product(self, product_id: str) -> Product:
        item = self.products.get_item(Key={"id": str(product_id)}).get("Item")
        if not item:
            raise ProductNotFound()
        return Product.from_json(item)

    def list_products_of_set(self, set_id: str) -> list[Product]:
        items = self.products.query(IndexName=SET_INDEX_NAME, KeyConditionExpression=Key("set_id").eq(set_id))["Items"]
        return sorted((Product.from_json(item) for item in items), key=lambda product: (product.brand, product.name))

    def find_products(self, kind: str, value: str) -> list[Product]:
        """kind comes from models.product.classify_code: internal_id, legacy_code or barcode"""
        if kind == "internal_id":
            item = self.products.get_item(Key={"id": value}).get("Item")
            return [Product.from_json(item)] if item else []
        if kind == "legacy_code":
            return [Product.from_json(item) for item in self.products.scan(FilterExpression=Attr("legacy_code").eq(value))["Items"]]
        rows = self.barcodes.query(KeyConditionExpression=Key("barcode").eq(value))["Items"]
        return [self.get_product(row["product_id"]) for row in rows]

    def save_product_set(self, product_set: ProductSet) -> None:
        self.product_sets.put_item(Item=product_set.to_json())

    def save_product(self, product: Product) -> None:
        self.products.put_item(Item={**product.to_json(), "set_id": product.set_id})
        for barcode in product.barcodes:
            self.barcodes.put_item(Item={"barcode": barcode, "product_id": product.id})
