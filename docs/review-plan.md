# Review a build against its plan

The procedure any agent (Claude Code, Cursor, subagents) follows to review a
finished build against its plan in `docs/plans/`. Shortcut in Claude Code and
Cursor: `/review-plan <plan> [task number] [base ref]`.

Do this in a fresh session (or a fresh subagent) so you judge the code, not
your memory of writing it. Rules come from `AGENTS.md`; the workflow around
this step is in `docs/WORKFLOW.md`.

## Arguments
- The first argument is the plan: a path, or its number such as `003`
  (meaning `docs/plans/003-*.md`).
- If the second argument is a whole number, it is the one task to review
  (`/review-plan 003 1` reviews task 1 of plan 003). Any argument after it is
  the base git ref.
- Otherwise the second argument, if given, is the base git ref, and every task
  is reviewed.
- The base ref defaults to `plan/NNN` if that branch exists, else `main`.

## Two modes
- **By hand** (`/review-plan` typed by the user): findings go to the chat, and
  nothing is edited until the user approves (step 4a).
- **Automatic** (a reviewer subagent started by `/build-plan`, see
  `docs/build-plan.md`): no approval step. Small fixes are committed, findings
  go to the plan's report in `docs/reports/`, and the box is ticked when every
  check passes (step 4b). Use it only when the orchestrator asks for it.
  With a task number it reviews one task; with none it reviews a whole fix
  plan after its last fix (step 4c).

Steps 1–3 are the same in both modes.

## 1. Read
- Pick the checkout first, and run every command, script and check of steps
  1–4 in it:
  - Automatic, one task: do step 4b step 1 now (a worktree on `plan/NNN`).
  - Automatic, whole fix plan: `.claude/worktrees/plan-NNN` (step 4c).
  - By hand with base `plan/NNN`: a checkout of `plan/NNN`
    (`.claude/worktrees/plan-NNN` if it exists, else
    `git worktree add .claude/worktrees/plan-NNN plan/NNN`).
  - Otherwise: the current checkout.
- To move into a checkout under `.claude/worktrees/`, Claude Code calls the
  `EnterWorktree` tool with its path (without that tool, `cd` into it and give
  every file tool a path inside it); Cursor and other tools `cd` into it.
- Read `AGENTS.md`, and for each folder the task changed, the `AGENTS.md` of
  that folder and of each parent folder up to the top, and the `README.md`
  each one points to.
- Read the plan's Goal, Context, Non-goals, Constraints, Reuse and any format
  sections (a fix plan: Goal and Source of the fixes); they bind every task.
  Then the task lines in scope.
- Run `git status --short` for uncommitted work.
  - Whole plan: if `<base>` is `plan/NNN`, the plan's commits are on that
    branch, so run `git log --oneline main..plan/NNN` and
    `git diff --stat main...plan/NNN`. Otherwise run
    `git log --oneline <base>..HEAD` and `git diff --stat <base>`.
  - One task: find its commit with
    `git log --oneline <base> --grep "plan NNN task N"` (match the exact task
    number, not e.g. task 12 for task 1). If none is found, say so and review
    the uncommitted changes against `<base>` instead.

## 2. Check each task in scope
Only the named task, if one was given.
- Run its "done when" command. Record pass/fail.
- Check scope. If the branch holds only this task, run
  `uv run scripts/check_plan_files.py <plan> <N> --base <base>`. Otherwise
  (several tasks on one branch, such as `plan/NNN`, or commits made directly
  on `main`), compare that task's commit (`git show --stat <commit>`) against
  its `files:`.
- Read the diff for the task's files. Does it do what the task says?
- Folder docs: for each folder the diff changed that has a `README.md`, check
  that the README still names every non-test source file in the folder, names
  none that is gone, and still describes how the files call each other after
  this diff. A builder's README_CHANGE lines say what it expected to change.

## 3. Sort the findings
- **Missed:** tasks or parts of tasks not done, and failing checks.
- **Unplanned:** changed files no task lists, and behavior no task asked for.
- **Concerns:** bugs or risky code you noticed.
- **Plan was wrong, not the code:** where the task line itself was the
  problem.

