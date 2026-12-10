# Architecture

```
frontend/            Next.js App Router, TypeScript, Tailwind, Lucide
  app/                 Landing page + /dashboard
  components/landing/  Navbar, Hero, HowItWorks, Features, UseCases, Privacy, FAQ, CTA, Footer
  components/dashboard/ DrivePanel, SelfiePanel, ScanPanel, ResultsGallery
  lib/                 Typed API client and models
  e2e/                 Playwright specs

backend/             FastAPI, SQLAlchemy, OpenCV, Celery
  app/core/            Config, security (Fernet/CSRF/signed image links), structured logging, deps
  app/db/              Session, models
  app/modules/auth/     Google OAuth state, exchange, refresh, encrypted storage, revoke
  app/modules/drive/    Folder link parsing, folder/image listing, streamed downloads
  app/modules/selfie/   Upload validation, quality checks, temporary storage
  app/modules/recognition/ Replaceable FaceProvider interface + implementations
  app/modules/scan/     Job creation, runner, dispatch, progress
  app/modules/results/  Signed short-lived image access, review actions
  app/modules/cleanup/  Verified deletion service
  app/workers/          Celery app, scan + cleanup tasks
  tests/                Pytest suite (Google API mocked)
```

## Request flow

1. Browser loads Next.js. `/api/v1/*` is rewritten to the FastAPI backend (same-origin cookies, no CORS exposure).
2. `/api/v1/csrf` creates a server-side session (HttpOnly cookie) and returns a CSRF token.
3. Connect button navigates to `/api/v1/auth/google/start` → Google consent → callback → dashboard. Tokens are encrypted in the database.
4. Drive endpoints list folders/images with pagination using the stored credentials. Images are streamed to server-side temporary files only when scanned — never bundled into the browser.
5. Selfie upload validates format and size, normalises EXIF orientation, checks quality and extracts a temporary embedding.
6. Scan job dispatch uses Celery (Redis). If the broker is unreachable in local dev, a logged fallback thread runs the same runner.
7. Progress is read from `scan_jobs` in the database (never from fabricated timers).
8. Results are served only through signed, expiring links tied to the session; review actions are CSRF-protected.
9. Cleanup removes expired selfies, embeddings, match files and metadata, then verifies deletion.

## Future-compatible seams (not implemented)

- `FaceProvider` interface — swap models without changing the pipeline.
- One module per cloud provider — `drive/` can be mirrored by a future `onedrive/`.
- Database schema supports multiple `reference_images` per session, but this MVP only uses one.
- Review status on matches supports future couple/family/any-subset workflows.
- API version prefix `/api/v1` allows a mobile client to use the same contract.

No nonfunctional buttons for future features are present. OneDrive, accounts, billing, workspaces, share links and cloud export are deliberately absent.
