---
description: Review a finished build against its plan. Flags misses and unplanned changes, records deviations.
argument-hint: "<docs/plans/NNN-name.md> [base ref, default main]"
---

Review the build against the plan. Arguments: $ARGUMENTS
The first argument is the plan file. The second, if given, is the base git ref;
otherwise use `main`. Do this in a fresh session so you judge the code, not
your memory of writing it.

1. Read the plan. Run `git log --oneline <base>..HEAD` and
   `git diff --stat <base>`, plus `git status --short` for uncommitted work.
2. For each task:
   - Run its "done when" command. Record pass/fail.
   - If the branch holds only this task, run
     `uv run scripts/check_plan_files.py <plan> <N> --base <base>`. With
     several tasks on one branch, compare that task's commit instead
     (`git show --stat <commit>`) against its `files:`.
   - Read the diff for the task's files. Does it do what the task says?
3. Report in chat, briefly:
   - **Missed:** tasks or parts of tasks not done, and failing checks.
   - **Unplanned:** changed files no task lists, and behavior no task asked for.
   - **Concerns:** bugs or risky code you noticed.
4. Ask before editing anything. Then, with approval:
   - Write the findings under the plan's `## Review` section (date, base ref,
     deviations and why), and tick the checkboxes of tasks that passed.
   - If the plan was wrong rather than the code, say so in the Review section
     instead of rewriting history.
5. Improve the process: if an agent mistake looks repeatable, propose **one
   line** for `AGENTS.md`. If a design choice will matter later, propose a note
   in `docs/decisions/` from `docs/decisions/_template.md`.
