import duckdb
import os
import re

def run_analytic_queries(db_path: str = "data/profitara.duckdb", sql_path: str = "sql/analytic_queries.sql") -> None:
    """Execute analytic SQL queries from a file against a DuckDB database.

    Args:
        db_path (str): Path to the DuckDB database file. Defaults to "data/profitara.duckdb".
        sql_path (str): Path to the SQL file containing semicolon-separated queries. Defaults to "sql/analytic_queries.sql".

    Returns:
        None

    Raises:
        FileNotFoundError: If the database or SQL file does not exist (handled via printing error messages).
        Exception: If database connection or query execution fails.
    """
    if not os.path.exists(db_path):
        print(f"Error: Database file '{db_path}' does not exist.")
    elif not os.path.exists(sql_path):
        print(f"Error: SQL file '{sql_path}' does not exist.")
    else:
        try:
            with duckdb.connect(db_path, read_only=True) as con:
                with open(sql_path, "r", encoding="utf-8") as f:
                    sql_text = f.read()

                query_blocks = [b.strip() for b in sql_text.split(";") if b.strip()]

                print(f"Total query blocks found: {len(query_blocks)}")
                for i, block in enumerate(query_blocks, 1):
                    # Strip leading comments
                    query = re.sub(r'--[^\n]*\n', '\n', block).strip()
                    if not query:
                        continue
                    try:
                        df = con.execute(query).fetchdf()
                        row_count = len(df) if df is not None else 0
                        print(f"Query {i} executed successfully! Rows returned: {row_count:,}")
                    except Exception as e:
                        print(f"Query {i} failed: {e}")
        except Exception as e:
            print(f"Database error: {e}")

if __name__ == "__main__":
    run_analytic_queries()
