import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def database_url(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def client(database_url):
    with TestClient(create_app(database_url, secure_cookie=False)) as client:
        yield client


@pytest.fixture
def trainer(client):
    assert client.post("/api/session", json={"username": "ash"}).status_code == 200
    return client
