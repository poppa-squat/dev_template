"""Tests for plan_status.py.

Run: uv run pytest scripts/test_plan_status.py
Unit tests parse the fixture plans in scripts/fixtures/plans/, never the
repo's real plans, which /init-project deletes or replaces. Every test reads
the shared-file settings from scripts/fixtures/plans/notes_config.json (set
through PROCESS_CONFIG), not from the repo's scripts/process_config.json,
which /init-project fills in; the custom-config tests use custom_config.json.
CLI tests run the script in a throwaway git repo.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import plan_status
import process_config
import pytest
from check_plan_files import PlanError

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "plan_status.py"
FIXTURES = HERE / "fixtures" / "plans"
NOTES_CONFIG = FIXTURES / "notes_config.json"
CUSTOM_CONFIG = FIXTURES / "custom_config.json"

GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


@pytest.fixture(autouse=True)
def notes_config(monkeypatch: pytest.MonkeyPatch) -> None:
    """Read shared-file settings from the fixture config, not the repo's."""
    monkeypatch.setenv(process_config.ENV_VAR, str(NOTES_CONFIG))


def fixture(name: str) -> plan_status.Plan:
    return plan_status.parse_plan(next(FIXTURES.glob(f"{name}-*.md")))


def states(plan: plan_status.Plan, committed: set[int] = frozenset()) -> dict:
    return plan_status.task_states(plan, set(committed))


# --- parsing and kind -------------------------------------------------------


def test_kind_defaults_to_build_and_reads_kind_line() -> None:
    assert fixture("102").kind == "build"  # no Kind: line
    assert fixture("101").kind == "build"
    assert fixture("103").kind == "fix"


def test_unknown_kind_is_an_error() -> None:
    with pytest.raises(PlanError, match="spike"):
        fixture("105")


def test_task_fields_are_parsed() -> None:
    plan = fixture("101")
    task = plan.tasks[4]
    assert task.number == 5
    assert task.is_integration
    assert task.files == ["pyproject.toml", "src/a.py"]
    assert task.depends_on == [2, 3, 4]
    assert plan.tasks[0].ticked and not plan.tasks[1].ticked


# --- states -----------------------------------------------------------------


def test_build_states_from_ticks() -> None:
    assert states(fixture("101")) == {
        1: "done",
        2: "ready",
        3: "ready",
        4: "waiting",
        5: "waiting",
    }


def test_commit_counts_as_done() -> None:
    assert states(fixture("101"), {3}) == {
        1: "done",
        2: "ready",
        3: "done",
        4: "ready",
        5: "waiting",
    }


def test_fix_plan_readies_only_the_first_open_fix() -> None:
    assert states(fixture("103")) == {1: "done", 2: "ready", 3: "waiting"}
    assert states(fixture("103"), {2}) == {1: "done", 2: "done", 3: "ready"}


def test_status_json_shape() -> None:
    result = plan_status.status(fixture("101"), set())
    assert result["kind"] == "build"
    assert result["ready"] == [2, 3]
    assert result["tasks"][1] == {
        "number": 2,
        "state": "ready",
        "depends_on": [1],
        "files": ["pkg/README.md", "docs/guide/"],
    }


def test_owners_lists_unfinished_tasks_covering_a_file() -> None:
    plan = fixture("101")
    # task 1 also lists src/a.py but is done
    assert plan_status.owners(plan, set(), "src/a.py") == [3, 5]
    assert plan_status.owners(plan, {3}, "src/a.py") == [5]
    assert plan_status.owners(plan, set(), "src/c/deep/x.py") == [4]
    assert plan_status.owners(plan, set(), "./docs/guide/a.md") == [2]
    assert plan_status.owners(plan, set(), "nowhere.py") == []


# --- lint -------------------------------------------------------------------


def test_good_plans_lint_clean() -> None:
    assert plan_status.lint(fixture("101")) == []
    assert plan_status.lint(fixture("103")) == []


def test_bad_build_plan_problems() -> None:
    problems = plan_status.lint(fixture("102"))
    text = "\n".join(problems)
    assert "task 1 has no `files:` field" in text
    assert "task 2: no `depends on:` field" in text
    assert "task 3: no `done when:` field" in text
    assert "task 4: depends on missing task 9" not in text  # task 9 exists
    assert "task 5: dependency 'first' is not a task number" in text
    assert "task 8: depends on itself" in text
    assert "task number 8 is used more than once" in text
    assert "task 9: no description of what to do" in text
    assert "tasks 6 and 7 could run at once but both list src/shared/*" in text
    assert "task 6: shared file uv.lock belongs in the Integration task" in text
    assert "task 7: shared file backend/README.md" in text


def test_missing_dependency_is_reported() -> None:
    plan = fixture("101")
    plan.tasks[1].depends_on = [42]
    assert "task 2: depends on missing task 42" in plan_status.lint(plan)


