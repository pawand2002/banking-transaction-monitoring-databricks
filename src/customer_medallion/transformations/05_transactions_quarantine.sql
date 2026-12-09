-- SILVER (quarantine): every raw transaction that broke a blocking rule, with the reason.
CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.transactions_quarantine
COMMENT 'Transactions rejected by validation, with failure reasons, for investigation'
AS
SELECT
  *,
  concat_ws('; ',
    CASE WHEN NULLIF(trim(account_id), '') IS NULL THEN 'missing account_id' END,
    CASE WHEN amount IS NULL THEN 'missing amount'
         WHEN amount <= 0 THEN 'non-positive amount' END,
    CASE WHEN txn_timestamp IS NULL THEN 'missing timestamp' END
  ) AS failure_reasons
FROM STREAM(${catalog}.${bronze_schema}.transactions_bronze)
WHERE NULLIF(trim(account_id), '') IS NULL
   OR amount IS NULL OR amount <= 0
   OR txn_timestamp IS NULL;
