#!/usr/bin/env python3
"""Synchronise approved MRD sources from private Google Drive into the build workspace.

The source files are read-only. This script never commits source records to Git.
Only the generated dashboard is eligible for Pages publication, controlled by
the explicit MRD_DASHBOARD_PUBLIC_RELEASE_APPROVED Actions variable.
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from datetime import datetime, timezone
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DRIVE_API = "https://www.googleapis.com/drive/v3"
MASTER_WORKBOOK = "MRD_El_Nino_Operational_Dashboard_Workbook_v2.xlsx"
PURCHASING_FILE = "Copy of Draft ONE STAND PIPE MATERIAL LIST.xlsx"

# Used only when the first table's section heading is merged with other title cells.
FALLBACK_SECTIONS = [
    "SOLAR PUMP SYSTEM",
    "BOREHOLE",
    "BOREHOLE GAGE",
    "PUMPING LINE",
    "STORAGE TANK",
    "DISTRIBUTION LINE",
    "STANDPIPE",
]
TOTAL_LABELS = ("subtotal", "sub total", "grand total", "total materials", "total cost")


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Required GitHub Actions variable is missing: {name}")
    return value


def google_get(url: str, token: str, *, binary: bool = False):
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "*/*" if binary else "application/json",
            "User-Agent": "MRD-Borehole-Dashboard-Sync/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=90) as response:
            payload = response.read()
            return payload if binary else json.loads(payload.decode("utf-8"))
    except HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Google API request failed (HTTP {exc.code}). Response: {details[:1200]}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach Google API: {exc.reason}") from exc


def list_folder_items(folder_id: str, token: str) -> list[dict]:
    query = f"'{folder_id}' in parents and trashed = false"
    items: list[dict] = []
    page_token = None
    while True:
        params = {
            "q": query,
            "pageSize": 100,
            "orderBy": "name",
            "fields": "nextPageToken,incompleteSearch,files(id,name,mimeType,modifiedTime,size)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        }
        if page_token:
            params["pageToken"] = page_token
        result = google_get(f"{DRIVE_API}/files?{urlencode(params)}", token)
        items.extend(result.get("files", []))
        if result.get("incompleteSearch"):
            raise RuntimeError("Google Drive returned an incomplete folder search.")
        page_token = result.get("nextPageToken")
        if not page_token:
            return items


def get_item(items: list[dict], name: str) -> dict:
    matches = [item for item in items if item.get("name") == name]
    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one Drive item named {name!r}; found {len(matches)}."
        )
    return matches[0]

def download_xlsx(item: dict, token: str):
    content = google_get(
        f"{DRIVE_API}/files/{quote(item['id'], safe='')}?alt=media",
        token,
        binary=True,
    )
    try:
        return load_workbook(BytesIO(content), read_only=False, data_only=True)
    except Exception as exc:
        raise RuntimeError(f"Could not open Excel workbook {item.get('name')}: {exc}") from exc


def cell_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def number(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "").replace("$", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def csv_value(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def looks_like_material_header(row) -> bool:
    values = [cell_text(x).casefold() for x in list(row[:5])]
    if len(values) < 5:
        return False
    return (
        "material" in values[0]
        and values[1] in ("qty", "quantity")
        and ("unit cost" in values[2] or "unit price" in values[2])
        and "supplier" in values[3]
        and ("amount" in values[4] or "total" in values[4])
    )


def find_section_label(rows, header_index: int, previous_header_index: int):
    # Section names are usually a standalone title cell in column A immediately before a table.
    for index in range(header_index - 1, previous_header_index, -1):
        row = rows[index]
        nonempty = [v for v in row[:5] if v is not None and str(v).strip()]
        if len(nonempty) == 1 and row and isinstance(row[0], str):
            label = row[0].strip()
            lowered = label.casefold()
            if label and lowered not in ("material", "materials", "all materials") and not is_total_label(label):
                return label
    return None


def is_total_label(label: str) -> bool:
    lower = label.casefold().strip()
    return any(term in lower for term in TOTAL_LABELS)


def parse_material_rows(rows, header_index: int, next_header_index: int):
    items = []
    for row in rows[header_index + 1:next_header_index]:
        if not row or len(row) < 5:
            row = list(row or []) + [None] * (5 - len(row or []))
        material = cell_text(row[0])
        if not material or is_total_label(material):
            continue
        qty_value, unit_value, supplier_value, amount_value = row[1:5]
        # Exclude section captions/notes that have no quantity, unit cost or amount.
        if all(value is None or str(value).strip() == "" for value in (qty_value, unit_value, amount_value)):
            continue

        qty = cell_text(qty_value) or None
        unit_cost = number(unit_value)
        amount = number(amount_value)
        # If an Excel amount formula has no cached value, calculate only when both
        # quantity and unit cost are clearly numeric.
        qty_number = number(qty_value)
        if amount is None and qty_number is not None and unit_cost is not None:
            amount = qty_number * unit_cost

        supplier = cell_text(supplier_value) or None
        items.append({
            "material": material,
            "qty": qty,
            "unit_cost": unit_cost,
            "supplier": supplier,
            "amount": amount,
        })
    return items


def sync_master_workbook(item: dict, token: str) -> tuple[int, int, int]:
    """Import the master MRD operational workbook without changing source values."""
    workbook = download_xlsx(item, token)
    try:
        if "Borehole Register" not in workbook.sheetnames:
            raise RuntimeError(
                "Master workbook is missing the required 'Borehole Register' worksheet."
            )
        sheet = workbook["Borehole Register"]
        rows = list(sheet.iter_rows(values_only=True))
        header_row = 4
        if len(rows) < header_row:
            raise RuntimeError("Borehole Register does not contain the expected header row 4.")

        def clean_header(value, index):
            label = re.sub(r"\s+", " ", cell_text(value)).strip()
            return label or f"Unused source column {index + 1}"

        headers = [clean_header(value, i) for i, value in enumerate(rows[header_row - 1])]
        while headers and headers[-1].startswith("Unused source column"):
            headers.pop()
        if len(headers) != len(set(headers)):
            raise RuntimeError("Borehole Register contains duplicate column headings.")

        required = {
            "Borehole number", "Location", "Latitude", "Longitude", "Division", "Province"
        }
        missing = sorted(required.difference(headers))
        if missing:
            raise RuntimeError(
                "Borehole Register is missing required columns: " + ", ".join(missing)
            )

        records = []
        for row in rows[header_row:]:
            values = list(row[:len(headers)])
            values.extend([None] * max(0, len(headers) - len(values)))
            if not any(value is not None and str(value).strip() for value in values):
                continue
            records.append({headers[i]: csv_value(values[i]) for i in range(len(headers))})

        if not records:
            raise RuntimeError("Borehole Register contains no operational records.")

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with (DATA_DIR / "boreholes.csv").open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=headers, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)

        # These tabs replace the former separate Resources Required workbook/sheet.
        # Header positions follow the supplied MRD master workbook layout.
        sheet_specs = [
            ("Team Deployment", 4),
            ("Equipment & Materials", 3),
            ("Transport Requirements", 4),
            ("Reticulation Costing", 3),
        ]
        resource_sheets = []
        total_resource_rows = 0
        for title, header_number in sheet_specs:
            if title not in workbook.sheetnames:
                raise RuntimeError(
                    f"Master workbook is missing required operational worksheet: {title!r}."
                )
            ws = workbook[title]
            sheet_rows = list(ws.iter_rows(values_only=True))
            if len(sheet_rows) < header_number:
                raise RuntimeError(f"Worksheet {title!r} does not contain header row {header_number}.")
            header_values = list(sheet_rows[header_number - 1])

            # The transport sheet groups three subcolumns beneath each division.
            if title == "Transport Requirements" and len(sheet_rows) >= 3:
                groups = list(sheet_rows[2])
                merged_headers = []
                for i, value in enumerate(header_values):
                    label = cell_text(value)
                    group = cell_text(groups[i]) if i < len(groups) else ""
                    if group and label:
                        merged_headers.append(f"{group} {label}")
                    else:
                        merged_headers.append(label or (group if group else f"Column {i + 1}"))
                header_values = merged_headers

            headers_out = []
            for i, value in enumerate(header_values):
                label = re.sub(r"\s+", " ", cell_text(value)).strip()
                headers_out.append(label or f"Column {i + 1}")
            # Ensure unique display headings while retaining every source column.
            seen = {}
            for i, label in enumerate(headers_out):
                seen[label] = seen.get(label, 0) + 1
                if seen[label] > 1:
                    headers_out[i] = f"{label} ({seen[label]})"

            data_rows = []
            for row in sheet_rows[header_number:]:
                values = list(row[:len(headers_out)])
                values.extend([None] * max(0, len(headers_out) - len(values)))
                if not any(value is not None and str(value).strip() for value in values):
                    continue
                data_rows.append([csv_value(value) for value in values])
            resource_sheets.append({
                "title": title,
                "headers": headers_out,
                "rows": data_rows,
            })
            total_resource_rows += len(data_rows)

        # Village Deployment is shown as a dedicated dashboard tab.
        # The tracker title and instructions occupy the rows above its header.
        village_title = "Village Deployment"
        if village_title not in workbook.sheetnames:
            raise RuntimeError(f"Master workbook is missing required operational worksheet: {village_title!r}.")
        village_ws = workbook[village_title]
        village_rows = list(village_ws.iter_rows(values_only=True))
        village_header_number = 10
        if len(village_rows) < village_header_number:
            raise RuntimeError("Village Deployment does not contain the expected header row 10.")

        village_header_values = list(village_rows[village_header_number - 1])
        while village_header_values and not cell_text(village_header_values[-1]):
            village_header_values.pop()
        village_headers = []
        for i, value in enumerate(village_header_values):
            label = re.sub(r"\\s+", " ", cell_text(value)).strip()
            village_headers.append(label or f"Column {i + 1}")
        if len(village_headers) != len(set(village_headers)):
            raise RuntimeError("Village Deployment contains duplicate column headings.")

        required_village_headers = [
            "No.", "Village / location", "Team type", "Team no.",
            "Division", "Status", "Date deployed", "Remarks"
        ]
        missing_village = [name for name in required_village_headers if name not in village_headers]
        if missing_village:
            raise RuntimeError(
                "Village Deployment is missing required columns: " + ", ".join(missing_village)
            )

        village_data_rows = []
        for row in village_rows[village_header_number:]:
            values = list(row[:len(village_headers)])
            values.extend([None] * max(0, len(village_headers) - len(values)))
            if not any(value is not None and str(value).strip() for value in values):
                continue
            village_data_rows.append([csv_value(value) for value in values])

        if not village_data_rows:
            raise RuntimeError("Village Deployment contains no populated deployment records.")

        village_deployment = {
            "title": village_title,
            "source_header_row": village_header_number,
            "headers": village_headers,
            "rows": village_data_rows,
        }
        total_resource_rows += len(village_data_rows)

        payload = {
            "source_file": item.get("name"),
            "source_file_id": item.get("id"),
            "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "sheets": resource_sheets,
            "village_deployment": village_deployment,
        }
        (DATA_DIR / "resources_data.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        return len(records), len(resource_sheets) + 1, total_resource_rows
    finally:
        workbook.close()

def sync_purchasing(item: dict, token: str) -> tuple[int, int, float]:
    old_file = DATA_DIR / "purchasing_materials.json"
    legacy_sections = []
    if old_file.exists():
        try:
            old = json.loads(old_file.read_text(encoding="utf-8"))
            legacy_sections = [section.get("name") for section in old.get("sections", [])]
        except Exception:
            legacy_sections = []

    workbook = download_xlsx(item, token)
    try:
        sheet = next((ws for ws in workbook.worksheets if ws.title.strip() == "All Materials"), None)
        if sheet is None:
            raise RuntimeError("Purchasing workbook has no 'All Materials' worksheet. Available worksheets: " + ", ".join(workbook.sheetnames))
        rows = list(sheet.iter_rows(values_only=True))
        header_indexes = [i for i, row in enumerate(rows) if looks_like_material_header(row)]
        if len(header_indexes) != 7:
            raise RuntimeError(
                f"Expected 7 material tables in 'All Materials'; found {len(header_indexes)}. "
                "The workbook layout may have changed and needs review."
            )

        sections = []
        total_items = 0
        total_amount = 0.0
        for group_index, header_index in enumerate(header_indexes):
            previous_header = header_indexes[group_index - 1] if group_index else -1
            next_header = header_indexes[group_index + 1] if group_index + 1 < len(header_indexes) else len(rows)
            section_name = find_section_label(rows, header_index, previous_header)
            if not section_name:
                section_name = (
                    legacy_sections[group_index]
                    if group_index < len(legacy_sections) and legacy_sections[group_index]
                    else FALLBACK_SECTIONS[group_index]
                )
            items = parse_material_rows(rows, header_index, next_header)
            if not items:
                raise RuntimeError(f"No material rows were detected for section {section_name!r}.")
            subtotal = round(sum(x["amount"] or 0 for x in items), 2)
            total_items += len(items)
            total_amount += subtotal
            sections.append({
                "name": section_name,
                "items": items,
                "subtotal": subtotal,
                "line_total": subtotal,
            })

        total_amount = round(total_amount, 2)
        result = {
            "source_file": item.get("name"),
            "source_file_id": item.get("id"),
            "currency": "FJD",
            "quantity_basis": "One site (as recorded in the source workbook)",
            "synced_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "sections": sections,
            "reported_summary": [
                {
                    "name": section["name"],
                    "amount": section["subtotal"],
                    "source_amount": section["subtotal"],
                    "mrd": "",
                    "waf": "",
                }
                for section in sections
            ] + [{
                "name": "Grand Total",
                "amount": total_amount,
                "source_amount": total_amount,
                "mrd": "",
                "waf": "",
            }],
            "source_grand_total": total_amount,
            "corrected_grand_total": total_amount,
            "quotation_note": "Refer to the source workbook's QUOTATIONS worksheet for quotation details.",
            "source_note": (
                "Imported from the selected Google Drive workbook. Section subtotals are calculated "
                "from material-line amounts; blank prices and amounts are left unestimated."
            ),
        }
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        (DATA_DIR / "purchasing_materials.json").write_text(
            json.dumps(result, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        missing_amounts = sum(1 for section in sections for line in section["items"] if line["amount"] is None)
        return total_items, missing_amounts, total_amount
    finally:
        workbook.close()


def main() -> int:
    token = required_env("GOOGLE_ACCESS_TOKEN")
    folder_id = required_env("GOOGLE_DRIVE_FOLDER_ID")
    items = list_folder_items(folder_id, token)

    master = get_item(items, MASTER_WORKBOOK)
    purchasing = get_item(items, PURCHASING_FILE)

    borehole_count, resource_sheets, resource_rows = sync_master_workbook(master, token)
    material_count, missing_prices, material_total = sync_purchasing(purchasing, token)

    result = {
        "master_workbook": MASTER_WORKBOOK,
        "borehole_records": borehole_count,
        "operational_worksheets": resource_sheets,
        "operational_data_rows": resource_rows,
        "purchasing_material_lines": material_count,
        "purchasing_lines_without_amount": missing_prices,
        "purchasing_total_fjd": material_total,
    }
    # Keep logs to aggregate diagnostics only; never print individual source records.
    print("MRD master workbook and purchasing source sync completed:")
    print(json.dumps(result, indent=2))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as output:
            output.write("# MRD master workbook synchronisation\n\n")
            output.write("| Measure | Result |\n|---|---:|\n")
            for key, value in result.items():
                output.write(f"| {key.replace('_', ' ').title()} | {value} |\n")
            output.write("\nOperational records are staged in the ephemeral runner workspace only; source workbooks are not committed to Git.\n")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"::error title=MRD Google Drive sync failed::{exc}", file=sys.stderr)
        raise SystemExit(1)
