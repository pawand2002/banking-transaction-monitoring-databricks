-- SILVER: customers with full history (SCD Type 2). When risk rating, KYC status or country
-- changes, the old row is closed (__END_AT set) and a new current row is opened (__END_AT IS NULL).
CREATE TEMPORARY VIEW customers_valid AS
SELECT
  NULLIF(trim(customer_id), '')       AS customer_id,
  NULLIF(trim(first_name), '')        AS first_name,
  NULLIF(trim(last_name), '')         AS last_name,
  upper(NULLIF(trim(country), ''))    AS country,
  upper(NULLIF(trim(risk_rating), '')) AS risk_rating,
  upper(NULLIF(trim(kyc_status), '')) AS kyc_status,
  onboarding_date,
  updated_at
FROM STREAM(${catalog}.${bronze_schema}.customers_bronze)
WHERE NULLIF(trim(customer_id), '') IS NOT NULL;

CREATE OR REFRESH STREAMING TABLE ${catalog}.${silver_schema}.customers_silver
COMMENT 'Customer master with history of risk rating / KYC changes (SCD Type 2)';

CREATE FLOW customers_silver_flow AS AUTO CDC INTO ${catalog}.${silver_schema}.customers_silver
FROM STREAM(customers_valid)
KEYS (customer_id)
SEQUENCE BY updated_at
STORED AS SCD TYPE 2
TRACK HISTORY ON risk_rating, kyc_status, country;
