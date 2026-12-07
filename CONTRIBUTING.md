# Development & rules guide

Everything a new team member needs to run the system locally and contribute without
breaking it. Read sections 1–4 to get running; sections 7–9 are the rules and recipes.

---

## 1. What you need installed

| Tool | Version | Why |
| ---- | ------- | --- |
| Python | 3.13 (3.12+ works) | backend, detector |
| Node.js | 20+ | frontend |
| Docker Desktop | any recent | PostgreSQL in one command |
| Git | any | version control |

You do **not** need a GPU or a camera to run the app. The detector has a `--mock` mode.

Check your machine:

```bash
python --version && node -v && npm -v && docker -v && git --version
```

> All commands below are for **Git Bash** on Windows. On macOS/Linux use the same
> commands but activate the venv with `source .venv/bin/activate`.

---

## 2. First-time setup

### 2.1 Clone

```bash
git clone https://github.com/sidhu1819/Hotel-AI-YOLO.git
cd Hotel-AI-YOLO
```

### 2.2 Start PostgreSQL

```bash
docker compose up -d db
```

If Docker is not available, install PostgreSQL 16 locally and create the database
`hotel_ai` with user `hotel` / password `hotel`, then skip this command.

### 2.3 Backend

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Leave it running. On first start it creates all tables and seeds demo data.

### 2.4 Frontend (new terminal)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### 2.5 Detector (new terminal)

Full YOLO mode needs ~2 GB of PyTorch and a camera. Start with mock mode:

```bash
cd detector
python -m venv .venv
source .venv/Scripts/activate
cp .env.example .env
pip install -r requirements.txt   # skip the first time if only using --mock below
```

`--mock` still needs `requests`, `pyyaml` and `python-dotenv`, which come from the
same `requirements.txt`. If the install is too heavy, install just those three and run
mock mode without PyTorch:

```bash
pip install requests==2.32.3 python-dotenv==1.0.1 PyYAML==6.0.2
python -m detector.main --mock
```

For real inference install the full requirements and use `python -m detector.main`.

### 2.6 Log in

| Role | Email | Password | Lands on |
| ---- | ----- | -------- | -------- |
| Admin | `admin@hotel.ai` | `admin123` | floor stats + camera management |
| Staff | `staff@hotel.ai` | `staff123` | cleaning queue + floor grid |

These are **demo credentials**. They are created by `backend/app/services/seed.py` and
must be changed before any deployment.

---

## 3. Verify your setup works

1. http://localhost:8000/health returns `{"status":"ok"}`.
2. http://localhost:8000/docs lists the API.
3. The dashboard shows 8 tables and a green **Live** pill.
4. `python -m detector.main --mock` makes cards flip between Occupied → Dirty → Clean.
5. Backend checks pass:

```bash
cd backend
ruff check app tests
pytest
```

If all five work, your environment is correct.

---

## 4. Day-to-day loop

| Task | Command |
| ---- | ------- |
| Run backend with reload | `uvicorn app.main:app --reload --port 8000` |
| Run frontend | `npm run dev` |
| Type-check + build frontend | `npm run build` |
| Lint backend | `ruff check app tests` |
| Run backend tests | `pytest` |
| Run detector tests | `cd detector && pytest` |
| Lint + test before pushing | `ruff check app tests && pytest` |
| Reset the database | `docker compose down -v && docker compose up -d db` |
| Mock detections | `python -m detector.main --mock` |

Useful env vars (see `backend/.env.example`): `DATABASE_URL`, `SECRET_KEY`,
`DETECTOR_API_KEY`, `CORS_ORIGINS`, `SEED_*`. Frontend: `VITE_API_URL` (defaults to
`http://localhost:8000`). Detector: `BACKEND_URL`, `DETECTOR_API_KEY`, `YOLO_WEIGHTS`,
`YOLO_DEVICE`, `DETECTION_INTERVAL`, `CAMERAS_CONFIG`.

---

## 5. How the system fits together

```
camera → detector (YOLO) --POST /detections/batch--> backend --WS /ws/tables--> dashboard
                                                        ↓
                                                   PostgreSQL
```

The three services are independent processes:

- **The detector never talks to the browser** and never touches the database.
- **The browser never talks to the detector.**
- **The backend is the only writer** to the database and the only source of WebSocket
  frames.

The full state machine, payload shapes and design rationale are in
[`docs/architecture.md`](docs/architecture.md). Endpoint reference:
[`docs/api.md`](docs/api.md).

Key rule to understand before changing status logic: **detections can only produce
`OCCUPIED`, `DIRTY` or `EMPTY`.** `CLEAN` is set only by a staff action. Do not let the
model set `CLEAN`.

---

## 6. Where things live

