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

## Content at rest

- Capsule `content` and letter `subject` and `body` use AES-256-GCM.
  Ciphertext lives in `content_ciphertext`, `subject_ciphertext` and
  `body_ciphertext`. The title, recipient address and dates stay plaintext so
  lists and delivery can work.
- `CONTENT_ENCRYPTION_KEY` is 32 bytes as base64 or hex. It lives only in the
  environment, never in MongoDB or the repository. Back it up in a password
  manager. If the key is lost, the encrypted text cannot be recovered.
- Each stored value is `enc:v1:<key-id>:<base64(nonce || ciphertext || tag)>`.
  AAD binds the value to its collection, document id, field and key id, so a
  ciphertext copied to another record or field fails authentication.
- Production and staging refuse to start without a valid key. Development and
  test use a warning key derived from `SECRET_KEY`; that key is not for real
  data.
- New writes are encrypted. Old plaintext rows stay readable through the safe
  fallback. Run `scripts/migrate_encrypt_content.py --dry-run` and then
  `scripts/migrate_encrypt_content.py` to encrypt them in place. The migration
  is idempotent and does not unset plaintext unless the new ciphertext
  decrypts to the same text.
- The key id is stored in each envelope. One active key writes new values.
  `CONTENT_ENCRYPTION_OLD_KEYS` is a JSON object of key id to key and lets old
  values decrypt during a rotation. No key material is logged.

### Rotating the content key

1. Generate a new 32-byte key and choose a new id, for example `v2`.
2. Set the active values to the new key and id. Put the old key in
   `CONTENT_ENCRYPTION_OLD_KEYS`, for example
   `{"v1":"<old-key>"}`. Deploy all three values together.
3. Check that capsules and letters still open. New writes now use `v2`, and
   old values still decrypt with `v1`.
4. Run `scripts/migrate_encrypt_content.py --dry-run`, then run it without
   `--dry-run`. It re-encrypts old-key values and encrypts any old plaintext.
5. Run the dry run again. When it reports zero re-encrypted rows and zero
   failures, every stored value uses `v2`.
6. Remove `CONTENT_ENCRYPTION_OLD_KEYS` and redeploy. Archive the old key. Keep
   it until old backups are no longer needed, because those backups still hold
   `v1` ciphertext.

If you must roll back after step 3, set the old key and id as active again,
and add the new key to the old-key map so values written with `v2` still
open.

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
