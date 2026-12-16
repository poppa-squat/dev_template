---
description: Write the next docs/plans/NNN-short-name.md for a feature. Planning only, no source edits.
argument-hint: "<feature description>"
---

Plan this feature: $ARGUMENTS

Rules (from `AGENTS.md` and `docs/WORKFLOW.md`):
1. Read the relevant code first. **Don't edit any file except the new plan.**
2. Pick the next unused number: look at `docs/plans/[0-9][0-9][0-9]-*.md` and
   add 1 to the highest, zero-padded to 3 digits. Name it
   `NNN-short-kebab-name.md`.
3. Copy the structure of `docs/plans/_template.md`: Goal, Non-goals,
   Constraints, Tasks, Review. Add the optional sections when they help:
   Context (why, and what the code or data looks like today), Reuse (existing
   code each task must reuse or move; a task that moves a helper into a
   shared module lists every file holding a copy in its `files:`),
   Verification (how the whole plan is checked, including by hand), Future
   directions. Delete optional sections you don't use.
4. Each task is about one commit, on **one line**:
   `- [ ] N. <what> | files: <every file it may touch> | depends on: <numbers or none> | done when: \`<command>\``
   - List every file the task may create, edit, or delete. Globs are OK.
   - Write dependencies as task numbers, never as "first"/"then".
   - "done when" is one command that exits 0 only if the task works (use the
     Test/Build commands in `AGENTS.md`).
   - No two tasks that can run in parallel may share a file.
5. Shared files (index/registry files, package manifests, lockfiles, config)
   go only in the last task, `Integration`, which depends on all. If a task
   must break this rule (e.g. it adds a library every later task needs to run
   its tests), say so and why in Constraints, and make those tasks depend on it.
   A check that tests can't make (how something looks or feels on a device)
   goes in the Integration task, to be recorded in Review.
   A task that widens test discovery runs the newly included tests now and
   lists any failing test files in its `files:`.
6. Before finishing, check: every task has all four fields; the Integration
   task exists; task numbers are sequential.
7. Reply in chat with **3 lines only**: the plan path, the task count and how
   many can run in parallel, and the biggest open question or risk. Don't paste
   the plan.
