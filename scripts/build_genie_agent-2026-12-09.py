"""Build the serialized_space JSON for the "Banking Transaction Monitoring" Genie agent.

Usage:  python build_genie_agent-2026-12-09.py <catalog> <gold_schema> <out.json>
Example: python build_genie_agent-2026-12-09.py workspace customer_gold genie.json

Writes <out.json> (the serialized_space payload) and <out.json>.sqls.json (every example and
benchmark SQL, so they can be checked against the warehouse before the agent is created).
The Metric Views must already exist (see scripts/deploy_metric_views-2026-12-09.py).
All data is synthetic. Customer names are hidden on purpose: answers use customer_id.
"""
import json
import sys
import uuid

if len(sys.argv) != 4:
    sys.exit(__doc__)
catalog, schema, out = sys.argv[1:4]
FQ = f"{catalog}.{schema}"
NS = uuid.UUID("5d1c6c3e-0000-4000-8000-000000000001")


def nid(label):  # deterministic 32-hex id so rebuilds are stable
    return uuid.uuid5(NS, label).hex


MV_ALERT, MV_VOL = f"{FQ}.alert_metrics", f"{FQ}.transaction_volume_metrics"
T_CUST, T_DQ = f"{FQ}.customer_360", f"{FQ}.banking_data_quality"


def cc(name, desc=None, syn=None, entity=False, fmt=False, exclude=False):
    c = {"column_name": name}
    if desc: c["description"] = [desc]
    if syn: c["synonyms"] = syn
    if entity: c["enable_entity_matching"] = True
    if fmt: c["enable_format_assistance"] = True
    if exclude: c["exclude"] = True
    return c


col_alert = [
    cc("Rule Name", entity=True), cc("Severity", entity=True), cc("Channel", entity=True),
    cc("Counterparty Country", entity=True), cc("Risk Rating", entity=True),
    cc("KYC Status", entity=True), cc("Customer Country", entity=True), cc("Alert Date", fmt=True),
]
col_vol = [cc("Channel", entity=True), cc("Direction", entity=True), cc("Currency", entity=True),
           cc("Transaction Date", fmt=True)]
col_cust = [
    cc("first_name", exclude=True), cc("last_name", exclude=True),
    cc("risk_rating", "Current customer risk rating: LOW, MEDIUM or HIGH", ["risk level"], entity=True),
    cc("kyc_status", "Current KYC status: VERIFIED, PENDING or EXPIRED", ["KYC"], entity=True),
    cc("country", "Country of residence (two-letter code)", entity=True),
    cc("active_without_valid_kyc", "True when the customer has transactions but KYC is not VERIFIED",
       ["no valid KYC", "missing KYC"]),
    cc("alert_count", "Number of AML / fraud alerts raised on this customer's accounts"),
    cc("txn_count", "Number of validated transactions across the customer's accounts"),
]
col_dq = [cc("metric", "Name of the pipeline quality metric, such as transactions_quarantined_rows", entity=True),
          cc("value", "Row count or metric value")]

sample = [
    "Which customers have the most alerts?",
    "Which active customers have no valid KYC?",
    "How many alerts were raised per rule and how much value was flagged?",
    "Which day had the most transactions?",
    "How many transactions were rejected during validation?",
]

AM, VM = "alert_metrics", "transaction_volume_metrics"
examples = [
    ("Which customers have the most alerts?",
     f"SELECT {AM}.`Customer ID`, MEASURE({AM}.`Alert Count`) AS alerts FROM {MV_ALERT} AS {AM} "
     f"GROUP BY ALL ORDER BY alerts DESC LIMIT 10"),
    ("Which active customers have no valid KYC?",
     f"SELECT customer_360.customer_id, customer_360.kyc_status, customer_360.risk_rating, "
     f"customer_360.txn_count, customer_360.alert_count FROM {T_CUST} AS customer_360 "
     f"WHERE customer_360.active_without_valid_kyc ORDER BY customer_360.alert_count DESC, customer_360.txn_count DESC"),
    ("How many alerts were raised per rule and how much value was flagged?",
     f"SELECT {AM}.`Rule Name`, MEASURE({AM}.`Alert Count`) AS alerts, MEASURE({AM}.`Flagged Value`) AS flagged_value "
     f"FROM {MV_ALERT} AS {AM} GROUP BY ALL ORDER BY alerts DESC"),
    ("Which day had the most transactions?",
     f"SELECT {VM}.`Transaction Date`, MEASURE({VM}.`Transactions`) AS transactions FROM {MV_VOL} AS {VM} "
     f"GROUP BY ALL ORDER BY transactions DESC LIMIT 5"),
]

