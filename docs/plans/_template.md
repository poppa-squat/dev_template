# Feature: <name>

## Context
<Optional. Why this change is needed, and what the code or data looks like today.>

## Goal
<One or two sentences: what will be true when this is done.>

## Non-goals
- <What this plan deliberately does not do.>

## Constraints
- <Libraries, APIs, performance, compatibility, deadlines.>
- <Any exception to the shared-files rule, and why (e.g. task 1 adds a library every later task needs to run its tests; each such task depends on 1).>

## Reuse
<Optional. Existing code each task must reuse or move instead of rewriting. When a helper moves into a shared module, the task's `files:` lists every file that holds a copy.>

## Tasks
<!--
Rules (see docs/WORKFLOW.md):
- One task = about one commit = one agent.
- `files:` lists EVERY file the task may create, edit, or delete (globs like `src/auth/*` are OK).
- `depends on:` uses task numbers or `none`. Never rely on wording like "first" or "then".
- `done when:` is one command that exits 0 on success.
- Shared files (index/registry files, package manifests, lockfiles, config) belong only to the final Integration task, unless Constraints names an exception.
- A check that tests can't make (how something looks or feels on a real device) goes in the Integration task and is recorded in Review before that task is ticked.
-->
- [ ] 1. <what> | files: <a>, <b> | depends on: none | done when: `<command>`
- [ ] 2. <what> | files: <c> | depends on: none | done when: `<command>`
- [ ] 3. Integration | files: <shared files> | depends on: 1, 2 | done when: `<command>`

## Verification
<Optional. How the whole plan is checked once built, including checks by hand.>

## Future directions
<Optional. What later plans will build on this one.>

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->
