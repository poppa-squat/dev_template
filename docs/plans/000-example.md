# Feature: example plan (template only; /init-project deletes this file)
<!-- TEMPLATE-ONLY-FILE: /init-project deletes this file -->

## Goal
Show the plan format and give `scripts/check_plan_files.py` something to run against.

## Non-goals
- Not a real feature.

## Constraints
- Stack-neutral: only touches Markdown files.

## Tasks
- [ ] 1. Add a changelog | files: CHANGELOG.md | depends on: none | done when: `test -f CHANGELOG.md`
- [ ] 2. Add contributing notes | files: docs/CONTRIBUTING.md | depends on: none | done when: `test -f docs/CONTRIBUTING.md`
- [ ] 3. Integration: link both from the README | files: README.md | depends on: 1, 2 | done when: `grep -q CHANGELOG README.md`

## Review
<!-- Filled in after the build. -->
