"""
Runs the Bronze -> Silver pipeline for one load date:
  1. create silver tables (if missing)
  2. transform + clean (rejects bad rows)
  3. reconcile bronze vs silver counts

Usage:
    python scripts/run_silver.py --date 2026-12-03

DB connection comes from the DB_URL env var (same as ingest_bronze.py).
"""
import argparse
import logging
import os
from pathlib import Path

from sqlalchemy import create_engine

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://postgres:admin@localhost:5432/bank_dw"
)
SQL_DIR = Path(__file__).resolve().parent.parent / "sql"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("run_silver")


def run_sql_file(engine, filename, params=None):
    sql = (SQL_DIR / filename).read_text(encoding="utf-8")
    with engine.begin() as conn:  # one transaction per file: all-or-nothing
        conn.exec_driver_sql(sql, params or {})
    log.info("Executed %s", filename)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True, help="load date, e.g. 2026-12-03")
    args = p.parse_args()
    params = {"load_date": args.date}

    engine = create_engine(DB_URL)
    run_sql_file(engine, "02_silver_ddl.sql")
    run_sql_file(engine, "03_silver_transform.sql", params)
    run_sql_file(engine, "04_reconciliation.sql", params)

    with engine.connect() as conn:
        rows = conn.exec_driver_sql(
            """SELECT table_name, bronze_count, silver_count, rejected_count, status
               FROM audit.reconciliation_log
               WHERE load_date = %(d)s ORDER BY recon_id DESC LIMIT 1""",
            {"d": args.date},
        ).fetchall()
        reasons = conn.exec_driver_sql(
            """SELECT reject_reason, COUNT(*) FROM silver.rejected_records
               WHERE load_date = %(d)s GROUP BY 1 ORDER BY 2 DESC""",
            {"d": args.date},
        ).fetchall()

    for r in rows:
        log.info("RECON %s: bronze=%s silver=%s rejected=%s -> %s", *r)
    for reason, cnt in reasons:
        log.info("  rejected %-26s %s", reason, cnt)

    if rows and rows[0][4] != "MATCH":
        raise SystemExit("Reconciliation MISMATCH - investigate!")


if __name__ == "__main__":
    main()
