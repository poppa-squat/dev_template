# Set up a project from the template

The procedure any agent (Claude Code, Cursor) follows to set up a repo created
(or cloned) from the agent-workflow template. Shortcut in Claude Code and
Cursor: `/init-project [notes about the stack]`, e.g.
`/init-project Next.js + pnpm`.

You are setting up a project repo that was created from the agent-workflow
template. Follow these steps in order. **Never overwrite or delete a file
without first showing the change and getting a yes.** Notes from the user, if
any, are the arguments given to the command.

**Safe to re-run.** If this command already ran, skip steps whose work is done
(no `TEMPLATE-ONLY` markers, no files marked `TEMPLATE-ONLY-FILE`) and only
fill the `TODO(init)` placeholders that remain. A good time to re-run is after
the first real manifest (e.g. `package.json`, `pyproject.toml`) exists.

## 1. Confirm where you are
- Run `git remote -v` and `git log --oneline | head -5`. If this is the
  template repo itself (the user says so), stop.
- If `origin` points at the template (e.g. its name contains `template`), the
  repo was probably made with `git clone` rather than GitHub's "Use this
  template". Explain this, then offer one of these (show the commands, run
  only after a yes):
  - Keep the template's history, point at the new repo:
    `git remote set-url origin <new repo URL>`
  - Start with fresh history (one clean first commit):
    `rm -rf .git && git init -b main && git add -A && git commit -m "Initial commit from template" && git remote add origin <new repo URL>`
  - Or no remote for now: `git remote remove origin`.
  Ask for the new repo URL; don't guess it. Don't push.
- Check `git status`. If there are uncommitted changes, ask whether to continue.

## 2. Detect the stack (read-only)
Look for manifest and config files at the root and one level down:
`package.json` (+ `package-lock.json` / `pnpm-lock.yaml` / `yarn.lock` /
`bun.lockb`), `pyproject.toml` (+ `uv.lock` / `poetry.lock`),
`requirements.txt`, `Cargo.toml`, `go.mod`, `*.csproj` / `*.sln`, `pom.xml`,
`build.gradle*`, `Gemfile`, `composer.json`, `mix.exs`, `Makefile`,
`justfile`, `Dockerfile`, and CI files in `.github/workflows/`.
Read scripts in them (e.g. `package.json` `scripts`, Makefile targets) and any
lint/format config (`.eslintrc*`, `ruff.toml`, `.prettierrc*`, `rustfmt.toml`,
`.editorconfig`).

**If nothing is found (empty repo):** use the stack notes in the arguments
above if given (e.g. `/init-project Python, uv, pytest, ruff`). Otherwise ask
for: language, package manager, test runner, linter/formatter. Then propose
that stack's conventional commands (e.g. for Python + uv: `uv sync`,
`uv run pytest`, `uv run pytest path/to/test_x.py::test_name`,
`uv run ruff check . && uv run ruff format --check .`) and label them
**"proposed, no project files yet"**. Don't create manifests or app code.
For anything the user hasn't decided, leave `TODO(init)` and tell them to
re-run `/init-project` later.

## 3. Propose values, then ask
Show one short table and ask the user to confirm or correct it:
- Install, Build, Test, Run one test, Lint/format commands
- Code style bullets (3-6 lines: formatter, naming, import style, error handling)
- Worktree setup commands for `.cursor/worktrees.json`, run by both
  `scripts/task_worktree.py start` and Cursor (usually the install command; plus copying untracked local files such as
  `cp $ROOT_WORKTREE_PATH/.env .env` on Unix, with the equivalent for the
  Windows shell in `setup-worktree-windows`, only if those files exist)
- Shared files for this stack (manifests, lockfiles, registries, config) to
  name in the Parallel work section of `AGENTS.md`
