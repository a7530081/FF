"""Generate immutable TC identity and eligibility snapshot for exactly the audited 153 job definitions."""
from pathlib import Path
import json,sys
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CODEX=ROOT/"work/codex"
sys.path.insert(0,str(CODEX/"systems/solo-round2"))
from native import rows
def read(p):return json.loads(p.read_bytes())
def build():
    scope=read(HERE.parent/"job-quests/scope.json");ids={r["quest"] for r in scope}
    assert len(ids)==153
    jobs=rows("ClassJob",["Abbreviation","ClassJobParent"],set(range(1,43)))
    codes=[jobs[i]["Abbreviation"] for i in range(1,43)]
    assert len(set(codes))==42 and all(codes)
    raw=rows("Quest",["Name","ClassJobLevel[0]","ClassJobLevel[1]","ClassJobCategory0","ClassJobCategory1","ClassJobRequired"],ids)
    cats=rows("ClassJobCategory",["Name",*codes],{r["ClassJobCategory0"] for r in raw.values()})
    definitions=[]
    for m in scope:
        i=m["quest"];r=raw[i];cat=cats[r["ClassJobCategory0"]]
        allowed=[j for j in range(1,43) if cat[codes[j-1]]]
        assert r["ClassJobLevel[0]"]==m["level"] and cat["Name"]==m["category"]
        definitions.append(dict(quest=i,name=r["Name"],level=m["level"],category=r["ClassJobCategory0"],categoryName=cat["Name"],
            secondaryCategory=r["ClassJobCategory1"],secondaryLevel=r["ClassJobLevel[1]"],required=r["ClassJobRequired"],jobs=allowed))
    return jobs,definitions
def main():
    jobs,definitions=build()
    assert all(r["secondaryCategory"]==r["secondaryLevel"]==0 for r in definitions)
    assert all(not r["required"] or r["jobs"]==[r["required"]] for r in definitions)
    cat={r["category"]:r for r in definitions}
    fmt=lambda s:json.dumps(s,ensure_ascii=False)
    parts=[
        '\n'.join(f'        {i} => {fmt(r["Abbreviation"])},' for i,r in sorted(jobs.items())),
        '\n'.join(f'        {i} => ({fmt(r["categoryName"])}, {sum(1<<j for j in r["jobs"])}UL),' for i,r in sorted(cat.items())),
        '\n'.join(f'        {r["quest"]} => ({r["category"]}, {r["level"]}, {r["required"]}, {r["secondaryCategory"]}, {r["secondaryLevel"]}),' for r in sorted(definitions,key=lambda r:r["quest"]))]
    text=(HERE/"Eligibility.cs.in").read_text("utf8")
    for name,body in zip(("JOBS","CATEGORIES","QUESTS"),parts):text=text.replace("/*"+name+"*/",body)
    lines=text.splitlines();rel="src/Reimagined.Runs/NativeQuestEligibility.cs"
    (HERE/"eligibility.patch").write_text(f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+l+"\n" for l in lines),encoding="utf8",newline="\n")
if __name__=="__main__":main()
