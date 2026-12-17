# Feature: Bring the template up to the `/build-plan` process used in `notes`
<!-- TEMPLATE-ONLY-FILE: /init-project deletes this file -->

Kind: build

## Goal
A project made from the template starts with the process `notes` uses today:
`/build-plan NNN` builds a whole plan on branch `plan/NNN` with builder and
reviewer subagents and ends with a report; plans come in two kinds (build and
fix); every command works the same in Claude Code and Cursor (steps in
`docs/<name>.md`, short wrappers per tool); rules can live per folder; and
scripts check the plan (`plan_status.py`) and the folder docs
(`check_folder_docs.py`). Every part that only fits the notes app's stack is
replaced by something `/init-project` fills in.

## Context
Source: `notes` from `a2b8fab` (where plan 004 stopped) to `d2928ff`
(2026-12-16, plan 009 final report). In that range `notes` built plan 008
("build a whole plan with one command"), ran it for real on plan 009, and
fixed bugs B016–B022 in the process scripts. What differs today, file by file:

**Only in `notes` (new):**
- `docs/build-plan.md`: the orchestrator steps for `/build-plan NNN`,
  `/build-plan NNN Qn: <answer>`, `/build-plan NNN merge` (at most 3 builders
  at once, one reviewer at a time, extra-file rule, README changes, questions,
  proposed fixes, halfway and final report, merge only on `merge`). Wrappers
  `.claude/commands/build-plan.md`, `.cursor/commands/build-plan.md`.
- `.claude/agents/task-builder.md`, `.claude/agents/task-reviewer.md`: the two
  subagents, each pointing to its `docs/` recipe and ending with a fixed reply
  (`COMMIT`, `CHECKS`, `NEEDS_FILE`, `README_CHANGE`, `QUESTION`,
  `PROPOSED_FIX`, `NOTE` / `REVIEWED`, `TICKED`, `FIXED`, …).
- `docs/review-plan.md`, `docs/new-plan.md`, `docs/init-project.md`: the steps
  that the template still keeps inside `.claude/commands/`, so Cursor can't
  run them. `docs/review-plan.md` adds an automatic mode (no approval step,
  small fixes committed, findings to the report, box ticked) and a
  whole-fix-plan mode.
- `docs/plans/_fix-template.md` and a `Kind:` line in both templates.
- `docs/reports/_template.md` and `docs/reports/README.md`.
- `docs/direction.md`: where the user wants the project to go; `/new-plan`
  reads it.
- `scripts/plan_status.py` (+ tests, fixture plans): task states as JSON,
  `owners <file>`, and `lint` for a plan's task lines.
- `scripts/check_folder_docs.py` (+ tests, fixture folders), run on the repo by
  `tests/test_folder_docs.py`.
- `.claude/settings.json`: commands builders and reviewers may run without a
  prompt, and denied commands that discard work (`git push`, `reset --hard`,
  `checkout --`/`.`/`-f`, `branch -D`, `worktree remove --force`, installs).
- `.cursor/commands/` wrappers for `init-project`, `new-plan`, `review-plan`.

