"""Tests for process_config.py.

Run: uv run --with pytest pytest scripts/test_process_config.py -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import process_config  # noqa: E402
from process_config import DEFAULTS, ConfigError, load  # noqa: E402


def write(tmp_path: Path, data: object) -> Path:
    file = tmp_path / "process_config.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    return file


def test_repo_file_loads_with_every_key(monkeypatch):
    # /init-project fills the repo file with the project's own values, so this
    # checks only that it loads and has every key, not that it equals DEFAULTS.
    monkeypatch.delenv(process_config.ENV_VAR, raising=False)
    config = load()
    assert set(config) == set(DEFAULTS)
    assert set(json.loads(process_config.DEFAULT_PATH.read_text())) == set(DEFAULTS)


def test_unknown_key_raises(tmp_path):
    with pytest.raises(ConfigError, match="unknown key `source_suffix`"):
        load(write(tmp_path, {"source_suffix": [".py"]}))


def test_missing_keys_get_defaults(tmp_path):
    config = load(write(tmp_path, {"source_suffixes": [".ts", ".tsx"]}))
    assert config["source_suffixes"] == [".ts", ".tsx"]
    assert config["shared_names"] == [".gitignore"]
    assert set(config) == set(DEFAULTS)


def test_empty_object_is_all_defaults(tmp_path):
    assert load(write(tmp_path, {})) == DEFAULTS


def test_defaults_are_not_shared_between_loads(tmp_path):
    first = load(write(tmp_path, {}))
    first["skip_paths"].append("x")
    assert load(write(tmp_path, {}))["skip_paths"] == []
    assert DEFAULTS["skip_paths"] == []


@pytest.mark.parametrize(
    "value", ["pyproject.toml", [".py", 3], {"a": "b"}, None, [["x"]]]
)
def test_wrong_type_raises(tmp_path, value):
    with pytest.raises(ConfigError, match="`shared_names` must be a list of strings"):
        load(write(tmp_path, {"shared_names": value}))


def test_not_an_object_raises(tmp_path):
    with pytest.raises(ConfigError, match="must be a JSON object"):
        load(write(tmp_path, [".py"]))


def test_invalid_json_raises(tmp_path):
    file = tmp_path / "process_config.json"
    file.write_text("{not json", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid JSON"):
        load(file)


def test_missing_file_raises(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load(tmp_path / "nope.json")


def test_env_var_overrides_default_path(tmp_path, monkeypatch):
    file = write(tmp_path, {"skip_paths": ["data/"]})
    monkeypatch.setenv(process_config.ENV_VAR, str(file))
    assert load()["skip_paths"] == ["data/"]


def test_path_argument_beats_env_var(tmp_path, monkeypatch):
    env_file = write(tmp_path, {"skip_paths": ["env/"]})
    arg_dir = tmp_path / "arg"
    arg_dir.mkdir()
    arg_file = write(arg_dir, {"skip_paths": ["arg/"]})
    monkeypatch.setenv(process_config.ENV_VAR, str(env_file))
    assert load(arg_file)["skip_paths"] == ["arg/"]


@pytest.mark.parametrize("value", [["py"], [".py", "ts"], [""], ["."]])
def test_source_suffix_without_dot_raises(tmp_path, value):
    # B003: `py` would make every file ending in "py" (e.g. `happy`) a source file.
    with pytest.raises(ConfigError, match="`source_suffixes` entries must start with"):
        load(write(tmp_path, {"source_suffixes": value}))


def test_source_suffixes_with_dots_load(tmp_path):
    config = load(write(tmp_path, {"source_suffixes": [".rs", ".d.ts"]}))
    assert config["source_suffixes"] == [".rs", ".d.ts"]
