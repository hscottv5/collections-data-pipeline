"""Generate messy daily files from three fake lenders.

Every lender sends two files per business day:
  * accounts  - accounts that were placed or changed that day (a snapshot row per account)
  * payments  - payments received that day

Files land in data/incoming/<arrival-date>/<lender>_<kind>_<business-date>.csv.
The arrival date is usually the business date, but not always (see "late files").

Each lender has its own format, and the generator plants known problems on purpose.
It also writes an answer key to data/expected/ so you can check your pipeline later:
  * planted_issues.jsonl   - every problem it planted, one JSON object per line
  * daily_collections.csv  - the true collected total per lender per day
  * final_balances.csv     - the true balance of every account on the last day

All data is synthetic. Names, emails and phone numbers are made up.

Usage:
    python -m generator.generate --days 14 --start 2026-11-02 --seed 42
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

FIRST_NAMES = [
    "Avery", "Jordan", "Riley", "Casey", "Morgan", "Taylor", "Quinn", "Reese",
    "Jamie", "Rowan", "Sage", "Parker", "Drew", "Emerson", "Hayden", "Kendall",
]
LAST_NAMES = [
    "Alvarez", "Brooks", "Chen", "Diaz", "Ellis", "Foster", "Garcia", "Hughes",
    "Ibrahim", "Jensen", "Kim", "Lopez", "Morris", "Nguyen", "Okafor", "Patel",
]
STATES = ["NY", "NJ", "CT", "PA", "MA", "FL", "TX", "CA", "IL", "GA"]
PAY_METHODS = ["ach", "debit_card", "check"]


@dataclass
class Account:
    account_id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    state: str
    charge_off_date: date
    balance: Decimal
    status: str = "open"


@dataclass
class Payment:
    payment_id: str
    account_id: str
    payment_date: date
    amount: Decimal
    method: str


@dataclass
class LenderState:
    code: str
    accounts: dict[str, Account] = field(default_factory=dict)
    next_account: int = 1
    next_payment: int = 1


# ---------------------------------------------------------------------------
# Each lender formats its files differently. This is the "messy" part.
# ---------------------------------------------------------------------------

def money_dollars(v: Decimal) -> str:
    return f"{v:.2f}"


def money_cents(v: Decimal) -> str:
    return str(int((v * 100).to_integral_value()))


def money_pretty(v: Decimal) -> str:
    sign = "-" if v < 0 else ""
    return f"{sign}${abs(v):,.2f}"


LENDERS = {
    # Alder Bank: the "good" lender. ISO dates, dollars, snake_case headers.
    "alder": {
        "account_headers": ["account_id", "first_name", "last_name", "email", "phone",
                            "state", "charge_off_date", "balance", "status", "as_of_date"],
        "payment_headers": ["payment_id", "account_id", "payment_date", "amount", "method"],
        "date": lambda d: d.isoformat(),
        "money": money_dollars,
        "delimiter": ",",
    },
    # Birch Credit Union: different column names, US dates, amounts in cents.
    "birch": {
        "account_headers": ["AcctNo", "FirstName", "LastName", "Email", "Phone",
                            "State", "ChargeOffDt", "BalanceCents", "Status", "AsOfDt"],
        "payment_headers": ["PmtId", "AcctNo", "PmtDt", "AmountCents", "Method"],
        "date": lambda d: d.strftime("%m/%d/%Y"),
        "money": money_cents,
        "delimiter": ",",
    },
    # Cedar Card Services: pipe-delimited, "$1,234.56" amounts, sloppy text.
    "cedar": {
        "account_headers": ["Account Number", "Name", "E-mail", "Phone #", "ST",
                            "Charge Off", "Current Balance", "Acct Status", "Report Date",
                            "Branch Code"],
        "payment_headers": ["Txn Ref", "Account Number", "Txn Date", "Amount", "Channel"],
        "date": lambda d: d.strftime("%d-%b-%Y"),
        "money": money_pretty,
        "delimiter": "|",
    },
}


def fake_phone(rng: random.Random, style: int) -> str:
    a, b, c = rng.randint(200, 989), rng.randint(200, 999), rng.randint(0, 9999)
    return [f"{a}-{b}-{c:04d}", f"({a}) {b}-{c:04d}", f"{a}{b}{c:04d}"][style % 3]


def new_account(rng: random.Random, lender: LenderState, as_of: date) -> Account:
    first, last = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)
    acct_id = f"{lender.code[0].upper()}{lender.next_account:06d}"
    lender.next_account += 1
    return Account(
        account_id=acct_id,
        first_name=first,
        last_name=last,
        email=f"{first}.{last}{rng.randint(1, 999)}@example.com".lower(),
        phone=fake_phone(rng, 0),
        state=rng.choice(STATES),
        charge_off_date=as_of - timedelta(days=rng.randint(60, 900)),
        balance=Decimal(rng.randint(15000, 800000)) / 100,
    )


def account_row(lender_code: str, a: Account, as_of: date, rng: random.Random) -> list[str]:
    fmt = LENDERS[lender_code]
    d, m = fmt["date"], fmt["money"]
    if lender_code == "cedar":
        name = f"{a.last_name.upper()}, {a.first_name}  "  # trailing spaces on purpose
        email = a.email.upper() if rng.random() < 0.3 else a.email
        phone = fake_phone(rng, rng.randint(0, 2))
        return [a.account_id, name, email, phone, a.state.lower(), d(a.charge_off_date),
                m(a.balance), a.status.upper(), d(as_of), rng.choice(["01", "02", "N/A", ""])]
    return [a.account_id, a.first_name, a.last_name, a.email, a.phone, a.state,
            d(a.charge_off_date), m(a.balance), a.status, d(as_of)]


def payment_row(lender_code: str, p: Payment) -> list[str]:
    fmt = LENDERS[lender_code]
    return [p.payment_id, p.account_id, fmt["date"](p.payment_date),
            fmt["money"](p.amount), p.method]


def write_csv(path: Path, headers: list[str], rows: list[list[str]], delimiter: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f, delimiter=delimiter)
        w.writerow(headers)
        w.writerows(rows)


# ---------------------------------------------------------------------------
# Main simulation
# ---------------------------------------------------------------------------

def generate(out_dir: Path, start: date, days: int, seed: int,
             initial_accounts: int = 150) -> dict:
    """Simulate `days` business days and write files under out_dir. Returns a summary."""
    rng = random.Random(seed)
    incoming = out_dir / "incoming"
    expected = out_dir / "expected"
    for p in (incoming, expected):
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True)

    lenders = {code: LenderState(code) for code in LENDERS}
    issues: list[dict] = []
    daily_totals: list[dict] = []
    business_days = [start + timedelta(days=i) for i in range(days)]

    # Pick the days where special problems happen (only if the run is long enough).
    late_day = business_days[min(4, days - 1)]          # cedar payments arrive 2 days late
    resend_day = business_days[min(5, days - 1)]        # alder payments file sent twice
    missing_day = business_days[min(8, days - 1)]       # birch payments file never arrives
    schema_change_day = business_days[min(10, days - 1)]  # alder adds a column

    for day_idx, today in enumerate(business_days):
        for code, lender in lenders.items():
            fmt = LENDERS[code]
            changed: dict[str, Account] = {}

            # 1. Placements: a big batch on day one, a trickle after that.
            n_new = initial_accounts if day_idx == 0 else rng.randint(0, 8)
            for _ in range(n_new):
                a = new_account(rng, lender, today)
                lender.accounts[a.account_id] = a
                changed[a.account_id] = a

            # 2. Payments from open accounts.
            payments: list[Payment] = []
            open_accts = [a for a in lender.accounts.values()
                          if a.status == "open" and a.account_id not in changed]
            for a in rng.sample(open_accts, k=min(len(open_accts), rng.randint(5, 20))):
                if rng.random() < 0.15:
                    amount = a.balance  # paid in full
                else:
                    amount = min(a.balance, Decimal(rng.randint(2500, 40000)) / 100)
                p = Payment(f"{code.upper()}-P{lender.next_payment:07d}", a.account_id,
                            today, amount, rng.choice(PAY_METHODS))
                lender.next_payment += 1
                payments.append(p)
                a.balance -= amount
                if a.balance == 0:
                    a.status = "paid_in_full"
                changed[a.account_id] = a

            # 3. A reversal (bounced payment): negative amount, balance goes back up.
            if day_idx > 2 and rng.random() < 0.3:
                prior = [a for a in lender.accounts.values() if a.status == "open"]
                if prior:
                    a = rng.choice(prior)
                    amt = Decimal(rng.randint(2500, 15000)) / 100
                    p = Payment(f"{code.upper()}-P{lender.next_payment:07d}", a.account_id,
                                today, -amt, "reversal")
                    lender.next_payment += 1
                    payments.append(p)
                    a.balance += amt
                    changed[a.account_id] = a
                    issues.append({"lender": code, "business_date": today.isoformat(),
                                   "type": "reversal", "payment_id": p.payment_id,
                                   "note": "Negative amount is a real bounced payment. "
                                           "It is valid and reduces the day's total."})

            # 4. A few disputes.
            for a in rng.sample(list(lender.accounts.values()), k=1):
                if a.status == "open" and rng.random() < 0.2:
                    a.status = "disputed"
                    changed[a.account_id] = a

            # The true total for the day is the clean payments list.
            daily_totals.append({
                "lender": code,
                "business_date": today.isoformat(),
                "payment_count": len(payments),
                "total_collected": f"{sum((p.amount for p in payments), Decimal('0')):.2f}",
                "delivered": not (code == "birch" and today == missing_day),
            })

            # ---------------- Build rows, then plant problems ----------------
            acct_rows = [account_row(code, a, today, rng) for a in changed.values()]
            pay_rows = [payment_row(code, p) for p in payments]
            acct_headers = list(fmt["account_headers"])
            pay_headers = list(fmt["payment_headers"])

            # Exact duplicate rows (same file).
            if pay_rows and rng.random() < 0.5:
                dup = rng.choice(pay_rows)
                pay_rows.insert(rng.randint(0, len(pay_rows)), list(dup))
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "duplicate_row", "file": "payments",
                               "payment_id": dup[0]})
            if acct_rows and rng.random() < 0.4:
                dup = rng.choice(acct_rows)
                acct_rows.append(list(dup))
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "duplicate_row", "file": "accounts",
                               "account_id": dup[0]})

            # Missing required fields.
            if acct_rows and rng.random() < 0.3:
                bad = list(rng.choice(acct_rows))
                bad[0] = ""
                acct_rows.append(bad)
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "missing_account_id", "file": "accounts"})
            if pay_rows and rng.random() < 0.25:
                pid = f"{code.upper()}-X{day_idx:03d}"
                pay_rows.append([pid, rng.choice(pay_rows)[1], fmt["date"](today), "",
                                 "ach"])
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "missing_amount", "file": "payments",
                               "payment_id": pid})

            # Orphan payment: account the lender never sent us.
            if rng.random() < 0.2:
                pid = f"{code.upper()}-O{day_idx:03d}"
                ghost = f"{code[0].upper()}9{rng.randint(10000, 99999)}"
                pay_rows.append([pid, ghost, fmt["date"](today),
                                 fmt["money"](Decimal("50.00")), "ach"])
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "orphan_payment", "payment_id": pid,
                               "account_id": ghost})

            # Zero-dollar payment (junk row).
            if rng.random() < 0.15:
                pid = f"{code.upper()}-Z{day_idx:03d}"
                pay_rows.append([pid, rng.choice(list(lender.accounts)), fmt["date"](today),
                                 fmt["money"](Decimal("0")), "ach"])
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "zero_amount", "payment_id": pid})

            # Schema change: alder quietly adds a column from this day on.
            if code == "alder" and today >= schema_change_day:
                acct_headers.append("placement_source")
                acct_rows = [r + [rng.choice(["primary", "secondary"])] for r in acct_rows]
                if today == schema_change_day:
                    issues.append({"lender": code, "business_date": today.isoformat(),
                                   "type": "schema_change", "file": "accounts",
                                   "note": "New column placement_source appears."})

            # ---------------- Write files, with delivery problems ----------------
            stamp = today.strftime("%Y%m%d")
            acct_name = f"{code}_accounts_{stamp}.csv"
            pay_name = f"{code}_payments_{stamp}.csv"
            arrival = today

            write_csv(incoming / arrival.isoformat() / acct_name, acct_headers, acct_rows,
                      fmt["delimiter"])

            if code == "birch" and today == missing_day:
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "missing_file", "file": pay_name,
                               "note": "Never delivered. Totals for this day can't match."})
                continue

            pay_arrival = arrival
            if code == "cedar" and today == late_day and day_idx + 2 < days:
                pay_arrival = business_days[day_idx + 2]
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "late_file", "file": pay_name,
                               "arrived": pay_arrival.isoformat()})
            write_csv(incoming / pay_arrival.isoformat() / pay_name, pay_headers, pay_rows,
                      fmt["delimiter"])

            if code == "alder" and today == resend_day and day_idx + 1 < days:
                resend_to = business_days[day_idx + 1]
                write_csv(incoming / resend_to.isoformat() / pay_name, pay_headers, pay_rows,
                          fmt["delimiter"])
                issues.append({"lender": code, "business_date": today.isoformat(),
                               "type": "resent_file", "file": pay_name,
                               "arrived_again": resend_to.isoformat(),
                               "note": "Same file delivered twice. Load it twice and "
                                       "you double-count."})

    # ---------------- Answer key ----------------
    with (expected / "planted_issues.jsonl").open("w") as f:
        for issue in issues:
            f.write(json.dumps(issue) + "\n")

    with (expected / "daily_collections.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(daily_totals[0]))
        w.writeheader()
        w.writerows(daily_totals)

    with (expected / "final_balances.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lender", "account_id", "balance", "status"])
        for code, lender in lenders.items():
            for a in lender.accounts.values():
                w.writerow([code, a.account_id, f"{a.balance:.2f}", a.status])

    return {
        "days": days,
        "accounts": sum(len(l.accounts) for l in lenders.values()),
        "files": sum(1 for _ in incoming.rglob("*.csv")),
        "issues": len(issues),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 11, 2))
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    summary = generate(args.out, args.start, args.days, args.seed)
    print(f"Wrote {summary['files']} files for {summary['accounts']} accounts over "
          f"{summary['days']} days, with {summary['issues']} planted issues.")
    print(f"Answer key: {args.out / 'expected'}")


if __name__ == "__main__":
    main()
