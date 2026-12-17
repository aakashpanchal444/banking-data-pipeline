-- Silver layer tables (run once; safe to re-run)
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS silver.branches (
    branch_id    VARCHAR(10) PRIMARY KEY,
    branch_name  VARCHAR(100),
    city         VARCHAR(100),
    ifsc         VARCHAR(20),
    load_date    DATE
);

CREATE TABLE IF NOT EXISTS silver.customers (
    customer_id  VARCHAR(20) PRIMARY KEY,
    name         VARCHAR(150),
    dob          DATE,
    phone        VARCHAR(50),
    city         VARCHAR(100),
    kyc_status   VARCHAR(20),
    load_date    DATE
);

CREATE TABLE IF NOT EXISTS silver.accounts (
    account_id    VARCHAR(20) PRIMARY KEY,
    customer_id   VARCHAR(20),
    branch_id     VARCHAR(10),
    account_type  VARCHAR(20),
    opening_date  DATE,
    balance       NUMERIC(16,2),
    status        VARCHAR(20),
    load_date     DATE
);

CREATE TABLE IF NOT EXISTS silver.transactions (
    txn_id         VARCHAR(40) PRIMARY KEY,
    account_id     VARCHAR(20),
    txn_type       VARCHAR(10),
    channel        VARCHAR(20),
    amount         NUMERIC(16,2),
    txn_timestamp  TIMESTAMP,
    status         VARCHAR(20),
    load_date      DATE
);

CREATE TABLE IF NOT EXISTS silver.rejected_records (
    reject_id      SERIAL PRIMARY KEY,
    source_table   VARCHAR(50),
    record_key     VARCHAR(100),
    reject_reason  VARCHAR(50),
    raw_record     JSONB,
    load_date      DATE,
    rejected_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit.reconciliation_log (
    recon_id        SERIAL PRIMARY KEY,
    table_name      VARCHAR(50),
    load_date       DATE,
    bronze_count    INTEGER,
    silver_count    INTEGER,
    rejected_count  INTEGER,
    difference      INTEGER,
    status          VARCHAR(10),
    checked_at      TIMESTAMP DEFAULT NOW()
);
