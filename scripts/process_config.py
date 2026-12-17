"""Load `scripts/process_config.json`, the stack-specific values the process scripts need.

Every value is a list of strings:

    shared_names         file names that are shared wherever they are (e.g. `.gitignore`)
    shared_paths         repo-relative paths that are shared files
    not_shared_prefixes  path prefixes that are never shared (test fixtures)
    source_suffixes      suffixes of source files a folder README must name
    path_prefixes        top folders whose paths in README/AGENTS files are checked
    path_lookup_dirs     folders a path in a doc may be relative to
    skip_dirs            folder names the folder-docs check never enters
    skip_rel_dirs        repo-relative folders the folder-docs check never enters
    skip_paths           repo-relative paths the folder-docs check ignores
    unchecked_docs       docs whose paths are not checked

`/init-project` fills the file in. A key missing from the file gets its default
below; an unknown key, a key with the wrong type or a source suffix without a
leading dot raises `ConfigError`. Tests pass `path`, or
set the `PROCESS_CONFIG` environment variable for a script run as a
subprocess.
"""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent / "process_config.json"
ENV_VAR = "PROCESS_CONFIG"

DEFAULTS: dict[str, list[str]] = {
    "shared_names": [".gitignore"],
    "shared_paths": [".cursor/worktrees.json", ".claude/settings.json"],
    "not_shared_prefixes": ["scripts/fixtures/"],
    "source_suffixes": [".py"],
    "path_prefixes": ["scripts/", "docs/"],
    "path_lookup_dirs": ["."],
    "skip_dirs": [".git", ".venv", "node_modules", "__pycache__", ".pytest_cache"],
    "skip_rel_dirs": [".claude/worktrees", "scripts/fixtures"],
    "skip_paths": [],
    "unchecked_docs": ["docs/bugs.md"],
}


class ConfigError(Exception):
    """The process config file is missing, not valid JSON, or has a wrong type."""


def config_path(path: str | os.PathLike[str] | None = None) -> Path:
    """The file to load: `path` if given, else `$PROCESS_CONFIG`, else the default."""
    if path is not None:
        return Path(path)
    env = os.environ.get(ENV_VAR)
    return Path(env) if env else DEFAULT_PATH


def load(path: str | os.PathLike[str] | None = None) -> dict[str, list[str]]:
    """Read the config, fill missing keys with defaults, and check every type."""
    file = config_path(path)
    try:
        text = file.read_text(encoding="utf-8")
    except FileNotFoundError as e:
        raise ConfigError(f"{file}: process config not found") from e
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ConfigError(f"{file}: not valid JSON: {e}") from e
    if not isinstance(data, dict):
        raise ConfigError(f"{file}: must be a JSON object, got {type(data).__name__}")

    config = copy.deepcopy(DEFAULTS)
    for key, value in data.items():
        if key not in DEFAULTS:
            known = ", ".join(sorted(DEFAULTS))
            raise ConfigError(f"{file}: unknown key `{key}` (known keys: {known})")
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ConfigError(
                f"{file}: `{key}` must be a list of strings, got {json.dumps(value)}"
            )
        if key == "source_suffixes" and not all(
            v.startswith(".") and len(v) > 1 for v in value
        ):
            raise ConfigError(
                f"{file}: `source_suffixes` entries must start with a dot, "
                f'like ".py", got {json.dumps(value)}'
            )
        config[key] = list(value)
    return config
