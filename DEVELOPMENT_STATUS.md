# EverPages — Development Status

**Last updated:** 2026-12-10
**Current milestone:** Milestone 4 — Time capsules and future letters (API complete)
**Next milestone:** Milestone 5 — Delivery jobs and notifications (not started)

## Milestone 1 — foundation (complete)

- [x] FastAPI application factory with async lifespan management
- [x] PyMongo Async (`AsyncMongoClient`) connection manager with graceful shutdown
- [x] MongoDB settings, Pydantic v2 settings, structured JSON logging
- [x] Centralized exception handling with one error envelope
- [x] CORS, API versioning at `/api/v1`, Swagger UI
- [x] Health endpoints: `/api/v1/health`, `/api/v1/health/database`
- [x] 35 indexes over ten collections (unique, compound, partial, TTL)
- [x] Document models with UTC timestamps and ObjectId references
- [x] React + TypeScript + Vite, Tailwind paper design, shadcn/ui primitives
- [x] Framer Motion, React Router, typed API client, connectivity page

## Milestone 2 — authentication (complete)

- [x] Register, login, logout, current user
- [x] Email verification and password reset tokens (single use, expiring)
- [x] Argon2id hashing, SHA-256 token hashes, server-side sessions
- [x] HTTP-only cookie with configurable `SameSite` and `Secure`; startup guards
- [x] Password reset revokes every session

## Milestone 3 — diaries, contributions, auth screens (complete)

- [x] Diary create, list, read, update, delete with owner checks
- [x] Unique slugs; stable slug when the title changes
- [x] Public diary read by slug; private diaries answer 404
- [x] Friend contributions: one per diary, no self-entries
- [x] Author edits, owner hides/restores, author or owner deletes
- [x] `contribution_count` updated atomically; cascade delete
- [x] Sign-in, sign-up, protected account page, diary creation
- [x] Shared diary page `/d/{slug}` with entry form

## Milestone 4 — capsules and letters (API complete)

- [x] `POST /api/v1/capsules` seals a note inside one of your diaries
- [x] Unlock date must be in the future; content is hidden until then
- [x] List and read your capsules; content appears only after `unlock_at`
- [x] Delete a capsule
- [x] `POST /api/v1/letters` schedules a letter for a future date
- [x] Letters are private to the author; list, read, cancel, delete
- [x] Letters can reference one of your diaries
- [x] Past unlock and delivery dates are rejected with the validation envelope

## Test results

| Suite | Command | Result |
| --- | --- | --- |
| Backend | `python -m pytest` | 61 passed |
| Frontend | `npm test` | 12 passed (4 files) |
| Frontend typecheck | `npx tsc -b` | clean |
| Frontend build | `npm run build` | success |
| Database | `scripts/init_db.py` | 10 collections, 35 indexes |
| Browser | shared diary page | friend and owner views verified in Chromium |

The browser check used throwaway accounts. I removed those accounts, their
diary, entry and sessions from the local database afterwards.

## Pending

- Milestone 5: delivery worker for letters and capsule unlock notifications
- Email provider for verification, reset and letter delivery
- Capsule and letter screens in the client (API only today)
- Diary edit, delete and privacy screens
- Share links with expiring invites
- Media uploads with validation and storage
- Notifications, reports and moderation queue
- Rate limiting and CSRF protection for cookie-auth writes
- Deployment to Vercel, Render and Atlas (guide ready, not run)

## Known issues

- No email provider. Verification and reset tokens appear in the API log
  outside production. Letters are never emailed yet.
- Capsule content is visible in the database to anyone with database access.
  Encryption at rest is not implemented.
- Letters stay `scheduled` after `deliver_at` because no worker exists.
- Capsules and letters have no UI; they are API-only.
- A friend can write one entry per diary and there is no way to change that yet.
- The owner reads a shared diary but cannot write in it (by design).
- `SameSite=None` cookies are needed when the UI and API are on different sites.
  See `docs/DEPLOYMENT.md`.
- No rate limiting yet.
- Starlette warns that `HTTP_422_UNPROCESSABLE_ENTITY` is renamed; the status
  code is unaffected.

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
`email-validator`, `pymongo` (async), `dnspython`, `argon2-cffi`.

Development: `pytest`, `pytest-asyncio`, `httpx`, `vitest`, Testing Library,
`jsdom`, TypeScript, Tailwind, PostCSS, Autoprefixer.

External: MongoDB (local or Atlas). Hosting targets: Vercel, Render.

## Next recommended actions

1. Add capsule and letter screens to the account page.
2. Add a small scheduler (cron on Render) that marks letters due and sends them.
3. Connect a transactional email provider.
4. Add rate limiting and CSRF protection.
5. Run the deployment guide and keep a smoke-test checklist.
