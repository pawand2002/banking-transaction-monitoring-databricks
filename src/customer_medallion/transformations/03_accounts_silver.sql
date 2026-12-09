-- SILVER: one current row per account (SCD Type 1, latest file wins).
CREATE TEMPORARY VIEW accounts_valid AS
SELECT
  NULLIF(trim(account_id), '')        AS account_id,
  NULLIF(trim(customer_id), '')       AS customer_id,
  upper(NULLIF(trim(account_type), '')) AS account_type,
  upper(NULLIF(trim(status), ''))     AS status,
  opening_balance,
  opened_date,
  source_file_modified_at,
  ingested_at
FROM STREAM(${catalog}.${bronze_schema}.accounts_bronze)
WHERE NULLIF(trim(account_id), '') IS NOT NULL
  AND NULLIF(trim(customer_id), '') IS NOT NULL;

CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.accounts_silver
COMMENT 'Current account records, one row per account_id';

CREATE FLOW accounts_silver_flow AS AUTO CDC INTO ${catalog}.${silver_schema}.accounts_silver
FROM STREAM(accounts_valid)
KEYS (account_id)
SEQUENCE BY STRUCT(source_file_modified_at, ingested_at)
STORED AS SCD TYPE 1;
