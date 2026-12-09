-- GOLD: data quality scorecard across the pipeline, one metric per row.
CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.${gold_schema}.banking_data_quality
COMMENT 'Row counts and data quality metrics for every layer of the banking pipeline'
AS
SELECT metric, CAST(value AS BIGINT) AS value FROM (
  SELECT 'customers_bronze_rows' AS metric, count(*) AS value FROM ${catalog}.${bronze_schema}.customers_bronze
  UNION ALL SELECT 'customers_silver_current_rows', count(*) FROM ${catalog}.${silver_schema}.customers_silver WHERE __END_AT IS NULL
  UNION ALL SELECT 'customers_silver_total_rows_incl_history', count(*) FROM ${catalog}.${silver_schema}.customers_silver
  UNION ALL SELECT 'customers_with_history', count(*) FROM ${catalog}.${silver_schema}.customers_silver WHERE __END_AT IS NOT NULL
  UNION ALL SELECT 'accounts_bronze_rows', count(*) FROM ${catalog}.${bronze_schema}.accounts_bronze
  UNION ALL SELECT 'accounts_silver_rows', count(*) FROM ${catalog}.${silver_schema}.accounts_silver
  UNION ALL SELECT 'transactions_bronze_rows', count(*) FROM ${catalog}.${bronze_schema}.transactions_bronze
  UNION ALL SELECT 'transactions_quarantined_rows', count(*) FROM ${catalog}.${silver_schema}.transactions_quarantine
  UNION ALL SELECT 'transactions_silver_rows', count(*) FROM ${catalog}.${silver_schema}.transactions_silver
  UNION ALL SELECT 'duplicate_rows_removed',
    (SELECT count(*) FROM ${catalog}.${silver_schema}.transactions_valid) - (SELECT count(*) FROM ${catalog}.${silver_schema}.transactions_silver)
  UNION ALL SELECT 'orphan_transactions',
    (SELECT count(*) FROM ${catalog}.${silver_schema}.transactions_silver t
       LEFT ANTI JOIN ${catalog}.${silver_schema}.accounts_silver a ON t.account_id = a.account_id)
  UNION ALL SELECT 'suspicious_total', count(*) FROM ${catalog}.${gold_schema}.suspicious_transactions
  UNION ALL SELECT concat('suspicious_', rule_name), count(*) FROM ${catalog}.${gold_schema}.suspicious_transactions GROUP BY rule_name
  UNION ALL SELECT 'customers_active_without_valid_kyc', count(*) FROM ${catalog}.${gold_schema}.customer_360 WHERE active_without_valid_kyc
);
