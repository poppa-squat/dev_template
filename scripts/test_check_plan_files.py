"""Tests for check_plan_files.py.

Run: uv run --with pytest pytest scripts/ -q
Each test builds a throwaway git repo, changes files, and runs the script.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "check_plan_files.py"

PLAN = """\
# Feature: test
## Tasks
- [ ] 1. Code | files: src/a.py, `src/b.py` | depends on: none | done when: `true`
- [x] 2. Tests | files: tests/* | depends on: none | done when: `true`
- [ ] 3. Docs dir | files: docs/guide/ | depends on: none | done when: `true`
- [ ] 4. Broken | depends on: none | done when: `true`
- [ ] 5. Integration | files: package.json | depends on: all | done when: `true`
"""

GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args], cwd=repo, env=GIT_ENV, check=True, capture_output=True
    )


def write(repo: Path, rel: str, text: str = "x\n") -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q", "-b", "main")
    write(tmp_path, "plan.md", PLAN)
    write(tmp_path, "src/a.py")
    write(tmp_path, "package.json", "{}\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def run(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "plan.md", *args],
        cwd=repo,
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )


def test_no_changes_passes(repo):
    assert run(repo, "1").returncode == 0


def test_in_scope_edit_and_new_file_pass(repo):
    write(repo, "src/a.py", "changed\n")
    write(repo, "src/b.py")  # untracked, backticked in plan
    assert run(repo, "1").returncode == 0


def test_out_of_scope_edit_fails(repo):
    write(repo, "src/a.py", "changed\n")
    write(repo, "package.json", '{"x": 1}\n')
    result = run(repo, "1")
    assert result.returncode == 1
    assert "package.json" in result.stderr
    assert "src/a.py" not in result.stderr


def test_untracked_out_of_scope_file_fails(repo):
    write(repo, "src/c.py")
    result = run(repo, "1")
    assert result.returncode == 1
    assert "src/c.py" in result.stderr


def test_deleted_file_counts_as_change(repo):
    (repo / "package.json").unlink()
    assert run(repo, "1").returncode == 1
    assert run(repo, "5").returncode == 0


def test_committed_changes_on_branch_are_checked(repo):
    git(repo, "checkout", "-q", "-b", "task-1")
    write(repo, "src/other.py")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "oops")
    assert run(repo, "1").returncode == 1


def test_glob_matches_nested_files(repo):
    write(repo, "tests/unit/test_a.py")
    assert run(repo, "2").returncode == 0


def test_directory_entry(repo):
    write(repo, "docs/guide/intro.md")
    assert run(repo, "3").returncode == 0
    write(repo, "docs/other.md")
    assert run(repo, "3").returncode == 1


def test_base_override_ignores_earlier_tasks_on_same_branch(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    write(repo, "src/a.py", "task 1\n")
    git(repo, "commit", "-qam", "task 1")
    write(repo, "tests/test_a.py")  # task 2, uncommitted
    assert run(repo, "2").returncode == 1  # vs main: also sees task 1's commit
    assert run(repo, "2", "--base", "HEAD").returncode == 0


def test_staged_ignores_unstaged_and_untracked(repo):
    write(repo, "src/a.py", "staged\n")
    git(repo, "add", "src/a.py")
    write(repo, "package.json", '{"unstaged": 1}\n')
    write(repo, "stray.txt")
    assert run(repo, "1", "--staged").returncode == 0
    git(repo, "add", "stray.txt")
    assert run(repo, "1", "--staged").returncode == 1


def test_missing_task_is_usage_error(repo):
    result = run(repo, "9")
    assert result.returncode == 2
    assert "not found" in result.stderr


def test_task_without_files_field_is_usage_error(repo):
    assert run(repo, "4").returncode == 2


def test_missing_plan_file_is_usage_error(repo):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "nope.md", "1"],
        cwd=repo,
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2


def test_runs_from_subdirectory(repo):
    write(repo, "src/a.py", "changed\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "../plan.md", "1"],
        cwd=repo / "src",
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def run_with_plan_arg(repo: Path, plan_arg: str, *args: str):
    return subprocess.run(
        [sys.executable, str(SCRIPT), plan_arg, *args],
        cwd=repo,
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )


def test_plan_given_by_number(repo):
    # B019: the recipes pass a plan number such as 008, not only a path.
    write(repo, "docs/plans/008-x.md", PLAN)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "plan")
    write(repo, "src/a.py", "changed\n")
    assert run_with_plan_arg(repo, "008", "1").returncode == 0
    assert run_with_plan_arg(repo, "8", "1").returncode == 0
    assert run_with_plan_arg(repo, "008", "5").returncode == 1


def test_plan_number_found_from_a_subfolder(repo):
    write(repo, "docs/plans/008-x.md", PLAN)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "plan")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "008", "1"],
        cwd=repo / "src",
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_unknown_or_ambiguous_plan_number_is_a_usage_error(repo):
    assert run_with_plan_arg(repo, "009", "1").returncode == 2
    write(repo, "docs/plans/008-a.md", PLAN)
    write(repo, "docs/plans/008-b.md", PLAN)
    result = run_with_plan_arg(repo, "008", "1")
    assert result.returncode == 2
    assert "more than one plan" in result.stderr
