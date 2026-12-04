"""Load the generator's answer key into the `expected` schema.

    expected.daily_collections  - true collected total per lender per day
    expected.final_balances     - true balance of every account on the last day
    expected.planted_issues     - every planted problem (JSON in a jsonb column)

Use these to check your answers. Never feed them into the pipeline itself:
a real lender doesn't send you an answer key.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg

from loader.load_raw import DEFAULT_DSN

DDL = """
CREATE SCHEMA IF NOT EXISTS expected;
DROP TABLE IF EXISTS expected.daily_collections, expected.final_balances,
                     expected.planted_issues;
CREATE TABLE expected.daily_collections (
    lender text, business_date date, payment_count int,
    total_collected numeric(14,2), delivered boolean);
CREATE TABLE expected.final_balances (
    lender text, account_id text, balance numeric(14,2), status text);
CREATE TABLE expected.planted_issues (issue_id serial, issue jsonb);
"""


def main(expected_dir: Path = Path("data/expected")) -> None:
    with psycopg.connect(os.environ.get("DATABASE_URL", DEFAULT_DSN)) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL)
            for table in ("daily_collections", "final_balances"):
                with (expected_dir / f"{table}.csv").open() as f, cur.copy(
                        f"COPY expected.{table} FROM STDIN WITH (FORMAT csv, HEADER true)"
                ) as copy:
                    copy.write(f.read())
            with (expected_dir / "planted_issues.jsonl").open() as f:
                for line in f:
                    cur.execute("INSERT INTO expected.planted_issues (issue) VALUES (%s)",
                                (json.dumps(json.loads(line)),))
    print("Loaded answer key into schema 'expected'.")


if __name__ == "__main__":
    main()
