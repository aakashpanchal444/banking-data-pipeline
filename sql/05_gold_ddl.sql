-- Gold layer tables (run once; safe to re-run)
CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.daily_account_summary (
    summary_date    DATE,
    account_id      VARCHAR(20),
    customer_id     VARCHAR(20),
    branch_id       VARCHAR(10),
    txn_count       INTEGER,
    debit_count     INTEGER,
    credit_count    INTEGER,
    total_debit     NUMERIC(18,2),
    total_credit    NUMERIC(18,2),
    net_amount      NUMERIC(18,2),
    failed_count    INTEGER,
    load_date       DATE,
    PRIMARY KEY (summary_date, account_id)
);

CREATE TABLE IF NOT EXISTS gold.branch_daily_volume (
    summary_date    DATE,
    branch_id       VARCHAR(10),
    branch_name     VARCHAR(100),
    city            VARCHAR(100),
    txn_count       INTEGER,
    total_amount    NUMERIC(18,2),
    avg_amount      NUMERIC(18,2),
    unique_accounts INTEGER,
    load_date       DATE,
    PRIMARY KEY (summary_date, branch_id)
);

CREATE TABLE IF NOT EXISTS gold.suspicious_transactions (
    txn_id          VARCHAR(40),
    account_id      VARCHAR(20),
    txn_timestamp   TIMESTAMP,
    amount          NUMERIC(16,2),
    channel         VARCHAR(20),
    rule_name       VARCHAR(30),
    rule_detail     VARCHAR(200),
    load_date       DATE,
    flagged_at      TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (txn_id, rule_name)
);