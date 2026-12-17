-- Silver -> Gold for one load_date. Parameter: %(load_date)s
-- Safe to re-run: deletes this load_date's gold rows first.

DELETE FROM gold.daily_account_summary   WHERE load_date = %(load_date)s;
DELETE FROM gold.branch_daily_volume     WHERE load_date = %(load_date)s;
DELETE FROM gold.suspicious_transactions WHERE load_date = %(load_date)s;

-- ---------- 1. Daily summary per account ----------
INSERT INTO gold.daily_account_summary
SELECT
    t.txn_timestamp::date                                        AS summary_date,
    t.account_id,
    a.customer_id,
    a.branch_id,
    COUNT(*)                                                     AS txn_count,
    COUNT(*) FILTER (WHERE t.txn_type = 'DEBIT')                 AS debit_count,
    COUNT(*) FILTER (WHERE t.txn_type = 'CREDIT')                AS credit_count,
    COALESCE(SUM(t.amount) FILTER (WHERE t.txn_type = 'DEBIT'),  0) AS total_debit,
    COALESCE(SUM(t.amount) FILTER (WHERE t.txn_type = 'CREDIT'), 0) AS total_credit,
    COALESCE(SUM(t.amount) FILTER (WHERE t.txn_type = 'CREDIT'), 0)
      - COALESCE(SUM(t.amount) FILTER (WHERE t.txn_type = 'DEBIT'), 0) AS net_amount,
    COUNT(*) FILTER (WHERE t.status = 'FAILED')                  AS failed_count,
    %(load_date)s::date                                          AS load_date
FROM silver.transactions t
JOIN silver.accounts a ON a.account_id = t.account_id
WHERE t.load_date = %(load_date)s
GROUP BY t.txn_timestamp::date, t.account_id, a.customer_id, a.branch_id;

-- ---------- 2. Branch-wise daily volume ----------
INSERT INTO gold.branch_daily_volume
SELECT
    t.txn_timestamp::date,
    a.branch_id,
    b.branch_name,
    b.city,
    COUNT(*),
    SUM(t.amount),
    ROUND(AVG(t.amount), 2),
    COUNT(DISTINCT t.account_id),
    %(load_date)s::date
FROM silver.transactions t
JOIN silver.accounts a ON a.account_id = t.account_id
LEFT JOIN silver.branches b ON b.branch_id = a.branch_id
WHERE t.load_date = %(load_date)s
GROUP BY t.txn_timestamp::date, a.branch_id, b.branch_name, b.city;

-- ---------- 3. Suspicious transactions ----------
-- Rule 1: VELOCITY - 10 or more transactions on one account within any 1 hour.
-- Step A finds the "trigger" txns (the 10th+ txn inside a rolling 1-hour window).
-- Step B flags EVERY txn in that hour, so the whole burst is reported.
INSERT INTO gold.suspicious_transactions
    (txn_id, account_id, txn_timestamp, amount, channel, rule_name, rule_detail, load_date)
WITH windowed AS (
    SELECT account_id, txn_timestamp,
           COUNT(*) OVER (
               PARTITION BY account_id
               ORDER BY txn_timestamp
               RANGE BETWEEN INTERVAL '1 hour' PRECEDING AND CURRENT ROW
           ) AS txn_in_last_hour
    FROM silver.transactions
    WHERE load_date = %(load_date)s
),
triggers AS (
    SELECT account_id, txn_timestamp AS trigger_ts
    FROM windowed
    WHERE txn_in_last_hour >= 10
)
SELECT DISTINCT t.txn_id, t.account_id, t.txn_timestamp, t.amount, t.channel,
       'VELOCITY',
       'part of a burst of 10+ txns within 1 hour',
       %(load_date)s::date
FROM silver.transactions t
JOIN triggers g
  ON g.account_id = t.account_id
 AND t.txn_timestamp BETWEEN g.trigger_ts - INTERVAL '1 hour' AND g.trigger_ts
WHERE t.load_date = %(load_date)s;

-- Rule 2: HIGH_VALUE - single transaction of 50,000 or more
INSERT INTO gold.suspicious_transactions
    (txn_id, account_id, txn_timestamp, amount, channel, rule_name, rule_detail, load_date)
SELECT txn_id, account_id, txn_timestamp, amount, channel,
       'HIGH_VALUE',
       'amount >= 50000',
       %(load_date)s::date
FROM silver.transactions
WHERE load_date = %(load_date)s AND amount >= 50000
ON CONFLICT (txn_id, rule_name) DO NOTHING;
