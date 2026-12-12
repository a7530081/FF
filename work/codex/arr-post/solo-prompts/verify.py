"""Disassemble three ARR scenes, validate control flow and replay the isolated decision table."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path[:0]=[str(ROOT/"tools/story"),str(ROOT/"work/codex/systems/solo-round2")]
from luab_decode import decode_ins,iter_protos,parse
from native import rows
scenes={70057:(7,5060,49),70058:(24,5061,50),70127:(2,5063,50)}
instance=rows("InstanceContent",["ContentFinderCondition"],{v[1] for v in scenes.values()})
cfc=rows("ContentFinderCondition",["Content","TerritoryType","Name"],{v["ContentFinderCondition"] for v in instance.values()})
sys.path.insert(0,str(ROOT/"work/codex/sb-base/tools"))
from routes import scan
native_quests={q:v for q,v in scan("Quest",[1]+list(range(50,150))) if q in scenes}
def get_rule(tree):
    subprocess.run(["git","init","-q"],cwd=tree,check=True)
    subprocess.run(["git","apply",str(HERE/"prompt.patch")],cwd=tree,check=True)
    spec=importlib.util.spec_from_file_location("solo_prompt",tree/"solo_prompt.py")
    mod=importlib.util.module_from_spec(spec);sys.modules["solo_prompt"]=mod;spec.loader.exec_module(mod)
    return mod
result=[]
with TemporaryDirectory(dir=HERE) as temp:
    api=get_rule(Path(temp))
    for q,(scene,content,level) in scenes.items():
        d=json.loads((ROOT/f"data/story/scenes/{q}.json").read_bytes())
        values=native_quests[q]
        assert values[0]==d["nativeId"] and dict(zip(values[1:51],values[51:]))["QUESTBATTLE0"]==content
        assert d["defines"]["QUESTBATTLE0"]["value"]==content
        f=cfc[instance[content]["ContentFinderCondition"]];assert f["Content"]==content
        raw=(ROOT.parent/"nj4h96"/d["source"]["raw"]).read_bytes()
        protos={p.path:p for p in iter_protos(parse(raw))}
        par=protos["0.0"];parent=list(map(decode_ins,par.code))
        idx,= [a[2] for a,b in zip(parent,parent[1:]) if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[3]==a[1] and b[2]>=256 and par.consts[b[2]-256]==f"OnScene{scene:05d}"]
        fn=protos[f"0.0.{idx}"];ops=list(map(decode_ins,fn.code))
        def const(key):
            return 256+next(i for i,x in enumerate(fn.consts) if type(x)==type(key) and x==key)
        get=ops.index(("SELF",3,1,const("GetClassJob")))
        expected=[("SELF",3,1,const("GetClassJob")),("CALL",3,2,2),("LOADK",4,const(level)-256,0),
           ("SELF",5,1,const("GetClassLevel")),("MOVE",7,3,0),("CALL",5,3,2),("LT",0,5,4),("JMP",0,6,0),
           ("SELF",5,0,const("SystemTalk")),("GETTABLE",7,0,const(api.PROMPTS[q].level_text)),("LOADBOOL",8,1,0),
           ("CALL",5,4,1),("SELF",5,0,const("CancelEventScene")),("CALL",5,2,1)]
        assert ops[get:get+len(expected)]==expected
        prompt=ops.index(("SELF",5,0,const("YesNoQuestBattle")))
        assert ops[prompt:]==[("SELF",5,0,const("YesNoQuestBattle")),("GETTABLE",7,0,const("QUESTBATTLE0")),
             ("LOADBOOL",8,1,0),("CALL",5,4,2),("EQ",0,5,const(False)),("JMP",0,2,0),
             ("SELF",6,0,const("CancelEventScene")),("CALL",6,2,1),("RETURN",0,1,0)]
        before=[fn.consts[c-256] for op,a,b,c in ops[:prompt] if op=="SELF" and c>=256]
        assert api.decide(q,scene,content,level)==()
        assert api.decide(q,scene+1,content,level,enabled=True)==()
        assert api.decide(q,scene,content+1,level,enabled=True)==()
        ask=api.decide(q,scene,content,level,enabled=True)
        no=api.decide(q,scene,content,level,False,enabled=True)
        yes=api.decide(q,scene,content,level,True,enabled=True)
        low=api.decide(q,scene,content,level-1,True,enabled=True)
        assert ask==(("YesNoQuestBattle",content,True),) and no==(("CancelEventScene",),)
        assert yes==(("ReturnFromScene",),) and low==( ("SystemTalk",api.PROMPTS[q].level_text,True),("CancelEventScene",))
        result.append(dict(quest=q,scene=scene,content=content,cfc=instance[content]["ContentFinderCondition"],
            zone=f["TerritoryType"],name=f["Name"],minLevel=level,bytecodeSha256=hashlib.sha256(raw).hexdigest(),
            proto=fn.path,nativePcs=dict(level=get+6,prompt=prompt,negativeCancel=prompt+6,positiveReturn=prompt+8),
            priorCalls=before,replay=dict(prompt=ask,no=no,yes=yes,belowMin=low)))
print(json.dumps(result,ensure_ascii=False,indent=2))
