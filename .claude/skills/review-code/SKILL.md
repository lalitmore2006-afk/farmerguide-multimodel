---
name: review-code
description: Independent read-only review of code correctness and quality for the current uncommitted changes, a commit range, or named files. Use after implementing a change and before declaring it done. (Named review-code to avoid clashing with the built-in /code-review.)
argument-hint: "[files | commit range | blank for current git diff]"
context: fork
agent: code-reviewer
---

# Code Review (read-only)

**Target:** $ARGUMENTS. If none is given, review the current uncommitted changes: `git diff` plus the untracked source files listed by `git status`.

## Purpose
Catch defects before they ship, with an independent and evidence-based review.

## Procedure
1. Identify the change set: `git status`, `git diff` (or `git diff <range>`), and full reads of any new files.
2. Read each changed file in full, along with its callers and callees. A diff alone is not enough context.
3. Load the applicable `.claude/rules/*.md` for the changed paths.
4. Review in priority order:
   1. **Correctness:** edge cases, `None` and empty values, exceptions, status codes, off-by-one errors.
   2. **Contract integrity:** chat response fields, disease `is_valid_leaf` and `top_candidates`, orchestrator handler return shape, Pydantic `response_model`.
   3. **Security:** auth dependency, `current_user` scoping, input validation, secret leakage.
   4. **Regressions** in existing behavior.
   5. **Maintainability** and consistency with the project's conventions.
5. Run cheap read-only checks: `backend\.venv\Scripts\python.exe -m py_compile <changed .py>`, plus `npm run build` if anything in `frontend/` changed.
6. Re-verify each finding before reporting it. Discard any you cannot substantiate.

## Verification criteria
- Every finding includes severity (Blocker/Major/Minor/Nit), `file:line`, a failure scenario and a fix.
- Results of the checks you ran are quoted.

## Safety constraints
- Read-only. Never edit, stage, commit or revert.
- Do not run tests that write to `agrimind.db` unless the caller asks.

## Final report
```
## Verdict — Approve | Approve with fixes | Changes required
## Findings (most severe first)
| Severity | Location | Defect | Failure scenario | Fix |
## Checks run — command → result
## Not reviewed
```
