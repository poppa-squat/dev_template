# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Fail if the working tree changes files outside a plan task's `files:` list.

Usage:
    uv run scripts/check_plan_files.py <plan> <task-number> [--base REF] [--staged]

<plan> is a plan file, or its number such as `008` (`docs/plans/008-*.md`,
looked up from the repo root).

Changed files are:
    git diff --name-only <base>            (committed + uncommitted tracked changes)
  + git ls-files --others --exclude-standard (new untracked files)
With --staged, only staged changes are checked (for pre-commit hooks).

Entries in `files:` are repo-relative paths. Globs are allowed (`*` also
matches `/`, so `src/auth/*` covers nested files); an entry ending in `/`
covers everything under that directory.

Exit codes: 0 = all changes in scope, 1 = out-of-scope changes, 2 = usage or
plan parsing error.
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path


class PlanError(Exception):
    pass


def parse_task_files(plan_text: str, task: int) -> list[str]:
    """Return the `files:` entries of task number `task` in a plan."""
    line_re = re.compile(rf"^\s*[-*]\s*\[[ xX]\]\s*{task}\.\s")
    for line in plan_text.splitlines():
        if not line_re.match(line):
            continue
        for field in line.split("|"):
            name, sep, value = field.strip().partition(":")
            if sep and name.strip().lower() == "files":
                entries = [
                    e.strip().strip("`").strip().replace("\\", "/")
                    for e in value.split(",")
                ]
                entries = [e.removeprefix("./") for e in entries if e]
                if not entries:
                    raise PlanError(f"task {task} has an empty `files:` field")
                return entries
        raise PlanError(f"task {task} has no `files:` field")
    raise PlanError(f"task {task} not found in plan")


def resolve_plan(arg: str, root: Path) -> Path:
    """Turn a path or a plan number such as `008` into a plan file path."""
    path = Path(arg)
    if path.is_file():
        return path
    if arg.isdigit():
        found = sorted((root / "docs" / "plans").glob(f"{int(arg):03d}-*.md"))
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            raise PlanError(f"more than one plan numbered {arg}: {found}")
    raise PlanError(f"plan not found: {arg}")


def in_scope(path: str, entries: list[str]) -> bool:
    for entry in entries:
        if entry.endswith("/"):
            if path.startswith(entry):
                return True
        elif path == entry or fnmatch.fnmatchcase(path, entry):
            return True
    return False


def git(args: list[str], cwd: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise PlanError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return [line for line in result.stdout.splitlines() if line]


def repo_root() -> Path:
    return Path(git(["rev-parse", "--show-toplevel"], Path.cwd())[0])


def changed_files(base: str, staged: bool) -> list[str]:
    root = repo_root()
    if staged:
        files = git(["diff", "--cached", "--name-only", "--no-renames", base], root)
    else:
        files = git(["diff", "--name-only", "--no-renames", base], root)
        files += git(["ls-files", "--others", "--exclude-standard"], root)
    return sorted(set(files))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "plan", help="plan file or number, e.g. docs/plans/001-x.md or 001"
    )
    parser.add_argument("task", type=int, help="task number in the plan")
    parser.add_argument(
        "--base",
        default=None,
        help="git ref to diff against (default: main, or HEAD with --staged)",
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="check only staged changes (for pre-commit hooks)",
    )
    args = parser.parse_args(argv)
    base = args.base or ("HEAD" if args.staged else "main")

    try:
        plan = resolve_plan(args.plan, repo_root())
        entries = parse_task_files(plan.read_text(encoding="utf-8"), args.task)
        changed = changed_files(base, args.staged)
    except (OSError, PlanError) as exc:
        print(f"check_plan_files: error: {exc}", file=sys.stderr)
        return 2

    outside = [f for f in changed if not in_scope(f, entries)]
    if outside:
        print(
            f"check_plan_files: {len(outside)} file(s) changed outside task "
            f"{args.task}'s `files:` list (base: {base}):",
            file=sys.stderr,
        )
        for f in outside:
            print(f"  {f}", file=sys.stderr)
        return 1
    print(
        f"check_plan_files: OK, {len(changed)} changed file(s) all in task "
        f"{args.task}'s scope (base: {base})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