**In both, changed in `notes`:**
- `scripts/task_worktree.py` (+ tests): `--into BRANCH` on `start`/`finish`
  (only `main` or the plan's own `plan/NNN`, B016), `plan-start`,
  `plan-merge` (rebase onto a moved `main` then exit 3, else fast-forward
  `main` and delete `plan/NNN`), shared helpers. Worktrees stay in
  `.worktrees/`.
- `scripts/check_plan_files.py` (+ tests): takes a plan number as well as a
  path (B019); the rest is ruff formatting.
- `docs/build-task.md`: picks `plan/NNN` as target when it exists, reads only
  `AGENTS.md`, the folder `AGENTS.md`/`README.md` files on its path and the
  plan's binding sections (not the Review section or reports), reports
  `NEEDS_FILE`/`README_CHANGE`/`QUESTION`/`PROPOSED_FIX` instead of stopping
  under `/build-plan`, scope check `--base <branch>`.
- `AGENTS.md`: new "Folder docs" section; Planning covers both plan kinds;
  Parallel work gains the extra-file rule (`NEEDS_FILE`) and the
  ask-the-user rule (ask only for a new library, a new or changed design
  decision, a change to how two parts talk, or Non-goals work); Finishing
  names `/build-plan`; "a task that asks for Review entries says the builder
  reports them and the reviewer writes them".
- `docs/WORKFLOW.md`: rewritten around plan → `/build-plan` → report →
  answer → merge, with `/build-task` as the by-hand path, a Permissions
  section, "which doc answers which question", and how folder docs stay
  current.
- `docs/plans/_template.md`: `Kind: build`; Context and Reuse are expected,
  not optional; folder `README.md` files are shared files.

**In the template only (keep):**
- Worktrees in `.claude/worktrees/NNN-N`, entered with `EnterWorktree` and
  left with `ExitWorktree` before `finish`, and `finish` run inside a
  worktree merges but keeps it (plan 004 task 7, user's decision of
  2026-12-16). `notes` doesn't have this yet, so every `.worktrees/` path in
  the copied files becomes `.claude/worktrees/` here, including the plan
  checkout (`.claude/worktrees/plan-NNN`).
- `TEMPLATE-ONLY` markers, the "Template-only content" section of
  `docs/WORKFLOW.md`, and the template's own plans.
- `AGENTS.md` lines "If a task's plan line is wrong, fix the line in its own
  small commit" (still the by-hand rule) and "Small fixes made in review go in
  their own commit"; the plan template's shared-file exception and hand-check
  lines.

**Hard-coded to the notes stack (must become stack-neutral):**
- `plan_status.py`: `SHARED_NAMES` (`pyproject.toml`, `uv.lock`,
  `.python-version`, `conftest.py`, `__init__.py`, `.gitignore`), its tests
  read `notes` plans 003–005.
- `check_folder_docs.py`: `PATH_PREFIXES` (`backend/`, `frontend/`, `agent/`,
  `src/` …), `SOURCE_SUFFIXES` (`.py`, `.ts`, `.tsx`), skip folders (`data`,
  `frontend/dist`), path lookup from `frontend/`, the `AGENT.md` exception.
- `docs/build-plan.md` step 9 and `docs/build-task.md` step 6 name the
  `uv`/`ruff`/`npm` commands; `.claude/settings.json` allows `uv run` and
  `npm --prefix frontend`.

**Lessons from the first real run (notes plan 009 report):**
- Manual checks were first run in the main checkout on `main`, so they tested
  the wrong code (Q1). The report's "Manual checks waiting" must name the
  checkout to run them in (`.claude/worktrees/plan-NNN` here).
- P1 (proposed, not yet approved in `notes`): `task_worktree.py start` run
  inside the plan checkout said "Already in worktree" and the builder
  committed straight on `plan/NNN`. Task 2 makes `start` refuse there with
  "run from the main checkout", since this plan rewrites that code anyway.

## Non-goals
- Notes-only parts: visual UI editing (`docs/ui-editing.md`,
  `docs/ui-finish.md`, `/ui-finish`, `scripts/ui_size_report.py`, the
  `/design` workbench), `frontend/AGENTS.md`,
  `backend/notes_app/README.md`/`AGENTS.md`, the vitest `vmThreads` setting,
  `docs/setup.md`, `docs/plans/architecture-brief.md`, notes decisions.
- Folder `README.md`/`AGENTS.md` files for the template's own folders.
- Moving `notes` to `.claude/worktrees/` (a separate plan in `notes`).
- Cursor's permission allowlist: it lives in Cursor's settings, not the repo;
  `docs/WORKFLOW.md` lists the commands to add.
- Notes report proposal P2 and any `notes` change after `d2928ff`.

## Constraints
- Stack-neutral: recipes name the Install, Build, Test, Lint/format commands
  of `AGENTS.md`, never `uv`/`ruff`/`npm` commands for the project's code.
  `uv run scripts/...` stays, as it already does for the scripts.
- `scripts/` stays Python stdlib only, Python 3.10+.
- Every stack-specific value the scripts need lives in one file,
  `scripts/process_config.json`, with template defaults that work on this
  repo; `/init-project` fills it in (task 10). It is a shared file, so only
  task 1 (which creates it) and Integration touch it.
- Worktrees: `.claude/worktrees/NNN-N` for tasks, `.claude/worktrees/plan-NNN`
  for the plan checkout. Claude Code agents use `EnterWorktree`/`ExitWorktree`
  where they have them, else `cd` (as `docs/build-task.md` already says).
- Task 6 creates `docs/reports/README.md`, a guide for readers in a new
  folder no other task touches, so it is a named exception to the rule that
  folder READMEs belong to the Integration task.
- `AGENTS.md` stays under 100 lines (the `/init-project` check).
- Copy wording from `notes` where it is already stack-neutral; change only
  paths, stack commands and notes-specific examples.
- Built with `/build-task` and `/review-plan` per task, since `/build-plan`
  doesn't exist here until this plan is merged.

## Reuse
- `notes` `scripts/task_worktree.py` already has `--into`, `plan-start`,
  `plan-merge` and their tests; the template's copy already has
  `.claude/worktrees/` and finish-from-inside. Task 2 merges the two, it
  doesn't rewrite either.
- `plan_status.py` imports `parse_task_files`, `in_scope`, `resolve_plan` and
  `PlanError` from `check_plan_files.py`; it doesn't copy them.
- Both new scripts read `scripts/process_config.json` through one loader,
  `scripts/process_config.py` (task 1), not each with its own parser.
- Recipes, agents, wrappers and templates are copied from `notes` at
  `d2928ff` and edited, not rewritten.

## Tasks
<!--
Rules (see docs/WORKFLOW.md):
- `files:` lists EVERY file the task may create, edit, or delete.
- `depends on:` uses task numbers. Tasks with no dependency between them may run in parallel.
- `done when:` is one command that exits 0 on success.
- Shared files belong only to the final Integration task, unless Constraints names an exception.
-->
- [x] 1. Process config: `scripts/process_config.json` with keys `shared_names` (default `[".gitignore"]`), `shared_paths` (`[".cursor/worktrees.json", ".claude/settings.json"]`), `not_shared_prefixes` (`["scripts/fixtures/"]`), `source_suffixes` (`[".py"]`), `path_prefixes` (`["scripts/", "docs/"]`), `path_lookup_dirs` (`["."]`), `skip_dirs` (`[".git", ".venv", "node_modules", "__pycache__", ".pytest_cache"]`), `skip_rel_dirs` (`[".claude/worktrees", "scripts/fixtures"]`), `skip_paths` (`[]`), `unchecked_docs` (`["docs/bugs.md"]`); `scripts/process_config.py` loads it (path overridable for tests), fills a missing key with its default, and raises a clear error on a wrong type; tests | files: scripts/process_config.json, scripts/process_config.py, scripts/test_process_config.py | depends on: none | done when: `uv run --with pytest pytest scripts/test_process_config.py -q`
- [x] 2. Worktree script on plan branches: port `--into BRANCH` (only `main` or `plan/NNN`, B016), `plan-start` and `plan-merge` from notes into the template's `task_worktree.py`, keeping `.claude/worktrees/`, the EnterWorktree notes in its docstring and finish-from-inside; the plan checkout is `.claude/worktrees/plan-NNN`; `start` run inside the plan checkout exits 1 with "run start from the main checkout" (notes report 009, P1); port notes' tests (two tasks finishing into one plan branch, plan-merge exit 3 and 0, B016) next to the template's own | files: scripts/task_worktree.py, scripts/test_task_worktree.py | depends on: none | done when: `uv run --with pytest pytest scripts/test_task_worktree.py -q && grep -q "plan-merge" scripts/task_worktree.py && ! grep -q '"\.worktrees"' scripts/task_worktree.py`
- [x] 3. Plan numbers in the scope check: `check_plan_files.py` accepts `008` as well as a path (`resolve_plan`, B019) and is ruff-formatted like notes; tests for number, path, missing and duplicate numbers | files: scripts/check_plan_files.py, scripts/test_check_plan_files.py | depends on: none | done when: `uv run --with pytest pytest scripts/test_check_plan_files.py -q && grep -q "def resolve_plan" scripts/check_plan_files.py`
- [x] 4. `scripts/plan_status.py` from notes (status, owners, lint; fixes B017 cycles, B018 globs over shared files, B022 fixtures not shared), with its shared-file names, paths and not-shared prefixes read through `process_config.py`; its tests run only on fixture plans (notes' 101–105, plus one using a custom config), not on real plans | files: scripts/plan_status.py, scripts/test_plan_status.py, scripts/fixtures/plans/* | depends on: 1, 3 | done when: `uv run --with pytest pytest scripts/test_plan_status.py -q && uv run scripts/plan_status.py lint docs/plans/000-example.md`
- [x] 5. `scripts/check_folder_docs.py` from notes (README names every source file and no missing one; paths in `README.md`/`AGENTS.md` exist; every command has both wrappers naming an existing `docs/<name>.md`; every `CLAUDE.md` is only `@AGENTS.md` with an `AGENTS.md` beside it; a source folder with a `README.md` has an `AGENTS.md` naming it; B021), with path prefixes, lookup folders, source suffixes, skip folders and unchecked docs read through `process_config.py` and the notes-only `AGENT.md` exception removed; notes' fixture folders and tests, plus one test with a custom config | files: scripts/check_folder_docs.py, scripts/test_check_folder_docs.py, scripts/fixtures/folder_docs/* | depends on: 1 | done when: `uv run --with pytest pytest scripts/test_check_folder_docs.py -q`
- [x] 6. Orchestrator recipe and report: `docs/build-plan.md` from notes with `.claude/worktrees/plan-NNN`, the full checks in step 9 named as the Test, Build and Lint/format commands of `AGENTS.md` plus `uv run scripts/check_folder_docs.py`, and "Manual checks waiting" entries that name the checkout to run them in; `docs/reports/_template.md` (its Manual checks section says the same) and `docs/reports/README.md` without the notes history lines; wrappers `.claude/commands/build-plan.md` and `.cursor/commands/build-plan.md` | files: docs/build-plan.md, docs/reports/_template.md, docs/reports/README.md, .claude/commands/build-plan.md, .cursor/commands/build-plan.md | depends on: 2, 4 | done when: `grep -q "claude/worktrees/plan-NNN" docs/build-plan.md && ! grep -qE "\.worktrees/|ruff|npm --prefix" docs/build-plan.md && grep -q "docs/build-plan.md" .claude/commands/build-plan.md && grep -q "docs/build-plan.md" .cursor/commands/build-plan.md && test -f docs/reports/_template.md`
- [x] 7. Subagents: `.claude/agents/task-builder.md` and `.claude/agents/task-reviewer.md` from notes, with `EnterWorktree` and `ExitWorktree` added to their tools and the reviewer's whole-fix-plan checkout at `.claude/worktrees/plan-NNN` | files: .claude/agents/task-builder.md, .claude/agents/task-reviewer.md | depends on: 6 | done when: `grep -q "EnterWorktree" .claude/agents/task-builder.md && grep -qi "whole fix plan" .claude/agents/task-reviewer.md && ! grep -q "\.worktrees/" .claude/agents/*.md`
- [x] 8. Build and review recipes on plan branches: `docs/build-task.md` gains notes' plan-branch target, read-only-what-you-need list, `NEEDS_FILE`/`README_CHANGE`/`QUESTION`/`PROPOSED_FIX` lines and `--base <branch>` scope check, keeping its EnterWorktree/ExitWorktree steps and stack-neutral check commands, and adds `uv run scripts/check_folder_docs.py` to its checks; new `docs/review-plan.md` from notes (by-hand and automatic modes, whole fix plan) with `.claude/worktrees/` paths and stack-neutral checks; `.claude/commands/review-plan.md` becomes a wrapper and `.cursor/commands/review-plan.md` is added; both `build-task` wrappers mention `plan/NNN` | files: docs/build-task.md, docs/review-plan.md, .claude/commands/review-plan.md, .cursor/commands/review-plan.md, .claude/commands/build-task.md, .cursor/commands/build-task.md | depends on: 2, 5 | done when: `grep -q "plan/NNN" docs/build-task.md && grep -q "EnterWorktree" docs/build-task.md && grep -qi "whole fix plan" docs/review-plan.md && grep -q "docs/review-plan.md" .claude/commands/review-plan.md && grep -q "docs/review-plan.md" .cursor/commands/review-plan.md && ! grep -qE "\.worktrees/|ruff|npm --prefix" docs/build-task.md docs/review-plan.md`
- [x] 9. Two kinds of plan: `docs/plans/_template.md` gains `Kind: build` and notes' Context/Reuse wording while keeping the template's shared-file exception and hand-check lines; new `docs/plans/_fix-template.md`; new `docs/new-plan.md` from notes (pick the kind, read `docs/direction.md` and folder docs, `fix from report NNN: P1, P3`), with its Check step also running `uv run scripts/plan_status.py lint <plan>`; `.claude/commands/new-plan.md` becomes a wrapper and `.cursor/commands/new-plan.md` is added | files: docs/plans/_template.md, docs/plans/_fix-template.md, docs/new-plan.md, .claude/commands/new-plan.md, .cursor/commands/new-plan.md | depends on: none | done when: `grep -q "Kind: build" docs/plans/_template.md && grep -q "Kind: fix" docs/plans/_fix-template.md && grep -q "docs/new-plan.md" .claude/commands/new-plan.md && grep -q "docs/new-plan.md" .cursor/commands/new-plan.md`
- [x] 10. `/init-project` for every agent: move the steps of `.claude/commands/init-project.md` to new `docs/init-project.md`; step 3 also proposes `scripts/process_config.json` values (shared files, source file suffixes, top folders for path checks, build output to skip) and the stack's commands for the `.claude/settings.json` allow list; step 4 writes them and keeps `docs/direction.md` for the user; step 5 also runs `uv run scripts/check_folder_docs.py` and `python -m json.tool` on both JSON files; step 6 names all three files of the command; wrappers `.claude/commands/init-project.md` and new `.cursor/commands/init-project.md` | files: docs/init-project.md, .claude/commands/init-project.md, .cursor/commands/init-project.md | depends on: 1 | done when: `grep -q "process_config.json" docs/init-project.md && grep -q "settings.json" docs/init-project.md && grep -q "docs/init-project.md" .claude/commands/init-project.md && grep -q "docs/init-project.md" .cursor/commands/init-project.md`
- [x] 11. Integration: `AGENTS.md` (Commands gain "Folder docs check: `uv run scripts/check_folder_docs.py`" and "Plan status: `uv run scripts/plan_status.py`"; a short Folder docs section that names `README.md`, since `check_folder_docs.py` requires the top `AGENTS.md` to name it; Planning covers both kinds and points to `docs/new-plan.md`; Parallel work gains the extra-file rule and ask-the-user rule; Finishing names `/build-plan`; the Review-entries line; keep the template-only lines from Context; under 100 lines); `docs/WORKFLOW.md` rewritten from notes around plan, `/build-plan`, report, answer, merge, with `.claude/worktrees/` paths, a Permissions section, "which doc answers which question" without the notes `AGENT.md` row, and the Template-only content section kept; `docs/direction.md` from notes with "project" for "app"; `README.md` What's inside table and Use it steps; `.claude/settings.json` with notes' git allow and deny lists and `uv run scripts/` (stack commands left for `/init-project`); `.gitignore` adds `.claude/settings.local.json`; this plan's Review | files: AGENTS.md, docs/WORKFLOW.md, docs/direction.md, README.md, .claude/settings.json, .gitignore, docs/plans/005-sync-build-plan-from-notes.md | depends on: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 | done when: `uv run --with pytest pytest scripts/ -q && uv run scripts/check_folder_docs.py && python -m json.tool .claude/settings.json > /dev/null && test $(wc -l < AGENTS.md) -lt 100 && grep -q "/build-plan" docs/WORKFLOW.md && ! grep -rqE "\.worktrees/" AGENTS.md docs/WORKFLOW.md docs/build-plan.md docs/build-task.md docs/review-plan.md .claude`

## Verification
- Every task's done-when, then task 11's on the whole branch.
- `grep -rnE "uv sync|ruff|npm --prefix|pyproject|notes_app|frontend/" AGENTS.md docs/*.md .claude .cursor` prints nothing that isn't an example of a stack in `docs/init-project.md`.
- By hand, in a scratch clone of this branch before `/init-project`:
  `/build-plan 000` builds the example plan end to end (plan-start, 3
  builders, reviewers, report, `merge`), then `/init-project Python, uv,
  pytest, ruff` leaves no `TODO(init)` and `uv run scripts/check_folder_docs.py`
  passes. Record how long the run took and how often it stopped.

## Future directions
- Port `.claude/worktrees/` and the start-inside-plan-checkout guard back to
  `notes` (a fix plan there).
- Once `notes` changes the process again, repeat this comparison from
  `d2928ff`.

## Review
<!-- Filled in after the build: misses, unplanned extras, deviations. -->

### 2026-12-17, base `main`, task 1
- Done when passed (14 tests); the commit `14c0269` touched only the task's three files. Built directly on `main`, so scope was checked with `git show --stat`.
- Missed: nothing. Unplanned: the loader also gives clear errors for a missing file, invalid JSON and a non-object top level; in keeping with the task.
- Fixed in review: `test_repo_file_matches_defaults` required the repo file to equal the defaults, so it would fail in every project once `/init-project` (task 10) fills the file in; it now checks the file loads and has every key, and clears `PROCESS_CONFIG` so a set variable can't break it.
- Fixed in review: an unknown key (e.g. a misspelled `source_suffix`) was skipped silently, leaving the default in use; it now raises `ConfigError`, with a test.
- Process: AGENTS.md gains a rule that tests about files `/init-project` fills in must not assert on template defaults.

### 2026-12-17, base `main`, task 3
- Done when passed (17 tests); the commit `a2d6fa2` touched only the task's two files. Built directly on `main`, so scope was checked with `git show --stat`.
- Both files are byte-for-byte equal to `notes` `d2928ff`, and `ruff format --check` passes. Tests cover a number (`008` and `8`), a number from a subfolder, a missing number and a duplicate number; a path is covered by the existing tests.
- Missed: nothing. Unplanned: nothing.
- Left as is, to stay equal to `notes`: `ruff check` reports PLW1510 (`subprocess.run` without `check=`), which comes from the local ruff config, not this task; the duplicate-number error prints `PosixPath(...)` reprs; an argument such as `008` is tried as a file in the current folder before it is looked up as a number. Any change belongs in `notes` first.

### 2026-12-17, base `main`, task 2
- Done when passed (38 tests); the commit `680ac6a` touched only the task's two files. The scope check run with `--base 47351fc` failed only because task 1's review fixes were still uncommitted in the main checkout at the time; `git show --stat` confirms the scope.
- Compared with `notes` `d2928ff`: the only differences are the planned ones (`.claude/worktrees/`, the EnterWorktree docstring, finish-from-inside, the start guard). All 19 notes tests are ported next to the template's own.
- Missed: nothing. Unplanned: `finish` (when the task has no worktree) and `plan-merge` also refuse to run inside the plan checkout, and `start` refuses in any checkout of a `plan/NNN` branch, not only `.claude/worktrees/plan-NNN`; all tested and in the spirit of P1. The commit message says `finish` refuses there; it only does when the task worktree doesn't exist, which is fine.
- Fixed in review (B001, its own commit): if `plan-merge` moved `main` but failed to remove the plan checkout, every later run said "nothing to merge" and left the branch and checkout behind. It now cleans up when `plan/NNN` has moved and `main` already has it. The same code is in `notes`.
- Process: AGENTS.md gains "commit or stash other work before running the scope check", since it counts uncommitted files.

### 2026-12-17, base `main`, task 9
- Done when passed; the commit `47351fc` touched only the task's five files. Built directly on `main`, so scope was checked with `git show --stat`.
- Compared with `notes` `d2928ff`: `docs/plans/_fix-template.md` and `.cursor/commands/new-plan.md` are identical; `docs/plans/_template.md` differs only by the kept shared-file exception and hand-check lines; `docs/new-plan.md` differs only by the kept rules (widening test discovery, exceptions in Constraints, checks by hand in Integration) and the planned `plan_status.py lint` line in its Check step.
- Missed: nothing. Unplanned: nothing.
- Plan error, not a code error: task 9 says `depends on: none`, but `docs/new-plan.md` step 6 runs `uv run scripts/plan_status.py lint <plan>`, which task 4 creates. Until task 4 is in, `/new-plan` fails at that step on `main`. Task 9 should have depended on 4; left as is, since task 4 resolves it.
- `docs/new-plan.md` also names `docs/reports/` (task 6) and `docs/direction.md` (task 11); direction is read "if it exists" and reports only for a fix plan from a report, so neither breaks anything meanwhile. `AGENTS.md` Planning still describes only build plans; task 11 covers that.
- Process: AGENTS.md gains "a task whose recipe or code runs a script another task creates depends on that task".

### 2026-12-17, base `main`, task 10
- Done when passed; the commit `5411fe5` touched only the task's three files. Built directly on `main`, so scope was checked with `git show --stat`.
- `docs/init-project.md` is the old command body plus the planned items: step 3 proposes the `scripts/process_config.json` keys (named as in `process_config.py`) and the stack commands for the `.claude/settings.json` allow list; step 4 writes them, keeps `docs/direction.md` for the user and removes all three command files together; step 5 runs `check_folder_docs.py` and `json.tool` on all three JSON files. Both wrappers are identical to `notes` `d2928ff`.
- Missed: nothing. The plan's "step 6 names all three files" is item 4.9, since the old step 6 was an item of step 4, not a top-level step. Unplanned: nothing; "remove all three together" adds only the reason (task 5's wrapper check).
- Plan error, not a code error: task 10 says `depends on: 1`, but step 5 runs `scripts/check_folder_docs.py` (task 5), and steps 4.6, 4.7 and 5 use `.claude/settings.json` and `docs/direction.md` (task 11). Until those are in, `/init-project` on `main` fails at Verify. It should have depended on 5 and named the files task 11 creates; it can't depend on 11, which depends on it. The rule added in task 9's review already covers this, so no new rule.
- Fixed in review (its own commit `91fec91`): step 4.8 said to keep only `docs/plans/_template.md`; it now names `docs/plans/_fix-template.md` too, so an agent reading the prose doesn't delete it. The same wording is in `notes`.
- For task 5's review: step 5 runs the script tests after `process_config.json` holds the user's values, so `test_check_folder_docs.py` must not read the repo's config (as `test_plan_status.py` already doesn't).