- `.gitignore` entries for build output and caches (keep `.claude/worktrees/`)
- `scripts/process_config.json` values for the process scripts
  (`scripts/process_config.py` says what each key means):
  - shared files: `shared_names` (file names shared wherever they are, e.g.
    `.gitignore`, `package.json`, `__init__.py`) and `shared_paths`
    (repo-relative paths, e.g. a lockfile at the root; keep
    `.cursor/worktrees.json` and `.claude/settings.json`);
  - `source_suffixes`: suffixes of the stack's source files (e.g. `.py`, or
    `.ts`, `.tsx`);
  - top folders for path checks: `path_prefixes` (e.g. `src/`, `backend/`;
    keep `scripts/` and `docs/`) and `path_lookup_dirs` (folders a path in a
    doc may be relative to, e.g. `.` and `frontend`);
  - build output to skip: `skip_dirs` (folder names such as `dist`,
    `target`, `.venv`) and `skip_rel_dirs` (repo-relative folders; keep
    `.claude/worktrees` and `scripts/fixtures`).
  Keep the other keys as they are unless the user asks.
- The stack's commands for the `.claude/settings.json` allow list, so
  builders and reviewers can run them without a prompt: the Build, Test,
  Run one test and Lint/format commands (e.g. `Bash(uv run pytest:*)`,
  `Bash(pnpm test:*)`). Don't add the Install command or commands that add
  dependencies; those stay prompted.
- If the default branch isn't `main`, say that `scripts/task_worktree.py`
  assumes `main` and offer to rename the branch (don't do it without a yes)

Prefer commands that already exist in the repo over invented ones.

## 4. Apply (show each diff, ask before writing)
1. `AGENTS.md`: replace every `TODO(init)` with the confirmed values. Replace
   the generic shared-files examples with the stack's real ones. Delete the
   block between `<!-- TEMPLATE-ONLY:START -->` and `<!-- TEMPLATE-ONLY:END -->`
   (including the markers). Keep it under 100 lines.
2. `.cursor/worktrees.json`: fill `setup-worktree-unix`,
   `setup-worktree-windows`, and `setup-worktree` (lists of command strings).
   Leave a list empty rather than guess. It is JSON: no comments. Check it with
   `python -m json.tool .cursor/worktrees.json`.
3. `.gitignore`: append the confirmed entries (keep existing ones).
4. `README.md`: offer to replace it with a short project stub (project name,
   one-line description, the commands, link to `docs/WORKFLOW.md`). Template
   text lives between `TEMPLATE-ONLY` markers; remove it either way.
5. `scripts/process_config.json`: write the confirmed values. It is JSON: no
   comments; every value is a list of strings.
6. `.claude/settings.json`: add the confirmed stack commands to
   `permissions.allow`. Keep the existing allow and deny lists.
7. Keep `docs/direction.md`: it belongs to the user (where they want the
   project to go; `/new-plan` reads it). Don't fill it in; tell the user to
   write it, or offer to draft it from what they tell you.
8. Delete the template's own plans: every file in `docs/plans/` that contains
   `TEMPLATE-ONLY-FILE` (list them with `grep -l TEMPLATE-ONLY-FILE docs/plans/*.md`;
   this includes `000-example.md`). Keep `docs/plans/_template.md` and
   `docs/plans/_fix-template.md`.
9. Remove this command (`docs/init-project.md`,
   `.claude/commands/init-project.md` and `.cursor/commands/init-project.md`)
   only if the user asks (it is harmless to keep). Remove all three together,
   so the folder docs check still finds both wrappers or neither.

## 5. Verify
- `grep -rn "TODO(init)\|TEMPLATE-ONLY" AGENTS.md README.md .cursor/ docs/plans/` prints
  nothing (or only items the user chose to leave).
- `python -m json.tool .cursor/worktrees.json`,
  `python -m json.tool scripts/process_config.json` and
  `python -m json.tool .claude/settings.json` succeed.
- `uv run scripts/check_folder_docs.py` passes.
- `uv run --with pytest pytest scripts/ -q` passes (if `uv` is missing, tell the
  user the scripts also run with plain `python`, and the tests need pytest).
- `wc -l AGENTS.md` is under 100.

## 6. Finish
Show `git status` and a short list of what changed. Suggest a commit message
such as `Initialize project from template`, but don't commit unless asked.
