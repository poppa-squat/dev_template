# Build a whole plan

The procedure the orchestrator follows to build every task of a plan in
`docs/plans/` on its own branch `plan/NNN`, review each task, and report.
Shortcut in Claude Code and Cursor: `/build-plan <arguments>`.

Rules come from `AGENTS.md`; the workflow around this step is in
`docs/WORKFLOW.md`. Builders follow `docs/build-task.md`, reviewers
`docs/review-plan.md`.

## Arguments
- `NNN`: build plan NNN (`docs/plans/NNN-*.md`), or carry on with a run that
  stopped.
- `NNN Qn: <answer>`: the user's answer to question Qn of that plan's report;
  record it (step 7), then carry on as for `NNN`.
- `NNN merge`: put the finished plan on `main` (step 10). Nothing else.

## Who does what
- **Orchestrator**: the agent in the user's main chat, following this file.
  Subagents can't start subagents, so this never runs as a subagent. It runs
  scripts, starts subagents, reads their short replies, and writes the plan
  line fixes, folder README changes and the report. It never reads source
  files: anything that needs them goes to a builder or reviewer.
- **Builder**: the `task-builder` subagent (`.claude/agents/task-builder.md`).
  Builds one task into `plan/NNN` by `docs/build-task.md` and replies with its
  commit, its checks and any `NEEDS_FILE`, `README_CHANGE`, `QUESTION` or
  `PROPOSED_FIX` lines.
- **Reviewer**: the `task-reviewer` subagent (`.claude/agents/task-reviewer.md`).
  Reviews one task by `docs/review-plan.md` in automatic mode, commits small
  fixes, ticks the box when every check passes, writes its findings under
  `## Task reviews` in the report, and replies with them sorted into fixed,
  `QUESTION` and `PROPOSED_FIX`.

Starting a subagent: in Claude Code, call the Agent tool with
`subagent_type` set to the agent's name; in Cursor, start the subagent of that
name (Cursor reads `.claude/agents/` too). To run several at once, start them
in the same turn. Give each the plan number, the task number and, where
needed, the extra instructions below; nothing else.

## 1. Preflight
Stop and say why if any of these fails:
- The plan file exists and is committed on `main`, with no uncommitted changes
  (`git log --oneline main -- <plan>` prints a commit, `git status --short
  <plan>` prints nothing).
- `uv run scripts/plan_status.py lint NNN` exits 0. Otherwise show its
  problems; the user fixes the plan.

## 2. Plan branch and report
- `uv run scripts/task_worktree.py plan-start NNN` creates `plan/NNN` from
  `main`, or reuses it.
- Make sure `.claude/worktrees/plan-NNN`, a checkout of `plan/NNN`, exists:
  if it doesn't, run `git worktree add .claude/worktrees/plan-NNN plan/NNN`.
  The orchestrator's own commits go there. Commit each change as soon as it is
  made, so the checkout is clean when a builder's `finish` fast-forwards it.
- Run every `plan_status.py` command from now on in
  `.claude/worktrees/plan-NNN`. The script reads the plan file of the
  checkout it runs in, and only `plan/NNN` has the plan fixes and ticks made
  during the run; the main checkout's copy is out of date.
