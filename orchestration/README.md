# Temporal orchestration (week 4)

January runs its workflows on Temporal, so this project does too.

TODO(week 4): build the Temporal worker and workflows here.

1. Install the [Temporal CLI](https://docs.temporal.io/cli) and start a local dev server
   with `temporal server start-dev` (web UI at http://localhost:8233). Then
   `pip install temporalio` and add it to requirements.txt.
2. Learn the split: a **workflow** is deterministic code that decides what happens next;
   an **activity** does the real work (read a file, write to Postgres) and is the thing
   that gets retried. Keep I/O out of workflow code.
3. Write a `LoadFileWorkflow` that takes one file (lender, business date, path) and
   calls activities: validate, load to raw, record in `raw.load_log`. Reuse the code in
   `loader/`.
4. Make loads **idempotent**: re-running the workflow for the same file must not
   double-count. Use a stable **workflow ID** (e.g. `load-alder_payments_20261107`) so
   Temporal rejects a duplicate run, and make the activity itself safe to repeat
   (delete-then-insert per file, or skip a file already in `raw.load_log` with the same
   checksum). Write down why you need both.
5. Add a **retry policy** with backoff on the activities, and a non-retryable error
   type for bad files (those should go to quarantine in week 5, not retry forever).
6. Add a daily **schedule** (`temporal schedule create`) that starts one workflow per
   new file, then kicks off `dbt build`.
7. Handle the late cedar file: what happens to the day it belongs to?

Done when you can delete a day, re-run it, and the daily totals match
`expected.daily_collections` exactly.

Useful: [Temporal Python SDK docs](https://docs.temporal.io/develop/python) and the free
courses at [learn.temporal.io](https://learn.temporal.io/).
