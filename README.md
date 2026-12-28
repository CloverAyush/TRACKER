# TRACKER

TRACKER is a FastAPI backend with a React + Vite frontend for priority-based task tracking.

## Environment variables

Backend variables are documented in [.env.example](./.env.example):

- `DATABASE_URL`: Supabase PostgreSQL connection string. The backend accepts the usual `postgresql://` form and uses the `postgresql+psycopg://` SQLAlchemy dialect internally.
- `SECRET_KEY`: long random JWT signing secret.
- `CORS_ORIGINS`: comma-separated browser origins, including the deployed Vercel URL.
- `ENVIRONMENT`: use `development` locally and `production` on Render.

Frontend uses `frontend/.env.example`:

- `VITE_API_URL`: public Render backend URL, for example `https://tracker-api.onrender.com`.

Never expose `DATABASE_URL` or `SECRET_KEY` to the frontend. `.env` files are ignored by Git.

## Local development

The backend keeps the existing SQLite fallback when `ENVIRONMENT` is not production or staging and `DATABASE_URL` is not set.

```bash
cp .env.example .env
# Set SECRET_KEY in .env. Leave DATABASE_URL blank to use local SQLite.

./.venv/bin/pip install -r requirements.txt
./.venv/bin/uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

The API is available at `http://127.0.0.1:8000`; the Vite app is available at `http://127.0.0.1:5173`.

## Supabase setup

1. Create a Supabase project.
2. Open the project’s database connection settings and copy a PostgreSQL connection string.
3. Set that value as `DATABASE_URL` in the Render backend environment. The application uses psycopg 3 and SQLAlchemy’s `postgresql+psycopg` dialect.
4. Set a production `SECRET_KEY`, `ENVIRONMENT=production`, and `CORS_ORIGINS` to the Vercel frontend URL.

This is a fresh deployment. On startup, SQLAlchemy creates missing tables with `Base.metadata.create_all`; it does not drop data or run migrations.

## Render backend deployment

Create a Render Python Web Service using the repository root:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

Set `DATABASE_URL`, `SECRET_KEY`, `ENVIRONMENT=production`, and `CORS_ORIGINS` in Render’s environment settings. Use `/health` as the Render health-check path. The health check is unauthenticated and verifies the database with `SELECT 1`.

## Vercel frontend deployment

Import the repository into Vercel and set the project root to `frontend`.

- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_URL=https://<your-render-service>.onrender.com`

The frontend has no client-side URL routes, so Vercel does not need a rewrite rule for the current application. If routing is added later, configure the corresponding SPA rewrite in Vercel without exposing backend secrets.