benchmarks = [  # (question, checked SQL, expected answer note)
    ("How many suspicious alerts are there in total?",
     f"SELECT MEASURE({AM}.`Alert Count`) AS alerts FROM {MV_ALERT} AS {AM}", "57"),
    ("How many distinct customers have at least one alert?",
     f"SELECT MEASURE({AM}.`Customers With Alerts`) AS customers FROM {MV_ALERT} AS {AM}", "32"),
    ("How many active customers have no valid KYC?",
     f"SELECT COUNT(*) AS customers FROM {T_CUST} AS customer_360 WHERE customer_360.active_without_valid_kyc", "16"),
    ("Which rule flagged the highest total value?",
     f"SELECT {AM}.`Rule Name`, MEASURE({AM}.`Flagged Value`) AS v FROM {MV_ALERT} AS {AM} GROUP BY ALL ORDER BY v DESC LIMIT 1",
     "LARGE_AMOUNT"),
    ("Which channel has the most transactions overall?",
     f"SELECT {VM}.`Channel`, MEASURE({VM}.`Transactions`) AS n FROM {MV_VOL} AS {VM} GROUP BY ALL ORDER BY n DESC LIMIT 1",
     "CARD (1011)"),
    ("What is the total number of transactions?",
     f"SELECT MEASURE({VM}.`Transactions`) AS n FROM {MV_VOL} AS {VM}", "4795"),
    ("How many transactions were rejected during validation?",
     f"SELECT banking_data_quality.value FROM {T_DQ} AS banking_data_quality "
     f"WHERE banking_data_quality.metric = 'transactions_quarantined_rows'", "30"),
    ("What is the total flagged value across all alerts?",
     f"SELECT MEASURE({AM}.`Flagged Value`) AS v FROM {MV_ALERT} AS {AM}", "1459037.97"),
]

text = [
    "## PURPOSE",
    "- Answer data analysts' questions about AML / fraud alerts, transaction volumes and customer KYC and risk status.",
    "",
    "## DATA QUALITY NOTES",
    "- All data is synthetic and covers 2026-11-01 to 2026-12-04; say so when quoting dates or totals.",
    "- LARGE_AMOUNT alerts are few but make up most of the flagged value; mention this when summing flagged value.",
    "- Customer names are not available. Refer to customers by customer_id.",
    "",
    "## Instructions you must follow when providing summaries",
    "- State the date range, and say whether a number counts alerts or distinct customers.",
]
assert sum(len(t) for t in text) < 2000

space = {
    "version": 2,
    "config": {"sample_questions": sorted(
        [{"id": nid("sq:" + q), "question": [q]} for q in sample], key=lambda x: x["id"])},
    "data_sources": {
        "tables": sorted([
            {"identifier": T_CUST, "column_configs": sorted(col_cust, key=lambda c: c["column_name"])},
            {"identifier": T_DQ, "column_configs": sorted(col_dq, key=lambda c: c["column_name"])},
        ], key=lambda t: t["identifier"]),
        "metric_views": sorted([
            {"identifier": MV_ALERT, "column_configs": sorted(col_alert, key=lambda c: c["column_name"])},
            {"identifier": MV_VOL, "column_configs": sorted(col_vol, key=lambda c: c["column_name"])},
        ], key=lambda t: t["identifier"]),
    },
    "instructions": {
        "text_instructions": [{"id": nid("text"), "content": [t + "\n" for t in text]}],
        "example_question_sqls": sorted(
            [{"id": nid("ex:" + q), "question": [q], "sql": [s]} for q, s in examples], key=lambda x: x["id"]),
    },
    "benchmarks": {"questions": sorted(
        [{"id": nid("bm:" + q), "question": [q], "answer": [{"format": "SQL", "content": [s]}]}
         for q, s, _ in benchmarks], key=lambda x: x["id"])},
}
json.dump(space, open(out, "w", encoding="utf-8"))
json.dump({"examples": [{"q": q, "sql": s} for q, s in examples],
           "benchmarks": [{"q": q, "sql": s, "expected": e} for q, s, e in benchmarks]},
          open(out + ".sqls.json", "w", encoding="utf-8"), indent=1)
print("sources: 2 metric views + 2 tables | examples:", len(examples), "| benchmarks:", len(benchmarks))
