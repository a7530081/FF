"""Recheck three ambiguous entrances against local TC rows, native LVBs and converted markers."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
EXD = ROOT.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"
sys.path[:0] = [str(ROOT/"tools/job_audit"), str(ROOT/"tools/territory")]
from local_excel import read_sheet
import _spawn_native as native

def rows(name, columns, ids=None):
    sheet = read_sheet(EXD, name, row_ids=ids, source_columns=set(columns))
    fields = {c["sourceColumn"]: c["name"] for c in sheet.columns}
    return {i: [r[fields[c]] for c in columns] for i,r in sheet.rows.items()}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    territory = rows("TerritoryType",[0,1],{294,1047,1048,1044})
    level = rows("Level",[9,5,6])
    out=[]
    for cfc,tid,contrast in ((58,1047,294),(61,294,1047),(830,1048,1044)):
        candidate=ROOT/f"work/codex/arr-base/15-duty-coverage/candidates/cfc-{cfc}.json"
        duty=json.loads(candidate.read_bytes())["duty"]
        assert duty["territoryType"]==tid and territory[tid][1]==territory[contrast][1]
        ic=duty["instanceContentRow"]
        content=rows("InstanceContent",[7],{ic})[ic][0]
        path="bg/"+territory[tid][1]+".lvb"
        lvb,info=native.read(path)
        if not lvb or lvb[:4]!=b"LVB1":raise ValueError(f"missing LVB: {path}")
        src=ROOT/f"state/conversion-cache/territories/{duty['bg']}/scene/markers.json"
        data=src.read_bytes()
        doc=json.loads(data)
        assert tid in doc["territoryTypes"] and contrast in doc["territoryTypes"]
        marks=doc["markers"]
        pops=[dict(instance=m["InstanceId"],layer=m["layer"],layerSets=m["layerSets"],
                popType=m["nativeData"]["PopType"],index=m["nativeData"]["Index"],
                position=m["position"]) for m in marks.get("popRanges",[])]
        levels=[dict(level=i,type=t,obj=obj) for i,(zone,t,obj) in level.items() if zone==tid]
        matches=[p["instance"] for p in pops if struct.pack("<I",p["instance"]) in lvb]
        ranges=[m["InstanceId"] for m in marks.get("eventRanges",[]) if m["InstanceId"]==content]
        if matches or ranges:raise ValueError(f"new potential entrance reference in CFC {cfc}; review manually")
        assert pops and {p["popType"] for p in pops}=={1} and {p["index"] for p in pops}=={0}
        out.append(dict(cfc=cfc,zone=tid,contrastZone=contrast,bg=territory[tid][1],lvbPath=path,
            lvbBytes=len(lvb),lvbSha256=sha(lvb),markerPath=src.relative_to(ROOT).as_posix(),
            markerSha256=sha(data),levelRows=levels,instanceContent=ic,instanceContentColumn7=content,
            matchingEventRanges=ranges,popCount=len(pops),directPopIdBytesInLvb=matches,
            layerCounts=dict(sorted(Counter(p["layer"] for p in pops).items())),pops=pops,
            exits=len(marks.get("exits",[])),eventRanges=len(marks.get("eventRanges",[])),
            selection="OPEN",observe="首次入場記錄 CFC、Territory、實際 PopRange 與角色初始座標，區分同背景其他場次。"))
    result=dict(scope="直接數值引用與本機 Level、版面欄位；間接或伺服器端選擇仍待實機",rows=out)
    (HERE/"rows.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print([(r["cfc"],r["popCount"],len(r["levelRows"]),r["instanceContentColumn7"]) for r in out])

if __name__=="__main__":
    main()
