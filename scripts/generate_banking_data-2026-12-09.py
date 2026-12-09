"""Generate SYNTHETIC banking data (no real customer information) for the medallion pipeline.

Usage:  python generate_banking_data-2026-12-09.py <output_dir>
The generator never overwrites: an existing file stops the run.

Writes (deterministic, seed 42):
  <output_dir>/customers/customers-2026-11-01.csv      200 customers + 1 row with no customer_id
  <output_dir>/customers/customers-2026-12-01.csv      20 changed customers (risk / KYC changes -> SCD Type 2)
  <output_dir>/accounts/accounts-2026-11-01.csv        300 accounts
  <output_dir>/transactions/transactions-2026-12-09-batch01.csv     transactions up to 2026-11-19
  <output_dir>/transactions/transactions-2026-12-09-batch02.csv     transactions from 2026-11-20
  <output_dir>/expected_results.json                   the exact answers the pipeline should produce
Planted patterns: structuring, large wires, high-risk countries, velocity bursts,
duplicates, bad rows and orphan accounts.
"""
import csv
import json
import os
import random
import sys
from datetime import datetime, timedelta

rng = random.Random(42)
out = sys.argv[1] if len(sys.argv) > 1 else "banking_sample"
for sub in ("customers", "accounts", "transactions"):
    os.makedirs(os.path.join(out, sub), exist_ok=True)

COUNTRIES = ["US", "GB", "DE", "IN", "SG", "AE", "CA", "AU"]
HIGH_RISK = ["IR", "KP", "SY", "MM"]
FIRST = ["Asha", "Liam", "Maria", "Chen", "Olivia", "Noah", "Emma", "Arjun", "Sofia", "Mateo", "Aisha", "Yuki"]
LAST = ["Rao", "Smith", "Garcia", "Wei", "Brown", "Johnson", "Davis", "Patel", "Rossi", "Silva", "Khan", "Sato"]


def write(path, header, rows):
    if os.path.exists(path):
        sys.exit(f"Refusing to overwrite existing file: {path}\n"
                 "Auto Loader only ingests NEW files - use a new output folder or a new batch name.")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ---------------- customers ----------------
cust_hdr = ["customer_id", "first_name", "last_name", "country", "risk_rating", "kyc_status", "onboarding_date", "updated_at"]
customers = []
for i in range(1, 201):
    customers.append([
        f"C{i:04d}", rng.choice(FIRST), rng.choice(LAST), rng.choice(COUNTRIES),
        rng.choices(["LOW", "MEDIUM", "HIGH"], [70, 22, 8])[0],
        rng.choices(["VERIFIED", "PENDING", "EXPIRED"], [90, 5, 5])[0],
        (datetime(2020, 1, 1) + timedelta(days=rng.randint(0, 2000))).strftime("%Y-%m-%d"),
        "2026-11-01 00:00:00",
    ])
v1 = [list(r) for r in customers] + [["", "Ghost", "Record", "US", "LOW", "VERIFIED", "2024-01-01", "2026-11-01 00:00:00"]]
write(os.path.join(out, "customers", "customers-2026-11-01.csv"), cust_hdr, v1)

changed_idx = rng.sample(range(200), 20)
v2 = []
for i in changed_idx:
    r = list(customers[i])
    r[4] = "HIGH" if r[4] != "HIGH" else "MEDIUM"          # risk rating changes
    if i % 5 == 0:
        r[5] = "EXPIRED"                                      # some KYC expiries too
    r[7] = "2026-12-01 00:00:00"
    v2.append(r)
write(os.path.join(out, "customers", "customers-2026-12-01.csv"), cust_hdr, v2)

# ---------------- accounts ----------------
acc_hdr = ["account_id", "customer_id", "account_type", "status", "opening_balance", "opened_date"]
accounts = []
for i in range(1, 301):
    cust = f"C{i:04d}" if i <= 200 else f"C{rng.randint(1, 200):04d}"
    accounts.append([
        f"A{i:05d}", cust, rng.choice(["SAVINGS", "CURRENT", "CREDIT"]),
        rng.choices(["ACTIVE", "DORMANT"], [92, 8])[0],
        round(rng.uniform(100, 50000), 2),
        (datetime(2020, 1, 1) + timedelta(days=rng.randint(0, 2000))).strftime("%Y-%m-%d"),
    ])
write(os.path.join(out, "accounts", "accounts-2026-11-01.csv"), acc_hdr, accounts)

# ---------------- transactions ----------------
acct_ids = [a[0] for a in accounts]
rng.shuffle(acct_ids)
struct_accts = acct_ids[0:3]
large_accts = acct_ids[3:13]
hrc_accts = acct_ids[13:28]
velocity_accts = acct_ids[28:33]
planted = set(struct_accts + large_accts + hrc_accts + velocity_accts)
normal_accts = [a for a in acct_ids if a not in planted]

