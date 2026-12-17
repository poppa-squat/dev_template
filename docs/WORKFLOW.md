# Workflow

Plans live in files in the repo, not in chat. Every agent (Claude Code, Cursor
agents, subagents) reads the same files, so **the plan file is the contract**,
and scripts check it: `scripts/check_plan_files.py` (a task's changes stay in
its `files:`) and `scripts/plan_status.py` (which tasks are done, ready or
waiting; `lint` checks the plan itself).

Every command works the same in Claude Code and Cursor. Its steps live in one
file in `docs/`; `.claude/commands/<name>.md` and `.cursor/commands/<name>.md`
are short wrappers that point there. The builder and reviewer subagents live
in `.claude/agents/`, which Cursor reads too.

## Steps

1. **Plan.** `/new-plan <feature description>` (steps in `docs/new-plan.md`)
   reads `AGENTS.md`, `docs/direction.md` and the code, and writes only
   `docs/plans/NNN-short-name.md`: a build plan (tasks that can run in
   parallel, from `docs/plans/_template.md`) or a fix plan (numbered changes
   run in order, from `docs/plans/_fix-template.md`). No source edits. The
   chat reply is a 3-line summary.
2. **Read the plan.** You read and edit it before anything is built: every
   task lists all its files, dependencies are task numbers, and each "done
   when" command really proves the task works. Commit it on `main`, so task
   commits point to a plan in history.
3. **Build.** `/build-plan NNN` (steps in `docs/build-plan.md`) runs in your
   main chat as the orchestrator. It makes branch `plan/NNN` and its checkout
   `.claude/worktrees/plan-NNN`, starts a builder subagent for each ready task
   (at most 3 at once, each in its own worktree, following
   `docs/build-task.md`), and a reviewer subagent for each merged task
   (following `docs/review-plan.md` in automatic mode). Small problems are
   fixed and committed without asking; a file a task needs but doesn't list
   is added by a small plan-fix commit. `main` doesn't change.
4. **Report.** A plan with more than 6 tasks gets a short report when half
   its tasks are ticked; every plan gets a full one at the end. The report is
   the run's last message in chat, and the same text is saved in
   `docs/reports/NNN-short-name.md` (see `docs/reports/README.md`). It lists
   questions for you (Q1…), what was built, what was fixed without asking,
   proposed fixes (P1…), the checks, and manual checks waiting for you, each
   naming the checkout to run it in (usually `.claude/worktrees/plan-NNN`,
   not the main checkout, which is still on `main`).
5. **Answer.** The run asks only about a new library, a new or changed design
   decision, a change to how two parts of the project talk to each other, or
   work the plan's Non-goals rule out. It keeps building tasks a question
   doesn't block and stops once every remaining task waits on one. Answer in
   a new chat: `/build-plan NNN Q1: <answer>`. The answer goes into the report
   (and `docs/decisions/` if it is a design choice), and the run carries on.
6. **Merge.** When the report's Status is `done`, `/build-plan NNN merge`
   rebases `plan/NNN` onto `main`, reruns the checks if `main` moved, and
   fast-forwards `main`. Nothing reaches `main` before this.
7. **Improve.** Approved proposals become a fix plan:
   `/new-plan fix from report NNN: P1, P3`. If agents repeat a mistake, add one
   line to the right `AGENTS.md`. If a design choice matters later, write a
   short note in `docs/decisions/` (copy `docs/decisions/_template.md`). If a
   plan line turns out wrong before its task is built (e.g. a missing file),
   fix the line in its own small commit first.

### By hand: one task at a time

`/build-task <plan> <N>` (steps in `docs/build-task.md`) builds, checks and
commits one task in its own worktree and merges it into `plan/NNN` if that
branch exists, else `main`. Then review it in a fresh chat with
`/review-plan <plan> <N>` (steps in `docs/review-plan.md`): findings go to the
chat and nothing is edited until you approve. Small fixes found in review go
in their own commit, ending `(review of plan NNN task N).` Start a task only
after its dependencies are merged. Use this when you want to watch each task,
or to redo one that failed in a `/build-plan` run.

