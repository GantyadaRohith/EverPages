# Plan — guest contributions and deployment hardening

**Date:** 2026-12-10
**Scope:** Task A (guest contribution flow) and Task B (deployment and security
fixes). No Docker, no SQL, no new paid service.

## Current state

- Contributions need a session cookie, allow one entry per signed-in friend and
  let that friend edit their entry. Guests cannot write.
- Diaries have no guest switches: no `allow_anonymous`, no password, no public
  entry list, no moderation flag.
- No rate limiting, no contribution metadata separation, no scheduler trigger
  endpoint, no login throttling.
- The browser reaches the API on a different site, so cookies need
  `SameSite=None`. This is fragile in Safari and in some in-app browsers.

## Task A — public guest flow

### New collections

| Collection | Purpose | Indexes |
| --- | --- | --- |
| `rate_limits` | Mongo fixed-window counters | unique `key`; TTL `expires_at` |
| `contribution_meta` | hashed IP and user agent per entry | unique `contribution_id`; `ip_hmac + content_hash + created_at`; TTL `expires_at` (90 days) |

`contribution_meta` is written only by the public submit service. Owner,
public and export routes never read it.

### Changed documents

`diaries` gains `allow_anonymous`, `requires_password`, `password_hash`
(Argon2id, never returned), `show_entries_publicly`, `moderation_enabled`.

`contributions` gains `relationship`, `signature`, `associated_memory_date`,
`displayed_anonymously`, `unlock_at`, `is_favourite`, `is_read`, `is_archived`,
`is_approved`. `author_name` becomes optional and stays `null` for anonymous
entries. `status` keeps `pending | published | hidden | removed`.

### API

New public router at `/api/v1/public`:

- `GET /public/diaries/{slug}` — cover data, owner display name, flags and a
  signed `form_token`. Password diaries answer 401 with title only.
- `POST /public/diaries/{slug}/unlock` — password check, rate limited per
  IP + slug, sets an HttpOnly slug-bound cookie for 2 hours.
- `POST /public/diaries/{slug}/contributions` — validated, sanitized, rate
  limited, honeypot and minimum fill time, optional Turnstile.
- `GET /public/diaries/{slug}/contributions` — only when the owner enabled
  `show_entries_publicly`; approved, unsealed, non-archived entries only.

The old session-based create, author edit and author delete paths are removed.
Owner management stays and gains filters and flag actions.

### Abuse protection

- Mongo fixed-window limiter: 5 per IP per 10 min, 20 per IP per day, 200 per
  diary per day; unlock 5 failures per IP + slug per 15 min; login 5 failures
  per IP and per email; register and reset request also limited.
- Honey pot `website`, signed timestamp token (3 s to 24 h), 64 KB body limit.
- Identical content from one IP hash in 24 h is accepted and not stored twice.
- Trusted proxy header parsing through `TRUSTED_PROXY_HOPS`.

### Frontend

- `/book/:slug` landing with password gate and "Leave a Memory".
- `/book/:slug/write` form with prompts, Markdown toolbar, preview, draft
  autosave, character counter, time capsule presets, honeypot, 429 handling.
- `/book/:slug/success` with the exact required sentence.
- `/d/:slug` redirects to `/book/:slug`.
- Owner dashboard: entry filters and favourite, read, archive, approve, reject
  and delete actions; diary settings for the new flags.

## Task B — deployment and security

1. `frontend/vercel.json` proxies `/api/*` to Render. Production
   `VITE_API_BASE_URL=/api/v1`, `SESSION_COOKIE_SAMESITE=lax`. Vite dev proxy
   keeps local development same-origin.
2. `POST /api/v1/internal/run-scheduler` with a constant-time token check; a
   GitHub Actions schedule; Render cron becomes optional.
3. Mongo-backed login, register and reset throttling.
4. Verification tokens log only in development and test.
5. SMTP is the production path, with a startup warning when it is missing.
   Unverified accounts cannot schedule future letters in production.
6. Time capsule and letter content stay access-controlled, not encrypted. This
   limitation is written plainly in `docs/SECURITY.md`; encryption is deferred
   so no existing data breaks.
7. `mongodump` backup and restore scripts for Windows and POSIX shells.
8. Docs: README, DEPLOYMENT, SECURITY, DATABASE, DEVELOPMENT_STATUS.

## Migration

`scripts/migrate_guest_contributions.py`:

- adds defaults to old contributions with `$set` only when a field is missing;
- drops the old "one entry per diary and author" unique index;
- creates the new indexes through the normal index specs;
- supports `--dry-run`;
- never deletes contribution documents.

## Risks

- Removing author edit/delete changes old tests; they are updated to the new
  rule.
- A stateless access cookie is bound to the slug inside the signed value, not
  by cookie name. One book unlock replaces the cookie of another book.
- Plain-text capsules need encryption before storage can be called secret.

## Verification

Backend pytest with the isolated `everpages_test` database, frontend Vitest,
`tsc -b` and a production build. Report counts before and after.
