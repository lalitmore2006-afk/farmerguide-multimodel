---
paths:
  - "backend/test_*.py"
---

# Backend tests

All test files live directly in `backend/` and must be run from there with the venv active (Python 3.11). Every file uses `fastapi.testclient.TestClient(app)`, so importing a test file loads the ViT and crop models.

| File | Style | How to run | Covers |
|---|---|---|---|
| `test_step0.py`–`test_step4.py` | Script: `run_stepN_tests()` with asserts and prints. pytest collects **nothing** from them. | `python test_stepN.py` | 0: auth, farms, chat shell. 1: disease. 2: crop. 3: treatment. 4: growth guide. |
| `test_step5.py` | `unittest.TestCase` | `python -m pytest test_step5.py` or `python test_step5.py` | Soil and fertilizer engine and its API |
| `test_system_accuracy.py` | pytest, with a `token` fixture. It can also run as a script. | `python -m pytest test_system_accuracy.py -v` | Chat orchestrator scenarios, real ViT inference, OOD rejection |
| `test_llm_orchestrator.py` | pytest, with LLM HTTP calls mocked through `unittest.mock.patch` | `python -m pytest test_llm_orchestrator.py::<test_name> -v` | Provider fallback, the unconfigured-LLM path, coreference, scan linking, latency, session isolation |
| `test_llm_providers.py` | pytest; HTTP mocked | `python -m pytest test_llm_providers.py -v` | Groq/OpenAI-compatible round trips, provider order and config, 429 cooldown and recovery (a fake `_cooldown_clock`, so no real-time sleeps), placeholder keys, key redaction, startup status |
| `test_security.py` | pytest | `python -m pytest test_security.py -v` | Token required on every non-public route, no admin signup, owner-only scan images, farm ownership, 422 without echoed input, profile validation, rate limiter, SECRET_KEY policy |
| `test_api_hardening.py` | pytest | `python -m pytest test_api_hardening.py -v` | No exception text in 500s, unreadable uploads (400, not saved), foliar check fails closed, growth schedule 404/422 and India date |
| `test_chat_agent.py` | pytest; `httpx.Client.post` mocked, providers pinned | `python -m pytest test_chat_agent.py -v` | Tool-calling agent: Gemini/OpenAI round trips, agent loop limits and fallback, tools, banned-chemical guardrail, deterministic path, `/chat/message` API |
| `test_accuracy_cleanup.py` | pytest; no network | `python -m pytest test_accuracy_cleanup.py -v` | Whole-name crop/label matching in the treatment engine (`crop_on_label`, `crop_listed`), unmatched problems not prescribed, no invented crop confidence, attributed model benchmarks |
| `test_chat_farm_context.py` | pytest; `orchestrator.process_query` spied | `python -m pytest test_chat_farm_context.py -v` | Chat `farm_id`: selected farm's values and own location, other user's farm 404 with nothing saved, bounded id, default first farm |
| `test_knowledge_base.py` | pytest; no network; fake hash embedder injected, `agent_tools.knowledge_base` patched, LLM HTTP mocked and providers pinned | `python -m pytest test_knowledge_base.py -v` | Document library: NFC, Devanagari tokens, chunk overlap/pages (txt and PDF), build/search EN+HI, unrelated query empty, model mismatch, unlisted and garbled files, PDFs with repeated pages, re-check after a `CHECKS_VERSION` change without re-embedding, trailing form feed, pages under `MIN_PAGE_WORDS` give no passage, incremental rebuild, reload; agent tool offered only when ready, `[K#]` citations and Sources list, banned guardrail after citations; deterministic excerpts. One real-model test runs only if the e5 weights are present. |
| `test_pesticide_regulation.py` | pytest; no network, no LLM | `python -m pytest test_pesticide_regulation.py -v` | Banned/restricted data against the DPPQ&S list of 31.10.2026 (statuses, S.O. references, entry count), detection of added names (trade names, Hindi/Marathi), containment (a name inside a longer one not reported twice; separate mentions both reported), Markdown emphasis, registered relatives (meptyldinocap) not flagged, safety-check fallback, `RESTRICTED_USES` notice as information |
| `test_pesticide_registry.py` | pytest; no network, no LLM | `python -m pytest test_pesticide_registry.py -v` | CIB&RC registered-use dataset (provenance, every verified row's dose identity, a PDF spot-check), per-acre/area/tank arithmetic, crop and pest matching (no substitution), spray plans without banned actives, tank-mix verdicts (banned, restricted, DAESI table and rules, documented pairs, ready-mixes, unknown products, input bounds), `/treatment/spray-plan`, `/mix-check`, `/registered-crops`, the two agent tools, grounding vocabulary, deterministic chat routing |
| `test_language_speed.py` | pytest; LLM HTTP mocked (helpers from `test_chat_agent.py`) | `python -m pytest test_language_speed.py -v` | Verified translation (numbers, chemical names, cache, per-string fallback), `/i18n/translate` auth/validation/statuses, chat in the saved language (agent prompt rule, rule-based answer translated or English with a note), `PATCH /auth/me` language, the photo-scan answer (crop, disease, cause, symptoms, 15 L dose, waiting period), timeout-retry budget rule, Gemini 3 thinking level and its fallback, brief-answer rule |
| `test_live_data.py` | pytest; `app.integrations.weather._http_get` / `mandi._http_get` patched | `python -m pytest test_live_data.py -v` | Open-Meteo parsing, rounding, cache and failures, advisories; mandi field mapping, statuses, key never logged; `/weather` and `/market` endpoints; agent tools and deterministic weather/market answers |

## Isolation, side effects and fixtures
- **Every test file must `import testing_env` before any `app` import** (pytest also loads it via `backend/conftest.py`, which refuses to run if the app is bound to the real DB). `testing_env.py`:
  - sets `DATABASE_URL` and `UPLOAD_DIR` to a throwaway folder `backend/.test_runtime/run-<pid>/` (gitignored), created fresh per test process so parallel runs don't collide;
  - blanks `GROQ_API_KEY`, `GEMINI_API_KEY` and `OPENAI_API_KEY` (and `verify_isolation()` refuses to run if any is set), so no test can make a live LLM call;
  - blanks `DATA_GOV_IN_API_KEY` and points `OPEN_METEO_BASE_URL` at an `.invalid` host, so no test can reach a live data API (`verify_isolation()` checks both);
  - points `KNOWLEDGE_DOCS_DIR`/`KNOWLEDGE_INDEX_DIR` at empty folders in the run folder, so the app's document library is always empty in tests (`verify_isolation()` refuses the real index); library tests build their own in `tmp_path`;
  - raises every `RATE_LIMIT_*` to 100000/60, because the suite signs in from one client address (the limiter is tested directly in `test_security.py`);
  - provides `auth_headers(client)`, which creates the tables, signs in the test farmer and returns Bearer headers (the step scripts put it on their module-level client), and `ensure_test_farmer(client)` to register `farmer_test@agrimind.ai` / `strongpassword123` in the empty DB.
- Tests therefore no longer write to `backend/agrimind.db` or `backend/uploads/` (verified by file hash before/after a full run).
- `test_system_accuracy.py` still *reads* fixture images from the **gitignored** `backend/uploads/`: `sample_tomato_early_blight.jpg` and `6a9b1511-f74d-459f-b130-a94216f33538.jpeg`. Don't delete files in `uploads/`. On a fresh clone, these disease tests fail because the images are missing.
- Chat tests exercise the no-LLM path unless they mock `httpx` and pin `llm_service.providers_in_order`, as `test_chat_agent.py` does.

## Reporting
State which files were run and the exact pass/fail output. Record the results in `project_status.md` §10.
