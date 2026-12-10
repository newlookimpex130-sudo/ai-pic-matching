# AI Photo Finder — Phase 1 MVP

**Find Every Moment. Find Every Face.**

A working, responsive photo finder: connect Google Drive, pick an authorized folder, add a reference selfie, scan in the background, and review matching photographs. No application accounts, no login, no billing.

## Quick start

```bash
cp .env.example .env
# Generate a key: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Set TOKEN_ENCRYPTION_KEY in .env
docker compose up --build
```

Open http://127.0.0.1:3000. The API docs are at http://127.0.0.1:8000/docs.

Without Google credentials the dashboard shows a clear configuration message — it does not pretend the connection worked. See [docs/GOOGLE_OAUTH_SETUP.md](docs/GOOGLE_OAUTH_SETUP.md) to enable the real flow.

## Manual start (no Docker)

```bash
cd backend
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

`frontend/next.config.mjs` proxies `/api/v1/*` to `API_URL` (default `http://127.0.0.1:8000`), so the browser only talks to `localhost:3000`.

## Tests

```bash
cd backend && python -m pytest -q          # mocked Google API, no credentials needed
cd frontend && npm run typecheck && npm run build
cd frontend && npx playwright test          # requires playwright browsers
```

## Key properties

- Official Google OAuth 2.0 for Drive only; state validation, CSRF, encrypted tokens, refresh, revoke.
- Read-only Drive scope; folder links are validated against the user's own authorization.
- Background scanning with real progress, retry, cancellation and pagination.
- Replaceable AI provider interface; dlib weights are not bundled and must be licensed by the operator.
- Temporary selfies and embeddings with verified cleanup; no permanent biometric profiles.
- Short-lived, session-scoped image URLs; no public image endpoints.
- Structured JSON logs with no biometric data.

## Documentation

- [Google OAuth setup](docs/GOOGLE_OAUTH_SETUP.md)
- [Model licensing](docs/MODEL_LICENSING.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Project status](PROJECT_STATUS.md)
