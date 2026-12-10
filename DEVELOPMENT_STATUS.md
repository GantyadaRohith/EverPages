# EverPages — Development Status

**Last updated:** 2026-12-10
**Current milestone:** Milestone 8 — AES-GCM encryption at rest
**Next milestone:** CSRF tokens, real deployment and email delivery

## Milestone 1 — foundation (complete)

- FastAPI factory, async lifespan, PyMongo Async manager, Pydantic v2 settings
- One error envelope, CORS, `/api/v1`, health and database health endpoints
- Collection specs, index specs, document models, repositories
- React + Vite + TypeScript, Tailwind paper design, typed API client

## Milestone 2 — authentication (complete)

- Register, login, logout, me, email verification, password reset
- Argon2id hashes, SHA-256 token hashes, HTTP-only cookie sessions
- Configurable `SameSite` and `Secure`, startup guards

## Milestone 3 — diaries and contributions (complete)

- Diary CRUD, unique slugs, private books answer 404
- Owner-side entries, moderation status, cascade delete

## Milestone 4 — capsules and letters API (complete)

- Sealed time capsules, future letters, owner/author checks
- Content hidden until the unlock date

## Milestone 5 — keepsake screens and delivery (complete)

- `/capsules` and `/letters` pages
- SMTP sender, delivery service, scheduler script, Render cron blueprint

## Milestone 6 — guest flow and hardening (complete)

### Guest flow

- [x] `GET /public/diaries/{slug}` with cover data, owner name, flags, signed form token
- [x] `POST /public/diaries/{slug}/unlock` with a 2-hour slug-bound cookie
- [x] `POST /public/diaries/{slug}/contributions` without an account
- [x] `GET /public/diaries/{slug}/contributions` when the owner shares entries
- [x] Diary switches: `allow_anonymous`, `requires_password`, password hash,
      `show_entries_publicly`, `moderation_enabled`
- [x] Anonymous entries store no name and no signature
- [x] Moderation: new entries wait for owner approval
- [x] Sealed guest entries: content absent from every response until `unlock_at`
- [x] Owner filters: search, relationship, date range, anonymous, favourites,
      unread, archived, pending
- [x] Owner actions: favourite, read, archive, approve, reject, delete
- [x] Guest create/edit/delete paths removed; old one-entry limit removed
- [x] Owner notification on each accepted entry, without message text

### Abuse protection

- [x] Mongo fixed-window rate limiter with a TTL index (no Redis)
- [x] 5 per IP per 10 minutes, 20 per IP per day, 200 per book per day
- [x] Unlock: 5 failures per IP and book per 15 minutes, then 429 with Retry-After
- [x] Honeypot, minimum fill time, signed form token, 64 KB body limit
- [x] Duplicate content from one IP accepted once in 24 hours
- [x] Optional Cloudflare Turnstile, off unless `TURNSTILE_SECRET_KEY` is set
- [x] Client IP read only through `TRUSTED_PROXY_HOPS`
- [x] `contribution_meta`: HMAC-SHA256 values, 90-day TTL, never in a response
- [x] Raw HTML stripped on the server; client renders text, bold and italic only

### Frontend

- [x] `/book/:slug` landing with password gate and no login prompt
- [x] `/book/:slug/write` with prompts, Markdown toolbar, counter, draft restore,
      preview, seal presets, honeypot, 429 and error states
- [x] `/book/:slug/success` with the required sentence
- [x] `/d/:slug` redirects to `/book/:slug`
- [x] Owner dashboard at `/account/diaries/:id` with every filter and action wired
- [x] Mobile-first layout; the form fits a 360 px screen

### Deployment and security

- [x] Vercel `/api/*` rewrite, production `VITE_API_BASE_URL=/api/v1`,
      `SameSite=lax`, Vite development proxy
