from typing import Any

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel

from app.rate_limit import SlidingWindowLimiter, rate_limited_route


class Item(BaseModel):
    id: int
    name: str
    price: float


class WebhookEvent(BaseModel):
    type: str
    data: dict[str, Any] = {}


ITEMS: dict[int, Item] = {
    1: Item(id=1, name="Keyboard", price=49.99),
    2: Item(id=2, name="Mouse", price=19.99),
    3: Item(id=3, name="Monitor", price=199.99),
}

app = FastAPI(title="Agent Demo Practice API")

webhook_limiter = SlidingWindowLimiter(limit=10, window=60)
webhook_router = APIRouter(route_class=rate_limited_route(webhook_limiter))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    item = ITEMS.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@webhook_router.post("/webhook", status_code=202)
async def receive_webhook(event: WebhookEvent) -> dict[str, str]:
    return {"status": "accepted"}


app.include_router(webhook_router)
