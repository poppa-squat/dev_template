# Build one plan task

The procedure any agent (Claude Code, Cursor, subagents) follows to build one
task of a plan in `docs/plans/`. Shortcut in Claude Code and Cursor:
`/build-task <plan> <task number>`. The plan can be a path or its number
(`003` means `docs/plans/003-*.md`).

One task = one agent = one commit. Rules come from `AGENTS.md`; the workflow
around this step is in `docs/WORKFLOW.md`.

## 1. Read
- Read `AGENTS.md`.
- Read the **whole** plan, not only the task line. The Goal, Non-goals,
  Constraints and any contract or format sections bind every task.
- Find the task line and note its four fields: what to do, `files:`,
  `depends on:`, `done when:`.

## 2. Preflight
Stop and report if any check fails. Don't start coding.
- The task exists and its checkbox is not ticked.
- Each dependency is done: its checkbox is ticked, or a commit mentions it
  (`git log --oneline --grep "plan NNN task D"`). Name any that are missing.
- Uncommitted changes in the main checkout are someone else's: leave them
  alone. You work in your own worktree (step 3).
- Shared files (the list under "Parallel work" in `AGENTS.md`) are touched
  only by the Integration task, even when listed elsewhere.

## 3. Get a worktree
Every task is built in its own git worktree, so agents running at the same
time can't overwrite each other.

```sh
uv run scripts/task_worktree.py start <plan> <N>
```

This makes `.worktrees/NNN-N` on branch `task/NNN-N` from `main` and installs
dependencies there (the setup commands in `.cursor/worktrees.json`). `cd` into
the path it prints and do every later step there. If your tool already put you
in a worktree (e.g. Cursor's worktree mode), the script says so: stay where
you are.

## 4. Understand
- Read every existing file in `files:` and the code it calls or is called by.
- Before writing a helper, check `docs/decisions/` and the core modules for one
  that already exists.

## 5. Implement
- Edit only files listed in `files:`. Globs count, and an entry ending in `/`
  covers that directory.
- If you need another file, stop. Don't edit it. Report the file and why it's
  needed.
- If your code depends on a data format that a later task produces, report it
  so it gets recorded in that task's plan line.
- Follow the code style rules in `AGENTS.md`. In particular, when you replace a
  code path, add a test for each case it handled. If the task says "plus
  decisions N–M", say in the test file where each decision is tested.

## 6. Verify
All of these must pass before you commit:
1. The task's `done when` command.
2. The scope check: `uv run scripts/check_plan_files.py <plan> <N>` (the
   worktree's branch holds only this task, so the default base `main` fits).
3. The Lint/format command in `AGENTS.md`.
4. The Build command in `AGENTS.md`, if the project has one and the task
   changed code it builds.

If a check still fails after a real attempt to fix the code, stop and report
the output. Don't weaken a test, the `done when` command, or the plan to make
it pass.

## 7. Commit
- One commit, on the worktree's branch. Stage only this task's files.
- Message: what the change does, in user terms, ending with
  `(plan NNN task N).` For example:
  `Let users reset their password from the login page (plan 003 task 7).`
- Add your tool's attribution line if it has one.
- Don't tick the checkbox or edit the plan; review does that. Don't push.

## 8. Merge back
From the main checkout (`cd` back to it first, since your worktree gets
removed):

```sh
uv run scripts/task_worktree.py finish <plan> <N>
```

- Exit 0: `main` was fast-forwarded to your commit, and the worktree and
  branch are gone.
- Exit 3: other tasks merged first, so your commit was rebased onto the new
  `main`. `cd` into the worktree, run step 6 again, then run `finish` again.
- Exit 1: stop and report the message. A rebase conflict means another task
  touched the same lines; uncommitted changes in the main checkout that block
  the merge are someone else's work. Never discard or overwrite either.

## 9. Report
A few lines:
- the commit hash and message on `main` (or why it isn't merged);
- the checks you ran and their results;
- anything for review or the Integration task: files you needed but didn't
  edit, dependency lines to add, formats a later task must produce, and any
  deviation from the task line.

The next step is a build review: `/review-plan <plan> <task>` (e.g. `/review-plan 003 1`) in a fresh session.
