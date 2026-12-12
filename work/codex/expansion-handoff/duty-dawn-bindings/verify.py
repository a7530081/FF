"""Read indexed local tables. No game code, service, or previous save is executed."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
H=HERE.parent
WORK=H.parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(H/"duty-return"),str(WORK/"sb-base/tools")]
import collect_pairs as c
from routes import Exh,load_page,read_col

u=c.src
read=u.read
ARCH=c.branch.ARCHIVE


def tc(name,columns=None,keys=None):
    return u.native(name,keys,None if columns is None else {f"Column{n}" for n in columns})


def selectable(dawnRows):
    # Native sheet variant 2. Keep member row IDs separate even for repeated display names.
    name="DawnContentParticipable"
    header=Exh(name)
    assert header.variant==2 and len(header.cols)==1
    allRows=[]
    byrow=defaultdict(list)
    for start,_ in header.pages:
        for key,_,_,count,blob in load_page(name,start)[3]:
            for j in range(count):
                sub,=struct.unpack_from(">H",blob,j*(header.dsz+2))
                value=read_col(header,blob,0,j)
                allRows.append([key,sub,value])
                if key in dawnRows and value:
                    byrow[key].append((sub,value))
    assert len(allRows)==header.rows and sorted(allRows)==sorted(read(ARCH/f"tables/{name}.json")["rows"])
    ids={value for entries in byrow.values() for _,value in entries}
    quest=tc("DawnQuestMember",[0,1,2,5],ids)
    assert set(quest)==ids
    roles=tc("DawnMemberUIParam",[1,3],{v["Column5"] for v in quest.values()})
    out={}
    for key in dawnRows:
        out[key]=[]
        for sub,value in byrow[key]:
            r=quest[value]
            label=r["Column5"]
            role=roles[label]
            assert role["Column1"] and role["Column3"]
            out[key].append(dict(subrow=sub,member=value,uiRow=label,name=role["Column1"],job=role["Column3"],
                                actorCandidate=r["Column2"],columns01=[r["Column0"],r["Column1"]]))
        assert out[key]
    return out


def generate():
    pairs=read(H/"duty-return/verified.json")["bindings"]
    bycfc={r["cfc"]:r for r in pairs}
    byic={r["content"]:r for r in pairs}
    quests={r["quest"] for r in pairs}
    assert len(bycfc)==len(byic)==len(pairs)==73 and len(quests)==62
    stageLinks={r["cfc"]:r for r in read(H/"duty-stage-links/verified.json")["plan"]}
    scope={r["cfc"]:r for r in read(H/"duty-service/scope.json")}
    otherObjects={n for row in scope.values() for step in row["steps"] for n in step["objects"]}
    cf=c.terms.rows("ContentFinderCondition",["Content","ContentLinkType","TerritoryType"],set(bycfc))
    ic=c.terms.rows("InstanceContent",["ContentFinderCondition"],set(byic))
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(n,r) for n,line in enumerate(stream,1)
              if (r:=json.loads(line))["quest_id"] in quests}
    fields={"IssuerLocation"}
    fields.update(f"QuestListenerParams[{i}].{k}" for i in range(64) for k in c.branch.COLUMNS)
    fields.update(f"TodoParams[{i}].{k}" for i in range(24) for k in ("ToDoCompleteSeq","ToDoLocation[0]"))
    native=u.native("Quest",quests,fields)
    # Reverse the full native index. Never filter by a translated label.
    guide={g:r["Column0"] for g,r in tc("InstanceContentGuide",[0]).items()}
    arrays=tc("ArrayEventHandler")
    eobj=tc("EObj",[9])
    names=tc("EObjName",[0])
    named={o for o,d in names.items() if d["Column0"]=="進入點"}
    levels=u.native("Level",None,{"Object","Territory","Type"})
    byobj=defaultdict(list)
    for level,row in sorted(levels.items()):
        if row["Object"]:
            byobj[row["Type"],row["Object"]].append([level,row["Territory"]])
    dawn=tc("DawnContent")
    drows={r["Column0"]:n for n,r in dawn.items() if r["Column0"] in cf}
    assert len(drows)==sum(r["Column0"] in cf for r in dawn.values())==52
    playable=selectable(set(drows.values()))
    NPC={dawn[n][f"Column{i}"] for n in drows.values() for i in range(12,20)}-{0}
    actors=tc("ENpcResident",[0],NPC)
    assert len(actors)==len(NPC)==176
    shb=(WORK/"shb-base/system-round2/system.patch").read_text(encoding="utf8").strip().rsplit("@@\n",1)[1]
    old={r["cfc"]:r for r in json.loads("\n".join(s[1:] for s in shb.splitlines()))["duties"]}
    assert len(old)==11
    example=read(WORK/"dt-base/70907-start/verified.json")["entrances"]
    example={r["cfc"]:r for r in example}
    assert tc("CustomTalk",[2],{721668})[721668]["Column2"]=="CmnDefSdsEntrance_00772"
    paths=defaultdict(list)
    ports=defaultdict(set)
    for obj,row in sorted(eobj.items()):
        handler=row["Column9"]
        assert not (handler in guide and handler in arrays)
        refsForObj=arrays.get(handler)
        if refsForObj is None:
            opts=[(None,handler)] if handler in guide else []
        else:
            opts=[(j,refsForObj[f"Column{j}"]) for j in range(16) if refsForObj[f"Column{j}"] in guide]
        for index,g in opts:
            if guide[g] not in byic:
                continue
            p=byic[guide[g]]
            k=p["cfc"]
            assert obj in named and obj not in otherObjects
            loc=byobj[45,obj]
            assert len(loc)<=1
            level,zone=loc[0] if loc else (None,None)
            entry=dict(quest=p["quest"],stage=p["sequence"],cfc=k,content=p["content"],
                       instanceZone=p["instanceZone"],slot=p["listener"]["slot"],
                       level=level,zone=zone,eobj=obj,handler=handler,arraySlot=index,guide=g,
                       guideOptions=[dict(arraySlot=j,guide=v,content=guide[v]) for j,v in opts],
                       commonTalk=bool(refsForObj and 721668 in refsForObj.values()),located=bool(loc))
            if k in example:
                oldRow=example[k]
                assert (level,zone,g,obj,handler)==tuple(oldRow[key] for key in ("level","zone","instanceGuide","eobj","handler"))
            paths[k].append(entry)
            ports[obj].add(k)
    assert set(paths)==set(bycfc)
    report=[]
    chains=[]
    stats=Counter()
    for p in pairs:
        q,s,k,content=p["quest"],p["sequence"],p["cfc"],p["content"]
        live=native[q]
        line,ref=refs[q]
        assert ref["official_server_progression_verified"] is False
        assert p["sha256"] in ref["callback_source_hashes"] and line==p["r10Line"]
        assert scope[k]["sha256"]==stageLinks[k]["sha256"]
        assert scope[k]["quest"]==q and scope[k]["seq"]==s
        assert p["listener"]==c.listener(live,ref,s,5010000)
        assert cf[k]==dict(Content=content,ContentLinkType=1,TerritoryType=p["instanceZone"])
        assert ic[content]["ContentFinderCondition"]==k
        duty,=[x["known_step_fields"] for step in ref["steps"] if step["sequence"]==s and step["interaction"]=="Duty"
               for x in step["remaining_consumers"] if "DutyOptions" in (x.get("known_step_fields") or {})]
        assert duty["DutyOptions"]["ContentFinderConditionId"]==k
        hint=duty.get("TerritoryId")
        prev=[live["IssuerLocation"]] if s==1 else [
            live[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(24)
            if live[f"TodoParams[{i}].ToDoCompleteSeq"]==s-1]
        previous=sorted({levels[x]["Territory"] for x in prev if x in levels})
        assert len(previous)==1
        hits=paths[k]
        found=[x for x in hits if x["located"]]
        assert found
        for x in hits:
            x.update(otherCfc=sorted(ports[x["eobj"]]-{k}),
                     previousZoneMatch=x["located"] and x["zone"] in previous,
                     hintZoneMatch=x["located"] and x["zone"]==hint)
            chains.append(x)
        if len(found)>1:
            state="multipleLocations"
        elif len(hits)>1:
            state="alternateMissing"
        elif len(found[0]["guideOptions"])>1:
            state="sharedGuideMenu"
        else:
            state="oneLocationOneGuide"
        stats[state]+=1
        if not any(x["hintZoneMatch"] for x in found):
            stats["noR10ZoneMatch"]+=1
        if not any(x["previousZoneMatch"] for x in found):
            stats["noPriorZoneMatch"]+=1
        r=dict(quest=q,stage=s,version=p["version"],name=p["dutyName"],cfc=k,content=content,
               instanceZone=p["instanceZone"],entranceState=state,previousMarkers=prev,
               previousZones=previous,r10Line=line,r10Zone=hint,r10Enabled=duty["DutyOptions"].get("Enabled"),
               attachedTargets=stageLinks[k]["result"]["targets"],dawn=None)
        if k not in drows:
            stats["noDawnRow"]+=1
            report.append(r)
            continue
        index=drows[k]
        data=dawn[index]
        assert {data[f"Column{i}"] for i in (10,11)}-{0}=={x["eobj"] for x in hits}
        team=[]
        for i in range(12,20):
            n=data[f"Column{i}"]
            if not n:
                continue
            slot=c.listener(live,ref,s,n)
            assert slot["condition"] and actors[n]["Column0"]
            placed=byobj[8,n]
            assert len(placed)<=1 and (not placed or placed[0][1] in {x["zone"] for x in found})
            lv,z=placed[0] if placed else (None,None)
            stats["teamPlaced" if placed else "teamUnknown"]+=1
            team.append(dict(column=i,npc=n,name=actors[n]["Column0"],slot=slot["slot"],level=lv,zone=z))
        if team:
            assert [data["Column8"],data["Column9"]]==[q,s]
            stats["dawnWithTeam"]+=1
        else:
            assert data["Column8"]==data["Column9"]==0
            stats["dawnNoQuest"]+=1
        if k in old:
            assert [e["npc"] for e in team]==old[k]["npcs"]
            assert [e["name"] for e in team]==old[k]["names"]
            assert old[k]["questCandidate"]==q and old[k]["dawn"]==index
            stats["shbMatched"]+=1
        if k in example:
            assert {(e["actor"],e["slot"]) for e in example[k]["team"]}=={(e["npc"],e["slot"]) for e in team}
            stats["70907Matched"]+=1
        stats["selectableRows"]+=len(playable[index])
        r["dawn"]=dict(row=index,quest=data["Column8"],stage=data["Column9"],main=data["Column10"],
                       alternate=data["Column11"],team=team,selectable=playable[index])
        report.append(r)
    assert len(chains)==76 and len(ports)==75 and sum(t["located"] for t in chains)==75
    assert {k for k,v in paths.items() if len(v)>1}=={86,90,786}
    assert {t["eobj"] for t in chains if not t["located"]}=={2012742}
    assert {t["cfc"] for t in chains if t["arraySlot"] is None}=={88}
    assert {k:v for k,v in ports.items() if len(v)>1}=={2005549:{38,90}}
    assert {k for k,rows in paths.items() if not any(t["hintZoneMatch"] for t in rows)}=={239}
    assert {k for k,rows in paths.items() if not any(t["previousZoneMatch"] for t in rows)}=={802,949}
    assert stats==dict(oneLocationOneGuide=63,sharedGuideMenu=7,multipleLocations=2,alternateMissing=1,
                       noDawnRow=21,dawnWithTeam=35,dawnNoQuest=17,teamPlaced=138,teamUnknown=38,
                       shbMatched=11,selectableRows=310,noR10ZoneMatch=1,noPriorZoneMatch=2,**{"70907Matched":2})
    assert len(named)==175 and len(named-set(ports))==100
    return dict(stats=stats,levelRows=len(levels),excludedNames=len(named-set(ports)),
                otherStepObjects=sorted(otherObjects),chains=chains,rows=report,
                hostDispatch="OPEN",physicalEntranceRequired="OPEN")


def write(result):
    lines=["# 五版副本實體入口逐條核對","",
           "同場多列全部保留。前段區取前一段首標點，首段則取接取人位置。R10 只作對照。"
           "Guide 數包括同一物件可指向的其他實例。Dawn 欄列資料列號、任務監聽人數及非零可選成員列數。","",
           "|版本 / 任務 / 階段|CFC|名稱|前段區 / R10|入口區 / Level|EObj|處理器 / 欄位|Guide / 數量|內容 / 實例區|Dawn|",
           "|---|---:|---|---|---|---:|---|---|---|---|"]
    for r in result["rows"]:
        d=r["dawn"]
        support=f"{d['row']} / {len(d['team'])} / {len(d['selectable'])}" if d else "無列"
        for x in result["chains"]:
            if x["cfc"]!=r["cfc"]:
                continue
            loc=f"{x['zone']} / {x['level']}" if x["located"] else "OPEN 未定位"
            pos=x['arraySlot'] if x['arraySlot'] is not None else '直接'
            lines.append(f"|{r['version']} / {r['quest']} / {r['stage']}|{r['cfc']}|{r['name']}|"
                         f"{r['previousZones'][0]} / {r['r10Zone']}|{loc}|{x['eobj']}|{x['handler']} / {pos}|"
                         f"{x['guide']} / {len(x['guideOptions'])}|{x['content']} / {x['instanceZone']}|{support}|")
    (HERE/"matrix.md").write_bytes(("\n".join(lines)+"\n").encode("utf8"))
    (HERE/"verified.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf8"))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    result=generate()
    write(result)
    print(len(result["rows"]),len(result["chains"]),dict(result["stats"]))
