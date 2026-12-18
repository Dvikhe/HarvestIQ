# HarvestIQ design

Public architecture overview for the potato trading and storage analytics project. Client records and detailed business rules are kept in the private review document.

## Data flow

1. Read monthly ledger files and downloaded market files without changing the originals.
2. Parse dates and units, normalize labels, validate each row and record corrections or exclusions.
3. Build clean transaction, market, stock and payment tables in DuckDB over Parquet.
4. Calculate measures once and expose the clean tables to the Streamlit dashboard and reports.

## Tables

- Staging ledger — source file, row number, original values, validation status and reason. Keep restricted locally.
- Transactions — stable row key, date, type, coded party, variety, grade, quantity, rate, amount, market and chamber.
- Daily market prices — market, variety, date, price range, modal price, arrivals and source.
- Lot allocations — purchase key, sale key, allocated quantity and method.
- Monthly stock — opening stock, purchases, sales, losses and closing stock by chamber.
- Payments — transaction key, confirmed payment date and amount received when available.

## Measures

Compare each transaction with the reference price for its date and agreed market and grade. Mark missing matches explicitly. Calculate weighted prices from quantity and rate. Track stock by purchase lot and month, and distinguish weight loss from written-off bags. Storage result deducts purchase cost, the value of losses and chamber costs from gross value before loss. When starting from actual sale proceeds, do not deduct the same lost quantity twice. Record the agreed allocation and billing rules in the private decision log.

## Validation and checks

- Reconcile each input file to loaded, corrected and set-aside rows. Keep a reason for each correction or exclusion.
- Check dates, quantities, rates, amounts, duplicate rows, units and recognized labels. Flag uncertain values for review.
- Verify market price ordering, units, uniqueness and missing dates. Preserve source and download information.
- Reconcile monthly stock and flag negative balances. Check payment delays against confirmed dates.
- Test each rule with synthetic data and run the pipeline twice to verify repeatable results.
- Keep raw records, names and contact information out of Git, logs, screenshots and reports.

## Delivery and risks

Use one rebuild command, automated checks and reviewed pull requests. The dashboard shows prices, stock, storage results and payment delays with clear coverage indicators. Missing market data, unclear lot links and incomplete payment records remain flagged until resolved. Keep work within the initial data slice until the client approves the detailed design in writing.
