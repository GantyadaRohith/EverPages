# EverPages — Architecture

## Overview

```
Browser (React + Vite)  ──HTTP/JSON, HTTP-only cookie──▶  FastAPI (async)
                                                              │
                                                    repositories (only DB layer)
                                                              │
                                                     PyMongo AsyncClient
                                                              │
                                                          MongoDB
```

No containers. No SQL. One Python process serves the API; Vite serves the client
during development.

## Backend layers

| Layer | Path | Responsibility |
| --- | --- | --- |
| API | `app/api/v1/` | HTTP routes, status codes, response models |
| Schemas | `app/schemas/` | Wire formats (Pydantic v2) |
| Services | `app/services/` | Business rules, hashing, health checks |
| Repositories | `app/repositories/` | The only code that runs MongoDB queries |
| Models | `app/models/` | Storage documents and enums |
| Database | `app/database/` | Client lifecycle, collection names, index specs |
| Core | `app/core/` | Settings, logging, security, exception handlers |
| Middleware | `app/middleware/` | Request IDs, access logs, security headers |
| Utils | `app/utils/` | Small pure helpers |

Dependencies point inward: API → services → repositories → database.

## Startup and shutdown

`app/main.py` uses an async context manager (`lifespan`):

1. Configure structured logging.
2. Create the `DatabaseManager` and store it on `app.state`.
3. Connect with `AsyncMongoClient` and run `ping`.
4. Create collections and indexes when `MONGODB_CREATE_INDEXES=true`.
5. On failure, log the real error and keep serving so
   `/api/v1/health/database` can report it. Set `MONGODB_REQUIRED=true` to
   abort startup instead.
6. On shutdown, close the client and release the pool.

## Error format

Every handled error uses one envelope:

```json
{
  "success": false,
  "error": { "code": "not_found", "message": "…", "details": null },
  "request_id": "…"
}
```

`AppError` subclasses (`NotFoundError`, `ConflictError`, `AuthenticationError`,
`PermissionDeniedError`, `ValidationError`, `ServiceUnavailableError`) map to
HTTP status codes. Unhandled exceptions return `internal_server_error` without
leaking stack traces to the client.

## Access rules

| Resource | Rule |
| --- | --- |
| `GET /diaries`, own diary CRUD | Must own the diary |
| `GET /diaries/public/{slug}` | Owner, or a shared (unlisted/public) active diary |
| Create contribution | Shared diary, signed in, not the owner, one entry per diary |
| List contributions | Owner sees all, friends see `published` only |
| Edit contribution | Author only |
| Hide/restore contribution | Diary owner only |
| Delete contribution | Author or diary owner |
| Capsules | Own diary only; content hidden until `unlock_at` |
| Letters | Author only; cancel/delete before delivery |

Private or missing diaries return 404, so a stranger cannot probe for their
existence. The owner is always allowed.

## Security decisions

- Passwords: Argon2id via `argon2-cffi`, parameters from settings.
- Capsule and letter text: AES-256-GCM with a key from the environment.
  Ciphertext is bound to its collection, document and field with AAD. One
  active key writes; old keys in the key ring still decrypt during rotation.
  Old plaintext rows stay readable until the migration runs.
- Sessions: server-side records. The cookie carries a random token; MongoDB
  stores only its SHA-256 hash. A TTL index removes expired sessions.
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production, `Path=/`.
- No credentials in code. All secrets come from environment variables.
- CORS allow-list from `CORS_ORIGINS`, with credentials enabled for the
  cookie-based session.

## Frontend layers

```
src/
  components/ui/      shadcn/ui primitives styled for EverPages
  components/layout/  header, footer, root layout
  components/shared/  brand mark and reusable pieces
  hooks/              data hooks (useHealth)
  lib/                api client, config, utilities
  pages/              routed pages
  services/           typed calls to the API
  styles/             Tailwind entry and design tokens
  types/              wire types
```

The API client is the single place that knows the base URL, JSON handling,
cookie credentials, timeouts and error envelopes.

## Scheduled work

`scripts/run_scheduler.py` builds a `DeliveryService` and runs one pass (or a
loop). A pass does two things:

1. Sends scheduled letters whose `deliver_at` has passed. It decrypts the
   subject and body first. Without SMTP the letter stays `scheduled`; a failed
   send or a decryption failure sets `failed` and `last_error`.
2. Unlocks capsules whose `unlock_at` has passed, once, and writes a
   notification for the owner.

The job is idempotent and uses atomic updates, so overlapping runs are safe.

## Design system

- Backgrounds: warm ivory `#FBF7F0`, parchment `#F3EAD8`, beige `#DCCDB4`.
- Accents: dusty rose `#C08C86`.
- Text: deep brown `#3E2F27` / ink `#2A1F19`.
- Type: Fraunces (serif headings), Karla (body).
- Texture: layered radial gradients plus a fine horizontal paper grain.
- Motion: Framer Motion, short fades and small rises only.
