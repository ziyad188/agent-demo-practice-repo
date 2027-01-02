import pytest
from fastapi.testclient import TestClient

from app.main import app, get_item, health, receive_webhook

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


def test_webhook_accepts_an_event() -> None:
    response = client.post("/webhook", json={"type": "item.created", "data": {"id": 1}})

    assert response.status_code == 202
    assert response.json() == {"status": "accepted"}


def test_webhook_needs_a_type() -> None:
    response = client.post("/webhook", json={"data": {}})

    assert response.status_code == 422


@pytest.mark.parametrize("handler", [health, get_item, receive_webhook])
def test_endpoint_has_docstring(handler) -> None:
    assert handler.__doc__ and handler.__doc__.strip()


def test_docstrings_stay_out_of_openapi() -> None:
    for path in client.get("/openapi.json").json()["paths"].values():
        for operation in path.values():
            assert "description" not in operation