| Path | Purpose |
| ---- | ------- |
| `backend/app/models/` | SQLAlchemy tables (`User`, `Camera`, `RestaurantTable`, `DetectionEvent`, `CleaningTask`) |
| `backend/app/schemas/` | Pydantic request/response shapes |
| `backend/app/api/routes/` | one module per feature; routers registered in `main.py` |
| `backend/app/api/deps.py` | auth dependencies (`get_current_user`, `require_admin`, `require_detector`) |
| `backend/app/services/table_state.py` | **the status state machine** + detection ingestion |
| `backend/app/services/realtime.py` | WebSocket connection manager |
| `backend/app/services/seed.py` | demo users, camera, tables |
| `backend/tests/` | pytest API tests |
| `detector/detector/` | camera loop, YOLO wrapper, ROI logic, REST client, mock generator |
| `detector/config/cameras.yaml` | camera sources + table polygons |
| `frontend/src/pages/` | login, admin, staff, cameras |
| `frontend/src/hooks/useLiveTables.ts` | WebSocket subscription + reconnect |
| `frontend/src/api/client.ts` | all REST calls and token storage |
| `.github/workflows/ci.yml` | lint, SQLite tests, Postgres tests, frontend build |

---

## 7. Team rules

### Branches and PRs

- `main` is always deployable. **Do not push directly to `main`.** Work on a branch:
  `feat/cleaning-history`, `fix/ws-reconnect`, `docs/setup-guide`, `chore/bump-deps`.
- Open a pull request. CI must be green: **Backend lint**, **Backend tests (SQLite)**,
  **Backend tests (PostgreSQL)**, **Frontend build**.
- At least one teammate reviews before merging. Keep PRs small — one feature or fix.
- Resolve conflicts by rebasing on `main`, not by force-pushing over someone's work.

### Commits

Prefix your message: `feat:`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`, `refactor:`.
Explain **why**, not just what. Example:

```
fix: close cleaning tasks when a guest is seated at a dirty table

