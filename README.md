# EverPages

A digital slam book and memory preservation platform. People collect the words
their friends wrote for them, seal memories in time capsules, and send letters
to the future.

This repository contains **Milestones 1 to 8**: foundation, authentication,
diaries, time capsules and future letters, the keepsake screens, the public
guest flow with deployment hardening, notifications and account recovery, and
AES-GCM encryption at rest. Everything that exists is real: async FastAPI,
async MongoDB, Argon2id accounts, cookie sessions, indexes, a warm paper design
system, guest books that need no account, rate limits, sealed capsules and
scheduled delivery.

Deployment steps for Vercel, Render and Atlas are in
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Stack

- React 18 + TypeScript + Vite, Tailwind CSS, shadcn/ui primitives, Framer Motion
- FastAPI + Pydantic v2 + PyMongo Async (`AsyncMongoClient`) + MongoDB
- Argon2id password hashing, HTTP-only cookie sessions
- AES-256-GCM encryption for capsule and letter text at rest
- Pytest (backend), Vitest + Testing Library (frontend)

No Docker. No SQL. No Motor.

## Requirements

- Python 3.11 or newer (tested on 3.13)
- Node.js 20 or newer (tested on 22)
- MongoDB 7+ local server **or** a MongoDB Atlas cluster

## Quick start

```bash
git clone <repo-url> EverPages
cd EverPages

# 1. Environment files
cp .env.example .env
cp frontend/.env.example frontend/.env.local
# Edit .env and set MONGODB_URI (see below)

# 2. Backend
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt   # Windows
# source backend/.venv/bin/activate && pip install -r backend/requirements.txt  # macOS/Linux

# 3. Frontend
cd frontend && npm install && cd ..

# 4. Run both servers (two terminals)
backend/.venv/Scripts/python -m uvicorn app.main:app --reload --app-dir backend
cd frontend && npm run dev
```

Windows shortcuts:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev-backend.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev-frontend.ps1
```

With `make` available: `make setup`, `make dev-backend`, `make dev-frontend`.

- API: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- Frontend: http://127.0.0.1:5173
- Connection check: http://127.0.0.1:5173/connection

## MongoDB

### Local server (already installed on this machine)

The MongoDB Windows service listens on `127.0.0.1:27017` with no auth, which is
fine for local development.

```env
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DB_NAME=everpages
```

Start the service if needed (PowerShell as administrator):

```powershell
Start-Service MongoDB
```

### MongoDB Atlas

1. Create a free account at <https://www.mongodb.com/cloud/atlas/register>.
2. Create an **M0 free** cluster. Pick the region nearest you.
3. **Database Access** → *Add New Database User*. Use password
   authentication. Save the password in a password manager. Give the user
   `readWrite` on the `everpages` database.
4. **Network Access** → *Add IP Address*. Add your current IP. For a dynamic
   home IP, add `0.0.0.0/0` for development only and remove it later.
5. **Database → Connect → Drivers**. Copy the `mongodb+srv://` string. Replace
   `<password>` with the real password. Keep the database name in the path:

   ```
   mongodb+srv://everpages_user:PASSWORD@cluster0.xxxxx.mongodb.net/everpages?retryWrites=true&w=majority
   ```

6. Put it in `.env` as `MONGODB_URI`. Never commit it.
7. Start the API. It creates the collections and indexes on first start.
   Verify with:

   ```bash
   curl http://127.0.0.1:8000/api/v1/health/database
   ```

   A real connection returns `"connected": true` and a latency value. If the URI
   is wrong you get HTTP 503 and the driver error. Nothing is faked.

