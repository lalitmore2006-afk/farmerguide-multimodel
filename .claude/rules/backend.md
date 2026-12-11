---
paths:
  - "backend/app/**/*.py"
---

# Backend API & data layer

## Layout
- `app/main.py` registers the routers listed in `app/routers/__init__.py` under the `/api/v1` prefix (`API_V1_PREFIX`). A new router has to be exported there and then included in `main.py`. `main.py` also installs the request-validation (422) handler described under Conventions.
- Each router file defines `router = APIRouter(prefix=..., tags=[...])`. Routers return Pydantic schemas (`response_model=`) for CRUD and plain dicts for the ML endpoints.
- Dependencies come in through `Depends(get_db)` and `Depends(get_current_user)`. Sessions are opened per request by `get_db()` in `app/database.py`.

## Endpoints (prefix `/api/v1`)
| Router | Prefix | Auth | Endpoints |
|---|---|---|---|
| auth.py | `/auth` | `/me` only; register/login are rate limited per IP | POST register, POST login, GET/PATCH me |
| farm.py | `/farms` | all | CRUD farms; POST/GET `/{farm_id}/crops` |
| chat.py | `/chat` | all | GET/POST sessions, GET `sessions/{id}/messages`, POST message, DELETE session |
| disease.py | `/disease` | all | POST detect (multipart, rate limited, `farm_id` must be the caller's), GET history, POST `/{scan_id}/feedback`, GET `/images/{uuid}.{ext}` (owner only), GET classes |
| crop.py | `/crop` | all | POST recommend, GET `from-farm/{farm_id}`, GET catalog, GET `profitability/{crop_key}` |
| treatment.py | `/treatment` | all (router-level) | POST recommend, POST safety-check, GET pesticides / organic / banned-list; GET registered-crops, POST spray-plan (crop, 1–3 problems, area, tank, optional soil type/pH; 404 unknown crop), POST mix-check (2–5 products, optional crop; 422 on fewer than two distinct) — 503 if the CIB&RC data file is missing |
| growth_guide.py | `/growth-guide` | all (router-level) | POST schedule, GET crops, GET `/{crop_name}` |
| soil_advisory.py | `/soil` | all (router-level) | POST advisory, GET benchmarks / crops / fertilizers |
| weather.py | `/weather` | all; rate limited per user | GET `forecast?farm_id=` (defaults to the first farm with a location; 404 no farm, 409 farm has no location, 503 service unavailable or rate limited) |
| i18n.py | `/i18n` | all; rate limited per user (`RATE_LIMIT_TRANSLATE`) | POST `translate` (`{language: hi\|mr, texts: 1–60 strings ≤4000 chars}` → `{language, translations: [string\|null], status: ok\|partial\|unavailable, cached}`; null = could not be translated safely, show the English) |
| market.py | `/market` | all; `prices` rate limited per user | GET `status` (`{configured, source}`), GET `prices?commodity&state&district&market` (200 for `ok`/`no_data`, 422 invalid input, 503 not configured or unavailable) |

Authenticated routes scope every query to the current user, for example `Farm.owner_id == current_user.id` and `ChatSession.user_id == current_user.id`. New endpoints must do the same.

## Database (`app/models/__init__.py`)
- Primary keys are UUID strings (`generate_uuid`). Timestamps use the timezone-aware `utcnow()`.
- Tables: `users` → `farms` → `farm_crops`; `users` → `disease_scans`; `users` → `chat_sessions` → `chat_messages` (the `models_used` column is JSON).
  - User relationships cascade `delete-orphan`.
- `crop_info`, `pesticide_info` and `market_prices` have schemas but **no data and no API**. The knowledge the app actually uses lives in Python dicts under `app/ml/*/database.py`.
- There are no migrations. `init_db()` only creates missing tables, so a schema change to an existing table needs the user's decision (for example, recreating the dev DB).

## Data flow
- **Live data** (`app/integrations/`): `weather.get_forecast(lat, lon)` rounds coordinates to 2 decimals before sending or caching, and computes advisories only from the returned numbers. `mandi.get_prices(...)` reads the dataset's field ids from the API's `field` list, so differently named data.gov.in resources work, and never logs the key. Both cache results for `WEATHER_CACHE_SECONDS`/`MANDI_CACHE_SECONDS` and expose an `_http_get` seam that tests patch.
- **Disease detection:** checks the extension against `ALLOWED_IMAGE_EXTENSIONS` and the size against `MAX_UPLOAD_SIZE_MB`, runs `detector.predict` in the threadpool, one inference at a time (`_INFERENCE_SLOTS` semaphore). Only `InvalidImageError` (undecodable bytes) gives a 400; any other failure is a logged, generic 500, and in both cases nothing is saved. It then saves the image to `uploads/<uuid><ext>` (also in the threadpool), stores a `DiseaseScan` whose `id` is that uuid, and returns `{scan_id, image_url, **prediction}`.
- **Chat message** (`POST /chat/message`) runs in two short transactions, so no DB connection is held while the orchestrator works (up to `LLM_AGENT_TIME_BUDGET_SECONDS`):
  1. Gets the caller's session or creates one, reads the last 10 earlier messages as history, builds the farm and scan context, then saves the user message (plus the session title on the first message) and commits. Only plain values cross this commit, because it expires every ORM object, `current_user` included.
  2. Calls `orchestrator.process_query` with those values. If it raises, the request fails with a bare 500, but the user message stays saved.
  3. Saves the assistant message in a second transaction and adds `thought_process`, `suggested_actions` and `latency_ms` to the response. Those three fields are not stored.
- Chat farm context: the farm in the request's optional `farm_id` (owner-checked before anything is saved, 404 otherwise; its own location only, never another farm's), else the user's first farm, recorded agronomic values only (`soil_type`, `area_acres`, `n`, `p`, `k`, `soil_ph`, `organic_carbon`, plus `primary_crop` from the farm's most recent active `FarmCrop`). Null values are left out, nothing is defaulted, and the farm name is never sent.
- Chat scan link: `image_url` must be exactly the `/uploads/<uuid><ext>` URL that `/disease/detect` returned. It is matched by equality against `DiseaseScan.image_path`, scoped to the caller.

