[![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)](https://databricks.com)
[![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white)](https://claude.com/claude-code)
[![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)](https://spark.apache.org)
[![Delta Lake](https://img.shields.io/badge/Delta_Lake-00ADD8?style=for-the-badge&logo=delta&logoColor=white)](https://delta.io)
[![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Unity Catalog](https://img.shields.io/badge/Governance-Unity%20Catalog-green)](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)

# Banking Transaction Monitoring on Databricks

A portfolio project demonstrating an end-to-end **banking lakehouse** for AML and fraud monitoring. It uses **Lakeflow Spark Declarative Pipelines**, **Delta Lake**, **Unity Catalog**, and **Databricks Asset Bundles** to transform synthetic banking files into governed, business-ready monitoring outputs.

> **Validation:** all 15 generated-data checks passed in both dev and prod. The source data is synthetic, and the detection thresholds are illustrative—not production compliance rules.

## Project at a glance

| Area | Implementation |
|---|---|
| Architecture | Bronze, Silver, and Gold medallion pipeline |
| Ingestion | Auto Loader from date-stamped CSV files in a Unity Catalog volume |
| Data history | Auto CDC with SCD Type 2 customer history and SCD Type 1 account records |
| Data quality | Pipeline expectations, rejected-row quarantine, orphan counts, and a quality scorecard |
| Monitoring | Large amount, high-risk country, structuring, and velocity rules |
| Deployment | Databricks Asset Bundles with separate dev and prod targets |
| Verification | 15 automated checks in `expected_results.json` |

## Skills demonstrated

- SQL-based Lakeflow Spark Declarative Pipeline development
- Auto Loader and Delta Lake streaming tables
- Auto CDC with SCD Type 1 and SCD Type 2 patterns
- Unity Catalog schemas, volumes, and governed data assets
- Databricks Asset Bundle deployment and environment configuration
- Data-quality expectations and quarantine for rejected records
- Rule-based AML and fraud screening
- Synthetic-data generation and pipeline result verification

## Why this project exists

Banks need to identify suspicious activity, demonstrate that data is trustworthy, and preserve historical customer context for each transaction. This project implements a realistic analytics and monitoring layer that answers four core needs:

| Business need | Pipeline output |
|---|---|
| Detect suspicious transactions | `suspicious_transactions` |
| Preserve customer history | SCD Type 2 risk rating, KYC status, and country history |
| Improve trust in the data | Data expectations, quarantine, and `banking_data_quality` |
| Create one customer view | `customer_360` joins profile, accounts, activity, and alerts |

## Where this fits in a bank's architecture

The implemented pipeline sits between operational source feeds and compliance or reporting consumers. Green components are implemented in this repository; gray components are illustrative and not included.

```mermaid
flowchart LR
    subgraph SRC["Operational systems (illustrative)"]
        CORE["Core banking<br/>customers and accounts"]
        CARD["Card processor"]
        CHAN["ATM, branch and<br/>wire channels"]
        KYC["KYC and CRM"]
    end

    subgraph ING[Ingestion]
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
    classDef todo fill:#eeeeee,stroke:#999999,color:#444444,stroke-dasharray:5 5
    class FILES,PIPE,UC done
    class CORE,CARD,CHAN,KYC,FUT,AML,BI,REG,CASE todo
```

## Solution Architecture

flowchart TB

    %% Sources
    subgraph SRC["🏦 Banking Source Systems"]
        CORE["Core Banking"]
        CARD["Card Processing"]
        ATM["ATM Network"]
        WIRE["Wire Transfers"]
        KYC["KYC / CRM"]
    end

    %% Ingestion
    subgraph ING["🔴 Ingestion"]
        AL["📥 Auto Loader"]
        VOL["📁 Unity Catalog Volumes"]
    end

    %% Bronze
    subgraph BRONZE["🟫 Bronze Layer - Raw Data"]
        BC["Customers"]
        BA["Accounts"]
        BT["Transactions"]
        META["Ingestion Metadata"]
    end

    %% Silver
    subgraph SILVER["⬜ Silver Layer - Quality & CDC"]
        CDC["🔄 Auto CDC"]
        SCD1["📜 SCD Type 1"]
        SCD2["📜 SCD Type 2"]
        DQ["✅ Data Quality Rules"]
        QUAR["🚨 Quarantine"]
        DEDUP["🔍 Deduplication"]
    end

    %% Gold
    subgraph GOLD["🟨 Gold Layer - Business Products"]
        AML["🚨 AML Detection"]
        FRAUD["🕵️ Fraud Monitoring"]
        C360["👤 Customer 360"]
        SCORE["📊 Data Quality Scorecard"]
    end

    %% Governance
    subgraph GOV["🔵 Governance"]
        UC["🏛 Unity Catalog"]
        LINEAGE["🧬 Lineage"]
        SEC["🔒 Access Control"]
        META2["📚 Metadata"]
    end

    %% Consumers
    subgraph CONS["🟢 Business Consumers"]
        AMLTEAM["👮 AML Investigators"]
        COMP["📋 Compliance Teams"]
        BI["📊 Reporting & Analytics"]
        AUDIT["📑 Audit & Regulatory"]
    end

    %% Flow
    SRC --> ING
    ING --> BRONZE
    BRONZE --> SILVER
    SILVER --> GOLD

    GOV --- BRONZE
    GOV --- SILVER
   
┌──────────────────────────────────────────────┐
│       Banking Transaction Monitoring         │
│          Databricks Lakehouse Platform       │
└──────────────────────────────────────────────┘


🏦 Banking Systems
───────────────────────────────────────────────
💳 Card Processor
🏧 ATM Network
🏢 Branch Operations
👤 KYC / CRM
💸 Wire Transfers
        │
        ▼

🔴 INGESTION
───────────────────────────────────────────────
📥 Auto Loader
📂 Landing Volume
⚡ Streaming Ready
        │
        ▼

🟫 BRONZE
───────────────────────────────────────────────
📄 Raw Transactions
📄 Raw Accounts
📄 Raw Customers
📌 Source Metadata
        │
        ▼

⬜ SILVER
───────────────────────────────────────────────
🔄 Auto CDC
📜 SCD Type 1
📜 SCD Type 2
✅ Data Quality Rules
🚨 Quarantine Processing
🔍 Deduplication
        │
        ▼

🟨 GOLD
───────────────────────────────────────────────
🚨 AML Detection
🕵 Fraud Monitoring
👤 Customer 360
📈 Transaction Analytics
📊 Data Quality Scorecard
        │
        ▼

🔵 GOVERNANCE
───────────────────────────────────────────────
🏛 Unity Catalog
🔒 Access Control
🧬 Lineage
📚 Metadata
        │
        ▼

🟢 BUSINESS CONSUMERS
───────────────────────────────────────────────
👮 AML Investigators
📊 Business Analytics
📋 Regulatory Reporting
💼 Compliance Teams

**Implemented scope:** CSV file ingestion, the medallion pipeline, data-quality outputs, and Unity Catalog governance. Source systems, streaming connectors, dashboards, and case-management integrations are illustrative and not provided.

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
        SA["accounts_silver<br/>current record per account"]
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
| Bronze | `customer_bronze` | `customers_bronze`, `accounts_bronze`, `transactions_bronze` | Streaming tables + Auto Loader | Preserve raw rows and ingestion metadata |
| Silver | `customer_silver` | `customers_silver` | Streaming table + Auto CDC SCD Type 2 | Historical customer risk, KYC, and country |
| Silver | `customer_silver` | `accounts_silver` | Streaming table + Auto CDC SCD Type 1 | Current account state |
| Silver | `customer_silver` | `transactions_valid`, `transactions_silver` | Streaming tables | Apply expectations, then deduplicate by `transaction_id` |
| Silver | `customer_silver` | `transactions_quarantine` | Streaming table | Store rejected transactions and rejection reasons |
| Gold | `customer_gold` | `suspicious_transactions` | Materialized view | Apply AML and fraud rules |
| Gold | `customer_gold` | `customer_360` | Materialized view | Combine customer, account, activity, and alert data |
| Gold | `customer_gold` | `daily_transaction_summary` | Materialized view | Summarize volume and value by day, channel, and direction |
| Gold | `customer_gold` | `banking_data_quality` | Materialized view | Report row counts and quality metrics across the pipeline |

The compatibility schemas `customer_bronze`, `customer_silver`, and `customer_gold` are retained so existing deployments are not recreated.

## Key engineering decisions

- **SCD Type 2 for customers** preserves historical risk, KYC, and country values instead of overwriting the profile that was valid when a transaction occurred.
- **SCD Type 1 for accounts** keeps account metadata focused on the current state while transaction history remains in fact-style tables.
- **Expectations plus quarantine** separate structurally invalid transactions without losing their rejection details.
- **Deduplication after validation** produces one canonical silver transaction per `transaction_id`.
- **Date-stamped file names** are required because Auto Loader ingests new files and may skip or double-process overwritten files.
- **A quality scorecard** makes pipeline health and data completeness visible as a single governed output.
- **Dev names are prefixed** with `dev_<user>` so development assets do not collide with production assets.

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

## Validation

The generator creates deterministic synthetic feeds plus [data/banking_synthetic-2026-12-09/expected_results.json](data/banking_synthetic-2026-12-09/expected_results.json).

The pipeline was deployed and run in both dev and prod. **All 15 expected metrics matched** in both environments, including results for bronze ingestion, silver validation, quarantine, customer history, monitoring rules, customer 360, and data quality.

## Repository layout

- [databricks.yml](databricks.yml) - targets, catalog, and landing volume configuration
- [resources/unity_catalog.yml](resources/unity_catalog.yml) - schemas and volumes
- [resources/customer_medallion.pipeline.yml](resources/customer_medallion.pipeline.yml) - serverless Lakeflow pipeline
- [resources/customer_medallion.job.yml](resources/customer_medallion.job.yml) - pipeline refresh job
- [src/customer_medallion/transformations/](src/customer_medallion/transformations/) - nine SQL transformation files
- [scripts/generate_banking_data-2026-12-09.py](scripts/generate_banking_data-2026-12-09.py) - synthetic data generator
- [data/banking_synthetic-2026-12-09/](data/banking_synthetic-2026-12-09/) - generated CSVs and expected results

## Prerequisites

- Databricks workspace with Unity Catalog enabled
- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/install.html)
- Python for the synthetic data generator
- Permission to create schemas and volumes in the target catalog
- An existing Unity Catalog volume containing `customers/`, `accounts/`, and `transactions/` subfolders

## Reproduce the solution

The following commands are optional instructions for rerunning this already-built solution in another workspace. The complete project was originally created and executed through natural-language prompts with Claude Code.

1. Authenticate with Databricks:

   ```bash
   databricks auth login --host <your-workspace-url>
   ```

2. Update the workspace URL in both targets in [databricks.yml](databricks.yml).

3. Review the `catalog` and `landing_path` variables. The landing path must point to an existing Unity Catalog volume folder.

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
- **Dev and prod are isolated by name.** Development assets use `dev_<user>_<asset>`, while production uses the plain asset names.
- **Table type changes require a full refresh.** Deploying this version over an older deployment with a different shape or type for `customers_silver` or `customers_bronze` may require:

  ```bash
  databricks bundle run customer_medallion -t dev --full-refresh-all
  ```

- **Run and compare expected results** after changing transformations or detection rules. `expected_results.json` is the validation contract for the supplied dataset.

## Scope and limitations

- All customer, account, and transaction records are synthetic.
- The detection thresholds are illustrative and require tuning and compliance review before real use.
- This repository does not connect to operational systems or streaming sources.
- Dashboards, investigator workflows, and case management are not implemented.
- The project demonstrates an analytics and monitoring pattern rather than a production AML system.

## Built with Claude Code

This project was created entirely through prompt-driven development with [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant.

I provided Claude Code with the project requirements in natural language. Claude Code then:

- created the Databricks Asset Bundle configuration under `databricks.yml` and `resources/`
- created the Unity Catalog schemas and volume resources
- created the nine SQL transformations in the Lakeflow pipeline
- created the synthetic data generator and expected-result validation
- created this documentation and the Mermaid diagrams
- authenticated with the Databricks workspace
- deployed the bundle and uploaded the data
- ran the pipeline in both dev and prod
- diagnosed deployment and pipeline issues and applied fixes
- checked the outputs against all 15 expected metrics

No implementation files were written manually. The generated code and configuration should still be reviewed by a data engineer or compliance specialist before reuse in an operational environment.

## License

MIT - see [LICENSE](LICENSE).
