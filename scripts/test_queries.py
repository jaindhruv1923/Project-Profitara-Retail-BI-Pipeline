import duckdb
import os
import re

db_path = "data/profitara.duckdb"
sql_path = "sql/analytic_queries.sql"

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