## Conventions
- Each module begins with a docstring headed `AgriMind AI — <name>`, and sections are separated by `# ─── Section ───` banner comments.
- Errors are raised with `HTTPException` using `status.HTTP_*` constants and a human-readable `detail`. The frontend shows `detail` in toasts.
- Request schemas validate at the boundary. Farm and farm-crop text fields are capped at their column sizes, because SQLite does not enforce `String(n)` (`address` is a `Text` column, capped at 500); chat `content` is capped at 4000 characters. Farm and crop numbers must be finite: area, N, P, K and OC `>= 0`, pH 0–14, latitude ±90, longitude ±180. `ChatMessageCreate.image_url` only accepts the upload URL pattern built from `ALLOWED_IMAGE_EXTENSIONS`, and `session_id` is at most 36 characters. Auth schemas: registration allows the roles `farmer`/`shop_owner` only (no admin self-signup), a password of 8–72 **bytes** (bcrypt's limit), `language_pref` en/hi/mr and a phone pattern. `UserUpdate` rejects `null` for `full_name`/`language_pref`, allows only `https://` avatars, and a phone already in use gives 409.
- `FarmUpdate` is a partial update (`model_dump(exclude_unset=True)`): omitted fields stay unchanged and `null` clears a nullable field. `"name": null` is a 422, because `name` is a required column.
- Validation errors return FastAPI's 422 body **without `input`**, `{"detail": [{type, loc, msg, ctx}]}`, so submitted values (passwords) are never echoed. `detail` is a list there and a string for `HTTPException`. The handler in `main.py` turns non-finite numbers in `ctx` into `"Infinity"`, `"-Infinity"` or `"NaN"`, because a JSON response cannot contain them.
- Auth: `get_current_user` answers a missing token with 401 and `WWW-Authenticate: Bearer` (not FastAPI's default 403). Login spends one bcrypt check for unknown emails (`burn_password_check`), so timing doesn't reveal which accounts exist.
- Rate limits: `app/utils/rate_limit.py` is an in-memory sliding window, per process. 429 responses carry `Retry-After`. Limits come from the `RATE_LIMIT_*` settings: login per IP+email and per IP, register per IP, `/chat/message` and `/disease/detect` per user.
- Settings are always read from `app.config`; do not call `os.getenv` anywhere else.
