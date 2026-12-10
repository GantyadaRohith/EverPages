# EverPages — Development Status

**Last updated:** 2026-12-10
**Current milestone:** Milestone 2 — Authentication (complete)
**Next milestone:** Milestone 3 — Diaries and contributions (not started)

## Completed in Milestone 1 — foundation

Backend

- [x] FastAPI application factory with async lifespan management
- [x] PyMongo Async (`AsyncMongoClient`) connection manager with graceful shutdown
- [x] MongoDB settings from environment variables
- [x] Pydantic v2 settings with validation (Argon2, session, cookie, CORS, Mongo)
- [x] Structured JSON logging with request ids (console format in development)
- [x] Centralized exception handling with one error envelope
- [x] CORS from `CORS_ORIGINS`
- [x] API versioning at `/api/v1`
- [x] Swagger UI at `/docs`, OpenAPI at `/openapi.json`
- [x] Health endpoints: `GET /api/v1/health`, `GET /api/v1/health/database`
- [x] Collection specs and index module for all ten collections
- [x] Unique, compound, partial and TTL indexes
- [x] Pydantic document models with UTC timestamps and ObjectId references
- [x] Repository layer (base, users, sessions, verification tokens)
- [x] Argon2id hashing, opaque session tokens (hashes stored)
- [x] Request-id and security-header middleware

Frontend

- [x] React + TypeScript + Vite project
- [x] Tailwind CSS with the EverPages palette and paper treatment
- [x] shadcn/ui setup (`components.json`, `cn`, button/card/badge/input)
- [x] Framer Motion on the landing page and status cards
- [x] React Router with root layout, home, connection check, 404
- [x] Typed API client with errors, timeout and cookie credentials
- [x] Environment-based configuration
- [x] Temporary connectivity test page

Project

- [x] `.gitignore`, `.env.example`, `Makefile`, PowerShell/sh dev scripts
- [x] README, architecture and database docs
- [x] Deployment guide for Vercel + Render + Atlas, `render.yaml`, `frontend/vercel.json`
- [x] Git repository initialised and pushed to GitHub

## Completed in Milestone 2 — authentication

- [x] `POST /api/v1/auth/register` — creates the user, hashes with Argon2id,
      opens a session, sets the cookie, issues a verification token
- [x] `POST /api/v1/auth/login` — verifies the password, updates `last_login_at`,
      sets the cookie
- [x] `POST /api/v1/auth/logout` — deletes the session record, clears the cookie
- [x] `GET /api/v1/auth/me` — resolves the cookie to the current user
- [x] `POST /api/v1/auth/verify-email` — single-use, expiring token
- [x] `POST /api/v1/auth/password-reset/request` — same answer for unknown emails
- [x] `POST /api/v1/auth/password-reset/confirm` — new hash, revokes all sessions
- [x] `get_current_user` dependency and 401 envelope
- [x] Cookie policy: `HttpOnly`, `SameSite` from settings, `Secure` from settings;
      startup refuses `SameSite=None` without `Secure`, and insecure cookies in production
- [x] No password hash or raw token in any response
- [x] Tests for register, duplicates, validation, login, me, logout,
      verification, reset, and OpenAPI coverage

## Test results

| Suite | Command | Result |
| --- | --- | --- |
| Backend | `python -m pytest` | 30 passed |
| Frontend | `npm test` | 6 passed (2 files) |
| Frontend typecheck | `npx tsc -b` | clean |
| Frontend build | `npm run build` | success |
| Database | `scripts/init_db.py` | 10 collections, 35 indexes |
| Live API | `curl /api/v1/health` | 200, `status: ok` |
| Live database | `curl /api/v1/health/database` | 200, `connected: true` |
| CORS | preflight from `http://127.0.0.1:5173` | 200, origin and credentials allowed |
| Browser | `/connection` in Chromium | API “Online”, MongoDB “Connected” |

Backend tests use the `everpages_test` database and skip DB tests when no
server is reachable. No test mocks MongoDB.

## Pending

- Milestone 3: diary CRUD, contribution submission, ownership checks
- Frontend auth screens (register, login, account) and session-aware routing
- Email delivery for verification and password reset (currently logged in dev)
- Rate limiting on login, register and reset endpoints
- CSRF protection for cookie-auth writes (double-submit token or strict origin checks)
- Media upload storage and validation
- Time capsule scheduler, future letter delivery job
- Notifications, reports and moderation
- Deployment executed on Render/Vercel/Atlas (guide ready, not run)

## Known issues

- No email provider. Verification and reset tokens appear only in the API log
  when `APP_ENV` is not `production`.
- `SameSite=None` cookies are needed when the UI and API are on different sites
  (Vercel + Render). Some privacy modes block third-party cookies; a shared
  parent domain is the robust choice. See `docs/DEPLOYMENT.md`.
- No rate limiting yet, so login attempts are unlimited.
- Startup does not abort when MongoDB is down unless `MONGODB_REQUIRED=true`.
- Starlette warns that `HTTP_422_UNPROCESSABLE_ENTITY` is renamed; the numeric
  status is unaffected.

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
`email-validator`, `pymongo` (async), `dnspython`, `argon2-cffi`.

Development: `pytest`, `pytest-asyncio`, `httpx`, `vitest`, Testing Library,
`jsdom`, TypeScript, Tailwind, PostCSS, Autoprefixer.

External: MongoDB (local or Atlas). Hosting targets: Vercel, Render.

## Next recommended actions

1. Add frontend auth screens and a session-aware auth context.
2. Add diary CRUD with ownership checks and contribution endpoints.
3. Add rate limiting and CSRF protection before public sign-up.
4. Connect a transactional email provider for verification and reset.
5. Run the deployment guide once and keep a smoke-test checklist.
