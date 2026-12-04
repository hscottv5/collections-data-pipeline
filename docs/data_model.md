# Data model (week 2)

TODO(week 2): fill this in. Draw it on paper first, then write it here.

## Questions to answer
- What is one row in each table (the "grain")?
- Which tables are facts (events: payments) and which are dimensions (things: accounts, consumers, lenders)?
- An account's balance and status change over time. How do you answer "what was the
  balance of A000042 on Nov 7?" Why is this a slowly changing dimension (type 2)?
- Is a consumer the same thing as an account? What if one person has accounts at two lenders?
- Which columns are PII? (You'll mask them in week 6.)

## Tables
| Table | Grain | Type | Key | Notes |
|---|---|---|---|---|
| dim_lender | | | | |
| dim_account | | | | |
| dim_account_history (SCD2) | | | | |
| fct_payment | | | | |
| fct_daily_collections | | | | |

## Diagram
TODO: paste a Mermaid ER diagram here (GitHub renders ```mermaid blocks).