- [x] `POST /api/v1/internal/run-scheduler` with constant-time token check
- [x] GitHub Actions scheduler workflow; Render cron is optional and may be paid
- [x] Login, register and reset rate limits; generic errors
- [x] Verification and reset tokens log only in development and test
- [x] SMTP startup warning in production; unverified accounts cannot schedule letters
- [x] `docs/SECURITY.md` documents the content access rules
- [x] `mongodump` backup and restore scripts for bash and PowerShell
- [x] Migration script with `--dry-run` and no deletions

## Milestone 7 — notifications and account completion (complete)

- [x] Notification API: list, unread count, mark read, mark all read, delete
- [x] `/notifications` page with read and delete actions
- [x] Header bell with an unread badge; no bell for guests
- [x] Forgot-password, reset-password and verify-email screens
- [x] Login links to password recovery
- [x] Owner diary settings edit title, introduction and privacy
- [x] Owner can delete a diary from the dashboard
- [x] Capsule delete and letter delete buttons
- [x] SMTP sends verification and reset emails with `FRONTEND_BASE_URL` links
- [x] Account email runs after the response, and reset lookup/token/send run in
      that task so known and unknown addresses answer the same way
- [x] 360 px phone check of notifications, forgot, reset and verify screens;
      fixed the header overflow found there

## Milestone 8 — encryption at rest (complete)

- [x] AES-256-GCM for capsule content and letter subject/body
- [x] 32-byte key from `CONTENT_ENCRYPTION_KEY`, never stored in MongoDB
- [x] Versioned envelope with key id and AAD bound to collection, document and field
- [x] New writes store only ciphertext; titles, addresses and dates stay usable
- [x] Existing plaintext rows stay readable through a safe fallback
- [x] Idempotent `scripts/migrate_encrypt_content.py` with `--dry-run` and a
      decrypt-back check before it unsets plaintext
- [x] Delivery decrypts only after a due letter is selected
- [x] Production and staging refuse to start without a valid key
- [x] Dev/test use a warning key derived from `SECRET_KEY`
- [x] Key ring: active key for new writes, old keys for reads during rotation
- [x] Migration re-encrypts old-key ciphertext to the active key
- [x] Rotation steps and rollback documented

## Test results

| Suite | Command | Before | After |
| --- | --- | --- | --- |
| Backend | `cd backend && ./.venv/Scripts/python -m pytest` | 68 passed | 109 passed |
| Frontend | `cd frontend && npm test` | 16 passed (5 files) | 28 passed (8 files) |
| Frontend typecheck | `npx tsc -b` | clean | clean |
| Frontend build | `npm run build` | success | success |

## Pending

- Photo and audio uploads
- PDF/ZIP export
- QR codes and Open Graph route
- Reading modes and an admin area
- CSRF tokens for cookie-authenticated writes
- Real SMTP provider and a live delivery test
- Deploy to Vercel, Render and Atlas, then run the post-deploy checklist

## Known issues

- Old keys must stay configured until `migrate_encrypt_content.py` reports no
  re-encrypted rows and no failures.
- Photo and audio content is not encrypted.
- A failed letter is not retried automatically.
- `SameSite=None` remains a documented fallback; the Vercel rewrite is the
  recommended path.
- Cloudflare Turnstile is implemented but not exercised against the live service.
- A stateless book-unlock cookie holds one slug at a time. Unlocking a second
  password book replaces the first.

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
`email-validator`, `pymongo` (async), `dnspython`, `argon2-cffi`,
`cryptography`, `httpx`.

Development: `pytest`, `pytest-asyncio`, `httpx`, `vitest`, Testing Library,
`jsdom`, TypeScript, Tailwind, PostCSS, Autoprefixer.

External: MongoDB (local or Atlas), optional SMTP, optional Cloudflare
Turnstile. Hosting targets: Vercel, Render, GitHub Actions.

## Next recommended actions

1. Add CSRF tokens for cookie-authenticated writes.
2. Set the content key and run the encryption migration on the real database.
3. Configure SMTP and test one real letter.
4. Deploy and walk the post-deploy checklist, including WhatsApp and iPhone.
5. Add photo and audio uploads.
