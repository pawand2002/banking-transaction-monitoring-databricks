"""Create or replace the Unity Catalog Metric Views from src/metric_views/*.metric_view.sql.

Usage:  python deploy_metric_views-2026-12-09.py <catalog> <schema>
Example: python deploy_metric_views-2026-12-09.py workspace customer_gold

The schema is the GOLD schema that holds suspicious_transactions, customer_360 and
daily_transaction_summary (in dev mode it is prefixed, e.g. dev_<user>_customer_gold).
Needs the Databricks CLI signed in (set DATABRICKS_HOST or use a profile) and
DATABRICKS_WAREHOUSE_ID set to a SQL warehouse id.
Metric Views are not a native bundle resource, so this script applies the committed SQL.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    sys.exit(__doc__)
catalog, schema = sys.argv[1], sys.argv[2]
if not os.environ.get("DATABRICKS_WAREHOUSE_ID"):
    sys.exit("Set DATABRICKS_WAREHOUSE_ID to a SQL warehouse id first.")

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "metric_views")
files = sorted(glob.glob(os.path.join(root, "*.metric_view.sql")))
if not files:
    sys.exit(f"No *.metric_view.sql files found in {root}")

failed = False
for path in files:
    sql = open(path, encoding="utf-8").read().replace("{{catalog}}", catalog).replace("{{schema}}", schema)
    # The SQL statements REST API is used (not the aitools query helper) because the YAML body is
    # indentation-sensitive and the helper strips leading whitespace.
    with tempfile.TemporaryDirectory() as tmp:
        req = os.path.join(tmp, "request.json")
        with open(req, "w", encoding="utf-8") as f:
            json.dump({"warehouse_id": os.environ["DATABRICKS_WAREHOUSE_ID"], "statement": sql,
                       "wait_timeout": "50s", "on_wait_timeout": "CANCEL"}, f)
        out = subprocess.run(["databricks", "api", "post", "/api/2.0/sql/statements", "--json", "@" + req],
                             capture_output=True, text=True)
    try:
        status = json.loads(out.stdout)["status"]
        state, err = status["state"], (status.get("error") or {}).get("message")
    except Exception:
        state, err = "FAILED", (out.stdout + out.stderr)[:500]
    print(f"{os.path.basename(path)}: {state}" + (f" - {err}" if state != "SUCCEEDED" else ""))
    failed |= state != "SUCCEEDED"
sys.exit(1 if failed else 0)
