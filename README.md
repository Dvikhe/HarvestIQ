# Ledger validation

`validate_ledger.py` reads the original monthly ZIP directly and writes a JSON audit report containing only filenames, source row numbers, check names, and counts. It does not write transaction values or personal data.

Run it locally with:

```powershell
python validation/validate_ledger.py "C:\path\to\YCS_potato_ledger_Dec25_Nov26.zip" --output validation-report.json
```

The report records a per-file input count, exact header check, per-column blank/type/range checks, invalid and out-of-order dates, exact full-row duplicate copies, and any row containing an explicit `test`/`testing` marker. Duplicate and test locations are file plus CSV row number (header is row 1). The first copy of an exact duplicate is retained as the reference; the later copy is listed. Repeated transaction numbers by themselves are not classified as duplicates.

## Column checks

| Column | Check |
| --- | --- |
| TXN_NO | Required; opaque identifier is never printed |
| TXN_DATE | Required; parseable as ISO or explicit day-first numeric/month-name date |
| TYPE | Required; one of the source-supported purchase/sale labels |
| PARTY_CODE | May be blank; blank counted, value never printed |
| PARTY_NAME | May be blank; blank counted, value never printed |
| MOBILE | May be blank; blank counted, value never printed |
| VILLAGE | May be blank; blank counted, value never printed |
| VARIETY | Required nonblank |
| GRADE | Required nonblank |
| QTY | Required numeric and greater than zero |
| UNIT | Required; Bags, Qtl or Kg |
| RATE | Required numeric and nonnegative |
| AMOUNT | Required numeric and nonnegative |
| MARKET | May be blank; blank counted |
| PAY_DATE | May be blank; parseable when present and not earlier than TXN_DATE |
| REMARKS | May be blank; blank counted, value never printed |
| CHAMBER | May be blank; blank counted |
| BAGS | May be blank; numeric and nonnegative when present |

This is an input validation and inventory step. It does not silently correct ambiguous values, convert quantity units, or determine business-level exclusions. Those decisions remain documented in the row audit and client-approved rules.
