-- BRONZE (streaming feed): real-time transactions pushed by Zerobus Ingest.
-- A second append flow into the same transactions_bronze table that the CSV Auto Loader feed fills,
-- so silver, quarantine, gold, the dashboard and Genie see both feeds without any change.
-- The landing table (transactions_stream_raw) is created once per environment, outside the pipeline,
-- because Zerobus never creates or alters tables (see src/streaming/).
CREATE FLOW transactions_stream_flow AS
INSERT INTO ${catalog}.${bronze_schema}.transactions_bronze BY NAME
SELECT
  transaction_id,
  account_id,
  txn_timestamp,
  amount,
  currency,
  channel,
  merchant_category,
  counterparty_country,
  direction,
  CAST(NULL AS STRING)       AS _rescued_data,
  'zerobus:${catalog}.${stream_schema}.transactions_stream_raw' AS source_file,
  current_timestamp()        AS source_file_modified_at,
  current_timestamp()        AS ingested_at
FROM STREAM(${catalog}.${stream_schema}.transactions_stream_raw);
