#!/usr/bin/env python3
"""Build the MRD Borehole Management System dashboard from data/boreholes.csv."""
from pathlib import Path
from datetime import datetime, timezone
import csv, json, re, sys, os

ROOT = Path(__file__).resolve().parent
CSV_FILE = ROOT / "data" / "boreholes.csv"
TEMPLATE = ROOT / "dashboard_template.html"
OUTPUT = ROOT / "docs" / "index.html"
PURCHASING_JSON = ROOT / "data" / "purchasing_materials.json"
RESOURCES_JSON = ROOT / "data" / "resources_data.json"
ISLAND_STRATEGY_CSV = ROOT / "data" / "island_freshwater_strategy.csv"
TEAM_LOGISTICS_JSON = ROOT / "data" / "team_logistics.json"

def text(v):
    return (v or "").strip()

def num(v):
    s = text(v).replace(",", "").replace("°", "")
    if not s:
        return None
    try:
        return float(re.sub(r"\s+", "", s))
    except ValueError:
        return None

def in_fiji(lat, lon):
    return lat is not None and lon is not None and -25 <= lat <= -10 and (
        175 <= lon <= 182 or -180 <= lon <= -175
    )

def main():
    if not CSV_FILE.exists():
        raise SystemExit(f"Missing source register: {CSV_FILE}")
    with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise SystemExit("The CSV file is empty or has no header row.")
        required = ["Borehole number", "Location", "Latitude", "Longitude",
                    "Division", "Province"]
        missing = [h for h in required if h not in reader.fieldnames]
        if missing:
            raise SystemExit("Required CSV columns missing: " + ", ".join(missing))
        raw = list(reader)

    records = []
    for row in raw:
        lat, lon = num(row.get("Latitude")), num(row.get("Longitude"))
        records.append({
            "record_no": text(row.get("No.")),
            "year": text(row.get("Year / FY drilled")),
            "borehole": text(row.get("Borehole number")),
            "location": text(row.get("Location")),
            "latitude": lat, "longitude": lon, "mapped": in_fiji(lat, lon),
            "division": text(row.get("Division")) or "Unspecified",
            "province": text(row.get("Province")) or "Unspecified",
            "depth": num(row.get("Depth (m)")),
            "discharge": num(row.get("Preliminary discharge (L/s)")),
            "status": text(row.get("Status")) or "Not recorded",
            "pump_test": text(row.get("Pump-test status")) or "Not recorded",
            "reticulation": text(row.get("Reticulation status")) or "Not recorded",
            "community_water": text(row.get("Community water status (27 Nov list)")) or text(row.get("Community Water Status")) or "Not recorded",
            "support": text(row.get("Details/Support-Opportunities")) or text(row.get("Options for support")) or "Not recorded",
            "communities_within_5km": text(row.get("Communities within 5 km")) or "Not recorded",
            "critical_no_water_within_5km": text(row.get("Of these, Critical or no water (27 Nov list)")) or "Not recorded",
            "waf_communities_within_5km": text(row.get("Communities / schools receiving WAF water within 5 km (litres, 30 Oct - 25 Nov)")) or "Not recorded",
            "waf_water_litres_within_5km": text(row.get("WAF water received within 5 km so far (litres, 30 Oct - 25 Nov)")) or "Not recorded",
            "deployment": text(row.get("Deployment")) or "Not recorded",
            "tikina": text(row.get("Tikina")) or "Not recorded",
            "tikina_water_status": text(row.get("NDRMO Tikina water status (22 Nov)")) or "Not recorded",
            "tikina_critical_share": num(row.get("% of people in Critical or worse communities (tikina)")),
            "tikina_critical_communities": text(row.get("Communities Critical or worse (tikina)")) or "Not recorded",
            "tikina_note": text(row.get("Tikina note")) or "Not recorded",
            "additional_source_field_1": text(row.get("Additional source field 1")) or "Not recorded",
            "additional_source_field_2": text(row.get("Additional source field 2")) or "Not recorded",
        })

    template = TEMPLATE.read_text(encoding="utf-8")
    payload = json.dumps(records, ensure_ascii=False).replace("</", "<\\/")
    if not PURCHASING_JSON.exists():
        raise SystemExit(f"Missing purchasing list: {PURCHASING_JSON}")
    purchasing = json.loads(PURCHASING_JSON.read_text(encoding="utf-8"))
    purchasing_payload = json.dumps(purchasing, ensure_ascii=False).replace("</", "<\\/")
    resources = json.loads(RESOURCES_JSON.read_text(encoding="utf-8")) if RESOURCES_JSON.exists() else {"synced_at": None, "sheets": []}
    resources.setdefault("village_deployment", {"title": "Village Deployment", "headers": [], "rows": []})

    # Publish only the agreed Village Deployment fields in the static fallback.
    # Remarks are excluded from the generated public HTML; the live Supabase view
    # uses the same approved field set.
    village_source = resources.get("village_deployment", {})
    village_headers = village_source.get("headers", [])
    village_rows = village_source.get("rows", [])
    village_required = ["No.", "Village / location", "Team type", "Team no.", "Division", "Status", "Date deployed"]
    village_index = {str(name).strip(): index for index, name in enumerate(village_headers)}
    if all(name in village_index for name in village_required):
        public_headers = village_required + ["Reticulation Status", "Reticulation Completed"]
        public_rows = []
        completed_values = {"completed", "complete", "fully completed", "completed and verified"}
        for source_row in village_rows:
            status = str(source_row[village_index["Status"]] or "").strip()
            is_reticulation_complete = status.casefold() in completed_values
            public_rows.append([
                source_row[village_index["No."]],
                source_row[village_index["Village / location"]],
                source_row[village_index["Team type"]],
                source_row[village_index["Team no."]],
                source_row[village_index["Division"]],
                status,
                source_row[village_index["Date deployed"]],
                "Completed" if is_reticulation_complete else "",
                "Yes" if is_reticulation_complete else "No",
            ])
        resources["village_deployment"] = {
            "title": "Village Deployment",
            "headers": public_headers,
            "rows": public_rows,
        }
    else:
        resources["village_deployment"] = {
            "title": "Village Deployment",
            "headers": [],
            "rows": [],
        }
    with ISLAND_STRATEGY_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        island_strategy = list(csv.DictReader(f))
    island_required = ["province", "island", "admin", "geology", "inhabited", "source", "evaluation", "priority", "pathway_code"]
    if not island_strategy:
        raise SystemExit("Island freshwater strategy CSV has no data rows.")
    missing_island = [name for name in island_required if name not in island_strategy[0]]
    if missing_island:
        raise SystemExit("Island freshwater strategy columns missing: " + ", ".join(missing_island))
    island_payload = json.dumps(island_strategy, ensure_ascii=False).replace("</", "<\\/")
    if not TEAM_LOGISTICS_JSON.exists():
        raise SystemExit(f"Missing team logistics data: {TEAM_LOGISTICS_JSON}")
    team_logistics = json.loads(TEAM_LOGISTICS_JSON.read_text(encoding="utf-8"))
    team_logistics_payload = json.dumps(team_logistics, ensure_ascii=False).replace("</", "<\\/")

    resources_payload = json.dumps(resources, ensure_ascii=False).replace("</", "<\\/")
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    html = (template.replace("__DATA_JSON__", payload)
                    .replace("__TOTAL__", str(len(records)))
                    .replace("__MAPPED__", str(sum(r["mapped"] for r in records)))
                    .replace("__PURCHASING_DATA_JSON__", purchasing_payload)
                    .replace("__RESOURCES_DATA_JSON__", resources_payload)
                     .replace("__ISLAND_FRESHWATER_JSON__", island_payload)
                    .replace("__TEAM_LOGISTICS_JSON__", team_logistics_payload)
                    .replace("__BUILT_AT__", built)
                    .replace("__SUPABASE_URL__", json.dumps(os.environ.get("SUPABASE_URL", "")))
                    .replace("__SUPABASE_PUBLISHABLE_KEY__", json.dumps(os.environ.get("SUPABASE_PUBLISHABLE_KEY", ""))))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    GIS_SOURCE = ROOT / "gis_layers"
    GIS_OUTPUT = OUTPUT.parent / "gis_layers"
    required_gis = ["community_water_status.geojson", "tikina_water_status.geojson"]
    optional_gis = ["red_zone_271126.geojson"]
    missing_gis = [name for name in required_gis if not (GIS_SOURCE / name).exists()]
    if missing_gis:
        raise SystemExit("Missing GIS overlay file(s): " + ", ".join(missing_gis))
    import shutil
    GIS_OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in required_gis + [name for name in optional_gis if (GIS_SOURCE / name).exists()]:
        shutil.copy2(GIS_SOURCE / name, GIS_OUTPUT / name)
    OUTPUT.write_text(html, encoding="utf-8")
    print(f"Dashboard generated: {OUTPUT}")
    print(f"Register records: {len(records)}")
    print(f"Mapped records: {sum(r['mapped'] for r in records)}")
    print(f"Coordinate review: {sum(not r['mapped'] for r in records)}")

if __name__ == "__main__":
    main()
