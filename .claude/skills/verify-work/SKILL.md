---
name: verify-work
description: Independently verify that completed work actually meets its requirements — re-derive acceptance criteria, inspect the diff, and run the relevant checks before anything is declared done. Use at the end of any implementation task or when asked to verify/confirm work.
argument-hint: "[requirements or task to verify against; blank = the task just completed in this conversation]"
---

# Verify Work (read-only by default)

**Verify against:** $ARGUMENTS. If nothing is given, verify the task just completed in this conversation.

This skill runs in the main conversation, not in a fork, so that it can see the original requirements.

## Purpose
Confirm with evidence, not assertion, that the implementation does what was asked and breaks nothing else.

## Procedure
1. **Re-derive the acceptance criteria** from the original request, not from the implementer's summary. List them.
2. **Inspect the change set:** run `git status` and `git diff`, and read new files in full. Check that every changed file was necessary and that nothing unrelated changed.
3. **Trace each criterion to code:** find the `file:line` that implements it. Check the edge cases and failure paths.
4. **Run the relevant checks,** using the venv for the backend:
   - Backend: `py_compile` the changed files; `cd backend && .venv\Scripts\python.exe -c "import app.main"`; the relevant tests from `.claude/rules/testing.md`.
   - Frontend: `cd frontend && npm run build`.
5. **Check the contracts:** chat response fields, disease `is_valid_leaf`, orchestrator handler shape, auth scoping.
6. **Compare claims with evidence:** each claim made earlier ("tests pass", "fixed") must match what you observe now.

## Verification criteria
- Each criterion is marked Met, Not met or Unverifiable, with evidence.
- Every check reports its exact command and result.
- Anything that could not be verified is listed, with the reason.

## Safety constraints
- Do not edit application code. If you find a problem, report it and recommend `/deep-debug` or a fix; never silently fix it.
- Running tests writes to `agrimind.db` and `uploads/`. Mention it in the report.

## Final report
```
## Verdict — Verified | Partially verified | Not verified
## Acceptance criteria — criterion | status | evidence (file:line / output)
## Checks run — command → result
## Discrepancies between claims and evidence
## Unverified items & why
```
