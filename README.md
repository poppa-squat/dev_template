# Agent workflow template

<!-- TEMPLATE-ONLY:START -->
A stack-neutral GitHub template for building software with coding agents
(Claude Code + Cursor). Plans live in repo files, so every agent reads the same
source of truth, and a small script checks that each task only touched the
files it was allowed to.

## Use it

1. On GitHub, click **Use this template** to create a new repo, then clone it.
2. Open it in Claude Code and run `/init-project`. It detects your stack, fills
   in the commands in `AGENTS.md` and `.cursor/worktrees.json`, and removes the
   template-only text. It asks before changing anything.
3. Plan a feature with `/new-plan <description>`, build each task with
   `/build-task <plan> <N>` (Claude Code or Cursor; one agent per task, each in
   its own worktree), then check each task with `/review-plan <plan> <N>`.
   Fix single bugs without a plan and log them in `docs/bugs.md`.

Requirements: git, and [uv](https://docs.astral.sh/uv/) (or plain Python 3.10+)
for the scripts.

## What's inside

| Path | Purpose |
|---|---|
| `AGENTS.md` | Short rules for all agents (`CLAUDE.md` imports it). |
| `docs/WORKFLOW.md` | The full workflow, known limits, and tool usage. |
| `docs/plans/` | Plan template and plans (`NNN-name.md`). |
| `docs/build-task.md` | Step-by-step recipe an agent follows to build one task. |
| `docs/bugs.md` | Log of small bug fixes made without a plan. |
| `docs/decisions/` | Short notes on design choices that matter. |
| `scripts/check_plan_files.py` | Fails if changes fall outside a task's `files:` list. |
| `scripts/task_worktree.py` | Gives each task its own worktree and merges it back into `main`. |
| `scripts/hooks/pre-commit` | Optional hook running that check. |
| `.claude/commands/` | `/init-project`, `/new-plan`, `/build-task`, `/review-plan`. |
| `.cursor/commands/` | `/build-task` for Cursor. |
| `.cursor/worktrees.json` | Setup commands for new worktrees (empty until init). |

**Maintainers:** in this repo's GitHub **Settings → General**, tick
**Template repository**.
<!-- TEMPLATE-ONLY:END -->
