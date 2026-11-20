# AGENTS.md

Rules for every coding agent in this repo (Claude Code, Cursor, subagents).
Full workflow and reasons: `docs/WORKFLOW.md`.

<!-- TEMPLATE-ONLY:START -->
> This is the template version. Run `/init-project` in a new repo to fill in
> the `TODO(init)` placeholders and remove this note.
<!-- TEMPLATE-ONLY:END -->

## Commands

- Install: `TODO(init)`
- Build: `TODO(init)`
- Test: `TODO(init)`
- Run one test: `TODO(init)`
- Lint/format: `TODO(init)`
- Plan scope check: `uv run scripts/check_plan_files.py <plan> <task> [--base REF]`

## Code style

- TODO(init)

## Planning

- When asked to plan, write the plan to `docs/plans/NNN-short-name.md`, copied from `docs/plans/_template.md`. Use the next unused number.
- Use this structure: Goal, Non-goals, Constraints, then a task list.
- Every task needs a checkbox, the files it touches, its dependencies, and a "done when" command.
- Write each task on one line. Write dependencies as task numbers, not "first"/"then".
- Don't edit source code while planning.
- Don't paste the plan into chat. Write the file and give a 3-line summary.

## Parallel work

- Only edit files listed in your task's `files:` field.
- If you need another file, stop and report it. Don't edit it.
- Never edit shared files (index/registry files, package.json, lockfiles, config) in a parallel task. Only the final "integration" task may.

## Finishing a task

- Run the task's "done when" command and the plan scope check. Both must pass.
- One task = one commit. Don't tick the plan's checkbox; review does that.
