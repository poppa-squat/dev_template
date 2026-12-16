# Feature: Bring the template up to the process used in `notes`
<!-- TEMPLATE-ONLY-FILE: /init-project deletes this file -->

## Context
`notes` was made from this template and has moved the process on: a written
build recipe (`docs/build-task.md`) and `/build-task` command for both Claude
Code and Cursor, one worktree per task made and merged back by
`scripts/task_worktree.py`, per-task review, a bug log for fixes without a
plan, extra plan sections, and lessons-learned lines in `AGENTS.md`. Projects
made from the template today get none of it. Source: the 2026-12-16 process
summary, drawn from `notes` up to commit `a2b8fab`.

## Goal
A project made from the template starts with the `notes` process, with every
stack-specific part (Python/uv/ruff/npm commands, the notes app's shared files)
replaced by a pointer to the commands that `/init-project` fills in `AGENTS.md`.

## Non-goals
- No rules that only fit the notes app: data types, the frontend theme and
  registry rules, phone gestures, Tailwind, text-view punctuation.
- No decision on whether a task may be committed straight on `main` without a
  worktree (`notes` plan 005 did; its docs still say every task gets a
  worktree). The template keeps the documented rule.
- No reformatting of `scripts/check_plan_files.py` (the `notes` changes to it
  are only ruff formatting).

## Constraints
- Stack-neutral: `docs/build-task.md` names the Build, Test and Lint/format
  commands of `AGENTS.md` instead of `uv`/`ruff`/`npm` commands, so
  `/init-project` needs no new placeholders.
- `scripts/` stays Python stdlib only, like `check_plan_files.py`.
- `AGENTS.md` stays under 100 lines (the `/init-project` check).
- Task 7 was added after the first build, so it runs after Integration and
  edits `.gitignore` and `.claude/commands/init-project.md` itself.

## Reuse
- `scripts/task_worktree.py` and its tests are copied from `notes` unchanged.
- `.claude/commands/review-plan.md` and the two `build-task` commands are
  copied from `notes` unchanged.

## Tasks
- [ ] 1. Worktree script: copy `task_worktree.py` and its tests from notes | files: scripts/task_worktree.py, scripts/test_task_worktree.py | depends on: none | done when: `uv run --with pytest pytest scripts/ -q`
- [ ] 2. Build recipe: stack-neutral `docs/build-task.md` and the `/build-task` command for Claude Code and Cursor | files: docs/build-task.md, .claude/commands/build-task.md, .cursor/commands/build-task.md | depends on: none | done when: `test -f .cursor/commands/build-task.md && grep -q "task_worktree.py finish" docs/build-task.md && ! grep -qE "ruff|npm --prefix" docs/build-task.md`
- [ ] 3. Per-task review: `/review-plan <plan> [task] [base]` | files: .claude/commands/review-plan.md | depends on: none | done when: `grep -q "plan NNN task N" .claude/commands/review-plan.md`
- [ ] 4. Bug log: `docs/bugs.md` with the entry template and no entries | files: docs/bugs.md | depends on: none | done when: `grep -q "### B000" docs/bugs.md`
- [ ] 5. Plan sections: optional Context, Reuse, Verification and Future directions in the plan template and `/new-plan`; written-down shared-file exceptions and hand checks | files: docs/plans/_template.md, .claude/commands/new-plan.md | depends on: none | done when: `grep -q "## Reuse" docs/plans/_template.md && grep -q "Reuse" .claude/commands/new-plan.md`
- [ ] 6. Integration: AGENTS.md (commands, general lessons, bug rules), WORKFLOW.md (worktree build, per-task review, bugs, plan fixes), README, `.worktrees/` in .gitignore, `/init-project` notes, this plan | files: AGENTS.md, docs/WORKFLOW.md, README.md, .gitignore, .claude/commands/init-project.md, docs/plans/004-sync-process-from-notes.md | depends on: 1, 2, 3, 4, 5 | done when: `uv run --with pytest pytest scripts/ -q && test $(wc -l < AGENTS.md) -lt 100 && grep -q "^.worktrees/" .gitignore && grep -q "build-task" README.md`

- [ ] 7. Worktrees for Claude Code agents too: task worktrees move to `.claude/worktrees/NNN-N`, so a Claude Code agent enters one with `EnterWorktree` (no prompt, and Claude Code then blocks edits to the main checkout) or opens it with `claude --worktree NNN-N`, and leaves with `ExitWorktree` before `finish` | files: scripts/task_worktree.py, scripts/test_task_worktree.py, docs/build-task.md, docs/WORKFLOW.md, .gitignore, .claude/commands/init-project.md, docs/plans/004-sync-process-from-notes.md | depends on: 6 | done when: `uv run --with pytest pytest scripts/ -q && grep -q "EnterWorktree" docs/build-task.md && grep -q "^.claude/worktrees/" .gitignore && ! grep -rq "\.worktrees/" scripts docs/build-task.md docs/WORKFLOW.md .gitignore`

## Verification
- All tasks' done-when commands pass.
- By hand: in a scratch repo made from this branch, `/init-project` leaves no
  `TODO(init)` that `docs/build-task.md` depends on, and
  `task_worktree.py start 001 1` then `finish 001 1` merges a commit into `main`.

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->

### Build notes (2026-12-16, before review)
- Hand check: in a scratch clone, `task_worktree.py start 004 1`, a commit in
  `.worktrees/004-1`, then `finish 004 1` fast-forwarded `main`, removed the
  worktree and branch, and left `git status` clean (`.worktrees/` is ignored).
  `docs/build-task.md` uses no `TODO(init)` value: it points at the Build,
  Test and Lint/format lines of `AGENTS.md`.
- Deviation, task 5: the plan template's Integration line says
  `depends on: 1, 2` instead of `all`, matching the rule that dependencies
  are task numbers.
- Task 7 (added after the user said plan 005 skipped worktrees because only
  Cursor agents used them): checked against the Claude Code worktree docs
  (code.claude.com/docs/en/worktrees). `EnterWorktree` enters paths under
  `.claude/worktrees/` without a prompt; `claude --worktree NNN-N` reopens an
  existing folder there and leaves a `task/` branch as it is. `finish` gained
  two cases, each tested: run inside its own worktree it merges and keeps the
  folder; run again from the main checkout it removes the merged folder.
  Not yet tried in a live Claude Code session.
- Tasks were committed in order on one branch (no worktrees, since the script
  arrived in task 1); each was scope-checked with `--base HEAD` before its
  commit.
