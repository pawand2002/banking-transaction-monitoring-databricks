-- Landing table for real-time transaction events pushed with Zerobus Ingest.
-- Zerobus never creates or alters tables, so this runs once per environment (dev, prod).
-- Replace <catalog> and <schema> (dev schema is dev_<user>_banking_streaming, prod is banking_streaming).
-- Columns mirror the CSV transactions feed. txn_timestamp is sent by producers as epoch microseconds.
CREATE TABLE IF NOT EXISTS <catalog>.<schema>.transactions_stream_raw (
  transaction_id       STRING,
  account_id           STRING,
  txn_timestamp        TIMESTAMP,
  amount               DECIMAL(18,2),
  currency             STRING,
  channel              STRING,
  merchant_category    STRING,
  counterparty_country STRING,
  direction            STRING
)
COMMENT 'Real-time transaction events pushed by Zerobus Ingest; read as a stream by the bronze layer';
