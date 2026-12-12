"""Offline replay against the original rules and the eight TC starter chains."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/'expansion-handoff/multi-talk-flags'))
import driver
BASE="cab26b2"
def read(path):return json.loads(path.read_bytes())
def save(name,d):
    (HERE/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def collect():
    p=ROOT/driver.BOOK
    v=read(p/"playable.json")
    play={r['questId']:r for r in v["quests"]}
    plans=[]
    for job in 'GLA PGL MRD LNC ARC CNJ THM ACN'.split():
        path,=p.glob(f"class-{job}-*.json")
        rows=[r for r in read(path)["quests"] if r["level"]==1]
        assert len(rows)==4
        guild,join,follow,start=sorted([r["questId"] for r in rows],key=lambda n:len(play[n]["steps"]))
        assert v['aliases'][str(start)]==[join]
        assert play[join]["requirements"]["previous"]==[guild] and play[follow]["requirements"]["previous"]==[join]
        q=play[start]
        raw=next(r for r in rows if r["questId"]==start)
        assert raw["requirements"]["startClassVariant"]["classJobId"]==q["requirements"]["startClassJobId"]
        assert raw["rewards"]["expFactor"]==q["rewards"]["expFactor"]==400
        assert [s["type"] for s in q["steps"]]==["accept","talk","kill","report"]
        visits=[s["interactions"][0] for s in q["steps"] if s["seq"]!=2]
        issuer,mentor,receiver=[x["actorId"] for x in visits]
        assert issuer==raw["issuer"]["id"] and receiver==raw["receiver"]["id"]
        native=raw["steps"][2]
        targets=[]
        for k in q["steps"][2]["kills"]:
            todo=next(x for x in native["todos"] if x["todoIndex"]==k["todoIndex"])
            assert (todo["luaCounter"]["max"] if start==65989 and todo["qty"]==0 else todo["qty"])==k["qty"] and todo["luaCounter"]["var"]==k["counter"]
            assert any(x["bnpcBaseId"]==k["bnpcBaseId"] for x in native["kill"])
            targets.append(dict(NameId=k["bnpcNameId"],BaseId=k["bnpcBaseId"],Counter=k["counter"],Count=k["qty"],Zones=k["spawnTerritories"]))
        assert len(targets)==3 and len(set(x['Counter'] for x in targets))==3
        plans.append(dict(Job=job,Quest=start,Guild=guild,Join=join,Follow=follow,Issuer=issuer,Mentor=mentor,Receiver=receiver,
                          Scenes=[x["headScene"] for x in visits],Hunts=targets))
    return plans
def emit(x):
    if isinstance(x,dict):return 'new('+','.join(map(emit,x.values()))+')'
    if isinstance(x,list):return '['+','.join(map(emit,x))+']'
    return json.dumps(x)
def run():
    assert __debug__
    plans=collect()
    patch=driver.patch(HERE,'starter.patch','StarterClass.cs.in',['        "'+r['Job']+'"=>'+emit(r)+',' for r in plans])
    def setup(tree):
        (tree/'starter.json').write_text(json.dumps(plans),encoding='utf8')
        (tree/'src/Reimagined.Runs/StarterFixture.cs').write_bytes((HERE/'StarterFixture.cs.in').read_bytes())
        for filename in ('playable.json','quest-exp.json'):
            assert (tree/driver.BOOK/filename).read_bytes().replace(b'\r\n',b'\n')==(ROOT/driver.BOOK/filename).read_bytes().replace(b'\r\n',b'\n')
    extra=['data/jobs','data/original-client/items','data/original-client/charamake-tc.json',driver.BOOK/'quest-exp.json',driver.BOOK/'playable.json']
    result=driver.replay(HERE,BASE,[patch],setup,extra)
    assert result["paid"]==16 and result["level4"]==8
    save("verified.json",dict(base=BASE,live=False,registered=False,plans=plans,result=result))
    print(result)
if __name__=='__main__':run()
