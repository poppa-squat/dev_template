---
description: Review a finished build against its plan. Flags misses and unplanned changes, records deviations.
argument-hint: "<plan path or NNN> [task number] [base ref, default main]"
---

Review the build against the plan. Arguments: $ARGUMENTS

- The first argument is the plan: a path, or its number such as `003`
  (meaning `docs/plans/003-*.md`).
- If the second argument is a whole number, it is the one task to review
  (`/review-plan 003 1` reviews task 1 of plan 003). Any argument after it is
  the base git ref.
- Otherwise the second argument, if given, is the base git ref, and every task
  is reviewed.
- The base ref defaults to `main`.

Do this in a fresh session so you judge the code, not your memory of writing it.

1. Read the whole plan (Goal, Non-goals, Constraints and any format sections
   bind every task). Run `git status --short` for uncommitted work.
   - Whole plan: run `git log --oneline <base>..HEAD` and `git diff --stat <base>`.
   - One task: find its commit with
     `git log --oneline --grep "plan NNN task N"` (match the exact task number,
     not e.g. task 12 for task 1). If none is found, say so and review the
     uncommitted changes against `<base>` instead.
2. For each task in scope (only the named task, if one was given):
   - Run its "done when" command. Record pass/fail.
   - Check scope. If the branch holds only this task, run
     `uv run scripts/check_plan_files.py <plan> <N> --base <base>`. Otherwise
     (several tasks on one branch, or commits made directly on `main`), compare
     that task's commit (`git show --stat <commit>`) against its `files:`.
   - Read the diff for the task's files. Does it do what the task says?
3. Report in chat, briefly:
   - **Missed:** tasks or parts of tasks not done, and failing checks.
   - **Unplanned:** changed files no task lists, and behavior no task asked for.
   - **Concerns:** bugs or risky code you noticed.
4. Ask before editing anything. Then, with approval:
   - Write the findings under the plan's `## Review` section (date, base ref,
     the task reviewed if only one, deviations and why), and tick the
     checkboxes of tasks that passed.
   - If the plan was wrong rather than the code, say so in the Review section
     instead of rewriting history.
5. Improve the process: if an agent mistake looks repeatable, propose **one
   line** for `AGENTS.md`. If a design choice will matter later, propose a note
   in `docs/decisions/` from `docs/decisions/_template.md`.
