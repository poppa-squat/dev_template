# AGENTS.md

Rules for every coding agent in this repo (Claude Code, Cursor, subagents).
Full workflow and reasons: `docs/WORKFLOW.md`. What the repo holds: `README.md`.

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
- Task worktree: `uv run scripts/task_worktree.py start|finish <plan> <task>`

## Code style

- TODO(init)
- Raise specific errors; don't swallow errors silently.
- A test about a file that `/init-project` fills in must still pass after it is filled in; don't assert on the template's default values.
- A test that checks a field is absent must be able to fail: assert on what the code sends (the request body or the stored row), not on a value built by a function that only copies named fields.
- Before writing a helper, check `docs/decisions/` and the core modules for one that already exists, and use it.
- When replacing a code path, list the cases the old one handled and add a test for each before deleting it.
- When starting a subprocess, pass the environment variables and working directory it needs explicitly; don't rely on a library's defaults.
- Don't assign to another module's private names; use the framework's override hooks or a public setter.
- When a poller advances a cursor, read the new high-water marks first and select only rows up to them, so a write between reads is never skipped.
- Open one live server connection (SSE, WebSocket) per page and share it between the modules that listen; don't open one per consumer.
- A loop that calls a paid API must skip or back off an item after it fails repeatedly, so one bad item doesn't cost a call every round forever.
- Send a model only the fields its prompt needs, not a whole tool output that includes older versions or its own earlier results.

## Planning

- When asked to plan, write the plan to `docs/plans/NNN-short-name.md`, copied from `docs/plans/_template.md`. Use the next unused number.
- Use this structure: Goal, Non-goals, Constraints, then a task list.
- Every task needs a checkbox, the files it touches, its dependencies, and a "done when" command.
- Write each task on one line. Write dependencies as task numbers, not "first"/"then".
- A task whose recipe or code runs a script another task creates depends on that task, even if they share no files.
- When a task's done-when runs a check, its plan line names every change that check needs, including in files other tasks created.
- Don't edit source code while planning.
- Don't paste the plan into chat. Write the file and give a 3-line summary.
- Don't run Markdown formatters on `docs/plans/*.md`; edit plans by hand so diffs stay reviewable.
- When a plan's Reuse note says to move a helper into a shared module, list every module that holds a copy in that task's `files:`.
- A task that widens test discovery runs the newly included tests while planning and lists any failing test files in its `files:`.
- Commit a plan file before building any of its tasks, so task commits point to a plan that is in history.
- If a task's plan line is wrong (e.g. a missing file), fix the line in its own small commit before building that task.

## Parallel work

- Only edit files listed in your task's `files:` field.
- If you need another file, stop and report it. Don't edit it.
- If your code depends on a data format that a later task produces, report it so it gets recorded in that task's plan line, not only in a code comment.
- Never edit shared files (index/registry files, package.json, lockfiles, config, `.gitignore`, `.cursor/worktrees.json`) in a parallel task. Only the final "integration" task may.

## Finishing a task

- To build a plan task, follow `docs/build-task.md` (shortcut: `/build-task <plan> <N>` in Claude Code and Cursor).
- Run the task's "done when" command and the plan scope check. Both must pass.
- Before running the scope check, commit or stash other work in the checkout; it counts uncommitted files too.
- Build each task in its own worktree and merge it back with `scripts/task_worktree.py` (`start`, then `finish`), as `docs/build-task.md` says.
- One task = one commit. Don't tick the plan's checkbox; review does that.
- A bug found while building a task gets its own bug commit and `docs/bugs.md` entry, not a place in the task's commit.
- When a task says "plus decisions N–M", name in the test file (or the plan line) where each decision is tested, if it's tested elsewhere.
- When a review leaves work for a later task, check that task's `files:` lists the file; if not, fix it in the review or in its own commit.
- Small fixes made in review go in their own commit, ending `(review of plan NNN task N).`

## Fixing bugs

- A single bug can be fixed without a plan. Log it in `docs/bugs.md` using the template there.
- Add a regression test that fails before the fix. Run the test, lint and build commands above before committing.
- One bug = one commit, containing the fix, its test and its log entry.
