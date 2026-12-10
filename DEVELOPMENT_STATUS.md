# EverPages — Development Status

**Last updated:** 2026-12-10
**Current milestone:** Milestone 3 — Diaries and contributions (complete)
**Next milestone:** Milestone 4 — Time capsules and future letters (not started)

## Milestone 1 — foundation (complete)

- [x] FastAPI application factory with async lifespan management
- [x] PyMongo Async (`AsyncMongoClient`) connection manager with graceful shutdown
- [x] MongoDB settings from environment variables, Pydantic v2 settings
- [x] Structured JSON logging with request ids
- [x] Centralized exception handling with one error envelope
- [x] CORS from `CORS_ORIGINS`, API versioning at `/api/v1`, Swagger UI
- [x] Health endpoints: `/api/v1/health`, `/api/v1/health/database`
- [x] Collection specs and 35 indexes over ten collections (unique, compound, partial, TTL)
- [x] Document models with UTC timestamps and ObjectId references
- [x] Repository layer and request-id middleware
- [x] React + TypeScript + Vite, Tailwind paper design, shadcn/ui primitives
- [x] Framer Motion, React Router, typed API client, connectivity page

## Milestone 2 — authentication (complete)

- [x] Register, login, logout, current user
- [x] Email verification and password reset tokens (single use, expiring)
- [x] Argon2id hashing, SHA-256 token hashes, server-side sessions
- [x] HTTP-only cookie with configurable `SameSite` and `Secure`; startup guards
- [x] Password reset revokes every session

## Milestone 3 — diaries and contributions (complete)

Backend

- [x] `POST /api/v1/diaries` — create, unique slug from the title, owner as reference
- [x] `GET /api/v1/diaries` — owner list with pagination metadata
- [x] `GET/PATCH/DELETE /api/v1/diaries/{id}` — owner only
- [x] `GET /api/v1/diaries/public/{slug}` — shared diaries by slug
- [x] `POST /api/v1/diaries/{id}/contributions` — one entry per friend, no self-entries
- [x] `GET /api/v1/diaries/{id}/contributions` — owner sees all, friends see published
- [x] Entry edit by author, hide/restore by diary owner, delete by author or owner
- [x] Private diaries answer 404, not 403, so existence is not leaked
- [x] `contribution_count` kept in sync with atomic `$inc`
- [x] Deleting a diary removes its contributions

Frontend

- [x] Auth context that loads the session from the API
- [x] Sign-in and sign-up pages with inline errors
- [x] Protected `/account` route and redirect for anonymous visitors
- [x] Header shows the signed-in name, “My diaries”, and sign out
- [x] Account page: profile, email state, diary list, create diary form

## Test results

| Suite | Command | Result |
| --- | --- | --- |
| Backend | `python -m pytest` | 46 passed |
| Frontend | `npm test` | 9 passed (3 files) |
| Frontend typecheck | `npx tsc -b` | clean |
| Frontend build | `npm run build` | success (413 kB JS, 18.6 kB CSS) |
| Database | `scripts/init_db.py` | 10 collections, 35 indexes |
| Live API | `/api/v1/health`, `/api/v1/health/database` | 200, connected |
| Browser | register → account → create diary → sign out | worked in Chromium |

The browser check used a throwaway account. I removed that account, its diary
and its session from the local database afterwards.

## Pending

- Milestone 4: time capsules, future letters, scheduled delivery
- Public diary reading page for friends (slug page and entry form in the UI)
- Share links and an invite flow
- Email delivery for verification, reset and letters
- Media uploads with validation and storage
- Notifications, reports and moderation queue
- Rate limiting and CSRF protection for cookie-auth writes
- Diary edit and delete screens (API exists, UI does not)

## Known issues

- No email provider. Verification and reset tokens appear in the API log
  outside production.
- Diaries cannot be written by their owner (by design), and a friend can write
  one entry per diary. There is no way to change that rule yet.
- The frontend has no page for a friend to read a shared diary and add an entry.
  The API is ready; the screen is not built.
- Delete and privacy changes exist only in the API, not in the UI.
- `SameSite=None` cookies are needed when the UI and API are on different sites.
  See `docs/DEPLOYMENT.md`.
- No rate limiting yet, so login and sign-up attempts are unlimited.
- Starlette warns that `HTTP_422_UNPROCESSABLE_ENTITY` is renamed; the status
  code is unaffected.

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
`email-validator`, `pymongo` (async), `dnspython`, `argon2-cffi`.

Development: `pytest`, `pytest-asyncio`, `httpx`, `vitest`, Testing Library,
`jsdom`, TypeScript, Tailwind, PostCSS, Autoprefixer.

External: MongoDB (local or Atlas). Hosting targets: Vercel, Render.

## Next recommended actions

1. Build the shared-diary page and the friend entry form.
2. Add share links and an invite flow with expiring tokens.
3. Connect a transactional email provider.
4. Add rate limiting and CSRF protection before public sign-up.
5. Start Milestone 4: time capsules and future letters.
