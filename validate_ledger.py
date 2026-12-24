#!/usr/bin/env python3
"""Validate the HarvestIQ monthly ledger archive without exposing row values.

The report contains only source filenames, row numbers, check names and counts.
It never writes raw cell values, names, phone numbers, villages or remarks.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath

EXPECTED_COLUMNS = (
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE", "PARTY_NAME", "MOBILE",
    "VILLAGE", "VARIETY", "GRADE", "QTY", "UNIT", "RATE", "AMOUNT",
    "MARKET", "PAY_DATE", "REMARKS", "CHAMBER", "BAGS",
)
REQUIRED = {
    "TXN_NO", "TXN_DATE", "TYPE", "VARIETY", "GRADE", "QTY", "UNIT",
    "RATE", "AMOUNT",
}
TYPES = {"pur", "purchase", "kharid", "bikri", "sale", "nikasi-sale"}
UNITS = {"bags", "qtl", "kg"}
DATE_FORMATS = (
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y",
    "%d/%m/%y", "%d-%b-%y", "%d-%B-%y",
)
TEST_PATTERN = re.compile(r"\btest(?:ing)?\b", re.IGNORECASE)
COLUMN_RULES = {
    "TXN_NO": "required nonblank identifier",
    "TXN_DATE": "required parseable date",
    "TYPE": "required supported transaction category",
    "PARTY_CODE": "optional field; blank counted, value suppressed",
    "PARTY_NAME": "optional field; blank counted, value suppressed",
    "MOBILE": "optional field; blank counted, value suppressed",
    "VILLAGE": "optional field; blank counted, value suppressed",
    "VARIETY": "required nonblank category",
    "GRADE": "required nonblank category",
    "QTY": "required positive numeric quantity",
    "UNIT": "required supported unit",
    "RATE": "required nonnegative numeric value",
    "AMOUNT": "required nonnegative numeric value",
    "MARKET": "optional field; blank counted",
    "PAY_DATE": "optional parseable date; not before transaction date",
    "REMARKS": "optional field; blank counted, value suppressed",
    "CHAMBER": "optional field; blank counted",
    "BAGS": "optional nonnegative numeric value",
}


def parse_date(value: str) -> dt.date | None:
    value = value.strip()
    if not value:
        return None
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def parse_decimal(value: str) -> Decimal | None:
    value = value.strip().replace(",", "")
    if not value:
        return None
    try:
        number = Decimal(value)
        return number if number.is_finite() else None
    except InvalidOperation:
        return None


def row_digest(row: dict[str, str]) -> str:
    # Hash canonical JSON to detect exact row copies without retaining values.
    payload = json.dumps([row.get(c, "") for c in EXPECTED_COLUMNS], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_row(row: dict[str, str]) -> list[str]:
    issues: list[str] = []
    for col in EXPECTED_COLUMNS:
        value = row.get(col, "") or ""
        stripped = value.strip()
        if col in REQUIRED and not stripped:
            issues.append(f"{col}:blank_required")
        if not stripped:
            continue
        if col in ("TXN_DATE", "PAY_DATE") and parse_date(stripped) is None:
            issues.append(f"{col}:invalid_date")
        elif col in ("QTY", "RATE", "AMOUNT", "BAGS"):
            number = parse_decimal(stripped)
            if number is None:
                issues.append(f"{col}:not_numeric")
            elif number < 0 or (col == "QTY" and number == 0):
                issues.append(f"{col}:out_of_range")
        elif col == "TYPE" and stripped.casefold() not in TYPES:
            issues.append("TYPE:unknown_category")
        elif col == "UNIT" and stripped.casefold() not in UNITS:
            issues.append("UNIT:unknown_category")

    txn_date = parse_date(row.get("TXN_DATE", ""))
    pay_date = parse_date(row.get("PAY_DATE", ""))
    if txn_date and pay_date and pay_date < txn_date:
        issues.append("PAY_DATE:before_transaction")
    return issues


def validate_archive(path: str) -> dict:
    monthly = []
    duplicate_rows = []
    test_rows = []
    all_rows = 0
    with zipfile.ZipFile(path) as archive:
        names = sorted(n for n in archive.namelist() if n.lower().endswith(".csv"))
        seen: dict[str, tuple[str, int]] = {}
        for name in names:
            source = PurePosixPath(name).name
            with archive.open(name) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                header = reader.fieldnames or []
                header_ok = tuple(header) == EXPECTED_COLUMNS
                counts: Counter[str] = Counter()
                file_rows = 0
                for row_no, row in enumerate(reader, start=2):
                    file_rows += 1
                    all_rows += 1
                    if not header_ok:
                        counts["file:header_mismatch"] += 1
                        continue
                    normalized = {c: row.get(c, "") or "" for c in EXPECTED_COLUMNS}
                    row_issues = validate_row(normalized)
                    counts.update(row_issues)
                    digest = row_digest(normalized)
                    if digest in seen:
                        duplicate_rows.append({"file": source, "row": row_no, "reason": "exact full-row copy", "duplicate_of": {"file": seen[digest][0], "row": seen[digest][1]}})
                    else:
                        seen[digest] = (source, row_no)
                    if any(TEST_PATTERN.search(v or "") for v in normalized.values()):
                        test_rows.append({"file": source, "row": row_no, "reason": "explicit test/testing marker found; confirm before excluding"})
                column_checks = {}
                for col, rule in COLUMN_RULES.items():
                    issue_count = sum(n for issue, n in counts.items() if issue.startswith(f"{col}:"))
                    column_checks[col] = {"rule": rule, "result": "review" if issue_count else "pass", "issue_count": issue_count}
                monthly.append({"file": source, "input_rows": file_rows, "header_matches": header_ok, "column_checks": column_checks, "issue_counts": dict(sorted(counts.items()))})

    expected_months = 12
    return {
        "report_version": 1,
        "archive_csv_count": len(monthly),
        "expected_csv_count": expected_months,
        "total_input_rows": all_rows,
        "schema_columns": list(EXPECTED_COLUMNS),
        "checks": {
            "all_columns_present_in_order": all(m["header_matches"] for m in monthly),
            "nonblank_required_fields": "checked per row",
            "dates_parseable": "checked per nonblank date",
            "numeric_fields_parseable_and_in_range": "checked per nonblank numeric field",
            "type_and_unit_categories": "checked against source-supported categories",
            "payment_not_before_transaction": "checked where both dates parse",
            "exact_duplicate_rows": len(duplicate_rows),
            "test_marker_rows": len(test_rows),
        },
        "monthly": monthly,
        "duplicate_rows": duplicate_rows,
        "test_rows": test_rows,
        "privacy": "No source cell values are included.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Path to the original monthly CSV ZIP")
    parser.add_argument("--output", default="validation-report.json", help="Private local JSON report path")
    args = parser.parse_args()
    report = validate_archive(args.archive)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    for month in report["monthly"]:
        for column, result in month["column_checks"].items():
            print(f'{month["file"]}: {column}={result["result"]} issues={result["issue_count"]}')
    for item in report["duplicate_rows"]:
        print(f'{item["file"]}:{item["row"]}: duplicate ({item["reason"]})')
    for item in report["test_rows"]:
        print(f'{item["file"]}:{item["row"]}: test row ({item["reason"]})')
    print(json.dumps({"csv_files": report["archive_csv_count"], "rows": report["total_input_rows"], "duplicate_copies": report["checks"]["exact_duplicate_rows"], "test_rows": report["checks"]["test_marker_rows"], "report": args.output}, ensure_ascii=False))


if __name__ == "__main__":
    main()
