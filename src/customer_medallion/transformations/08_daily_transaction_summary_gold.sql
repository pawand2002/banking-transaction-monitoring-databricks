-- GOLD: daily volumes by channel and direction. Keeps the dimensions analysts slice by.
CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.${gold_schema}.daily_transaction_summary
COMMENT 'Daily transaction count and value by channel, direction and currency'
AS
SELECT
  CAST(txn_timestamp AS DATE) AS txn_date,
  channel,
  direction,
  currency,
  count(*) AS txn_count,
  round(sum(amount), 2) AS total_amount,
  round(avg(amount), 2) AS avg_amount,
  max(amount) AS max_amount
FROM ${catalog}.${silver_schema}.transactions_silver
GROUP BY CAST(txn_timestamp AS DATE), channel, direction, currency;
