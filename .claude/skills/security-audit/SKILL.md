---
name: security-audit
description: Read-only security review of authentication, authorization, input validation, file uploads, secrets handling, data exposure and dependency risk. Use when asked for a security audit/review or before deploying.
argument-hint: "[optional scope, e.g. 'auth' or 'disease upload']"
context: fork
agent: security-reviewer
---

# Security Audit (read-only)

**Scope:** $ARGUMENTS. If no scope is given, audit the full application.

## Purpose
Identify exploitable weaknesses and unsafe practices, each with evidence and a minimal fix.

## Procedure
1. Read `CLAUDE.md` and `.claude/rules/security.md`. Its "Known gaps" list is the baseline: confirm each one, and mark any that have been fixed.
2. **Authentication:** `app/utils/auth.py` (bcrypt, the JWT algorithm, expiry, the `sub` claim, the source of `SECRET_KEY` in `config.py`) and the frontend token handling (`services/api.js`, `store/useAuthStore.js`).
3. **Authorization:** for every route in `app/routers/*.py`, check for the `get_current_user` dependency and confirm every query on user-owned data filters by `current_user.id`. Check role assignment at registration and `require_role` usage.
4. **Input validation:** the Pydantic constraints in `app/schemas/__init__.py`, upload handling in `disease.py` (extension, size, content, storage path, public `/uploads`), path and query parameters, and how intent-analyzer and LLM inputs are built.
5. **Data exposure:** exception text returned in `detail`, logs (LLM key redaction), CORS settings.
6. **Secrets:** search tracked files with Grep for key-like strings. Confirm `.gitignore` covers `.env`. Do **not** open `backend/.env`.
7. **Dependencies:** the version constraints in `backend/requirements.txt` and `frontend/package.json`. Report unpinned ranges as a supply-chain or reproducibility risk. Cite a CVE only if you can confirm it.

## Verification criteria
- Every finding has a severity, a `file:line`, a concrete attack scenario and a fix.
- No speculative findings. Every finding traces back to code you read.

## Safety constraints
- Read-only. No edits, no exploit execution, no network calls, no reading of secret files.

## Final report
```
## Verdict (overall risk: Critical/High/Medium/Low)
## Findings — severity | location | issue | attack scenario | fix
## Known gaps — confirmed / fixed
## Positive controls observed
## Not reviewed / limitations
```
