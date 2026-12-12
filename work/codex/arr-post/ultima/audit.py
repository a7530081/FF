"""Cross-check one ARR bridge prerequisite. Read native TC sheets and parse, never execute, Lua."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
def getmod(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

battles=getmod("battle_audit",ROOT/"work/codex/arr-base/quest-battle-coverage/audit.py")
native=getmod("tc_sheets",ROOT/"work/codex/systems/gold-saucer/activities/native.py")
branch=getmod("tc_guard",ROOT/"work/codex/arr-base/12-kill-k2/native_branches.py")
from luab_decode import parse,iter_protos,decode_ins

q=battles.native("Quest",{70058})[70058]
params=battles.params(q,"QuestParams",50,"ScriptArg")
assert [params[k] for k in ("QUESTBATTLE0","INSTANCEDUNGEON0","INSTANCEDUNGEON1","ACTOR5")]==[5061,86,20082,1039201]
rows=[]
for i in range(64):
    key=f"QuestListenerParams[{i}]."
    actor=q.get(key+"Listener")
    if actor in (5010000,5020000,1039201,1006669):
        rows.append(dict(slot=i,actor=actor,spawn=q[key+"ActorSpawnSeq"],despawn=q[key+"ActorDespawnSeq"]))
assert [(r["slot"],r["actor"],r["spawn"]) for r in rows if r["actor"] in (5010000,5020000)]==[(4,5010000,2),(9,5020000,3),(14,5010000,4),(19,5020000,5),(29,5020000,7)]
assert {"slot":24,"actor":1039201,"spawn":6,"despawn":5} in rows
assert 5061 not in native.read("QuestBattle",[0])
all_instances=native.read("InstanceContent",[8,14,15])
all_cfc=native.read("ContentFinderCondition",[0,1,3,43])
content={}
for key in ("INSTANCEDUNGEON0","INSTANCEDUNGEON1","QUESTBATTLE0"):
    id_=params[key]
    cfc,first,last=all_instances[id_]
    tag,territory,back,name=all_cfc[cfc]
    assert back==id_
    content[key]=dict(instance=id_,cfc=cfc,name=name,territory=territory,tag=tag,textRange=[first,last])
assert content["QUESTBATTLE0"]==dict(instance=5061,cfc=867,name="拉哈布雷亞討伐戰",territory=1052,tag="ec044",textRange=[33700,33713])
assert native.read("TerritoryType",[0,10])[1052]==["ec044",867]
objective=native.read("InstanceContentTextData",[0])[33708][0]
assert objective=="打倒無影拉哈布雷亞"
placement=battles.native("Level",{9164247},{"Type","Object","Territory","X","Y","Z"})[9164247]
assert (placement["Type"],placement["Object"],placement["Territory"])==(8,1039201,1053)

scene=json.loads((ROOT/"data/story/scenes/70058.json").read_bytes())
raw=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).read_bytes()
digest=hashlib.sha256(raw).hexdigest()
assert digest=="43d6987267abf40df72ca4f3db85ed5c0beebe8a6ece707b5f8b775ce9834866"
protos={f.path:f for f in iter_protos(parse(raw))}
def attached(parent,child,key):
    f=protos[parent]
    decoded=[decode_ins(w) for w in f.code]
    return any(a[0]=="CLOSURE" and a[2]==child and b[0]=="SETTABLE" and b[3]==a[1] and b[2]>=256 and f.consts[b[2]-256]==key for a,b in zip(decoded,decoded[1:]))
assert attached("0.1",5,"IsAcceptDirectorResult") and attached("0.1",1,"IsAcceptEvent")
assert attached("0.0",24,"OnScene00024")
prompt=protos["0.0.24"]
assert {"GetClassLevel","YesNoQuestBattle","QUESTBATTLE0","CancelEventScene",50}.issubset(prompt.consts)
assert [decode_ins(w) for w in prompt.code[14:18]]==[("SELF",5,0,262),("GETTABLE",7,0,263),("LOADBOOL",8,1,0),("CALL",5,4,2)]
event=protos["0.1.1"]
assert event.consts[decode_ins(event.code[215])[3]-256]=="SEQ_6"
branch.check_block(event,218,"ACTOR5","AL",1,1)
fn=protos["0.1.5"]
ops=[decode_ins(w) for w in fn.code]
assert (fn.consts[11],fn.consts[5],fn.consts[12])==("SEQ_6","DIRECTOR_RESULT_ID_INSTANCE_CONTENT","QUESTBATTLE0")
assert ops[50:65]==[("GETTABLE",8,0,267),("EQ",0,6,8),("JMP",0,10,0),("VARARG",8,2,0),("LOADK",9,4,0),("GETTABLE",10,0,261),("EQ",0,3,10),("JMP",0,5,0),("GETTABLE",10,0,268),("EQ",0,8,10),("JMP",0,2,0),("LOADBOOL",10,1,0),("RETURN",10,2,0),("LOADBOOL",8,0,0),("RETURN",8,2,0)]

with TemporaryDirectory(dir=HERE) as td:
    subprocess.run(["git","init","-q"],cwd=td,check=True)
    subprocess.run(["git","apply",str(HERE/"rules.patch")],cwd=td,check=True)
    rules=getmod("ultima",Path(td)/"ultima.py")
    accepted=[]
    for enabled in (False,True):
        for seq in (2,3,4,5,6,7,255):
            for kind in ("DIRECTOR_RESULT_ID_INSTANCE_CONTENT","unresolved"):
                for cid in (86,20082,5061,867,5010000,5020000):
                    if rules.result_matches(enabled=enabled,quest=70058,sequence=seq,director_kind=kind,content=cid):
                        accepted.append([enabled,seq,kind,cid])
    assert accepted==[[True,6,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",5061]]
    for seq in (5,6,7):
        for bit in (False,True):
            for n in (0,1,2):
                value=rules.accepts_actor5(enabled=True,quest=70058,sequence=seq,actor=1039201,ui8al=n,bit1=bit)
                assert value==(seq==6 and n==0 and not bit)
print(json.dumps(dict(content=content,level=placement,listeners=rows,objective=objective,
                      bytecodeSha256=digest,accepted=accepted),ensure_ascii=False,indent=2))
