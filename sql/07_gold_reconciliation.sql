-- Silver vs Gold reconciliation. Parameter: %(load_date)s
-- Rule: every silver transaction must be counted in gold.daily_account_summary,
--       and total amounts must match.
DELETE FROM audit.reconciliation_log
WHERE load_date = %(load_date)s AND table_name = 'gold.daily_account_summary';

INSERT INTO audit.reconciliation_log
    (table_name, load_date, bronze_count, silver_count, rejected_count, difference, status)
SELECT 'gold.daily_account_summary', %(load_date)s::date,
       s.cnt, g.cnt, 0, s.cnt - g.cnt,
       CASE WHEN s.cnt = g.cnt AND s.amt = g.amt THEN 'MATCH' ELSE 'MISMATCH' END
FROM (SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS amt
      FROM silver.transactions WHERE load_date = %(load_date)s) s,
     (SELECT COALESCE(SUM(txn_count), 0) AS cnt,
             COALESCE(SUM(total_debit + total_credit), 0) AS amt
      FROM gold.daily_account_summary WHERE load_date = %(load_date)s) g;
-- NOTE: in this table, "bronze_count" column holds the upstream (silver) count
--       and "silver_count" holds the downstream (gold) count.
