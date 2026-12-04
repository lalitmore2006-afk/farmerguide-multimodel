---
name: ui-ux-review
description: Read-only review of the React frontend for usability, accessibility (WCAG basics), responsiveness, visual consistency, loading/error/empty states and user-facing error messages. Use when asked to review the UI or UX of a page or the whole app.
argument-hint: "[page or component, e.g. DiseaseDetection.jsx; blank for all pages]"
context: fork
agent: code-reviewer
---

# UI/UX Review (read-only)

**Scope:** $ARGUMENTS. If none is given, review all pages in `frontend/src/pages/`.

## Purpose
Find usability, accessibility and consistency problems in the frontend from its source code, and recommend specific fixes.

## Procedure
1. Read `.claude/rules/frontend.md`, then `src/index.css` (the design tokens and classes), `App.jsx`, `Layout.jsx`, `Sidebar.jsx` and `Navbar.jsx`, and finally the pages in scope.
2. Assess each page for:
   - **Usability:** clear primary action, form labels and hints, sensible defaults, feedback after each action (toasts), and that destructive actions ask for confirmation.
   - **States:** loading indicators, disabled buttons while a request is in flight, empty states, and readable error messages taken from `err.response?.data?.detail`.
   - **Accessibility:** semantic elements (`button` rather than a clickable `div`), `alt` on images, labels tied to inputs, keyboard reachability and focus visibility, information not conveyed by colour alone (for example, badges for soil status), contrast concerns from the CSS variables.
   - **Responsiveness:** fixed widths, media queries in `index.css`, how the sidebar behaves on narrow screens.
   - **Consistency:** use of the shared CSS variables versus ad-hoc inline colours, icon and button styles, terminology.
   - **Domain safety in the UI:** rejected (non-leaf) disease images must never show a treatment, and banned chemicals must be visibly flagged.
3. Optionally run `cd frontend && npm run build` to confirm the code compiles. Do not start servers.

## Verification criteria
- Every finding cites `file:line` and the affected user, and gives a concrete fix.
- Findings that need visual confirmation in a browser are marked as such. A static review can't measure rendered contrast or layout exactly.

## Safety constraints
Read-only: no edits, and no new dependencies suggested without flagging that they need approval.

## Final report
```
## Summary
## Findings — severity | page/component (file:line) | issue | user impact | fix
## Accessibility checklist — pass/fail/needs browser check
## Consistency notes
## Needs manual/browser verification
```