### 2026-12-17, base `main`, task 4
- Done when passed (34 tests; `lint docs/plans/000-example.md` OK); the commit `9caebe3` touched only the task's files. Task 10's commit `5411fe5` sits in the same range, so scope was checked with `git show --stat`.
- Compared with `notes` `d2928ff`: `plan_status.py` differs only by the planned change (the hard-coded `SHARED_NAMES`, `SHARED_PATHS` and `NOT_SHARED_PREFIXES` are read through `process_config.load()`, and a config error exits 2); the B017, B018 and B022 fixes are unchanged; fixture plans 101–105 are identical. The tests on notes' real plans are dropped, as planned.
- Missed: nothing. Unplanned: `scripts/fixtures/plans/notes_config.json`, which every test reads through `PROCESS_CONFIG` so `/init-project` filling in the repo's config can't break them, and `custom_config.json` for the custom-config tests (unit and CLI, the env-var fallback and a bad config exiting 2); all in keeping with the task.
- Left as is: `lint` fails on the old plan 001 (dependency `all`, and tasks 1 and 9 both list the plan file); it was written before the linter and `/init-project` deletes it. `is_shared()` without a config reloads the file on each call; the lint path loads it once.

### 2026-12-17, base `main`, task 5
- Done when passed (50 tests); the commit `4b386c1` touched only the task's files (script, tests, `scripts/fixtures/folder_docs/`). Built directly on `main`, so scope was checked with `git show --stat`.
- Compared with `notes` `d2928ff`: the script differs only by the stack values read through `process_config.py` (a `Settings` object, `--config`) and the dropped `AGENT.md` mention; the fixture files are identical; every notes test is kept (the `AGENT.md` case now uses `NOTES.md`), run with `fixtures/folder_docs/notes_config.json`, plus tests for the template defaults, a made-up Rust stack and the command line. No test reads the repo's `process_config.json`, as task 10's review asked.
- Missed: nothing. Unplanned, in keeping with the task: `--config` (a bad config exits 2); test files match `.test.`/`.spec.` with any extension; source files match by name ending, so `.d.ts` works.
- Plan error, not a code error: on this repo the script reports `AGENTS.md does not name README.md` (the top folder is a source folder, through `scripts/*.py`, with a `README.md`), and task 11's done-when runs it, but task 11's line didn't ask for it. Fixed in its own commit `496a4a1`. The other three problems it reports today are `review-plan` wrappers, which task 8 fixes.
- Fixed in review (B002, its own commit): a short `skip_paths` entry such as `dist` skipped any path containing `/dist`, e.g. `docs/distribution.md`; it now matches whole path parts. Same code in `notes`.
- Fixed in review (B003, its own commit): a `source_suffixes` entry without a leading dot (`py`) made files like `happy` source files; `process_config.py` now rejects it.
- Process: AGENTS.md gains "when a task's done-when runs a check, its plan line names every change that check needs".

