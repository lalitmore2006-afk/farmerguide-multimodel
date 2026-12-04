---
name: documentation
description: Write or update accurate technical documentation (READMEs, API docs, setup guides, CLAUDE.md, rule files, docstrings, project_status.md) strictly from verified repository facts. Use when asked to document code, features, APIs or setup.
argument-hint: "<what to document and for whom>"
---

# Documentation

**Task:** $ARGUMENTS

## Purpose
Produce documentation that is correct, concise and useful to its intended reader, with every fact checked against the code.

## Procedure
1. **Identify the audience** (developers, evaluators or examiners, end users, future Claude sessions) and the document type. Say who it is for.
2. **Gather facts from the source of truth:**
   - Endpoints: `app/routers/*.py` (decorators, `response_model`, auth dependencies).
   - Schemas: `app/schemas/__init__.py` and `app/models/__init__.py`.
   - Commands: `package.json` scripts, `requirements.txt`, `vite.config.js`.
   - Config: `app/config.py` and `.env.example`.
   - ML: `.claude/rules/ml-components.md`, checked against the code.
3. **Treat existing documents as claims to verify.** `project_status.md` and the audit file are partly out of date. Correct stale statements rather than copying them.
4. **Write:**
   - Lead with what the reader needs most. Prefer tables for endpoints and configuration.
   - Use runnable commands, written for Windows PowerShell and the venv.
   - Never document planned features as implemented. Weather and market are placeholders.
   - Never include real secrets. Reference `.env.example` keys instead.
5. **Verify:** re-check every command, path and endpoint you mention by globbing or grepping. Where it is cheap, run the commands.

## Verification criteria
- Every file path, command, endpoint and number in the document exists or was observed in the repository.
- Nothing invented. Information that is missing is marked "not specified in the repository".

## Safety constraints
- Edit only documentation files (`*.md` and docstrings). Do not change application behavior.
- Don't delete or overwrite existing documents without confirmation; update them in place.

## Final report
```
## Audience & documents changed
## Summary of content added/updated
## Facts verified (how)
## Corrections to previously stale documentation
## Gaps — information not available in the repository
```
