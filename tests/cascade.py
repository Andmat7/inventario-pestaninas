"""Ties each test to its id in tests/README.md and to the tests of the same level it needs:
if one of those failed, pytest-dependency skips this test (⏭️) so the failure shows where it started"""
import pytest


def step(test_id: str, *depends_on: str):
    return pytest.mark.dependency(name=test_id, depends=list(depends_on), scope="session")
