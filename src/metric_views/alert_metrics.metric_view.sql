-- Governed alert KPIs for AML / fraud monitoring. One fact source: suspicious_transactions.
-- The catalog and schema placeholders are filled in by scripts/deploy_metric_views-2026-12-09.py.
CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.alert_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {{catalog}}.{{schema}}.suspicious_transactions
comment: "Alert KPIs from the AML / fraud rules (large amount, high-risk country, structuring, velocity). One row per transaction per rule that fired. Synthetic data."
joins:
  - name: dim_customer
    source: {{catalog}}.{{schema}}.customer_360
    'on': source.customer_id = dim_customer.customer_id
dimensions:
  - name: Rule Name
    expr: rule_name
    comment: "Rule that flagged the transaction: LARGE_AMOUNT, HIGH_RISK_COUNTRY, STRUCTURING or VELOCITY"
    display_name: Rule
    synonyms: ["alert type", "detection rule", "scenario"]
  - name: Severity
    expr: severity
    comment: "Alert severity: HIGH or MEDIUM"
    display_name: Severity
    synonyms: ["priority", "alert level"]
  - name: Channel
    expr: channel
    comment: "Channel of the flagged transaction: CARD, ATM, BRANCH, ONLINE or WIRE"
    display_name: Channel
    synonyms: ["payment channel"]
  - name: Counterparty Country
    expr: counterparty_country
    comment: "Two-letter country code of the other party to the transaction"
    display_name: Counterparty Country
    synonyms: ["destination country", "beneficiary country"]
  - name: Alert Date
    expr: CAST(txn_timestamp AS DATE)
    comment: "Date of the flagged transaction"
    display_name: Alert Date
    synonyms: ["transaction date", "date flagged"]
  - name: Customer ID
    expr: customer_id
    comment: "Customer who owns the account that made the flagged transaction"
    display_name: Customer ID
    synonyms: ["customer", "client id"]
  - name: Account ID
    expr: account_id
    comment: "Account that made the flagged transaction"
    display_name: Account ID
    synonyms: ["account"]
  - name: Risk Rating
    expr: dim_customer.risk_rating
    comment: "Current customer risk rating: LOW, MEDIUM or HIGH"
    display_name: Risk Rating
    synonyms: ["customer risk", "risk level"]
  - name: KYC Status
    expr: dim_customer.kyc_status
    comment: "Current KYC status: VERIFIED, PENDING or EXPIRED"
    display_name: KYC Status
    synonyms: ["know your customer status", "KYC"]
  - name: Customer Country
    expr: dim_customer.country
    comment: "Country of residence of the customer (two-letter code)"
    display_name: Customer Country
    synonyms: ["home country"]
measures:
  - name: Alert Count
    expr: COUNT(1)
    comment: "Number of alerts. A transaction that fires two rules counts twice."
    display_name: Alerts
    synonyms: ["number of alerts", "suspicious transactions", "flags"]
  - name: Flagged Value
    expr: SUM(amount)
    comment: "Total amount of flagged transactions in USD"
    display_name: Flagged Value
    synonyms: ["flagged amount", "suspicious value", "amount at risk"]
    format:
      type: currency
      currency_code: USD
      decimal_places:
        type: max
        places: 2
  - name: Average Alert Amount
    expr: AVG(amount)
    comment: "Average amount per alert in USD"
    display_name: Average Alert Amount
    synonyms: ["average flagged amount"]
    format:
      type: currency
      currency_code: USD
      decimal_places:
        type: max
        places: 2
  - name: High Severity Alerts
    expr: COUNT(1) FILTER (WHERE severity = 'HIGH')
    comment: "Number of alerts with HIGH severity"
    display_name: High Severity Alerts
    synonyms: ["critical alerts", "high priority alerts"]
  - name: Customers With Alerts
    expr: COUNT(DISTINCT customer_id)
    comment: "Distinct customers with at least one alert in the selected slice. Do not add this across groups: a customer in two groups is counted in both."
    display_name: Customers With Alerts
    synonyms: ["alerted customers", "flagged customers"]
$$
