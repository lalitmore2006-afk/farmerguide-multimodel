---
name: test-feature
description: Design and run unit, integration and functional tests for a feature or change — run existing suites, add missing pytest coverage, and report exact results. Use when asked to test a feature, add tests, or check coverage.
argument-hint: "<feature, endpoint, or module to test>"
---

# Test Feature

**Target:** $ARGUMENTS

## Purpose
Show, with real executed tests, whether the target behaves correctly, and close important coverage gaps.

## Procedure
1. Read `.claude/rules/testing.md`. Work from `backend/` with the venv activated (Python 3.11).
2. **Design** the test cases from the target's behavior:
   - **Unit:** pure functions such as `analyze_user_query`, `evaluate_soil_health`, `calculate_fertilizer_advisory`, `TreatmentAdvisor.check_chemical_safety` and the LLM provider with mocked HTTP.
   - **Integration:** API endpoints through `TestClient(app)`, covering auth (missing token, another user's resource), validation errors (422), the happy path and DB effects.
   - **Functional:** end-to-end flows such as register → farm → chat message → response contract, or disease detect → scan in history → linked in chat.
   - **Edge cases:** empty or boundary input, unknown crops, non-leaf images, LLM unconfigured or failing.
3. **Run the existing relevant tests first**, for example `python -m pytest test_llm_orchestrator.py -v`, `python -m pytest test_system_accuracy.py -v`, `python -m pytest test_step5.py`, or `python test_stepN.py`.
4. **Add missing tests** as a new file, `backend/test_<feature>.py`, written in pytest style. Mock all LLM and network calls with `unittest.mock.patch`. Use unique test data (for example, a uuid in emails) so reruns don't collide.
5. Run the new tests and quote the results. For frontend changes, run `cd frontend && npm run build`, and list the manual UI checks the user should do, since there is no frontend test runner.

## Verification criteria
- Every case has a result from an actual run. Report the exact command and the pass/fail summary line.
- Separate failures caused by the target from failures that were already there or come from the environment (for example, missing fixture images in `backend/uploads/`).

## Safety constraints
- Tests write to the tracked `backend/agrimind.db` and to `backend/uploads/`. Mention this in your report, and never delete those files or the fixture images.
- Never change application code to make a test pass. Report the defect instead, or switch to `/deep-debug` if the user agrees.
- Never weaken existing assertions.

## Final report
```
## Test plan — case | type | expected
## Results — command → passed/failed counts
## Failures — test | error excerpt | likely cause (file:line)
## New tests added
## Coverage gaps remaining / manual checks needed
```
