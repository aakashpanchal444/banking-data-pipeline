-- Bronze vs Silver reconciliation. Parameter: %(load_date)s
-- Rule: bronze_count = silver_count + rejected_count
DELETE FROM audit.reconciliation_log
WHERE load_date = %(load_date)s AND table_name = 'transactions';

INSERT INTO audit.reconciliation_log
    (table_name, load_date, bronze_count, silver_count, rejected_count, difference, status)
SELECT 'transactions', %(load_date)s::date, b.cnt, s.cnt, r.cnt,
       b.cnt - (s.cnt + r.cnt),
       CASE WHEN b.cnt = s.cnt + r.cnt THEN 'MATCH' ELSE 'MISMATCH' END
FROM (SELECT COUNT(*) cnt FROM bronze.transactions     WHERE load_date = %(load_date)s) b,
     (SELECT COUNT(*) cnt FROM silver.transactions     WHERE load_date = %(load_date)s) s,
     (SELECT COUNT(*) cnt FROM silver.rejected_records WHERE load_date = %(load_date)s
                                                         AND source_table = 'transactions') r;