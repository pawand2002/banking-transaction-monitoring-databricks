# Databricks notebook source
# MAGIC %md
# MAGIC # Fraud triage model
# MAGIC
# MAGIC Ranks every silver transaction by how alert-like it looks, so investigators see the riskiest first.
# MAGIC
# MAGIC **Important:** the only labels available are the rule alerts in `suspicious_transactions`, so this is a
# MAGIC *triage* model trained on proxy labels, not a proven fraud detector. It learns which behaviour patterns
# MAGIC tend to trigger the rules and can surface near-misses. Metrics describe agreement with the rules only.
# MAGIC
# MAGIC One notebook, three modes (widget `mode`): `train`, `score`, `train_and_score`. Sharing the feature code keeps
# MAGIC training and scoring identical.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("silver_schema", "customer_silver")
dbutils.widgets.text("gold_schema", "customer_gold")
dbutils.widgets.text("experiment_path", "")
dbutils.widgets.dropdown("mode", "train_and_score", ["train", "score", "train_and_score"])

CATALOG = dbutils.widgets.get("catalog")
SILVER = f"{CATALOG}.{dbutils.widgets.get('silver_schema')}"
GOLD = f"{CATALOG}.{dbutils.widgets.get('gold_schema')}"
EXPERIMENT = dbutils.widgets.get("experiment_path")
MODE = dbutils.widgets.get("mode")
MODEL_NAME = f"{GOLD}.fraud_triage_model"
SCORES_TABLE = f"{GOLD}.transaction_risk_scores"

# COMMAND ----------
# MAGIC %md
# MAGIC ## Features
# MAGIC Behaviour relative to the account's own history, plus velocity counts and customer context.
# MAGIC The explicit rule flags (amount over 50,000, high-risk country list, near-10,000 cash deposits) are *not* given
# MAGIC to the model as features, so it cannot simply copy the rules.

# COMMAND ----------

FEATURE_SQL = f"""
WITH cust AS (SELECT * FROM {SILVER}.customers_silver WHERE __END_AT IS NULL),
base AS (
  SELECT t.transaction_id, t.account_id, t.txn_timestamp, CAST(t.amount AS DOUBLE) AS amount,
         t.currency, t.channel, t.direction, t.counterparty_country,
         a.customer_id, a.opened_date, c.country AS customer_country, c.risk_rating, c.kyc_status
  FROM {SILVER}.transactions_silver t
  LEFT JOIN {SILVER}.accounts_silver a USING (account_id)
  LEFT JOIN cust c ON a.customer_id = c.customer_id
),
w AS (
  SELECT *,
    avg(amount) OVER (PARTITION BY account_id) AS acct_avg,
    stddev_samp(amount) OVER (PARTITION BY account_id) AS acct_std,
    count(*) OVER (PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
                   RANGE BETWEEN 3600 PRECEDING AND CURRENT ROW) AS n_1h,
    count(*) OVER (PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
                   RANGE BETWEEN 86400 PRECEDING AND CURRENT ROW) AS n_24h,
    count(*) OVER (PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
                   RANGE BETWEEN 604800 PRECEDING AND CURRENT ROW) AS n_7d,
    sum(CASE WHEN channel IN ('ATM','BRANCH') AND direction = 'CREDIT' THEN 1 ELSE 0 END) OVER (
        PARTITION BY account_id ORDER BY unix_timestamp(txn_timestamp)
        RANGE BETWEEN 604800 PRECEDING AND CURRENT ROW) AS cash_credits_7d
  FROM base
)
SELECT transaction_id, account_id, customer_id, txn_timestamp, amount,
       log1p(amount) AS log_amount,
       hour(txn_timestamp) AS hour_of_day,
       dayofweek(txn_timestamp) AS day_of_week,
       coalesce((amount - acct_avg) / nullif(acct_std, 0), 0.0) AS amount_zscore,
       coalesce(amount / nullif(acct_avg, 0), 1.0) AS amount_vs_account_avg,
       coalesce(datediff(to_date(txn_timestamp), opened_date), 0) AS account_age_days,
       CASE WHEN counterparty_country <> customer_country THEN 1 ELSE 0 END AS is_foreign,
       n_1h, n_24h, n_7d, cash_credits_7d,
       coalesce(channel, 'UNKNOWN') AS channel,
       coalesce(direction, 'UNKNOWN') AS direction,
       coalesce(currency, 'UNKNOWN') AS currency,
       coalesce(risk_rating, 'UNKNOWN') AS risk_rating,
       coalesce(kyc_status, 'UNKNOWN') AS kyc_status
FROM w
"""

NUMERIC = ["log_amount", "hour_of_day", "day_of_week", "amount_zscore", "amount_vs_account_avg",
           "account_age_days", "is_foreign", "n_1h", "n_24h", "n_7d", "cash_credits_7d"]
CATEGORICAL = ["channel", "direction", "currency", "risk_rating", "kyc_status"]
FEATURES = NUMERIC + CATEGORICAL

features_pdf = spark.sql(FEATURE_SQL).toPandas()
labels = spark.sql(f"SELECT DISTINCT transaction_id, 1 AS flagged FROM {GOLD}.suspicious_transactions").toPandas()
df = features_pdf.merge(labels, on="transaction_id", how="left").fillna({"flagged": 0})
df["flagged"] = df["flagged"].astype(int)
print(f"{len(df)} transactions, {df['flagged'].sum()} flagged by rules, {df['account_id'].nunique()} accounts")

