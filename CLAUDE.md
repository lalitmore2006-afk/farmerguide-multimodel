# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

AgriMind AI is an advisory web platform for Indian farmers. Logged-in users can do the following:
- Diagnose leaf diseases from photos.
- Get crop recommendations and profitability estimates.
- Get pesticide and treatment advice, with banned-chemical checks.
- Read crop growth schedules (package of practices).
- Get soil-health and fertilizer-bag calculations, based on ICAR norms.
- Use a chat advisor that routes questions to those engines.

- See the live weather forecast (Open-Meteo, no key) with spray, irrigation, heat and frost advisories, and daily mandi prices (Agmarknet via data.gov.in, needs a free `DATA_GOV_IN_API_KEY`). Both are in `backend/app/integrations/` (Phase 5).

**Standing directive** (updated by the user on 2026-12-04, replacing the old "no new features" rule in `project_status.md` §9):
- Treat this as a professional, production-grade product. Where something is missing or mismatched, add or fix it properly, not only the known gaps.
- Everything must be **free**: free-tier APIs and open data only. Never enable a paid service without the user's explicit approval.
- Never produce fake or random model outputs or invented agronomic data. That includes chemical doses, market prices, document citations, government scheme details and model metrics.
- Ground agricultural advice in the validated engines or in cited, authoritative sources. Farmer safety, factual accuracy and usability in English, Hindi and Marathi come first.
- Protect the user's existing data (`backend/agrimind.db`, untracked since Phase 2), and keep secrets out of git.
- Preserve the API contracts in `architecture.md`. Change one only together with all of its listed files.
- **Progress record:** `project_status.md` §10, the change log covering phases, decisions, test results, limitations and next steps. Read it when resuming, and update it at the end of each phase.
- Work in structured phases, each tested and independently reviewed before the next. Still ask before schema changes, deleting or untracking files, major architecture changes and new dependencies.

## Stack
- **Backend** (`backend/`): Python, FastAPI, SQLAlchemy 2 on SQLite, Pydantic v2, JWT auth (PyJWT plus bcrypt).
  - ML: PyTorch and transformers for the ViT disease model, scikit-learn and XGBoost for crop recommendation.
  - httpx for LLM calls (Gemini, with OpenAI as fallback).
  - Dependencies in `backend/requirements.txt` have minimum versions only (`>=`); there is no lockfile.
- **Frontend** (`frontend/`): React 19, Vite, React Router 7, Zustand, Axios, react-hot-toast, react-icons, plain CSS.
  - Files are `.jsx`/`.js`; `tsconfig.json` exists but no TypeScript is used or checked.
  - Dependencies are locked in `package-lock.json`.

## Commands

The backend venv (`backend/.venv`) is **Python 3.11.6**, while the system `python` is 3.14. Always activate the venv first.

```powershell
# Backend (run from backend/; code imports `app.*` relative to this directory)
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --env-file .env
#   Docs at /docs, health check at /health

# Tests (from backend/; see .claude/rules/testing.md)
python test_system_accuracy.py                 # main end-to-end validation script
python -m pytest test_llm_orchestrator.py -v
python -m pytest test_llm_orchestrator.py::test_llm_fallback_from_gemini_to_openai -v
python test_step1.py                           # test_step0-4 are plain scripts

# Frontend (from frontend/)
npm install
npm run dev        # :5173; proxies /api to 127.0.0.1:8000
npm run build
```

Linters (Phase 2): the backend uses **ruff** (`backend/ruff.toml`, installed from `requirements-dev.txt`) and the frontend uses **ESLint** (`frontend/eslint.config.js`). Both must report zero findings. Run `python -m ruff check .` from `backend/` and `npm run lint` from `frontend/`. Neither side has a formatter or type checker. Also import the backend with `python -c "import app.main"` (this loads the models) and run `npm run build`.

## Architecture

The system topology, the cross-layer contracts, the architectural constraints and the change checklists are in `.claude/rules/architecture.md`, which loads in every session. In short: React SPA → FastAPI `/api/v1` (JWT) → ML singletons loaded when imported, plus the chat orchestrator → SQLite. Nothing calls `load_dotenv`; supply env vars with `--env-file .env` or a VS Code terminal.

Detail for each layer lives in rule files:

| Rule file | Applies to | Covers |
|---|---|---|
| `.claude/rules/architecture.md` | always | Topology, layer responsibilities, contracts, constraints, change checklists |
| `.claude/rules/backend.md` | `backend/app/**` | API layout, endpoints, DB schema, data flow, conventions |
| `.claude/rules/ml-components.md` | `backend/app/ml/**`, `backend/ml_training/**`, `backend/trained_models/**`, `backend/data/**` | Models, orchestrator, guardrails, training scripts |
| `.claude/rules/security.md` | backend app plus frontend auth files | Auth model, known security gaps, secrets |
| `.claude/rules/frontend.md` | `frontend/**` | Routing, state, API client, conventions |
| `.claude/rules/testing.md` | `backend/test_*.py` | Test styles, fixtures, side effects |

