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


# --- plan branches -----------------------------------------------------------


def plan_started(repo: Path) -> None:
    result = run(repo, "plan-start", "003")
    assert result.returncode == 0, result.stderr


def started_into(repo: Path, task: str, branch: str = "plan/003") -> Path:
    result = run(repo, "start", "003", task, "--into", branch)
    assert result.returncode == 0, result.stderr
    return repo / ".claude" / "worktrees" / f"003-{task}"


def test_plan_start_creates_branch_from_main(repo):
    result = run(repo, "plan-start", "docs/plans/003-x.md")
    assert result.returncode == 0, result.stderr
    assert git(repo, "rev-parse", "plan/003") == git(repo, "rev-parse", "main")
    assert git(repo, "branch", "--show-current") == "main"


def test_plan_start_twice_reuses_branch(repo):
    plan_started(repo)
    git(repo, "checkout", "-q", "plan/003")
    commit(repo, "p.txt", "p\n", "plan work")
    git(repo, "checkout", "-q", "main")
    result = run(repo, "plan-start", "003")
    assert result.returncode == 0
    assert "Reusing" in result.stdout
    assert git(repo, "log", "-1", "--format=%s", "plan/003") == "plan work"


def test_start_into_branches_from_plan_branch(repo):
    plan_started(repo)
    git(repo, "checkout", "-q", "plan/003")
    commit(repo, "p.txt", "p\n", "plan work")
    git(repo, "checkout", "-q", "main")
    wt = started_into(repo, "2")
    assert git(wt, "branch", "--show-current") == "task/003-2"
    assert (wt / "p.txt").exists()
    assert (wt / "setup-ran.txt").exists()


def test_start_into_missing_branch_fails(repo):
    result = run(repo, "start", "003", "2", "--into", "plan/003")
    assert result.returncode == 1
    assert "plan-start" in result.stderr
    assert not (repo / ".claude" / "worktrees").exists()


def test_start_into_task_branch_is_usage_error(repo):
    started(repo, "1")
    result = run(repo, "start", "003", "2", "--into", "task/003-1")
    assert result.returncode == 2
    assert "plan/003" in result.stderr
    assert not (repo / ".claude" / "worktrees" / "003-2").exists()


def test_start_into_other_plans_branch_is_usage_error(repo):
    git(repo, "branch", "plan/004")
    result = run(repo, "start", "003", "2", "--into", "plan/004")
    assert result.returncode == 2
    assert not (repo / ".claude" / "worktrees").exists()


def test_finish_into_task_branch_is_usage_error(repo):
    plan_started(repo)
    wt = started_into(repo, "2")
    commit(wt, "b.txt", "b\n", "task 2")
    git(repo, "branch", "task/003-9", "main")
    result = run(repo, "finish", "003", "2", "--into", "task/003-9")
    assert result.returncode == 2
    assert git(repo, "log", "-1", "--format=%s", "task/003-9") == "init"
    assert wt.exists()


def test_finish_into_moves_plan_branch_not_main(repo):
    plan_started(repo)
    wt = started_into(repo, "2")
    commit(wt, "b.txt", "b\n", "task 2")
    result = run(repo, "finish", "003", "2", "--into", "plan/003")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s", "plan/003") == "task 2"
    assert git(repo, "log", "-1", "--format=%s", "main") == "init"
    assert not (repo / "b.txt").exists()
    assert not wt.exists()
    assert git(repo, "branch", "--list", "task/003-2") == ""


def test_two_tasks_finish_into_same_plan_branch(repo):
    plan_started(repo)
    wt2 = started_into(repo, "2")
    wt3 = started_into(repo, "3")
    commit(wt2, "b.txt", "b\n", "task 2")
    commit(wt3, "c.txt", "c\n", "task 3")
    assert run(repo, "finish", "003", "2", "--into", "plan/003").returncode == 0
    first = run(repo, "finish", "003", "3", "--into", "plan/003")
    assert first.returncode == 3, first.stderr
    assert git(wt3, "log", "-2", "--format=%s").splitlines() == ["task 3", "task 2"]
    second = run(repo, "finish", "003", "3", "--into", "plan/003")
    assert second.returncode == 0, second.stderr
    log = git(repo, "log", "--format=%s", "plan/003").splitlines()
    assert log == ["task 3", "task 2", "init"]
    assert git(repo, "log", "-1", "--format=%s", "main") == "init"


