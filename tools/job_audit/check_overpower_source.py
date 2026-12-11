"""Read the Taiwanese PvE Overpower row and compare it with the playable skill."""
import argparse
import hashlib
import json
from pathlib import Path

from local_excel import read_sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tables",type=Path,required=True)
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[2]
    schemas = project/"tools/job_audit/schemas"
    action = read_sheet(args.tables,"Action",schemas,row_ids={41})
    a = action.rows[41]
    transient = read_sheet(args.tables,"ActionTransient",schemas,row_ids={41})
    jobs = read_sheet(args.tables,"ClassJobCategory",schemas,row_ids={a["ClassJobCategory"]})
    category = jobs.rows[a["ClassJobCategory"]]
    assert {k for k,v in category.items() if v is True}=={"MRD","WAR"}
    text = transient.rows[41]["Column0"]
    timeline = read_sheet(args.tables,"ActionTimeline",schemas,row_ids={a["AnimationEnd"],a["ActionTimelineHit"]})
    catalog = json.loads((project/"data/jobs/marauder-starter.json").read_text("utf-8-sig"))
    skill = next(s for s in catalog["abilities"] if s["id"]=="mrd.overpower")
    assert (skill["name"],skill["minPermanentLevel"],skill["sourceActionIds"],skill["iconId"]) == (a["Name"],a["ClassJobLevel"],[41],a["Icon"])
    g = skill["gameplay"]
    assert (g["rangeMeters"],g["radiusMeters"],g["castSeconds"]*10)==(a["Range"],a["EffectRange"],a["Cast100ms"])
    assert g["areaCenteredOnCaster"] and a["CanTargetSelf"] and not a["CanTargetHostile"] and a["Recast100ms"]==25
    assert "提升仇恨" in text and f"威力：{g['potency']}" in text
    icons = project/"state/conversion-cache/ui/icons"
    binding = json.loads((icons/"ability-icons.json").read_text("utf-8-sig"))[skill["id"]]
    texture = next(item for item in json.loads((icons/"texture-export.json").read_text("utf-8-sig")) if item["path"]==binding["path"])
    png = Path(texture["path"])
    assert binding["sourceRowId"]==41 and texture["outputSha256"]==hashlib.sha256(png.read_bytes()).hexdigest()
    proof = {
        "official":"https://www.ffxiv.com.tw/web/intro/guide/battle/warrior/",
        "pveAction":{"row":41,**{key:a[key] for key in ("Name","Icon","ClassJob","ClassJobCategory","ClassJobLevel","ActionCategory",
            "Range","EffectRange","CastType","CanTargetSelf","CanTargetHostile","RequiresLineOfSight","Cast100ms","Recast100ms","PreservesCombo")}},
        "transient":{"row":41,"text":text},
        "sourceJobs":{"categoryRow":a["ClassJobCategory"],"name":category["Name"],"jobs":["MRD","WAR"]},
        "timelines":{key:{"row":a[key],"nativeKey":timeline.rows[a[key]]["Key"]} for key in ("AnimationEnd","ActionTimelineHit")},
        "icon":{**{key:texture[key] for key in ("nativePath","width","height","sourceSha256","outputSha256")},
                "decoded":str(png.relative_to(project)).replace(chr(92),"/")},
        "localAdaptation":{"enmityMultiplier":g["enmityMultiplier"],"unit":"times outgoing damage, before the project's tank stance multiplier"},
        "sources":[{"name":Path(s["path"]).name,"sha256":s["sha256"]} for table in (action,transient,jobs,timeline) for s in table.sources]}
    out = project/"evidence/combat/overpower-source.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding="utf-8")
    print(out)


if __name__=="__main__":
    main()
