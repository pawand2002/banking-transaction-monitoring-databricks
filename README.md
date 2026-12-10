
[![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://databricks.com)
[![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)](https://spark.apache.org)
[![Delta Lake](https://img.shields.io/badge/Delta_Lake-00ADD8?style=for-the-badge&logo=delta&logoColor=white)](https://delta.io)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
![Unity Catalog](https://img.shields.io/badge/Governance-Unity%20Catalog-green)
![Spark](https://img.shields.io/badge/Engine-Apache%20Spark-orange)
[![LinkedIn](https://img.shields.io/badge/Connect-LinkedIn-blue?logo=linkedin)](https://www.linkedin.com/in/pawandubey1990/)

# Banking Transaction Monitoring on Databricks

An end-to-end **medallion architecture** (bronze, silver, gold) built with **Lakeflow Spark Declarative Pipelines** (SQL) and deployed with **Databricks Asset Bundles**. It screens card, ATM, branch and wire transactions for AML and fraud patterns, keeps customer risk and KYC history, and produces a customer 360 and a data quality scorecard.

> **Built end to end with [Claude Code](https://claude.com/claude-code)** by Anthropic, through conversation alone - no code was written by hand. See [Built with Claude Code](#built-with-claude-code).

> All data in this repository is **synthetic**. The detection thresholds are illustrative demo values - tune them with your compliance team before any real use.

## Why this exists

Banks must spot suspicious activity early, prove their data is trustworthy, and keep a clean history of who a customer was at the time of each transaction. This project shows how to do that on one governed lakehouse platform:

| Business need | How the pipeline answers it |
|---|---|
| Detect suspicious transactions | Rule-based screening in `suspicious_transactions` |
| Know your customer, over time | SCD Type 2 history of risk rating, KYC status and country |
| Trust the data | Expectations, a quarantine table and a quality scorecard |
| One view of the customer | `customer_360` joins profile, accounts, activity and alerts |

## Where this fits in a bank's architecture

This pipeline is the **analytics and monitoring layer** that sits between the bank's operational systems and its compliance and reporting teams. Green boxes are implemented in this repository; grey dashed boxes show where typical bank systems would connect.

```mermaid
flowchart LR
    subgraph SRC["Operational systems (illustrative)"]
        CORE["Core banking<br/>customers and accounts"]
        CARD["Card processor"]
        CHAN["ATM, branch and<br/>wire channels"]
        KYC["KYC and CRM"]
    end

    subgraph ING["Ingestion"]
        FILES["Date-stamped CSV files<br/>in a Unity Catalog volume<br/>IMPLEMENTED"]
        FUT["Streaming and connectors<br/>Kafka, Lakeflow Connect, Zerobus<br/>NOT IMPLEMENTED"]
    end

    subgraph LH["Databricks lakehouse - this repository"]
        PIPE["Lakeflow SDP pipeline<br/>Bronze, Silver, Gold"]
        UC["Unity Catalog<br/>governance and access control"]
    end

    subgraph USE["Consumers (illustrative)"]
        AML["AML and fraud<br/>investigators"]
        BI["Dashboards and<br/>management reporting"]
        REG["Regulatory and<br/>audit reporting"]
        CASE["Case management<br/>system"]
    end

    CORE --> FILES
    CARD --> FILES
    CHAN --> FILES
    KYC --> FILES
    CORE -.-> FUT
    CARD -.-> FUT
    FILES --> PIPE
    FUT -.-> PIPE
    UC --- PIPE
    PIPE --> AML
    PIPE --> BI
    PIPE --> REG
    PIPE -.-> CASE

    classDef done fill:#0b6e4f,stroke:#0b6e4f,color:#ffffff
    classDef todo fill:#eeeeee,stroke:#999999,color:#444444,stroke-dasharray: 5 5
    class FILES,PIPE,UC done
    class CORE,CARD,CHAN,KYC,FUT,AML,BI,REG,CASE todo
```

**What is real and what is not:** only the file ingestion, the pipeline and the Unity Catalog governance are built here. The source systems, streaming connectors, dashboards and case management are shown for context, so you can see where each would plug in.

## Medallion architecture

```mermaid
flowchart LR
    subgraph L["Landing volume"]
        LC["customers/"]
        LA["accounts/"]
        LT["transactions/"]
    end

    subgraph B["BRONZE - raw, as received"]
        BC["customers_bronze"]
        BA["accounts_bronze"]
        BT["transactions_bronze"]
    end

    subgraph S["SILVER - cleaned and validated"]
        SC["customers_silver<br/>SCD Type 2 history"]
        SA["accounts_silver<br/>current record per account"]
        SV["transactions_valid<br/>expectations applied"]
        ST["transactions_silver<br/>deduplicated"]
        SQ["transactions_quarantine<br/>rejected rows and reasons"]
    end

    subgraph G["GOLD - business ready"]
        GS["suspicious_transactions"]
        G3["customer_360"]
        GD["daily_transaction_summary"]
        GQ["banking_data_quality"]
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

| Layer | Schema | Dataset | Type | Purpose |
|---|---|---|---|---|
| Landing | volume folder | `customers/`, `accounts/`, `transactions/` | Files | Date-stamped CSV drops, one folder per feed |
| Bronze | `customer_bronze` | `customers_bronze`, `accounts_bronze`, `transactions_bronze` | Streaming tables | Raw rows via Auto Loader, plus source file and ingestion time |
| Silver | `customer_silver` | `customers_silver` | Streaming table, Auto CDC SCD Type 2 | Customer history: risk rating, KYC and country changes |
| Silver | `customer_silver` | `accounts_silver` | Streaming table, Auto CDC SCD Type 1 | Current account records |
| Silver | `customer_silver` | `transactions_valid`, `transactions_silver` | Streaming tables | Expectations, then deduplication by `transaction_id` |
| Silver | `customer_silver` | `transactions_quarantine` | Streaming table | Rejected transactions with the reasons |
| Gold | `customer_gold` | `suspicious_transactions` | Materialized view | Rule-based AML and fraud flags |
| Gold | `customer_gold` | `customer_360` | Materialized view | Profile, accounts, activity, alert counts, active-without-valid-KYC flag |
| Gold | `customer_gold` | `daily_transaction_summary` | Materialized view | Volume and value by day, channel and direction |
| Gold | `customer_gold` | `banking_data_quality` | Materialized view | Row counts and quality metrics for every layer |

The schemas keep the names `customer_bronze`, `customer_silver` and `customer_gold` so earlier deployments are not recreated.

## Detection rules

| Rule | Fires when | Severity |
|---|---|---|
| `LARGE_AMOUNT` | A transaction is 50,000 or more | High |
| `HIGH_RISK_COUNTRY` | The counterparty country is IR, KP, SY or MM | High |
| `STRUCTURING` | 3 or more cash deposits of 9,000 to 9,999.99 on one account within 7 days | High |
| `VELOCITY` | 5 or more card payments on one account within 10 minutes | Medium |

## Data quality rules

- A transaction with no account, a missing or non-positive amount, or no timestamp is **dropped from silver and written to `transactions_quarantine`** with the reasons.
- Unknown channel or direction values raise a **warning** but the row is kept.
- Duplicate `transaction_id` values are collapsed to one row.
- Transactions for an account that does not exist are kept and **counted as orphans** in the scorecard.

## Repository layout

```
databricks.yml                              bundle, targets, catalog and landing_path variables
resources/unity_catalog.yml                 schemas and volumes
resources/customer_medallion.pipeline.yml   serverless pipeline (resource key kept for compatibility)
resources/customer_medallion.job.yml        job that refreshes the pipeline
src/customer_medallion/transformations/     one SQL file per concern (01-09)
scripts/generate_banking_data-2026-12-09.py synthetic data generator (never overwrites files)
data/banking_synthetic-2026-12-09/          generated CSVs and expected_results.json
```

## Setup

1. Install the [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html) and run `databricks auth login --host <your-workspace-url>`.
2. In `databricks.yml`, replace `https://<your-workspace>.cloud.databricks.com` (both targets) with your workspace URL.
3. Check the `catalog` and `landing_path` variables. `landing_path` must be an existing Unity Catalog volume folder containing `customers/`, `accounts/` and `transactions/` subfolders.

## Run it

```bash
python scripts/generate_banking_data-2026-12-09.py data/<new-folder>     # refuses to overwrite
databricks bundle validate -t dev
databricks bundle deploy   -t dev
# upload the generated files into <landing_path>/{customers,accounts,transactions}/ with NEW date-stamped names
databricks bundle run customer_medallion -t dev
```

`expected_results.json` holds the exact answers the pipeline should produce for the generated data. All 15 checked metrics matched in both the dev and prod runs.

## Important

- **Always use new, date-stamped file names** (for example `transactions-2026-12-09-batch01.csv`). Auto Loader ingests only new files; overwriting a file may be skipped or loaded twice.
- **Dev mode prefixes names** (`dev_<user>_customer_bronze`, ...). Prod uses the plain names.
- **Table type changes need a full refresh.** Deploying this version over an older deployment whose `customers_silver` or `customers_bronze` had a different type or shape requires `--full-refresh-all` or a targeted refresh. A full refresh rebuilds those tables from the files in the landing folders.

## Built with Claude Code

This is a **no-code, prompt-driven project**. It was built by describing what was needed in plain English to [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant (model: Claude Sonnet 5.5). Claude Code produced everything in this repository:

- the Databricks Asset Bundle configuration (`databricks.yml` and `resources/`)
- the nine SQL transformations of the Lakeflow pipeline
- the synthetic data generator and its expected results
- this documentation and its diagrams

It also deployed the bundle to a Databricks workspace, ran the pipeline in dev and prod, and checked the results against the expected answers. Along the way it found and fixed real problems, such as dev-mode schema renaming and table-type changes that need a full refresh.

**A note on trust:** AI-generated code should be reviewed before you rely on it. The detection thresholds are demo values, and the repository contains no real customer data. Have a data engineer and your compliance team review it before any production use.

## License

MIT - see [LICENSE](LICENSE).