def test_finish_into_plan_branch_checked_out_elsewhere_updates_that_checkout(
    repo, tmp_path
):
    plan_started(repo)
    other = tmp_path / "plan-wt"
    git(repo, "worktree", "add", "-q", str(other), "plan/003")
    wt = started_into(repo, "2")
    commit(wt, "b.txt", "b\n", "task 2")
    result = run(repo, "finish", "003", "2", "--into", "plan/003")
    assert result.returncode == 0, result.stderr
    assert (other / "b.txt").exists()
    assert git(other, "status", "--porcelain") == ""


def test_finish_into_conflict_aborts_rebase(repo):
    plan_started(repo)
    wt2 = started_into(repo, "2")
    wt3 = started_into(repo, "3")
    commit(wt2, "a.txt", "one\nTWO\nthree\n", "task 2")
    commit(wt3, "a.txt", "one\nTHREE\nthree\n", "task 3")
    assert run(repo, "finish", "003", "2", "--into", "plan/003").returncode == 0
    result = run(repo, "finish", "003", "3", "--into", "plan/003")
    assert result.returncode == 1
    assert "a.txt" in result.stderr
    assert git(wt3, "log", "-1", "--format=%s") == "task 3"
    assert git(repo, "log", "-1", "--format=%s", "plan/003") == "task 2"


def plan_with_task(repo: Path) -> None:
    plan_started(repo)
    wt = started_into(repo, "2")
    commit(wt, "b.txt", "b\n", "task 2")
    assert run(repo, "finish", "003", "2", "--into", "plan/003").returncode == 0


def test_plan_merge_fast_forwards_main_and_deletes_plan_branch(repo):
    plan_with_task(repo)
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "task 2"
    assert (repo / "b.txt").exists()
    assert git(repo, "branch", "--list", "plan/003") == ""
    assert not (repo / ".claude" / "worktrees" / "plan-003").exists()


def test_plan_merge_rebases_when_main_moved_then_merges(repo):
    plan_with_task(repo)
    commit(repo, "c.txt", "c\n", "other work")
    first = run(repo, "plan-merge", "003")
    assert first.returncode == 3, first.stderr
    wt = repo / ".claude" / "worktrees" / "plan-003"
    assert git(wt, "log", "-2", "--format=%s").splitlines() == [
        "task 2",
        "other work",
    ]
    assert (wt / "setup-ran.txt").exists()
    assert git(repo, "log", "-1", "--format=%s") == "other work"
    second = run(repo, "plan-merge", "003")
    assert second.returncode == 0, second.stderr
    log = git(repo, "log", "--format=%s").splitlines()
    assert log[:3] == ["task 2", "other work", "init"]
    assert not wt.exists()
    assert git(repo, "branch", "--list", "plan/003") == ""


def test_plan_merge_conflict_aborts_and_keeps_plan_branch(repo):
    plan_started(repo)
    wt = started_into(repo, "2")
    commit(wt, "a.txt", "one\nPLAN\nthree\n", "task 2")
    assert run(repo, "finish", "003", "2", "--into", "plan/003").returncode == 0
    commit(repo, "a.txt", "one\nMAIN\nthree\n", "other work")
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 1
    assert "a.txt" in result.stderr
    assert git(repo, "log", "-1", "--format=%s", "plan/003") == "task 2"
    assert git(repo, "log", "-1", "--format=%s") == "other work"


def test_plan_merge_without_plan_branch_fails(repo):
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 1
    assert "doesn't exist" in result.stderr


def test_plan_merge_without_plan_commits_fails(repo):
    plan_started(repo)
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 1
    assert "nothing to merge" in result.stderr
    assert git(repo, "branch", "--list", "plan/003") != ""


def test_plan_merge_refuses_plan_branch_checked_out_elsewhere(repo, tmp_path):
    plan_with_task(repo)
    other = tmp_path / "plan-wt"
    git(repo, "worktree", "add", "-q", str(other), "plan/003")
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 1
    assert "checked out" in result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "init"


