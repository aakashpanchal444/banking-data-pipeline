"""
Bronze layer ingestion: loads raw CSVs into PostgreSQL as-is (all columns as TEXT),
adds load metadata, and writes an audit record for every file.

Usage:
    python scripts/ingest_bronze.py --date 2026-12-03

Set your DB password via env var (recommended) or edit DEFAULT_URL below:
    PowerShell:  $env:DB_URL = "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
"""
import argparse
import logging
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

DEFAULT_URL = "postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/bank_dw"
DB_URL = os.getenv("DB_URL", DEFAULT_URL)

TABLES = ["branches", "customers", "accounts", "transactions"]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("ingest_bronze")

AUDIT_DDL = """
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE TABLE IF NOT EXISTS audit.load_log (
    log_id        SERIAL PRIMARY KEY,
    layer         VARCHAR(20),
    table_name    VARCHAR(100),
    source_file   TEXT,
    load_date     DATE,
    rows_read     INTEGER,
    rows_loaded   INTEGER,
    status        VARCHAR(20),
    error_message TEXT,
    duration_sec  NUMERIC(10, 2),
    created_at    TIMESTAMP DEFAULT NOW()
);
"""


def write_audit(conn, table, src, load_date, read, loaded, status, err, dur):
    conn.execute(
        text("""
            INSERT INTO audit.load_log
              (layer, table_name, source_file, load_date, rows_read,
               rows_loaded, status, error_message, duration_sec)
            VALUES
              ('bronze', :t, :s, :d, :r, :l, :st, :e, :du)
        """),
        {"t": table, "s": src, "d": load_date, "r": read, "l": loaded,
         "st": status, "e": err, "du": round(dur, 2)},
    )


def table_exists(conn, table):
    q = text("""SELECT 1 FROM information_schema.tables
                WHERE table_schema='bronze' AND table_name=:t""")
    return conn.execute(q, {"t": table}).first() is not None


def load_table(engine, table, folder, load_date):
    src = folder / f"{table}.csv"
    start = time.time()
    rows_read = rows_loaded = 0
    try:
        if not src.exists():
            raise FileNotFoundError(f"Missing file: {src}")

        # dtype=str keeps bronze truly raw: bad values must not break the load
        df = pd.read_csv(src, dtype=str, keep_default_na=False, na_values=[""])
        rows_read = len(df)

        df["load_date"] = load_date
        df["source_file"] = src.name

        with engine.begin() as conn:
            # Idempotent: re-running the same date will not create duplicates
            if table_exists(conn, table):
                conn.execute(
                    text(f"DELETE FROM bronze.{table} WHERE load_date = :d"),
                    {"d": load_date},
                )
            df.to_sql(table, conn, schema="bronze", if_exists="append",
                      index=False, method="multi", chunksize=1000)
            rows_loaded = len(df)

        dur = time.time() - start
        with engine.begin() as conn:
            write_audit(conn, table, src.name, load_date, rows_read,
                        rows_loaded, "SUCCESS", None, dur)
        log.info("%s: read=%d loaded=%d (%.2fs)", table, rows_read, rows_loaded, dur)
        return True

    except Exception as exc:  # noqa: BLE001
        dur = time.time() - start
        log.error("%s FAILED: %s", table, exc)
        with engine.begin() as conn:
            write_audit(conn, table, src.name, load_date, rows_read,
                        rows_loaded, "FAILED", str(exc)[:1000], dur)
        return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=datetime.today().strftime("%Y-%m-%d"))
    p.add_argument("--input", default="data/raw")
    args = p.parse_args()

    folder = Path(args.input) / args.date
    log.info("Starting bronze load for %s from %s", args.date, folder)

    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        conn.execute(text(AUDIT_DDL))

    results = {t: load_table(engine, t, folder, args.date) for t in TABLES}

    failed = [t for t, ok in results.items() if not ok]
    if failed:
        log.error("Load finished with failures: %s", failed)
        raise SystemExit(1)
    log.info("Bronze load completed successfully for all tables.")


if __name__ == "__main__":
    main()