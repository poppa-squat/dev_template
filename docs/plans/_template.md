# Feature: <name>

## Goal
<One or two sentences: what will be true when this is done.>

## Non-goals
- <What this plan deliberately does not do.>

## Constraints
- <Libraries, APIs, performance, compatibility, deadlines.>

## Tasks
<!--
Rules (see docs/WORKFLOW.md):
- One task = about one commit = one agent.
- `files:` lists EVERY file the task may create, edit, or delete (globs like `src/auth/*` are OK).
- `depends on:` uses task numbers or `none`. Never rely on wording like "first" or "then".
- `done when:` is one command that exits 0 on success.
- Shared files (index/registry files, package manifests, lockfiles, config) belong only to the final Integration task.
-->
- [ ] 1. <what> | files: <a>, <b> | depends on: none | done when: `<command>`
- [ ] 2. <what> | files: <c> | depends on: none | done when: `<command>`
- [ ] 3. Integration | files: <shared files> | depends on: all | done when: `<command>`

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->
