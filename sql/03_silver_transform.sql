-- Bronze -> Silver for one load_date. Parameter: %(load_date)s
-- Safe to re-run: deletes this date's silver/rejected rows first.

-- ---------- Dimensions: dedupe + cast + trim ----------
DELETE FROM silver.branches  WHERE load_date = %(load_date)s;
DELETE FROM silver.customers WHERE load_date = %(load_date)s;
DELETE FROM silver.accounts  WHERE load_date = %(load_date)s;

INSERT INTO silver.branches
SELECT branch_id, TRIM(branch_name), TRIM(city), UPPER(TRIM(ifsc)), load_date::date
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY branch_id ORDER BY source_file) AS rn
    FROM bronze.branches WHERE load_date = %(load_date)s
) s WHERE rn = 1
ON CONFLICT (branch_id) DO UPDATE SET
    branch_name = EXCLUDED.branch_name, city = EXCLUDED.city,
    ifsc = EXCLUDED.ifsc, load_date = EXCLUDED.load_date;

INSERT INTO silver.customers
SELECT customer_id, INITCAP(TRIM(name)), dob::date, TRIM(phone), TRIM(city),
       UPPER(TRIM(kyc_status)), load_date::date
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY source_file) AS rn
    FROM bronze.customers WHERE load_date = %(load_date)s
) s WHERE rn = 1
ON CONFLICT (customer_id) DO UPDATE SET
    name = EXCLUDED.name, dob = EXCLUDED.dob, phone = EXCLUDED.phone,
    city = EXCLUDED.city, kyc_status = EXCLUDED.kyc_status, load_date = EXCLUDED.load_date;

INSERT INTO silver.accounts
SELECT account_id, customer_id, branch_id, UPPER(TRIM(account_type)),
       opening_date::date, balance::numeric(16,2), UPPER(TRIM(status)), load_date::date
FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY source_file) AS rn
    FROM bronze.accounts WHERE load_date = %(load_date)s
) s WHERE rn = 1
ON CONFLICT (account_id) DO UPDATE SET
    customer_id = EXCLUDED.customer_id, branch_id = EXCLUDED.branch_id,
    account_type = EXCLUDED.account_type, opening_date = EXCLUDED.opening_date,
    balance = EXCLUDED.balance, status = EXCLUDED.status, load_date = EXCLUDED.load_date;

-- ---------- Transactions: classify every row exactly once ----------
DELETE FROM silver.transactions     WHERE load_date = %(load_date)s;
DELETE FROM silver.rejected_records WHERE load_date = %(load_date)s
                                      AND source_table = 'transactions';

CREATE TEMP TABLE tmp_txn_classified ON COMMIT DROP AS
SELECT
    b.*,
    CASE
        WHEN b.rn > 1                                             THEN 'DUPLICATE_TXN_ID'
        WHEN b.amount IS NULL                                     THEN 'NULL_AMOUNT'
        WHEN b.amount !~ '^-?[0-9]+(\.[0-9]+)?$'                  THEN 'INVALID_AMOUNT_FORMAT'
        WHEN b.amount::numeric <= 0                               THEN 'NEGATIVE_OR_ZERO_AMOUNT'
        WHEN a.account_id IS NULL                                 THEN 'INVALID_ACCOUNT'
        WHEN UPPER(TRIM(b.txn_type)) NOT IN ('DEBIT', 'CREDIT')   THEN 'INVALID_TXN_TYPE'
        ELSE NULL
    END AS reject_reason
FROM (
    SELECT t.*, ROW_NUMBER() OVER (PARTITION BY txn_id ORDER BY source_file) AS rn
    FROM bronze.transactions t
    WHERE load_date = %(load_date)s
) b
LEFT JOIN silver.accounts a ON a.account_id = b.account_id;

INSERT INTO silver.transactions
SELECT txn_id, account_id, UPPER(TRIM(txn_type)), UPPER(TRIM(channel)),
       amount::numeric(16,2), txn_timestamp::timestamp, UPPER(TRIM(status)),
       load_date::date
FROM tmp_txn_classified
WHERE reject_reason IS NULL;

INSERT INTO silver.rejected_records (source_table, record_key, reject_reason, raw_record, load_date)
SELECT 'transactions', txn_id, reject_reason,
       to_jsonb(c) - 'rn' - 'reject_reason',
       load_date::date
FROM tmp_txn_classified c
WHERE reject_reason IS NOT NULL;
