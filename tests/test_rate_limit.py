from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.main import app, webhook_limiter

EVENT = {"type": "item.created"}


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(webhook_limiter, "clock", fake)
    return fake


@pytest.fixture(autouse=True)
def reset_limiter() -> Iterator[None]:
    webhook_limiter.reset()
    yield
    webhook_limiter.reset()


def client_from(host: str, asgi_app=app) -> TestClient:
    return TestClient(asgi_app, client=(host, 50000))


def use_quota(client: TestClient, headers: dict[str, str] | None = None) -> None:
    for _ in range(10):
        response = client.post("/webhook", json=EVENT, headers=headers)
        assert response.status_code == 202


def test_eleventh_request_is_rejected(clock: FakeClock) -> None:
    client = client_from("192.0.2.1")
    use_quota(client)

    response = client.post("/webhook", json=EVENT)

    assert response.status_code == 429
    assert response.json() == {"detail": "Rate limit exceeded"}
    assert response.headers["retry-after"] == "60"


def test_other_client_is_unaffected(clock: FakeClock) -> None:
    use_quota(client_from("192.0.2.1"))

    use_quota(client_from("192.0.2.2"))


def test_quota_returns_after_the_window(clock: FakeClock) -> None:
    client = client_from("192.0.2.1")
    use_quota(client)

    clock.now += 59.5
    response = client.post("/webhook", json=EVENT)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "1"

    # The rejected request above must not count against the new window.
    clock.now += 0.5
    use_quota(client)
    assert client.post("/webhook", json=EVENT).status_code == 429


def test_window_slides(clock: FakeClock) -> None:
    client = client_from("192.0.2.1")
    assert client.post("/webhook", json=EVENT).status_code == 202
    clock.now += 30
    for _ in range(9):
        assert client.post("/webhook", json=EVENT).status_code == 202

    clock.now += 30
    assert client.post("/webhook", json=EVENT).status_code == 202
    response = client.post("/webhook", json=EVENT)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"


@pytest.mark.parametrize("body", [b"{}", b"not json"])
def test_invalid_requests_count(clock: FakeClock, body: bytes) -> None:
    client = client_from("192.0.2.1")
    headers = {"content-type": "application/json"}
    for _ in range(10):
        response = client.post("/webhook", content=body, headers=headers)
        assert response.status_code == 422

    assert client.post("/webhook", content=body, headers=headers).status_code == 429


def test_other_endpoints_are_not_limited(clock: FakeClock) -> None:
    client = client_from("192.0.2.1")
    use_quota(client)

    for _ in range(11):
        assert client.get("/health").status_code == 200
        assert client.get("/items/1").status_code == 200


def test_untrusted_forwarded_for_is_ignored(clock: FakeClock) -> None:
    proxied = ProxyHeadersMiddleware(app, trusted_hosts="127.0.0.1")
    client = client_from("192.0.2.1", proxied)
    use_quota(client, {"x-forwarded-for": "198.51.100.1"})

    response = client.post(
        "/webhook", json=EVENT, headers={"x-forwarded-for": "198.51.100.2"}
    )

    assert response.status_code == 429


def test_trusted_proxy_separates_clients(clock: FakeClock) -> None:
    proxied = ProxyHeadersMiddleware(app, trusted_hosts="127.0.0.1")
    client = client_from("127.0.0.1", proxied)
    use_quota(client, {"x-forwarded-for": "198.51.100.1"})

    use_quota(client, {"x-forwarded-for": "198.51.100.2"})


def test_idle_clients_are_forgotten(clock: FakeClock) -> None:
    client_from("192.0.2.1").post("/webhook", json=EVENT)
    clock.now += 60

    client_from("192.0.2.2").post("/webhook", json=EVENT)

    assert list(webhook_limiter._hits) == ["192.0.2.2"]
