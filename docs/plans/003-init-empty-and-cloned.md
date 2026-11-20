# Feature: /init-project handles cloned templates and empty repos
<!-- TEMPLATE-ONLY-FILE: /init-project deletes this file -->

## Goal
`/init-project` works when the template was `git clone`d (remote and history
still point at the template) and when the repo has no stack files yet.

## Non-goals
- No manifests or app code created for the user's stack.

## Constraints
- Every git or file change is shown and confirmed first.

## Tasks
- [x] 1. Cloned-template fix-up, empty-repo path, re-run support | files: .claude/commands/init-project.md | depends on: none | done when: `grep -q "set-url" .claude/commands/init-project.md && grep -qi "re-run" .claude/commands/init-project.md`
- [x] 2. Integration: record review | files: docs/plans/003-init-empty-and-cloned.md | depends on: 1 | done when: `grep -q "\[x\] 1\." docs/plans/003-init-empty-and-cloned.md`

## Review
2026-11-20. Scratch walkthrough: cloned template with `origin` at the template
URL was detected; remote fix and fresh-history commands worked; with no
manifests and "Python, uv, pytest, ruff", all placeholders filled and the
verify greps were clean.
- Unplanned (same file): the command's `description` now says it works for
  cloned repos and is safe to re-run.
