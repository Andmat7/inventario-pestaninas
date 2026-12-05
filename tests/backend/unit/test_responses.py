"""U-20 and U-21: the error table and the JSON examples of tests/README.md must match the code"""
import json
import re
from pathlib import Path

import jsonschema

import errors
from backend.api.response_schemas import SCHEMAS
from cascade import step

README = (Path(__file__).resolve().parents[3] / "tests" / "README.md").read_text(encoding="utf-8")
ERROR_ROW = re.compile(r"^\| `(\w+)` \| `(\w+)` \| (\d{3}) \|", re.MULTILINE)
JSON_EXAMPLE = re.compile(r"\*\*(J-\d+)\*\*[^\n]*\n```json\n(.*?)\n```", re.DOTALL)


@step("U-20")
def test_u20_each_exception_has_one_status_and_one_code():
    documented = {name: (code, int(status)) for name, code, status in ERROR_ROW.findall(README)}
    api_errors = {error.__name__: (error.code, error.status) for error in errors.ApiError.__subclasses__()}
    assert documented == api_errors
    codes = [code for code, _ in api_errors.values()]
    assert len(codes) == len(set(codes)), "two exceptions share an error code"


@step("U-21")
def test_u21_readme_examples_match_their_schemas():
    examples = dict(JSON_EXAMPLE.findall(README))
    assert examples, "no JSON examples found in tests/README.md"
    for answer_id, example in examples.items():
        jsonschema.validate(json.loads(example), SCHEMAS[answer_id])
    assert set(SCHEMAS) <= set(examples) | {"J-26", "J-27"}, "every schema needs an example in the README"
