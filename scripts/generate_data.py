"""
Synthetic banking data generator.
Creates raw CSVs in data/raw/<YYYY-MM-DD>/ with deliberate data quality issues
(duplicates, nulls, negative amounts, invalid accounts) so the pipeline has
something real to clean and reconcile.

Usage:
    python scripts/generate_data.py --date 2026-11-30 --txns 5000
"""
import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

N_BRANCHES = 20
N_CUSTOMERS = 1000
ACCOUNT_TYPES = ["SAVINGS", "CURRENT", "SALARY"]
TXN_TYPES = ["DEBIT", "CREDIT"]
CHANNELS = ["ATM", "UPI", "NEFT", "IMPS", "POS", "NETBANKING"]


def gen_branches():
    return pd.DataFrame({
        "branch_id": [f"BR{i:03d}" for i in range(1, N_BRANCHES + 1)],
        "branch_name": [f"{fake.city()} Branch" for _ in range(N_BRANCHES)],
        "city": [fake.city() for _ in range(N_BRANCHES)],
        "ifsc": [f"BANK0{i:06d}" for i in range(1, N_BRANCHES + 1)],
    })


def gen_customers():
    return pd.DataFrame({
        "customer_id": [f"CUST{i:06d}" for i in range(1, N_CUSTOMERS + 1)],
        "name": [fake.name() for _ in range(N_CUSTOMERS)],
        "dob": [fake.date_of_birth(minimum_age=18, maximum_age=80) for _ in range(N_CUSTOMERS)],
        "phone": [fake.phone_number() for _ in range(N_CUSTOMERS)],
        "city": [fake.city() for _ in range(N_CUSTOMERS)],
        "kyc_status": [random.choice(["VERIFIED", "PENDING", "VERIFIED", "VERIFIED"]) for _ in range(N_CUSTOMERS)],
    })


def gen_accounts(customers, branches):
    rows = []
    for i, cust in enumerate(customers["customer_id"], start=1):
        rows.append({
            "account_id": f"ACC{i:08d}",
            "customer_id": cust,
            "branch_id": random.choice(branches["branch_id"].tolist()),
            "account_type": random.choice(ACCOUNT_TYPES),
            "opening_date": fake.date_between(start_date="-8y", end_date="-30d"),
            "balance": round(random.uniform(500, 500000), 2),
            "status": random.choice(["ACTIVE"] * 9 + ["DORMANT"]),
        })
    return pd.DataFrame(rows)


def gen_transactions(accounts, run_date, n):
    base = datetime.strptime(run_date, "%Y-%m-%d")
    acc_ids = accounts["account_id"].tolist()
    rows = []
    for i in range(n):
        rows.append({
            "txn_id": f"TXN{run_date.replace('-', '')}{i:07d}",
            "account_id": random.choice(acc_ids),
            "txn_type": random.choice(TXN_TYPES),
            "channel": random.choice(CHANNELS),
            "amount": round(random.expovariate(1 / 4000) + 10, 2),
            "txn_timestamp": base + timedelta(seconds=random.randint(0, 86399)),
            "status": random.choice(["SUCCESS"] * 19 + ["FAILED"]),
        })
    df = pd.DataFrame(rows)

    # ---- Inject bad data on purpose (~5%) ----
    bad = max(1, int(n * 0.05))
    idx = random.sample(range(n), bad * 4)
    df.loc[idx[:bad], "amount"] = -df.loc[idx[:bad], "amount"]          # negative amounts
    df.loc[idx[bad:2 * bad], "account_id"] = "ACC99999999"             # invalid account (orphan)
    df.loc[idx[2 * bad:3 * bad], "amount"] = None                      # null amounts
    df.loc[idx[3 * bad:], "txn_type"] = df.loc[idx[3 * bad:], "txn_type"].str.lower()  # inconsistent case
    dupes = df.sample(bad, random_state=1)                             # duplicate rows
    df = pd.concat([df, dupes], ignore_index=True).sample(frac=1, random_state=2)

    # ---- Suspicious pattern: one account, 12 txns within minutes ----
    sus_acc = random.choice(acc_ids)
    sus = [{
        "txn_id": f"TXN{run_date.replace('-', '')}S{j:05d}",
        "account_id": sus_acc, "txn_type": "DEBIT", "channel": "UPI",
        "amount": round(random.uniform(40000, 95000), 2),
        "txn_timestamp": base + timedelta(hours=2, minutes=j),
        "status": "SUCCESS",
    } for j in range(12)]
    return pd.concat([df, pd.DataFrame(sus)], ignore_index=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=datetime.today().strftime("%Y-%m-%d"))
    p.add_argument("--txns", type=int, default=5000)
    p.add_argument("--out", default="data/raw")
    args = p.parse_args()

    out = Path(args.out) / args.date
    out.mkdir(parents=True, exist_ok=True)

    branches = gen_branches()
    customers = gen_customers()
    accounts = gen_accounts(customers, branches)
    # Reseed per date so every day has different transactions (dims stay fixed)
    random.seed(int(args.date.replace("-", "")))
    txns = gen_transactions(accounts, args.date, args.txns)

    branches.to_csv(out / "branches.csv", index=False)
    customers.to_csv(out / "customers.csv", index=False)
    accounts.to_csv(out / "accounts.csv", index=False)
    txns.to_csv(out / "transactions.csv", index=False)

    print(f"Generated files in {out}")
    print(f"  branches={len(branches)} customers={len(customers)} "
          f"accounts={len(accounts)} transactions={len(txns)}")


if __name__ == "__main__":
    main()
