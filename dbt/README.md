# dbt project (week 3)

TODO(week 3): create the dbt project here.

1. `pip install dbt-postgres` and add it to requirements.txt.
2. `dbt init` inside this folder (or write `dbt_project.yml` and `profiles.yml` by hand,
   pointing at the same Postgres as the loader).
3. Declare the raw tables as **sources** (`models/staging/_sources.yml`), with a
   freshness check on `_loaded_at`.
4. **Staging models**, one per raw table: rename columns to one standard, cast dates and
   money, trim text, dedupe. Every lender ends up with the same shape.
5. **Marts**: `fct_payment`, `dim_account`, `fct_daily_collections`.
6. A **snapshot** for account balance and status history (SCD type 2).
7. **Tests**: unique and not_null on keys, relationships (payment -> account),
   accepted_values on status. Then add a custom test that catches zero amounts.

Done when `dbt build` runs clean and the tests catch the planted bad rows
(compare with `expected.planted_issues`).

**Optional Snowflake swap:** January's warehouse is Snowflake. Once the models work on
Postgres, try a Snowflake free trial: `pip install dbt-snowflake`, add a second target in
`profiles.yml`, load the raw files through a stage, and run the same models there. Note
anything that needed changing (SQL dialect, types); that's good interview material.
