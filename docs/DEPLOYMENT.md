# EverPages — Deployment Guide

This guide deploys the three parts without containers:

```
Vercel (frontend, React + Vite)  →  Render (backend, FastAPI)  →  MongoDB Atlas
```

You need accounts on GitHub, Vercel, Render and MongoDB Atlas. All four have a
free tier. Read the cookie notes in section 6 before you open the site to other
people.

---

## 1. Push the repository to GitHub

```bash
cd EverPages
git add .
git commit -m "Milestone 1 and 2: foundation and authentication"
git branch -M main
git remote add origin https://github.com/<your-user>/EverPages.git
git push -u origin main
```

`.env`, `.venv` and `node_modules` are ignored. Check with `git status` that no
secret file is staged.

---

## 2. Create the MongoDB Atlas database

1. Sign in at <https://cloud.mongodb.com> and create an **M0 Free** cluster.
2. **Database Access → Add New Database User**
   - Authentication: password.
   - Role: `readWrite` on database `everpages` (or `atlasAdmin` while testing).
3. **Network Access → Add IP Address**
   - Render free services have no fixed outbound IP, so add `0.0.0.0/0` and
     restrict it later, or use a paid static outbound IP.
4. **Database → Connect → Drivers → Python**. Copy the URI and add the database
   name and app name:

   ```
   mongodb+srv://everpages_user:PASSWORD@cluster0.xxxxx.mongodb.net/everpages?retryWrites=true&w=majority
   ```

   URL-encode special characters in the password (`@` → `%40`, `#` → `%23`).
5. Keep this string. It goes into Render as `MONGODB_URI`. Never commit it.

The API creates the 12 collections and 44 indexes on first start.

---

## 3. Deploy the backend on Render

### Option A — Blueprint (fastest)

1. Render dashboard → **New → Blueprint**.
2. Select the EverPages repository. Render reads `render.yaml`.
3. Enter the `SECRET_KEY`, `MONGODB_URI`, `CORS_ORIGINS` and
   `CONTENT_ENCRYPTION_KEY` values when asked.

### Option B — Manual web service

1. **New → Web Service** → connect the repository.
2. Settings:
   - **Language / runtime**: Python 3
   - **Root Directory**: *(leave empty, repository root)*
   - **Build Command**: `pip install --upgrade pip && pip install -r backend/requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --app-dir backend`
   - **Health Check Path**: `/api/v1/health`
   - **Instance type**: Free (it sleeps after 15 idle minutes; the first
     request then takes about 30–60 seconds).

3. Environment variables:

| Key | Value |
| --- | --- |
| `PYTHON_VERSION` | `3.13.5` |
| `APP_ENV` | `production` |
| `SECRET_KEY` | output of `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `MONGODB_URI` | the Atlas URI from section 2 |
| `MONGODB_DB_NAME` | `everpages` |
| `MONGODB_REQUIRED` | `true` (fail fast if Atlas is unreachable) |
| `MONGODB_CREATE_INDEXES` | `true` |
| `CORS_ORIGINS` | `https://your-app.vercel.app` (exact origin, no trailing slash) |
| `SESSION_COOKIE_SECURE` | `true` |
| `SESSION_COOKIE_SAMESITE` | `lax` (the Vercel rewrite makes the API same-origin) |
| `CONTENT_ENCRYPTION_KEY` | 32-byte key: `python -c "import base64,secrets; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"` |
| `CONTENT_ENCRYPTION_KEY_ID` | `v1` |
| `CONTENT_ENCRYPTION_OLD_KEYS` | only during a rotation; JSON map of old id to old key |
| `TRUSTED_PROXY_HOPS` | `1` (read the guest IP from the Render proxy only) |
| `SCHEDULER_TOKEN` | output of `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `FRONTEND_BASE_URL` | `https://your-app.vercel.app` (used in email links) |
| `SESSION_TTL_HOURS` | `168` |
| `LOG_LEVEL` | `INFO` |

Optional: `TURNSTILE_SECRET_KEY` turns on Cloudflare Turnstile for guest
entries. Leave it empty to keep the check off.

`APP_ENV=production` makes the API refuse to start without a real `SECRET_KEY`,
without `SESSION_COOKIE_SECURE=true`, and without
`CONTENT_ENCRYPTION_KEY`. Keep the content key in a password manager. If you
lose it, capsule and letter text cannot be recovered.

After the first deploy with the key, encrypt old plaintext rows once:

```bash
MONGODB_URI="..." CONTENT_ENCRYPTION_KEY="..." \
  python scripts/migrate_encrypt_content.py --dry-run
MONGODB_URI="..." CONTENT_ENCRYPTION_KEY="..." \
  python scripts/migrate_encrypt_content.py
```

Run it from the repository root with the backend dependencies installed. It is
safe to run twice and never deletes a record.

### Rotating the content key

Use this when you replace `CONTENT_ENCRYPTION_KEY`. Do not remove the old key
until the migration finishes.

1. Generate a new key and choose a new id, for example `v2`.
2. In Render, set `CONTENT_ENCRYPTION_KEY` to the new key,
   `CONTENT_ENCRYPTION_KEY_ID=v2`, and keep the old key in
   `CONTENT_ENCRYPTION_OLD_KEYS={"v1":"<old-key>"}`. Deploy.
