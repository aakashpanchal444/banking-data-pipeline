"""
Runs the Silver -> Gold pipeline for one load date:
  1. create gold tables (if missing)
  2. build summaries + suspicious transaction flags
  3. reconcile silver vs gold

Usage:
    python scripts/run_gold.py --date 2026-12-03
"""
import argparse
import logging
import os
from pathlib import Path

from sqlalchemy import create_engine

DB_URL = os.getenv(
    "DB_URL", "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
)
SQL_DIR = Path(__file__).resolve().parent.parent / "sql"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("run_gold")


def run_sql_file(engine, filename, params=None):
    sql = (SQL_DIR / filename).read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql, params or {})
    log.info("Executed %s", filename)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True, help="load date, e.g. 2026-12-03")
    args = p.parse_args()
    params = {"load_date": args.date}

    engine = create_engine(DB_URL)
    run_sql_file(engine, "05_gold_ddl.sql")
    run_sql_file(engine, "06_gold_transform.sql", params)
    run_sql_file(engine, "07_gold_reconciliation.sql", params)

    with engine.connect() as conn:
        counts = {
            t: conn.exec_driver_sql(
                f"SELECT COUNT(*) FROM gold.{t} WHERE load_date = %(d)s", {"d": args.date}
            ).scalar()
            for t in ("daily_account_summary", "branch_daily_volume", "suspicious_transactions")
        }
        recon = conn.exec_driver_sql(
            """SELECT status FROM audit.reconciliation_log
               WHERE load_date = %(d)s AND table_name = 'gold.daily_account_summary'
               ORDER BY recon_id DESC LIMIT 1""",
            {"d": args.date},
        ).scalar()
        rules = conn.exec_driver_sql(
            """SELECT rule_name, COUNT(*) FROM gold.suspicious_transactions
               WHERE load_date = %(d)s GROUP BY 1""",
            {"d": args.date},
        ).fetchall()

    for t, c in counts.items():
        log.info("gold.%s rows: %s", t, c)
    for rule, c in rules:
        log.info("  flagged %-12s %s", rule, c)
    log.info("RECON silver vs gold -> %s", recon)

    if recon != "MATCH":
        raise SystemExit("Gold reconciliation MISMATCH - investigate!")


if __name__ == "__main__":
    main()
