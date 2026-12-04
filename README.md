# collections-data-pipeline

A small, honest version of a real debt-collection data problem: three fake lenders send
messy daily files, and the pipeline has to turn them into numbers you can trust, with
replay and recovery built in.

All data is synthetic. No real consumer data is used anywhere.

> **Status:** week 1 scaffold. The fake data generator and raw loader work. Weeks 2 to 6
> are mine to build; each one is marked with `TODO(week N)` in the code.

## How it flows (target)

```mermaid
flowchart LR
    G[Generator<br/>3 fake lenders] -->|daily CSVs| I[data/incoming]
    I -->|loader, week 1<br/>idempotent, week 4| R[(Postgres<br/>raw schema)]
    R -->|dbt staging, week 3| S[(staging)]
    S -->|dbt marts + snapshot| M[(marts)]
    M --> Q{Quality checks<br/>week 5}
    Q -->|pass| OK[Daily collections<br/>current balances]
    Q -->|fail| X[Quarantine + runbook]
    D[Dagster, week 4] -.orchestrates.-> R & S & M & Q
```

## Quick start

Needs Docker and Python 3.11+.

```bash
make setup                 # create .venv and install packages
source .venv/bin/activate
make all                   # start Postgres, generate 14 days of files, load them
make psql                  # explore: \dt raw.*
make test                  # run pytest
```

`make help` lists every command. Postgres runs at `localhost:5432`, user, password and
database in `docker-compose.yml` (local only).

## The fake data

`python -m generator.generate` writes 14 days of files for three lenders into
`data/incoming/<arrival-date>/<lender>_<kind>_<business-date>.csv`. The same `--seed`
always gives the same files.

| Lender | Format quirks |
|---|---|
| **alder** (Alder Bank) | The tidy one: ISO dates, dollars, snake_case headers. Adds a new column partway through. |
| **birch** (Birch Credit Union) | Different header names, `MM/DD/YYYY` dates, money in cents. |
| **cedar** (Cedar Card Services) | Pipe-delimited, `$1,234.56` amounts, `DD-Mon-YYYY` dates, "LAST, First" names with trailing spaces, mixed-case emails, 3 phone formats, lowercase states. |

**Planted problems** (all recorded in the answer key):

| Problem | What it tests |
|---|---|
| Duplicate rows in a file | Dedupe |
| Same file delivered twice (alder) | Idempotent loads |
| File arrives 2 days late (cedar) | Late-arriving data, partitions |
| File never arrives (birch) | Gap detection, reconciliation that can't balance |
| Blank account ids and blank amounts | Not-null checks, quarantine |
| Payments for accounts that don't exist | Referential integrity |
| Zero-dollar payments | Business-rule checks |
| Negative payments (reversals) | These are *valid*. Don't filter them out blindly. |
| New column appears (alder) | Schema drift, data contracts |

**Answer key:** `data/expected/` holds the true daily totals, true final balances and a
list of every planted issue. `make load-expected` loads them into the `expected` schema
so you can check your work with SQL. The pipeline itself must never read it.

## 6-week plan

Each week has study plus one build step for this repo.

| Week | Focus | Build | Where | Done when |
|---|---|---|---|---|
| **1** | Advanced SQL: window functions, CTEs, EXPLAIN, dedupe and gap queries | Repo, Docker Postgres, fake data generator, raw loader ✅. Then the exercises. | [`sql/exercises/week1_sql.sql`](sql/exercises/week1_sql.sql) | You can solve 10 medium window-function problems without notes, and the fake data loads |
| **2** | Data modeling: star schema, facts vs dimensions, SCD type 2 | Model accounts, consumers, payments and balance history; write the schema doc | [`docs/data_model.md`](docs/data_model.md) | You can draw the model on paper and explain why balance history is SCD type 2 |
| **3** | dbt: sources, staging vs marts, `ref()`, incremental models, tests, snapshots | Staging and mart models; a snapshot for balance history; unique, not-null and relationship tests | [`dbt/`](dbt/README.md) | `dbt build` runs clean and catches the planted bad rows |
| **4** | Dagster and pipeline design: assets, schedules, partitions, retries, idempotency, backfills | Daily partitioned loads, re-runnable without double-counting, with retries | [`orchestration/`](orchestration/README.md), [`loader/load_raw.py`](loader/load_raw.py) | You can delete a day, backfill it, and totals match exactly |
| **5** | Data quality, contracts, reconciliation; pytest for loaders | Freshness and row-count checks, reconciliation report, quarantine, loader tests | [`quality/`](quality/README.md), [`tests/`](tests/), [`RUNBOOK.md`](RUNBOOK.md) | A broken file triggers an alert, the runbook says what to do, tests run in CI |
| **6** | System design, Docker, GitHub Actions, S3/IAM basics, PII masking | dbt tests and pytest in CI on every push; mask PII; design doc and final README | [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`docs/DESIGN.md`](docs/DESIGN.md) | You can walk through the whole project, its tradeoffs and build vs buy, in 15 minutes |

Find every open task with:

```bash
grep -rn "TODO(week" --include="*.py" --include="*.md" --include="*.sql" --include="*.yml" .
```

## Repo layout

```
generator/          fake lender files + answer key           (week 1, done)
loader/             raw loader (append-only for now)         (week 1 done, week 4 TODO)
sql/                raw schema + SQL exercises               (week 1)
docs/               data model (week 2), design doc (week 6)
dbt/                dbt project                              (week 3)
orchestration/      Dagster project                          (week 4)
quality/            checks, reconciliation, quarantine       (week 5)
tests/              pytest                                   (grows every week)
RUNBOOK.md          what to do when a check fails            (week 5)
.github/workflows/  CI: tests + a full generate-and-load run on every push
```

## Known gaps (on purpose, for now)

- The loader appends. Run `make load` twice and every row is in raw twice. That's the
  week 4 problem to solve, and a good interview story once it's fixed.
- New columns are added silently. Week 5 replaces that with a schema contract.
- Nothing is masked yet. Week 6.
