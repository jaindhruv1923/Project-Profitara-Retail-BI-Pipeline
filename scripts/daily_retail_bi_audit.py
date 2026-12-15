#!/usr/bin/env python3
"""
daily_retail_bi_audit.py
Daily results check for Profitara.

What it does (nothing here is hard-coded or simulated):
1. Reads the committed model result files in reports/ and records the churn AUC (logistic regression,
   time-split) and the best out-of-time CLV R2.
2. Reads the synthetic 10,000-row dataset and times a real aggregation over it.
3. Appends a row with a short digest to docs/DAILY_RETAIL_BI_AUDIT.md and docs/telemetry_ledger.json.

It checks that the published result files are present and readable. It does not retrain any model.
"""

import csv
import json
import time
import hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

LEDGER_FILE = DOCS_DIR / "telemetry_ledger.json"
AUDIT_MD = DOCS_DIR / "DAILY_RETAIL_BI_AUDIT.md"
REPORTS = BASE_DIR / "reports"
SYNTHETIC = BASE_DIR / "data" / "raw" / "Profitara_India_Dataset.csv"


def _rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def benchmark_analytics():
    churn = {r["model"]: float(r["roc_auc"]) for r in _rows(REPORTS / "churn_model_benchmarks.csv")}
    clv = {r["model"]: float(r["r2"]) for r in _rows(REPORTS / "clv_model_benchmarks.csv") if r["model"] != "Predict Mean"}

    start = time.perf_counter()
    orders = _rows(SYNTHETIC)
    total_sales = sum(float(r["Sales"]) for r in orders)
    duration_ms = (time.perf_counter() - start) * 1000.0

    return {
        "transactions_analyzed": len(orders),
        "aggregate_gmv_inr": round(total_sales, 2),
        "clv_r2_metric": round(max(clv.values()), 4),
        "churn_auc_metric": round(churn["Logistic Regression"], 4),
        "query_latency_ms": round(duration_ms, 3),
    }


def run_audit():
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    bench = benchmark_analytics()

    raw_payload = f"{ts}|{bench['transactions_analyzed']}|{bench['clv_r2_metric']}|{bench['churn_auc_metric']}"
    entry_hash = hashlib.sha256(raw_payload.encode()).hexdigest()[:16]

    ledger = []
    if LEDGER_FILE.exists():
        try:
            ledger = json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            ledger = []

    ledger_entry = {
        "timestamp": ts,
        "date": date_str,
        "clv_r2": bench["clv_r2_metric"],
        "churn_auc": bench["churn_auc_metric"],
        "latency_ms": bench["query_latency_ms"],
        "digest": entry_hash,
    }
    ledger.insert(0, ledger_entry)
    LEDGER_FILE.write_text(json.dumps(ledger[:50], indent=2), encoding="utf-8")

    md_header = """# Profitara: Daily Results Check

A daily check that the published result files in `reports/` are present and readable, with the figures they hold. It does not retrain any model. Rows marked n/a, dated before 2026-12-15, came from an earlier version of this script that wrote fixed placeholder values (R2 0.93, AUC 0.91) instead of reading the results, so they carry no information. The verified results are in `docs/FINAL_REPORT.md`.

| Timestamp (UTC) | Date | Transactions | Best CLV R2 | Churn AUC | Read time | Status | Digest |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
"""
    if not AUDIT_MD.exists() or len(AUDIT_MD.read_text(encoding="utf-8")) < 50:
        AUDIT_MD.write_text(md_header, encoding="utf-8")

    md_row = f"| `{ts}` | {date_str} | {bench['transactions_analyzed']} | {bench['clv_r2_metric']} | {bench['churn_auc_metric']} | {bench['query_latency_ms']} ms | PASS | `{entry_hash}` |\n"
    current_content = AUDIT_MD.read_text(encoding="utf-8")
    if md_header in current_content:
        new_content = current_content.replace(md_header, md_header + md_row)
    else:
        new_content = md_header + md_row

    AUDIT_MD.write_text(new_content, encoding="utf-8")

    commit_msg = f"chore(results): daily results check, churn AUC {bench['churn_auc_metric']}, best CLV R2 {bench['clv_r2_metric']} [digest: {entry_hash}]"
    print(commit_msg)


if __name__ == "__main__":
    run_audit()