def test_dependent_tasks_may_share_files() -> None:
    # 3 and 5 share src/a.py, but 5 depends on 3 (and on 1 through 3)
    assert not plan_status.parallel_problems(fixture("101"))


def test_transitive_dependency_counts() -> None:
    plan = fixture("101")
    # task 4 depends on 3, which depends on 1: 4 never runs alongside 1
    plan.tasks[3].files = ["tests/test_a.py"]
    assert plan_status.parallel_problems(plan) == []


def test_dependency_cycle_is_reported() -> None:
    plan = fixture("101")
    plan.tasks[0].depends_on = [4]  # 1 -> 4 -> 3 -> 1
    problems = plan_status.lint(plan)
    assert "dependency cycle: task 1 -> 4 -> 3 -> 1" in problems
    assert sum("dependency cycle" in p for p in problems) == 1


def test_ancestors_are_complete_inside_a_cycle() -> None:
    plan = fixture("101")
    plan.tasks[0].depends_on = [3]  # 1 <-> 3
    before = plan_status.ancestors(plan)
    assert before[1] == {1, 3}
    assert before[3] == {1, 3}


def test_independent_tasks_sharing_a_glob_are_reported() -> None:
    plan = fixture("101")
    plan.tasks[1].files = ["src/c/x.py"]  # task 2 and task 4 (src/c/*) can overlap
    assert plan_status.parallel_problems(plan) == [
        "tasks 2 and 4 could run at once but both list src/c/x.py"
    ]
    plan.tasks[1].depends_on = [4]
    assert plan_status.parallel_problems(plan) == []


def test_top_readme_is_not_shared_but_folder_readmes_are() -> None:
    assert not plan_status.is_shared("README.md")
    assert plan_status.is_shared("backend/notes_app/README.md")
    assert plan_status.is_shared("backend/notes_app/__init__.py")
    assert plan_status.is_shared("tests/conftest.py")
    assert plan_status.is_shared(".cursor/worktrees.json")
    assert not plan_status.is_shared("frontend/package.json")


def test_fixture_files_are_not_shared() -> None:
    # B022: test fixtures copy a repo's layout; their README.md and
    # __init__.py files are data, not the repo's shared files.
    assert not plan_status.is_shared("scripts/fixtures/folder_docs/good/README.md")
    assert not plan_status.is_shared("scripts/fixtures/x/pkg/__init__.py")
    plan = fixture("101")
    plan.tasks[3].files = ["scripts/fixtures/x/*"]
    repo_files = ["scripts/fixtures/x/README.md", "scripts/fixtures/x/__init__.py"]
    assert plan_status.shared_problems(plan, repo_files) == []


def test_constraints_exception_allows_a_shared_file() -> None:
    # 101's task 2 lists pkg/README.md, named in Constraints
    assert plan_status.shared_problems(fixture("101")) == []


def test_glob_covering_an_existing_shared_file_is_reported() -> None:
    plan = fixture("101")
    plan.tasks[3].files = ["src/c/*"]
    repo_files = ["src/c/x.py", "src/c/README.md", "src/c/sub/__init__.py"]
    assert plan_status.shared_problems(plan, repo_files) == [
        "task 4: src/c/* covers shared file src/c/README.md; list it in the "
        "Integration task (or name the exception in Constraints)",
        "task 4: src/c/* covers shared file src/c/sub/__init__.py; list it in the "
        "Integration task (or name the exception in Constraints)",
    ]
    # the top README is not shared, and the Integration task may cover anything
    plan.tasks[3].files = ["*"]
    assert plan_status.shared_problems(plan, ["README.md", "a.py"]) == []
    plan.tasks[3].files = ["src/c/x.py"]
    plan.tasks[4].files = ["src/*"]
    assert plan_status.shared_problems(plan, repo_files) == []


def test_glob_exception_named_in_constraints() -> None:
    plan = fixture("101")
    plan.tasks[3].files = ["pkg/*"]
    # pkg/README.md is named in 101's Constraints
    assert plan_status.shared_problems(plan, ["pkg/README.md"]) == []


def test_entries_overlap() -> None:
    overlap = plan_status.entries_overlap
    assert overlap("src/a.py", "src/a.py")
    assert overlap("src/*", "src/x/y.py")
    assert overlap("docs/", "docs/a.md")
    assert overlap("src/*", "src/x/*")
    assert not overlap("scripts/fixtures/plans/*", "scripts/fixtures/folder_docs/*")
    assert not overlap("src/a.py", "src/b.py")


def test_fix_plan_lint() -> None:
    problems = plan_status.lint(fixture("104"))
    assert problems == [
        "task 1: fix plans run in order, drop `depends on:`",
        "task 2: no `done when:` field",
    ]


