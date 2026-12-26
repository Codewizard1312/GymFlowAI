# GymFlow AI — Deployment Guide

## Architecture
- **Frontend:** Next.js 15 App Router deployed on **Vercel** (`frontend/` root directory).
- **Backend API:** FastAPI + Uvicorn container deployed on **Render** (`render.yaml` / `backend/Dockerfile`).
- **Database:** **Supabase PostgreSQL 17** with strict Row Level Security (`supabase/migrations/0001_initial_schema.sql`).
- **Local Stack:** `docker-compose up --build` (Postgres 16 + FastAPI + Next.js).

## 1. Local Docker Deployment
```bash
docker compose up --build
```
- Web UI: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger OpenAPI: `http://localhost:8000/docs`
- Health / Readiness: `http://localhost:8000/health` and `/ready`

## 2. Backend Deployment (Render Blueprint)
1. Push repository to GitHub.
2. In Render Dashboard → **New + → Blueprint**, select the repo. `render.yaml` automatically configures the Docker web service (`rootDir: backend`, `healthCheckPath: /health`).
3. Supply secret env vars (`DATABASE_URL`, `CORS_ORIGINS`, optional provider keys).
4. During Docker build, `python ml/train_churn_model.py` generates `churn_model.joblib` and `model_metrics.json`.
5. Confirm `GET https://<api-url>/ready` returns `{"status": "ready", "database_connected": true, "ml_model_loaded": true}`.

## 3. Frontend Deployment (Vercel)
1. Import the GitHub repo into Vercel.
2. Set **Root Directory** to `frontend`.
3. Add `NEXT_PUBLIC_API_URL=https://<api-url>`.
4. Deploy. `frontend/vercel.json` specifies `framework: nextjs` and `npm run build`.

## 4. Production Safety Guards
At startup, `Settings.validate_production_safety()` refuses to boot if `ENVIRONMENT=production` and:
- `JWT_SECRET_KEY` is missing, default, or shorter than 32 chars
- `DATABASE_URL` points to SQLite
- `CORS_ORIGINS` contains wildcard `*`