# Bug log

Small fixes made without a plan. One entry per bug, newest first.
For anything that needs several tasks or touches shared files across features, write a plan in `docs/plans/` instead.

## How to log a fix
1. Copy the template below to the top of "Entries" and give it the next number (B001, B002, …).
2. Write a failing test that reproduces the bug before you fix it.
3. Fix it, run the checks (Test, Lint/format and Build in `AGENTS.md`), and commit the fix, its test and its entry together: `Fix B00N: <title>`.

A bug found while building a plan task gets its own bug commit and entry, not a place in the task's commit.
A bug found in review gets an entry too; say which review found it under **Symptom**.

## Template

### B000: <short title>
- **Date:** YYYY-MM-DD
- **Status:** fixed | open | won't fix
- **Commit:** <hash, filled in after commit or left as the commit message>
- **Area:** <the part of the project, e.g. backend / frontend / scripts>

**Symptom:** What went wrong, as the user saw it. Include the error or the steps to reproduce.

**Cause:** The root cause, with `file:line` references.

**Fix:** What changed, and why this fix rather than another.

**Test:** The regression test that failed before and passes now (`path::test_name`).

**Follow-ups:** Related bugs, decisions to record in `docs/decisions/`, or none.

## Entries

### B003: a source suffix without a dot makes unrelated files source files
- **Date:** 2026-12-17
- **Status:** fixed
- **Commit:** Fix B003: process_config.py rejects source_suffixes entries without a leading dot
- **Area:** scripts

**Symptom:** Found in the review of plan 005 task 5. With `source_suffixes: ["py"]` (a typo `/init-project` could write), `check_folder_docs.py` treated any file whose name ends in `py`, such as `happy`, as a source file, and demanded that its folder README name it. An empty entry made every file a source file.

**Cause:** `scripts/check_folder_docs.py` tests `name.endswith(source_suffixes)`, and `load` in `scripts/process_config.py` checked only that the value is a list of strings.

**Fix:** `load` raises `ConfigError` when a `source_suffixes` entry doesn't start with a dot or is only a dot. Checked at load time so every script that reads the config gets the same error, and `check_folder_docs.py` exits 2 with it.

**Test:** `scripts/test_process_config.py::test_source_suffix_without_dot_raises` and `::test_source_suffixes_with_dots_load`.

**Follow-ups:** none.

### B002: a short `skip_paths` entry hides unrelated missing paths
- **Date:** 2026-12-17
- **Status:** fixed
- **Commit:** Fix B002: skip_paths in check_folder_docs.py match whole path parts, not any text after a slash
- **Area:** scripts

**Symptom:** Found in the review of plan 005 task 5. With `skip_paths: ["dist"]` in `scripts/process_config.json`, a missing `docs/distribution.md` named in an `AGENTS.md` was skipped without a message, because the check matched `/dist` anywhere in the word.

**Cause:** `is_skipped_path` in `scripts/check_folder_docs.py` tested `f"/{skip}" in word`, copied from `notes`, where the entries were long (`frontend/dist`, `node_modules`) and the slip never showed. Now `/init-project` fills the list in, often with short names like `dist`, `build` or `target`.

**Fix:** A word is skipped only when an entry appears in it as whole path parts (`/word/` contains `/entry/`), which still covers `dist`, `dist/x` and `frontend/dist/x`.

**Test:** `scripts/test_check_folder_docs.py::test_skip_paths_match_whole_path_parts` (and `test_skipped_words` still passes).

**Follow-ups:** Port to `notes`, which has the same code.

### B001: `plan-merge` can't finish after it merged but failed to clean up
- **Date:** 2026-12-17
- **Status:** fixed
- **Commit:** Fix B001: plan-merge cleans up after a run that merged but failed to remove the plan checkout
- **Area:** scripts

**Symptom:** Found in the review of plan 005 task 2. If `plan-merge` fast-forwarded `main` but then failed to remove `.claude/worktrees/plan-NNN` (e.g. the worktree was locked), it exited 1, and every later run said "plan/NNN has no commits that main lacks; nothing to merge". The branch and checkout stayed behind, against the script's "nothing half-done is left".

**Cause:** `plan_merge` in `scripts/task_worktree.py` treated "nothing ahead of main" only as an error. `finish` already handles this case for task branches through `branch_moved`; `plan_merge` (ported from `notes`) didn't.

**Fix:** When `plan/NNN` has nothing that `main` lacks but has moved since `plan-start` made it, `plan-merge` says it is already merged and only removes the plan checkout and branch (shared `remove_plan` helper). A branch that never moved still fails with "nothing to merge", as before.

**Test:** `scripts/test_task_worktree.py::test_plan_merge_again_cleans_up_after_failed_removal` (and `test_plan_merge_without_plan_commits_fails` still passes).

**Follow-ups:** Port to `notes`, which has the same code.

