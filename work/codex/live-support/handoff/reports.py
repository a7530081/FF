"""Additional hidden report trades listed in stations-5-16, expanded from the installed quest scripts."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"targets"))
from replay import WORK,blob,patch,save,dump
work=WORK
def read(f):return json.loads(f.read_bytes())
sys.path.insert(0,str(work/"expansion-handoff/duty-batch"))
import verify as b
audit=b.module(work/'sb-base/68060-intro')
u=audit.u
position={65981:(9,2000229,1),69390:(2,2003025,3),69391:(5,2003026,1),66079:(5,2000522,1),
          66002:(36,2000357,1),65839:(4,2000238,1),65864:(1,2000368,1),65866:(3,2000377,1),
          65868:(1,2000381,1),66039:(10,2000369,3)}
ids=list(position)
def scripts():
 meta=read(work/"expansion-handoff/objective-args/sources.json")
 tc=u.native("Quest",set(ids))
 for n in ids:
  src=meta[str(n)]
  p=(audit.m.ARCH/src["raw"]).resolve()
  assert (audit.m.ARCH/"raw/luac").resolve() in p.parents and p.suffix==".luac"
  raw=p.read_bytes()
  assert audit.m.sha256(raw).hexdigest()==src["sha256"]
  funcs=audit.m.registered(raw)
  ops={k:u.instructions(f) for k,f in funcs.items()}
  tab=u.params(tc[n],"QuestParams",50,"ScriptArg")
  yield n,tab,ops,funcs


DEST="data/original-client/proposals/stations/report-trades.json"
def create():
    qdir="data/original-client/quests/"
    defs={q["questId"]:q for q in json.loads(blob(qdir+"definitions-e25d.json"))["quests"]}
    names=u.native("EventItem",{r[1] for r in position.values()},{"Column0"})
    rows=[]
    for n,tab,ops,fs in scripts():
        scene,item,count=position[n]
        actor=defs[n]["receiver"]["enpcBaseId"]
        candidates=json.loads(blob(qdir+f"scenes/{n}.json"))["interactions"]
        branch,=[v for v in candidates if v["sequence"]==255 and v["actor"]["id"]==actor and v["headScene"]==scene]
        assert [s["scene"] for s in branch["scenes"]]==[scene,scene+1]
        body=ops[f"OnScene{scene:05d}"]
        pc,=[i for i,v in enumerate(body) if v[0]=="SELF" and v[3]=="NpcTrade"]
        assert body[pc+1][3]=="NPC_TRADE_INVENTORY_MODE_EVENT"
        key,=[k for k,v in tab.items() if k.startswith("ITEM") and v==item]
        info=next((r for fn,r in ops.items() if fn.lower()=="getnpctradeiteminfo"),body)
        at,=[i for i,v in enumerate(info) if v[0]=="GETTABLE" and v[3]==key]
        assert info[at+1][0]=="LOADK" and info[at+1][2]==count
        if info is not body:
            assert info[at-7][3]=="SEQ_FINISH" and tab[info[at-4][3]]==actor
        award=ops[f"OnScene{scene+1:05d}"]
        reward,=[i for i,v in enumerate(award) if v[0]=="SELF" and v[3]=="QuestReward"]
        assert any(v[3]=="QuestCompleted" for v in award[reward+1:])
        values=ops["GetEventItems"]
        variables=[values[i+1][3] for i,v in enumerate(values) if v[0]=="GETTABLE" and v[3]==key]
        assert variables and all(v.startswith("GetQuestUI8") for v in variables)
        rows.append(dict(quest=n,stage=255,actor=actor,scene=scene,item=item,name=names[item]["Column0"],count=count,
                         tradePC=pc,itemPC=at,source="scene" if info is body else "tradeLookup",rewardScene=scene+1,
                         rewardPC=reward,variables=[v[8:] for v in variables],dispatch="OPEN",acquisition="OPEN"))
    doc=dict(enabled=False,observations=rows)
    path=HERE/"report-trades.patch"
    save(path,patch(DEST,dump(doc)))
    return path,doc

def replay(doc):
    assert doc["enabled"] is False
    def observe(record,received,enabled=False):
        if not enabled or received.get("acquired") is not True or received.get("debited") is not True:return False
        if received.get("dispatch") is not True or received.get("response")!=[1]:return False
        return all(received.get(k)==record[k] for k in ("quest","stage","actor","scene","item","count","rewardScene"))
    tests=0
    for r in doc["observations"]:
        e=dict(r,dispatch=True,response=[1],acquired=True,debited=True)
        assert not observe(r,e) and observe(r,e,True)
        tests+=2
        for bad in [dict(quest=0),dict(stage=1),dict(actor=0),dict(scene=0),dict(item=0),dict(count=0),
                    dict(rewardScene=0),dict(response=[]),dict(dispatch=None),dict(acquired=False),dict(debited=False)]:
            assert not observe(r,dict(e,**bad),True)
            tests+=1
    return tests
