from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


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


@app.get("/health")
async def health() -> dict[str, str]:
    """
    \f
    Report that the service is running.
    """
    return {"status": "ok"}


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    """
    \f
    Return the item with the given ID, or 404 if it does not exist.
    """
    item = ITEMS.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.post("/webhook", status_code=202)
async def receive_webhook(event: WebhookEvent) -> dict[str, str]:
    """
    \f
    Accept a webhook event without processing it.
    """
    return {"status": "accepted"}
