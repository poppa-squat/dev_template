# Feature: <name>

Kind: build

## Goal
<One or two sentences: what will be true when this is done.>

## Context
- <What exists today and why it needs to change: files, numbers, earlier plans.>
- <Decisions already taken with the user, with the date and where they were taken.>

## Non-goals
- <What this plan deliberately does not do.>

## Constraints
- <Libraries, APIs, performance, compatibility, deadlines.>
- <Any exception to the shared-files rule, and why (e.g. task 1 adds a library every later task needs to run its tests; each such task depends on 1).>

## Reuse
- <Existing helpers, modules or decisions the tasks must use instead of writing new ones. When a helper moves into a shared module, every module holding a copy goes in that task's `files:`.>

## Tasks
<!--
Rules (see docs/WORKFLOW.md):
- One task = about one commit = one agent.
- `files:` lists EVERY file the task may create, edit, or delete (globs like `src/auth/*` are OK).
- `depends on:` uses task numbers or `none`. Never rely on wording like "first" or "then".
- `done when:` is one command that exits 0 on success.
- Shared files (index/registry files, package manifests, lockfiles, config, folder README.md files) belong only to the final Integration task, unless Constraints names an exception.
- A check that tests can't make (how something looks or feels on a real device) goes in the Integration task and is recorded in Review before that task is ticked.
-->
- [ ] 1. <what> | files: <a>, <b> | depends on: none | done when: `<command>`
- [ ] 2. <what> | files: <c> | depends on: none | done when: `<command>`
- [ ] 3. Integration | files: <shared files> | depends on: 1, 2 | done when: `<command>`

## Verification
- <How to check the whole plan works end to end, beyond each task's done-when: commands to run, screens to look at, checks by hand.>

## Future directions
- <Follow-ups this plan leaves for later.>

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->
