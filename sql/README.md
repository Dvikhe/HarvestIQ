# Week 3 SQL build

Run the SQL files in order from a DuckDB connection after ingestion creates stg_ledger and the market import creates fact_market_daily. The first file builds fact_transaction; the second builds v_transaction_measures.

## Inputs

stg_ledger needs source_file, source_row_number, status and the 18 original ledger columns from VALIDATION.md. Values are expected as text for safe parsing. Accepted statuses are loaded and corrected; set-aside rows stay out.

fact_market_daily needs one row per market, variety and date with market, variety, market_date, and min/modal/max prices per quintal. The source import and provenance are prerequisites; these SQL files do not create public market rows.

## Measures and rules

- Quantity uses QTY and UNIT: bags × 0.5, kg ÷ 100, quintals unchanged.
- A rate below ₹100 is treated as rupees per kg and multiplied by 100, per the design.
- Grade mapping follows the approved aliases for Gulla, Medium and Kirri; unresolved values remain unchanged.
- Purchase comparisons use Agra. Sales use their ledger market; Direct uses Agra. Variety joins are exact until an approved alias map exists. Missing matches remain null.
- reference_price_per_qtl follows Gulla=max, Medium=modal, Kirri=min. price_gap_per_qtl is transaction rate minus reference price. payment_delay_days is calendar days from transaction to valid payment date.
- Names, mobile numbers and villages are omitted from the clean analytical table.

## Verification blocker

The workspace had the design and validation report, but no staged ledger table, original archive or imported market data. The filtered data.gov.in preview showed prices but required login to export and did not show arrivals. The build has not been run against project inputs; keep the PR in draft until the input tables are supplied and the full daily price-and-arrival source is resolved.
