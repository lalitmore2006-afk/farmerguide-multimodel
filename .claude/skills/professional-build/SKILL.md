---
name: professional-build
description: Structured, verified feature implementation following Requirements → Architecture → Plan → Implement → Test → Review → Correct → Verify, with subagents chosen by task complexity. Invoke manually for non-trivial features or changes.
argument-hint: "<feature or change request>"
disable-model-invocation: true
---

# Professional Build

**Request:** $ARGUMENTS

## Purpose
Deliver the requested change correctly, safely and verifiably, while using no more subagents than the task's complexity needs.

## Procedure
1. **Requirements.** Restate the request as acceptance criteria. If an ambiguity would change the outcome, ask the user before going further. Check the request against the "no new features unless directed" directive in `CLAUDE.md`, and confirm with the user if it conflicts.
2. **Classify complexity** and choose a tier:
   - **Small:** one file or layer, clear fix. Do every step yourself with no subagents.
   - **Medium:** one layer, several files. Plan it yourself, delegate implementation to one engineer agent (`backend-engineer`, `frontend-engineer` or `ml-engineer`), then run `verify-work`.
   - **Complex:** crosses layers, changes a contract or schema, or is security-sensitive. Use `system-architect` for the design and plan, then the engineer agent(s), then `qa-engineer`, then `code-reviewer`, adding `security-reviewer` if auth, uploads, secrets or user-data scoping are touched.
3. **Investigate.** Read the affected code, its callers and the applicable `.claude/rules/*.md`. Note the contracts involved (see "Files that need care" in `CLAUDE.md`).
4. **Plan.** List the files to change, the order, the owner for each step, and how each step will be verified. **Stop and get user approval** for any schema change, auth change, new dependency or destructive operation.
5. **Implement** the smallest correct change that follows the existing patterns.
6. **Test.** Run the relevant checks (see `CLAUDE.md` → Commands): `py_compile` and `import app.main`, the relevant pytest files or scripts, and `npm run build` for frontend changes.
7. **Review.** Read the full diff yourself. For Complex tasks, the `code-reviewer` agent does this independently.
8. **Correct.** Fix every confirmed Blocker or Major finding, then re-run the affected checks.
9. **Verify.** Check every acceptance criterion against the evidence.
10. **Document.** Update docs only where behavior or commands changed. Record fixes and test results in the progress record, `project_status.md` §10.

## Verification criteria
- Every acceptance criterion is met, with evidence (a command output or a `file:line`).
- No regressions in the chat, disease or auth contracts.
- All checks that were run are reported with their real results. Anything left unverified is listed explicitly.

## Safety constraints
- Never edit `backend/.env`, `agrimind.db`, `trained_models/**` or `weights/**`.
- No fake or placeholder model outputs.
- No commits or pushes unless the user asks.

## Final report
```
### Task                    — the objective (1–2 lines)
### Implementation          — what changed and why, with key decisions and trade-offs
### Modified files          — path: purpose
### Verification            — command → real result; ✅/❌ per acceptance criterion with evidence
### Issues and limitations  — errors, assumptions, risks, unverified items
### Final status            — completed / partially completed / blocked
### Next action             — next meaningful step
```
