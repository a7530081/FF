from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"targets"))
from replay import ROOT,WORK,BASE,blob,test,dump,patch,save
work=WORK
sys.path.insert(0,str(work/'expansion-handoff/duty-batch'))
import verify as b
audit=b.module(work/'sb-base/68060-intro')
u=audit.u
def read(path):return json.loads(path.read_bytes())
ids=[65948,66004,65913,65938,65951,66079,65915,66003,69389,69393]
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

def main():
    directory="data/original-client/quests/"
    book={v["questId"]:v for v in json.loads(blob(directory+"playable.json"))["quests"]}
    slots={}
    for n,tab,ops,fs in scripts():
        def pcs(key):
            return [(int(f[7:]),i) for f,r in ops.items() if f.startswith("OnScene") for i,v in enumerate(r) if v[0]=="SELF" and v[3]==key]
        items=[(i,v[3],ops["GetEventItems"][i+1][3]) for i,v in enumerate(ops.get("GetEventItems",[])) if v[0]=="GETTABLE" and str(v[3]).startswith("ITEM")]
        thresholds=[fs['IsTodoChecked'].consts[v[2]-256] for v in ops["IsTodoChecked"] if v[0]=='LE' and v[2]>=256]
        slots[n]=dict(reward=pcs("QuestReward"),complete=pcs("QuestCompleted"),trade=pcs("NpcTrade"),items=items,todo=thresholds,hasItemReader="GetEventItems" in ops)
        if n in (69389,69393):
            assert not pcs("NpcTrade") and not items
        if n in (66079,65915,66003):
            oid,amt,pc,actor,report={66079:(2000522,1,54,1002626,6),65915:(2000191,1,15,1000748,94),66003:(2000347,3,9,1002631,94)}[n]
            assert tab["ITEM0"]==oid and pcs("NpcTrade")==[(5,pc)] and pcs("QuestReward")[0][0]==report
            assert pcs("CancelNpcTrade")[0][0]==report and items[-1][2]=="GetQuestUI8BH"
            assert ops["OnScene00005"][pc+1][3]=="NPC_TRADE_INVENTORY_MODE_EVENT"
            body,i=(ops["GetNpcTradeItemInfo"],22) if n==66079 else (ops["OnScene00005"],pc+3)
            assert body[i][3]=="ITEM0" and body[i+1][0]=="LOADK" and body[i+1][2]==amt
            row=book[n] if n in book else json.loads(blob(directory+f"trial/{n}.json"))
            assert row["receiver"]["enpcBaseId"]==actor
            slots[n]["tradeKeys"]=[(oid,amt)]
        if n==65948:
            assert tab["ACTOR1"]==1002274 and pcs("QuestReward")==[(100,36)] and pcs("QuestCompleted")==[(100,42)]
            assert ops["OnScene00100"][41]==("JMP",0,44,0) and "IsAcceptEvent" not in ops
            inter=json.loads(blob(directory+"scenes/65948.json"))["interactions"]
            assert sorted(r["headScene"] for r in inter if r["sequence"]==255 and r["actor"]["id"]==1002274)==[1,100]
            assert book[n]["steps"][-1]["scenes"]==[]
        if n==65913:
            assert not pcs("NpcTrade") and not items and not any(k.startswith("ITEM") for k in tab)
            assert thresholds==[4] and pcs("QuestReward")==[(5,26)]
        if n==65938:
            assert tab["ITEM0"]==2000342 and pcs("NpcTrade")==[(6,6)] and pcs("CancelNpcTrade")==[(90,48)]
            assert ops["OnScene00006"][10]==("LOADK",9,1,0) and ops["OnScene00006"][13]==("EQ",0,3,1)
            assert pcs("QuestReward")==[(90,39)] and [v[2] for v in items]==["GetQuestUI8BH"]*2
        if n in (66004,65951):
            info=ops["GetNpcTradeItemInfo"]
            keys=[(tab[v[3]],info[i+1][2]) for i,v in enumerate(info) if v[0]=="GETTABLE" and str(v[3]).startswith("ITEM")]
            index,scene=(11,1) if n==66004 else (15,21)
            assert (info[index][3],tab[info[index+3][3]])==(("SEQ_2",1002631) if n==66004 else ("SEQ_3",1002456))
            assert keys==([(2000348,3)] if n==66004 else [(2000222,1),(2000223,1),(2000224,1)])
            assert pcs("NpcTrade")==[(scene,37)] and ops[f"OnScene{scene:05d}"][42]==("EQ",0,6,1)
            assert [v[2][11:] for v in items]==(["BH"]*3 if n==66004 else ["BL","CH","CL","BH","BL","CH","BH","BL","CH"])
            slots[n]["tradeKeys"]=keys
        if n==66004:
            assert thresholds==[3,1] and ops["GetTodoArgs"][16][2]==3
            assert ops["IsAcceptEvent"][14]==("LOADK",7,3,0)
            assert fs["IsAcceptEvent"].consts[ops["IsAcceptEvent"][25][3]-256]==3
    p=HERE/"turn-in.patch"
    save(p,patch("src/Reimagined.Runs/StationTurnIn.cs",(HERE/"StationTurnIn.cs.in").read_text(encoding="utf8")))
    def setup(tree):save(tree/"sample.json",dump(dict(quests=[book[66004],book[65948]])))
    result=test(HERE,[p],setup)
    assert result["paths"]==8 and result["carry"]==0
    save(HERE/"verified.json",dump(dict(base=BASE,live=False,enabled=False,observations=slots,result=result)))
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
