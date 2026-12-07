# Backend (FastAPI + PostgreSQL)

## Run

```bash
docker compose up -d db          # from repo root
python -m venv .venv
source .venv/Scripts/activate    # .venv/bin/activate on Linux/macOS
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Lint and test (same commands CI runs):

```bash
pip install -r requirements-dev.txt
ruff check app tests
pytest
```

Tests use a throwaway SQLite database by default. To run them against PostgreSQL:

```bash
TEST_DATABASE_URL=postgresql+psycopg://hotel:hotel@localhost:5432/hotel_ai_test pytest
```

On startup the app creates all tables and seeds:

- users `admin@hotel.ai / admin123` and `staff@hotel.ai / staff123`
- camera **Main Hall CCTV** (`source: "0"`)
- tables `T-01 … T-08`

## Key endpoints

| Method | Path | Auth | Purpose |
| ------ | ---- | ---- | ------- |
| POST | `/api/v1/auth/login` | — | OAuth2 password form → JWT |
| GET | `/api/v1/auth/me` | user | Current profile |
| GET | `/api/v1/tables` | user | All tables (filter `?status=DIRTY`) |
| POST/PATCH | `/api/v1/tables…` | admin | Manage tables |
| POST | `/api/v1/tables/{id}/clean` | user | Confirm cleaned → `CLEAN` |
| POST | `/api/v1/tables/{id}/request-cleaning` | user | Flag dirty + create task |
| GET/POST/PATCH/DELETE | `/api/v1/cameras…` | user/admin | Camera sources |
| POST | `/api/v1/detections/batch` | `X-API-Key` | Detector ingestion |
| GET | `/api/v1/detections/recent` | user | Audit feed |
| GET/PATCH | `/api/v1/tasks…` | user | Cleaning workflow |
| GET | `/api/v1/dashboard/summary` | user | Status counts |
| WS | `/api/v1/ws/tables?token=JWT` | JWT | Live `snapshot` / `table_update` / `task_update` |

## Schema changes

There is no Alembic setup yet: `create_all` runs on startup. Before the first schema
change in a shared database, add Alembic (`alembic init`) so migrations are tracked.

## Manual detector test

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login \
  -d 'username=admin@hotel.ai&password=admin123' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -X POST localhost:8000/api/v1/detections/batch \
  -H "X-API-Key: dev-detector-key" -H 'Content-Type: application/json' \
  -d '{"camera_id":1,"tables":[{"table_number":"T-01","people":2,"plates":3,"food":true,"confidence":0.9}]}'
```
