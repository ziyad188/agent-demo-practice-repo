from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel


class Item(BaseModel):
    id: int
    name: str
    price: float


ITEMS: dict[int, Item] = {
    1: Item(id=1, name="Keyboard", price=49.99),
    2: Item(id=2, name="Mouse", price=19.99),
    3: Item(id=3, name="Monitor", price=199.99),
}

app = FastAPI(title="Agent Demo Practice API")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items")
async def list_items(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Item]:
    ordered = [ITEMS[item_id] for item_id in sorted(ITEMS)]
    return ordered[offset : offset + limit]


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    item = ITEMS.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
