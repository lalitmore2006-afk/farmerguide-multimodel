---
name: optimize-performance
description: Evidence-based performance improvement — measure a baseline, find the real bottleneck, apply a targeted optimization, and re-measure without changing behavior. Use when something is slow or the user asks to improve speed, memory or bundle size.
argument-hint: "<what is slow, e.g. 'chat response latency' or 'backend startup'>"
---

# Optimize Performance

**Concern:** $ARGUMENTS

## Purpose
Make a measurable improvement to a specific performance problem without changing results or weakening guardrails.

## Procedure
1. **Define the metric** and the target: request latency, startup time, inference time, memory, or bundle size.
2. **Measure the baseline**, using at least 3 runs and reporting the median:
   - Backend: a scratch script in the session scratchpad (not the repo) using `time.perf_counter`, `TestClient` or direct calls, run with the venv Python (3.11). The orchestrator's own `latency_ms` and per-stage `duration_ms` fields help here.
   - Startup: time `import app.main`. The ViT and crop models load at import.
   - Frontend: the size output from `npm run build`.
3. **Locate the bottleneck** by timing each stage separately. Don't optimize by guesswork. Candidates to verify include N+1 count queries in `chat.py` `list_sessions`, repeated per-request work that could run once, image preprocessing, and LLM retries or timeouts.
4. **Propose** the smallest change that targets it. State the expected gain and the risk. Get user approval for new dependencies, caching layers or changes to the architecture.
5. **Implement**, or delegate to the matching engineer agent for larger changes.
6. **Re-measure** the same way as the baseline. Confirm that outputs are unchanged by running the relevant tests.

## Verification criteria
- Before and after numbers measured with the same method, with the improvement as a percentage.
- Functional output unchanged, with the relevant tests passing and results quoted.

## Safety constraints
- Never trade away correctness or guardrails (OOD thresholds, banned-chemical checks, LLM grounding), and never shorten timeouts in a way that causes failures.
- Leave no measurement scripts or instrumentation in the repo.

## Final report
```
## Metric & target
## Baseline vs after — metric | before | after | change | method/runs
## Bottleneck (file:line) and fix applied
## Behavioral verification — tests run → result
## Trade-offs / further opportunities (not applied)
```
