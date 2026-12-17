# Agent workflow template

<!-- TEMPLATE-ONLY:START -->
A stack-neutral GitHub template for building software with coding agents
(Claude Code + Cursor). Plans live in repo files, so every agent reads the same
source of truth, and a small script checks that each task only touched the
files it was allowed to.

## Use it

1. On GitHub, click **Use this template** to create a new repo, then clone it.
2. Open it in Claude Code or Cursor and run `/init-project`. It detects your
   stack, fills in the commands in `AGENTS.md`, `.cursor/worktrees.json`,
   `.claude/settings.json` and `scripts/process_config.json`, and removes the
   template-only text. It asks before changing anything.
3. Write where you want the project to go in `docs/direction.md`.
4. Plan a feature with `/new-plan <description>`, read and commit the plan,
   then run `/build-plan NNN`. It builds every task on branch `plan/NNN` with
   builder and reviewer subagents (each task in its own worktree) and ends
   with a report in `docs/reports/`. Answer its questions with
   `/build-plan NNN Q1: <answer>`, and put it on `main` with
   `/build-plan NNN merge`.
5. To go one task at a time instead, use `/build-task <plan> <N>`, then
   `/review-plan <plan> <N>` in a fresh chat. Fix single bugs without a plan
   and log them in `docs/bugs.md`.

Requirements: git, and [uv](https://docs.astral.sh/uv/) (or plain Python 3.10+)
for the scripts.

## What's inside

| Path | Purpose |
|---|---|
| `AGENTS.md` | Short rules for all agents (`CLAUDE.md` imports it). |
| `docs/WORKFLOW.md` | The full workflow, permissions, known limits, and tool usage. |
| `docs/direction.md` | Where you want the project to go; `/new-plan` reads it. |
| `docs/plans/` | Build and fix plan templates, and plans (`NNN-name.md`). |
| `docs/reports/` | Reports from `/build-plan` runs (see its `README.md`). |
| `docs/init-project.md`, `docs/new-plan.md`, `docs/build-plan.md`, `docs/build-task.md`, `docs/review-plan.md` | The steps of each command, for any agent. |
| `docs/bugs.md` | Log of small bug fixes made without a plan. |
| `docs/decisions/` | Short notes on design choices that matter. |
| `scripts/check_plan_files.py` | Fails if changes fall outside a task's `files:` list. |
| `scripts/task_worktree.py` | Gives each task its own worktree and merges it back into `main` or `plan/NNN`; starts and merges plan branches. |
| `scripts/plan_status.py` | Which tasks are done, ready or waiting; `lint` checks a plan's task lines. |
| `scripts/check_folder_docs.py` | Fails when folder `README.md`/`AGENTS.md` files no longer match the repo. |
| `scripts/process_config.json` | The stack-specific values those scripts use (`scripts/process_config.py` loads it). |
| `scripts/hooks/pre-commit` | Optional hook running the scope check. |
| `.claude/commands/`, `.cursor/commands/` | Wrappers for `/init-project`, `/new-plan`, `/build-plan`, `/build-task`, `/review-plan`. |
| `.claude/agents/` | The `task-builder` and `task-reviewer` subagents `/build-plan` starts. |
| `.claude/settings.json` | Commands Claude Code agents may run without a prompt, and ones they may not run. |
| `.cursor/worktrees.json` | Setup commands for new worktrees (empty until init). |

**Maintainers:** in this repo's GitHub **Settings → General**, tick
**Template repository**.
<!-- TEMPLATE-ONLY:END -->
