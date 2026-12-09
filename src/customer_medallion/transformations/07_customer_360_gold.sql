-- GOLD: one row per current customer - profile, accounts, activity and alert counts.
-- Uses only the CURRENT version of each customer from the SCD Type 2 table (__END_AT IS NULL).
CREATE OR REFRESH MATERIALIZED VIEW ${catalog}.${gold_schema}.customer_360
COMMENT 'Customer 360: profile, risk rating, KYC, accounts, transaction activity and alerts'
AS
WITH cust AS (
  SELECT customer_id, first_name, last_name, country, risk_rating, kyc_status, onboarding_date
  FROM ${catalog}.${silver_schema}.customers_silver
  WHERE __END_AT IS NULL
),
acc AS (
  SELECT customer_id, count(*) AS num_accounts, sum(opening_balance) AS total_opening_balance
  FROM ${catalog}.${silver_schema}.accounts_silver
  GROUP BY customer_id
),
act AS (
  SELECT a.customer_id,
         count(*) AS txn_count,
         sum(CASE WHEN t.direction = 'DEBIT'  THEN t.amount ELSE 0 END) AS total_debits,
         sum(CASE WHEN t.direction = 'CREDIT' THEN t.amount ELSE 0 END) AS total_credits,
         max(t.txn_timestamp) AS last_txn_at
  FROM ${catalog}.${silver_schema}.transactions_silver t
  JOIN ${catalog}.${silver_schema}.accounts_silver a USING (account_id)
  GROUP BY a.customer_id
),
alerts AS (
  SELECT customer_id, count(*) AS alert_count, count(DISTINCT rule_name) AS distinct_rules
  FROM ${catalog}.${gold_schema}.suspicious_transactions
  GROUP BY customer_id
)
SELECT c.*,
       coalesce(acc.num_accounts, 0)          AS num_accounts,
       coalesce(acc.total_opening_balance, 0) AS total_opening_balance,
       coalesce(act.txn_count, 0)             AS txn_count,
       coalesce(act.total_debits, 0)          AS total_debits,
       coalesce(act.total_credits, 0)         AS total_credits,
       act.last_txn_at,
       coalesce(alerts.alert_count, 0)        AS alert_count,
       coalesce(alerts.distinct_rules, 0)     AS distinct_alert_rules,
       (c.kyc_status <> 'VERIFIED' AND coalesce(act.txn_count, 0) > 0) AS active_without_valid_kyc
FROM cust c
LEFT JOIN acc    ON c.customer_id = acc.customer_id
LEFT JOIN act    ON c.customer_id = act.customer_id
LEFT JOIN alerts ON c.customer_id = alerts.customer_id;
