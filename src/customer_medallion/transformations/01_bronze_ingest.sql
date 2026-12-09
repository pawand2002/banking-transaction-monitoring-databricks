-- BRONZE: three feeds ingested incrementally with Auto Loader, kept exactly as received.
-- Published to the pipeline's default schema (bronze). IDs are read as STRING so blank or
-- malformed IDs are preserved and can be reported instead of silently dropped.

CREATE OR REFRESH STREAMING TABLE customers_bronze
COMMENT 'Raw customer master records (KYC / risk attributes) with ingestion metadata'
AS
SELECT *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS source_file_modified_at,
  current_timestamp() AS ingested_at
FROM STREAM read_files('${landing_path}customers/', format => 'csv', header => 'true',
                       schemaHints => 'customer_id STRING, updated_at TIMESTAMP');

CREATE OR REFRESH STREAMING TABLE accounts_bronze
COMMENT 'Raw account records with ingestion metadata'
AS
SELECT *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS source_file_modified_at,
  current_timestamp() AS ingested_at
FROM STREAM read_files('${landing_path}accounts/', format => 'csv', header => 'true',
                       schemaHints => 'account_id STRING, customer_id STRING, opening_balance DECIMAL(18,2)');

CREATE OR REFRESH STREAMING TABLE transactions_bronze
COMMENT 'Raw card / ATM / branch / wire transactions with ingestion metadata'
AS
SELECT *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS source_file_modified_at,
  current_timestamp() AS ingested_at
FROM STREAM read_files('${landing_path}transactions/', format => 'csv', header => 'true',
                       schemaHints => 'transaction_id STRING, account_id STRING, amount DECIMAL(18,2), txn_timestamp TIMESTAMP');