# --- custom config ----------------------------------------------------------


def test_custom_config_decides_what_is_shared() -> None:
    config = process_config.load(CUSTOM_CONFIG)
    assert plan_status.is_shared("web/package.json", config)
    assert plan_status.is_shared("config/app.yml", config)
    assert not plan_status.is_shared("other/app.yml", config)
    assert not plan_status.is_shared("uv.lock", config)  # not named in this config
    assert not plan_status.is_shared("testdata/pkg/package.json", config)
    assert not plan_status.is_shared("testdata/pkg/README.md", config)
    # folder READMEs stay shared whatever the config says
    assert plan_status.is_shared("web/README.md", config)
    # scripts/fixtures/ is not a not-shared prefix in this config
    assert plan_status.is_shared("scripts/fixtures/x/README.md", config)


def test_custom_config_changes_lint() -> None:
    plan = fixture("102")
    plan.tasks[6].files = ["backend/README.md", "web/package.json"]
    text = "\n".join(plan_status.lint(plan, [], process_config.load(CUSTOM_CONFIG)))
    assert "shared file uv.lock" not in text
    assert "task 7: shared file web/package.json belongs in the Integration" in text
    assert "task 7: shared file backend/README.md" in text


def test_config_defaults_to_process_config_env(monkeypatch: pytest.MonkeyPatch) -> None:
    assert plan_status.is_shared("uv.lock")  # notes_config.json, via the env var
    monkeypatch.setenv(process_config.ENV_VAR, str(CUSTOM_CONFIG))
    assert not plan_status.is_shared("uv.lock")
    assert plan_status.is_shared("package.json")


# --- CLI in a throwaway repo -------------------------------------------------


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=GIT_ENV,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "docs" / "plans").mkdir(parents=True)
    shutil.copy(FIXTURES / "101-good-build.md", root / "docs/plans/101-good-build.md")
    shutil.copy(FIXTURES / "102-bad-build.md", root / "docs/plans/102-bad-build.md")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**GIT_ENV, process_config.ENV_VAR: os.environ[process_config.ENV_VAR]}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )


def empty_commit(repo: Path, message: str) -> None:
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


def test_cli_status_by_number_and_path(repo: Path) -> None:
    by_number = run(repo, "101")
    assert by_number.returncode == 0, by_number.stderr
    assert json.loads(by_number.stdout)["ready"] == [2, 3]
    by_path = run(repo, "status", "docs/plans/101-good-build.md")
    assert json.loads(by_path.stdout)["ready"] == [2, 3]


def test_cli_reads_commits_on_head(repo: Path) -> None:
    empty_commit(repo, "Add feature b (plan 101 task 3).")
    empty_commit(repo, "Fix review notes (review of plan 101 task 2)")
    empty_commit(repo, "Something else (plan 102 task 2).")
    result = json.loads(run(repo, "101").stdout)
    assert result["ready"] == [2, 4]


def test_cli_prefers_plan_branch(repo: Path) -> None:
    git(repo, "branch", "plan/101")
    git(repo, "checkout", "-q", "plan/101")
    empty_commit(repo, "Add feature b (plan 101 task 3).")
    git(repo, "checkout", "-q", "main")
    result = json.loads(run(repo, "101").stdout)
    assert result["ready"] == [2, 4]
    on_main = json.loads(run(repo, "101", "--branch", "main").stdout)
    assert on_main["ready"] == [2, 3]


def test_cli_owners(repo: Path) -> None:
    result = run(repo, "owners", "101", "src/a.py")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [3, 5]


def test_cli_lint_exit_codes(repo: Path) -> None:
    good = run(repo, "lint", "101")
    assert good.returncode == 0
    assert "OK" in good.stdout
    bad = run(repo, "lint", "102")
    assert bad.returncode == 1
    assert "could run at once" in bad.stdout


def test_cli_missing_plan(repo: Path) -> None:
    result = run(repo, "999")
    assert result.returncode == 2
    assert "plan not found" in result.stderr


def test_cli_lint_uses_custom_config(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad = run(repo, "lint", "102")
    assert "shared file uv.lock" in bad.stdout
    monkeypatch.setenv(process_config.ENV_VAR, str(CUSTOM_CONFIG))
    custom = run(repo, "lint", "102")
    assert custom.returncode == 1
    assert "shared file uv.lock" not in custom.stdout
    assert "shared file backend/README.md" in custom.stdout


def test_cli_bad_config_is_an_error(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad_config = tmp_path / "bad.json"
    bad_config.write_text('{"shared_names": "uv.lock"}', encoding="utf-8")
    monkeypatch.setenv(process_config.ENV_VAR, str(bad_config))
    result = run(repo, "lint", "101")
    assert result.returncode == 2
    assert "shared_names" in result.stderr
