# Feature: /init-project removes the template's own plans
<!-- TEMPLATE-ONLY-FILE: /init-project deletes this file -->

## Goal
Projects created from the template start with no plans except `_template.md`,
so their numbering starts at 001.

## Non-goals
- No change to how projects number or store their own plans.

## Constraints
- Deletion is driven by a marker in the file, not by file names, so new
  template plans are covered automatically.

## Tasks
- [x] 1. Mark template-only plan files | files: docs/plans/000-example.md, docs/plans/001-template-scaffolding.md | depends on: none | done when: `test $(grep -l "TEMPLATE-ONLY-FILE" docs/plans/*.md | wc -l) -eq 3`
- [x] 2. `/init-project` deletes marked files | files: .claude/commands/init-project.md | depends on: none | done when: `grep -q "TEMPLATE-ONLY-FILE" .claude/commands/init-project.md`
- [x] 3. Integration: document the marker | files: docs/WORKFLOW.md, docs/plans/002-init-removes-template-plans.md | depends on: 1, 2 | done when: `grep -q "TEMPLATE-ONLY-FILE" docs/WORKFLOW.md`

## Review
2026-11-20. Found by the `/init-project` walkthrough on a scratch Node repo:
plan 001 would have been copied into every new project.
- Plan 002 itself was committed under task 3's scope (it lists the plan file).
- Task 2 amended once: the verify grep was narrowed to `docs/plans/` so it
  doesn't match this marker's documentation in `docs/WORKFLOW.md`.