3. Open an existing capsule and letter. Old values must still read.
4. Run the migration twice, first as a dry run:

   ```bash
   MONGODB_URI="..." CONTENT_ENCRYPTION_KEY="<new>" \
     CONTENT_ENCRYPTION_KEY_ID=v2 \
     CONTENT_ENCRYPTION_OLD_KEYS='{"v1":"<old>"}' \
     python scripts/migrate_encrypt_content.py --dry-run
   ```

   Then run it without `--dry-run`.
5. Run the dry run again. It must report zero re-encrypted rows and zero
   failures.
6. Remove `CONTENT_ENCRYPTION_OLD_KEYS` and redeploy. Archive the old key.
   Keep it while old backups still contain `v1` ciphertext.

If you need to roll back, make the old key active again and add the new key to
the old-key map. Otherwise values written after the rotation cannot open.

4. Deploy. Then check:

   ```bash
   curl https://<service-name>.onrender.com/api/v1/health
   curl https://<service-name>.onrender.com/api/v1/health/database
   ```

   The second call must return `"connected": true`. If it returns 503, read the
   Render logs: the usual causes are a wrong password, a missing Atlas IP
   entry, or a URL-encoded character.

5. Swagger UI: `https://<service-name>.onrender.com/docs`.

---

## 4. Deploy the frontend on Vercel

1. <https://vercel.com/new> → import the same repository.
2. Project settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
   - **Install Command**: `npm install`
3. Environment variable (Production, Preview and Development):

   ```
   VITE_API_BASE_URL=/api/v1
   ```

   Vite bakes this value into the build. Change it and you must redeploy.
4. Open `frontend/vercel.json`. Replace the host in the `/api/:path*` rewrite
   with your real Render URL:

   ```json
   {
     "source": "/api/:path*",
     "destination": "https://<service-name>.onrender.com/api/:path*"
   }
   ```

   The second rewrite still sends every other route to `index.html`, so
   `/connection` and `/book/<slug>` work on refresh. The browser now calls the
   API on its own domain, so the session cookie is first-party.

   Local development is unchanged: Vite proxies `/api` to
   `http://127.0.0.1:8000`. Set `VITE_API_BASE_URL=/api/v1` in
   `frontend/.env.local` if you prefer the proxy; the default absolute URL also
   works.

---

## 4b. Scheduled work (letters and capsule unlocks)

Letters are delivered and capsules unlock by a small job. It is safe to run
often; it only touches due records.

**Preferred: GitHub Actions, no paid service.**

1. Set repository secrets:
   - `EVERPAGES_API_URL` — `https://<service-name>.onrender.com`
   - `SCHEDULER_TOKEN` — the same value as the Render variable
2. `.github/workflows/scheduler.yml` calls
   `POST /api/v1/internal/run-scheduler` every 15 minutes. You can also run it
   by hand from the Actions tab.

The endpoint compares `X-Scheduler-Token` to `SCHEDULER_TOKEN` in constant
time. Without the variable it answers 503.

**Alternative: Render cron (may be a paid plan).** The blueprint keeps an
optional, commented cron block. If you use it, the command is
`python scripts/run_scheduler.py --once`, schedule `*/15 * * * *`, and it needs
`MONGODB_URI`, `MONGODB_DB_NAME`, `SECRET_KEY`, `APP_ENV`, the SMTP values and
`CONTENT_ENCRYPTION_KEY` plus `CONTENT_ENCRYPTION_KEY_ID` (it must decrypt
letters). The GitHub Actions route needs no database access.

**Local**: `backend/.venv/Scripts/python scripts/run_scheduler.py --once`.

Without SMTP settings, due letters stay `scheduled` and nothing is sent. When
SMTP is configured, the job sends the letter and marks it `delivered`, or
marks it `failed` with the error in `last_error`.

Add these variables to the API service (and to the Render cron, if you keep
it):

| Key | Value |
| --- | --- |
| `SMTP_HOST` | e.g. `smtp.resend.com` or `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USERNAME` | provider username |
| `SMTP_PASSWORD` | provider password or API key |
| `SMTP_USE_TLS` | `true` |
| `EMAIL_FROM` | `EverPages <no-reply@your-domain.com>` |

Use a provider that allows SMTP. Resend, Brevo, Mailgun and Postmark all do.
Verify the sender domain first, or mail will go to spam.

When SMTP is set, the API sends the email verification link and the password
reset link. Set `FRONTEND_BASE_URL` to the Vercel URL so those links open the
right site. Without SMTP, production logs a warning and no account email is
sent; development and test print the token in the API log.

## 5. Connect the two

1. Copy the real Vercel URL, for example `https://everpages.vercel.app`.
2. In Render → Environment, set
   `CORS_ORIGINS=https://everpages.vercel.app`. Use a comma-separated list for
   more origins (preview deployments change URL on every push).
3. Save; Render restarts automatically.
4. Open `https://everpages.vercel.app/connection`. Both cards must be green.

