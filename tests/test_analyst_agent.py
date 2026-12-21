import os
import sys
import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agent.analyst_agent import (
    validate_and_clamp_sql,
    SecurityException,
    suggest_chart_type,
    load_fixtures
)

class TestAnalystAgent(unittest.TestCase):

    def test_validate_and_clamp_sql_valid_select(self):
        query = "SELECT * FROM india_orders WHERE sales > 100"
        clamped = validate_and_clamp_sql(query)
        self.assertIn("LIMIT 100", clamped)
        self.assertTrue(clamped.lower().startswith("select"))

    def test_validate_and_clamp_sql_respects_existing_small_limit(self):
        query = "SELECT customer_name FROM india_orders LIMIT 10;"
        clamped = validate_and_clamp_sql(query)
        self.assertIn("LIMIT 10", clamped)
        self.assertNotIn("LIMIT 100", clamped)

    def test_validate_and_clamp_sql_clamps_large_limit(self):
        query = "SELECT * FROM india_orders LIMIT 500"
        clamped = validate_and_clamp_sql(query)
        self.assertIn("LIMIT 100", clamped)
        self.assertNotIn("LIMIT 500", clamped)

    def test_validate_and_clamp_sql_rejects_destructive_keywords(self):
        destructive_queries = [
            "DROP TABLE india_orders;",
            "DELETE FROM india_orders WHERE sales > 0;",
            "UPDATE india_orders SET sales = 0;",
            "INSERT INTO india_orders VALUES (1);",
            "ALTER TABLE india_orders ADD COLUMN test;"
        ]
        for q in destructive_queries:
            with self.assertRaises(SecurityException):
                validate_and_clamp_sql(q)

    def test_suggest_chart_type_empty_df(self):
        df = pd.DataFrame()
        self.assertEqual(suggest_chart_type(df), "table")

    def test_suggest_chart_type_line_chart(self):
        df = pd.DataFrame({
            "month": ["Jan", "Feb", "Mar"],
            "sales": [100, 150, 200]
        })
        self.assertEqual(suggest_chart_type(df), "line")

    def test_suggest_chart_type_pie_chart(self):
        df = pd.DataFrame({
            "category": ["A", "B"],
            "sales": [100, 200]
        })
        self.assertEqual(suggest_chart_type(df), "pie")

    def test_suggest_chart_type_bar_chart(self):
        df = pd.DataFrame({
            "city": ["Delhi", "Mumbai", "Pune", "Bangalore", "Chennai", "Kolkata"],
            "sales": [10, 20, 30, 40, 50, 60]
        })
        self.assertEqual(suggest_chart_type(df), "bar")

    @patch("os.path.exists", return_value=False)
    def test_load_fixtures_missing(self, mock_exists):
        self.assertEqual(load_fixtures(), {})

if __name__ == "__main__":
    unittest.main()
