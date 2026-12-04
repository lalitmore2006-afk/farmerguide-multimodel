---
name: deep-audit
description: Read-only, comprehensive codebase inspection that identifies bugs, gaps, dead code, inconsistencies, fake/hardcoded outputs and risky areas across backend, ML and frontend. Use when asked to audit, inspect or find issues in the codebase.
argument-hint: "[optional area, e.g. backend/app/routers or 'chat flow']"
context: fork
agent: code-reviewer
---

# Deep Audit (read-only)

**Scope:** $ARGUMENTS. If no scope is given, audit the whole repository.

## Purpose
Produce an accurate, evidence-backed inventory of the defects and risks in the code. This audit does not fix anything.

## Procedure
1. Read `CLAUDE.md` and every `.claude/rules/*.md` file. Treat `project_status.md` and `AgriMind_AI_Complete_Technical_Audit.md` as claims to verify against the code, not as facts.
2. Map the scope: list the files and entry points with Glob and Grep, then follow each request path from router to ML module to DB.
3. Inspect each area for the following:
   - **Correctness:** unhandled `None` or empty values, KeyError risks in dict lookups, wrong status codes, exceptions that are swallowed.
   - **Contract drift** between backend responses and what the frontend reads (`ChatPage.jsx`, `DiseaseDetection.jsx` and the other pages).
   - **Hardcoded, fake or placeholder behavior presented as real**: static prices, silent fallbacks (for example, the growth guide falling back to tomato), heuristic confidences.
   - **Dead code**, unused tables or functions, and stale comments ("Step 8 placeholder").
   - **Security** basics: auth coverage and user scoping. Defer depth to `/security-audit`.
   - **Test gaps:** behavior with no test in `backend/test_*.py`.
4. Verify each candidate issue by re-reading the code. Drop anything you cannot substantiate.
5. Run only read-only commands, such as `git status` and `git log`.

## Verification criteria
- Every finding cites `file:line` and gives a concrete failure scenario.
- Issues already listed in the project docs are marked as known or confirmed, or as fixed or stale if the code no longer matches.

## Safety constraints
- Strictly read-only. Do not edit, create or delete files.
- Do not run tests: they write to `agrimind.db`.
- Do not read `backend/.env`.

## Final report
```
## Audit scope & method
## Findings (most severe first)
| # | Severity | Location | Issue | Failure scenario | Suggested fix |
## Documented claims checked — confirmed / stale / fixed
## Areas not covered
## Recommended next actions (prioritized, with suggested skill/agent)
```