START, END = datetime(2026, 11, 1), datetime(2026, 12, 5)
span = int((END - START).total_seconds())
MCC = ["GROCERY", "FUEL", "DINING", "TRAVEL", "UTILITIES", "RETAIL", "HEALTH", "ENTERTAINMENT"]


def rand_ts():
    return START + timedelta(seconds=rng.randint(0, span))


rows = []  # [account_id, ts, amount, currency, channel, mcc, cp_country, direction]
for _ in range(4700):
    rows.append([rng.choice(normal_accts), rand_ts(), round(min(max(rng.lognormvariate(4.5, 1.0), 5), 3000), 2),
                 "USD", rng.choice(["CARD", "ONLINE", "ATM", "BRANCH", "WIRE"]), rng.choice(MCC),
                 rng.choice(COUNTRIES), rng.choice(["DEBIT", "CREDIT"])])

for a in struct_accts:  # 6 cash deposits just under 10,000 within 3 days
    t0 = rand_ts() - timedelta(days=4)
    for k in range(6):
        rows.append([a, t0 + timedelta(hours=10 * k), round(rng.uniform(9000, 9900), 2), "USD",
                     rng.choice(["ATM", "BRANCH"]), "CASH_DEPOSIT", "US", "CREDIT"])
for a in large_accts:   # one large wire each
    rows.append([a, rand_ts(), round(rng.uniform(50000, 250000), 2), "USD", "WIRE", "TRANSFER",
                 rng.choice(["US", "GB", "DE"]), "DEBIT"])
for a in hrc_accts:     # small payments to high-risk countries
    rows.append([a, rand_ts(), round(rng.uniform(50, 2500), 2), "USD", rng.choice(["CARD", "ONLINE"]),
                 "TRANSFER", rng.choice(HIGH_RISK), "DEBIT"])
for a in velocity_accts:  # 8 card payments, 60s apart
    t0 = rand_ts()
    for k in range(8):
        rows.append([a, t0 + timedelta(seconds=60 * k), round(rng.uniform(20, 400), 2), "USD", "CARD",
                     rng.choice(MCC), "US", "DEBIT"])
for _ in range(12):     # orphans: account does not exist
    rows.append(["A99999", rand_ts(), round(rng.uniform(10, 500), 2), "USD", "CARD", rng.choice(MCC), "US", "DEBIT"])

rows.sort(key=lambda r: r[1])
txns = []
for n, r in enumerate(rows, 1):
    txns.append([f"T{n:08d}", r[0], r[1].strftime("%Y-%m-%d %H:%M:%S"), r[2], r[3], r[4], r[5], r[6], r[7]])

dups = [list(t) for t in rng.sample([t for t in txns if t[1] != "A99999"], 40)]   # exact repeats
bad = []
for k in range(30):
    base = list(rng.choice(txns))
    base[0] = f"T9{k:07d}"
    if k < 10:
        base[3] = ""            # missing amount
    elif k < 20:
        base[3] = 0             # zero amount
    elif k < 25:
        base[3] = -50.0         # negative amount
    else:
        base[1] = ""            # missing account
    bad.append(base)

all_txns = txns + dups + bad
rng.shuffle(all_txns)
tx_hdr = ["transaction_id", "account_id", "txn_timestamp", "amount", "currency", "channel",
          "merchant_category", "counterparty_country", "direction"]
cut = "2026-11-20 00:00:00"
write(os.path.join(out, "transactions", "transactions-2026-12-09-batch01.csv"), tx_hdr, [t for t in all_txns if t[2] < cut])
write(os.path.join(out, "transactions", "transactions-2026-12-09-batch02.csv"), tx_hdr, [t for t in all_txns if t[2] >= cut])

expected = {
    "customers_bronze_rows": len(v1) + len(v2),
    "customers_silver_total_rows_incl_history": 200 + len(v2),
    "customers_silver_current_rows": 200,
    "customers_with_history": len(v2),
    "accounts_bronze_rows": len(accounts),
    "transactions_bronze_rows": len(all_txns),
    "transactions_quarantined_rows": len(bad),
    "transactions_silver_rows": len(txns),
    "duplicate_rows_removed": len(dups),
    "orphan_transactions": 12,
    "suspicious_by_rule": {"STRUCTURING": 12, "LARGE_AMOUNT": 10, "HIGH_RISK_COUNTRY": 15, "VELOCITY": 20},
    "suspicious_total": 57,
    "structuring_accounts": sorted(struct_accts),
    "velocity_accounts": sorted(velocity_accts),
}
exp_path = os.path.join(out, "expected_results.json")
if os.path.exists(exp_path):
    sys.exit(f"Refusing to overwrite existing file: {exp_path}")
with open(exp_path, "w", encoding="utf-8") as f:
    json.dump(expected, f, indent=2)
print(json.dumps(expected, indent=2))
