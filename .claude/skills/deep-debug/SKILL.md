---
name: deep-debug
description: Root-cause investigation and verified bug resolution. Use when something is broken, erroring, giving wrong results or failing tests — reproduce, isolate the root cause, apply a minimal fix, and prove it with a re-run.
argument-hint: "<symptom, error message, or failing test>"
---

# Deep Debug

**Symptom:** $ARGUMENTS

## Purpose
Find and fix the **root cause** of the defect, not the symptom, and prove the fix works.

## Procedure
1. **Capture** the exact symptom: the error text, the traceback, the inputs, the expected versus actual result, and the environment. The backend venv is Python 3.11; the system `python` (3.14) is the wrong interpreter.
2. **Reproduce** with the smallest possible case: a single pytest test (`python -m pytest <file>::<test> -v`), a short `TestClient` snippet, or a direct function call from `backend/`. If you cannot reproduce it, say so and list what you tried.
3. **Isolate.** Trace the data flow from the entry point (router, orchestrator or ML module) to the failure. Read the code; don't guess. Check `git diff` and `git log -p` for recent changes to the files involved.
4. **Form a hypothesis** and confirm it with evidence (a print or log statement, an assertion, or a narrowed input) before changing any code. Remove temporary instrumentation afterwards.
5. **Fix** with the minimal change that addresses the root cause. Check other callers of the same code for the same bug.
6. **Verify.** Re-run the reproduction (it must now pass), then run the related test file(s) to check for regressions. Use `npm run build` if the frontend changed.
7. **Prevent recurrence.** If no test covers the case, propose one, or add it if the user agrees.

## Verification criteria
- The reproduction failed before the fix and passes after it, with both outputs quoted.
- The related tests show no new failures. Report tests that were already failing separately.

## Safety constraints
- Ask before any destructive step: resetting or deleting `agrimind.db`, deleting uploads, retraining models or `git reset`.
- Never "fix" a test by weakening its assertion, and never fix a guardrail by loosening its thresholds without evidence and user approval.

## Final report
```
## Symptom
## Root cause      — what, where (file:line), why it happened
## Fix             — change made and why it addresses the cause
## Evidence        — repro before/after, test results (exact commands)
## Related risks / other affected call sites
## Unverified items
```
