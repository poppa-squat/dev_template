# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Fail when folder docs no longer match the files in the repo.

Usage:
    uv run scripts/check_folder_docs.py [--root DIR] [--config FILE]

DIR defaults to the repo this script lives in. FILE defaults to
`$PROCESS_CONFIG`, else `scripts/process_config.json` (see `process_config.py`);
the stack-specific values named below in backticks (`source_suffixes`,
`path_prefixes`, ...) are its keys. Each problem is printed as
`doc:line: message` (doc relative to DIR). Exit codes: 0 = no problems,
1 = problems found, 2 = usage error (including a bad config).

Checks:
1. In a source folder below the top that has a `README.md`, every non-test source
   file directly in it (a `source_suffixes` file; not `__init__.py`) is named
   in the README in backticks, and every file name the README gives in
   backticks exists (looked up from the folder, then as a path below).
2. In every `README.md` and `AGENTS.md`, each path exists. A path is a word
   inside backticks (commands included) that starts with one of
   `path_prefixes`. A `:line` or `::test` suffix is dropped. Words with `<`,
   `*` or `NNN`, and words that hold one of `skip_paths` (build outputs) as
   whole path parts, are skipped. A path is looked up from DIR, then from each of
   `path_lookup_dirs` below DIR.
3. Every command has a wrapper in both `.claude/commands/` and
   `.cursor/commands/`, and each wrapper names `docs/<name>.md`, which exists.
4. Every `CLAUDE.md` holds only `@AGENTS.md` and has an `AGENTS.md` beside it.
5. Every source folder with a `README.md` has an `AGENTS.md` that names
   `README.md`.

A source folder holds a source file, directly or in a subfolder. Checks 1 and
5 skip other folders, so a guide for readers such as `docs/reports/README.md`
needs no `AGENTS.md`.

Not checked: other Markdown files (plans, reports, recipes), the docs listed in
`unchecked_docs`, and whether a README's descriptions are true (review catches
that). Folders named in `skip_dirs` (installs, caches) are not searched
anywhere; the folders in `skip_rel_dirs` (worktrees, build output, data, this
check's own fixtures) are not searched at that one path only, so a source
folder that happens to be called `data` or `dist` is still checked (B021).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import process_config

# A backtick word ending in one of these, or in a source suffix, is read as a
# file name (check 1).
FILE_NAME_SUFFIXES = ("md", "sh", "json", "toml", "css", "html", "yml", "yaml")
FILE_NAME_SUFFIXES += ("py", "ts", "tsx", "js")
SKIP_WORD_MARKERS = ("<", "*", "NNN")
COMMAND_DIRS = (".claude/commands", ".cursor/commands")
CLAUDE_MD_TEXT = "@AGENTS.md"

CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Settings:
    """The stack-specific values the checks use, from the process config."""

    source_suffixes: tuple[str, ...]
    path_prefixes: tuple[str, ...]
    path_lookup_dirs: tuple[str, ...]
    skip_dirs: frozenset[str]
    skip_rel_dirs: frozenset[str]
    skip_paths: tuple[str, ...]
    unchecked_docs: frozenset[str]
    file_name_re: re.Pattern[str]

    @classmethod
    def from_config(cls, config: dict[str, list[str]]) -> Settings:
        suffixes = {s.lstrip(".") for s in config["source_suffixes"]}
        suffixes |= set(FILE_NAME_SUFFIXES)
        alternation = "|".join(re.escape(s) for s in sorted(suffixes))
        return cls(
            source_suffixes=tuple(config["source_suffixes"]),
            path_prefixes=tuple(config["path_prefixes"]),
            path_lookup_dirs=tuple(config["path_lookup_dirs"]),
            skip_dirs=frozenset(config["skip_dirs"]),
            skip_rel_dirs=frozenset(d.strip("/") for d in config["skip_rel_dirs"]),
            skip_paths=tuple(p.strip("/") for p in config["skip_paths"]),
            unchecked_docs=frozenset(config["unchecked_docs"]),
            file_name_re=re.compile(rf"^[\w.\-/]*[\w\-]\.({alternation})$"),
        )


def load_settings(path: str | os.PathLike[str] | None = None) -> Settings:
    """Read the process config (`path`, else `$PROCESS_CONFIG`, else default)."""
    return Settings.from_config(process_config.load(path))


@dataclass(frozen=True)
class Problem:
    doc: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.doc}:{self.line}: {self.message}"


