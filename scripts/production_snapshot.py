"""Copies production data (tables and photos) to a folder on this computer and from there into dev or the local server

Usage: python scripts/production_snapshot.py download          (reads prod, changes nothing there)
       python scripts/production_snapshot.py restore --stage dev  (replaces dev data with the copy)
       python scripts/local_server.py                           (loads the copy by itself when it exists)
"""
import argparse
import json
import sys
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from storage.photo_bucket import OBJECT_PREFIX  # noqa: E402
from storage.tables import TABLE_SCHEMAS  # noqa: E402

SNAPSHOT_FOLDER = ROOT / "data" / "prod_snapshot"
ACCOUNT_ID = "965841988421"
# PINs belong to each stage: copying them would make prod PINs open dev and the local server
COPIED_TABLES = [name for name in TABLE_SCHEMAS if name != "store_pins"]


class ProductionSnapshot:
    def __init__(self, folder: Path = SNAPSHOT_FOLDER):
        self.folder = folder
        self.dynamodb = boto3.client("dynamodb")
        self.s3 = boto3.client("s3")

    def download(self) -> dict:
        totals = {name: self._download_table(name) for name in COPIED_TABLES}
        totals["photo_files"] = self._download_photos(photo_bucket_name("prod"))
        return totals

    def restore(self, stage: str, bucket: str) -> dict:
        """Leaves the stage holding exactly the copy: rows and photos that are not in it are deleted"""
        if stage == "prod":
            raise ValueError("The copy comes from prod; restoring it there is never needed")
        totals = {name: self._restore_table(name, f"difer-{stage}-{name}") for name in COPIED_TABLES}
        totals["photo_files"] = self._restore_photos(bucket)
        return totals

    def exists(self) -> bool:
        return (self.folder / "photos.json").exists()

    def _download_table(self, name: str) -> int:
        items = self._scan(f"difer-prod-{name}")
        self._write_json(self.folder / "tables" / f"{name}.json", items)
        return len(items)

    def _download_photos(self, bucket: str) -> int:
        content_types = {}
        for key in self._list_objects(bucket):
            target = self.folder / "photos" / key
            target.parent.mkdir(parents=True, exist_ok=True)
            stored = self.s3.get_object(Bucket=bucket, Key=key)
            target.write_bytes(stored["Body"].read())
            content_types[key] = stored.get("ContentType", "application/octet-stream")
        self._write_json(self.folder / "photos.json", content_types)
        return len(content_types)

    def _restore_table(self, name: str, table_name: str) -> int:
        key_names = [attribute for attribute, _ in TABLE_SCHEMAS[name]["keys"]]
        for item in self._scan(table_name):
            self.dynamodb.delete_item(TableName=table_name, Key={key: item[key] for key in key_names})
        items = self._read_json(self.folder / "tables" / f"{name}.json")
        for item in items:
            self.dynamodb.put_item(TableName=table_name, Item=item)
        return len(items)

    def _restore_photos(self, bucket: str) -> int:
        content_types = self._read_json(self.folder / "photos.json")
        for key in set(self._list_objects(bucket)) - set(content_types):
            self.s3.delete_object(Bucket=bucket, Key=key)
        for key, content_type in content_types.items():
            body = (self.folder / "photos" / key).read_bytes()
            self.s3.put_object(Bucket=bucket, Key=key, Body=body, ContentType=content_type)
        return len(content_types)

    # Raw DynamoDB JSON keeps every type (numbers, lists, maps) exactly as stored
    def _scan(self, table_name: str) -> list[dict]:
        pages = self.dynamodb.get_paginator("scan").paginate(TableName=table_name)
        return [item for page in pages for item in page["Items"]]

    def _list_objects(self, bucket: str) -> list[str]:
        pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=OBJECT_PREFIX)
        return [entry["Key"] for page in pages for entry in page.get("Contents", [])]

    @staticmethod
    def _write_json(path: Path, content) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")

    @staticmethod
    def _read_json(path: Path):
        return json.loads(path.read_text(encoding="utf-8"))


def photo_bucket_name(stage: str) -> str:
    return f"difer-{stage}-photos-{ACCOUNT_ID}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Copia los datos de producción a este computador y de ahí a dev")
    parser.add_argument("action", choices=["download", "restore"])
    parser.add_argument("--stage", choices=["dev"], help="ambiente que recibe la copia (solo con restore)")
    arguments = parser.parse_args()
    snapshot = ProductionSnapshot()
    if arguments.action == "download":
        print(f"Producción copiada en {snapshot.folder}: {snapshot.download()}")
        return
    if not arguments.stage:
        parser.error("restore necesita --stage dev")
    totals = snapshot.restore(arguments.stage, photo_bucket_name(arguments.stage))
    print(f"Copia cargada en {arguments.stage}: {totals}")


if __name__ == "__main__":
    main()
