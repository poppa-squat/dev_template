# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Give a plan task its own git worktree, then merge it back into main.

Usage:
    uv run scripts/task_worktree.py start  <plan> <task-number>
    uv run scripts/task_worktree.py finish <plan> <task-number>

<plan> is a plan path (docs/plans/003-x.md) or its number (003).

start:  creates `.claude/worktrees/NNN-N` on branch `task/NNN-N` from main
        and runs the setup commands in `.cursor/worktrees.json` there (with
        ROOT_WORKTREE_PATH set to the main checkout). If it already exists,
        it is reused. If run inside a worktree some tool already made (e.g.
        Cursor's), it does nothing: build there. The folder is where Claude
        Code keeps its own worktrees, so a Claude Code agent can enter it
        with `EnterWorktree` without a prompt, or open it with
        `claude --worktree NNN-N`.
finish: run after the task is committed. Rebases the task branch onto main if
        main has moved; then fast-forwards main in the main checkout and
        removes the worktree and branch (only ones `start` made, and not
        while run from inside the worktree: then run `finish` again from the
        main checkout once you have left it, which only cleans up).

Exit codes: 0 done, 1 failed (message on stderr; nothing half-done is left),
2 bad arguments, 3 rebased onto new main commits: re-run the task's checks
in the worktree, then run `finish` again.

Several agents can run `finish` at once: the fast-forward is atomic, a loser
gets exit 3 or retries while git's index lock is held.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

MAIN = "main"
WORKTREES_DIR = ".claude/worktrees"
SETUP_FILE = Path(".cursor/worktrees.json")
LOCK_RETRIES = 20
LOCK_WAIT_SECONDS = 0.5

EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_REBASED = 3


class TaskError(Exception):
    pass


class UsageError(TaskError):
    pass


def git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        raise TaskError(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def plan_number(plan: str) -> str:
    """`003`, `docs/plans/003-x.md` -> `003`."""
    match = re.match(r"(\d+)", Path(plan).name)
    if not match:
        raise UsageError(f"can't find a plan number in {plan!r}")
    return match.group(1)


def main_checkout(cwd: Path) -> Path:
    common = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common.stdout.strip()).parent


def linked_worktree(cwd: Path) -> Path | None:
    """The top of the linked worktree containing cwd, or None in the main one."""
    out = git(
        cwd,
        "rev-parse",
        "--path-format=absolute",
        "--git-dir",
        "--git-common-dir",
        "--show-toplevel",
    )
    git_dir, common_dir, top = out.stdout.splitlines()
    return None if Path(git_dir) == Path(common_dir) else Path(top)


def current_branch(cwd: Path) -> str:
    result = git(cwd, "symbolic-ref", "--short", "-q", "HEAD", check=False)
    if result.returncode != 0:
        raise TaskError(f"{cwd} is not on a branch (detached HEAD)")
    return result.stdout.strip()


def task_names(root: Path, plan: str, task: int) -> tuple[Path, str]:
    key = f"{plan_number(plan)}-{task}"
    return root / WORKTREES_DIR / key, f"task/{key}"


def setup_commands(root: Path) -> list[str]:
    path = root / SETUP_FILE
    if not path.exists():
        return []
    config = json.loads(path.read_text(encoding="utf-8"))
    key = "setup-worktree-windows" if os.name == "nt" else "setup-worktree-unix"
    return config.get(key) or config.get("setup-worktree") or []


def start(plan: str, task: int, cwd: Path) -> int:
    existing = linked_worktree(cwd)
    if existing is not None:
        print(
            f"Already in worktree {existing} (branch {current_branch(existing)}). "
            "Build the task here."
        )
        return 0
    root = main_checkout(cwd)
    if current_branch(root) != MAIN:
        raise TaskError(f"the main checkout {root} is not on {MAIN}")
    path, branch = task_names(root, plan, task)
    if path.exists():
        print(f"Reusing worktree {path} (branch {branch}).")
        print(f"Work there: cd {path}")
        return 0
    if git(root, "rev-parse", "--verify", "-q", branch, check=False).returncode == 0:
        git(root, "worktree", "add", str(path), branch)
    else:
        git(root, "worktree", "add", "-b", branch, str(path), MAIN)
    env = {**os.environ, "ROOT_WORKTREE_PATH": str(root)}
    for command in setup_commands(root):
        print(f"setup: {command}", flush=True)
        result = subprocess.run(command, shell=True, cwd=path, env=env)
        if result.returncode != 0:
            raise TaskError(
                f"setup command failed ({result.returncode}): {command}\n"
                f"The worktree is kept at {path}; fix and re-run, or remove it with "
                f"`git worktree remove --force {path}`."
            )
    print(f"Created worktree {path} on branch {branch} from {MAIN}.")
    print(f"Work there: cd {path}")
    return 0


def find_worktree(plan: str, task: int, cwd: Path) -> tuple[Path, bool]:
    """Return the task's worktree and whether `start` made it."""
    root = main_checkout(cwd)
    path, _ = task_names(root, plan, task)
    if path.exists():
        return path, True
    existing = linked_worktree(cwd)
    if existing is not None:
        return existing, False
    raise TaskError(
        f"no worktree for this task: {path} doesn't exist and you're not in one"
    )


def fast_forward(root: Path, branch: str) -> str:
    """Fast-forward main to branch. Returns 'ok', 'moved' or raises."""
    for _ in range(LOCK_RETRIES):
        result = git(root, "merge", "--ff-only", "--quiet", branch, check=False)
        if result.returncode == 0:
            return "ok"
        if "index.lock" in result.stderr:
            time.sleep(LOCK_WAIT_SECONDS)
            continue
        if not is_ancestor(root, MAIN, branch):
            return "moved"
        raise TaskError(
            f"couldn't fast-forward {MAIN} in {root}:\n{result.stderr.strip()}\n"
            "If uncommitted changes there are in the way, they belong to someone "
            "else: report this instead of discarding them."
        )
    raise TaskError(f"git's index lock in {root} stayed held; try finish again")


def is_ancestor(cwd: Path, ancestor: str, descendant: str) -> bool:
    result = git(cwd, "merge-base", "--is-ancestor", ancestor, descendant, check=False)
    return result.returncode == 0


def is_inside(cwd: Path, path: Path) -> bool:
    return cwd.resolve().is_relative_to(path.resolve())


def branch_moved(cwd: Path, branch: str) -> bool:
    """Whether branch has moved since it was created (committed or rebased)."""
    result = git(cwd, "reflog", "show", "--format=%H", branch, "--", check=False)
    return len(result.stdout.split()) > 1


def remove_worktree(root: Path, path: Path, branch: str) -> None:
    git(root, "worktree", "remove", str(path))
    git(root, "branch", "-d", branch)
    print(f"Removed worktree {path} and branch {branch}.")


def finish(plan: str, task: int, cwd: Path) -> int:
    path, made_by_start = find_worktree(plan, task, cwd)
    inside = is_inside(cwd, path)
    root = main_checkout(path)
    if current_branch(root) != MAIN:
        raise TaskError(f"the main checkout {root} is not on {MAIN}")
    branch = current_branch(path)
    if git(path, "status", "--porcelain").stdout.strip():
        raise TaskError(
            f"{path} has uncommitted changes; commit the task or remove them first"
        )
    ahead = int(git(path, "rev-list", "--count", f"{MAIN}..{branch}").stdout)
    if ahead == 0:
        if made_by_start and not inside and branch_moved(root, branch):
            print(f"{branch} is already merged into {MAIN}.")
            remove_worktree(root, path, branch)
            return 0
        raise TaskError(f"{branch} has no commits that {MAIN} lacks; nothing to merge")

    if not is_ancestor(path, MAIN, branch):
        result = git(path, "rebase", MAIN, check=False)
        if result.returncode != 0:
            conflicts = git(path, "diff", "--name-only", "--diff-filter=U").stdout
            git(path, "rebase", "--abort", check=False)
            raise TaskError(
                f"rebasing {branch} onto {MAIN} conflicts in:\n{conflicts.strip()}\n"
                "The rebase was aborted; the worktree is as it was. Report this: "
                "another task touched the same lines."
            )
        print(
            f"Rebased {branch} onto new {MAIN} commits. Re-run the task's checks "
            "in the worktree, then run finish again."
        )
        return EXIT_REBASED

    if fast_forward(root, branch) == "moved":
        print(f"{MAIN} moved while merging. Run finish again to rebase.")
        return EXIT_REBASED
    head = git(root, "log", "-1", "--format=%h %s", MAIN).stdout.strip()
    print(f"Merged {branch} into {MAIN}: {head}")
    if made_by_start and not inside:
        remove_worktree(root, path, branch)
    elif made_by_start:
        print(
            f"Kept worktree {path} because you are inside it. Leave it (Claude "
            "Code: ExitWorktree, keeping it), then run finish again from the "
            "main checkout to remove it."
        )
    else:
        print(f"Left worktree {path} in place; the tool that made it cleans it up.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["start", "finish"])
    parser.add_argument("plan", help="plan path or number, e.g. 003")
    parser.add_argument("task", type=int, help="task number in the plan")
    args = parser.parse_args(argv)
    action = start if args.action == "start" else finish
    try:
        return action(args.plan, args.task, Path.cwd())
    except TaskError as exc:
        print(f"task_worktree: error: {exc}", file=sys.stderr)
        return EXIT_USAGE if isinstance(exc, UsageError) else EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
