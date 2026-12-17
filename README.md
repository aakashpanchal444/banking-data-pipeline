# Banking Transaction Data Pipeline

An end-to-end batch data pipeline for banking transactions, built with Python and PostgreSQL
using the **Medallion architecture** (Bronze → Silver → Gold), with data quality checks,
rejected-record handling, audit logging and reconciliation at every layer.

> Built by a banking application-support professional (5 years) moving into data engineering.
> The design reflects production concerns: *what fails, how do we know, and can we prove the numbers match?*

## Architecture

```
Synthetic CSVs ──► BRONZE (raw, as-is) ──► SILVER (clean, typed) ──► GOLD (analytics)
 (Faker)            bronze.*                silver.*                 gold.*
                         │                      │                       │
                         └──── audit.load_log ──┴─ audit.reconciliation_log
                                   silver.rejected_records (bad rows + reason)
```

| Layer | What happens |
|---|---|
| Bronze | CSVs loaded as TEXT, plus `load_date` and `source_file`. Nothing is cleaned or dropped. |
| Silver | Dedup, type casting, standardisation. Every row ends up in `silver.transactions` **or** `silver.rejected_records` with a reason. |
| Gold | `daily_account_summary`, `branch_daily_volume`, `suspicious_transactions` (velocity + high-value rules). |

## Data quality & reconciliation

- Rejection reasons: `DUPLICATE_TXN_ID`, `NULL_AMOUNT`, `INVALID_AMOUNT_FORMAT`, `NEGATIVE_OR_ZERO_AMOUNT`, `INVALID_ACCOUNT`, `INVALID_TXN_TYPE`
- Bronze → Silver rule: `bronze_count = silver_count + rejected_count`
- Silver → Gold rule: transaction count **and** total amount must match
- Results are stored in `audit.reconciliation_log` (`MATCH` / `MISMATCH`); the pipeline exits non-zero on a mismatch.
- Every load is idempotent: re-running a date never creates duplicates.

## Tech stack

Python 3 · pandas · SQLAlchemy · PostgreSQL 16 · Faker · DBeaver

## Project structure

```
scripts/   generate_data.py, ingest_bronze.py, run_silver.py, run_gold.py, run_pipeline.py
sql/       02-07 DDL, transformations and reconciliation queries
data/      generated CSVs (git-ignored)
```

## How to run

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# create database + schemas once (bank_dw; bronze, silver, gold, audit)
$env:DB_URL = "postgresql+psycopg2://postgres:<password>@localhost:5432/bank_dw"

# generate + load 5 days end to end
python scripts/run_pipeline.py --start 2026-12-03 --end 2026-12-07 --generate
```

## Sample results (one day, 5,000 transactions)

- Bronze 5,262 → Silver 4,262 + Rejected 1,000 → `MATCH`
- Rejected: 250 duplicates, 250 invalid accounts, 250 negative amounts, 250 null amounts
- Suspicious: 12-transaction burst within 12 minutes flagged by the velocity rule

## Roadmap

- [ ] Airflow DAG (retries, failure alerts)
- [ ] PySpark version of the Silver transformation
- [ ] Dashboard (Metabase / Power BI)
- [ ] dbt tests / Great Expectations
- [ ] Cloud deployment

*(Add screenshots of the DBeaver results and dashboard here.)*
