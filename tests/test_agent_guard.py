import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from agent.analyst_agent import validate_and_clamp_sql, SecurityException

def test_safe_select_query_allowed() -> None: 
    """Verify that standard SELECT queries pass validation.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Queries lacking limits are properly appended with a safety limit.
    """
    query = "SELECT category, SUM(sales) FROM india_orders GROUP BY category"
    clamped = validate_and_clamp_sql(query)
    assert clamped.startswith("SELECT")
    assert "LIMIT 100" in clamped

def test_safe_with_query_allowed() -> None: 
    """Verify that CTE (WITH) queries pass validation.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Complex CTE clauses are parsed and successfully clamped.
    """
    query = "WITH high_orders AS (SELECT * FROM india_orders WHERE sales > 1000) SELECT COUNT(*) FROM high_orders"
    clamped = validate_and_clamp_sql(query)
    assert clamped.startswith("WITH")
    assert "LIMIT 100" in clamped

def test_destructive_keywords_rejected() -> None: 
    """Verify that destructive SQL keywords raise SecurityException.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Drop, delete, update, insert, alter, and truncate operations trigger security blocks.
    """
    destructive_queries = [
        "DROP TABLE india_orders",
        "DELETE FROM india_orders WHERE sales < 10",
        "UPDATE india_orders SET profit = 0",
        "INSERT INTO india_orders VALUES (1, 'BLK-1', '2025-01-01', ...)",
        "ALTER TABLE india_orders ADD COLUMN fake_col INT",
        "TRUNCATE TABLE india_orders",
        "PRAGMA database_list"
    ]
    for q in destructive_queries:
        with pytest.raises(SecurityException):
            validate_and_clamp_sql(q)

def test_limit_clamping() -> None: 
    """Verify that excessively large row limits are clamped to 100.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Limits smaller than 100 are preserved, while larger limits are capped.
    """
    query_with_large_limit = "SELECT * FROM india_orders LIMIT 5000"
    clamped = validate_and_clamp_sql(query_with_large_limit)
    assert "LIMIT 100" in clamped
    assert "LIMIT 5000" not in clamped

    query_with_small_limit = "SELECT * FROM india_orders LIMIT 10"
    clamped_small = validate_and_clamp_sql(query_with_small_limit)
    assert "LIMIT 10" in clamped_small


def test_none_or_empty_query_rejected() -> None: 
    """Verify None, empty, and whitespace-only queries raise SecurityException.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Blank or null inputs throw security faults.
    """
    for bad_input in (None, "", "   "):
        with pytest.raises(SecurityException):
            validate_and_clamp_sql(bad_input)


def test_suggest_chart_type_handles_numeric_frames() -> None: 
    """Verify chart suggestion works without NameError on common result shapes.

    Args:
        None

    Returns:
        None

    Edge Cases:
        Empty dataframes fallback to table view, whereas specific column structures trigger line, pie, or bar charts.
    """
    import pandas as pd
    from agent.analyst_agent import suggest_chart_type

    assert suggest_chart_type(pd.DataFrame()) == "table"
    line_df = pd.DataFrame({"month": ["2025-01", "2025-02"], "sales": [10.0, 20.0]})
    assert suggest_chart_type(line_df) == "line"
    pie_df = pd.DataFrame({"category": ["A", "B", "C"], "sales": [10, 20, 30]})
    assert suggest_chart_type(pie_df) == "pie"
    bar_df = pd.DataFrame({"city": [f"City{i}" for i in range(6)], "sales": list(range(6))})
    assert suggest_chart_type(bar_df) == "bar"
