# Data quality (week 5)

TODO(week 5):

0. **Land files in S3 first.** Run MinIO in docker-compose as a local S3 stand-in
   (or use a real bucket), upload each incoming file there, and load from S3. Raw files
   kept forever in S3 are what make any day replayable. Compare this with buying
   Airbyte or Fivetran for ingestion in your design doc.
1. **Freshness:** alert when a lender's file hasn't arrived by a cutoff.
2. **Volume:** alert when a file's row count is far from its recent average.
3. **Schema contract:** each lender's expected columns, checked before load
   (alder's new column should be caught here, not silently added).
4. **Reconciliation report:** source file totals vs warehouse totals per lender per day.
   Fail CI if they don't match.
5. **Quarantine:** rows that fail checks go to a quarantine table with a reason,
   instead of being dropped or loaded.
6. Every alert links to an entry in `RUNBOOK.md`.

Done when a broken file triggers an alert, the runbook tells you what to do, and
tests run in CI.