## Workflow & delegation
The global workflow in `~/.claude/CLAUDE.md` applies. This section maps it onto this project's agents (`.claude/agents/`) and skills (`.claude/skills/`).

Choose the tier by complexity. Don't invoke every subagent for every task: each one starts cold, and redundant agents add cost without adding quality.
- **Small** (one file or layer, a clear fix or a question): work inline with no subagents, then check the result yourself.
- **Medium** (several files in one layer): plan inline, delegate implementation to one of `backend-engineer`, `frontend-engineer` or `ml-engineer`, then run `/verify-work`.
- **Complex** (crosses layers, changes a contract or schema, or is security-sensitive):
  1. `system-architect` for requirements, design and plan.
  2. The engineer agent(s).
  3. `qa-engineer`.
  4. `code-reviewer`, plus `security-reviewer` if the change involves auth, uploads, secrets, the LLM provider, dependencies or user-data scoping.
  5. Corrections.
  6. `/verify-work`.

| Workflow step | Agent or skill |
|---|---|
| Design and plan | `system-architect`; `/architecture-review` to assess an existing design |
| Implement | `backend-engineer` (routers, schemas, models, config), `ml-engineer` (`app/ml/**`, `ml_training/`, LLM integration), `frontend-engineer` (`frontend/src/**`) |
| Test | `qa-engineer` or `/test-feature` |
| Independent review | `code-reviewer` or `/review-code`; `security-reviewer` or `/security-audit`; `/ui-ux-review` for UI changes |
| Diagnose a failure | `/deep-debug`; `/deep-audit` for a codebase-wide inspection |
| Performance | `performance-engineer` or `/optimize-performance`, only for a concrete, measurable concern |
| Verify | `/verify-work` |
| Document | `/documentation`; record fixes and test results in `project_status.md` §10 |

- Only the user can start `/professional-build` (this whole flow) and `/production-ready` (a deployment go/no-go check), because both set `disable-model-invocation: true`. For complex tasks, follow the `professional-build` procedure yourself; its report format meets the global reporting rule.
- The audit and review skills and agents are read-only.
- Hooks in `.claude/settings.json` run `.claude/hooks/quality_gate.py`. It blocks edits to `.env`, `*.db`, `*.pkl`, `*.pth`, `*.bin` and `*.safetensors`, and syntax-checks every edited `backend/**.py` file with the venv interpreter. Never disable or work around it.

### Verification in this project
- **Backend:** with the venv active, run `python -c "import app.main"`, then the relevant tests from `.claude/rules/testing.md`. `python test_system_accuracy.py` is the main end-to-end check.
- **Lint:** `python -m ruff check .` from `backend/` and `npm run lint` from `frontend/`; both must be clean.
- **Frontend:** `npm run build`.
- **API and integration:** exercise changed endpoints with `TestClient` tests, or with a running server (`--env-file .env`) and `/docs`. Check the cross-layer contracts in `architecture.md`.
- **Database:**
  - Tests use a throwaway DB and upload folder (`testing_env.py`); `backend/agrimind.db` is untouched.
  - There are no migrations, so a schema change needs a plan for the existing DB and the user's approval.
- **Paid calls:** real Gemini or OpenAI requests are billed to the user's keys.
  - Tests must mock `httpx`, as `test_llm_orchestrator.py` does.
  - Run tests with `GEMINI_API_KEY` and `OPENAI_API_KEY` blanked.
  - Ask before making any live LLM call.

## Files that need care
- `backend/agrimind.db`: the local SQLite file with real user data, **gitignored** (untracked in Phase 2). The dev server writes to it; tests do not. There are no migrations; `create_all` never alters existing tables.
- `backend/app/ml/disease_detection/weights/plantvillage_vit/`: a 343 MB ViT checkpoint, currently untracked. Don't move or rename it; if it is missing, the code downloads the model from the Hugging Face Hub.
- `backend/trained_models/**`: binary model files. Regenerate them with the `ml_training/` scripts; never hand-edit them.
- `backend/.env`: real secrets, gitignored. Never read it into output or commit it. `.env.example` is the template.
- Contract files: `thinking_engine.py` ↔ `chat.py` ↔ `ChatPage.jsx`, and `disease_detection/model.py` ↔ `disease.py` ↔ `DiseaseDetection.jsx`. Change each group together (see `architecture.md`).

## Project documents
- `project_status.md`: the handover spec. Its §10 change log is the progress record.
- `AgriMind_AI_Complete_Technical_Audit.md`: a weaknesses audit prepared for a viva.

Both are **partly out of date**. Examples:
- They name files that don't exist: `crops.py`, `soil_fertility/`, `AuthContext.jsx`.
- They cite `passlib` and `python-jose`, but the code uses bcrypt and PyJWT.
- The audit's `time.sleep` delays and missing torch requirement have since been fixed.

Trust the code over these documents.
