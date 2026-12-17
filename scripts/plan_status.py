# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Report a plan's task states, and lint its task lines.

Usage:
    uv run scripts/plan_status.py [status] <plan> [--branch REF]
    uv run scripts/plan_status.py owners <plan> <file> [--branch REF]
    uv run scripts/plan_status.py lint <plan>

<plan> is a path or a plan number (`008` means `docs/plans/008-*.md`).

status prints JSON: the plan's kind (from its `Kind:` line; `build` when there
is none), each task's number, state, dependencies and `files:`, and the list
of ready tasks. A task is `done` when its checkbox is ticked or a commit on the
branch has a message line ending `(plan NNN task N).`; else `ready` when every
task it depends on is done; else `waiting`. The branch is `--branch`, or
`plan/NNN` when it exists, or `HEAD`. In a fix plan the fixes run in order, so
only the first unfinished fix is ready.

owners prints JSON: the unfinished tasks whose `files:` cover <file>.

lint prints one problem per line and checks that every task has its four
fields (what to do, `files:`, `depends on:`, `done when:`; a fix plan has no
`depends on:`), that dependencies name real tasks and form no cycle, that
no two tasks that could run at once share a file, and that shared files
(including every folder `README.md` below the top) sit only in the
Integration task, unless the Constraints section names the file as an
exception. A glob or folder entry counts when it covers a shared file that is
already in the repo. Which files are shared comes from
`scripts/process_config.json` (`shared_names`, `shared_paths`), read through
`process_config.py`; files under its `not_shared_prefixes` (by default
`scripts/fixtures/`, test data that copies a repo's layout) are never shared.

Exit codes: 0 = OK, 1 = lint problems, 2 = usage, plan, config or git error.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import process_config
from check_plan_files import PlanError, in_scope, parse_task_files, resolve_plan

TASK_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]\s*(\d+)\.\s(.*)$")
KIND_RE = re.compile(r"^Kind:\s*(\w+)\s*$", re.MULTILINE)
SECTION_RE = re.compile(r"^## (.+)$", re.MULTILINE)
COMMANDS = {"status", "owners", "lint"}


@dataclass
class Task:
    number: int
    ticked: bool
    what: str
    fields: dict[str, str] = field(default_factory=dict)
    files: list[str] = field(default_factory=list)
    depends_on: list[int] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def is_integration(self) -> bool:
        return self.what.lower().startswith("integration")


@dataclass
class Plan:
    path: Path
    number: str
    kind: str
    text: str
    tasks: list[Task]

    def section(self, name: str) -> str:
        """Return the body of the `## name` section, or '' if absent."""
        matches = list(SECTION_RE.finditer(self.text))
        for i, match in enumerate(matches):
            if match.group(1).strip().lower() == name.lower():
                end = matches[i + 1].start() if i + 1 < len(matches) else None
                return self.text[match.end() : end]
        return ""


def parse_plan(path: Path) -> Plan:
    text = path.read_text(encoding="utf-8")
    number_match = re.match(r"(\d+)-", path.name)
    if not number_match:
        raise PlanError(f"plan file name has no number: {path.name}")
    kind_match = KIND_RE.search(text)
    kind = kind_match.group(1).lower() if kind_match else "build"
    if kind not in {"build", "fix"}:
        raise PlanError(f"unknown plan kind {kind!r} (expected build or fix)")
    tasks = [
        parse_task(line, text) for line in text.splitlines() if TASK_RE.match(line)
    ]
    return Plan(path, number_match.group(1), kind, text, tasks)


def parse_task(line: str, plan_text: str) -> Task:
    match = TASK_RE.match(line)
    assert match
    ticked, number, rest = match.group(1) != " ", int(match.group(2)), match.group(3)
    parts = rest.split("|")
    task = Task(number=number, ticked=ticked, what=parts[0].strip())
    for part in parts[1:]:
        name, sep, value = part.strip().partition(":")
        if sep:
            task.fields[name.strip().lower()] = value.strip()
    try:
        task.files = parse_task_files(plan_text, number)
    except PlanError as exc:
        task.problems.append(str(exc))
    deps = task.fields.get("depends on", "")
    if deps and deps.lower() != "none":
        for dep in deps.split(","):
            dep = dep.strip()
            if dep.isdigit():
                task.depends_on.append(int(dep))
            else:
                task.problems.append(
                    f"task {number}: dependency {dep!r} is not a task number"
                )
    return task


