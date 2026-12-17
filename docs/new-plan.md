# Write a plan

The procedure any agent (Claude Code, Cursor, subagents) follows to write the
next plan in `docs/plans/`. Shortcut in Claude Code and Cursor:
`/new-plan <feature description>`, or `/new-plan fix from report NNN: P1, P3`
to turn approved proposals from a report into a fix plan.

Planning only. Rules come from `AGENTS.md`; the workflow around this step is
in `docs/WORKFLOW.md`.

## 1. Read
- Read `AGENTS.md`, and `docs/direction.md` (where the user wants the project
  to go, what to avoid, open ideas) if it exists. A plan that goes against it
  says so in its Context.
- For each folder the plan will touch, read its `AGENTS.md` and that of each
  parent folder up to the top, and the `README.md` each one points to. They
  hold the folder's rules and say how its files work together now.
- Read the relevant code first: the files the change touches, the code that
  calls them, `docs/decisions/` and recent plans in `docs/plans/`.
- **Don't edit any file except the new plan.**

## 2. Pick the kind
Ask which kind fits, unless the request already makes it clear:
- **Build plan** (`docs/plans/_template.md`, `Kind: build`): new code, or a
  change big enough to split into tasks that can run in parallel.
- **Fix plan** (`docs/plans/_fix-template.md`, `Kind: fix`): numbered changes
  to existing code, done one after another by one builder, one commit each,
  one review at the end.

`/new-plan fix from report NNN: P1, P3` is always a fix plan. Read
`docs/reports/NNN-*.md`, take only the proposals named (the ones the user
approved), make one fix line from each, and list them under "Source of the
fixes" with their P-numbers.

## 3. Name the file
Pick the next unused number: look at `docs/plans/[0-9][0-9][0-9]-*.md` and add
1 to the highest, zero-padded to 3 digits. Name it `NNN-short-kebab-name.md`.
Copy the structure of the template for its kind.

## 4. Write the tasks
Each task (or fix) is about one commit, on **one line**:

```markdown
- [ ] N. <what> | files: <every file it may touch> | depends on: <numbers or none> | done when: `<command>`
```

A fix plan leaves out `depends on:`, since its fixes run in order.

- List every file the task may create, edit, or delete. Globs are OK.
- For each source file a task changes, list its test file too.
- When a task renames or deletes anything (a file, function, class, export,
  route, field), find every file that uses it and list those files in the
  same task.
- Write dependencies as task numbers, never as "first"/"then".
- "done when" is one command that exits 0 only if the task works (use the
  Test/Build commands in `AGENTS.md`).
- No two tasks that can run in parallel may share a file.
- A task that widens test discovery runs the newly included tests now and
  lists any failing test files in its `files:`.

## 5. Shared files
- Shared files (index/registry files, package manifests, lockfiles, config)
  go only in the last task of a build plan, `Integration`, which depends on
  every other task by number.
- If a task must break this rule (e.g. it adds a library every later task
  needs to run its tests), say so and why in Constraints, and make those
  tasks depend on it.
- When a task adds, moves or deletes files in a folder that has a `README.md`,
  put that `README.md` in the Integration task's `files:`. Folder READMEs are
  shared files.
- A fix plan has no Integration task, and its fixes run one at a time, so a
  fix that adds, moves or deletes files in a folder that has a `README.md`
  lists that `README.md` in its own `files:`.
- A check that tests can't make (how something looks or feels on a device)
  goes in the Integration task, to be recorded in Review.

## 6. Check
Before finishing, check:
- every task has all its fields (four in a build plan, three in a fix plan);
- a build plan has an Integration task;
- task numbers are sequential;
- the plan has the sections of its template, with Context and Reuse filled in
  for a build plan;
- `uv run scripts/plan_status.py lint <plan>` exits 0.

## 7. Reply
Reply in chat with **3 lines only**: the plan path, the task count and how
many can run in parallel (for a fix plan: the fix count), and the biggest open
question or risk. Don't paste the plan.