- If `docs/reports/NNN-short-name.md` (the plan's file name) doesn't exist on
  `plan/NNN`, copy `docs/reports/_template.md` to it there, fill in the plan,
  kind and start time, and commit: `Start the report for plan NNN.`
- On a run that carries on, read the report's Questions: a task blocked by an
  unanswered question stays blocked.

## 3. Build loop (build plans)
Repeat until nothing is running and nothing more can start:
1. `uv run scripts/plan_status.py NNN --branch plan/NNN`, in
   `.claude/worktrees/plan-NNN`, gives each task's state and the ready list.
   A task is done once its commit is on `plan/NNN`, so its dependents can
   start before its review.
2. Start a builder for each ready task that isn't running, isn't blocked by an
   open question and isn't already merged, so that at most **3 builders** run
   at once. Tell each to build into `plan/NNN`
   (`task_worktree.py start|finish NNN N --into plan/NNN`).
3. When a builder replies:
   - Merged: handle its lines (Extra files and Folder README changes below,
     steps 4 and 5), then start its reviewer. At most
     **one reviewer** runs at a time, since reviewers write to the same report.
     A reviewer works the same way as a builder: in the task's worktree
     (`start NNN N --into plan/NNN`), merging its commits back with `finish`.
   - Not merged: a `QUESTION` goes to step 4. Any other failure: start one new
     builder for the task with the failure in its instructions; if it fails
     again, mark the task failed in the report's Status and go on.
4. When a reviewer replies: everything it fixed is in its commits and the
   report. A `QUESTION` goes to step 4, a `PROPOSED_FIX` to step 5. If it
   couldn't tick the box, start one builder for the task with the findings;
   its commit ends `(fix for plan NNN task N).`, then review again. If it still
   fails, mark the task failed and go on.
5. After each reply, if the plan has more than 6 tasks and half of them are
   now ticked, write the halfway report once (step 8) and carry on.

### Extra files (`NEEDS_FILE`)
Run `uv run scripts/plan_status.py owners NNN <file> --branch plan/NNN` in
`.claude/worktrees/plan-NNN`, then:
- **No unfinished task lists it:** add the file to the task's `files:` in the
  plan on `plan/NNN` and commit: `Plan NNN: task N also lists <file> (plan
  fix).` Then start a builder for the task again to finish that part.
- **An unfinished task lists it:** wait until that task is merged, then start a
  builder with just the change; it goes in as its own commit.
- **A shared file** (`AGENTS.md` lists them): a builder makes the change as its
  own small commit before the tasks that need it start.
- **A bug in older code:** a builder fixes it as a bug commit with a
  `docs/bugs.md` entry and a B-number, as `AGENTS.md` says under "Fixing bugs".

List every one of these in the report: Files added to tasks, or Fixed without
asking for bugs and shared-file commits.

### Folder README changes (`README_CHANGE`)
When a merged task reports README changes, apply them to the folder
`README.md` on `plan/NNN` in one small commit of their own, before its
reviewer starts: `Update <folder>/README.md for plan NNN task N.` List them
under Folder docs updated.

## 4. Questions
Ask the user only for: a new library or dependency, a new or changed design
decision (anything that belongs in `docs/decisions/`), a change to how two
parts of the project talk to each other (API, data format, events), or work the
plan's Non-goals rule out. Anything else a builder or reviewer raises as a
`QUESTION`, decide yourself or send back to it to decide, and list the
outcome under Fixed without asking.

A real question gets the next number Qn and goes under Questions for you, with
the task that raised it and every task blocked by it (that task and all tasks
that depend on it, directly or not). Keep building tasks it doesn't block.
Once every task left is blocked by an open question, stop with the report
(step 9).

## 5. Proposed fixes
Each `PROPOSED_FIX` gets the next number Pn under Proposed fixes. Nothing
proposed is built in this run: approved proposals become a fix plan
(`/new-plan fix from report NNN: P1, P3`).

## 6. Fix plans
A fix plan (`Kind: fix`) runs its fixes in order with one builder at a time:
start a builder for the first unfinished fix (the only one `plan_status.py`
lists as ready), wait for it to merge, then the next. Each fix is one commit.
The extra-file, README and question rules above apply; a question stops the
run, since every later fix waits on it. After the last fix, one reviewer
reviews the whole plan against `main` and ticks the boxes.

## 7. Answers
For `NNN Qn: <answer>`: write the answer under Qn in the report and mark it
answered. If it is a design choice, write a note in `docs/decisions/` from
`docs/decisions/_template.md`. Commit both on `plan/NNN`:
`Plan NNN Qn answered: <short answer>.` Then go to step 3, telling the builder
of the blocked task the answer.

## 8. Halfway report
For a plan with more than 6 tasks, once half its tasks are ticked: fill in the
report's Status (`halfway`) and the sections so far, commit it on `plan/NNN`,
and post the same text in chat. Then carry on.

## 9. Final report
When nothing is running and nothing more can start:
- If every task is ticked, run the full checks in
  `.claude/worktrees/plan-NNN` (the Test, Build and Lint/format commands in
  `AGENTS.md`, plus `uv run scripts/check_folder_docs.py`) and record them
  under Checks. A failing check goes to a builder like a failed task.
- Fill in every section of the report: Status (`done`, `waiting on Qn`, or the
  failed tasks; how long the run took and how many times it stopped for the
  user), and the rest from the replies. Each entry under Manual checks
  waiting names the checkout to run it in, `.claude/worktrees/plan-NNN`
  (that is where `plan/NNN` is checked out; the main checkout is still on
  `main` and would test the old code). Commit it on `plan/NNN`.
- The final message of the run is the report's text, ending with the next
  step: `/build-plan NNN Qn: <answer>` for each open question, or
  `/build-plan NNN merge` when it is done.

## 10. Merge
Only on `NNN merge`, and only when the report's Status is `done`:
- `uv run scripts/task_worktree.py plan-merge NNN`. It needs the main checkout
  on `main` and clean.
- Exit 3: `main` had moved, so `plan/NNN` was rebased in
  `.claude/worktrees/plan-NNN`. Run the full checks (step 9) there; if they
  pass, run `plan-merge` again. If they fail, stop and report.
- Exit 0: `main` now holds the plan. Say so in one line with the new `main`
  commit.
- Exit 1: stop and report the message. Never discard or overwrite changes in
  the main checkout; they are someone else's.
