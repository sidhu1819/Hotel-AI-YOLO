# API reference

Base URL: `http://localhost:8000/api/v1` — interactive docs at `/docs`.

Authentication is a JWT bearer token from `POST /auth/login` (OAuth2 password form):

```bash
curl -X POST localhost:8000/api/v1/auth/login \
  -d 'username=admin@hotel.ai&password=admin123'
# -> { "access_token": "...", "token_type": "bearer", "user": {...} }
```

The detector uses `X-API-Key` (shared secret) instead of a user token.

## Auth

| Method | Path | Role | Body |
| ------ | ---- | ---- | ---- |
| POST | `/auth/login` | — | form: `username`, `password` |
| GET | `/auth/me` | any | — |

## Tables

| Method | Path | Role | Notes |
| ------ | ---- | ---- | ----- |
| GET | `/tables` | any | `?status=OCCUPIED\|EMPTY\|DIRTY\|CLEAN` |
| POST | `/tables` | admin | `table_number`, `name`, `capacity`, `section`, `camera_id` |
| PATCH | `/tables/{id}` | admin | metadata only, not status |
| POST | `/tables/{id}/clean` | any | staff confirmation → `CLEAN`, closes open tasks |
| POST | `/tables/{id}/request-cleaning` | any | flags `DIRTY`, creates a task if none open |

Status is never set directly through PATCH — it comes from detections or the two
actions above (see `docs/architecture.md` §3).

## Detections (detector service only)

`POST /detections/batch` — header `X-API-Key`.

```json
{
  "camera_id": 1,
  "captured_at": "2026-12-07T12:00:00Z",
  "tables": [
    { "table_number": "T-01", "people": 2, "plates": 3, "food": true, "confidence": 0.87 }
  ]
}
```

Response:

```json
{
  "camera_id": 1,
  "received": 1,
  "updated": 1,
  "results": [
    { "table_number": "T-01", "table_id": 1, "previous_status": "OCCUPIED", "status": "DIRTY" }
  ]
}
```

Unknown `table_number` values are ignored (counted in `received`, not in `updated`).

`GET /detections/recent?limit=50` — audit trail for any signed-in user.

## Cleaning tasks

| Method | Path | Role | Notes |
| ------ | ---- | ---- | ----- |
| GET | `/tasks?only_open=true` | any | staff see unassigned + own tasks |
| PATCH | `/tasks/{id}` | any | `{ "status": "in_progress" \| "completed" \| "cancelled" }` |

Starting a task assigns it to the caller. Completing it sets the table to `CLEAN`.

## Cameras

| Method | Path | Role |
| ------ | ---- | ---- |
| GET | `/cameras` | any |
| POST | `/cameras` | admin |
| PATCH | `/cameras/{id}` | admin |
| DELETE | `/cameras/{id}` | admin |

## Dashboard

`GET /dashboard/summary` → counts per status, active cameras, open tasks.

## WebSocket

```
ws://localhost:8000/api/v1/ws/tables?token=<JWT>
```

Server → client frames:

```json
{ "type": "snapshot", "tables": [ { "id": 1, "table_number": "T-01", "status": "CLEAN", ... } ] }
{ "type": "table_update", "table": { ... } }
{ "type": "task_update", "task": { ... } }
```

`snapshot` is sent once after connecting. Clients send nothing; the server closes
idle/dead sockets on ping failure. A malformed or missing token closes with code
`1008`.
