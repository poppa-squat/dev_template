---
description: Set up a repo created (or cloned) from this template; safe to re-run. Detects the stack and fills placeholders.
argument-hint: "[optional notes about the stack, e.g. 'Next.js + pnpm']"
---

You are setting up a project repo that was created from the agent-workflow
template. Follow these steps in order. **Never overwrite or delete a file
without first showing the change and getting a yes.** Notes from the user, if
any: $ARGUMENTS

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
5. Delete the template's own plans: every file in `docs/plans/` that contains
   `TEMPLATE-ONLY-FILE` (list them with `grep -l TEMPLATE-ONLY-FILE docs/plans/*.md`;
   this includes `000-example.md`). Keep `docs/plans/_template.md`.
6. Remove `.claude/commands/init-project.md` only if the user asks (it is
   harmless to keep).

## 5. Verify
- `grep -rn "TODO(init)\|TEMPLATE-ONLY" AGENTS.md README.md .cursor/ docs/plans/` prints
  nothing (or only items the user chose to leave).
- `python -m json.tool .cursor/worktrees.json` succeeds.
- `uv run --with pytest pytest scripts/ -q` passes (if `uv` is missing, tell the
  user the scripts also run with plain `python`, and the tests need pytest).
- `wc -l AGENTS.md` is under 100.

## 6. Finish
Show `git status` and a short list of what changed. Suggest a commit message
such as `Initialize project from template`, but don't commit unless asked.
