# EverPages — Security notes

## Accounts and sessions

- Passwords use Argon2id. Only the hash is stored.
- Sessions are random opaque tokens. Only a SHA-256 hash is stored in MongoDB.
  The cookie is `HttpOnly`.
- The cookie policy comes from the environment. `SameSite=None` requires
  `Secure=true`; production refuses insecure cookies at startup.
- Password reset revokes every session.
- Login, register and password reset are rate limited per IP. Login is also
  limited per email: 5 failures in 15 minutes. Error messages stay generic.

## Guest entries

- Guest submissions need no account. The API checks the diary visibility in one
  shared helper: private, archived and unknown books all answer the same 404.
- Password-protected books need a short-lived signed cookie (2 hours) bound to
  one slug.
- Abuse limits use a MongoDB fixed-window collection with a TTL index. They
  survive a restart and work across instances. No Redis is used.
- Submission limits: 5 per IP per 10 minutes, 20 per IP per day, and 200 per
  book per day. Unlock: 5 failures per IP and slug per 15 minutes.
- A honeypot field, signed form timestamp (3 seconds to 24 hours), 64 KB body
  limit and optional Cloudflare Turnstile block simple abuse.
- Raw HTML is stripped on the server. The client never uses
  `dangerouslySetInnerHTML`; it renders paragraphs, bold and italic as React
  nodes.
- Anonymous entries store no name and no signature. There is no hidden field
  with the value.
- Abuse metadata lives in `contribution_meta`: HMAC-SHA256 of the IP and the
  user agent, plus a content hash. The TTL index removes it after 90 days. No
  owner, public or export route reads it.
- Client IP comes from `X-Forwarded-For` only when `TRUSTED_PROXY_HOPS` is more
  than zero. A header from an untrusted client is ignored.

## Email and unverified accounts

- SMTP is the production path. When it is configured, the API sends the email
  verification and password reset links, and `FRONTEND_BASE_URL` decides which
  site those links open.
- Account email work runs after the HTTP response in a background task. A slow
  SMTP server does not delay registration or a reset request.
- A reset request does the account lookup, token creation and send in that task.
  A known and an unknown address get the same status, body and request work, so
  the response does not show whether an account exists.
- In production, a missing SMTP configuration logs a clear startup warning and
  no account email is sent. Verification and reset tokens are never written to
  logs in production, only in development and test.
- An unverified account can sign in, create diaries, write and manage entries,
  and seal capsules. It cannot schedule a future letter in production, because
  delivery needs a verified sender address. The API returns 403 for that one
  action.

## Scheduled work

`POST /api/v1/internal/run-scheduler` needs the `X-Scheduler-Token` header. The
token is compared in constant time to `SCHEDULER_TOKEN`. Without the variable
the endpoint answers 503.

## Content at rest — known limitation

Capsule and future-letter text is **access controlled, not encrypted**. The API
never returns sealed text before its unlock or delivery path, but a person with
direct database access can read it. Photo, audio and letter content encryption
is deferred. `CONTENT_ENCRYPTION_KEY` is reserved for a future AES-GCM
implementation and does not encrypt anything today.

Before you store truly sensitive text, either accept this limit or add AES-GCM
with a key outside the database, plus a migration that encrypts existing
plaintext and a key-rotation plan.

## Backups

Atlas M0 has no automatic backups. Use:

```bash
MONGODB_URI="..." ./scripts/backup_mongo.sh
MONGODB_URI="..." ./scripts/restore_mongo.sh backups/everpages-YYYY....archive.gz
```

PowerShell versions are `scripts/backup_mongo.ps1` and
`scripts/restore_mongo.ps1`. Keep backups outside the repository.

## What is not built yet

- CSRF tokens for cookie-authenticated writes. The API uses SameSite cookies
  and JSON-only requests, but a dedicated token is still recommended.
- A dedicated admin or abuse-report screen.
- Encryption at rest (see above).