### 2026-12-17, base `main`, task 8
- Done when passed; the commit `4d4082d` touched only the task's six files. Built directly on `main`, so scope was checked with `git show --stat`.
- Compared with `notes` `d2928ff`: the four wrappers are identical; `docs/build-task.md` and `docs/review-plan.md` differ only by the planned changes (`.claude/worktrees/` paths, the kept EnterWorktree/ExitWorktree steps and finish-from-inside, shared files taken from `AGENTS.md`, Lint/Build named as the `AGENTS.md` commands, the folder docs check, "project" for "app", a stack-neutral example commit message). The three `review-plan` wrapper problems task 5's review left for this task are gone.
- Missed: nothing. Unplanned: `build-task.md` says to run `start` from the main checkout, not the plan checkout; it matches task 2's guard.
- Plan error, not a code error: `docs/build-task.md` step 6.5 makes `check_folder_docs.py` a required check, but it failed on `main` with `AGENTS.md does not name README.md` until task 11, so builders of tasks 6 and 7 would have failed it through no fault of theirs. Fixed in its own commit `9ce2b7b`: the header of `AGENTS.md` names `README.md`. Task 11 still writes the Folder docs section.
- Left as is, to stay equal to `notes`: `docs/review-plan.md` step 4b reruns the done-when and Lint after a small fix but not `check_folder_docs.py`, although a reviewer may fix a README line; line 138 is longer than its neighbours.
- Process: no new rule; the one added in task 5's review (a task's plan line names every change its done-when check needs) covers recipes that add a check too.

