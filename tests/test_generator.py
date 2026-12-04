"""Tests for the fake data generator. These run without a database."""

import csv
import json
from collections import Counter
from datetime import date
from decimal import Decimal

import pytest

from generator.generate import generate

START = date(2026, 11, 2)


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    path = tmp_path_factory.mktemp("data")
    generate(path, START, days=14, seed=42)
    return path


def issues(out):
    with (out / "expected" / "planted_issues.jsonl").open() as f:
        return [json.loads(line) for line in f]


def test_same_seed_same_files(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    generate(a, START, days=5, seed=7)
    generate(b, START, days=5, seed=7)
    files_a = sorted(p.relative_to(a) for p in a.rglob("*.csv"))
    files_b = sorted(p.relative_to(b) for p in b.rglob("*.csv"))
    assert files_a == files_b
    for rel in files_a:
        assert (a / rel).read_text() == (b / rel).read_text()


def test_every_lender_sends_accounts_every_day(out):
    for i in range(14):
        day = date.fromordinal(START.toordinal() + i).isoformat()
        names = {p.name for p in (out / "incoming" / day).glob("*_accounts_*.csv")}
        assert {f"{l}_accounts_{day.replace('-', '')}.csv"
                for l in ("alder", "birch", "cedar")} == names


def test_all_issue_types_are_planted(out):
    kinds = Counter(i["type"] for i in issues(out))
    for kind in ("duplicate_row", "missing_account_id", "missing_amount", "orphan_payment",
                 "reversal", "late_file", "resent_file", "missing_file", "schema_change"):
        assert kinds[kind] > 0, f"no {kind} planted"


def test_late_file_lands_in_a_later_folder(out):
    late = next(i for i in issues(out) if i["type"] == "late_file")
    assert (out / "incoming" / late["arrived"] / late["file"]).exists()
    assert not (out / "incoming" / late["business_date"] / late["file"]).exists()


def test_resent_file_is_identical(out):
    resent = next(i for i in issues(out) if i["type"] == "resent_file")
    first = out / "incoming" / resent["business_date"] / resent["file"]
    again = out / "incoming" / resent["arrived_again"] / resent["file"]
    assert first.read_text() == again.read_text()


def test_answer_key_matches_clean_alder_payments(out):
    """Dedupe alder's payments and drop junk rows: totals should equal the answer key."""
    accounts, payments = set(), {}
    for path in (out / "incoming").rglob("alder_*.csv"):
        with path.open() as f:
            for row in csv.DictReader(f):
                if "accounts" in path.name and row["account_id"]:
                    accounts.add(row["account_id"])
                elif "payments" in path.name:
                    payments[row["payment_id"]] = row
    totals = Counter()
    for p in payments.values():
        if p["amount"] and Decimal(p["amount"]) != 0 and p["account_id"] in accounts:
            totals[p["payment_date"]] += Decimal(p["amount"])

    with (out / "expected" / "daily_collections.csv").open() as f:
        for row in csv.DictReader(f):
            if row["lender"] == "alder":
                assert totals[row["business_date"]] == Decimal(row["total_collected"])