def git_lines(args: list[str], cwd: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise PlanError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout.splitlines()


def default_branch(plan: Plan, cwd: Path) -> str:
    branch = f"plan/{plan.number}"
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    return branch if result.returncode == 0 else "HEAD"


def committed_tasks(plan: Plan, branch: str, cwd: Path) -> set[int]:
    """Task numbers with a commit on `branch` whose message ends `(plan NNN task N).`"""
    pattern = re.compile(rf"\(plan {re.escape(plan.number)} task (\d+)\)\.\s*$")
    found = set()
    for line in git_lines(["log", "--format=%B", branch, "--"], cwd):
        match = pattern.search(line)
        if match:
            found.add(int(match.group(1)))
    return found


def task_states(plan: Plan, committed: set[int]) -> dict[int, str]:
    done = {t.number for t in plan.tasks if t.ticked or t.number in committed}
    states: dict[int, str] = {}
    first_open_seen = False
    for task in plan.tasks:
        if task.number in done:
            states[task.number] = "done"
        elif plan.kind == "fix":
            states[task.number] = "waiting" if first_open_seen else "ready"
            first_open_seen = True
        elif all(dep in done for dep in task.depends_on):
            states[task.number] = "ready"
        else:
            states[task.number] = "waiting"
    return states


def status(plan: Plan, committed: set[int]) -> dict:
    states = task_states(plan, committed)
    return {
        "plan": str(plan.path),
        "kind": plan.kind,
        "tasks": [
            {
                "number": t.number,
                "state": states[t.number],
                "depends_on": t.depends_on,
                "files": t.files,
            }
            for t in plan.tasks
        ],
        "ready": [n for n, s in states.items() if s == "ready"],
    }


def owners(plan: Plan, committed: set[int], path: str) -> list[int]:
    states = task_states(plan, committed)
    path = path.replace("\\", "/").removeprefix("./")
    return [
        t.number
        for t in plan.tasks
        if states[t.number] != "done" and in_scope(path, t.files)
    ]


Config = dict[str, list[str]]


def is_shared(entry: str, config: Config | None = None) -> bool:
    """Whether `entry` is a shared file; `config` defaults to the process config."""
    if config is None:
        config = process_config.load()
    if entry.startswith(tuple(config["not_shared_prefixes"])):
        return False
    name = entry.rsplit("/", 1)[-1]
    if entry in config["shared_paths"] or name in config["shared_names"]:
        return True
    return name == "README.md" and "/" in entry


def literal_prefix(entry: str) -> str:
    """The part of an entry before its first glob character."""
    match = re.search(r"[*?\[]", entry)
    return entry[: match.start()] if match else entry


def entries_overlap(a: str, b: str) -> bool:
    if a == b or in_scope(a, [b]) or in_scope(b, [a]):
        return True
    a_glob = a.endswith("/") or literal_prefix(a) != a
    b_glob = b.endswith("/") or literal_prefix(b) != b
    if a_glob and b_glob:
        pa, pb = literal_prefix(a), literal_prefix(b)
        return pa.startswith(pb) or pb.startswith(pa)
    return False


def ancestors(plan: Plan) -> dict[int, set[int]]:
    """Every task each task depends on, directly or through other tasks.

    A task on a dependency cycle counts among its own ancestors.
    """
    direct = {t.number: set(t.depends_on) for t in plan.tasks}
    result: dict[int, set[int]] = {}
    for n in direct:
        found: set[int] = set()
        stack = list(direct[n])
        while stack:
            dep = stack.pop()
            if dep not in found:
                found.add(dep)
                stack.extend(direct.get(dep, ()))
        result[n] = found
    return result


def cycles(plan: Plan) -> list[list[int]]:
    """Dependency cycles, each as a path that starts and ends on the same task.

    Self-dependencies are left out; lint reports those on their own.
    """
    direct = {t.number: [d for d in t.depends_on if d != t.number] for t in plan.tasks}
    state: dict[int, str] = {}
    path: list[int] = []
    found: list[list[int]] = []

    def visit(n: int) -> None:
        state[n] = "open"
        path.append(n)
        for dep in direct.get(n, ()):
            if state.get(dep) == "open":
                found.append(path[path.index(dep) :] + [dep])
            elif dep in direct and dep not in state:
                visit(dep)
        path.pop()
        state[n] = "closed"

    for n in direct:
        if n not in state:
            visit(n)
    return found


def lint(
    plan: Plan, repo_files: list[str] | None = None, config: Config | None = None
) -> list[str]:
    """Problems with the plan's task lines; `repo_files` are the repo's files.

    `config` is the process config; it defaults to `process_config.load()`.
    """
    problems: list[str] = []
    numbers = [t.number for t in plan.tasks]
    if not plan.tasks:
        problems.append("plan has no task lines")
    for n in sorted({n for n in numbers if numbers.count(n) > 1}):
        problems.append(f"task number {n} is used more than once")
    known = set(numbers)
    for task in plan.tasks:
        problems += task.problems
        if not task.what:
            problems.append(f"task {task.number}: no description of what to do")
        if not task.fields.get("done when"):
            problems.append(f"task {task.number}: no `done when:` field")
        if plan.kind == "build":
            if "depends on" not in task.fields:
                problems.append(f"task {task.number}: no `depends on:` field")
            for dep in task.depends_on:
                if dep not in known:
                    problems.append(
                        f"task {task.number}: depends on missing task {dep}"
                    )
                elif dep == task.number:
                    problems.append(f"task {task.number}: depends on itself")
        elif "depends on" in task.fields:
            problems.append(
                f"task {task.number}: fix plans run in order, drop `depends on:`"
            )
    if plan.kind == "build":
        for cycle in cycles(plan):
            problems.append(
                "dependency cycle: task " + " -> ".join(str(n) for n in cycle)
            )
        problems += parallel_problems(plan)
        problems += shared_problems(plan, repo_files or [], config)
    return problems


def parallel_problems(plan: Plan) -> list[str]:
    problems = []
    before = ancestors(plan)
    for i, a in enumerate(plan.tasks):
        for b in plan.tasks[i + 1 :]:
            if a.number in before[b.number] or b.number in before[a.number]:
                continue
            shared = sorted(
                {fa for fa in a.files for fb in b.files if entries_overlap(fa, fb)}
            )
            for entry in shared:
                problems.append(
                    f"tasks {a.number} and {b.number} could run at once "
                    f"but both list {entry}"
                )
    return problems


def shared_problems(
    plan: Plan, repo_files: list[str] = (), config: Config | None = None
) -> list[str]:
    """Shared files listed outside the Integration task.

    An entry that is itself a shared file is reported, and so is a glob or
    folder entry that covers a shared file already in `repo_files`. A shared
    file a task would create under a glob can't be seen here.
    """
    problems = []
    if config is None:
        config = process_config.load()
    constraints = plan.section("Constraints")
    shared_in_repo = [f for f in repo_files if is_shared(f, config)]
    for task in plan.tasks:
        if task.is_integration:
            continue
        for entry in task.files:
            if is_shared(entry, config):
                if entry not in constraints:
                    problems.append(
                        f"task {task.number}: shared file {entry} belongs in the "
                        "Integration task (or name the exception in Constraints)"
                    )
                continue
            for path in shared_in_repo:
                if in_scope(path, [entry]) and path not in constraints:
                    problems.append(
                        f"task {task.number}: {entry} covers shared file {path}; "
                        "list it in the Integration task (or name the exception "
                        "in Constraints)"
                    )
    return problems


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in COMMANDS and not argv[0].startswith("-"):
        argv.insert(0, "status")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in sorted(COMMANDS):
        p = sub.add_parser(name)
        p.add_argument("plan", help="plan file, or its number such as 008")
        if name == "owners":
            p.add_argument("file", help="repo-relative path")
        if name != "lint":
            p.add_argument("--branch", default=None, help="branch to read commits from")
    args = parser.parse_args(argv)

    cwd = Path.cwd()
    try:
        root_lines = git_lines(["rev-parse", "--show-toplevel"], cwd)
        root = Path(root_lines[0]) if root_lines else cwd
    except PlanError:
        root = cwd
    try:
        plan = parse_plan(resolve_plan(args.plan, root))
        if args.command == "lint":
            try:
                repo_files = git_lines(["ls-files"], root)
            except PlanError:
                repo_files = []
            problems = lint(plan, repo_files)
            for problem in problems:
                print(f"{plan.path}: {problem}")
            if problems:
                return 1
            print(f"plan_status: OK, {len(plan.tasks)} task(s) in {plan.path}")
            return 0
        branch = args.branch or default_branch(plan, cwd)
        committed = committed_tasks(plan, branch, cwd)
    except (OSError, PlanError, process_config.ConfigError) as exc:
        print(f"plan_status: error: {exc}", file=sys.stderr)
        return 2
    if args.command == "owners":
        print(json.dumps(owners(plan, committed, args.file)))
    else:
        print(json.dumps(status(plan, committed), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
