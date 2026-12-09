-- GOLD: rule-based AML / fraud screening. One row per (transaction, rule that fired).
-- Thresholds are illustrative demo values - tune them with your compliance team.
CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.${gold_schema}.suspicious_transactions
COMMENT 'Transactions flagged by AML / fraud rules: large amount, high-risk country, structuring, velocity'
AS
WITH t AS (
  SELECT t.*, a.customer_id
  FROM ${catalog}.${silver_schema}.transactions_silver t
  LEFT JOIN ${catalog}.${silver_schema}.accounts_silver a USING (account_id)
),
structuring AS (
  -- 3+ cash deposits of 9,000-9,999.99 on one account within 7 days
  SELECT *, count(*) OVER (
      PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
      RANGE BETWEEN 604800 PRECEDING AND CURRENT ROW) AS n_recent
  FROM t
  WHERE direction = 'CREDIT' AND channel IN ('ATM', 'BRANCH') AND amount >= 9000 AND amount < 10000
),
velocity AS (
  -- 5+ card payments on one account within 10 minutes
  SELECT *, count(*) OVER (
      PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
      RANGE BETWEEN 600 PRECEDING AND CURRENT ROW) AS n_recent
  FROM t
  WHERE channel = 'CARD'
)
SELECT transaction_id, account_id, customer_id, txn_timestamp, amount, channel, counterparty_country,
       'LARGE_AMOUNT' AS rule_name, 'HIGH' AS severity
FROM t WHERE amount >= 50000
UNION ALL
SELECT transaction_id, account_id, customer_id, txn_timestamp, amount, channel, counterparty_country,
       'HIGH_RISK_COUNTRY', 'HIGH'
FROM t WHERE counterparty_country IN ('IR', 'KP', 'SY', 'MM')
UNION ALL
SELECT transaction_id, account_id, customer_id, txn_timestamp, amount, channel, counterparty_country,
       'STRUCTURING', 'HIGH'
FROM structuring WHERE n_recent >= 3
UNION ALL
SELECT transaction_id, account_id, customer_id, txn_timestamp, amount, channel, counterparty_country,
       'VELOCITY', 'MEDIUM'
FROM velocity WHERE n_recent >= 5;
