"""Join the receiver audit to the original flight proposal. No game execution or player data."""
from hashlib import sha256
from pathlib import Path
import gzip
import json
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
FLIGHT=HAND/"flight-currents"
ROOT=HAND.parents[2]
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as pairs

read=pairs.read
native=pairs.terms.rows


def patched_addition(path):
    patch=(FLIGHT/"flight-currents.patch").read_text(encoding="utf8")
    block=patch.split("+++ b/"+path+"\n",1)[1].split("\ndiff --git ",1)[0].splitlines()
    assert block[0].startswith("@@ -0,0 +1,") and all(x.startswith("+") for x in block[1:])
    return "\n".join(line[1:] for line in block[1:]).strip()


def hook_lines():
    source=(ROOT/"src/Reimagined.Runs/RunService.Quests.cs").read_text(encoding="utf8")
    prop=patched_addition("src/Reimagined.Runs/CurrentFlight.cs")
    assert prop==(FLIGHT/"CurrentFlight.cs").read_text(encoding="utf8").strip()
    def line(body,text):
        number,=[i for i,s in enumerate(body.splitlines(),1) if text in s]
        return number
    calls=dict(complete=line(source,"public QuestOutcome QuestComplete("),
               paid=line(source,"career.RewardedQuestIds.Add(questId);"),
               inactive=line(source,"log.Active.Remove(questId);"),done=line(source,"log.Completed.Add(questId);"),
               success=line(source,'new QuestOutcome("complete", questId, true'),
               grantForTest=line(source,"foreach (var id in questIds) { log.Completed.Add(id);"))
    assert list(calls.values())==sorted(calls.values())
    stages=dict(ground=line(prop,"r.Quest==0 && r.EObj==contact.EObj"),
                completed=line(prop,"var quests=career.ClientQuests?.Completed;"),
                count=line(prop,"r.Quest>0 ? quests?.Contains(r.Quest)==true : career.AttunedAetherCurrentIds.Contains(r.Id)"),
                eligibility=line(prop,"progress is null ? null : !inDuty && progress.Complete"),
                grant=line(prop,"if(AreaAllowsFlight(career,zone,inDuty)!=true) return false;"))
    return dict(standard=calls,proposed=stages)


def collect():
    report=read(HAND/"duty-receivers/verified.json")
    candidates={r["quest"] for r in report["rows"]}
    all_rows=report["rows"]+report["open"]
    ids={r["quest"] for r in all_rows}
    assert len(candidates)==42 and len(ids)==49
    quests=pairs.src.native("Quest",ids,{"Name","OtherReward","TargetEnd"})
    assert native("QuestRewardOther",["Name"],{2})[2]["Name"]=="風脈泉"
    currents=native("AetherCurrent",["Quest"])
    members=native("AetherCurrentCompFlgSet",["Territory"]+[f"AetherCurrents[{i}]" for i in range(15)])
    links={cid:row["Quest"] for cid,row in currents.items() if row["Quest"] in ids}
    assert len(links)==11 and set(links.values())=={k for k,v in quests.items() if v["OtherReward"]==2}
    groups={g:r for g,r in members.items() if any(r[f"AetherCurrents[{i}]"] in links for i in range(15))}
    assert len(groups)==11
    territories=native("TerritoryType",["AetherCurrentCompFlgSet","PlaceName"],{r["Territory"] for r in groups.values()})
    names=native("PlaceName",["Name"],{r["PlaceName"] for r in territories.values()})
    cfg={r["id"]:r for r in read(ROOT/"config/travel/flight.json")["groups"]}
    old={z["group"]:z for z in read(FLIGHT/"native.json")["zones"]}
    seals=read(FLIGHT/"seals.json")
    assert seals==json.loads(patched_addition("data/original-client/proposals/flight-currents/seals.json"))
    routes={}
    with gzip.open(pairs.terms.R10/"world_views/flight_current_conditions.jsonl.gz","rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            ref=json.loads(text)
            if ref["current_id"] in links:
                assert ref["runtime_verified_here"] is False and ref["current_id"] not in routes
                routes[ref["current_id"]]=(line,ref)
    assert set(routes)==set(links)
    rows=[]
    excluded=[]
    no_link=[]
    for r in all_rows:
        q=r["quest"]
        quest=quests[q]
        assert (quest["TargetEnd"],quest["OtherReward"],quest["Name"])==(r["npc"],r["extra"],r["name"])
        if quest["OtherReward"]!=2:
            assert quest["OtherReward"]==0 and q not in links.values()
            no_link.append(q)
            continue
        current,=[cid for cid,value in links.items() if value==q]
        (group,slot),=[(gid,i) for gid,entry in groups.items() for i in range(15) if entry[f"AetherCurrents[{i}]"]==current]
        assert slot==0
        zone=groups[group]["Territory"]
        assert territories[zone]["AetherCurrentCompFlgSet"]==group
        name=names[territories[zone]["PlaceName"]]["Name"]
        assert old[group]["name"]==name and old[group]["zone"]==zone
        assert cfg[group]["territories"]==[dict(id=zone,name=name,exVersion=old[group]["exVersion"])]
        slots={i:groups[group][f"AetherCurrents[{i}]"] for i in range(15) if groups[group][f"AetherCurrents[{i}]"]}
        assert slots=={s["slot"]:s["current"] for s in old[group]["currents"]}
        assert len(slots)==len(cfg[group]["currents"])==len(set(slots.values()))
        by_id={x["id"]:x for x in cfg[group]["currents"]}
        assert set(by_id)==set(slots.values())
        assert by_id[current]==dict(id=current,questId=q,questName=quest["Name"])
        assert all(currents[k]["Quest"]==v.get("questId",0) for k,v in by_id.items())
        canonical=[(k,v.get("questId",0),v.get("eObjId",0),v.get("levelId",0)) for k,v in sorted(by_id.items())]
        sealed,=[z for z in seals if z["group"]==group and z["zone"]==zone]
        digest=sha256("\n".join(",".join(map(str,row)) for row in canonical).encode()).hexdigest()
        assert digest==sealed["sha256"]
        duty_count=sum(1 for k in slots.values() if currents[k]["Quest"])
        assert duty_count==5
        line,ref=routes[current]
        assert (ref["quest_id"],ref["territory_id"],ref["group_id"],ref["slot"])==(q,zone,group,slot)
        item=dict(quest=q,questName=quest["Name"],receiverArea=r["area"],current=current,zone=zone,zoneName=name,
                  group=group,slot=slot,required=len(slots),fromQuest=duty_count,fromField=len(slots)-duty_count,
                  differentArea=zone!=r["area"],seal=digest,r10Line=line)
        if q in candidates:
            assert r["mandatoryCount"]==r["optionalCount"]==0
            rows.append(item)
        else:
            excluded.append(dict(**item,reason=r["reason"]))
    assert {r["quest"] for r in excluded}=={67170,69973}
    assert len(rows)==9 and len({r["zone"] for r in rows})==9
    assert sum(r["differentArea"] for r in rows)==5
    assert [r["quest"] for r in rows if r["required"]==15]==[70445]
    assert sum(r["required"]==9 for r in rows)==8
    return dict(rows=rows,open=excluded,noLink=sorted(no_link),hookLines=hook_lines(),registered=False,live=False)


def main():
    proof=collect()
    (HERE/"verified.json").write_text(json.dumps(proof,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print("eligible",len(proof["rows"]),"different",sum(r["differentArea"] for r in proof["rows"]),
          "OPEN",len(proof["open"]),"no link",len(proof["noLink"]),proof["hookLines"])


if __name__=="__main__":
    main()