## 4a. By hand: report and ask
1. Report the findings in chat, briefly.
2. Ask before editing anything. Then, with approval:
   - Write the findings under the plan's `## Review` section (date, base ref,
     the task reviewed if only one, deviations and why), and tick the
     checkboxes of tasks that passed.
   - If the plan was wrong rather than the code, say so in the Review section
     instead of rewriting history.

## 4b. Automatic: fix, record, tick
For one task of a plan. A whole fix plan follows these steps with the changes
in step 4c.

1. Get a worktree on the plan branch, as a builder does:
   `uv run scripts/task_worktree.py start <plan> <N> --into plan/NNN`, run
   from the main checkout, and move into `.claude/worktrees/NNN-N` as step 1
   (Read) says. Step 1 already did this, so that steps 1–3 check the task's
   code and not `main`'s.
2. Decide each finding with the ask-the-user rule in `AGENTS.md` (Parallel
   work):
   - A new library or dependency, a new or changed design decision, a change
     to how two parts of the project talk to each other, or work the plan's
     Non-goals rule out: a **QUESTION**. Don't fix it.
   - A bug in code older than this task: its own bug commit with a
     `docs/bugs.md` entry and B-number, as `AGENTS.md` (Fixing bugs) says.
   - A small fix in this task's work (a missed part, a wrong README line, a
     missing test): fix it, run the task's "done when" and the Lint/format
     command in `AGENTS.md` again, and
     commit it with a message ending `(review of plan NNN task N).` If it
     needs a file outside the task's `files:`, follow the extra-file rule in
     `AGENTS.md` (Parallel work) and say so in the report.
   - An improvement outside the task: a **PROPOSED_FIX**. Don't build it.
3. Write the findings to the plan's report `docs/reports/NNN-short-name.md`
   (the plan's own file name; copy `docs/reports/_template.md` if it doesn't
   exist yet), not to the plan's Review section. Write only under its
   `## Task reviews` heading, in a `### Task N` section: what was checked and
   its result, what was fixed (with commit hashes), files added to the task,
   folder docs updated, questions and proposed fixes. Commit it with the
   same `(review of plan NNN task N).` ending.
4. If every check passes and no QUESTION blocks the task, tick its checkbox
   in the plan, in the same commit as the report.
5. Leave the worktree first (Claude Code: `ExitWorktree`, keeping it, since
   the script removes it; elsewhere `cd` back to the main checkout), then
   merge back with `uv run scripts/task_worktree.py finish <plan> <N> --into
   plan/NNN` from the main checkout. On exit 3, go back into the worktree,
   rerun the checks, leave it, then `finish` again. If the only rebase
   conflict is in the report or the plan's checkboxes (another reviewer
   wrote at the same time), keep both sides; otherwise stop and report it.
6. End with the fixed reply the orchestrator asks for: findings sorted into
   fixed, QUESTION and PROPOSED_FIX.

## 4c. Automatic: a whole fix plan
Step 6 of `docs/build-plan.md` has one reviewer review a whole fix plan once
its last fix is merged. The orchestrator gives the plan number and no task
number. Do step 4b with these changes:

- **Checkout:** work in `.claude/worktrees/plan-NNN`, the orchestrator's checkout of
  `plan/NNN`, instead of a task worktree; run every command, script and check
  there. Skip 4b steps 1 and 5 (`start` and `finish`): commits made there are
  already on `plan/NNN`. Leave the checkout clean when you finish.
- **Scope:** review every fix against `main`: `git log --oneline
  main..plan/NNN` and `git diff --stat main...plan/NNN`. For each fix, run
  its "done when" command and compare its commit (`git show --stat
  <commit>`) against its `files:`; read its diff as in step 2.
- **Report:** write the findings under one heading for the whole plan,
  `### Whole plan`, under `## Task reviews`, with one line per fix.
- **Ticks:** tick each fix that passes, in the same commit as the report.
- **Commits:** small fixes and the report commit end with
  `(review of plan NNN).` instead of naming a task. Bug commits still get a
  B-number.

## 5. Improve the process
If an agent mistake looks repeatable, propose **one line** for `AGENTS.md`.
If a design choice will matter later, propose a note in `docs/decisions/` from
`docs/decisions/_template.md`. By hand, propose these in chat; in automatic
mode, as PROPOSED_FIX lines.
