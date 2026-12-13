import os
import sys
import unittest
from unittest.mock import MagicMock, patch, mock_open
import pandas as pd

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import generate_qa_pairs


class TestGenerateQAPairs(unittest.TestCase):

    def test_pairs_structure(self):
        """Test that PAIRS contains expected tuple elements and structure."""
        self.assertIsInstance(generate_qa_pairs.PAIRS, list)
        self.assertGreater(len(generate_qa_pairs.PAIRS), 0)
        for item in generate_qa_pairs.PAIRS:
            self.assertEqual(len(item), 4)
            q, sql, table, complexity = item
            self.assertIsInstance(q, str)
            self.assertIsInstance(sql, str)
            self.assertIsInstance(table, str)
            self.assertIn(complexity, ["Simple", "Medium", "Complex"])

    @patch("builtins.open", new_callable=mock_open)
    @patch("pandas.DataFrame.to_csv")
    @patch("duckdb.connect")
    def test_generate_success(self, mock_duckdb_connect, mock_to_csv, mock_file_open):
        """Test generate function with mock DuckDB returning valid dataframes."""
        mock_conn = MagicMock()
        mock_df = pd.DataFrame([{"result": 1}])
        mock_conn.execute.return_value.fetchdf.return_value = mock_df
        mock_duckdb_connect.return_value = mock_conn

        generate_qa_pairs.generate()

        mock_duckdb_connect.assert_called_once_with(generate_qa_pairs.DB_PATH, read_only=True)
        self.assertEqual(mock_conn.execute.call_count, len(generate_qa_pairs.PAIRS))
        mock_conn.close.assert_called_once()
        mock_to_csv.assert_called_once_with(generate_qa_pairs.QA_CSV_PATH, index=False)
        mock_file_open.assert_called_once_with(generate_qa_pairs.FIXTURES_PATH, "w", encoding="utf-8")

    @patch("duckdb.connect")
    def test_generate_empty_result_raises_error(self, mock_duckdb_connect):
        """Test that an empty query result raises an exception during generation."""
        mock_conn = MagicMock()
        mock_empty_df = pd.DataFrame()
        mock_conn.execute.return_value.fetchdf.return_value = mock_empty_df
        mock_duckdb_connect.return_value = mock_conn

        with self.assertRaises(AssertionError):
            generate_qa_pairs.generate()

        mock_conn.close.assert_not_called()

    @patch("duckdb.connect")
    def test_generate_db_execution_error(self, mock_duckdb_connect):
        """Test that DuckDB execution error propagates as expected."""
        mock_conn = MagicMock()
        mock_conn.execute.side_effect = RuntimeError("DuckDB connection error")
        mock_duckdb_connect.return_value = mock_conn

        with self.assertRaises(RuntimeError):
            generate_qa_pairs.generate()


if __name__ == "__main__":
    unittest.main()
