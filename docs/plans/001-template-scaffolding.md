# Feature: template scaffolding

## Goal
Turn the skeleton template into the full workflow scaffolding: plan/decision
templates, a file-scope check script with tests, Claude Code commands
(`/init-project`, `/new-plan`, `/review-plan`), Cursor worktree config, and docs.

## Non-goals
- No application code.
- No stack-specific content outside placeholders that `/init-project` fills.
- No root `pyproject.toml` (it would make every project look like Python).

## Constraints
- Python tooling is stdlib-only, run with `uv run`; tests use pytest via `uv run --with pytest`.
- Must work on Linux and Windows (paths from git are `/`-separated).
- `AGENTS.md` stays under 100 lines; detail goes in `docs/WORKFLOW.md`.
- Built directly on `main` (owner's choice), so per-task scope checks use `--base HEAD`
  before committing, and the final review diffs against `c57e0a8`.

## Tasks
- [ ] 1. Write this plan | files: docs/plans/001-template-scaffolding.md | depends on: none | done when: `grep -q "Integration" docs/plans/001-template-scaffolding.md`
- [ ] 2. Plan + decision templates, example plan | files: docs/plans/_template.md, docs/plans/000-example.md, docs/decisions/_template.md, docs/decisions/.gitkeep | depends on: 1 | done when: `test -f docs/plans/000-example.md && test -f docs/decisions/_template.md && grep -q "Integration" docs/plans/_template.md`
- [ ] 3. Plan scope check script + tests | files: scripts/check_plan_files.py, scripts/test_check_plan_files.py | depends on: 1 | done when: `uv run --with pytest pytest scripts/ -q`
- [ ] 4. Optional pre-commit hook | files: scripts/hooks/pre-commit | depends on: 3 | done when: `uv run scripts/hooks/pre-commit`
- [ ] 5. Workflow doc | files: docs/WORKFLOW.md | depends on: 3, 4 | done when: `grep -q "check_plan_files.py" docs/WORKFLOW.md && grep -q "Known limits" docs/WORKFLOW.md`
- [ ] 6. `/init-project` command | files: .claude/commands/init-project.md | depends on: 2 | done when: `grep -q "worktrees.json" .claude/commands/init-project.md`
- [ ] 7. `/new-plan` command | files: .claude/commands/new-plan.md | depends on: 2 | done when: `grep -q "_template.md" .claude/commands/new-plan.md`
- [ ] 8. `/review-plan` command | files: .claude/commands/review-plan.md | depends on: 3 | done when: `grep -q "check_plan_files.py" .claude/commands/review-plan.md`
- [ ] 9. Integration | files: AGENTS.md, README.md, .cursor/worktrees.json, docs/plans/001-template-scaffolding.md | depends on: all | done when: `uv run --with pytest pytest scripts/ -q && python3 -m json.tool .cursor/worktrees.json && test $(wc -l < AGENTS.md) -lt 100`

## Review
<!-- Filled in by /review-plan: misses, unplanned extras, deviations. -->
