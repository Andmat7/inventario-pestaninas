"""Checks one API answer the way every A-xx test does: the HTTP status first, then the J-xx schema"""
import jsonschema

from backend.api.response_schemas import SCHEMAS


def assert_answer(reply, status: int, answer_id: str) -> dict:
    # The body is shown on failure, because the message in it says what the API refused
    assert reply.status_code == status, reply.text
    body = reply.json()
    jsonschema.validate(body, SCHEMAS[answer_id])
    return body
