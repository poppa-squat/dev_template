# Report: plan NNN, <plan title>

Plan: `docs/plans/NNN-short-name.md` · Kind: build | fix · Branch: `plan/NNN`
Started: <date and time> · Finished: <date and time, or "running">

<!-- The orchestrator (docs/build-plan.md) fills in every section above
"Task reviews" from the builders' and reviewers' replies; reviewers write
only under "Task reviews". Write "None." in a section with nothing in it. -->

## Status
<!-- One of: running, halfway, waiting on Qn, done. Then: tasks ticked of
total, failed tasks and why, how long the run took and how many times it
stopped for the user. End with the next command: `/build-plan NNN Qn: <answer>`
or `/build-plan NNN merge`. -->

## Questions for you
<!-- Only a new library or dependency, a new or changed design decision, a
change to how two parts of the project talk to each other, or work the Non-goals
rule out. -->
- **Q1** (task N; blocks tasks N, M): <the question, the options, and what
  each one means>. Answer with `/build-plan NNN Q1: <answer>`.
  - Answer: <filled in when answered, with a link to the decision note if any>

## Built
<!-- One line per task: number, what it does for the user, commit. -->
- Task N: <what> (`<commit>`)

## Fixed without asking
<!-- Review fixes, bugs (with B-number), shared-file commits and decisions
the agents took themselves, each with its commit. -->

## Files added to tasks
<!-- Each plan-fix commit: task, file, why, commit. -->

## Folder docs updated
<!-- Each README_CHANGE applied: folder README, the change, task, commit. -->

## Proposed fixes
<!-- Not built. Approved ones become a fix plan:
`/new-plan fix from report NNN: P1, P3`. -->
- **P1** (seen in task N): <the problem, where, and the fix proposed>

## Checks
<!-- The full checks on plan/NNN before the final report: command, result,
test counts. -->

## Manual checks waiting
<!-- Things only a person can check (on a phone, in the browser), with the
task, the steps and the checkout to run them in: `.claude/worktrees/plan-NNN`,
where `plan/NNN` is checked out, not the main checkout, which is on `main`
until the merge. -->
- Task N, in `.claude/worktrees/plan-NNN`: <the steps and what to expect>

## Task reviews
<!-- One subsection per reviewed task, written by its reviewer
(docs/review-plan.md, automatic mode). -->

### Task N (reviewed <date>, commit `<commit>`)
- **Checks:** <done-when, scope check, results>
- **Missed:** <parts of the task not done>
- **Unplanned:** <changes no task asked for>
- **Fixed in review:** <each fix and its commit>
