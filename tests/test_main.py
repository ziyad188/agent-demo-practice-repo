import pytest
from fastapi.testclient import TestClient

from app.main import ITEMS, Item, app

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


@pytest.fixture
def many_items(monkeypatch: pytest.MonkeyPatch) -> None:
    # Insert in reverse so the tests catch reliance on insertion order.
    for item_id in range(105, 0, -1):
        monkeypatch.delitem(ITEMS, item_id, raising=False)
        monkeypatch.setitem(
            ITEMS, item_id, Item(id=item_id, name=f"Item {item_id}", price=1.0)
        )


@pytest.mark.parametrize(
    ("query", "expected_ids"),
    [
        ("", range(1, 21)),
        ("?limit=2", range(1, 3)),
        ("?offset=2", range(3, 23)),
        ("?limit=3&offset=4", range(5, 8)),
        ("?limit=100", range(1, 101)),
        ("?limit=10&offset=100", range(101, 106)),
    ],
)
def test_list_items_pages(many_items: None, query: str, expected_ids: range) -> None:
    response = client.get(f"/items{query}")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == list(expected_ids)


def test_list_items_response_format() -> None:
    response = client.get("/items?limit=1")

    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "Keyboard", "price": 49.99}]


@pytest.mark.parametrize("offset", [3, 4, 10**30])
def test_list_items_offset_past_end(offset: int) -> None:
    response = client.get(f"/items?offset={offset}")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    ("param", "value", "error_type"),
    [
        ("limit", "abc", "int_parsing"),
        ("limit", "1.5", "int_parsing"),
        ("limit", "", "int_parsing"),
        ("limit", "0", "greater_than_equal"),
        ("limit", "-1", "greater_than_equal"),
        ("limit", "101", "less_than_equal"),
        ("offset", "abc", "int_parsing"),
        ("offset", "1.5", "int_parsing"),
        ("offset", "", "int_parsing"),
        ("offset", "-1", "greater_than_equal"),
    ],
)
def test_list_items_invalid_params(param: str, value: str, error_type: str) -> None:
    response = client.get("/items", params={param: value})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["type"] == error_type
    assert error["loc"] == ["query", param]