### 2026-12-17, base `main`, task 6
- Done when passed; the scope check (`--base ed5b12e`, the commit `80f773b` alone) passed with the task's five files; `check_folder_docs.py` passes, including the new `docs/reports/README.md`.
- Compared with `notes` `d2928ff`: both `build-plan` wrappers are identical; `docs/build-plan.md` differs only by the planned changes (`.claude/worktrees/plan-NNN`, step 9's checks named as the `AGENTS.md` Test, Build and Lint/format commands plus `check_folder_docs.py` with the notes-only Frontend test dropped, Manual checks waiting naming the checkout, "project" for "app"); `docs/reports/_template.md` adds the same checkout note and an example entry; `docs/reports/README.md` drops the notes history and `/ui-finish` lines. No `uv sync`, `ruff`, `npm`, `frontend` or `notes` wording is left; the `plan-start`/`plan-merge` calls match `task_worktree.py`.
- Missed: nothing. Unplanned: nothing.
- Fixed in review (its own commit `6e0cacc`): three lines of `docs/build-plan.md` that the path change left at 98–113 characters are rewrapped; no wording changed.
- Left as is: `docs/build-plan.md` names `.claude/agents/task-builder.md` and `task-reviewer.md`, which task 7 creates; `/build-plan` can't run on `main` until then, which the dependency of 7 on 6 already expects.
- Process: no new rule.

### 2026-12-17, base `main`, task 7
- Done when passed; the scope check (`--base b5e2d2f`, the commit `a192bd5` alone) passed with the task's two files; `check_folder_docs.py` passes.
- Compared with `notes` `d2928ff`: both agents differ only by the planned changes (`EnterWorktree, ExitWorktree` added to `tools:`, the reviewer's whole-fix-plan checkout at `.claude/worktrees/plan-NNN`). Their names and reply lines match what `docs/build-plan.md` expects, and the `start|finish NNN N --into plan/NNN` call matches `task_worktree.py`.
- Missed: nothing. Unplanned: nothing. The gap task 6's review left (`/build-plan` can't run on `main` without these agents) is closed.
- Process: no new rule.

### 2026-12-17, task 11 (Integration, written by the builder)
- Verification grep (`uv sync|ruff|npm --prefix|pyproject|notes_app|frontend/` over `AGENTS.md docs/*.md .claude .cursor`): only examples of a stack in `docs/init-project.md` and two lines of the B002 entry in `docs/bugs.md`.
- Waiting, by hand: the Verification run of `/build-plan 000` and then `/init-project Python, uv, pytest, ruff` in a scratch clone of this branch (time taken, how often it stopped).
- `.claude/settings.json` allows `uv run scripts/` and `uv run --with pytest pytest scripts/` instead of notes' `uv run` and `uv sync`, and leaves out the `npm --prefix frontend` allow and deny lines; `/init-project` adds the stack's commands. `docs/WORKFLOW.md` Permissions lists the same commands for Cursor's allowlist (the plan's Non-goal).
- `AGENTS.md` names `.claude/settings.json`, `scripts/process_config.json` and folder `README.md` files below the top as shared files; the template-only Planning, Finishing and Code style lines are kept.
- Run task 11's done-when inside a task worktree or with `.claude/worktrees/` empty: its `grep -r … .claude` also searches other checkouts under `.claude/worktrees/`, where this plan file names `.worktrees/`.