# COMMAND ----------

import json
import mlflow
import numpy as np
import pandas as pd
import xgboost as xgb
from mlflow.tracking import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

mlflow.set_registry_uri("databricks-uc")
result = {"mode": MODE, "model": MODEL_NAME}


def make_pipeline(pos_weight):
    pre = ColumnTransformer(
        [("num", "passthrough", NUMERIC),
         ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL)])
    clf = xgb.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.1, subsample=0.8,
                            colsample_bytree=0.8, scale_pos_weight=pos_weight, eval_metric="aucpr",
                            random_state=42)
    return Pipeline([("pre", pre), ("clf", clf)])


def recall_at_top(y, score, frac):
    k = max(1, int(len(y) * frac))
    top = np.argsort(-score)[:k]
    return float(y[top].sum() / max(1, y.sum()))

# COMMAND ----------
# MAGIC %md
# MAGIC ## Train and register

# COMMAND ----------

if MODE in ("train", "train_and_score"):
    if EXPERIMENT:
        mlflow.set_experiment(EXPERIMENT)
    X, y, groups = df[FEATURES], df["flagged"].values, df["account_id"].values
    pos_weight = float((y == 0).sum() / max(1, (y == 1).sum()))

    # Out-of-fold scores: every transaction is scored by a model that never saw its account.
    oof = np.zeros(len(df))
    for tr, te in StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42).split(X, y, groups):
        m = make_pipeline(pos_weight).fit(X.iloc[tr], y[tr])
        oof[te] = m.predict_proba(X.iloc[te])[:, 1]

    metrics = {
        "oof_roc_auc": float(roc_auc_score(y, oof)),
        "oof_pr_auc": float(average_precision_score(y, oof)),
        "oof_recall_at_top_5pct": recall_at_top(y, oof, 0.05),
        "oof_recall_at_top_10pct": recall_at_top(y, oof, 0.10),
        "positive_rate": float(y.mean()),
    }
    print(metrics)

    with mlflow.start_run(run_name="fraud_triage_xgboost"):
        mlflow.log_params({"n_estimators": 200, "max_depth": 3, "learning_rate": 0.1,
                           "scale_pos_weight": round(pos_weight, 2), "cv": "StratifiedGroupKFold(5) by account"})
        mlflow.log_metrics(metrics)
        final = make_pipeline(pos_weight).fit(X, y)
        info = mlflow.sklearn.log_model(final, name="model", input_example=X.head(5),
                                        registered_model_name=MODEL_NAME)
    client = MlflowClient(registry_uri="databricks-uc")
    client.set_registered_model_alias(MODEL_NAME, "prod", info.registered_model_version)
    result.update(metrics)
    result["model_version"] = str(info.registered_model_version)

# COMMAND ----------
# MAGIC %md
# MAGIC ## Score all transactions
# MAGIC Writes `transaction_risk_scores`: a 0-1 risk score, rank, band, and the top contributing factors.

# COMMAND ----------

if MODE in ("score", "train_and_score"):
    client = MlflowClient(registry_uri="databricks-uc")
    version = client.get_model_version_by_alias(MODEL_NAME, "prod").version
    pipe = mlflow.sklearn.load_model(f"models:/{MODEL_NAME}@prod")

    X = df[FEATURES]
    score = pipe.predict_proba(X)[:, 1]

    # Per-transaction top factors from the XGBoost tree contributions (SHAP-style).
    Xt = pipe.named_steps["pre"].transform(X)
    names = [n.split("__", 1)[1] for n in pipe.named_steps["pre"].get_feature_names_out()]
    contribs = pipe.named_steps["clf"].get_booster().predict(xgb.DMatrix(Xt, feature_names=names), pred_contribs=True)[:, :-1]
    reasons = []
    for row_i in range(len(df)):
        top = np.argsort(-contribs[row_i])[:3]
        reasons.append("; ".join(f"{names[j]}={Xt[row_i, j]:.4g}" for j in top if contribs[row_i, j] > 0))

    out = df[["transaction_id", "account_id", "customer_id", "txn_timestamp", "amount", "flagged"]].copy()
    out["risk_score"] = score
    out["risk_rank"] = out["risk_score"].rank(ascending=False, method="first").astype(int)
    pct = out["risk_rank"] / len(out)
    out["risk_band"] = np.where(pct <= 0.01, "HIGH", np.where(pct <= 0.05, "MEDIUM", "LOW"))
    out["top_factors"] = reasons
    out["is_rule_flagged"] = out.pop("flagged").astype(bool)
    out["model_version"] = str(version)

    from pyspark.sql import functions as F
    sdf = spark.createDataFrame(out).withColumn("scored_at", F.current_timestamp())
    sdf.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(SCORES_TABLE)
    result.update({"rows_scored": len(out), "scores_table": SCORES_TABLE, "scored_model_version": str(version),
                   "high_band_rows": int((out["risk_band"] == "HIGH").sum())})

# COMMAND ----------

dbutils.notebook.exit(json.dumps(result))
