#!/usr/bin/env python3
"""Validate the existing MRD borehole CSV before any controlled database import.

This tool is read-only with respect to the source register. It writes an issue
report containing row numbers and issue codes, not raw coordinates or notes.
It does not repair coordinates or import records.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED = (
    "Borehole number",
    "Location",
    "Latitude",
    "Longitude",
    "Division",
    "Province",
)


def clean(value: str | None) -> str:
    return (value or "").strip()


def number(value: str | None) -> Decimal | None:
    raw = clean(value)
    if not raw:
        return None
    raw = raw.replace(",", "").replace("°", "")
    raw = re.sub(r"\s+", "", raw)
    try:
        return Decimal(raw)
    except InvalidOperation:
        raise ValueError("not_numeric") from None


def in_fiji(latitude: Decimal, longitude: Decimal) -> bool:
    return Decimal("-25") <= latitude <= Decimal("-10") and (
        Decimal("175") <= longitude <= Decimal("182")
        or Decimal("-180") <= longitude <= Decimal("-175")
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to data/boreholes.csv")
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("borehole_import_validation.csv"),
        help="Output CSV report path (default: borehole_import_validation.csv)",
    )
    args = parser.parse_args()

    with args.source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        missing = [column for column in REQUIRED if column not in headers]
        if missing:
            raise SystemExit("Missing required columns: " + ", ".join(missing))
        rows = list(reader)

    code_counts = Counter(
        clean(row.get("Borehole number")).casefold()
        for row in rows
        if clean(row.get("Borehole number"))
    )
    report_rows: list[dict[str, str]] = []
    error_totals: Counter[str] = Counter()
    warning_totals: Counter[str] = Counter()

    for source_row, row in enumerate(rows, start=2):
        errors: list[str] = []
        warnings: list[str] = []
        asset_code = clean(row.get("Borehole number"))

        if not asset_code:
            errors.append("missing_stable_borehole_id")
        elif code_counts[asset_code.casefold()] > 1:
            errors.append("duplicate_borehole_id")

        for field, issue in (
            ("Location", "missing_location"),
            ("Division", "missing_division"),
            ("Province", "missing_province"),
        ):
            if not clean(row.get(field)):
                errors.append(issue)

        lat_raw, lon_raw = clean(row.get("Latitude")), clean(row.get("Longitude"))
        if not lat_raw and not lon_raw:
            warnings.append("coordinates_missing")
        elif not lat_raw or not lon_raw:
            errors.append("incomplete_coordinate_pair")
        else:
            try:
                latitude, longitude = number(lat_raw), number(lon_raw)
                if latitude is None or longitude is None:
                    errors.append("incomplete_coordinate_pair")
                elif not in_fiji(latitude, longitude):
                    errors.append("coordinates_outside_fiji_review_required")
            except ValueError:
                errors.append("coordinates_not_numeric")

        for field, issue in (
            ("Depth (m)", "depth_not_numeric"),
            ("Preliminary discharge (L/s)", "discharge_not_numeric"),
        ):
            raw = clean(row.get(field))
            if raw:
                try:
                    parsed = number(raw)
                    if parsed is not None and parsed < 0:
                        errors.append(issue.replace("_not_numeric", "_negative"))
                except ValueError:
                    errors.append(issue)

        # These source labels are intentionally not mapped to operational enums.
        if clean(row.get("Status")):
            warnings.append("source_construction_status_requires_mapping")
        if clean(row.get("Reticulation status")):
            warnings.append("source_reticulation_value_requires_mapping")
        if clean(row.get("Pump-test status")):
            warnings.append("source_pump_test_value_requires_mapping")

        errors = sorted(set(errors))
        warnings = sorted(set(warnings))
        error_totals.update(errors)
        warning_totals.update(warnings)
        report_rows.append({
            "source_row_number": str(source_row),
            "has_borehole_id": "yes" if asset_code else "no",
            "validation_result": "rejected" if errors else ("review_required" if warnings else "valid"),
            "error_codes": "|".join(errors),
            "warning_codes": "|".join(warnings),
        })

    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "source_row_number",
                "has_borehole_id",
                "validation_result",
                "error_codes",
                "warning_codes",
            ),
        )
        writer.writeheader()
        writer.writerows(report_rows)

    rejected = sum(item["validation_result"] == "rejected" for item in report_rows)
    review = sum(item["validation_result"] == "review_required" for item in report_rows)
    valid = sum(item["validation_result"] == "valid" for item in report_rows)
    print(json.dumps({
        "source_records": len(rows),
        "valid_without_warnings": valid,
        "review_required": review,
        "rejected": rejected,
        "error_counts": dict(sorted(error_totals.items())),
        "warning_counts": dict(sorted(warning_totals.items())),
        "report": str(args.report),
        "source_modified": False,
        "database_imported": False,
    }, indent=2))
    return 1 if (rejected or review) else 0


if __name__ == "__main__":
    raise SystemExit(main())
