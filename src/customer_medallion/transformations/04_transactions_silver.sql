-- SILVER (step 1): validate transactions. Rows that fail a DROP rule are removed here and are
-- captured, with reasons, in transactions_quarantine (next file).
CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.transactions_valid (
  CONSTRAINT account_present   EXPECT (account_id IS NOT NULL)        ON VIOLATION DROP ROW,
  CONSTRAINT amount_positive   EXPECT (amount > 0)                    ON VIOLATION DROP ROW,
  CONSTRAINT timestamp_present EXPECT (txn_timestamp IS NOT NULL)     ON VIOLATION DROP ROW,
  CONSTRAINT channel_known     EXPECT (channel IN ('CARD','ONLINE','ATM','BRANCH','WIRE')),
  CONSTRAINT direction_known   EXPECT (direction IN ('DEBIT','CREDIT'))
)
COMMENT 'Validated transactions (may still contain duplicates)'
AS
SELECT
  NULLIF(trim(transaction_id), '')          AS transaction_id,
  NULLIF(trim(account_id), '')              AS account_id,
  txn_timestamp,
  amount,
  upper(NULLIF(trim(currency), ''))         AS currency,
  upper(NULLIF(trim(channel), ''))          AS channel,
  upper(NULLIF(trim(merchant_category), '')) AS merchant_category,
  upper(NULLIF(trim(counterparty_country), '')) AS counterparty_country,
  upper(NULLIF(trim(direction), ''))        AS direction,
  source_file_modified_at,
  ingested_at
FROM STREAM(${catalog}.${bronze_schema}.transactions_bronze);

-- SILVER (step 2): remove duplicate transaction_ids. Auto CDC (SCD Type 1) keeps one row per id.
CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.transactions_silver
COMMENT 'Deduplicated, validated transactions: one row per transaction_id';

CREATE FLOW transactions_silver_flow AS AUTO CDC INTO ${catalog}.${silver_schema}.transactions_silver
FROM STREAM(${catalog}.${silver_schema}.transactions_valid)
KEYS (transaction_id)
SEQUENCE BY STRUCT(source_file_modified_at, ingested_at)
STORED AS SCD TYPE 1;
