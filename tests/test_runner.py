from types import SimpleNamespace

import pytest

import run_all


def test_run_step_executes_argument_list_without_shell(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(run_all.subprocess, "run", fake_run)

    run_all.run_step("unit test", ["/usr/bin/python", "script with spaces.py"])

    assert calls == [
        (["/usr/bin/python", "script with spaces.py"], {"check": False})
    ]


def test_run_step_exits_with_subprocess_return_code(monkeypatch):
    monkeypatch.setattr(
        run_all.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=7),
    )

    with pytest.raises(SystemExit) as exc_info:
        run_all.run_step("failing step", ["python", "broken.py"])

    assert exc_info.value.code == 7


@pytest.mark.parametrize("invalid_command", ["python script.py", "", [], None])
def test_run_step_rejects_shell_strings_and_empty_commands(invalid_command):
    with pytest.raises((TypeError, ValueError)):
        run_all.run_step("invalid command", invalid_command)


def test_run_step_rejects_empty_arguments():
    with pytest.raises(ValueError, match="non-empty string"):
        run_all.run_step("invalid argument", ["python", ""])
