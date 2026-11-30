"""E-01 to E-06: the local environment every later level relies on"""
import os
import sys
from importlib.metadata import version
from pathlib import Path

import boto3
import jsonschema
import pytest
import requests
import yaml

from backend.api.response_schemas import SCHEMAS
from cascade import step
from local_environment import PHOTO_BUCKET
from models.photo import Photo
from storage.tables import SET_INDEX_NAME, TABLE_SCHEMAS

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.usefixtures("clean_data")


@step("E-01")
def test_e01_venv_has_the_pinned_versions():
    assert Path(sys.prefix).name == ".venv", "run the tests with .venv/Scripts/python"
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        if "==" in line and not line.startswith("#"):
            package, pinned = line.split("==")
            assert version(package.split("[")[0]) == pinned, package


@step("E-02", "E-01")
def test_e02_moto_answers_for_dynamodb_and_s3():
    assert os.environ["AWS_ENDPOINT_URL"].startswith("http://127.0.0.1:"), "tests must never reach the real AWS account"
    assert boto3.client("dynamodb").list_tables()["TableNames"]
    assert PHOTO_BUCKET in [bucket["Name"] for bucket in boto3.client("s3").list_buckets()["Buckets"]]


@step("E-03", "E-02")
def test_e03_local_tables_match_the_aws_template():
    assert template_tables() == local_table_schemas()


@step("E-04", "E-03")
def test_e04_seed_loaded(services):
    assert len(services.stores.list_stores()) == 5
    assert all(services.stores.get_pin(store.id) for store in services.stores.list_stores())
    assert [product_set.id for product_set in services.products.list_product_sets()] == ["pestaninas"]
    assert len(services.products.list_products_of_set("pestaninas")) == 18
    assert services.tables.table("barcodes").scan()["Count"] == 15


@step("E-05", "E-04")
def test_e05_local_server_answers_health(base_url):
    reply = requests.get(f"{base_url}/api/health", timeout=10)
    assert reply.status_code == 200
    jsonschema.validate(reply.json(), SCHEMAS["J-01"])
    # Pages and scripts are asked again on every load, so a change never needs a cache clear
    for page_file in ["subir_fotos.html", "fotos/app/app.js", "v3/shared/icons.js"]:
        assert requests.get(f"{base_url}/{page_file}", timeout=10).headers["Cache-Control"] == "no-cache"


@step("E-06", "E-04")
def test_e06_reset_leaves_only_the_seed(local_environment, services):
    services.photos.save_photo(Photo("DF0002", "wrapped", "DF0002/wrapped/20261128T101500Z-3f9a.jpg", "2026-11-28T10:15:00Z", "danubio"), "pestaninas")
    local_environment.reset()
    assert services.photos.list_slots_of_set("pestaninas") == {}
    assert len(services.products.list_products_of_set("pestaninas")) == 18


def template_tables() -> dict:
    """{name: (keys, set_index)} read from infra/template.yaml; CloudFormation tags (!Ref, !Sub) are read as plain values"""
    loader = type("TemplateLoader", (yaml.SafeLoader,), {})
    loader.add_multi_constructor("!", lambda loader_instance, tag, node: loader_instance.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else None)
    resources = yaml.load((ROOT / "infra" / "template.yaml").read_text(encoding="utf-8"), Loader=loader)["Resources"]
    tables = {}
    for resource in resources.values():
        if resource["Type"] == "AWS::DynamoDB::Table":
            properties = resource["Properties"]
            keys = [(key["AttributeName"], key["KeyType"]) for key in properties["KeySchema"]]
            indexes = {index["IndexName"]: index["KeySchema"][0]["AttributeName"] for index in properties.get("GlobalSecondaryIndexes", [])}
            tables[properties["TableName"].removeprefix("difer-${Stage}-")] = (keys, indexes.get(SET_INDEX_NAME))
    return tables


def local_table_schemas() -> dict:
    return {name: (schema["keys"], schema.get("set_index")) for name, schema in TABLE_SCHEMAS.items()}