### Side path: one bug, no plan

Log it in `docs/bugs.md` (B001, B002, …) with Symptom, Cause, Fix and Test.
Write a test that fails before the fix, run the Test, Lint/format and Build
commands, and commit the fix, test and entry together as
`Fix B00N: <title>`. A bug found while building a task gets its own bug
commit, not a place in the task's commit.

## Commands

| Command | Steps | What it does |
|---|---|---|
| `/init-project` | `docs/init-project.md` | Run once in a repo made from the template: detects the stack and fills placeholders. |
| `/new-plan <description>` | `docs/new-plan.md` | Writes the next build or fix plan. `/new-plan fix from report NNN: P1, P3` turns approved proposals into a fix plan. |
| `/build-plan NNN` | `docs/build-plan.md` | Builds and reviews a whole plan on `plan/NNN` and reports. Also `NNN Qn: <answer>` and `NNN merge`. |
| `/build-task <plan> <N>` | `docs/build-task.md` | Builds, checks and commits one task in its own worktree, and merges it. |
| `/review-plan <plan> [task] [base]` | `docs/review-plan.md` | Compares the diff with the plan (or one task, e.g. `003 1`) and records deviations. |

### Permissions

So a run isn't stopped by permission questions, each tool allows the commands
builders and reviewers run: the scripts in `scripts/` (`uv run scripts/...`
and their tests), `git` except the commands that discard work, and the
project's Build, Test, Run one test and Lint/format commands, which
`/init-project` adds. Denied everywhere: `git push`, `git reset --hard`,
`git checkout --`/`.`/`-f`, `git branch -D` and
`git worktree remove --force`/`-f`. Commands that install or add
dependencies stay prompted. The lists hold the same commands but are written
once per tool:

- **Claude Code:** `.claude/settings.json` (checked in, shared). Your own
  extra allowances go in `.claude/settings.local.json` (git-ignored, not
  shared).
- **Cursor:** Cursor's own settings (Cursor Settings → Agents, the auto-run
  allowlist). They live on your machine, not in the repo. Add the same
  commands as `.claude/settings.json`'s allow list: `uv run scripts/`,
  `uv run --with pytest pytest scripts/`, `git status`, `git diff`,
  `git log`, `git show`, `git add`, `git commit`, `git rev-parse`,
  `git branch`, `git worktree`, `git rebase`, `git merge`, `git checkout`,
  `git switch`, `git restore --staged`, `git ls-files`, `git grep`,
  `git merge-base`, `git reset --soft`, `git reset --mixed`, plus the
  project's own commands; and its deny list to Cursor's denylist.

## Which doc answers which question

| Question | Doc |
|---|---|
| What must an agent do or never do here? | `AGENTS.md`, at the top and in each folder (rules) |
| How do this folder's files work together now? | The folder's `README.md` |
| Why is it built this way? | `docs/decisions/` |
| What will change next? | `docs/plans/` (and `docs/direction.md` for where the project is going) |
| What happened in a build run? | `docs/reports/` |
| Which small bugs were fixed without a plan? | `docs/bugs.md` |

Each rule and each fact lives in one place; other docs link to it. A single
file's own contract (what goes in, what comes out, what must hold) stays in
its top docstring or comment, next to the code.

### Keeping folder docs current

- **The rule:** a task that adds, moves or deletes files, or changes which
  files call which, reports a `README_CHANGE` (`AGENTS.md`, Folder docs). The
  orchestrator applies it to the folder `README.md` in a small commit of its
  own; by hand, the Integration task does.
- **The check:** `uv run scripts/check_folder_docs.py`, run by every builder
  (`docs/build-task.md` step 6) and in `/build-plan`'s final checks, fails
  when a folder `README.md` leaves out a source file or names one that no
  longer exists, when a path in a `README.md` or `AGENTS.md` doesn't exist,
  or when a command lacks one of its two wrappers. Which files count as
  source, and which folders it skips, come from `scripts/process_config.json`.
