"""Tests for check_folder_docs.py.

Run: uv run --with pytest pytest scripts/test_check_folder_docs.py -q
Each test copies the fixture repo in scripts/fixtures/folder_docs/good/ (which
passes every check) to a temp folder, breaks one thing, and runs the check.
Test files are written by the tests, not kept in the fixture, so
`pytest scripts` never collects them.

The tests ported from notes run with `fixtures/folder_docs/notes_config.json`,
the notes stack's values (backend/frontend, `.py`/`.ts`/`.tsx`). The tests
under "Other configs" check that the stack values really come from the config:
the template defaults, a made-up Rust stack, and the command line.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_folder_docs
import process_config

SCRIPT = HERE / "check_folder_docs.py"
GOOD = HERE / "fixtures" / "folder_docs" / "good"
NOTES_CONFIG = HERE / "fixtures" / "folder_docs" / "notes_config.json"
NOTES = check_folder_docs.load_settings(NOTES_CONFIG)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    shutil.copytree(GOOD, root)
    return root


def problems(root: Path, settings: check_folder_docs.Settings = NOTES) -> list[str]:
    return [str(p) for p in check_folder_docs.check(root, settings)]


def append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def test_good_fixture_passes(repo: Path) -> None:
    assert problems(repo) == []


# Check 1: a folder README names its source files, and only real files.


def test_source_file_not_named_in_readme(repo: Path) -> None:
    (repo / "backend/app/extra.py").write_text('"""Extra."""\n')
    assert problems(repo) == [
        "backend/app/README.md:1: source file extra.py is not named"
    ]


def test_ts_and_tsx_files_must_be_named(repo: Path) -> None:
    views = repo / "frontend/src/views"
    shutil.copy(repo / "backend/app/AGENTS.md", views / "AGENTS.md")
    (views / "README.md").write_text("# views\n\nNothing named yet.\n")
    (views / "format.ts").write_text("export const f = 1;\n")
    assert problems(repo) == [
        "frontend/src/views/README.md:1: source file Home.tsx is not named",
        "frontend/src/views/README.md:1: source file format.ts is not named",
    ]


def test_test_files_init_and_other_suffixes_need_not_be_named(repo: Path) -> None:
    app = repo / "backend/app"
    for name in ("test_core.py", "core_test.py", "conftest.py", "notes.txt"):
        (app / name).write_text("")
    views = repo / "frontend/src/views"
    shutil.copy(app / "AGENTS.md", views / "AGENTS.md")
    (views / "README.md").write_text("# views\n\n`Home.tsx` is the page.\n")
    for name in ("Home.test.tsx", "util.spec.ts"):
        (views / name).write_text("")
    assert problems(repo) == []


def test_files_in_subfolders_need_not_be_named(repo: Path) -> None:
    (repo / "backend/app/sub").mkdir()
    (repo / "backend/app/sub/deep.py").write_text("")
    assert problems(repo) == []


def test_named_file_that_does_not_exist(repo: Path) -> None:
    append(repo / "backend/app/README.md", "\nOld: `gone.py` and `old/notes.md`.\n")
    assert problems(repo) == [
        "backend/app/README.md:12: file gone.py does not exist",
        "backend/app/README.md:12: file old/notes.md does not exist",
    ]


def test_top_readme_need_not_name_top_files(repo: Path) -> None:
    (repo / "setup_thing.py").write_text("")
    assert problems(repo) == []


def test_readme_names_a_file_by_a_path_below_its_folder(repo: Path) -> None:
    (repo / "backend/app/sub").mkdir()
    (repo / "backend/app/sub/deep.py").write_text("")
    append(repo / "backend/app/README.md", "\nSee `sub/deep.py`.\n")
    assert problems(repo) == []


# Check 2: paths in any README.md or AGENTS.md exist.


def test_missing_path_in_agents_md(repo: Path) -> None:
    append(
        repo / "AGENTS.md",
        "Old: `npm --prefix frontend test -- --run src/pages/Capture`\n",
    )
    assert problems(repo) == ["AGENTS.md:4: path src/pages/Capture does not exist"]


@pytest.mark.parametrize(
    "prefix", ["backend/", "frontend/", "agent/", "scripts/", "tests/", "docs/", "src/"]
)
def test_every_prefix_is_checked(repo: Path, prefix: str) -> None:
    append(repo / "README.md", f"`{prefix}missing.py`\n")
    assert problems(repo) == [f"README.md:5: path {prefix}missing.py does not exist"]


def test_line_and_test_suffixes_are_dropped(repo: Path) -> None:
    append(
        repo / "AGENTS.md", "`backend/app/gone.py:12` `tests/test_gone.py::test_a`\n"
    )
    assert problems(repo) == [
        "AGENTS.md:4: path backend/app/gone.py does not exist",
        "AGENTS.md:4: path tests/test_gone.py does not exist",
    ]


@pytest.mark.parametrize(
    "word",
    [
        "docs/plans/<plan>.md",
        "docs/plans/NNN-name.md",
        "backend/*/gone.py",
        "frontend/dist/index.html",
        "frontend/node_modules/x",
        "node_modules/x",
    ],
)
def test_skipped_words(repo: Path, word: str) -> None:
    append(repo / "AGENTS.md", f"`{word}`\n")
    assert problems(repo) == []


def test_path_found_under_frontend(repo: Path) -> None:
    append(repo / "AGENTS.md", "`src/views/Home.tsx` `src/views/Gone.tsx`\n")
    assert problems(repo) == ["AGENTS.md:4: path src/views/Gone.tsx does not exist"]


def test_folder_paths_are_checked(repo: Path) -> None:
    append(repo / "AGENTS.md", "`backend/app/` `backend/gone/`\n")
    assert problems(repo) == ["AGENTS.md:4: path backend/gone/ does not exist"]


def test_words_outside_backticks_are_not_paths(repo: Path) -> None:
    append(repo / "AGENTS.md", "backend/gone.py is mentioned in prose.\n")
    assert problems(repo) == []


def test_fenced_code_blocks_are_checked(repo: Path) -> None:
    append(repo / "README.md", "\n```sh\nuv run scripts/gone.py\n```\n")
    assert problems(repo) == ["README.md:7: path scripts/gone.py does not exist"]


def test_folder_agents_md_paths_are_checked(repo: Path) -> None:
    append(repo / "backend/app/AGENTS.md", "- Checked in `tests/test_gone.py`.\n")
    assert problems(repo) == [
        "backend/app/AGENTS.md:4: path tests/test_gone.py does not exist"
    ]


def test_other_markdown_is_not_checked(repo: Path) -> None:
    (repo / "docs/bugs.md").write_text("`backend/gone.py`\n")
    (repo / "backend/app/NOTES.md").write_text("`backend/gone.py`\n")
    assert problems(repo) == []


def test_unchecked_docs_are_skipped(repo: Path) -> None:
    # `unchecked_docs` names docs/bugs.md in the notes config; a README or
    # AGENTS.md at that kind of path is skipped too.
    (repo / "docs/bugs").mkdir()
    (repo / "docs/bugs/README.md").write_text("`backend/gone.py`\n")
    assert problems(repo) == [
        "docs/bugs/README.md:1: path backend/gone.py does not exist"
    ]
    config = json.loads(NOTES_CONFIG.read_text(encoding="utf-8"))
    config["unchecked_docs"] = ["docs/bugs/README.md"]
    assert problems(repo, check_folder_docs.Settings.from_config(config)) == []


def test_skipped_folders_are_not_searched(repo: Path) -> None:
    for folder in (
        "node_modules/pkg",
        ".worktrees/1-1",
        "scripts/fixtures/x",
        "data/files",
        "frontend/dist/assets",
    ):
        (repo / folder).mkdir(parents=True)
        (repo / folder / "README.md").write_text("`backend/gone.py`\n")
    assert problems(repo) == []


@pytest.mark.parametrize("name", ["data", "build", "dist"])
def test_source_folders_named_like_build_output_are_searched(
    repo: Path, name: str
) -> None:
    # B021: only the top `data/` and `frontend/dist/` are skipped, not every
    # folder with one of those names.
    folder = repo / "backend/app" / name
    folder.mkdir()
    (folder / "AGENTS.md").write_text("Read `README.md` first.\n")
    (folder / "README.md").write_text("# Sub\n")
    (folder / "store.py").write_text('"""Store."""\n')
    assert problems(repo) == [
        f"backend/app/{name}/README.md:1: source file store.py is not named"
    ]


# Check 3: commands have a wrapper for each tool, naming docs/<name>.md.


def test_command_with_one_wrapper(repo: Path) -> None:
    (repo / "docs/solo.md").write_text("# Solo\n")
    (repo / ".claude/commands/solo.md").write_text("Follow `docs/solo.md`.\n")
    assert problems(repo) == [
        ".claude/commands/solo.md:1: command solo has no wrapper in .cursor/commands/"
    ]


def test_wrapper_that_does_not_name_its_doc(repo: Path) -> None:
    (repo / ".cursor/commands/do-thing.md").write_text("Do the thing yourself.\n")
    assert problems(repo) == [
        ".cursor/commands/do-thing.md:1: wrapper does not name docs/do-thing.md"
    ]


def test_wrapper_doc_that_does_not_exist(repo: Path) -> None:
    (repo / "docs/do-thing.md").unlink()
    assert problems(repo) == [
        ".claude/commands/do-thing.md:1: docs/do-thing.md does not exist",
        ".cursor/commands/do-thing.md:1: docs/do-thing.md does not exist",
    ]


# Check 4: every CLAUDE.md holds only @AGENTS.md, beside an AGENTS.md.


def test_claude_md_with_its_own_rules(repo: Path) -> None:
    (repo / "backend/app/CLAUDE.md").write_text("@AGENTS.md\n\n- Extra rule.\n")
    assert problems(repo) == [
        "backend/app/CLAUDE.md:1: CLAUDE.md must hold only @AGENTS.md"
    ]


def test_claude_md_without_agents_md(repo: Path) -> None:
    (repo / "frontend/CLAUDE.md").write_text("@AGENTS.md\n")
    assert problems(repo) == [
        "frontend/CLAUDE.md:1: no AGENTS.md beside this CLAUDE.md"
    ]


# Check 5: a folder with a README.md has an AGENTS.md that names it.


def test_readme_without_agents_md(repo: Path) -> None:
    (repo / "backend/app/AGENTS.md").unlink()
    (repo / "backend/app/CLAUDE.md").unlink()
    assert problems(repo) == ["backend/app/README.md:1: no AGENTS.md in this folder"]


def test_agents_md_that_does_not_name_readme(repo: Path) -> None:
    (repo / "backend/app/AGENTS.md").write_text("# App rules\n\n- Be careful.\n")
    assert problems(repo) == [
        "backend/app/AGENTS.md:1: AGENTS.md does not name README.md"
    ]


def test_readme_in_a_folder_without_source_needs_no_agents_md(repo: Path) -> None:
    (repo / "docs/guide").mkdir()
    (repo / "docs/guide/README.md").write_text("# Guide\n\nOld: `gone.py`.\n")
    (repo / "docs/guide/notes.md").write_text("")
    assert problems(repo) == []


def test_source_in_a_subfolder_makes_a_source_folder(repo: Path) -> None:
    (repo / "frontend/README.md").write_text("# Frontend\n")
    assert problems(repo) == ["frontend/README.md:1: no AGENTS.md in this folder"]


def test_paths_in_a_readers_guide_are_still_checked(repo: Path) -> None:
    (repo / "docs/guide").mkdir()
    (repo / "docs/guide/README.md").write_text("# Guide\n\n`docs/plans/001`\n")
    assert problems(repo) == [
        "docs/guide/README.md:3: path docs/plans/001 does not exist"
    ]


# The command line.


def run(
    *args: str, config: Path | None = NOTES_CONFIG
) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != process_config.ENV_VAR}
    if config is not None:
        env[process_config.ENV_VAR] = str(config)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=HERE,
        check=False,
    )


def test_cli_exit_codes_and_output(repo: Path) -> None:
    ok = run("--root", str(repo))
    assert (ok.returncode, ok.stdout) == (0, "")
    (repo / "backend/app/extra.py").write_text("")
    bad = run("--root", str(repo))
    assert bad.returncode == 1
    assert bad.stdout == "backend/app/README.md:1: source file extra.py is not named\n"
    assert run("--root", str(repo / "nope")).returncode == 2


def test_cli_config_flag_wins_over_env(repo: Path, tmp_path: Path) -> None:
    (repo / "backend/app/extra.py").write_text("")
    # The env var names the notes config, so extra.py is a source file...
    assert run("--root", str(repo)).returncode == 1
    # ...but --config with `.rs` sources makes it not one.
    rust = tmp_path / "rust.json"
    rust.write_text(json.dumps({"source_suffixes": [".rs"]}))
    ok = run("--root", str(repo), "--config", str(rust))
    assert (ok.returncode, ok.stdout) == (0, "")


def test_cli_bad_config_is_a_usage_error(repo: Path, tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"source_suffixes": ".py"}))
    result = run("--root", str(repo), "--config", str(bad))
    assert result.returncode == 2
    assert "source_suffixes" in result.stderr


# Other configs: the stack values come from the process config.


def test_check_reads_process_config_env_by_default(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (repo / "backend/app/extra.py").write_text("")
    monkeypatch.setenv(process_config.ENV_VAR, str(NOTES_CONFIG))
    assert [str(p) for p in check_folder_docs.check(repo)] == [
        "backend/app/README.md:1: source file extra.py is not named"
    ]


def test_template_defaults(repo: Path) -> None:
    # The defaults in process_config.py (not the repo's config file, which
    # /init-project fills in): only `.py` is source, only scripts/ and docs/
    # paths are checked, from the root only, and .claude/worktrees is skipped.
    s = check_folder_docs.Settings.from_config(process_config.DEFAULTS)
    views = repo / "frontend/src/views"
    shutil.copy(repo / "backend/app/AGENTS.md", views / "AGENTS.md")
    (views / "README.md").write_text("# views\n")
    append(
        repo / "AGENTS.md", "`backend/gone.py` `src/views/Home.tsx` `docs/gone.md`\n"
    )
    worktree = repo / ".claude/worktrees/005-5"
    worktree.mkdir(parents=True)
    (worktree / "README.md").write_text("`docs/gone.md`\n")
    assert problems(repo, s) == ["AGENTS.md:4: path docs/gone.md does not exist"]


def test_custom_config_for_another_stack(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    core = root / "crates/core"
    (core / "src").mkdir(parents=True)
    (core / "src/lib.rs").write_text("")
    (core / "src/parse.rs").write_text("")
    (core / "src/helper.py").write_text("")  # not a source file in this stack
    (core / "src/README.md").write_text("# src\n\n`lib.rs` is the crate root.\n")
    (core / "src/AGENTS.md").write_text("Read `README.md`.\n")
    (root / "target/debug").mkdir(parents=True)
    (root / "target/debug/README.md").write_text("`crates/gone`\n")
    (root / "AGENTS.md").write_text(
        "`crates/core/src/lib.rs` `core/src/parse.rs` `core/src/gone.rs`\n"
        "`crates/target/x` `backend/gone.py`\n"
    )
    config = {
        "source_suffixes": [".rs"],
        "path_prefixes": ["crates/", "core/"],
        "path_lookup_dirs": [".", "crates"],
        "skip_rel_dirs": ["target"],
        "skip_paths": ["target"],
    }
    path = tmp_path / "process_config.json"
    path.write_text(json.dumps(config))
    s = check_folder_docs.load_settings(path)
    assert problems(root, s) == [
        "AGENTS.md:1: path core/src/gone.rs does not exist",
        "crates/core/src/README.md:1: source file parse.rs is not named",
    ]


def test_skip_paths_match_whole_path_parts(repo: Path) -> None:
    # B002: a short `skip_paths` entry such as `dist` skips `dist/...` and
    # `x/dist/...`, but not a path that only contains it, like `docs/distribution.md`.
    config = dict(process_config.DEFAULTS, skip_paths=["dist"])
    s = check_folder_docs.Settings.from_config(config)
    append(
        repo / "AGENTS.md",
        "`docs/dist` `docs/dist/x.js` `docs/distribution.md` `scripts/predist/x`\n",
    )
    assert problems(repo, s) == [
        "AGENTS.md:4: path docs/distribution.md does not exist",
        "AGENTS.md:4: path scripts/predist/x does not exist",
    ]
