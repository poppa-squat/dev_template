# Workflow

Plans live in files in the repo, not in chat. Every agent (Claude Code, Cursor
agents, subagents) reads the same files, so **the plan file is the contract**,
and we check it ourselves with `scripts/check_plan_files.py`.

## Steps

1. **Plan** (Claude Code, plan mode). Read the code and write only
   `docs/plans/NNN-short-name.md` (next unused number, copied from
   `docs/plans/_template.md`). No source edits. The chat reply is a 3-line
   summary. Shortcut: `/new-plan <feature description>`. Commit the plan
   file before building any task, so task commits point to a plan in history.
2. **Review the plan.** A human reads and edits it before anything is built.
   Check that every task lists all its files, that dependencies are explicit,
   and that each "done when" command really proves the task works.
3. **Build** (Cursor or Claude Code agents). One task per agent, each in a fresh
   chat, following `docs/build-task.md`. Shortcut in both tools:
   `/build-task <plan> <N>`. Each agent builds in its own worktree and merges
   its commit back into `main` itself (see [Worktrees](#worktrees)), so you can
   start several agents from the main checkout at once. Start a task only after
   its dependencies are merged.
4. **Verify.** Each task ends with its "done when" command passing, plus the
   scope check below. One task = one commit.
5. **Review the build** (Claude Code, fresh session), best right after each
   task merges. `/review-plan <plan> <N>` reviews one task (its commit is
   found by `plan NNN task N` in the message); `/review-plan <plan>` reviews
   the whole plan against `git diff main`. It re-runs "done when", checks
   scope, flags missed and unplanned changes, and with your OK writes them
   into the plan's `## Review` section and ticks the checkbox. Small fixes
   found in review (a missing test) go in their own commit, ending
   `(review of plan NNN task N).`
6. **Improve.** If agents repeat a mistake, add one line to `AGENTS.md`. If a
   design choice matters later, write a short note in `docs/decisions/` (copy
   `docs/decisions/_template.md`). If a plan line turns out wrong before its
   task is built (e.g. a missing file), fix the line in its own small commit
   first. If review leaves work for a later task, check that task's `files:`
   lists the file.

**Side path: one bug, no plan.** Log it in `docs/bugs.md` (B001, B002, …) with
Symptom, Cause, Fix and Test. Write a test that fails before the fix, run the
Test, Lint/format and Build commands, and commit the fix, test and entry
together as `Fix B00N: <title>`. A bug found while building a task gets its
own bug commit, not a place in the task's commit.

## Plan format

```markdown
- [ ] 1. <what> | files: a.py, b.py | depends on: none | done when: `<command>`
- [ ] N. Integration | files: <shared files> | depends on: all | done when: `<command>`
```

- Each task fits on **one line** (the checker reads one line per task).
- `files:` lists every file the task may create, edit, or delete. Globs work
  (`src/auth/*`; `*` also matches `/`), and an entry ending in `/` covers a
  whole directory.
- `depends on:` uses task numbers. Don't rely on wording like "first add the
  schema": parallel agents don't see each other's order.
- **Shared files** (index/registry files, package manifests, lockfiles,
  config) are touched only by the final Integration task. Parallel tasks that
  need a new dependency or export say so in their report; Integration adds it.
  If a task must break this (e.g. task 1 installs a library that every later
  task needs to run its tests), write the exception and the reason in
  Constraints, and make every task that needs it depend on that task.
- **Checks by hand.** Some things tests can't see (how scrolling feels, a
  phone's screen edges). The Integration task lists the check, and its result
  is recorded in Review before that task is ticked.
- Besides Goal, Non-goals, Constraints, Tasks and Review, a plan can have
  **Context** (why, and how things look today), **Reuse** (code each task must
  reuse or move instead of rewriting), **Verification** (how the whole plan is
  checked) and **Future directions**.
- Checkboxes are ticked during review or Integration, not by each task (the
  plan file isn't in their `files:`).

## Known limits

These are why the rules above exist.

- Cursor does **not** enforce which files parallel agents touch. Its "no shared
  writes" detection is model judgment, not a lock.
- Subagents in the same working tree can overwrite each other when file scopes
  overlap. Worktrees prevent this, which is why every task gets one.
- Cursor doesn't auto-merge worktree results; `scripts/task_worktree.py
  finish` does it instead.
- Parallel agents given the same prompt don't coordinate, so each gets its own
  task.
- Sequential wording ("add the schema first") breaks under parallel execution
  unless dependencies are written explicitly.

## Scope check: `scripts/check_plan_files.py`

Fails if anything changed outside a task's `files:` list. Python stdlib only,
so it runs on Linux, macOS, and Windows.

```sh
uv run scripts/check_plan_files.py docs/plans/003-login.md 2              # vs main
uv run scripts/check_plan_files.py docs/plans/003-login.md 2 --base HEAD  # uncommitted only
uv run scripts/check_plan_files.py docs/plans/003-login.md 2 --staged     # staged only
```

(`python scripts/check_plan_files.py ...` works too, without uv.)

- Changed files = `git diff --name-only <base>` plus untracked files, so new
  and deleted files count.
- Exit codes: `0` in scope, `1` out-of-scope files (listed on stderr), `2` bad
  arguments or the task/`files:` field wasn't found.
- **Choosing `--base`:** the default `main` is right when a branch holds
  exactly one task (worktree mode). If several tasks are committed in sequence
  on one branch, use `--base HEAD` before committing, or `--base <commit
  before the task>` after.
- Ignored files (`.gitignore`) aren't counted. If build output or caches show
  up as out of scope, add them to `.gitignore`.

Tests (each builds a throwaway git repo):

```sh
uv run --with pytest pytest scripts/ -q
```

### Optional pre-commit hook

`scripts/hooks/pre-commit` runs the check on staged files when `PLAN_TASK` is
set, and does nothing otherwise.

```sh
git config core.hooksPath scripts/hooks              # once per clone
export PLAN_TASK=docs/plans/003-login.md:2           # while working on task 2
git commit -m "..."                                  # blocked if out of scope
```

To skip it for one commit: `git commit --no-verify`.

## Worktrees

A **git worktree** is a second checkout of the same repo in another folder, on
its own branch. Agents in different worktrees can't overwrite each other's
files.

`scripts/task_worktree.py` does the whole cycle; `docs/build-task.md` tells
agents when to run it:

```sh
uv run scripts/task_worktree.py start 003 2    # .claude/worktrees/003-2 on branch task/003-2, deps installed
# ...agent works in .claude/worktrees/003-2, commits...
uv run scripts/task_worktree.py finish 003 2   # from the main checkout
```

The script assumes the main branch is called `main`.

`finish` rebases the task branch onto `main` if other tasks merged first (exit
3: re-run the checks, then `finish` again), fast-forwards `main` in the main
checkout, and removes the worktree and branch. Agents finishing at the same
time are safe: the fast-forward is atomic and the loser rebases. It stops
(exit 1) on a rebase conflict or when uncommitted changes in the main checkout
would be overwritten, and leaves everything as it was. `main` only ever moves
forward, so there are no merge commits.

The worktrees live in `.claude/worktrees/` (git-ignored) inside the repo, so
tools that keep the shell inside the project folder can `cd` into them. It is
also where Claude Code keeps its own worktrees, which makes them work the same
for Claude Code agents as for Cursor agents:

- A Claude Code agent enters the task's worktree with its `EnterWorktree` tool
  (no permission prompt under `.claude/worktrees/`). While inside, Claude Code
  blocks edits and commands aimed at the main checkout, so it can't overwrite
  another task's files. Before `finish` it leaves with `ExitWorktree`, keeping
  the worktree for the script to remove.
- To run several Claude Code agents at once, open one terminal per task and
  run `/build-task <plan> <N>` in each. You can also start a session already
  inside a task's worktree: run `start` first, then
  `claude --worktree NNN-N`, which opens the existing folder instead of making
  a new one.
- `finish` run from inside the task's own worktree merges it but keeps the
  folder; running `finish` again from the main checkout removes it.

If a tool made its own worktree (Cursor's worktree mode, or a Claude Code
subagent with `isolation: worktree`), `start` does nothing and `finish`, run
inside it, merges it but leaves its removal to that tool.

Both `start` and Cursor run `.cursor/worktrees.json` when they create a
worktree, for setup such as installing dependencies. Keys: `setup-worktree-unix`,
`setup-worktree-windows`, and `setup-worktree` (fallback). Each is a list of
commands. `$ROOT_WORKTREE_PATH` is the main checkout, e.g.
`cp $ROOT_WORKTREE_PATH/.env .env`. The template ships empty lists (no-ops);
`/init-project` fills them in.

## Template-only content

Text that only makes sense in the template is marked so `/init-project` can
remove it: blocks between `<!-- TEMPLATE-ONLY:START -->` and
`<!-- TEMPLATE-ONLY:END -->`, and whole plan files containing
`<!-- TEMPLATE-ONLY-FILE -->` on their second line (the template's own build
plans and `000-example.md`). Mark new template plans the same way.

## Claude Code commands

| Command | What it does |
|---|---|
| `/init-project` | Run once in a new repo made from this template: detects the stack and fills placeholders. |
| `/new-plan <description>` | Writes the next `docs/plans/NNN-*.md` from the template. |
| `/build-task <plan> <N>` | Builds, checks and commits one task in its own worktree and merges it into `main`, per `docs/build-task.md`. Also a Cursor command (`.cursor/commands/`). |
| `/review-plan <plan> [task] [base]` | Compares the diff with the plan (or one task, e.g. `003 1`) and records deviations. |
