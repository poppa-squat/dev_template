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
- [ ] 1. Cloned-template fix-up, empty-repo path, re-run support | files: .claude/commands/init-project.md | depends on: none | done when: `grep -q "set-url" .claude/commands/init-project.md && grep -qi "re-run" .claude/commands/init-project.md`
- [ ] 2. Integration: record review | files: docs/plans/003-init-empty-and-cloned.md | depends on: 1 | done when: `grep -q "\[x\] 1\." docs/plans/003-init-empty-and-cloned.md`

## Review
<!-- Filled in after the build. -->
