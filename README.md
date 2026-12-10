[![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logoColor=white)](https://claude.com/claude-code)
[![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://databricks.com)
[![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)](https://spark.apache.org)
[![Delta Lake](https://img.shields.io/badge/Delta_Lake-00ADD8?style=for-the-badge&logo=delta&logoColor=white)](https://delta.io)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
![Lakeflow](https://img.shields.io/badge/Lakeflow-SDP-red)
![Auto CDC](https://img.shields.io/badge/Auto-CDC-orange)
![Asset Bundles](https://img.shields.io/badge/Asset-Bundles-purple)
[![Unity Catalog](https://img.shields.io/badge/Governance-Unity%20Catalog-green)](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)


# Banking Transaction Monitoring on Databricks

An end-to-end **banking lakehouse** for detecting suspicious activity and maintaining trusted customer and transaction data. The project uses **Lakeflow Spark Declarative Pipelines**, **Delta Lake**, **Unity Catalog**, and **Databricks Asset Bundles** to implement a Bronze-Silver-Gold medallion architecture.

> **Portfolio project:** all customer, account, and transaction data is synthetic. Detection thresholds are illustrative demo values, not approved AML or fraud policies.

## Project at a glance

| Area | Implementation |
|---|---|
| Architecture | Bronze, Silver, and Gold medallion pipeline |
| Ingestion | Auto Loader from date-stamped CSV files in a Unity Catalog volume |
| Data history | SCD Type 2 customer history and SCD Type 1 account state |
| Data quality | Pipeline expectations, quarantine, orphan counts, and a quality scorecard |
| Monitoring | Large amount, high-risk country, structuring, and velocity rules |
| Deployment | Databricks Asset Bundles with separate dev and prod targets |
| Validation | 15 recorded metrics matched in both dev and prod |

## Skills demonstrated

- SQL-based Lakeflow Spark Declarative Pipeline development
- Auto Loader and Delta Lake streaming tables
- Auto CDC with SCD Type 1 and SCD Type 2 patterns
- Unity Catalog schemas, volumes, and governed data assets
- Databricks Asset Bundle deployment
- Data-quality expectations and rejected-record quarantine
- Rule-based AML and fraud screening
- Synthetic-data generation and result validation

## Why this project exists

Banks need to identify suspicious activity, demonstrate that data is trustworthy, and preserve historical customer context for each transaction. This project provides a working analytics and monitoring pattern that addresses four core needs:

| Business need | Pipeline output |
|---|---|
| Detect suspicious transactions | `suspicious_transactions` |
| Preserve customer history | SCD Type 2 risk rating, KYC status, and country history |
| Improve trust in the data | Expectations, quarantine, and `banking_data_quality` |
| Create one customer view | `customer_360` combines profile, accounts, activity, and alerts |

## Medallion architecture

```mermaid
flowchart LR
    subgraph L[Landing volume]
        LC[customers/]
        LA[accounts/]
        LT[transactions/]
    end

    subgraph B["BRONZE - raw, as received"]
        BC[customers_bronze]
        BA[accounts_bronze]
        BT[transactions_bronze]
    end

    subgraph S["SILVER - cleaned and validated"]
        SC["customers_silver<br/>SCD Type 2 history"]
        SA["accounts_silver<br/>current account state"]
        SV["transactions_valid<br/>expectations applied"]
        ST["transactions_silver<br/>deduplicated"]
        SQ["transactions_quarantine<br/>rejected rows and reasons"]
    end

    subgraph G["GOLD - business ready"]
        GS[suspicious_transactions]
        G3[customer_360]
        GD[daily_transaction_summary]
        GQ[banking_data_quality]
    end

    LC -->|Auto Loader| BC
    LA -->|Auto Loader| BA
    LT -->|Auto Loader| BT

    BC -->|Auto CDC| SC
    BA -->|Auto CDC| SA
    BT --> SV
    BT --> SQ
    SV -->|Auto CDC| ST

    ST --> GS
    SA --> GS
    ST --> GD
    SC --> G3
    SA --> G3
    ST --> G3
    GS --> G3

    BC --> GQ
    BT --> GQ
    SQ --> GQ
    ST --> GQ
    GS --> GQ
    G3 --> GQ
```

| Layer | Schema | Dataset | Implementation | Purpose |
|---|---|---|---|---|
| Landing | Volume folder | `customers/`, `accounts/`, `transactions/` | Date-stamped CSV files | Separate source feeds |
| Bronze | `customer_bronze` | `customers_bronze`, `accounts_bronze`, `transactions_bronze` | Streaming tables with Auto Loader | Preserve raw rows and ingestion metadata |
| Silver | `customer_silver` | `customers_silver` | Streaming table with Auto CDC SCD Type 2 | Preserve historical customer risk, KYC, and country |
| Silver | `customer_silver` | `accounts_silver` | Streaming table with Auto CDC SCD Type 1 | Maintain current account state |
| Silver | `customer_silver` | `transactions_valid`, `transactions_silver` | Streaming tables | Apply expectations, then deduplicate by `transaction_id` |
| Silver | `customer_silver` | `transactions_quarantine` | Streaming table | Store rejected transactions and rejection reasons |
| Gold | `customer_gold` | `suspicious_transactions` | Materialized view | Apply AML and fraud rules |
| Gold | `customer_gold` | `customer_360` | Materialized view | Combine customer, account, activity, and alert data |
| Gold | `customer_gold` | `daily_transaction_summary` | Materialized view | Summarize volume and value by day, channel, and direction |
| Gold | `customer_gold` | `banking_data_quality` | Materialized view | Report row counts and quality metrics across the pipeline |

The compatibility schemas `customer_bronze`, `customer_silver`, and `customer_gold` are retained so existing deployments are not recreated.

## Key engineering decisions

- **SCD Type 2 for customers** preserves the historical risk, KYC, and country values that were valid for each transaction.
- **SCD Type 1 for accounts** keeps account metadata focused on the current state.
- **Expectations plus quarantine** preserve visibility into invalid transactions instead of silently dropping all context.
- **Deduplication after validation** produces one canonical silver transaction per `transaction_id`.
- **Date-stamped file names** prevent overwrites that Auto Loader might skip or reprocess unexpectedly.
- **A quality scorecard** makes pipeline health visible in one governed gold output.
- **Development names are prefixed** with `dev_<user>` so dev assets do not collide with production assets.

## Detection rules

These rules are demonstration logic, not approved AML or fraud policies.

| Rule | Fires when | Severity |
|---|---|---|
| `LARGE_AMOUNT` | A transaction is 50,000 or more | High |
| `HIGH_RISK_COUNTRY` | The counterparty country is IR, KP, SY, or MM | High |
| `STRUCTURING` | An account has 3 or more cash deposits from 9,000 to 9,999.99 within 7 days | High |
| `VELOCITY` | An account has 5 or more card payments within 10 minutes | Medium |

## Data quality behavior

- Transactions with no account, a missing or non-positive amount, or no timestamp are removed from silver and written to `transactions_quarantine` with reasons.
- Unknown channel or direction values raise warnings but retain the transaction.
- Duplicate `transaction_id` values are collapsed to one row.
- Transactions referencing an unknown account are retained and counted as orphans in the quality scorecard.

## Dashboard

An AI/BI (Lakeview) dashboard, **Banking Transaction Monitoring**, deploys with the bundle and reads the gold tables:

- **Overview:** KPIs (transactions, total value, suspicious alerts, customers with alerts), daily volume trend, alerts by rule, volume by channel and the most alerted customers, with date-range and channel filters.
- **Customers and data quality:** customers by risk rating, active customers without valid KYC, rejected transactions and the data quality scorecard.

It runs on a SQL warehouse looked up by name (`Serverless Starter Warehouse`); change it in [resources/banking_monitoring.dashboard.yml](resources/banking_monitoring.dashboard.yml) if yours differs.

## Genie agent

A Databricks Genie agent, **Banking Transaction Monitoring**, lets analysts ask plain-English questions of the gold layer. It is built on two governed Unity Catalog Metric Views and two tables:

- **Metric Views:** `alert_metrics` (alert count, flagged value, customers with alerts, by rule, severity, channel, country, risk rating and KYC status) and `transaction_volume_metrics` (transactions, value and largest transaction by day, channel and direction). Definitions are in [src/metric_views/](src/metric_views/).
- **Tables:** `customer_360` and `banking_data_quality`. Customer names are hidden, so answers use customer IDs.
- **Quality check:** eight benchmark questions with known answers (for example 57 alerts, 32 alerted customers, 16 active customers without valid KYC) all returned the expected result in both dev and prod.

Metric Views are not a native bundle resource, so [scripts/deploy_metric_views-2026-12-09.py](scripts/deploy_metric_views-2026-12-09.py) applies them, and [scripts/build_genie_agent-2026-12-09.py](scripts/build_genie_agent-2026-12-09.py) builds the agent definition. Genie answers are probabilistic, so review them before relying on them.

## Validation

The generator creates deterministic synthetic feeds plus [data/banking_synthetic-2026-12-09/expected_results.json](data/banking_synthetic-2026-12-09/expected_results.json).

The pipeline was deployed and run in both dev and prod. All 15 recorded metrics matched in both environments, including bronze ingestion, silver validation, quarantine, customer history, monitoring rules, customer 360, and data quality.

## Repository layout

- [databricks.yml](databricks.yml) - targets, catalog, and landing volume configuration
- [resources/unity_catalog.yml](resources/unity_catalog.yml) - schemas and volumes
- [resources/customer_medallion.pipeline.yml](resources/customer_medallion.pipeline.yml) - serverless Lakeflow pipeline
- [resources/customer_medallion.job.yml](resources/customer_medallion.job.yml) - pipeline refresh job
- [resources/banking_monitoring.dashboard.yml](resources/banking_monitoring.dashboard.yml) - AI/BI dashboard resource
- [src/dashboards/](src/dashboards/) - dashboard definition (`.lvdash.json`)
- [src/metric_views/](src/metric_views/) - Unity Catalog Metric View definitions
- [scripts/deploy_metric_views-2026-12-09.py](scripts/deploy_metric_views-2026-12-09.py) - applies the Metric Views
- [scripts/build_genie_agent-2026-12-09.py](scripts/build_genie_agent-2026-12-09.py) - builds the Genie agent definition
- [src/customer_medallion/transformations/](src/customer_medallion/transformations/) - SQL transformation files
- [scripts/generate_banking_data-2026-12-09.py](scripts/generate_banking_data-2026-12-09.py) - synthetic data generator
- [data/banking_synthetic-2026-12-09/](data/banking_synthetic-2026-12-09/) - generated CSVs and expected results

## Reproduce the solution

The commands below describe how to rerun this already-built solution in another Databricks workspace. The original project was created and executed through natural-language prompts with Claude Code.

### Prerequisites

- Databricks workspace with Unity Catalog enabled
- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html)
- Python for the synthetic data generator
- Permission to create schemas and volumes in the target catalog
- An existing Unity Catalog volume folder containing `customers/`, `accounts/`, and `transactions/` subfolders

### Steps

1. Authenticate with Databricks:

   ```bash
   databricks auth login --host <your-workspace-url>
   ```

2. Update the workspace URL in both targets in [databricks.yml](databricks.yml).

3. Review the `catalog` and `landing_path` variables. The landing path must end with `/` and point to the existing Unity Catalog volume folder:

   ```text
   /Volumes/<catalog>/<schema>/<volume>/
   ```

4. Generate a new synthetic dataset:

   ```bash
   python scripts/generate_banking_data-2026-12-09.py data/<new-folder>
   ```

   The generator refuses to overwrite an existing folder.

5. Upload the generated CSV files to the matching landing subfolders using new date-stamped names:

   ```text
   <landing_path>/customers/customers-2026-12-09-batch01.csv
   <landing_path>/accounts/accounts-2026-12-09-batch01.csv
   <landing_path>/transactions/transactions-2026-12-09-batch01.csv
   ```

6. Validate, deploy, and run the pipeline:

   ```bash
   databricks bundle validate -t dev
   databricks bundle deploy -t dev
   databricks bundle run customer_medallion -t dev
   ```

## Operational notes

- **Use new date-stamped file names.** Auto Loader ingests new files; overwriting a file may be skipped or processed twice.
- **Dev and prod are isolated by name.** Development assets use `dev_<user>_<asset>`, while production uses plain asset names.
- **Table type changes require a full refresh.** If an older deployment has a different shape or type for `customers_silver` or `customers_bronze`, run:

  ```bash
  databricks bundle run customer_medallion -t dev --full-refresh-all
  ```

- **Compare outputs with `expected_results.json`** after changing transformations or detection rules.

## Scope and limitations

- All customer, account, and transaction records are synthetic.
- Detection thresholds require tuning and compliance review before real use.
- The repository does not connect to operational systems or streaming sources.
- Dashboards, investigator workflows, and case management are not implemented.
- This project demonstrates an analytics and monitoring pattern, not a production AML system.

## Built with Claude Code

This project was developed using AI-assisted engineering with Claude Code for solution implementation, deployment, testing, and documentation.

Architectural decisions, requirements, validation approach, and solution design were driven through iterative solution engineering and review.
No implementation files were written manually. Generated code and configuration should still be reviewed by a data engineer or compliance specialist before operational use.

## License

MIT - see [LICENSE](LICENSE).
