from fastapi.testclient import TestClient

from app.main import app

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
