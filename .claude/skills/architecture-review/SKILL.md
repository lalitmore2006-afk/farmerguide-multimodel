---
name: architecture-review
description: Read-only assessment of architecture, modularity, scalability and maintainability — layering, coupling, contracts, data model, extensibility and operational limits. Use when asked to review the architecture or before a major structural change.
argument-hint: "[optional focus, e.g. 'orchestrator' or 'data model']"
context: fork
agent: system-architect
---

# Architecture Review (read-only)

**Focus:** $ARGUMENTS. If no focus is given, review the whole system.

## Purpose
Assess how well the current architecture supports correctness, change and growth, and recommend proportionate improvements.

## Procedure
1. Read `CLAUDE.md` and all `.claude/rules/*.md`.
2. Build the actual component and dependency map from the code: `main.py` router registration, ML singletons created at import, the orchestrator's dispatch, the frontend routes and stores.
3. Assess each of these dimensions:
   - **Layering and coupling:** routers calling ML modules directly, side effects at import time, shared contracts between backend and frontend.
   - **Data model:** the SQLite tables, no migrations, unused tables, knowledge held in Python dicts versus the DB.
   - **Scalability:** a single process holding the models in memory, synchronous inference, LLM latency, SQLite's limits on concurrent writes.
   - **Extensibility:** the cost of adding an intent, a crop or an endpoint (number of files touched).
   - **Maintainability:** file sizes (for example, `ChatPage.jsx` at about 690 lines), duplication, and how testable the code is.
   - **Configuration and deployment assumptions:** env loading, dev-only CORS, no production API URL.
4. Rate each dimension, citing evidence.
5. Recommend improvements, ranked by value against effort. Mark anything that needs user approval (schema changes, new infrastructure or dependencies). Respect the "no new features" directive.

## Verification criteria
- Every observation cites `file:line` or a concrete structural fact.
- Recommendations are proportionate to an academic or major-project codebase, with no gratuitous enterprise patterns.

## Safety constraints
Read-only: no edits, and no commands that change any state.

## Final report
```
## Architecture overview (as-built, with a small diagram)
## Assessment — dimension | rating (Good/Adequate/Weak) | evidence
## Key risks
## Recommendations — priority | change | benefit | effort | needs approval?
## Out of scope / not assessed
```
