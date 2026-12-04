"""Load every incoming lender file into Postgres raw tables, as-is.

Week 1 version: deliberately simple.
  * One raw table per lender and file kind, e.g. raw.birch_payments.
  * Every column is TEXT, named after the file's header. Nothing is cleaned here;
    cleaning is dbt's job in week 3.
  * Each row also gets _source_file, _arrival_date, _row_num and _loaded_at so you
    can always trace a row back to the file it came from.
  * If a lender adds a column, the table gets that column too (ALTER TABLE).

KNOWN PROBLEM, on purpose: this loader just appends. Run it twice and every row
is loaded twice. Alder also re-sends one file. Fixing that (idempotent loads) is
the week 4 exercise. See the TODOs below.

Usage:
    python -m loader.load_raw                # load everything under data/incoming
    python -m loader.load_raw --arrival 2026-11-05   # load one arrival day
"""

from __future__ import annotations

import argparse
import csv
import os
import re
from datetime import date
from pathlib import Path

import psycopg
from psycopg import sql

DEFAULT_DSN = "postgresql://pipeline:pipeline@localhost:5432/collections"
FILE_RE = re.compile(r"^(?P<lender>[a-z]+)_(?P<kind>accounts|payments)_(?P<bdate>\d{8})\.csv$")
DELIMITERS = {"cedar": "|"}


def snake(name: str) -> str:
    """'Phone #' -> 'phone', 'ChargeOffDt' -> 'charge_off_dt', 'E-mail' -> 'e_mail'."""
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name.strip())
    name = re.sub(r"[^0-9a-zA-Z]+", "_", name).strip("_").lower()
    return name or "unnamed"


def ensure_table(cur: psycopg.Cursor, table: str, columns: list[str]) -> None:
    cur.execute(sql.SQL(
        "CREATE TABLE IF NOT EXISTS raw.{} ("
        "_source_file text NOT NULL, _arrival_date date NOT NULL, _row_num int NOT NULL, "
        "_loaded_at timestamptz NOT NULL DEFAULT now())"
    ).format(sql.Identifier(table)))
    for col in columns:
        cur.execute(sql.SQL("ALTER TABLE raw.{} ADD COLUMN IF NOT EXISTS {} text").format(
            sql.Identifier(table), sql.Identifier(col)))


def load_file(conn: psycopg.Connection, path: Path, arrival: date) -> int:
    m = FILE_RE.match(path.name)
    if not m:
        print(f"  skip (unknown file name): {path.name}")
        return 0
    lender, kind = m["lender"], m["kind"]
    table = f"{lender}_{kind}"

    with path.open(newline="") as f:
        reader = csv.reader(f, delimiter=DELIMITERS.get(lender, ","))
        header = [snake(h) for h in next(reader)]
        rows = list(reader)

    # TODO(week 4): make this idempotent. Ideas to compare in your design doc:
    #   - check raw.load_log and skip a file whose name + checksum was already loaded
    #   - or DELETE rows for this _source_file before inserting (replace the partition)
    # TODO(week 5): reject or quarantine a file whose header doesn't match the contract
    #   instead of silently adding columns.
    with conn.cursor() as cur:
        ensure_table(cur, table, header)
        cols = ["_source_file", "_arrival_date", "_row_num", *header]
        copy_stmt = sql.SQL("COPY raw.{} ({}) FROM STDIN").format(
            sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, cols)))
        with cur.copy(copy_stmt) as copy:
            for i, row in enumerate(rows, start=1):
                row = row + [""] * (len(header) - len(row))  # pad short rows
                values = [None if v == "" else v for v in row[: len(header)]]
                copy.write_row([path.name, arrival, i, *values])
        cur.execute(
            "INSERT INTO raw.load_log (source_file, arrival_date, target_table, row_count) "
            "VALUES (%s, %s, %s, %s)",
            (path.name, arrival, table, len(rows)),
        )
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--incoming", type=Path, default=Path("data/incoming"))
    parser.add_argument("--arrival", type=date.fromisoformat,
                        help="Only load files that arrived on this date")
    args = parser.parse_args()

    dsn = os.environ.get("DATABASE_URL", DEFAULT_DSN)
    day_dirs = sorted(p for p in args.incoming.iterdir() if p.is_dir())
    if args.arrival:
        day_dirs = [p for p in day_dirs if p.name == args.arrival.isoformat()]

    total = 0
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(Path("sql/00_raw_schema.sql").read_text())
        for day_dir in day_dirs:
            arrival = date.fromisoformat(day_dir.name)
            print(f"{arrival}:")
            for path in sorted(day_dir.glob("*.csv")):
                n = load_file(conn, path, arrival)
                print(f"  {path.name}: {n} rows")
                total += n
            conn.commit()
    print(f"Loaded {total} rows.")


if __name__ == "__main__":
    main()