Atlas URLs need DNS SRV lookups. `dnspython` is listed in `requirements.txt`.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `APP_ENV` | development / staging / production / test | development |
| `DEBUG` | verbose behaviour flag | false |
| `LOG_LEVEL` | log verbosity | INFO |
| `CORS_ORIGINS` | comma-separated browser origins | localhost:5173 |
| `SECRET_KEY` | signing secret (required in production) | insecure dev value |
| `SESSION_COOKIE_NAME` | cookie name | everpages_session |
| `SESSION_TTL_HOURS` | session lifetime | 168 |
| `SESSION_COOKIE_SECURE` | HTTPS-only cookie | false |
| `SESSION_COOKIE_SAMESITE` | lax / strict / none | lax |
| `TRUSTED_PROXY_HOPS` | proxies trusted for the client IP | 0 |
| `RATE_LIMIT_*` | guest, unlock and auth limits | see `.env.example` |
| `CONTRIBUTION_META_RETENTION_DAYS` | abuse metadata lifetime | 90 |
| `TURNSTILE_SECRET_KEY` | optional Cloudflare Turnstile | unset (off) |
| `SCHEDULER_TOKEN` | secret for the scheduler endpoint | unset (disabled) |
| `CONTENT_ENCRYPTION_KEY` | 32-byte AES key for capsule/letter text (required in production) | unset in development |
| `CONTENT_ENCRYPTION_KEY_ID` | label stored in each ciphertext envelope | v1 |
| `CONTENT_ENCRYPTION_OLD_KEYS` | JSON map of old key ids to keys, only during rotation | unset |
| `ARGON2_*` | hashing cost parameters | tuned defaults |
| `MONGODB_URI` | connection string | mongodb://127.0.0.1:27017 |
| `MONGODB_DB_NAME` | database name | everpages |
| `MONGODB_CREATE_INDEXES` | create indexes at startup | true |
| `MONGODB_REQUIRED` | abort startup when DB is down | false |
| `FRONTEND_BASE_URL` | public site used in email links | local Vite URL |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_USE_TLS` | account and letter email (optional) | unset |
| `EMAIL_FROM` | sender address for letters | local placeholder |
| `SCHEDULER_INTERVAL_SECONDS` | loop interval for the scheduler | 300 |
| `VITE_API_BASE_URL` | API base URL for the client | http://127.0.0.1:8000/api/v1 |

## Authentication API

Session cookies are `HttpOnly` and only token hashes are stored in MongoDB.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/v1/auth/register` | Create an account, start a session |
| POST | `/api/v1/auth/login` | Sign in, set the session cookie |
| POST | `/api/v1/auth/logout` | Revoke the session, clear the cookie |
| GET | `/api/v1/auth/me` | Return the signed-in user |
| POST | `/api/v1/auth/verify-email` | Consume a verification token |
| POST | `/api/v1/auth/password-reset/request` | Request a reset token |
| POST | `/api/v1/auth/password-reset/confirm` | Set a new password, revoke sessions |

When SMTP is configured, the API sends the verification and reset links. Set
`FRONTEND_BASE_URL` to the public web address so the links open the right site.
In development and test the API also writes the raw token to the log. In
production, a missing SMTP configuration logs a warning and sends nothing.

## Diary API

All diary routes need a session cookie.

| Method | Path | Who |
| --- | --- | --- |
| POST | `/api/v1/diaries` | Any signed-in user creates a diary |
| GET | `/api/v1/diaries` | Owner lists their diaries (paginated) |
| GET | `/api/v1/diaries/{id}` | Owner only |
| PATCH | `/api/v1/diaries/{id}` | Owner only |
| DELETE | `/api/v1/diaries/{id}` | Owner only; also deletes its entries |
| GET | `/api/v1/diaries/public/{slug}` | Shared (unlisted/public) diaries, signed-in readers |
| GET | `/api/v1/diaries/{id}/contributions` | Owner only, with filters |
| PATCH | `.../{entry}/flags` | Owner favourites, reads, archives, approves or rejects |
| PATCH | `.../{entry}/status` | Owner hides or restores an entry |
| DELETE | `.../{entry}` | Owner only |

Private diaries are hidden with a 404, not a 403, so their existence is not
revealed. Contributions are separate documents with ObjectId references; the
diary keeps a denormalised `contribution_count` that is updated atomically.

