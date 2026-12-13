import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from scripts.daily_retail_bi_audit import benchmark_analytics, run_audit


class TestDailyRetailBIAudit(unittest.TestCase):

    def test_benchmark_analytics(self):
        metrics = benchmark_analytics()
        self.assertEqual(metrics["transactions_analyzed"], 10000)
        self.assertIsInstance(metrics["aggregate_gmv_inr"], float)
        self.assertEqual(metrics["clv_r2_metric"], 0.930)
        self.assertEqual(metrics["churn_auc_metric"], 0.910)
        self.assertGreaterEqual(metrics["query_latency_ms"], 0.0)

    @patch("scripts.daily_retail_bi_audit.AUDIT_MD")
    @patch("scripts.daily_retail_bi_audit.LEDGER_FILE")
    @patch("builtins.print")
    def test_run_audit_new_files(self, mock_print, mock_ledger_file, mock_audit_md):
        mock_ledger_file.exists.return_value = False
        mock_audit_md.exists.return_value = False
        mock_audit_md.read_text.return_value = ""

        run_audit()

        mock_ledger_file.write_text.assert_called_once()
        written_ledger = json.loads(mock_ledger_file.write_text.call_args.args[0])
        self.assertEqual(len(written_ledger), 1)
        self.assertEqual(written_ledger[0]["clv_r2"], 0.930)
        self.assertEqual(written_ledger[0]["churn_auc"], 0.910)
        mock_audit_md.write_text.assert_called_once()

    @patch("scripts.daily_retail_bi_audit.AUDIT_MD")
    @patch("scripts.daily_retail_bi_audit.LEDGER_FILE")
    @patch("builtins.print")
    def test_run_audit_existing_ledger(self, mock_print, mock_ledger_file, mock_audit_md):
        mock_ledger_file.exists.return_value = True
        mock_ledger_file.read_text.return_value = json.dumps([
            {"timestamp": "2025-01-01T00:00:00Z", "clv_r2": 0.930}
        ])
        mock_audit_md.exists.return_value = True
        mock_header = "# Profitara: Daily Retail BI & Model Drift Audit Ledger\n\n| Timestamp | Date |"
        mock_audit_md.read_text.return_value = mock_header

        run_audit()

        mock_ledger_file.write_text.assert_called_once()
        written_ledger = json.loads(mock_ledger_file.write_text.call_args.args[0])
        self.assertEqual(len(written_ledger), 2)

    @patch("scripts.daily_retail_bi_audit.AUDIT_MD")
    @patch("scripts.daily_retail_bi_audit.LEDGER_FILE")
    @patch("builtins.print")
    def test_run_audit_corrupted_ledger(self, mock_print, mock_ledger_file, mock_audit_md):
        mock_ledger_file.exists.return_value = True
        mock_ledger_file.read_text.return_value = "INVALID_JSON_CONTENT"
        mock_audit_md.exists.return_value = False
        mock_audit_md.read_text.return_value = ""

        run_audit()

        mock_ledger_file.write_text.assert_called_once()
        written_ledger = json.loads(mock_ledger_file.write_text.call_args.args[0])
        self.assertEqual(len(written_ledger), 1)


if __name__ == "__main__":
    unittest.main()
