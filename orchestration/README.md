# Dagster orchestration (week 4)

TODO(week 4): build the Dagster project here.

1. `pip install dagster dagster-webserver dagster-dbt` and add them to requirements.txt.
2. Make the raw load a **daily-partitioned asset** (partition = arrival date) that calls
   the code in `loader/`.
3. Make loads **idempotent**: re-running a partition must not double-count. Pick an
   approach (delete-then-insert per file, or skip files already in `raw.load_log`
   with the same checksum) and write down why.
4. Wire the dbt models in as downstream assets (`dagster-dbt`).
5. Add a **retry policy** and a **schedule**.
6. Handle the late cedar file: what happens to the day it belongs to?

Done when you can delete a day, backfill it, and `fct_daily_collections` matches
`expected.daily_collections` exactly.
