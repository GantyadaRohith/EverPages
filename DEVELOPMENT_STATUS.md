# EverPages — Development Status

**Last updated:** 2026-12-10
**Current milestone:** Milestone 5 — keepsake screens and scheduled delivery
**Next milestone:** Email hardening, rate limits and public launch checks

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

- [x] Diary CRUD with owner checks and unique slugs
- [x] Public diary read by slug; private diaries answer 404
- [x] Friend contributions: one per diary, no self-entries
- [x] Author edits, owner hides/restores, author or owner deletes
- [x] `contribution_count` updated atomically; cascade delete
- [x] Sign-in, sign-up, protected account page, diary creation
- [x] Shared diary page `/d/{slug}` with entry form

## Milestone 4 — capsules and letters API (complete)

- [x] Sealed time capsules with future-only unlock dates
- [x] Capsule content hidden until unlock; owner-only access
- [x] Future letters with future-only delivery dates, author-only access
- [x] Letter list, read, cancel and delete

## Milestone 5 — keepsake screens and delivery (complete)

- [x] `/capsules` page: list, seal a capsule, reveal after unlock
- [x] `/letters` page: list, schedule, cancel
- [x] Account page links to both keepsake pages; footer no longer names a milestone
- [x] SMTP email sender built from settings (`EMAIL_FROM`, `SMTP_*`)
- [x] `DeliveryService`: sends due letters, marks delivered or failed with a reason
- [x] Capsules unlock once and create a notification for the owner
- [x] `scripts/run_scheduler.py --once` and loop mode
- [x] Render cron service in `render.yaml`, deployment guide section

## Test results

| Suite | Command | Result |
| --- | --- | --- |
| Backend | `python -m pytest` | 68 passed |
| Frontend | `npm test` | 16 passed (5 files) |
| Frontend typecheck | `npx tsc -b` | clean |
| Frontend build | `npm run build` | success |
| Scheduler | `python scripts/run_scheduler.py --once` | ran, reported counts, no SMTP warns correctly |
| Browser | seal capsule, schedule letter | worked in Chromium against the real API |

The browser check used a throwaway account. I removed that account, its diary,
capsule, letter and sessions from the local database afterwards.

## Pending

- Real email provider (SMTP values) in every environment
- Capsule open notification shown in the client (API only today)
- Edit and delete for diaries, capsules and letters in the UI
- Share links with expiring invites
- Media uploads with validation and storage
- Reports and moderation queue
- Rate limiting and CSRF protection for cookie-auth writes
- Deployment to Vercel, Render and Atlas (guide ready, not run)

## Known issues

- No SMTP settings are configured here. Due letters stay `scheduled` and the
  scheduler says so in its log. Nothing is marked delivered without a send.
- Capsule text is not encrypted at rest.
- A letter marked `failed` is not retried automatically; a person must resend it.
- The notification written on capsule unlock has no screen yet.
- The browser check did not cover an unlocked capsule; backend tests cover it.
- `SameSite=None` cookies are needed when the UI and API are on different sites.
- No rate limiting yet.
- Starlette warns that `HTTP_422_UNPROCESSABLE_ENTITY` is renamed; the status
  code is unaffected.

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
`email-validator`, `pymongo` (async), `dnspython`, `argon2-cffi`.

Development: `pytest`, `pytest-asyncio`, `httpx`, `vitest`, Testing Library,
`jsdom`, TypeScript, Tailwind, PostCSS, Autoprefixer.

External: MongoDB (local or Atlas), optional SMTP provider. Hosting targets:
Vercel, Render (web service and cron).

## Next recommended actions

1. Add a notifications screen and a bell in the header.
2. Add edit and delete controls for diaries, capsules and letters in the UI.
3. Add rate limiting on auth and contribution writes.
4. Configure SMTP and run a real delivery test.
5. Deploy to Vercel, Render and Atlas with the smoke-test checklist.
