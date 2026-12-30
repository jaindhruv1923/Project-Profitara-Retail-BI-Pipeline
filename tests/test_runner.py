from types import SimpleNamespace

import pytest

import run_all


def test_run_step_executes_argument_list_without_shell(monkeypatch):
    """Test that run_step executes argument lists directly without invoking a shell.

    Args:
        monkeypatch: Pytest fixture used to mock subprocess.run.

    Edge Cases:
        - Commands with spaces are correctly preserved inside the argument list.
    """
    captured_calls = []

    def fake_run(command, **kwargs):
        captured_calls.append((command, kwargs))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_all.subprocess, "run", fake_run)

    run_all.run_step("unit test", ["/usr/bin/python", "script with spaces.py"])

    assert captured_calls == [
        (["/usr/bin/python", "script with spaces.py"], {"check": False})
    ]


def test_run_step_exits_with_subprocess_return_code(monkeypatch):
    """Test that run_step propagates the subprocess return code via SystemExit.

    Args:
        monkeypatch: Pytest fixture used to mock subprocess.run.

    Edge Cases:
        - Non-zero return codes (e.g., 7) trigger a SystemExit with the exact code.
    """
    monkeypatch.setattr(
        run_all.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=7),
    )

    with pytest.raises(SystemExit) as exc_info:
        run_all.run_step("failing step", ["python", "broken.py"])

    assert exc_info.value.code == 7


@pytest.mark.parametrize("command", ["python script.py", "", [], None])
def test_run_step_rejects_shell_strings_and_empty_commands(command):
    """Test that run_step raises exceptions for shell strings and empty commands.

    Args:
        command (Any): The invalid command format passed to run_step.

    Edge Cases:
        - String inputs, empty lists, and None values are all rejected.
    """
    with pytest.raises((TypeError, ValueError)):
        run_all.run_step("invalid command", command)


def test_run_step_rejects_empty_arguments():
    """Test that run_step rejects command lists containing empty string arguments.

    Edge Cases:
        - An argument list containing an empty string raises a ValueError.
    """
    with pytest.raises(ValueError, match="non-empty string"):
        run_all.run_step("invalid argument", ["python", ""])
