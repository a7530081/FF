"""Compare R10 annotations, unregistered proposals and native TC plan maps. No gameplay or network."""
from collections import Counter,defaultdict
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as review
spec=importlib.util.spec_from_file_location("layers",HAND/"check-duty-layers.py")
layers=importlib.util.module_from_spec(spec)
spec.loader.exec_module(layers)
archive=review.branch.ARCHIVE
read=review.read


def local_proposal(r):
    version,cfc=r["version"],r["cfc"]
    directory=WORK/(version+"-base")
    if version=="hw":
        file=directory/f"duty-candidates/cfc-{cfc}.json"
        local=read(file)
    else:
        folder="duties" if version=="sb" else "duty-results"
        file=directory/folder/f"cfc-{cfc}.patch"
        docs=list(layers.added_documents(file))
        local,=[d for path,d in docs if "duty" in d]
        contract,=[d for path,d in docs if d.get("quest")==r["quest"] and r["sequence"] in d.get("clearSequence",[])]
        assert contract["registered"] is False and (contract["territory"],contract["cfc"])==(r["instanceZone"],cfc)
    duty=local["duty"]
    assert [duty[k] for k in ("cfc","territoryType","instanceContentRow","tcName")]==[
        cfc,r["instanceZone"],r["content"],r["dutyName"]]
    assert duty["totalPlayers"] in (4,8) and local["entrance"]["tier"]=="INFERRED"
    return file.relative_to(WORK).as_posix(),local


def planmap(d):
    # CFC 60 originally used a converted cache. Read the indexed local layer instead.
    if d["duty"]["cfc"]==60:
        uri=(archive/"index/assets.sqlite").resolve().as_uri()+"?mode=ro&immutable=1"
        conn=sqlite3.connect(uri,uri=True)
        try:
            (game,path),=conn.execute("SELECT game_path,json FROM scenes WHERE game_path LIKE ?",
                                     ("%/s1fa/level/planmap.lgb",)).fetchall()
        finally:
            conn.close()
        path=archive/path
    else:
        path=Path(d["layout"]["source"])
    path=path.resolve()
    assert (archive/"scenes/lgb").resolve() in path.parents and path.suffix==".json"
    data=path.read_bytes()
    src=json.loads(data)
    if d["duty"]["cfc"]==60:
        assert src["source"]==game
    assert src["source"].endswith("/"+d["duty"]["bg"]+"/level/planmap.lgb")
    matches=[(l["name"],x) for g in src["groups"] for l in g["layers"] for x in l["instances"]
             if x["type"]=="EventObject" and x.get("baseId")==2000182]
    marker=d["entrance"].get("marker")
    assert len(matches)==int(bool(marker))
    hit=None
    if marker:
        layer,x=matches[0]
        assert x["id"]==marker["instanceId"]
        assert max(abs(a-b) for a,b in zip(x["pos"],marker["position"],strict=True))<=0.00011
        hit=dict(layer=layer,id=x["id"],position=x["pos"])
    return dict(local=path.relative_to(archive).as_posix(),source=src["source"],
                sha256=hashlib.sha256(data).hexdigest(),candidate=hit)


def main():
    rows=review.collect()["bindings"]
    assert rows==read(HAND/"duty-return/verified.json")["bindings"]
    wanted={r["r10Line"] for r in rows}
    with gzip.open(review.branch.ROUTES,"rt",encoding="utf8") as f:
        records={n:json.loads(text) for n,text in enumerate(f,1) if n in wanted}
    counts=defaultdict(Counter)
    out=[]
    table=["# R10 逐場啟用註記與本機副本資料","",
           "Enabled 僅來自 R10 的 DutyOptions。入口物件 2000182 只代表候選。退出點數量取自既有提案的觀察記錄。所有場次的實機狀態均為 OPEN。","",
           "|版本|任務／階段|CFC 與台服名稱|R10 行|Enabled|人數|入口物件實例|退出點數|",
           "|---|---|---|---:|---|---:|---|---:|"]
    for r in rows:
        q,s,c=r["quest"],r["sequence"],r["cfc"]
        ref=records[r["r10Line"]]
        assert ref["quest_id"]==q and ref["official_server_progression_verified"] is False
        step,=[t for t in ref["steps"] if t["sequence"]==s and t["interaction"]=="Duty"]
        opt,=[t["known_step_fields"]["DutyOptions"] for t in step["remaining_consumers"]
              if "DutyOptions" in (t.get("known_step_fields") or {})]
        assert type(opt["Enabled"]) is bool and opt["ContentFinderConditionId"]==c
        path,doc=local_proposal(r)
        layout=planmap(doc)
        flag=str(opt["Enabled"]).lower()
        size=doc["duty"]["totalPlayers"]
        exits=len(doc["exit"].get("observedExitObjects") or [])
        marker=layout["candidate"]["id"] if layout["candidate"] else None
        key=f"{size}/{flag}"
        a=counts[key]
        a["total"]+=1
        a["withMarker"]+=int(marker is not None)
        a["withObservedExit"]+=int(exits>0)
        a["withBossRows"]+=int(bool(doc["bosses"]))
        a["withMonsterGroups"]+=int(bool(doc["monsterGroups"]))
        v=r["version"]
        line=r["r10Line"]
        table.append(f'|{v}|{q}／{s}|{c} {r["dutyName"]}|{line}|{flag}|{size}|{marker or "未見"}|{exits}|')
        out.append(dict(quest=q,sequence=s,cfc=c,content=r["content"],territory=r["instanceZone"],
                        r10Line=line,r10Enabled=opt["Enabled"],r10HasNotes=bool(opt.get("Notes")),
                        declaredPartySize=size,proposal=path,layout=layout,exitObservations=exits,
                        bossRows=len(doc["bosses"]),monsterGroups=len(doc["monsterGroups"]),
                        realEntryVerified=False,realVictoryVerified=False))
    assert len(out)==73 and sum(r["r10Enabled"] for r in out)==37
    assert sum(bool(r["layout"]["candidate"]) for r in out)==48
    assert all(not r["bossRows"] and not r["monsterGroups"] for r in out)
    for name,body in [("settings.md","\n".join(table)),("verified.json",json.dumps(dict(counts=counts,rows=out),ensure_ascii=False,indent=1))]:
        (HERE/name).write_text(body+"\n",encoding="utf8",newline="\n")
    print(dict(counts))
    print("No observed exit",[r["cfc"] for r in out if not r["exitObservations"]])


if __name__=="__main__":
    main()
