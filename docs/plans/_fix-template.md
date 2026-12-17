# Fixes: <name>

Kind: fix

## Goal
<One or two sentences: what will be true when these fixes are in.>

## Source of the fixes
- <Where each fix comes from: a report and its proposals (`docs/reports/NNN-*.md`: P1, P3), a bug in `docs/bugs.md`, or the user's request with its date.>

## Fixes
<!--
Rules (see docs/WORKFLOW.md):
- A fix plan changes existing code. One builder does the fixes in order, one commit each, and one review checks them all at the end.
- Fixes run in order, so there is no `depends on:` field.
- `files:` lists EVERY file the fix may create, edit, or delete (globs like `src/auth/*` are OK).
- A fix that adds, moves or deletes files in a folder with a `README.md` lists that `README.md` in its own `files:` (there is no Integration task).
- `done when:` is one command that exits 0 on success.
- Write each fix on one line.
-->
- [ ] 1. <what> | files: <a>, <b> | done when: `<command>`
- [ ] 2. <what> | files: <c> | done when: `<command>`

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->
