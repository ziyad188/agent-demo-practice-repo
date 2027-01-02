from fastapi import FastAPI, HTTPException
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


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    item = ITEMS.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.delete("/items/{item_id}", status_code=204)
async def delete_item(item_id: int) -> None:
    if ITEMS.pop(item_id, None) is None:
        raise HTTPException(status_code=404, detail="Item not found")