def test_plan_merge_keeps_unrelated_dirty_files_in_main_checkout(repo):
    plan_with_task(repo)
    write(repo, "a.txt", "user edit\n")
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 0, result.stderr
    assert (repo / "a.txt").read_text() == "user edit\n"
    assert (repo / "b.txt").exists()


def test_finish_into_plan_branch_from_inside_keeps_then_cleans_up(repo):
    plan_started(repo)
    wt = started_into(repo, "2")
    commit(wt, "b.txt", "b\n", "task 2")
    inside = run(wt, "finish", "003", "2", "--into", "plan/003")
    assert inside.returncode == 0, inside.stderr
    assert git(repo, "log", "-1", "--format=%s", "plan/003") == "task 2"
    assert wt.exists()
    again = run(repo, "finish", "003", "2", "--into", "plan/003")
    assert again.returncode == 0, again.stderr
    assert "already merged" in again.stdout
    assert not wt.exists()
    assert git(repo, "branch", "--list", "task/003-2") == ""


# --- the plan checkout is not a task worktree (notes report 009, P1) ----------


def plan_checkout(repo: Path) -> Path:
    plan_started(repo)
    path = repo / ".claude" / "worktrees" / "plan-003"
    git(repo, "worktree", "add", "-q", str(path), "plan/003")
    return path


def test_start_inside_plan_checkout_refuses(repo):
    pc = plan_checkout(repo)
    result = run(pc, "start", "003", "2", "--into", "plan/003")
    assert result.returncode == 1
    assert "run start from the main checkout" in result.stderr
    assert not (repo / ".claude" / "worktrees" / "003-2").exists()
    assert git(repo, "branch", "--list", "task/003-2") == ""


def test_start_inside_plan_branch_checkout_elsewhere_refuses(repo, tmp_path):
    plan_started(repo)
    other = tmp_path / "plan-wt"
    git(repo, "worktree", "add", "-q", str(other), "plan/003")
    result = run(other, "start", "003", "2", "--into", "plan/003")
    assert result.returncode == 1
    assert "run start from the main checkout" in result.stderr


def test_finish_inside_plan_checkout_without_task_worktree_refuses(repo):
    pc = plan_checkout(repo)
    commit(pc, "p.txt", "p\n", "plan work")
    result = run(pc, "finish", "003", "2")
    assert result.returncode == 1
    assert "main checkout" in result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "init"


def test_plan_merge_from_inside_plan_checkout_refuses(repo):
    pc = plan_checkout(repo)
    commit(pc, "p.txt", "p\n", "plan work")
    result = run(pc, "plan-merge", "003")
    assert result.returncode == 1
    assert "main checkout" in result.stderr
    assert pc.exists()
    assert git(repo, "log", "-1", "--format=%s") == "init"


def test_plan_merge_removes_existing_plan_checkout(repo):
    pc = plan_checkout(repo)
    commit(pc, "p.txt", "p\n", "plan work")
    result = run(repo, "plan-merge", "003")
    assert result.returncode == 0, result.stderr
    assert git(repo, "log", "-1", "--format=%s") == "plan work"
    assert not pc.exists()
    assert git(repo, "branch", "--list", "plan/003") == ""


def test_plan_merge_again_cleans_up_after_failed_removal(repo):
    # B001: main was fast-forwarded but removing the plan checkout failed;
    # running plan-merge again must clean up, not say "nothing to merge".
    pc = plan_checkout(repo)
    commit(pc, "p.txt", "p\n", "plan work")
    git(repo, "worktree", "lock", str(pc))
    first = run(repo, "plan-merge", "003")
    assert first.returncode == 1
    assert git(repo, "log", "-1", "--format=%s") == "plan work"
    assert pc.exists()
    git(repo, "worktree", "unlock", str(pc))
    again = run(repo, "plan-merge", "003")
    assert again.returncode == 0, again.stderr
    assert "already merged" in again.stdout
    assert not pc.exists()
    assert git(repo, "branch", "--list", "plan/003") == ""
