import pytest
from fastapi.testclient import TestClient

from app.main import ITEMS, app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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


def test_delete_existing_item(monkeypatch: pytest.MonkeyPatch) -> None:
    # Restores item 1 after the test, so other tests still see it.
    monkeypatch.setitem(ITEMS, 1, ITEMS[1])

    response = client.delete("/items/1")

    assert response.status_code == 204
    assert response.content == b""
    assert 1 not in ITEMS


def test_delete_missing_item() -> None:
    response = client.delete("/items/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}


def test_delete_item_with_non_integer_id() -> None:
    response = client.delete("/items/abc")

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["type"] == "int_parsing"
    assert error["loc"] == ["path", "item_id"]
