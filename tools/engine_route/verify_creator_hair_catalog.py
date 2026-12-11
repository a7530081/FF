"""Verify complete installed creator coverage against each packed/rasterized choice and the released configuration."""
from collections import Counter
import json
from pathlib import Path
from PIL import Image
from prepare_mounts import PROJECT


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def gallery_coverage(path, count):
    background=(40,49,59)
    foreground=[]
    with Image.open(path) as sheet:
        assert sheet.size==(160*8,140*((count+7)//8))
        for index in range(count):
            x,y=160*(index%8),140*(index//8)
            pixels=sheet.crop((x,y,x+160,y+140)).getcolors(160*140)
            visible=sum(n for n,color in pixels if max(abs(a-b) for a,b in zip(color,background))>18)
            assert visible>160*140*.10 and len(pixels)>500, (path,index,visible)
            foreground.append(visible)
    return min(foreground)


def main():
    art=PROJECT/"evidence/client/creation"
    cache=PROJECT/"state/conversion-cache/creation"
    source=read(art/"tc-hairstyle-acquisition.json")
    settings=read(PROJECT/"config/characters/appearance.json")["identities"]
    unique=set()
    total=Counter()
    approximations=[]
    repairs=[]
    checks=[]
    for row in source["menus"]:
        menu=row["sourceMenuId"]
        identity=next(i for i in settings if i["sourceMenuId"]==menu)
        plot=art/f"races/{menu}/hairstyles.jpg"
        report=read(art/f"races/{menu}/render-check.json")
        local=cache/("appearance" if menu==0 else f"races/{menu}/appearance")
        parts=read(local/"manifest.json")
        recipes={r["id"]:r for r in read(local/"source-parts.json")}
        choices=[c for c in row["styles"] if c["availableAtCreation"]]
        expected={c["id"] for c in choices}
        locked={c["id"] for c in row["styles"] if not c["availableAtCreation"]}
        assert identity["available"] and report["passed"] and set(identity["hairIds"])==expected
        assert set(report["hairGalleryOrder"])==expected and not expected & locked and plot.stat().st_size>10000
        for c in choices:
            key=f"hair-{c['id']}"
            desc=parts[key]
            assert desc["triangles"]>0 and (local/(key+".scn")).is_file() and not c["unlockLink"]
            assert c["requiredFaceId"] in [0,*identity["faceIds"]]
            assert identity["hairFaceRequirements"].get(str(c["id"]),0)==c["requiredFaceId"]
            unique.add((identity["modelRaceCode"],c["id"],recipes[key]["modelSha256"]))
            if desc.get("terminalBones"):
                approximations.append({"menu":menu,"hairId":c["id"],"mappedToExistingJoint":desc["terminalBones"]})
            if repair:=recipes[key].get("bindingRepair"):
                repairs.append({"menu":menu,"hairId":c["id"],"sourceModel":recipes[key]["native"],**repair})
        assert len(report["jobs"])==4
        for job in report["jobs"].values():
            got={c["id"] for c in job["optionChecks"] if c["kind"]=="hair" and c["matches"]}
            assert got==expected
            faces={c["id"] for c in job["optionChecks"] if c["kind"]=="face" and c["matches"]}
            assert faces==set(identity["faceIds"])
        face_count=len(identity["faceIds"])
        total.update(hair=len(expected),faces=face_count,locked=len(locked),jobHairChecks=len(expected)*4)
        checks.append({"menu":menu,"race":identity["modelRaceCode"],"hair":len(expected),"faces":face_count,
            "minimumVisiblePixelsPerPortrait":gallery_coverage(plot,len(expected)),
            "lockedExcluded":len(locked),"gallery":str(plot.relative_to(PROJECT)).replace(chr(92),"/")})
    assert len(checks)==32 and total["faces"]==132 and total["hair"]==1509 and len(unique)==858
    assert {(r["menu"],r["hairId"],r["vertices"]) for r in repairs}=={(13,123,33),(15,123,33)}
    out={"passed":True,"totals":dict(total),"uniqueBodyHairModels":len(unique),"identities":checks,
        "terminalBoneAdjustments":approximations,"bindingRepairs":repairs,
        "scope":"Each creation-menu selection was bound to four native actors and rendered for its allowed face in the THM gallery. Aesthetician-only items remain gated. Rare legacy e_/c_ palette endpoints absent from their SKLB retain their weight on the matching j_ joint; full original hair physics are outside this test."}
    (art/"all-creation-hairstyles.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Passed",dict(total),"body/hair models",len(unique),"terminal aliases",len(approximations))


if __name__=="__main__":main()
