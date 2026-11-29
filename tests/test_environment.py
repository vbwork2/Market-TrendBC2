import os
import subprocess
import sys
from pathlib import Path

import pytest

from bc02.environment import load_environment


def test_environment_preserves_literal_secrets_and_process_overrides(tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        '\ufeff# Local settings\nOPENAI_API_KEY="key-!%PATH%&$()=#value"\n'
        "DATABASE_URL=sqlite:///local.db\nCONTACT_EMAIL=\nNAME='with spaces'\n",
        encoding="utf-8",
    )
    env = {"DATABASE_URL": "sqlite:///override.db"}
    load_environment(path, env)
    assert env == {
        "OPENAI_API_KEY": "key-!%PATH%&$()=#value",
        "DATABASE_URL": "sqlite:///override.db",
        "CONTACT_EMAIL": "",
        "NAME": "with spaces",
    }


@pytest.mark.parametrize("invalid", ["invalid secret-value", 'OPENAI_API_KEY="secret-value'])
def test_invalid_environment_is_rejected_without_leaking_values_or_partial_updates(
    tmp_path, invalid
):
    path = tmp_path / ".env"
    path.write_text("FIRST=value\n" + invalid, encoding="utf-8")
    env = {}
    with pytest.raises(ValueError, match="line 2") as error:
        load_environment(path, env)
    assert "secret-value" not in str(error.value)
    assert env == {}


def test_missing_environment_file_is_optional(tmp_path):
    env = {}
    load_environment(tmp_path / "missing.env", env)
    assert env == {}


@pytest.mark.skipif(sys.platform != "win32", reason="CMD launcher is Windows only")
def test_cmd_launcher_works_from_other_directory_and_returns_cli_exit_code(tmp_path):
    launcher = Path("run.cmd").resolve()
    database = (tmp_path / "missing-test.db").as_posix()
    for command, expected in [("config", 0), ("unknown-command", 2)]:
        result = subprocess.run(
            [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", str(launcher), command],
            cwd=tmp_path,
            env={**os.environ, "DATABASE_URL": f"sqlite:///{database}"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == expected, result.stderr
        if command == "config":
            assert "Configuration valid: 4 domain packs" in result.stdout
