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
- Folder docs check: `uv run scripts/check_folder_docs.py`
- Plan status: `uv run scripts/plan_status.py`

## Folder docs

- Rules for one folder live in that folder's `AGENTS.md`, each ending with where it is checked (a test name, a startup check, or "review only"). Before working in a folder, read the `AGENTS.md` of that folder and of each parent folder up to the top, and the `README.md` each one points to.
- Every `CLAUDE.md` holds only `@AGENTS.md`, so Claude Code reads exactly what other agents read. Instructions to agents go in `AGENTS.md`, never in `CLAUDE.md`.
- A folder `README.md` says how the folder's files work together now: Purpose, Files (one row per non-test file: its job and which files use it), Contracts between files, Rules (a link to the folder's `AGENTS.md`) and Reasons (links to decision notes). A folder with a `README.md` also has an `AGENTS.md` whose first line says to read it. A file's own contract stays in its top docstring or comment.
- When your task adds, moves or deletes files, or changes which files call which, report a README_CHANGE (the folder and the line to add, change or remove) unless your `files:` lists that README.
- A command's steps live in `docs/<name>.md`; `.claude/commands/` and `.cursor/commands/` hold only wrappers that point there, one for each tool. When those steps run a script, say which checkout to run it in.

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

- When asked to plan, follow `docs/new-plan.md` and write the plan to `docs/plans/NNN-short-name.md`. Use the next unused number.
- A build plan (new code, tasks that can run in parallel) copies `docs/plans/_template.md`: Goal, Context, Non-goals, Constraints, Reuse, then a task list. A fix plan (numbered changes to existing code, run in order) copies `docs/plans/_fix-template.md`: Goal, Source of the fixes, then a fix list.
- Every task needs a checkbox, the files it touches, its dependencies, and a "done when" command. A fix plan's fixes leave out dependencies, since they run in order.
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
- A task that asks for something to be recorded in the plan's Review section says the builder reports it and the reviewer writes it, since the plan file is not in the task's `files:`.

## Parallel work

- Only edit files listed in your task's `files:` field.
- If you need another file, don't edit it. Under `/build-task`, stop and report it. Under `/build-plan`, report it as NEEDS_FILE and carry on with the rest of the task; the orchestrator then adds it to your task line in a small plan-fix commit if no unfinished task lists it, or makes the change as its own commit once the task that lists it is merged. A shared file gets its own small commit before the tasks that need it.
- If your code depends on a data format that a later task produces, report it so it gets recorded in that task's plan line, not only in a code comment.
- Never edit shared files (index/registry files, package.json, lockfiles, config, `.gitignore`, `.cursor/worktrees.json`, `.claude/settings.json`, `scripts/process_config.json`, folder `README.md` files below the top) in a parallel task. Only the final "integration" task may, or a small commit of its own under `/build-plan`, unless the plan's Constraints name the exception.
- Ask the user only for: a new library or dependency, a new or changed design decision (anything that belongs in `docs/decisions/`), a change to how two parts of the project talk to each other (API, data format, events), or work the plan's Non-goals rule out. Report these as QUESTION. Decide anything else that comes up in your task yourself, commit it, and list it in your report. Improvements you spot outside your task go in the report as PROPOSED_FIX; none is built until the user approves it.

## Finishing a task

- To build a whole plan, run `/build-plan NNN` (steps in `docs/build-plan.md`): it builds on branch `plan/NNN`, runs a builder and a reviewer per task, and ends with a report in chat and in `docs/reports/`. `main` changes only on `/build-plan NNN merge`.
- To build one plan task by hand, follow `docs/build-task.md` (shortcut: `/build-task <plan> <N>` in Claude Code and Cursor).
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
