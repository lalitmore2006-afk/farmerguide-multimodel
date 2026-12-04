---
name: production-ready
description: Read-only deployment-readiness and reliability assessment — configuration, secrets, security posture, error handling, data persistence, model artifacts, dependency reproducibility, observability and build. Produces a go/no-go checklist. Invoke manually.
argument-hint: "[optional target environment, e.g. 'single VM demo']"
disable-model-invocation: true
context: fork
agent: code-reviewer
---

# Production Readiness Assessment (read-only)

**Target environment:** $ARGUMENTS. If none is given, assume a generic single-server deployment.

## Purpose
Decide whether the application can be deployed reliably and safely, and list what must change first.

## Procedure
1. Read `CLAUDE.md` and all `.claude/rules/*.md`.
2. Evaluate each area against the code:
   - **Configuration:** env loading (no `load_dotenv`), the default `SECRET_KEY`, `DATABASE_URL`, CORS limited to localhost, no production API base URL in the frontend.
   - **Security:** the known gaps in `security.md`, HTTPS, rate limiting, public `/uploads`.
   - **Data:** SQLite and its concurrency limits, the tracked `agrimind.db`, no migrations, backups, upload storage growth.
   - **ML artifacts:** the 343 MB ViT weights are untracked, there is a fallback that downloads from the Hugging Face Hub at runtime, `crop_model.pkl` must be present, plus memory and CPU/GPU needs and startup time.
   - **Dependencies:** `requirements.txt` has only minimum versions (`>=`) and no lockfile, so builds aren't reproducible. Check the Node lockfile is present.
   - **Reliability:** error handling on the ML and LLM paths, timeouts and retries, graceful degradation when the LLM is unconfigured, health endpoint coverage (`/health` doesn't check the models).
   - **Observability:** logging uses `print` versus the `logging` module, no metrics.
   - **Build:** `npm run build` succeeds, and the app imports cleanly (`python -c "import app.main"` with the venv).
   - **Tests:** which suites exist, and how they would run in CI given the side effects.
3. Run only non-mutating checks: `npm run build` and the import check. Don't start servers or run tests that write to the DB.

## Verification criteria
- Each checklist item is Pass, Fail or Unknown, with `file:line` evidence or command output.
- A "Go" verdict is impossible while any item rated Critical fails.

## Safety constraints
Read-only. No edits, no deployments, no reading of `backend/.env`.

## Final report
```
## Verdict — Go | Go with conditions | No-go
## Checklist — area | item | status | evidence | severity
## Blockers (must fix before deploy)
## Recommended (should fix)
## Unknowns requiring environment info
```
