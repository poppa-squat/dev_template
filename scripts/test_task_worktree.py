"""Tests for task_worktree.py.

Run: uv run --with pytest pytest scripts/ -q
Each test builds a throwaway git repo and runs the script in it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "task_worktree.py"

GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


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


def write(repo: Path, rel: str, text: str = "x\n") -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(repo: Path, rel: str, text: str, message: str) -> None:
    write(repo, rel, text)
    git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    setup = ['echo "$ROOT_WORKTREE_PATH" > setup-ran.txt']
    write(root, ".cursor/worktrees.json", json.dumps({"setup-worktree": setup}))
    write(root, ".gitignore", ".claude/worktrees/\nsetup-ran.txt\n")
    write(root, "a.txt", "one\ntwo\nthree\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd,
        env=GIT_ENV,
        capture_output=True,
        text=True,
    )


def started(repo: Path, task: str = "2") -> Path:
    result = run(repo, "start", "docs/plans/003-x.md", task)
    assert result.returncode == 0, result.stderr
    return repo / ".claude" / "worktrees" / f"003-{task}"


def test_start_makes_worktree_branch_and_runs_setup(repo):
    wt = started(repo)
    assert git(wt, "branch", "--show-current") == "task/003-2"
    assert (wt / "setup-ran.txt").read_text().strip() == str(repo)


def test_start_twice_reuses_worktree(repo):
    wt = started(repo)
    write(wt, "work.txt")
    result = run(repo, "start", "003", "2")
    assert result.returncode == 0
    assert "Reusing" in result.stdout
    assert (wt / "work.txt").exists()


def test_start_inside_another_worktree_does_nothing(repo, tmp_path):
    other = tmp_path / "cursor-wt"
    git(repo, "worktree", "add", "-q", "-b", "cursor/x", str(other))
    result = run(other, "start", "003", "2")
    assert result.returncode == 0
    assert "Already in worktree" in result.stdout
    assert not (repo / ".claude" / "worktrees").exists()


def test_bad_plan_is_usage_error(repo):
    assert run(repo, "start", "plans/x.md", "2").returncode == 2


def test_finish_fast_forwards_main_and_cleans_up(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "task 2"
    assert (repo / "b.txt").exists()
    assert not wt.exists()
    assert git(repo, "branch", "--list", "task/003-2") == ""


def test_finish_rebases_when_main_moved_then_merges(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    commit(repo, "c.txt", "c\n", "other task")
    first = run(repo, "finish", "003", "2")
    assert first.returncode == 3, first.stderr
    assert wt.exists()
    assert git(repo, "log", "-1", "--format=%s") == "other task"
    second = run(repo, "finish", "003", "2")
    assert second.returncode == 0, second.stderr
    log = git(repo, "log", "--format=%s").splitlines()
    assert log[:2] == ["task 2", "other task"]


def test_finish_conflict_aborts_rebase_and_keeps_worktree(repo):
    wt = started(repo)
    commit(wt, "a.txt", "one\nTASK\nthree\n", "task 2")
    commit(repo, "a.txt", "one\nMAIN\nthree\n", "other task")
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 1
    assert "a.txt" in result.stderr
    assert git(wt, "log", "-1", "--format=%s") == "task 2"
    assert git(wt, "status", "--porcelain") == ""


def test_finish_refuses_uncommitted_work(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    write(wt, "stray.txt")
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 1
    assert "uncommitted" in result.stderr


def test_finish_refuses_branch_without_commits(repo):
    started(repo)
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 1
    assert "nothing to merge" in result.stderr


def test_finish_keeps_unrelated_dirty_files_in_main_checkout(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    write(repo, "a.txt", "user edit\n")
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 0, result.stderr
    assert (repo / "a.txt").read_text() == "user edit\n"
    assert (repo / "b.txt").exists()


def test_finish_stops_when_dirty_file_in_main_checkout_overlaps(repo):
    wt = started(repo)
    commit(wt, "a.txt", "task\n", "task 2")
    write(repo, "a.txt", "user edit\n")
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 1
    assert (repo / "a.txt").read_text() == "user edit\n"
    assert git(repo, "log", "-1", "--format=%s") == "init"
    assert wt.exists()


def test_finish_from_inside_foreign_worktree_leaves_it(repo, tmp_path):
    other = tmp_path / "cursor-wt"
    git(repo, "worktree", "add", "-q", "-b", "cursor/x", str(other))
    commit(other, "b.txt", "b\n", "task 2")
    result = run(other, "finish", "003", "2")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "task 2"
    assert other.exists()


def test_finish_from_inside_its_worktree_merges_and_keeps_it(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    result = run(wt, "finish", "003", "2")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "task 2"
    assert wt.exists()
    assert "Kept worktree" in result.stdout


def test_finish_again_from_main_checkout_cleans_up_merged_worktree(repo):
    wt = started(repo)
    commit(wt, "b.txt", "b\n", "task 2")
    assert run(wt, "finish", "003", "2").returncode == 0
    result = run(repo, "finish", "003", "2")
    assert result.returncode == 0, result.stderr
    assert "already merged" in result.stdout
    assert not wt.exists()
    assert git(repo, "branch", "--list", "task/003-2") == ""
    assert git(repo, "log", "-1", "--format=%s") == "task 2"
