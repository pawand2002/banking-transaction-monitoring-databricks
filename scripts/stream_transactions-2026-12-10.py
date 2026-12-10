"""Push simulated banking transactions into Unity Catalog with Zerobus Ingest.

Events are deterministic (same transaction_ids every run) and include planted cases so the
downstream pipeline can be checked against known results:

  STRUCTURING      4 cash deposits of 9,000-9,999.99 on one account within 3 days   -> 2 alerts
  VELOCITY         6 card payments on one account within 5 minutes                  -> 2 alerts
  LARGE_AMOUNT     1 wire of 75,000.00                                              -> 1 alert
  HIGH_RISK_COUNTRY 1 wire to Iran (IR)                                             -> 1 alert
  normal           20 ordinary transactions on 20 different accounts                -> no alert
  duplicate        1 normal transaction sent twice (same transaction_id)            -> deduped in silver
  bad record       1 transaction with a negative amount                             -> quarantined

Usage:
  python stream_transactions-2026-12-10.py --dry-run
  python stream_transactions-2026-12-10.py --env-file .databricks/zerobus-dev.env

Credentials are read from the env file / environment, never from the command line, and are never printed.
Requires:  pip install databricks-zerobus-ingest-sdk
"""
import argparse
import os
import sys
import time
from datetime import datetime, timedelta, timezone

REQUIRED_ENV = ["ZEROBUS_SERVER_ENDPOINT", "DATABRICKS_WORKSPACE_URL",
                "DATABRICKS_CLIENT_ID", "DATABRICKS_CLIENT_SECRET", "ZEROBUS_TABLE_NAME"]

EXPECTED = {
    "events_sent": 34,
    "unique_transaction_ids": 33,
    "expected_in_silver": 32,
    "expected_quarantined": 1,
    "expected_duplicates_removed": 1,
    "expected_alerts": {"STRUCTURING": 2, "VELOCITY": 2, "LARGE_AMOUNT": 1, "HIGH_RISK_COUNTRY": 1},
}


def load_env_file(path):
    """Load KEY=VALUE lines into os.environ (existing environment variables win)."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


def micros(ts):
    return int(ts.timestamp() * 1_000_000)


def build_events(base):
    """Return a list of event dicts. `base` is the 'now' the scenarios are anchored to."""
    ev, n = [], 0

    def add(account, ts, amount, channel, direction, country="US", currency="USD", merchant="OTHER"):
        nonlocal n
        n += 1
        ev.append({"transaction_id": f"S{n:05d}", "account_id": account, "txn_timestamp": micros(ts),
                   "amount": f"{amount:.2f}",  # DECIMAL columns take a string in JSON records
                   "currency": currency, "channel": channel,
                   "merchant_category": merchant, "counterparty_country": country, "direction": direction})

    # 20 normal transactions on 20 different accounts, none near any alert threshold
    for i in range(20):
        add(f"A{101 + i:05d}", base - timedelta(minutes=30 + i * 7), 25 + i * 17.5,
            ["CARD", "ONLINE", "ATM", "WIRE"][i % 4], "DEBIT" if i % 3 else "CREDIT",
            country=["US", "GB", "DE", "FR"][i % 4], merchant=["GROCERY", "TRAVEL", "UTILITIES", "RETAIL"][i % 4])

    # structuring: 4 cash deposits of 9,000-9,999.99 within 3 days on one account
    for i, amt in enumerate([9500.00, 9200.00, 9800.00, 9650.00]):
        add("A00195", base - timedelta(days=3 - i * 1, hours=1), amt, "BRANCH", "CREDIT")

    # velocity: 6 card payments in 5 minutes on one account
    for i in range(6):
        add("A00196", base - timedelta(minutes=5 - i), 40 + i * 3.25, "CARD", "DEBIT", merchant="RETAIL")

    # large amount
    add("A00197", base - timedelta(minutes=2), 75000.00, "WIRE", "DEBIT", country="GB")

    # high-risk counterparty country
    add("A00198", base - timedelta(minutes=1), 1250.00, "WIRE", "DEBIT", country="IR")

    # duplicate: resend the first normal transaction (same transaction_id)
    ev.append(dict(ev[0]))

    # bad record: negative amount -> fails the amount_positive expectation -> quarantine
    add("A00110", base - timedelta(seconds=30), -50.00, "CARD", "DEBIT")

    return ev


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--env-file", help="file with KEY=VALUE credentials (e.g. .databricks/zerobus-dev.env)")
    ap.add_argument("--dry-run", action="store_true", help="print the events instead of sending them")
    ap.add_argument("--limit", type=int, help="send only the first N events (smoke test)")
    args = ap.parse_args()

    base = datetime.now(timezone.utc).replace(microsecond=0)
    events = build_events(base)
    if args.limit:
        events = events[: args.limit]

    if args.dry_run:
        for e in events:
            print(e)
        print(f"\n{len(events)} events (dry run, nothing sent). Expected full-run results: {EXPECTED}")
        return 0

    if args.env_file:
        load_env_file(args.env_file)
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        sys.exit(f"Missing settings: {', '.join(missing)}")

    from zerobus.sdk.shared import AckCallback, StreamConfigurationOptions, TableProperties
    from zerobus.sdk.sync import ZerobusSdk

    state = {"last_offset": None, "errors": []}

    class Progress(AckCallback):
        def on_ack(self, offset):  # runs on an SDK thread; keep it fast
            state["last_offset"] = offset

        def on_error(self, offset, error_message):
            state["errors"].append((offset, error_message))

    sdk = ZerobusSdk(os.environ["ZEROBUS_SERVER_ENDPOINT"], os.environ["DATABRICKS_WORKSPACE_URL"])
    stream = sdk.create_stream(
        os.environ["DATABRICKS_CLIENT_ID"], os.environ["DATABRICKS_CLIENT_SECRET"],
        TableProperties(os.environ["ZEROBUS_TABLE_NAME"]),
        StreamConfigurationOptions(ack_callback=Progress()),
    )
    started = time.time()
    try:
        for e in events:
            stream.ingest_record_offset(e)  # queues and returns
        stream.flush()  # one durability boundary at the end of the batch
    finally:
        stream.close()

    print(f"Sent {len(events)} events to {os.environ['ZEROBUS_TABLE_NAME']} in {time.time() - started:.1f}s; "
          f"last acknowledged offset: {state['last_offset']}; errors: {len(state['errors'])}")
    for off, msg in state["errors"][:5]:
        print(f"  error at offset {off}: {msg}")
    print("Rows become queryable about 5 seconds after the acknowledgment.")
    return 1 if state["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
