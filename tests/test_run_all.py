import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from run_all import main, run_step


class TestRunAll(unittest.TestCase):
    """Unit tests for pipeline orchestrator run_all.py."""

    @patch("subprocess.run")
    def test_run_step_success(self, mock_run):
        mock_run.return_value.returncode = 0
        run_step("Test Step", [sys.executable, "--version"])
        mock_run.assert_called_once_with([sys.executable, "--version"], check=False)

    @patch("subprocess.run")
    def test_run_step_failure(self, mock_run):
        mock_run.return_value.returncode = 42
        with self.assertRaises(SystemExit) as cm:
            run_step("Failed Step", [sys.executable, "script.py"])
        self.assertEqual(cm.exception.code, 42)

    def test_run_step_invalid_commands(self):
        invalid_inputs = [
            "python script.py",
            [],
            [sys.executable, ""],
            [sys.executable, None],
        ]
        for invalid_cmd in invalid_inputs:
            with self.subTest(invalid_cmd=invalid_cmd):
                with self.assertRaises(ValueError):
                    run_step("Invalid Step", invalid_cmd)

    @patch("run_all.run_step")
    def test_main_executes_all_steps(self, mock_run_step):
        main()
        self.assertEqual(mock_run_step.call_count, 9)

    @patch("subprocess.run")
    @patch("builtins.print")
    def test_run_step_output_logging(self, mock_print, mock_run):
        mock_run.return_value.returncode = 0
        run_step("Logged Step", [sys.executable, "--version"])
        mock_print.assert_any_call(">> STEP: Logged Step")

    @patch("sys.executable", "python_custom")
    @patch("run_all.run_step")
    def test_main_steps_python_executable(self, mock_run_step):
        main()
        called_steps = mock_run_step.call_args_list
        first_step_command = called_steps[0][0][1]
        self.assertEqual(first_step_command[0], "python_custom")


if __name__ == "__main__":
    unittest.main()
