# Deployment

No automatic deployment is configured. Deploy only after explicitly authorising it.

## Local development

```bash
cp .env.example .env
# fill TOKEN_ENCRYPTION_KEY (and optionally Google credentials)
docker compose up --build
```

Frontend: http://127.0.0.1:3000 · Backend: http://127.0.0.1:8000/docs · Health: `/health`

Without Redis, `dispatch_scan` logs a warning and runs scans in a local daemon thread. This is a dev fallback, not a distributed queue.

## Vercel (frontend)

- Framework preset: Next.js.
- Build command: `npm run build` (run from `frontend/`; set the Vercel root directory to `frontend`).
- Environment variable: `API_URL=https://your-api.onrender.com`.
- The Next.js rewrite sends `/api/v1/*` to that backend, so session cookies stay same-origin and no secrets are exposed to the browser.
- Set `SESSION_COOKIE_SECURE=true` on the backend when serving over HTTPS.

## Render (backend API)

- Runtime: Python 3.12. Build: `pip install -r requirements.txt`.
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Health check path: `/health`.
- Environment: copy production values from `.env.example`. Set `ENVIRONMENT=production`, `FRONTEND_URL` to the Vercel URL, `CORS_ORIGINS` to the same URL, `BACKEND_URL` to the Render URL.
- Set `GOOGLE_REDIRECT_URI` to `https://your-api.onrender.com/api/v1/auth/google/callback` and register it in Google Cloud Console.
- Use PostgreSQL (`DATABASE_URL=postgresql+psycopg://...`) for anything beyond a single-instance demo. A managed Redis instance is required for Celery.
- Mount a private volume for `TEMP_DIR`. It must not be publicly served.

## Render (background worker)

- Same image/build as the API.
- Start: `celery -A app.workers.celery_app:celery_app worker --loglevel=info --concurrency=2`.
- Start a second service for beat: `celery -A app.workers.celery_app:celery_app beat --loglevel=info` (runs the cleanup task every 15 minutes).
- Both must share `DATABASE_URL`, `TEMP_DIR`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` and the model configuration with the API.

## Postgres (optional compose profile)

```bash
docker compose --profile postgres up --build
# then set DATABASE_URL=postgresql+psycopg://apf:apf@postgres:5432/apf
```

Schema creation uses `Base.metadata.create_all` at startup. There are no destructive migrations. For production schema changes, add Alembic migrations before release.

## Production checklist

- [ ] `TOKEN_ENCRYPTION_KEY` is a stable Fernet key stored only on the server.
- [ ] `SESSION_COOKIE_SECURE=true`, HTTPS everywhere.
- [ ] `CORS_ORIGINS` limited to the Vercel domain.
- [ ] Google OAuth test users removed / app published after verification.
- [ ] Commercially licensed face model weights installed and licence archived.
- [ ] Celery worker + beat running against the same Redis and Postgres.
- [ ] `/health` monitored; structured logs collected; error reporting configured.
- [ ] Retention values reviewed (`REFERENCE_RETENTION_MINUTES`, `MATCH_GALLERY_RETENTION_MINUTES`).
