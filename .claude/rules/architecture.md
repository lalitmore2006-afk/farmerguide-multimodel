# System architecture & cross-layer contracts

This file has no `paths` frontmatter, so it loads in every session. Layer-specific detail lives in `backend.md`, `ml-components.md`, `frontend.md`, `security.md` and `testing.md`.

## Topology
```
React SPA (Vite :5173) ──/api/v1 + JWT Bearer──► FastAPI (:8000) routers ──► SQLite (backend/agrimind.db)
   │  dev proxy: /api → :8000                          │
   │                                                  ├─► app/ml/* singletons (ViT detector, crop ensemble, rule engines)
   │                                                  └─► /chat ─► orchestrator ─► specialist engines ─► guardrails ─► LLM (optional)
   │                                                                     └─► document library (data/knowledge_index/, optional RAG)
   └── <AuthImage> ── GET /api/v1/disease/images/<uuid>.<ext> (owner only) ◄── backend/uploads/
```

## Layer responsibilities
| Layer | Location | Owns |
|---|---|---|
| HTTP/API | `backend/app/routers/*.py` | Auth dependency, validation, DB reads and writes, calling ML modules, response shaping |
| Data | `app/models/__init__.py`, `app/schemas/__init__.py`, `app/database.py` | ORM tables, Pydantic I/O contracts, sessions, `init_db()` |
| Live data | `backend/app/integrations/*.py` | Clients for free external APIs (Open-Meteo weather, data.gov.in mandi prices): validation, TTL cache, status dicts, never raise, never invent values. **No DB access.** |
| Intelligence | `backend/app/ml/**` | Inference, rule engines, intent analysis, orchestration, LLM calls. **No DB access.** Routers pass context in as dicts. |
| Knowledge | `backend/app/ml/knowledge_base/` + `data/knowledge/` | Document library (RAG): index built offline by `ml_training/build_knowledge_index.py`, read-only search at runtime, citations from `sources.json` provenance. **No DB access.** |
| Config | `app/config.py` | Every setting comes from environment variables, with defaults |
| UI | `frontend/src/**` | Pages per feature, Zustand stores, the single Axios client |

## Cross-layer contracts (change every listed file together)
1. **Chat response:** `orchestrator.process_query()` in `thinking_engine.py` returns this dict:
   ```
   {response_text, intent, intent_label, models_used, confidence, thought_process[], entities_extracted, latency_ms, suggested_actions[]}
   ```
   `process_query` also takes an optional `farm_location` (`{lat, lng, state, district}`, non-null values only), which `routers/chat.py` builds from the farm chosen for the message (the request's optional `farm_id`, which `ChatPage` sends as the selected `activeFarm` and the router checks for ownership, 404 otherwise; without it, the first farm, with its location taken from the first farm that has one); coordinates are used only for the weather tool and are never put into the LLM context. It also takes an optional `language` (`en`/`hi`/`mr`), which `routers/chat.py` reads from `current_user.language_pref`: the agent is told to write the answer in it (Western digits, chemical names in English letters), and a rule-based answer, or AgriMind's appended notices, are translated by `app/ml/translator.py` (numbers and chemical names verified) or shown in English with a hand-written note in that language. `routers/chat.py` stores `intent_label` as `intent_detected`, plus `models_used` and `confidence`. It attaches `thought_process`, `suggested_actions` and `latency_ms` to the `ChatMessageResponse`; those three are **not stored**, so they don't come back when you reload history. `pages/ChatPage.jsx` renders them. Each thought is `{stage, icon, detail, duration_ms}`.
2. **Specialist handler:** every `_reason_<intent>` method returns `(result_dict, models_used)`, where `result_dict` has `advisory_markdown` and optionally `suggested_actions` and `confidence`. The handlers run only on the deterministic path (no LLM provider available, or all failed). Their `advisory_markdown` is returned after `_validate_guardrails`. On the agent path, the LLM calls the tools in `agent_tools.py` instead (see `ml-components.md`).
3. **Disease detection:** `detector.predict()` returns a dict that includes `crop`, `disease`, `confidence`, `is_healthy`, `treatment`, `pesticide`, `dosage`, `is_valid_leaf` and `top_candidates`. `routers/disease.py` persists the core fields to `DiseaseScan` and returns `{scan_id, image_url, **prediction}`. `pages/DiseaseDetection.jsx` hides treatment when `is_valid_leaf === false`. Chat links a scan by matching `image_url` against `DiseaseScan.image_path`.
4. **Auth:** `POST /auth/login` and `POST /auth/register` return `{access_token, token_type, user}`. `useAuthStore` stores these in `localStorage` (`agrimind_token`, `agrimind_user`), and `services/api.js` sends the token as `Authorization: Bearer`.
5. **Errors:** the backend raises `HTTPException(detail=str)`, and the frontend shows `err.response?.data?.detail`.

## Architectural constraints
- **Model loading happens at import.** Importing `app.main` loads torch and the 343 MB ViT plus the crop ensemble. Startup and every test run pay this cost. Everything runs in one process with the models in memory, and inference is synchronous inside the request.
- **No migrations.** `Base.metadata.create_all` only creates missing tables. Column changes need a user decision about the existing `agrimind.db`.
- **SQLite** with `check_same_thread=False`. `DATABASE_URL` can point to another DB, but nothing has been tested with one.
- **Knowledge lives in code.** Pesticides, soil benchmarks, growth guides and the crop catalog are Python dicts. The `crop_info`, `pesticide_info` and `market_prices` tables are unused.
- **Env loading.** Nothing calls `load_dotenv`; the env file has to be supplied by uvicorn's `--env-file` or by VS Code.
- **Dev-only wiring.** CORS allows only localhost; the frontend relies on the Vite proxy, and no production base URL exists.
- **Live data is optional.** Weather and mandi failures come back as a status (`unavailable`, `rate_limited`, `not_configured`, `no_data`, `invalid_input`); pages, tools and handlers show that honestly and never fall back to made-up numbers. Caches and limits are per process.
- **The document library is optional.** With no index (or a model mismatch, or missing weights) the search tool is not offered and the general handler shows its usual menu. Agent answers that cite library passages end with a Sources list appended by AgriMind, inside `response_text`; contract 1 is unchanged.
- **The LLM is optional.** Every chat path must still work, returning the specialist output, when no keys are configured or the provider fails.

## Change checklists
- **New endpoint:** a router function, its schema in `schemas/__init__.py`, registration via `routers/__init__.py` and `main.py` (for a new router), the auth dependency and user scoping, a test, and a frontend call through `api.js`.
- **New chat intent:** keywords in `intent_analyzer.py`, the dispatch branch in `process_query`, a `_reason_<intent>` handler that follows contract 2, and a test in `test_llm_orchestrator.py`-style pytest.
- **New page:** the page in `pages/` with a named export, a route in `App.jsx`, and an entry in `Sidebar.jsx`.
- **New DB column:** the model, the schemas, and a plan for existing DBs. This needs user approval.
