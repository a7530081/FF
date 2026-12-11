"""Build the original quest speakers used in the journal's NPC meeting view."""
import argparse
import json
from pathlib import Path
import sys
from prepare_town_npcs import Source,TOWNS,PROJECT,build,write_json
from town_residents import expanded_schema
sys.path.insert(0,str(PROJECT/"tools/job_audit"))
from local_excel import read_sheet
sys.path.insert(0,str(PROJECT/"tools/story"))
from build_campaign import Tables

STARTERS = {1001285,1003987,1000123,1001148,1001028,1003283,1003596,
            1002279,1006752,1000692,1006751,1000927,1006746,1001708,1000323,1001709,1001711}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids",type=int,nargs="*")
    parser.add_argument("--portraits",action="store_true",help="Build dialogue portraits without hand-held attachments")
    parser.add_argument("--refresh",action="store_true",help="Rebuild existing scenes with updated source material mapping")
    args = parser.parse_args()
    ids = set(args.ids) or STARTERS
    native = Path("D:/Download/FINAL FANTASY XIV TC")
    tables = native/"素材提取/named_tables/exd"
    text_tables=Tables(tables)
    areas=text_tables.sheet("TerritoryType")
    places=text_tables.sheet("PlaceName",{row["PlaceName"] for row in areas.values()})
    write_json(PROJECT/"state/conversion-cache/story/territories.json",{key:places.get(row["PlaceName"],{}).get("Name","") for key,row in areas.items()})
    schema = expanded_schema(TOWNS)
    base = read_sheet(tables,"ENpcBase",schema,row_ids=ids)
    names = read_sheet(tables,"ENpcResident",schema,row_ids=ids)
    gear_ids = {entry["NpcEquip"] for entry in base.rows.values() if entry["NpcEquip"]}
    gear = read_sheet(tables,"NpcEquip",schema,row_ids=gear_ids)
    src = Source(native/"game/sqpack")
    folder = TOWNS/"meetings/npcs"
    roster_path = folder/"roster.json"
    roster = json.loads(roster_path.read_text("utf8")) if roster_path.exists() else {}
    def convert(i):
        b = base.rows[i]
        external = not (b["ModelBody"] or b["ModelLegs"]) and b["NpcEquip"]
        equipment = gear.rows[b["NpcEquip"]] if external else b
        resident = {"baseId":i,"residentName":names.rows[i]["Singular"],"title":names.rows[i]["Title"],
                    "base":{k:v for k,v in b.items() if not k.startswith("ENpcData")},
                    "equipmentSource":f"NpcEquip/{b['NpcEquip']}" if external else f"ENpcBase/{i}",
                    "equipment":{k:v for k,v in equipment.items() if k.startswith(("Model","Dye"))}}
        try: return i,build(src,"meetings",str(i),resident,include_weapons=not args.portraits)
        except Exception as err: print(i,str(err),file=sys.stderr,flush=True); return i,None
    # Shared source geometries are cached by model/variant. Serialize first-time conversion.
    issues = []
    for i in sorted(ids):
        if not args.refresh and str(i) in roster and (folder/(str(i)+".scn")).exists(): continue
        key,record = convert(i)
        if record:
            roster[str(key)] = record
            write_json(roster_path,roster)
        else: issues.append(i)
    print("Missing:",issues,flush=True)
    if issues: sys.exit(1)


if __name__=="__main__":
    main()
