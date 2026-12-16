# Bug log

Small fixes made without a plan. One entry per bug, newest first.
For anything that needs several tasks or touches shared files across features, write a plan in `docs/plans/` instead.

## How to log a fix
1. Copy the template below to the top of "Entries" and give it the next number (B001, B002, …).
2. Write a failing test that reproduces the bug before you fix it.
3. Fix it, run the checks (Test, Lint/format and Build in `AGENTS.md`), and commit the fix, its test and its entry together: `Fix B00N: <title>`.

A bug found while building a plan task gets its own bug commit and entry, not a place in the task's commit.
A bug found in review gets an entry too; say which review found it under **Symptom**.

## Template

### B000: <short title>
- **Date:** YYYY-MM-DD
- **Status:** fixed | open | won't fix
- **Commit:** <hash, filled in after commit or left as the commit message>
- **Area:** <the part of the project, e.g. backend / frontend / scripts>

**Symptom:** What went wrong, as the user saw it. Include the error or the steps to reproduce.

**Cause:** The root cause, with `file:line` references.

**Fix:** What changed, and why this fix rather than another.

**Test:** The regression test that failed before and passes now (`path::test_name`).

**Follow-ups:** Related bugs, decisions to record in `docs/decisions/`, or none.

## Entries

_None yet._
