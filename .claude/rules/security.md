---
paths:
  - "backend/app/**/*.py"
  - "backend/.env.example"
  - "frontend/src/services/**"
  - "frontend/src/store/**"
  - "frontend/src/components/ProtectedRoute.jsx"
---

# Security

## Current auth model
- **Passwords:** hashed with bcrypt (`app/utils/auth.py`).
- **Tokens:** JWT HS256 with a `sub` claim holding the user id. They expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 1440).
- **Request check:** `get_current_user` returns 401 (with `WWW-Authenticate: Bearer`) for a missing, invalid or expired token and for a deleted account, and 403 for an inactive one.
- **Emails** are stored and looked up in lowercase (schema validators). Blank optional fields (`phone`, `avatar_url`) mean `None`. A uniqueness race on commit is a 409, not a 500.
- **Frontend storage:** the frontend keeps the token in `localStorage` (`agrimind_token`, `agrimind_user`), and `services/api.js` clears both on any 401.
- **CORS:** allowed only for localhost and 127.0.0.1 on ports 5173 and 3000 (`CORS_ORIGINS`).

## Fixed in Phase 3 (2026-12-04), with tests in `test_security.py`
- `SECRET_KEY`: a missing key, a known default (including the old one that used to be hardcoded) or one under 32 characters is replaced by a random per-process key, and startup warns. Tokens signed with the old public default are rejected.
- Admin self-registration is gone (roles `farmer`/`shop_owner` only). `require_role()` still exists for future admin routes.
- Every route except `/`, `/health`, `/auth/register` and `/auth/login` requires a token (`test_every_non_public_route_requires_a_token` walks `app.routes`).
- `/uploads` is no longer a public static mount. Images are served by `GET /disease/images/{uuid}.{ext}` only to the scan's owner, with the name validated against the upload pattern.
- `/disease/detect` checks that `farm_id` belongs to the caller (404 otherwise).
- Rate limiting covers login, registration, chat messages and disease scans. The limiter tracks at most 10,000 keys (idle keys pruned, then the oldest evicted).
- 422 responses never echo submitted values. The auth schemas are bounded, and `PATCH /auth/me` with `null` is a 422.
- `npm audit` reports 0 vulnerabilities after `npm audit fix` (patch/minor updates within the existing ranges).

## Remaining limits
- Rate limits and the random fallback key are **per process**. Several workers or hosts need a shared store (Redis) and an explicit `SECRET_KEY`.
- The client IP is the direct peer. Behind a reverse proxy, configure trusted proxy headers before relying on the per-IP limits.
- The JWT lives in `localStorage` (XSS-readable), and there is no refresh-token or revocation mechanism. Changing this needs the user's approval (see Rules).
- Registration answers 409 for an email that already exists, which allows account enumeration. That is a common trade-off for usability.
- A request refused by the per-email login limit still counts against the per-IP limit (slightly faster lockout; accepted).
- Dependencies are audited with `pip-audit` (in `requirements-dev.txt`; run `pip-audit` from `backend/` with the venv active) and `npm audit`. Both were clean on 2026-12-10, after upgrading FastAPI 0.166 / Starlette 1.10, PyJWT 2.15, Pillow 13, python-multipart 0.0.34, python-dotenv, dnspython and filelock. `requirements.txt` sets those versions as security floors. Re-run both audits before each release.

## Live data (Phase 5)
- Farm coordinates go only to Open-Meteo, rounded to 2 decimals (~1 km), and are never put into the LLM context (only district and state are).
- The data.gov.in key travels only as a query parameter to `api.data.gov.in` and is never logged; base URLs must be `https://`.
- `/weather` and `/market/prices` are authenticated, rate limited per user (`RATE_LIMIT_LIVE_DATA`), and the weather route is scoped to the caller's farms. In chat, the agent may make at most `MAX_MANDI_LOOKUPS_PER_ANSWER` (2) price lookups per answer, so it cannot drain the shared key's quota.
- Upstream text (market, district, variety…) is reduced to `[A-Za-z0-9 .,&()/'-]`, 60 characters, before it reaches the LLM or a Markdown table (prompt/Markdown injection). Invalid-input messages never echo the input.
- `app/integrations/__init__.py` silences httpx INFO logging (it would print the URL with the key), caps response bodies at 2 MB (`bounded_get`), sends an explicit `USER_AGENT` (no personal data; data.gov.in's firewall stalls httpx's default agent), and the timeouts are clamped: `LIVE_DATA_TIMEOUT_SECONDS` (Open-Meteo) to 1–30 s, `MANDI_TIMEOUT_SECONDS` (data.gov.in, default 30 s because it is slow) to 1–60 s.

## Rules
- A 500 response never contains exception text. Call `logger.exception(...)` and return a generic `detail` (fixed in Phase 2 in the crop, treatment, growth-guide and disease routers).
- Never print, log or commit `backend/.env`, real keys or JWTs. Pass LLM keys through `_redact_key` in any log line.
- Validate uploads by extension and size, as `disease.py` does, before writing them to disk. Keep filenames server-generated (UUIDs).
- Every query on user-owned data must filter by `current_user.id`.
- Don't change the token storage location or the auth flow without the user's approval: the frontend stores and `api.js` depend on it.