If the browser console reports a CORS error, the origin in `CORS_ORIGINS` does
not match the address bar exactly. `https://www.example.com` and
`https://example.com` are different origins.

---

## 6. Cookies and the API rewrite (important)

Use the Vercel rewrite from section 4. The browser then calls `/api/...` on the
Vercel domain, and the session cookie is first-party. Keep
`SESSION_COOKIE_SAMESITE=lax` with `SESSION_COOKIE_SECURE=true`. This works in
iPhone Safari, Android Chrome and in-app browsers such as WhatsApp and
Instagram.

Fallback only: if you call Render directly from a different site, use
`SESSION_COOKIE_SAMESITE=none` with `SESSION_COOKIE_SECURE=true`. Browsers
accept it, but Safari, private mode and some in-app browsers block third-party
cookies, so sign-in can fail there. A custom domain with the UI on
`app.example.com` and the API on `api.example.com` is more reliable than
`SameSite=None`, but the rewrite is simpler and needs no extra domain.

Never use `SameSite=None` without HTTPS. The app refuses to start in that
combination.

---

## 7. Post-deploy checklist

- [ ] `GET /api/v1/health` returns 200.
- [ ] `GET /api/v1/health/database` returns `connected: true`.
- [ ] `/docs` loads and lists `/api/v1/public/*`, `/api/v1/auth/*` and
      `/api/v1/internal/run-scheduler`.
- [ ] Frontend `/connection` shows both services green.
- [ ] Register a test account. The cookie is `HttpOnly`, `Secure`,
      `SameSite=Lax`, and it is set for the Vercel host.
- [ ] Reload the page and call `/api/v1/auth/me`; it returns the user.
- [ ] Logout clears the cookie and `/auth/me` returns 401.
- [ ] **iPhone Safari:** sign in, reload, and create a diary.
- [ ] **Android Chrome:** sign in, reload, and create a diary.
- [ ] **WhatsApp in-app browser:** open `/book/<slug>` in a private window
      with no account, write an entry, and reach the success page.
- [ ] The owner sees the guest entry, can favourite it, mark it read and delete
      it.
- [ ] An anonymous entry shows no name in the owner dashboard.
- [ ] Six quick guest submissions from one connection return 429.
- [ ] GitHub Actions → *EverPages scheduler* → Run workflow succeeds.
- [ ] No secret appears in the GitHub repository or the Vercel/Render logs.

---

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| CORS error in the browser | `CORS_ORIGINS` mismatch | Add the exact frontend origin, no trailing slash |
| Login returns 200 but `/me` is 401 | Cookie not sent cross-site | Use the Vercel `/api` rewrite; if you must call Render directly, read section 6 |
| `/health/database` returns 503 | Atlas URI, password or IP allowlist | Check Render logs, URL-encode the password, allow Render IPs |
| Render build fails on `pymongo` | Old Python or pip | Set `PYTHON_VERSION=3.13.5` and upgrade pip in the build command |
| First request very slow | Free instance was asleep | Expected; upgrade the plan or ping `/api/v1/health` |
| `/connection` 404 after refresh | SPA rewrite missing | Keep `frontend/vercel.json` and the `frontend` root directory |
| Verification email never arrives | No SMTP settings, or no `FRONTEND_BASE_URL` | Set `SMTP_HOST` and friends and check the spam folder; in development the API logs the token |
| Letters stay `scheduled` forever | Cron job not running, or no SMTP | Run `scripts/run_scheduler.py --once`; check the cron logs and SMTP values |
| API fails at startup with a content key error | Missing or invalid `CONTENT_ENCRYPTION_KEY` in production | Set a 32-byte base64 or hex key; use the rotation steps to replace an existing key |
| Capsule or letter read returns 500 | Key id or key changed after encryption | Restore the matching key and key id, or add the old key to `CONTENT_ENCRYPTION_OLD_KEYS` |

---

## 9. Updating the deployment

```bash
git add .
git commit -m "Describe the change"
git push origin main
```

Render and Vercel redeploy from `main` automatically. Database indexes are
created at API startup, so a new index needs one restart.

## 10. Security notes for real users

- Rotate `SECRET_KEY` and the Atlas password if either leaks. Rotating
  `SECRET_KEY` does not log users out because sessions are database records.
- Back up `CONTENT_ENCRYPTION_KEY` and its key id. Losing them loses capsule
  and letter text. To rotate, keep the old key in
  `CONTENT_ENCRYPTION_OLD_KEYS`, re-encrypt, then remove it.
- Keep Atlas network access as narrow as your hosting allows.
- Set `APP_ENV=production`; it blocks the insecure development defaults.
- Back up Atlas (M0 has no automatic backups; export with `mongodump`).
- Login, register, reset and guest writes are rate limited in MongoDB.
- Guest entries are plain text with a tiny Markdown subset. Raw HTML is
  stripped on the server and never rendered as HTML.
- Capsule and letter text is encrypted with AES-256-GCM. Keep
  `CONTENT_ENCRYPTION_KEY` outside the repository and backed up. See
  [SECURITY.md](SECURITY.md).
- Atlas M0 has no automatic backups: use `scripts/backup_mongo.sh` or the
  PowerShell version.
