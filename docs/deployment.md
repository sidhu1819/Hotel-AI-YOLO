# Deployment guide

## What goes where

| Piece | Host | Why |
| ----- | ---- | --- |
| `frontend/` | **Vercel** | static React SPA, free, global CDN |
| `backend/` | **Render** (free web service) | long-running Uvicorn + WebSocket upgrade support |
| PostgreSQL | **Neon** (free plan) | permanent free Postgres; Render's free DB is deleted after 30 days |
| `detector/` | **on-premise** near the cameras | needs the local network / RTSP streams and a GPU; never expose it publicly |

> **Vercel cannot host the backend.** Vercel runs serverless functions that don't support
> long-lived WebSocket connections or a persistent YOLO process, and it has no access
> to your CCTV network. Vercel is only the frontend.

Resulting URLs:

```
https://hotel-ai.vercel.app      → frontend
https://hotel-ai.onrender.com    → backend (HTTPS + WSS)
aws-1-....neon.tech              → PostgreSQL
```

---

## 1. Create the database (Neon)

1. Sign up at <https://neon.com> → **New Project** → name it `hotel-ai`, region closest to
   your backend.
2. Copy the connection string. It looks like:

   ```
   postgresql://user:password@ep-xxx.aws.neon.tech/neondb?sslmode=require
   ```

3. Add the SQLAlchemy driver prefix — the backend needs `postgresql+psycopg://`:

   ```
   postgresql+psycopg://user:password@ep-xxx.aws.neon.tech/neondb?sslmode=require
   ```

   Keep `?sslmode=require`; Neon rejects plaintext connections.

Tables and demo data are created automatically on the backend's first start.

---

## 2. Deploy the backend (Render)

1. Push this repo to GitHub (already done).
2. In Render: **New → Web Service** → connect the repo.
3. Settings:

   | Field | Value |
   | ----- | ----- |
   | Root Directory | `backend` |
   | Runtime | Python 3 |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
   | Instance Type | Free |

4. Environment variables (Render → Environment):

   | Key | Value |
   | --- | ----- |
   | `DATABASE_URL` | the `postgresql+psycopg://…` string from step 1 |
   | `SECRET_KEY` | long random string, e.g. `python -c "import secrets;print(secrets.token_urlsafe(48))"` |
   | `DETECTOR_API_KEY` | another long random string |
   | `CORS_ORIGINS` | `https://your-app.vercel.app` (add the real domain after step 3) |
   | `SEED_ADMIN_PASSWORD` | a strong password — **not** `admin123` |
   | `SEED_STAFF_PASSWORD` | a strong password — **not** `staff123` |
   | `SEED_ADMIN_EMAIL` / `SEED_STAFF_EMAIL` | your real addresses (optional) |

   The `SEED_*` values only apply while the `users` table is empty, i.e. on the very
   first boot. Set them **before** the first deploy, otherwise the demo passwords are
   live on the internet.

5. Deploy, then open `https://<service>.onrender.com/health` — it must return
   `{"status":"ok"}`.

### Free-tier behaviour to expect

- The service **sleeps after 15 minutes with no inbound traffic** (HTTP or WebSocket)
  and takes ~1 minute to wake. The dashboard's WebSocket reconnects every 3 s, so it
  recovers on its own — the first load after idle is just slow.
- 750 instance hours/month, enough for one service running permanently.
- WebSockets are supported; Render does not cap connection duration.

If the free tier is too slow for a demo, the paid `$7/month` plan never sleeps.

---

## 3. Deploy the frontend (Vercel)

### Option A — dashboard (recommended for the team)

1. <https://vercel.com/new> → import the GitHub repo.
2. **Root Directory:** `frontend` (important — the repo root has no `package.json`).
3. Framework preset: **Vite**. Build `npm run build`, output `dist` (already in
   `frontend/vercel.json`).
4. **Environment Variables** → add for Production (and Preview):

   ```
   VITE_API_URL = https://<your-backend>.onrender.com
   ```

   `VITE_*` variables are baked in **at build time**. If you add or change it, you must
   redeploy. Without it the bundle falls back to `http://localhost:8000` and every
   request fails in the browser.
