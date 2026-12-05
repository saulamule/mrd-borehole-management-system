#!/usr/bin/env python3
"""Validate the CSV master register before GitHub Pages deployment."""
from pathlib import Path
import csv, re, sys

ROOT=Path(__file__).resolve().parent
FILE=ROOT/"data"/"boreholes.csv"
ISLAND_FILE=ROOT/"data"/"island_freshwater_strategy.csv"
ISLAND_REQUIRED=["province","island","admin","geology","inhabited","source","evaluation","priority","pathway_code"]
REQUIRED=["Borehole number","Location","Latitude","Longitude","Division","Province"]

def coord(v):
    try: return float(re.sub(r"\s+","",str(v).strip()).replace("°","").replace(",",""))
    except: return None

def main():
    with FILE.open("r",encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames: raise SystemExit("FAIL: missing CSV headers")
        missing=[x for x in REQUIRED if x not in reader.fieldnames]
        if missing: raise SystemExit("FAIL: missing columns: "+", ".join(missing))
        rows=list(reader)
    if not rows: raise SystemExit("FAIL: register has no data rows")
    ids=[r.get("Borehole number","").strip() for r in rows if r.get("Borehole number","").strip()]
    duplicates=sorted({x for x in ids if ids.count(x)>1})
    if duplicates: raise SystemExit("FAIL: duplicate borehole numbers: "+", ".join(duplicates))
    print(f"PASS: {len(rows)} rows; required columns present; borehole IDs unique.")
    issues=[]
    for i,r in enumerate(rows, start=2):
        lat,lon=coord(r.get("Latitude","")),coord(r.get("Longitude",""))
        if not r.get("Borehole number","").strip(): issues.append(f"CSV row {i}: blank Borehole number")
        if not r.get("Location","").strip(): issues.append(f"CSV row {i}: blank Location")
        if lat is None or lon is None:
            issues.append(f"CSV row {i}: missing/non-numeric coordinates")
        elif not (-25<=lat<=-10 and (175<=lon<=180 or -180<=lon<=-175)):
            issues.append(f"CSV row {i}: coordinates outside Fiji bounds ({lat}, {lon})")
    if issues:
        print("WARNINGS (these records remain in the table but will not appear on the map):")
        for x in issues: print(" - "+x)
    else:
        print("PASS: all coordinates fall within the configured Fiji bounds.")

    with ISLAND_FILE.open("r", encoding="utf-8-sig", newline="") as f:
        island_reader=csv.DictReader(f)
        if not island_reader.fieldnames:
            raise SystemExit("FAIL: island freshwater strategy CSV has no headers")
        missing_island=[x for x in ISLAND_REQUIRED if x not in island_reader.fieldnames]
        if missing_island:
            raise SystemExit("FAIL: island strategy missing columns: "+", ".join(missing_island))
        island_rows=list(island_reader)
    if not island_rows:
        raise SystemExit("FAIL: island freshwater strategy has no rows")
    valid_priorities={"P1":"G/S","P2":"A","P3":"D","P4":"P"}
    allowed_pathways={"G","S","A","D","P"}
    seen=set()
    for i,row in enumerate(island_rows, start=2):
        key=(row["province"].strip(),row["island"].strip())
        if not all(key):
            raise SystemExit(f"FAIL: island strategy row {i} has a blank province or island")
        if key in seen:
            raise SystemExit(f"FAIL: duplicate island strategy entry: {key[0]} / {key[1]}")
        seen.add(key)
        if row["priority"] not in valid_priorities:
            raise SystemExit(f"FAIL: invalid priority in island strategy row {i}: {row['priority']}")
        if row["pathway_code"] not in allowed_pathways:
            raise SystemExit(f"FAIL: invalid pathway code in island strategy row {i}: {row['pathway_code']}")
        expected=valid_priorities[row["priority"]].split("/")
        if row["pathway_code"] not in expected:
            raise SystemExit(f"FAIL: priority/pathway mismatch in island strategy row {i}: {row['priority']} / {row['pathway_code']}")
    print(f"PASS: {len(island_rows)} island/island-group strategy entries; priorities and pathways valid.")

if __name__=="__main__": main()