### 2026-12-17, base `main`, task 11
- Done when passed (161 tests, folder docs check, settings JSON, `AGENTS.md` 88 lines, no `.worktrees/`); the scope check (`--base fe1c463`, the commit `9f311ba` alone) passed with the task's seven files. The Verification grep finds only the stack examples in `docs/init-project.md` and the B002 entry in `docs/bugs.md`.
- Compared with `notes` `d2928ff`: the new `AGENTS.md` lines are notes' wording, with the template's shared files and "project" for "app"; the template-only lines are kept. `docs/direction.md` differs only by "project" for "app". `docs/WORKFLOW.md` differs only by the planned changes (`.claude/worktrees/` paths, the Permissions section, the `AGENT.md` row dropped for a `docs/bugs.md` row, the Template-only content section kept). `.claude/settings.json` has notes' git allow and deny lists.
- Missed: nothing. Unplanned: nothing.
- Fixed in review (its own commit `d36c3ae`): `Bash(uv run scripts/:*)` and `Bash(uv run --with pytest pytest scripts/:*)` matched only the prefix followed by a space, so `uv run scripts/task_worktree.py …` and single-file test runs still prompted; they now end in `*`. Cursor's allowlist matches plain prefixes, so the list in `docs/WORKFLOW.md` stays as is.
- Ticked at the user's request before the by-hand Verification run (`/build-plan 000`, then `/init-project` in a scratch clone), which is still waiting.
