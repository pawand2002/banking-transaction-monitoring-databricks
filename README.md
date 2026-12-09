# Banking Transaction Monitoring - Medallion Architecture (Lakeflow SDP)

A Databricks Asset Bundle with a Lakeflow Spark Declarative Pipeline (SQL) for AML / fraud screening and a customer 360.
All sample data is SYNTHETIC. Rule thresholds are demo values - tune them with your compliance team.

## Layers (catalog `workspace`)
| Layer | Schema | Dataset | Type | Purpose |
|---|---|---|---|---|
| Landing | `banking_landing` | volume `raw` | Volume | Subfolders `customers/`, `accounts/`, `transactions/` |
| Bronze | `customer_bronze` | `customers_bronze`, `accounts_bronze`, `transactions_bronze` | Streaming tables | Raw rows via Auto Loader + source file and ingestion time |
| Silver | `customer_silver` | `customers_silver` | Streaming table (Auto CDC, SCD Type 2) | Customer history: risk rating / KYC / country changes |
| Silver | `customer_silver` | `accounts_silver` | Streaming table (Auto CDC, SCD Type 1) | Current account records |
| Silver | `customer_silver` | `transactions_valid` -> `transactions_silver` | Streaming tables | Expectations, then deduplication by `transaction_id` |
| Silver | `customer_silver` | `transactions_quarantine` | Streaming table | Rejected transactions with reasons |
| Gold | `customer_gold` | `suspicious_transactions` | Materialized view | Rules: LARGE_AMOUNT, HIGH_RISK_COUNTRY, STRUCTURING, VELOCITY |
| Gold | `customer_gold` | `customer_360` | Materialized view | Profile, accounts, activity, alert counts, active-without-valid-KYC flag |
| Gold | `customer_gold` | `daily_transaction_summary` | Materialized view | Volume and value by day, channel, direction |
| Gold | `customer_gold` | `banking_data_quality` | Materialized view | Row counts and quality metrics for every layer |

Schemas keep their original `customer_*` names so existing deployments are not recreated.

## Layout
```
databricks.yml                              bundle, targets, catalog variable
resources/unity_catalog.yml                 schemas + volumes
resources/customer_medallion.pipeline.yml   serverless pipeline (resource key kept for compatibility)
resources/customer_medallion.job.yml        job that refreshes the pipeline
src/customer_medallion/transformations/     one SQL file per concern (01-09)
scripts/generate_banking_data-2026-12-09.py synthetic data generator (never overwrites files)
data/banking_synthetic-2026-12-09/          generated CSVs + expected_results.json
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

## Important
- **Always use new, date-stamped file names** (e.g. `transactions-2026-12-09-batch01.csv`). Auto Loader ingests only new files; overwriting a file may be skipped or loaded twice.
- **Dev mode prefixes names** (`dev_<user>_customer_bronze`, ...). Prod uses the plain names.
- **Table type changes need a full refresh.** The earlier version of this pipeline made `customers_silver` SCD Type 1 and `customers_bronze` a different shape. Deploying this version over an existing deployment of the old one requires `--full-refresh-all` (or a targeted refresh) for those tables.
- Expected answers for the generated data are in `expected_results.json`; all 16 checked metrics matched in dev.

## License

MIT - see [LICENSE](LICENSE).
