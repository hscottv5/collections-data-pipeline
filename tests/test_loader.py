"""Integration test for the raw loader. Needs Postgres (DATABASE_URL); skipped otherwise.

TODO(week 4): add a test that loads the same day twice and proves totals don't change.
TODO(week 5): add tests for your cleaning logic (dates, cents, "$1,234.56", blanks).
"""

import os
from datetime import date

import pytest

psycopg = pytest.importorskip("psycopg")

from generator.generate import generate
from loader.load_raw import load_file, snake

DSN = os.environ.get("DATABASE_URL")


@pytest.mark.parametrize("raw, clean", [
    ("Phone #", "phone"),
    ("ChargeOffDt", "charge_off_dt"),
    ("E-mail", "e_mail"),
    ("Account Number", "account_number"),
    ("AmountCents", "amount_cents"),
])
def test_snake(raw, clean):
    assert snake(raw) == clean


@pytest.mark.skipif(not DSN, reason="set DATABASE_URL to run database tests")
def test_load_one_day(tmp_path):
    generate(tmp_path, date(2026, 11, 2), days=2, seed=1)
    day = tmp_path / "incoming" / "2026-11-03"
    with psycopg.connect(DSN) as conn:
        cur = conn.cursor()
        cur.execute(open("sql/00_raw_schema.sql").read())
        cur.execute("DROP TABLE IF EXISTS raw.birch_accounts")
        loaded = load_file(conn, day / "birch_accounts_20261103.csv", date(2026, 11, 3))
        cur.execute("SELECT count(*), count(DISTINCT _source_file) FROM raw.birch_accounts")
        assert cur.fetchone() == (loaded, 1)
        conn.rollback()
