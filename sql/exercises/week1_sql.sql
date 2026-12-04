-- Week 1: SQL practice on your own messy data.
-- Run `make all` first, then `make psql` and work through these.
-- Write your answer under each prompt. Check yourself against the `expected`
-- schema where a hint says so. No answers here on purpose.

-- ---------------------------------------------------------------------------
-- Warm-up: get to know the raw layer
-- ---------------------------------------------------------------------------

-- 1. How many rows did each file load? (Hint: raw.load_log)

-- 2. For each lender, list the column names of its payments table and note
--    every way the formats differ (dates, money, headers).
--    (Hint: information_schema.columns)

-- ---------------------------------------------------------------------------
-- Dedupe (ROW_NUMBER)
-- ---------------------------------------------------------------------------

-- 3. Find every payment_id in raw.alder_payments that appears more than once.
--    Which ones are duplicates inside one file, and which come from the resent file?

-- 4. Using ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...), return exactly one
--    row per alder payment_id. Explain in a comment why you picked that ORDER BY.

-- ---------------------------------------------------------------------------
-- Cleaning on the fly
-- ---------------------------------------------------------------------------

-- 5. Convert birch amounts (cents, text) and cedar amounts ("$1,234.56", text)
--    to numeric dollars. Convert all three date formats to DATE.

-- 6. Find rows that can't be used: blank account ids, blank amounts, zero amounts,
--    and payments whose account the lender never sent (orphans).

-- ---------------------------------------------------------------------------
-- Running totals and LAG
-- ---------------------------------------------------------------------------

-- 7. Daily collections per lender, with a running total over the period.
--    Check: after deduping and dropping bad rows, your daily numbers should match
--    expected.daily_collections (except where delivered = false).

-- 8. For each account, show every balance it reported and the change from the
--    previous report using LAG(). Which accounts went UP? Why? (Hint: reversals)

-- ---------------------------------------------------------------------------
-- Gaps and lateness
-- ---------------------------------------------------------------------------

-- 9. Using generate_series, list every (lender, business_date) where a payments
--    file is missing. One of them is late, one never arrived. Tell them apart.

-- 10. Find files that arrived after their business date (compare the date in
--     _source_file with _arrival_date).

-- ---------------------------------------------------------------------------
-- Reading plans
-- ---------------------------------------------------------------------------

-- 11. Run EXPLAIN ANALYZE on your answer to 7. Add an index that helps, run it
--     again, and write one sentence on what changed.

-- 12. Reconcile: final balance per account from the raw data vs
--     expected.final_balances. List the accounts that don't match and why.
