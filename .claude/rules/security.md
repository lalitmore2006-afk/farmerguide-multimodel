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
- **Request check:** `get_current_user` returns 401 for an invalid or expired token, 404 for an unknown user and 403 for an inactive one.
- **Frontend storage:** the frontend keeps the token in `localStorage` (`agrimind_token`, `agrimind_user`), and `services/api.js` clears both on any 401.
- **CORS:** allowed only for localhost and 127.0.0.1 on ports 5173 and 3000 (`CORS_ORIGINS`).

## Known gaps (they exist today; don't make them worse, and fix them only when asked)
- `SECRET_KEY` has a hardcoded development default in `config.py`, so the app runs without the real secret set.
- Users can self-register with `role="admin"`: the `UserRegister` schema accepts farmer, shop_owner or admin. `require_role()` exists but no route uses it.
- The treatment, growth-guide and soil routers, plus `/crop/catalog`, `/crop/profitability` and `/disease/classes`, have no authentication.
- `/uploads` is served as public static files, so anyone with a scan image's UUID filename can fetch it.
- `/disease/detect` saves the `farm_id` query parameter without checking that the farm belongs to the caller.
- The inference error path returns `str(e)` in the response's `detail`.
- There is no rate limiting.

## Rules
- Never print, log or commit `backend/.env`, real keys or JWTs. Pass LLM keys through `_redact_key` in any log line.
- Validate uploads by extension and size, as `disease.py` does, before writing them to disk. Keep filenames server-generated (UUIDs).
- Every query on user-owned data must filter by `current_user.id`.
- Don't change the token storage location or the auth flow without the user's approval: the frontend stores and `api.js` depend on it.
