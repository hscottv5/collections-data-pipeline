-- Raw layer: files land here untouched. The loader creates one table per
-- lender and file kind (raw.alder_accounts, raw.birch_payments, ...) on the fly.
CREATE SCHEMA IF NOT EXISTS raw;

-- One row per file load. Week 4 uses this to make loads idempotent.
CREATE TABLE IF NOT EXISTS raw.load_log (
    load_id      bigserial PRIMARY KEY,
    source_file  text        NOT NULL,
    arrival_date date        NOT NULL,
    target_table text        NOT NULL,
    row_count    int         NOT NULL,
    loaded_at    timestamptz NOT NULL DEFAULT now()
);

-- Answer key from the generator, loaded by `make load-expected`.
-- Use it to check your queries and, in week 5, your reconciliation report.
CREATE SCHEMA IF NOT EXISTS expected;
