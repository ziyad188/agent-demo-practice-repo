import tomllib
from pathlib import Path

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

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"
VERSION: str = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]["version"]

app = FastAPI(title="Agent Demo Practice API", version=VERSION)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/version")
async def version() -> dict[str, str]:
    return {"version": app.version}


@app.get("/items/{item_id}")
async def get_item(item_id: int) -> Item:
    item = ITEMS.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