- **Review:** the check only compares names. The reviewer reads each changed
  folder's `README.md` against the diff and fixes a description that is no
  longer true.

## Plan format

```markdown
- [ ] 1. <what> | files: a.py, b.py | depends on: none | done when: `<command>`
- [ ] N. Integration | files: <shared files> | depends on: all | done when: `<command>`
```

- Each task fits on **one line** (the scripts read one line per task). A fix
  plan's lines have no `depends on:`, since its fixes run in order.
- `files:` lists every file the task may create, edit, or delete. Globs work
  (`src/auth/*`; `*` also matches `/`), and an entry ending in `/` covers a
  whole directory.
- `depends on:` uses task numbers. Don't rely on wording like "first add the
  schema": parallel agents don't see each other's order.
- **Shared files** (`AGENTS.md` lists them: manifests, lockfiles, config,
  folder `README.md` files below the top) are touched only by the Integration
  task, or by a small commit of their own under `/build-plan`. If a task must
  break this (e.g. task 1 installs a library that every later task needs to
  run its tests), write the exception and the reason in Constraints, and make
  every task that needs it depend on that task. `scripts/plan_status.py`
  reads which files are shared from `scripts/process_config.json`.
- **Checks by hand.** Some things tests can't see (how scrolling feels, a
  phone's screen edges). The Integration task lists the check, and its result
  is recorded in Review before that task is ticked.
- Besides Goal, Context, Non-goals, Constraints, Reuse, Tasks and Review, a
  plan can have **Verification** (how the whole plan is checked) and
  **Future directions**.
