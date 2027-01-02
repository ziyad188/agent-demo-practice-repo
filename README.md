# Agent Demo Practice API

A small [FastAPI](https://fastapi.tiangolo.com/) service used as a practice target for AI agents.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Returns `{"status": "ok"}`. |
| `GET` | `/items/{item_id}` | Returns an item (`id`, `name`, `price`). Unknown IDs return 404, non-integer IDs return 422. |
| `POST` | `/webhook` | Accepts a JSON event with a string `type` and an optional object `data`. Returns 202 with `{"status": "accepted"}`, or 422 if the body is invalid. |

Items are a fixed, in-memory set (IDs 1 to 3). Webhook events are validated, but not processed or stored. The webhook does not authenticate the sender.

## Prerequisites

- [uv](https://docs.astral.sh/uv/)
- Python 3.12 or newer (`.python-version` selects 3.12; uv can download it if it is missing)

## Setup

From the repository root, install the dependencies, including the development ones:

```sh
uv sync
```

No environment variables or external services are needed.

## Run the service

```sh
uv run uvicorn app.main:app --reload
```

The service listens on <http://127.0.0.1:8000>, with interactive API docs at <http://127.0.0.1:8000/docs>. `--reload` restarts the server when code changes and is meant for development.

```sh
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/items/1
curl -X POST http://127.0.0.1:8000/webhook \
  -H 'Content-Type: application/json' \
  -d '{"type": "item.created", "data": {"id": 1}}'
```

## Run the tests

```sh
uv run pytest
```
