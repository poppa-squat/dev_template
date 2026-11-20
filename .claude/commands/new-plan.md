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
   Constraints, Tasks, Review.
4. Each task is about one commit, on **one line**:
   `- [ ] N. <what> | files: <every file it may touch> | depends on: <numbers or none> | done when: \`<command>\``
   - List every file the task may create, edit, or delete. Globs are OK.
   - Write dependencies as task numbers, never as "first"/"then".
   - "done when" is one command that exits 0 only if the task works (use the
     Test/Build commands in `AGENTS.md`).
   - No two tasks that can run in parallel may share a file.
5. Shared files (index/registry files, package manifests, lockfiles, config)
   go only in the last task, `Integration`, which depends on all.
6. Before finishing, check: every task has all four fields; the Integration
   task exists; task numbers are sequential.
7. Reply in chat with **3 lines only**: the plan path, the task count and how
   many can run in parallel, and the biggest open question or risk. Don't paste
   the plan.