### Guest flow (no account)

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/public/diaries/{slug}` | Cover data, owner name and flags |
| POST | `/api/v1/public/diaries/{slug}/unlock` | Password check, 2-hour signed cookie |
| POST | `/api/v1/public/diaries/{slug}/contributions` | Leave a memory, sealed or open |
| GET | `/api/v1/public/diaries/{slug}/contributions` | Approved public entries, if the owner shares them |

Guests write at `/book/{slug}`, preview, seal a letter and reach
`/book/{slug}/success`. Old `/d/{slug}` links redirect there. Guests cannot
edit or delete after sending; the owner manages every entry.

Abuse protection is Mongo-backed: 5 entries per IP per 10 minutes, 20 per IP
per day, 200 per book per day, 5 wrong passwords per IP and book per 15
minutes. A honeypot, a signed form timestamp, a 64 KB body limit, optional
Turnstile and duplicate detection complete the guard. Anonymous entries store
no name or signature. IP and user-agent hashes live in `contribution_meta` and
never appear in a response.

Password-protected books return 401 with only the title and
`requires_password: true` until the visitor unlocks them.

## Time capsules and future letters

| Method | Path | Purpose |
| --- | --- | --- |
| POST/GET | `/api/v1/capsules` | Seal a note, or list your capsules |
| GET/DELETE | `/api/v1/capsules/{id}` | Read after the unlock date, or delete |
| POST/GET | `/api/v1/letters` | Schedule a letter, or list yours |
| GET/DELETE | `/api/v1/letters/{id}` | Read or delete one of your letters |
| POST | `/api/v1/letters/{id}/cancel` | Cancel a scheduled letter |
| GET | `/api/v1/notifications` | Your notifications with an unread count |
| GET | `/api/v1/notifications/unread-count` | Unread badge count |
| POST | `/api/v1/notifications/{id}/read` | Mark one notification read |
| POST | `/api/v1/notifications/read-all` | Mark every notification read |
| DELETE | `/api/v1/notifications/{id}` | Delete one notification |

Capsule content and letter subject/body are encrypted with AES-256-GCM before
they reach MongoDB. Capsule content is never returned before `unlock_at`.
Future letters are stored and listable; email delivery needs SMTP settings, so
without them the status stays `scheduled`. The API rejects past unlock and
delivery dates. Old plaintext rows keep working until you run the encryption
migration. During a key rotation, new writes use the active key and old keys
in `CONTENT_ENCRYPTION_OLD_KEYS` still open old values. The migration then
re-encrypts them. See [docs/SECURITY.md](docs/SECURITY.md).

Client pages: `/capsules` and `/letters`. A scheduled job sends due letters and
unlocks due capsules (and writes a notification):

```bash
backend/.venv/Scripts/python scripts/run_scheduler.py --once
```

## Migration, tests and backups

```bash
# One-time guest-flow migration (safe to run twice; --dry-run writes nothing)
backend/.venv/Scripts/python scripts/migrate_guest_contributions.py --dry-run
backend/.venv/Scripts/python scripts/migrate_guest_contributions.py

# Encrypt old plaintext and re-encrypt old-key ciphertext
# (set the active key and old keys first during a rotation)
backend/.venv/Scripts/python scripts/migrate_encrypt_content.py --dry-run
backend/.venv/Scripts/python scripts/migrate_encrypt_content.py

# Backend (uses the everpages_test database; skips DB tests if MongoDB is down)
cd backend && ./.venv/Scripts/python -m pytest

# Frontend
cd frontend && npm test && npm run build

# Backups (Atlas M0 has none automatic)
MONGODB_URI="..." ./scripts/backup_mongo.sh
MONGODB_URI="..." ./scripts/restore_mongo.sh backups/everpages-....archive.gz
```

## Project layout

```
EverPages/
├── backend/
│   ├── app/
│   │   ├── api/v1/            health routes and v1 router
│   │   ├── core/              settings, logging, security, exceptions
│   │   ├── database/          manager, collection specs, index specs
│   │   ├── middleware/        request id, access log, headers
│   │   ├── models/            storage documents and enums
│   │   ├── repositories/      MongoDB queries
│   │   ├── schemas/           API wire models
│   │   ├── services/          business logic
│   │   ├── utils/             helpers
│   │   └── main.py            application factory and lifespan
│   ├── tests/
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/                  React + Vite client
├── scripts/                   setup and dev helpers, DB init
├── docs/                      architecture, database and deployment notes
├── .env.example
├── Makefile
├── DEVELOPMENT_STATUS.md
└── README.md
```

## Status

See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for the current milestone,
test results and known issues.
