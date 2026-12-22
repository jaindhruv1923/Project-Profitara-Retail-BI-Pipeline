import unittest
import pandas as pd
import numpy as np
import os
from datetime import datetime
from ml_pipeline.clv_engine import load_and_clean_data, build_time_split_features, CUTOFF_DATE

class TestCLVEngine(unittest.TestCase):

    def test_load_and_clean_data_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            load_and_clean_data(path="nonexistent_file_path.csv")

    def test_build_time_split_features(self):
        df = pd.DataFrame({
            "CustomerID": [12346.0, 12346.0, 12347.0],
            "InvoiceNo": ["536365", "536366", "536367"],
            "StockCode": ["85123A", "71053", "22423"],
            "Quantity": [10, 5, 2],
            "UnitPrice": [2.50, 1.00, 12.00],
            "InvoiceDate": pd.to_datetime(["2011-08-15", "2011-09-05", "2011-08-20"])
        })
        
        dataset, obs_df, pred_df = build_time_split_features(df, cutoff=CUTOFF_DATE)
        
        self.assertIn("CustomerID", dataset.columns)
        self.assertIn("target_spend_90d", dataset.columns)
        self.assertEqual(len(dataset), 2)
        self.assertTrue(all(obs_df["InvoiceDate"] < CUTOFF_DATE))
        self.assertTrue(all(pred_df["InvoiceDate"] >= CUTOFF_DATE))

if __name__ == "__main__":
    unittest.main()