Otherwise tasks stayed open forever when staff skipped the dashboard.
```

**No AI attribution.** Do not add `Co-Authored-By:` lines naming an AI, "Generated
with ..." footers, or any assistant/tool name to commits or PR descriptions. Some AI
agents add these by default — remove them. This rule is also recorded in `AGENTS.md`
so agents follow it automatically.

### Never commit

- `.env` files or any credential/API key (only `.env.example` templates are tracked).
- `*.pt`, `*.onnx`, model weights, `runs/`, `detector/data/` (git-ignored).
- `node_modules/`, `.venv/`, `dist/`, `__pycache__/`, database files.
- Commented-out large blocks of code or debug `print` statements.

---

## 8. Coding conventions

### Backend (Python)

- Ruff config lives in `backend/pyproject.toml` (line length 100, rules `E,F,I,B`).
  Run `ruff check app tests` before every commit.
- Use SQLAlchemy 2.0 typed style: `Mapped[...] = mapped_column(...)`.
- New endpoints go in `app/api/routes/`, prefixed with `/api/v1` automatically.
- Protect endpoints with a dependency: `Depends(get_current_user)`,
  `Depends(require_admin)` or `Depends(require_detector)`. Never leave a data endpoint
  unauthenticated.
- Any change to a table's status or to a task **must** broadcast, or open dashboards
  will show stale data:

  ```python
  await manager.broadcast({"type": "table_update", "table": serialize_table(table)})
  ```

- Serialize table/task data with `serialize_table` / `serialize_task` from
  `services/table_state.py` — don't hand-build dicts in routes.
- Keep routes thin: business rules belong in `services/`.
- Use timezone-aware UTC datetimes (`datetime.now(timezone.utc)`).

### Frontend (TypeScript/React)

- Strict TypeScript; `npm run build` must pass (`tsc --noEmit` runs first).
- All HTTP goes through `src/api/client.ts`; all shared types live in
  `src/api/types.ts`. Do not call `fetch` directly from a component.
- Live table data comes only from `useLiveTables()`. Don't poll tables with REST in
  parallel — you will get flicker and races.
- Use Tailwind utility classes; the palette is dark slate with emerald/amber/rose
  status colors. Reuse `StatusBadge`, `StatCard`, `TableCard` instead of new variants.
- New pages: create `src/pages/YourPage.tsx`, add a route in `src/App.tsx`, and wrap
  admin-only pages in `<AdminOnly />`.

### Detector (Python)

- Camera settings and ROIs live in `config/cameras.yaml`, not in code.
- The backend `table_number` is the join key — keep it identical in both places.
- Class mapping belongs in `inference.py`; aggregation in `status.py`; keep
  `pipeline.py` about capture/loop concerns only.
- Never hardcode the backend URL or API key; use settings from `.env`.

---

## 9. Recipes

### Add a backend endpoint

1. Add/extend a Pydantic schema in `app/schemas/`.
2. Add the route in the matching `app/api/routes/*.py` with an auth dependency.
3. If it changes table/task state, call `await manager.broadcast(...)` after commit.
4. If it's a new router module, register it in `app/main.py`.
5. Add a test in `backend/tests/` and run `pytest`.

### Add a table

```bash
curl -X POST localhost:8000/api/v1/tables \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"table_number":"T-09","name":"Table 9","capacity":4,"section":"Terrace","camera_id":1}'
```

Then add a matching `T-09` polygon under the camera in
`detector/config/cameras.yaml`. Without an ROI the detector will never see that table.

### Point the system at a real camera

1. Add the camera via the admin **Cameras** page (or `POST /api/v1/cameras`) and note
   its `id`.
2. Add the same `id` to `detector/config/cameras.yaml` with the RTSP URL and table
   polygons.
3. Grab a still frame from the stream and pick polygon corners as fractions of the
   frame (`x`, `y` in 0–1). Use the **bottom-centre** of a detection as the anchor.
4. Restart the detector and confirm counts change on the dashboard.

### Change the status logic

Edit `infer_status()` in `backend/app/services/table_state.py`, then:

- Keep the `CLEAN`-only-by-staff rule.
- Update `docs/architecture.md` §3 (the diagram and rules) in the same PR.
- Add a test in `test_detections.py` or `test_tables_tasks.py`.

### Change the database schema

There are no migrations yet (`create_all` on startup). Before your first schema change
on a shared database, add Alembic:

```bash
cd backend && pip install alembic && alembic init migrations
```

and generate a migration in the same PR that changes the models. Never edit a live
table by hand.

### Add a task field or workflow state

`CleaningTask` lives in `app/models/cleaning_task.py`; statuses in
`app/models/enums.py`. If you add a `TaskStatus`, update:

- `backend/app/models/enums.py`
- the transition handling in `routes/tasks.py`
- `OPEN_TASK_STATES` in `services/table_state.py` if it counts as "open"
- the badge/filter UI in `StaffDashboard.tsx`

---

## 10. Testing expectations

- Backend changes need a pytest test. Tests run against a throwaway SQLite DB by
  default; CI also runs them against PostgreSQL 16.
- Fixtures in `tests/conftest.py` provide `client`, `admin_headers`, `staff_headers`,
  `detector_headers`.
- Each test that changes state should use its own table number (`T-01`…`T-08` are used
  by existing tests, so pick distinct ones) because the database is shared for the
  session.
- Run against PostgreSQL locally (optional):

  ```bash
  TEST_DATABASE_URL=postgresql+psycopg://hotel:hotel@localhost:5432/hotel_ai_test pytest
  ```

- Detector unit tests cover config parsing, ROI assignment and per-table aggregation:
  `cd detector && pytest` (install `detector/requirements-dev.txt`; no PyTorch needed).
  They do **not** cover live inference — for that, run `python -m detector.main --mock`
  and confirm the dashboard reacts.
- The UI still has no automated tests. Click through the flow in a browser — compiling
  is not proof it works.

---

## 11. Secrets and safety

- Change `SECRET_KEY` and `DETECTOR_API_KEY` from their demo values before any shared
  or public deployment. The detector's `DETECTOR_API_KEY` must match the backend's.
- JWTs are stored in `localStorage` for simplicity; don't put anything sensitive in
  them. They expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (12 hours by default).
- `CORS_ORIGINS` should list only the frontend origins you actually use.
- The WebSocket authenticates with a query-param token (browsers can't send headers on
  WS); avoid logging full URLs in production.
- Camera credentials inside RTSP URLs are secrets. Keep them in `cameras.yaml`
  locally and don't commit a real password.

---

## 12. Troubleshooting

| Symptom | Cause / fix |
| ------- | ----------- |
| Backend exits on start: `connection refused` | Postgres is down — `docker compose up -d db` |
| `password authentication failed for user "hotel"` | `DATABASE_URL` doesn't match `docker-compose.yml` |
| Dashboard shows "Reconnecting…" forever | backend not running, or token expired — sign out/in |
| CORS error in browser console | add your origin to `CORS_ORIGINS` in `backend/.env` |
| `401 Invalid detector API key` | detector `.env` key ≠ backend `.env` key |
| Detections report 0 people | ROIs don't overlap the camera view; recheck polygon coordinates |
| `Camera 1 unavailable` | webcam busy, wrong index, or unreachable RTSP URL |
| Tables list empty | first startup seed didn't run — check backend logs / DB connection |
| `docker: cannot connect ... dockerDesktopLinuxEngine` | start Docker Desktop |
| Frontend changes not visible | dev server running? hard refresh; check `VITE_API_URL` |
| `ModuleNotFoundError: app` | run `uvicorn` from inside `backend/`, with venv active |

---

## 13. Definition of done

A change is ready to merge when:

- [ ] It does what the issue says, with no unrelated edits.
- [ ] `ruff check app tests` passes (backend).
- [ ] `pytest` passes, with a test for new backend behavior.
- [ ] `npm run build` passes (frontend).
- [ ] Table/task state changes broadcast over WebSocket.
- [ ] `docs/architecture.md` or `docs/api.md` updated if behavior or the API changed.
- [ ] No secrets, model weights or generated files in the diff.
- [ ] CI is green and a teammate has reviewed the PR.
