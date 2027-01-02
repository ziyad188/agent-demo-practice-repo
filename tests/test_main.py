import tomllib
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version() -> None:
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    expected = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]

    response = client.get("/version")

    assert response.status_code == 200
    assert response.json() == {"version": expected}


def test_get_existing_item() -> None:
    response = client.get("/items/1")

    assert response.status_code == 200
    assert response.json() == {"id": 1, "name": "Keyboard", "price": 49.99}


def test_get_missing_item() -> None:
    response = client.get("/items/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}


def test_get_item_with_non_integer_id() -> None:
    response = client.get("/items/abc")

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["type"] == "int_parsing"
    assert error["loc"] == ["path", "item_id"]


def test_item_wrong_method() -> None:
    response = client.post("/items/1")

    assert response.status_code == 405
    allowed_methods = response.headers["allow"].split(", ")
    assert "GET" in allowed_methods
    assert "POST" not in allowed_methods
    assert response.json() == {"detail": "Method Not Allowed"}