- Checkboxes are ticked by review, not by the task that builds them (the plan
  file isn't in their `files:`).

## Scope check: `scripts/check_plan_files.py`

Fails if anything changed outside a task's `files:` list. Python stdlib only,
so it runs on Linux, macOS, and Windows.

```sh
uv run scripts/check_plan_files.py 003 2                    # vs main
uv run scripts/check_plan_files.py 003 2 --base plan/003    # task built into plan/003
uv run scripts/check_plan_files.py 003 2 --base HEAD        # uncommitted only
uv run scripts/check_plan_files.py 003 2 --staged           # staged only
```

(`python scripts/check_plan_files.py ...` works too, without uv. The plan can
be its number or its path.)

- Changed files = `git diff --name-only <base>` plus untracked files, so new
  and deleted files count.
- Exit codes: `0` in scope, `1` out-of-scope files (listed on stderr), `2` bad
  arguments or the task/`files:` field wasn't found.
- **Choosing `--base`:** the branch the task builds into (`main` or
  `plan/NNN`) is right when the worktree's branch holds exactly that one task.
  If several tasks are committed in sequence on one branch, use `--base HEAD`
  before committing, or `--base <commit before the task>` after.
- Ignored files (`.gitignore`) aren't counted. If build output or caches show
  up as out of scope, add them to `.gitignore`.

Tests for all the scripts (each builds a throwaway git repo or uses
`scripts/fixtures/`):

```sh
uv run --with pytest pytest scripts/ -q
```

Optional pre-commit hook: `scripts/hooks/pre-commit` runs the check on staged
files when `PLAN_TASK` is set (`git config core.hooksPath scripts/hooks` once,
then `export PLAN_TASK=docs/plans/003-login.md:2`). Skip it for one commit
with `git commit --no-verify`.

## Worktrees

A **git worktree** is a second checkout of the same repo in another folder, on
its own branch. Agents in different worktrees can't overwrite each other's
files. `scripts/task_worktree.py` does the whole cycle:

```sh
uv run scripts/task_worktree.py plan-start 003                  # branch plan/003 from main, or reuse it
git worktree add .claude/worktrees/plan-003 plan/003            # the plan checkout (/build-plan makes it)
uv run scripts/task_worktree.py start 003 2 --into plan/003     # .claude/worktrees/003-2 on task/003-2, deps installed
# ...agent works in .claude/worktrees/003-2, commits...
uv run scripts/task_worktree.py finish 003 2 --into plan/003    # from the main checkout
uv run scripts/task_worktree.py plan-merge 003                  # put plan/003 on main
```

`--into` defaults to `main`, and takes only `main` or the plan's own
`plan/NNN`. Run `start` from the main checkout: run inside the plan checkout,
it stops and says so. The script assumes the main branch is called `main`.

`finish` rebases the task branch onto its target if other tasks merged first
(exit 3: rerun the checks, then `finish` again), fast-forwards the target, and
removes the worktree and branch. Agents finishing at the same time are safe:
the fast-forward is atomic and the loser rebases. It stops (exit 1) on a
rebase conflict or when uncommitted changes in the main checkout would be
overwritten, and leaves everything as it was. `plan-merge` works the same way
for a whole plan branch: if `main` moved it rebases `plan/NNN` in
`.claude/worktrees/plan-NNN` and exits 3. `main` only ever moves forward, so
there are no merge commits.

The worktrees live in `.claude/worktrees/` (git-ignored) inside the repo, so
tools that keep the shell inside the project folder can `cd` into them. It is
also where Claude Code keeps its own worktrees, which makes them work the same
for Claude Code agents as for Cursor agents:

- A Claude Code agent enters the task's worktree with its `EnterWorktree` tool
  (no permission prompt under `.claude/worktrees/`). While inside, Claude Code
  blocks edits and commands aimed at the main checkout, so it can't overwrite
  another task's files. Before `finish` it leaves with `ExitWorktree`, keeping
  the worktree for the script to remove.
- To run several Claude Code agents at once by hand, open one terminal per
  task and run `/build-task <plan> <N>` in each. You can also start a session
  already inside a task's worktree: run `start` first, then
  `claude --worktree NNN-N`, which opens the existing folder instead of making
  a new one.
- `finish` run from inside the task's own worktree merges it but keeps the
  folder; running `finish` again from the main checkout removes it.

If a tool made its own worktree (Cursor's worktree mode, or a Claude Code
subagent with `isolation: worktree`), `start` does nothing and `finish`, run
inside it, merges it but leaves its removal to that tool.

Both `start` and Cursor run `.cursor/worktrees.json` when they create a
worktree, for setup such as installing dependencies. Keys:
`setup-worktree-unix`, `setup-worktree-windows`, and `setup-worktree`
(fallback). Each is a list of commands. `$ROOT_WORKTREE_PATH` is the main
checkout, e.g. `cp $ROOT_WORKTREE_PATH/.env .env`. The template ships empty
lists (no-ops); `/init-project` fills them in.

## Known limits

These are why the rules above exist.

- Cursor does **not** enforce which files parallel agents touch. Its "no
  shared writes" detection is model judgment, not a lock; the scope check is
  the lock.
- Subagents in the same working tree can overwrite each other when file
  scopes overlap. Worktrees prevent this, which is why every task gets one.
- Cursor doesn't auto-merge worktree results; `scripts/task_worktree.py
  finish` does it instead.
- Subagents can't start subagents, so `/build-plan` runs in your main chat,
  not as a subagent.
- Cursor's parallel subagents sometimes wait for a whole batch before
  starting the next, so a Cursor run of `/build-plan` may be slower. It does
  the same work.
- Sequential wording ("add the schema first") breaks under parallel execution
  unless dependencies are written explicitly.

## Template-only content

Text that only makes sense in the template is marked so `/init-project` can
remove it: blocks between `<!-- TEMPLATE-ONLY:START -->` and
`<!-- TEMPLATE-ONLY:END -->`, and whole plan files containing
`<!-- TEMPLATE-ONLY-FILE -->` on their second line (the template's own build
plans and `000-example.md`). Mark new template plans the same way.