def is_test_file(name: str) -> bool:
    """True for test files and test support, which READMEs need not list."""
    if name == "conftest.py":
        return True
    if name.endswith(".py"):
        return name.startswith("test_") or name.endswith("_test.py")
    return bool(re.search(r"\.(test|spec)\.\w+$", name))


def kept_dirs(s: Settings, root: Path, here: Path, dirnames: list[str]) -> list[str]:
    """Return the subfolders of `here` to search, sorted, without skipped ones."""
    base = here.relative_to(root).as_posix()
    return sorted(
        d
        for d in dirnames
        if d not in s.skip_dirs
        and (f"{base}/{d}" if base != "." else d) not in s.skip_rel_dirs
    )


def walk_docs(s: Settings, root: Path) -> list[Path]:
    """Return every README.md, AGENTS.md and CLAUDE.md under `root`, sorted."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        dirnames[:] = kept_dirs(s, root, here, dirnames)
        for name in ("README.md", "AGENTS.md", "CLAUDE.md"):
            if name in filenames and rel(root, here / name) not in s.unchecked_docs:
                found.append(here / name)
    return sorted(found)


def is_source_folder(s: Settings, root: Path, folder: Path) -> bool:
    """True when `folder` or a searched folder below it holds a source file."""
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = kept_dirs(s, root, Path(dirpath), dirnames)
        if any(name.endswith(s.source_suffixes) for name in filenames):
            return True
    return False


def code_words(text: str) -> list[tuple[int, str]]:
    """Return (line number, word) for each word inside backticks.

    Inline code spans and the lines of fenced code blocks both count.
    """
    words: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        spans = (
            [line] if in_fence else [m.group(2) for m in CODE_SPAN_RE.finditer(line)]
        )
        for span in spans:
            for word in span.split():
                words.append((number, word))
    return words


def clean_word(word: str) -> str | None:
    """Strip quotes, brackets and a `:line`/`::test` suffix; None to skip."""
    if any(marker in word for marker in SKIP_WORD_MARKERS):
        return None
    word = word.strip("\"'()[],;")
    word = word.split(":", 1)[0]
    word = word.rstrip(".")
    return word or None


def is_skipped_path(s: Settings, word: str) -> bool:
    """True when `word` is, starts with or holds one of `skip_paths` as whole parts."""
    padded = f"/{word.strip('/')}/"
    return any(f"/{skip}/" in padded for skip in s.skip_paths)


def path_exists(s: Settings, root: Path, word: str) -> bool:
    return any((root / base / word).exists() for base in (".", *s.path_lookup_dirs))


def rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def check_paths(s: Settings, root: Path, doc: Path) -> list[Problem]:
    """Check 2: every repo path a README.md or AGENTS.md names exists."""
    problems = []
    for number, raw in code_words(doc.read_text(encoding="utf-8")):
        word = clean_word(raw)
        if not word or not word.startswith(s.path_prefixes) or is_skipped_path(s, word):
            continue
        if not path_exists(s, root, word):
            problems.append(
                Problem(rel(root, doc), number, f"path {word} does not exist")
            )
    return problems


def check_readme_files(s: Settings, root: Path, readme: Path) -> list[Problem]:
    """Check 1: a folder README names its source files, and only real files."""
    folder = readme.parent
    doc = rel(root, readme)
    words = code_words(readme.read_text(encoding="utf-8"))
    problems = []
    named = set()
    for number, raw in words:
        word = clean_word(raw)
        if not word or not s.file_name_re.match(word):
            continue
        named.add(word.rsplit("/", 1)[-1])
        if word.startswith(s.path_prefixes) or is_skipped_path(s, word):
            continue  # check 2 looks these up from the root
        if not ((folder / word).exists() or path_exists(s, root, word)):
            problems.append(Problem(doc, number, f"file {word} does not exist"))
    sources = sorted(
        p.name
        for p in folder.iterdir()
        if p.is_file()
        and p.name.endswith(s.source_suffixes)
        and p.name != "__init__.py"
        and not is_test_file(p.name)
    )
    for name in sources:
        if name not in named:
            problems.append(Problem(doc, 1, f"source file {name} is not named"))
    return problems


def check_commands(root: Path) -> list[Problem]:
    """Check 3: each command has both wrappers, each naming its docs file."""
    problems = []
    wrappers = {
        d: {p.stem: p for p in sorted((root / d).glob("*.md"))} for d in COMMAND_DIRS
    }
    names = sorted(set().union(*(w.keys() for w in wrappers.values())))
    for name in names:
        target = f"docs/{name}.md"
        for d in COMMAND_DIRS:
            wrapper = wrappers[d].get(name)
            if wrapper is None:
                other = next(w[name] for w in wrappers.values() if name in w)
                problems.append(
                    Problem(
                        rel(root, other), 1, f"command {name} has no wrapper in {d}/"
                    )
                )
                continue
            if target not in wrapper.read_text(encoding="utf-8"):
                problems.append(
                    Problem(rel(root, wrapper), 1, f"wrapper does not name {target}")
                )
        if not (root / target).is_file():
            for d in COMMAND_DIRS:
                if name in wrappers[d]:
                    problems.append(
                        Problem(
                            rel(root, wrappers[d][name]), 1, f"{target} does not exist"
                        )
                    )
    return problems


def check_claude_md(root: Path, claude_md: Path) -> list[Problem]:
    """Check 4: a CLAUDE.md holds only `@AGENTS.md`, with AGENTS.md beside it."""
    doc = rel(root, claude_md)
    problems = []
    if claude_md.read_text(encoding="utf-8").strip() != CLAUDE_MD_TEXT:
        problems.append(Problem(doc, 1, f"CLAUDE.md must hold only {CLAUDE_MD_TEXT}"))
    if not (claude_md.parent / "AGENTS.md").is_file():
        problems.append(Problem(doc, 1, "no AGENTS.md beside this CLAUDE.md"))
    return problems


def check_readme_has_agents(root: Path, readme: Path) -> list[Problem]:
    """Check 5: a folder with a README.md has an AGENTS.md that names it."""
    agents = readme.parent / "AGENTS.md"
    doc = rel(root, readme)
    if not agents.is_file():
        return [Problem(doc, 1, "no AGENTS.md in this folder")]
    if "README.md" not in agents.read_text(encoding="utf-8"):
        return [Problem(rel(root, agents), 1, "AGENTS.md does not name README.md")]
    return []


def check(root: Path, settings: Settings | None = None) -> list[Problem]:
    """Return every folder docs problem under `root`.

    `settings` defaults to the process config (`$PROCESS_CONFIG`, else
    `scripts/process_config.json`).
    """
    s = settings if settings is not None else load_settings()
    root = root.resolve()
    problems: list[Problem] = []
    for doc in walk_docs(s, root):
        if doc.name == "CLAUDE.md":
            problems += check_claude_md(root, doc)
            continue
        problems += check_paths(s, root, doc)
        if doc.name == "README.md" and is_source_folder(s, root, doc.parent):
            problems += check_readme_has_agents(root, doc)
            if doc.parent != root:
                problems += check_readme_files(s, root, doc)
    problems += check_commands(root)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repo to check (default: the repo holding this script)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="process config (default: $PROCESS_CONFIG, else scripts/process_config.json)",
    )
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print(f"not a folder: {args.root}", file=sys.stderr)
        return 2
    try:
        settings = load_settings(args.config)
    except process_config.ConfigError as e:
        print(e, file=sys.stderr)
        return 2
    problems = check(args.root, settings)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
