# Workflow

Plans live in files in the repo, not in chat. Every agent (Claude Code, Cursor
agents, subagents) reads the same files, so **the plan file is the contract**,
and we check it ourselves with `scripts/check_plan_files.py`.

## Steps

1. **Plan** (Claude Code, plan mode). Read the code and write only
   `docs/plans/NNN-short-name.md` (next unused number, copied from
   `docs/plans/_template.md`). No source edits. The chat reply is a 3-line
   summary. Shortcut: `/new-plan <feature description>`.
2. **Review the plan.** A human reads and edits it before anything is built.
   Check that every task lists all its files, that dependencies are explicit,
   and that each "done when" command really proves the task works.
3. **Build** (Cursor agents). One task per agent, each in a fresh chat. Two ways:
   - **Build in Parallel** (Cursor Plan mode): independent tasks run as async
     subagents; tasks with dependencies run in order. All agents share one
     working tree, so file scopes **must not overlap**.
   - **One worktree per task**: each agent works in its own checkout on its
     own branch (see [Worktrees](#worktrees)). Safer when scopes are close.
4. **Verify.** Each task ends with its "done when" command passing, plus the
   scope check below. One task = one commit.
5. **Review the build** (Claude Code, fresh session). `/review-plan <plan>`
   compares `git diff main` with the plan, flags missed tasks and unplanned
   changes, and writes deviations into the plan's `## Review` section.
6. **Improve.** If agents repeat a mistake, add one line to `AGENTS.md`. If a
   design choice matters later, write a short note in `docs/decisions/` (copy
   `docs/decisions/_template.md`).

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
- Checkboxes are ticked during review or Integration, not by each task (the
  plan file isn't in their `files:`).

## Known limits

These are why the rules above exist.

- Cursor does **not** enforce which files parallel agents touch. Its "no shared
  writes" detection is model judgment, not a lock.
- Subagents in the same working tree can overwrite each other when file scopes
  overlap. Worktrees prevent this.
- Cursor doesn't auto-merge worktree results. Merge branches one at a time.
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

```sh
git worktree add -b task/003-2 ../myproj-task-2   # new branch + folder
# ...agent works there, commits...
git merge task/003-2                               # from the main checkout, one at a time
git worktree remove ../myproj-task-2
```

Cursor runs `.cursor/worktrees.json` when it creates a worktree, for setup such
as installing dependencies. Keys: `setup-worktree-unix`,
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
| `/review-plan <plan> [base]` | Compares the diff with the plan and records deviations. |
