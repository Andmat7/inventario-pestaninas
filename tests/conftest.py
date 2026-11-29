"""Shared fixtures: moto and the local server start once per run, on their own ports so a running local_server.py is not disturbed"""
import os

import pytest

from api_client import ApiClient
from local_environment import LocalEnvironment
from local_server import LocalServer

# Two runs at the same time (for example two terminals) need different ports: DIFER_TEST_PORT_OFFSET=10
PORT_OFFSET = int(os.environ.get("DIFER_TEST_PORT_OFFSET", "0"))
TEST_MOTO_PORT = 5199 + PORT_OFFSET
TEST_WEB_PORT = 8199 + PORT_OFFSET


@pytest.fixture(scope="session")
def local_environment():
    environment = LocalEnvironment(TEST_MOTO_PORT, TEST_WEB_PORT).start()
    server = LocalServer(environment, TEST_WEB_PORT).start()
    yield environment
    server.stop()
    environment.stop()


@pytest.fixture(scope="module")
def clean_data(local_environment):
    """Each test file starts from the seed: no photos, no counts, no failed PIN attempts"""
    local_environment.reset()
    return local_environment


@pytest.fixture(scope="session")
def services(local_environment):
    return local_environment.services()


@pytest.fixture(scope="session")
def base_url(local_environment):
    return local_environment.web_url


@pytest.fixture(scope="session")
def api(base_url):
    return ApiClient(base_url)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, playwright):
    return {**browser_context_args, **playwright.devices["Pixel 7"], "locale": "es-CO", "timezone_id": "America/Bogota"}
