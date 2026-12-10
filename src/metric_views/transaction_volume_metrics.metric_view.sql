-- Governed transaction volume KPIs. One fact source: daily_transaction_summary (daily grain).
-- The catalog and schema placeholders are filled in by scripts/deploy_metric_views-2026-12-09.py.
CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.transaction_volume_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {{catalog}}.{{schema}}.daily_transaction_summary
comment: "Transaction volume and value by day, channel, direction and currency. Deduplicated, validated transactions only. Synthetic data."
dimensions:
  - name: Transaction Date
    expr: txn_date
    comment: "Calendar date of the transactions"
    display_name: Date
    synonyms: ["day", "date"]
  - name: Channel
    expr: channel
    comment: "Channel: CARD, ATM, BRANCH, ONLINE or WIRE"
    display_name: Channel
    synonyms: ["payment channel"]
  - name: Direction
    expr: direction
    comment: "DEBIT (money out) or CREDIT (money in)"
    display_name: Direction
    synonyms: ["debit or credit", "money in or out"]
  - name: Currency
    expr: currency
    comment: "Currency code of the transactions (all USD in the sample data)"
    display_name: Currency
    synonyms: ["ccy"]
measures:
  - name: Transactions
    expr: SUM(txn_count)
    comment: "Number of validated transactions"
    display_name: Transactions
    synonyms: ["transaction count", "volume", "number of transactions"]
  - name: Transaction Value
    expr: SUM(total_amount)
    comment: "Total value of transactions in USD"
    display_name: Transaction Value
    synonyms: ["total amount", "total value", "turnover"]
    format:
      type: currency
      currency_code: USD
      decimal_places:
        type: max
        places: 2
  - name: Average Transaction Value
    expr: SUM(total_amount) / SUM(txn_count)
    comment: "Average value per transaction in USD"
    display_name: Average Transaction Value
    synonyms: ["average ticket", "average amount"]
    format:
      type: currency
      currency_code: USD
      decimal_places:
        type: max
        places: 2
  - name: Largest Transaction
    expr: MAX(max_amount)
    comment: "Largest single transaction in USD"
    display_name: Largest Transaction
    synonyms: ["biggest transaction", "max amount"]
    format:
      type: currency
      currency_code: USD
      decimal_places:
        type: max
        places: 2
$$
