import os
import sys
import unittest
from unittest.mock import MagicMock, patch
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.evaluate_agent import evaluate_agent


class TestEvaluateAgent(unittest.TestCase):
    @patch("os.path.exists")
    @patch("sys.exit")
    def test_qa_csv_missing_exits(self, mock_exit, mock_exists):
        mock_exists.return_value = False
        evaluate_agent()
        mock_exit.assert_called_once_with(1)

    @patch("os.path.exists")
    @patch("pandas.read_csv")
    def test_no_reviewed_pairs_returns_none(self, mock_read_csv, mock_exists):
        mock_exists.return_value = True
        mock_df = pd.DataFrame({
            "id": [1],
            "question": ["Total sales?"],
            "reference_sql": ["SELECT 100;"],
            "status": ["unreviewed"]
        })
        mock_read_csv.return_value = mock_df

        result = evaluate_agent()
        self.assertIsNone(result)

    @patch("os.path.exists")
    @patch("pandas.read_csv")
    @patch("pandas.DataFrame.to_csv")
    @patch("duckdb.connect")
    @patch("agent.evaluate_agent.ask_analyst_agent")
    def test_successful_evaluation(
        self, mock_ask_agent, mock_duckdb_connect, mock_to_csv, mock_read_csv, mock_exists
    ):
        mock_exists.return_value = True
        mock_df = pd.DataFrame({
            "id": [1, 2],
            "question": ["Q1", "Q2"],
            "reference_sql": ["SELECT 1;", "SELECT 2;"],
            "status": ["correct", "verified"]
        })
        mock_read_csv.return_value = mock_df

        mock_conn = MagicMock()
        mock_duckdb_connect.return_value = mock_conn

        mock_df_result1 = pd.DataFrame({"val": [10.0]})
        mock_df_result2 = pd.DataFrame({"val": [20.0]})

        mock_exec1 = MagicMock()
        mock_exec1.fetchdf.return_value = mock_df_result1

        mock_exec2 = MagicMock()
        mock_exec2.fetchdf.return_value = mock_df_result2

        mock_conn.execute.side_effect = [
            mock_exec1, mock_exec1,
            mock_exec2, mock_exec2
        ]

        mock_ask_agent.side_effect = [
            {"sql": "SELECT 1;", "success": True},
            {"sql": "SELECT 2;", "success": True}
        ]

        accuracy = evaluate_agent()

        self.assertEqual(accuracy, 100.0)
        self.assertTrue(mock_to_csv.called)
        mock_conn.close.assert_called_once()

    @patch("os.path.exists")
    @patch("pandas.read_csv")
    @patch("pandas.DataFrame.to_csv")
    @patch("duckdb.connect")
    @patch("agent.evaluate_agent.ask_analyst_agent")
    def test_agent_failure_and_mismatch(
        self, mock_ask_agent, mock_duckdb_connect, mock_to_csv, mock_read_csv, mock_exists
    ):
        mock_exists.return_value = True
        mock_df = pd.DataFrame({
            "id": [1, 2],
            "question": ["Q1", "Q2"],
            "reference_sql": ["SELECT 1;", "SELECT 2;"],
            "status": ["reviewed", "correct"]
        })
        mock_read_csv.return_value = mock_df

        mock_conn = MagicMock()
        mock_duckdb_connect.return_value = mock_conn

        ref_exec1 = MagicMock()
        ref_exec1.fetchdf.return_value = pd.DataFrame({"val": [1, 2]})
        gen_exec1 = MagicMock()
        gen_exec1.fetchdf.return_value = pd.DataFrame({"val": [1]})

        mock_conn.execute.side_effect = [ref_exec1, gen_exec1]

        mock_ask_agent.side_effect = [
            {"sql": "SELECT 1;", "success": True},
            {"sql": "", "success": False, "error": "Agent error"}
        ]

        accuracy = evaluate_agent()

        self.assertEqual(accuracy, 0.0)
        self.assertTrue(mock_to_csv.called)


if __name__ == "__main__":
    unittest.main()