5. Deploy. Copy the production URL.

### Option B — CLI

```bash
cd frontend
npx vercel login            # opens the browser / emails a code
npx vercel link             # create or attach the project
npx vercel env add VITE_API_URL production
#   paste: https://<your-backend>.onrender.com
npx vercel --prod
```

`vercel` writes a `.vercel/` folder locally; it is git-ignored.

`frontend/vercel.json` adds a rewrite to `/index.html` so deep links and refreshes
work on the SPA (React Router).

---

## 4. Close the CORS loop

1. Copy the final Vercel domain (`https://something.vercel.app`).
2. Render → backend → Environment → set
   `CORS_ORIGINS=https://something.vercel.app` (comma-separate preview/custom domains).
3. Save; Render redeploys automatically.
4. Reload the site, sign in, and confirm the **Live** pill turns green.

WebSocket URL: the frontend derives it from `VITE_API_URL` by swapping `http` → `ws`,
so an HTTPS backend automatically yields `wss://…` — no extra variable.

---

## 5. Run the detector against production

The detector stays at the hotel, next to the cameras. It only needs outbound HTTPS.

```bash
cd detector
source .venv/Scripts/activate

# detector/.env
# BACKEND_URL=https://<your-backend>.onrender.com
# DETECTOR_API_KEY=<same value as Render's DETECTOR_API_KEY>

python -m detector.main
```

- Keep camera credentials and ROIs in `detector/config/cameras.yaml` **on that machine**;
  do not commit real RTSP passwords.
- Verify with `python -m detector.main --mock` after pointing at production — mock
  data appearing on the deployed dashboard proves URL + API key + CORS-free server
  path all work.

---

## 6. Verification checklist

- [ ] `GET https://<backend>/health` → `{"status":"ok"}`
- [ ] `GET https://<backend>/docs` loads (Swagger UI)
- [ ] Vercel URL loads the login page; deep link `/cameras` also loads (no 404)
- [ ] Login with the seeded admin account
- [ ] "Live" indicator is green (WebSocket connected)
- [ ] `python -m detector.main --mock` flips a table card within a few seconds
- [ ] Dirty table creates a task; staff "Mark clean" turns it green
- [ ] Browser console has no CORS or mixed-content errors

---

## 7. Costs (as of late 2026)

| Service | Free tier | Notes |
| ------- | --------- | ----- |
| Vercel | Hobby | plenty for a SPA; custom domain free |
| Render | 1 free web service, 750 h/month | sleeps after 15 min idle |
| Neon | 1 GB storage, 100 CU-hours/project/month | permanent, no card required |
| Render Postgres | 1 free DB | **deleted 30 days after creation** — avoid for this project |

---

## 8. Troubleshooting

| Symptom | Fix |
| ------- | --- |
| Login fails with "Failed to fetch" | `VITE_API_URL` missing at build time, or backend asleep — wake `/health` |
| CORS error in console | Vercel domain not in `CORS_ORIGINS`; restart backend after adding |
| "Reconnecting…" forever | backend down/sleeping, or wrong backend URL in the bundle |
| Backend crash: `InvalidPassword` / no such host | `DATABASE_URL` must be `postgresql+psycopg://…?sslmode=require` |
| 502 on Render | check logs: usually `DATABASE_URL` or a missing env var |
| Vercel build fails `tsc: not found` | devDependencies skipped — ensure `NODE_ENV` isn't forced to production in project env |
| Vercel 404 on refresh | `frontend/vercel.json` missing or project root set to repo root |
| Detector `401 Invalid detector API key` | `DETECTOR_API_KEY` differs between `detector/.env` and Render |
| Detector posts but nothing updates | it points at `localhost` instead of the deployed backend |

---

## 9. Before you share the link

- Rotate the demo passwords (see `SEED_*` above) or delete the demo users.
- Set a unique `SECRET_KEY`; changing it invalidates existing logins.
- Replace `DETECTOR_API_KEY` in both Render and the detector `.env` together.
- Keep `CORS_ORIGINS` restricted to your real frontend domains.
- Free Render instances are not production-grade; treat this as a demo/staging setup.
