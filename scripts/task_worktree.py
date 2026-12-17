# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Give a plan task its own git worktree, then merge it back into its branch.

Usage:
    uv run scripts/task_worktree.py start  <plan> <task-number> [--into BRANCH]
    uv run scripts/task_worktree.py finish <plan> <task-number> [--into BRANCH]
    uv run scripts/task_worktree.py plan-start <plan>
    uv run scripts/task_worktree.py plan-merge <plan>

<plan> is a plan path (docs/plans/003-x.md) or its number (003). BRANCH is the
branch the task builds on and merges into: `main` (the default) or that plan's
branch, e.g. `plan/003`; any other branch is a usage error (exit 2).

start:      creates `.claude/worktrees/NNN-N` on branch `task/NNN-N` from
            BRANCH and runs the setup commands in `.cursor/worktrees.json`
            there (with ROOT_WORKTREE_PATH set to the main checkout). If it
            already exists, it is reused. If run inside a worktree some tool
            already made (e.g. Cursor's), it does nothing: build there. Run
            inside the plan checkout (`.claude/worktrees/plan-NNN` or any
            checkout of a `plan/NNN` branch), it refuses: run it from the main
            checkout, so the task gets its own worktree. The folder is where
            Claude Code keeps its own worktrees, so a Claude Code agent can
            enter it with `EnterWorktree` without a prompt, or open it with
            `claude --worktree NNN-N`.
finish:     run after the task is committed. Rebases the task branch onto
            BRANCH if BRANCH has moved; then fast-forwards BRANCH (in the
            checkout that has it, else the ref itself) and removes the
            worktree and branch (only ones `start` made, and not while run
            from inside the worktree: then run `finish` again from the main
            checkout once you have left it, which only cleans up).
plan-start: creates branch `plan/NNN` from main, or reuses it if it exists.
plan-merge: puts `plan/NNN` on main. If main has moved, rebases `plan/NNN`
            onto it in `.claude/worktrees/plan-NNN` (made and set up if
            needed) and exits 3: re-run the checks there, then run
            `plan-merge` again from the main checkout. Otherwise fast-forwards
            main in the main checkout, then deletes `plan/NNN` and
            `.claude/worktrees/plan-NNN`. If main already has every commit
            of a `plan/NNN` that has moved (an earlier run merged but failed
            to clean up), it only cleans up.

Exit codes: 0 done, 1 failed (message on stderr; nothing half-done is left),
2 bad arguments, 3 rebased onto new commits: re-run the checks in the
worktree, then run the same command again.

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


def plan_checkout_path(root: Path, plan: str) -> Path:
    return root / WORKTREES_DIR / f"plan-{plan_number(plan)}"


def setup_commands(root: Path) -> list[str]:
    path = root / SETUP_FILE
    if not path.exists():
        return []
    config = json.loads(path.read_text(encoding="utf-8"))
    key = "setup-worktree-windows" if os.name == "nt" else "setup-worktree-unix"
    return config.get(key) or config.get("setup-worktree") or []


def plan_branch(plan: str) -> str:
    return f"plan/{plan_number(plan)}"


def branch_exists(cwd: Path, branch: str) -> bool:
    ref = f"refs/heads/{branch}"
    return git(cwd, "rev-parse", "--verify", "-q", ref, check=False).returncode == 0


def is_plan_checkout(root: Path, top: Path) -> bool:
    """Whether the worktree at top is a plan checkout (any plan's)."""
    folder = (root / WORKTREES_DIR).resolve()
    if top.resolve().parent == folder and top.name.startswith("plan-"):
        return True
    head = git(top, "symbolic-ref", "--short", "-q", "HEAD", check=False)
    return re.fullmatch(r"plan/\d+", head.stdout.strip()) is not None


def check_into(plan: str, into: str) -> None:
    """A task may only build on main or its own plan's branch."""
    allowed = (MAIN, plan_branch(plan))
    if into not in allowed:
        raise UsageError(f"--into must be {allowed[0]} or {allowed[1]}, not {into!r}")


def require_target(root: Path, into: str) -> None:
    """Check the branch a task builds on can be used."""
    if into == MAIN:
        if current_branch(root) != MAIN:
            raise TaskError(f"the main checkout {root} is not on {MAIN}")
    elif not branch_exists(root, into):
        raise TaskError(
            f"branch {into} doesn't exist; create it first (plan-start for plan/NNN)"
        )


def checkout_of(root: Path, branch: str) -> Path | None:
    """The worktree that has branch checked out, or None."""
    out = git(root, "worktree", "list", "--porcelain").stdout
    path = None
    for line in out.splitlines():
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree "))
        elif line == f"branch refs/heads/{branch}" and path is not None:
            return path
    return None


def add_worktree(root: Path, path: Path, branch: str, base: str) -> None:
    """Add a worktree on branch (made from base if new) and run the setup."""
    if branch_exists(root, branch):
        git(root, "worktree", "add", str(path), branch)
    else:
        git(root, "worktree", "add", "-b", branch, str(path), base)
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


def start(plan: str, task: int, cwd: Path, into: str = MAIN) -> int:
    check_into(plan, into)
    existing = linked_worktree(cwd)
    if existing is not None:
        if is_plan_checkout(main_checkout(cwd), existing):
            raise TaskError(
                f"{existing} is a plan checkout, not a task worktree; "
                "run start from the main checkout"
            )
        print(
            f"Already in worktree {existing} (branch {current_branch(existing)}). "
            "Build the task here."
        )
        return 0
    root = main_checkout(cwd)
    require_target(root, into)
    path, branch = task_names(root, plan, task)
    if path.exists():
        print(f"Reusing worktree {path} (branch {branch}).")
        print(f"Work there: cd {path}")
        return 0
    add_worktree(root, path, branch, into)
    print(f"Created worktree {path} on branch {branch} from {into}.")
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
        if is_plan_checkout(root, existing):
            raise TaskError(
                f"{existing} is a plan checkout, not a task worktree; "
                "run finish from the main checkout"
            )
        return existing, False
    raise TaskError(
        f"no worktree for this task: {path} doesn't exist and you're not in one"
    )


def fast_forward(root: Path, target: str, branch: str, base: str) -> str:
    """Fast-forward target to branch. Returns 'ok', 'moved' or raises.

    base is the commit of target that branch was checked against. If target is
    checked out somewhere, it is merged there (so that checkout's files
    follow); otherwise its ref is moved only if it still points at base.
    """
    checkout = checkout_of(root, target)
    if checkout is None:
        new = git(root, "rev-parse", branch).stdout.strip()
        ref = f"refs/heads/{target}"
        result = git(root, "update-ref", ref, new, base, check=False)
        return "ok" if result.returncode == 0 else "moved"
    for _ in range(LOCK_RETRIES):
        result = git(checkout, "merge", "--ff-only", "--quiet", branch, check=False)
        if result.returncode == 0:
            return "ok"
        if "index.lock" in result.stderr:
            time.sleep(LOCK_WAIT_SECONDS)
            continue
        if not is_ancestor(checkout, target, branch):
            return "moved"
        raise TaskError(
            f"couldn't fast-forward {target} in {checkout}:\n"
            f"{result.stderr.strip()}\n"
            "If uncommitted changes there are in the way, they belong to someone "
            "else: report this instead of discarding them."
        )
    raise TaskError(f"git's index lock in {checkout} stayed held; try again")


def is_ancestor(cwd: Path, ancestor: str, descendant: str) -> bool:
    result = git(cwd, "merge-base", "--is-ancestor", ancestor, descendant, check=False)
    return result.returncode == 0


def is_inside(cwd: Path, path: Path) -> bool:
    return cwd.resolve().is_relative_to(path.resolve())


def branch_moved(cwd: Path, branch: str) -> bool:
    """Whether branch has moved since it was created (committed or rebased)."""
    result = git(cwd, "reflog", "show", "--format=%H", branch, "--", check=False)
    return len(result.stdout.split()) > 1


def rebase_onto(path: Path, branch: str, onto: str) -> None:
    """Rebase the branch checked out at path onto onto, or raise on conflict."""
    result = git(path, "rebase", onto, check=False)
    if result.returncode != 0:
        conflicts = git(path, "diff", "--name-only", "--diff-filter=U").stdout
        git(path, "rebase", "--abort", check=False)
        raise TaskError(
            f"rebasing {branch} onto {onto} conflicts in:\n{conflicts.strip()}\n"
            "The rebase was aborted; the worktree is as it was. Report this: "
            "another task touched the same lines."
        )


def require_clean(path: Path, what: str) -> None:
    if git(path, "status", "--porcelain").stdout.strip():
        raise TaskError(
            f"{path} has uncommitted changes; commit the {what} or remove them first"
        )


def remove_worktree(root: Path, path: Path, branch: str) -> None:
    git(root, "worktree", "remove", str(path))
    # -D: the branch is merged into `into`, which need not be checked out.
    git(root, "branch", "-D", branch)
    print(f"Removed worktree {path} and branch {branch}.")


def finish(plan: str, task: int, cwd: Path, into: str = MAIN) -> int:
    check_into(plan, into)
    path, made_by_start = find_worktree(plan, task, cwd)
    inside = is_inside(cwd, path)
    root = main_checkout(path)
    require_target(root, into)
    branch = current_branch(path)
    require_clean(path, "task")
    ahead = int(git(path, "rev-list", "--count", f"{into}..{branch}").stdout)
    if ahead == 0:
        if made_by_start and not inside and branch_moved(root, branch):
            print(f"{branch} is already merged into {into}.")
            remove_worktree(root, path, branch)
            return 0
        raise TaskError(f"{branch} has no commits that {into} lacks; nothing to merge")

    base = git(root, "rev-parse", into).stdout.strip()
    if not is_ancestor(path, base, branch):
        rebase_onto(path, branch, base)
        print(
            f"Rebased {branch} onto new {into} commits. Re-run the task's checks "
            "in the worktree, then run finish again."
        )
        return EXIT_REBASED

    if fast_forward(root, into, branch, base) == "moved":
        print(f"{into} moved while merging. Run finish again to rebase.")
        return EXIT_REBASED
    head = git(root, "log", "-1", "--format=%h %s", into).stdout.strip()
    print(f"Merged {branch} into {into}: {head}")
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


def plan_start(plan: str, cwd: Path) -> int:
    root = main_checkout(cwd)
    branch = plan_branch(plan)
    if branch_exists(root, branch):
        print(f"Reusing branch {branch}.")
    else:
        git(root, "branch", branch, MAIN)
        print(f"Created branch {branch} from {MAIN}.")
    print(f"Build its tasks with: start {plan_number(plan)} <task> --into {branch}")
    return 0


def plan_merge(plan: str, cwd: Path) -> int:
    root = main_checkout(cwd)
    path = plan_checkout_path(root, plan)
    if is_inside(cwd, path):
        raise TaskError(
            f"you are inside the plan checkout {path}; leave it (Claude Code: "
            "ExitWorktree, keeping it), then run plan-merge from the main checkout"
        )
    if current_branch(root) != MAIN:
        raise TaskError(f"the main checkout {root} is not on {MAIN}")
    branch = plan_branch(plan)
    if not branch_exists(root, branch):
        raise TaskError(f"branch {branch} doesn't exist; nothing to merge")
    checkout = checkout_of(root, branch)
    if checkout is not None and checkout != path:
        raise TaskError(
            f"{branch} is checked out in {checkout}; switch that checkout to "
            "another branch first, so the merge can delete the plan branch"
        )
    if checkout is not None:
        require_clean(checkout, "plan's work")
    ahead = int(git(root, "rev-list", "--count", f"{MAIN}..{branch}").stdout)
    if ahead == 0:
        if branch_moved(root, branch):
            # An earlier plan-merge moved main but failed to clean up.
            print(f"{branch} is already merged into {MAIN}.")
            remove_plan(root, path, branch, checkout is not None)
            return 0
        raise TaskError(f"{branch} has no commits that {MAIN} lacks; nothing to merge")

    if not is_ancestor(root, MAIN, branch):
        if checkout is None:
            add_worktree(root, path, branch, MAIN)
            checkout = path
        rebase_onto(checkout, branch, MAIN)
        print(
            f"Rebased {branch} onto new {MAIN} commits. Re-run the checks in "
            f"{checkout}, then run plan-merge again from the main checkout."
        )
        return EXIT_REBASED

    base = git(root, "rev-parse", MAIN).stdout.strip()
    if fast_forward(root, MAIN, branch, base) == "moved":
        print(f"{MAIN} moved while merging. Run plan-merge again to rebase.")
        return EXIT_REBASED
    head = git(root, "log", "-1", "--format=%h %s", MAIN).stdout.strip()
    print(f"Merged {branch} into {MAIN}: {head}")
    remove_plan(root, path, branch, checkout is not None)
    return 0


def remove_plan(root: Path, path: Path, branch: str, has_checkout: bool) -> None:
    """Remove the plan checkout (if any) and the merged plan branch."""
    if has_checkout:
        git(root, "worktree", "remove", str(path))
        print(f"Removed worktree {path}.")
    git(root, "branch", "-d", branch)
    print(f"Deleted branch {branch}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("start", "finish"):
        sub = actions.add_parser(name)
        sub.add_argument("plan", help="plan path or number, e.g. 003")
        sub.add_argument("task", type=int, help="task number in the plan")
        sub.add_argument(
            "--into",
            default=MAIN,
            metavar="BRANCH",
            help=f"branch to build on and merge into (default {MAIN})",
        )
    for name in ("plan-start", "plan-merge"):
        sub = actions.add_parser(name)
        sub.add_argument("plan", help="plan path or number, e.g. 003")
    args = parser.parse_args(argv)
    cwd = Path.cwd()
    try:
        if args.action == "start":
            return start(args.plan, args.task, cwd, args.into)
        if args.action == "finish":
            return finish(args.plan, args.task, cwd, args.into)
        if args.action == "plan-start":
            return plan_start(args.plan, cwd)
        return plan_merge(args.plan, cwd)
    except TaskError as exc:
        print(f"task_worktree: error: {exc}", file=sys.stderr)
        return EXIT_USAGE if isinstance(exc, UsageError) else EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
