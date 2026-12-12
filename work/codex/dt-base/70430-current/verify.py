"""One-quest TC source audit and synthetic split checks. Never runs native game code."""
import gzip
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
HAND=HERE.parents[1]/"expansion-handoff"
DUTY=HAND/"duty-return"
sys.path.insert(0,str(DUTY))
import collect_pairs as c

u=c.src
rows=c.terms.rows
Q=70430


def evidence():
    meta=c.read(HAND/"objective-args/sources.json")[str(Q)]
    path=(c.branch.ARCHIVE/meta["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in path.parents
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        line,ref=next((i,obj) for i,s in enumerate(f,1) if (obj:=json.loads(s))["quest_id"]==Q)
    assert meta["sha256"] in ref["callback_source_hashes"] and ref["official_server_progression_verified"] is False
    field,duty=[s for s in ref["steps"] if s["sequence"]==4]
    hint,battle=[s["remaining_consumers"][0]["known_step_fields"] for s in (field,duty)]
    assert (hint["InteractionType"],hint["TerritoryId"],hint["AetherCurrentId"],hint["DataId"])==(
            "AttuneAetherCurrent",1187,2818407,2013930)
    assert battle["DutyOptions"]=={"ContentFinderConditionId":832,"Enabled":False}
    r10={}
    with gzip.open(c.terms.R10/"world_views/flight_current_conditions.jsonl.gz","rt",encoding="utf8") as f:
        for i,s in enumerate(f,1):
            r=json.loads(s)
            if r["group_id"]!=26: continue
            assert r["territory_id"]==1187 and r["runtime_verified_here"] is False
            assert r["slot"] not in r10
            r10[r["slot"]]=(i,r["current_id"],r["quest_id"])
    group=rows("AetherCurrentCompFlgSet",["Territory"]+[f"AetherCurrents[{i}]" for i in range(15)],{26})[26]
    assert group["Territory"]==1187 and len(r10)==15
    currents=rows("AetherCurrent",["Quest"])
    for i in range(15):
        current=group[f"AetherCurrents[{i}]"]
        assert (current,currents[current]["Quest"])==r10[i][1:]
    assert r10[0][1:]==(2818399,70431) and r10[8][1:]==(2818407,0)
    assert sum(bool(v[2]) for v in r10.values())==5
    assert [k for k,v in currents.items() if v["Quest"] in (70430,70431)]==[2818399]
    config,=[r for r in c.read(u.ROOT/"config/travel/flight.json")["groups"] if r["id"]==26]
    assert config["territories"]==[{"id":1187,"name":"奧闊帕恰山","exVersion":5}]
    cfg={r["id"]:r for r in config["currents"]}
    assert cfg[2818399]["questId"]==70431 and cfg[2818399]["questName"]=="封之試煉"
    assert rows("EObj",["Data"],{2013930})[2013930]["Data"]==2818407
    levels=u.native("Level",{10509381,10513036,10285013},{"Territory","Type","Object","X","Y","Z"})
    for key,expected in [(10509381,(1187,45,2013930)),(10513036,(1195,51,0)),(10285013,(1187,51,0))]:
        assert tuple(levels[key][k] for k in ("Territory","Type","Object"))==expected
    xyz=[levels[10509381][k] for k in "XYZ"]
    assert cfg[2818407]==dict(id=2818407,eObjId=2013930,levelId=10509381,position=xyz)
    offset=math.dist(xyz,[hint["Position"][k] for k in "XYZ"])
    assert 0.023<offset<0.024
    quests=u.native("Quest",{70430,70431})
    tc,nxt=quests[Q],quests[70431]
    assert tc["Name"]==ref["name_tc"]=="最強威爪" and tc["OtherReward"]==0
    assert (nxt["Name"],nxt["PreviousQuest[0]"],nxt["OtherReward"])==("封之試煉",70430,2)
    assert rows("QuestRewardOther",["Name"],{2})[2]["Name"]=="風脈泉"
    assert not any(v in (2013930,2818407,10509381) for v in tc.values())
    for slot,seq,loc in [(3,4,10513036),(4,5,10285013)]:
        assert tc[f"TodoParams[{slot}].ToDoCompleteSeq"]==seq and tc[f"TodoParams[{slot}].ToDoLocation[0]"]==loc
    table=u.params(tc,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    direct,binding=c.director(raw,table,seqs)
    assert binding=={4:dict(pc=6,constant="INSTANCEDUNGEON0",content=20093)}
    cf=rows("ContentFinderCondition",["Name","Content","ContentLinkType","TerritoryType"],{832})[832]
    assert cf==dict(Name="艷翼蛇鳥殲滅戰",Content=20093,ContentLinkType=1,TerritoryType=1195)
    assert rows("InstanceContent",["ContentFinderCondition"],{20093})[20093]["ContentFinderCondition"]==832
    fs={f.path:f for f in u.iter_protos(u.parse(raw))}
    assert not any(k in (2013930,2818407,10509381) or "aethercurrent" in str(k).lower() for f in fs.values() for k in f.consts)
    player=u.native("EventSystemDefine",{427})[427]
    assert (player["Column0"],player["Column1"])==("BASE_ID_PLAYER",5010000)
    assert "BASE_ID_PLAYER" not in table and "SEQ_0" not in table and "SEQ_0" not in seqs
    names=["BASE_ID_PLAYER"]+[f"ACTOR{i}" for i in range(9,18)]
    actors=[5010000]+[table[k] for k in names[1:]]
    assert actors==[5010000,*range(1046900,1046909)]
    assert [j for j in range(64) if tc[f"QuestListenerParams[{j}].ActorSpawnSeq"]==4]==list(range(7,17))
    assert [c.listener(tc,ref,4,a)["slot"] for a in actors]==list(range(7,17))
    parent=u.instructions(fs["0.1"])
    dispatch={}
    for name in ("IsAcceptEvent","IsAnnounce"):
        idx,=[a[2] for a,b in zip(parent,parent[1:]) if a[0]=="CLOSURE" and b==("SETTABLE",0,name,a[1])]
        f=fs[f"0.1.{idx}"]
        ops=u.instructions(f)
        end=len(ops)-3
        assert f.nparams==5 and ops[:5]==c.old.HEADER and ops[end:]==c.old.FALSE_END
        for seq,pc in enumerate([5,35,65,95,125]):
            key=f"SEQ_{seq}"
            assert c.old.selector(ops,pc,6)==(key,pc+30 if seq<4 else 188)
            assert key not in table and (not seq or seqs[key]==seq)
        for j,label in enumerate(names):
            pc=128+j*6
            assert ops[pc:pc+6]==c.callbacks.plain(label,name=="IsAcceptEvent" or j==0,pc+6 if j<9 else end,end)
        dispatch[name]=dict(function=f.path,stagePC=125,basePC=128,lastPC=187,defaultPC=end)
        if name=="IsAcceptEvent":
            assert c.old.selector(ops,188,6)==("SEQ_5",215)
            assert c.old.selector(ops,191,3)==(c.old.BASE,end)
            check=c.old.player_condition(ops,194,end,table)
            assert check["territory"]==1187 and check["bit"]==1
    return dict(quest=Q,raw=meta["raw"],sha256=meta["sha256"],r10Line=line,r10DutyEnabled=False,
                r10GroupLines={i:r10[i][0] for i in (0,8)},positionOffset=offset,levels=levels,
                field=dict(group=26,slot=8,current=2818407,eobj=2013930,level=10509381),
                questSource=dict(group=26,slot=0,current=2818399,quest=70431),
                step4=dispatch,director=dict(function=direct,cfc=832,**binding[4]),officialProgress=False)


def make_patch():
    lines=(HERE/"hint.py").read_text(encoding="utf8").rstrip().splitlines()
    path="tools/quest-duty-return/current_70430.py"
    text="\n".join([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                    f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])+"\n"
    patch=HERE/"hint.patch"
    patch.write_text(text,encoding="utf8",newline="\n")
    return patch


def load(tree,name):
    spec=importlib.util.spec_from_file_location(name,tree/"tools/quest-duty-return"/(name+".py"))
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def synthetic(m,g):
    checks=0
    def test(value,expected):
        nonlocal checks
        assert value==expected,(value,expected)
        checks+=1
    field=m.FieldContact(10,1187,2013930,10509381,2818407,False,True,True)
    test(m.field_current(10,field),None)
    test(m.field_current(10,field,enabled=True),True)
    for k,v in [("actor",11),("territory",1195),("eobj",2013929),("level",10513036),("level",10285013),
                ("current",2818399),("in_duty",True),("in_range",False),("attuned",False)]:
        test(m.field_current(10,replace(field,**{k:v}),enabled=True),False)
    for k,v in [("actor",True),("attuned",1),("in_range",None),("in_duty",0)]:
        test(m.field_current(10,replace(field,**{k:v}),enabled=True),None)
    test(m.step_four(70430,4,5010000,0),None)
    for base in [2013930,5010000,*range(1046900,1046909),5020000,2818407,1046909]:
        test(m.step_four(Q,4,base,0,enabled=True),(base==5010000 or 1046900<=base<=1046908,base==5010000))
    for args in [(Q,5,5010000,0),(70431,4,5010000,0),(Q,4,True,0),*((Q,4,5010000,v) for v in [None,True,4,-1,256])]:
        test(m.step_four(*args,enabled=True),None)
    t=g.Ticket(10,21,Q,4,108,832,20093,1195)
    e=g.Result(t,t,t,c.FAMILY,7,False,True,True)
    test(m.source_pair(set(),set()),None)
    for progress in [set(),{70430},{70430,70431},{70431}]:
        for attuned in [set(),{2818399},{2818407},{2818407,2818399}]:
            expected=(2818407 in attuned,70431 in progress)
            test(m.source_pair(progress,attuned,enabled=True),expected)
    for field_done in [False,True]:
        test(m.field_current(10,replace(field,attuned=field_done),enabled=True),field_done)
        for won in [False,True]:
            for flag in [False,True]:
                receipt=replace(e,won=won,flag1=flag)
                test(g.victory(10,21,Q,4,108,receipt,enabled=True),won and not flag)
        test(g.victory(10,21,Q,4,108,field,enabled=True),None)
        arrival=g.Arrival(10,21,Q,5,108,17,5020000,1,1187,True,False,0)
        test(g.returned(10,21,Q,5,108,e,arrival,enabled=True),True)
        test(g.returned(10,21,Q,5,108,e,replace(arrival,source=2013930),enabled=True),False)
        test(g.returned(10,21,Q,5,108,e,replace(arrival,seq_zero=None),enabled=True),None)
    return checks


def main():
    proof=evidence()
    with TemporaryDirectory(dir=HERE) as tmp:
        for p in [DUTY/"pairs.patch",make_patch()]:
            for opts in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*opts,str(p)],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        proof["syntheticChecks"]=synthetic(load(Path(tmp),"current_70430"),load(Path(tmp),"gate"))
    (HERE/"verified.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print("70430",proof["syntheticChecks"],"synthetic checks",proof["positionOffset"],"offset")


if __name__=="__main__":
    main()
