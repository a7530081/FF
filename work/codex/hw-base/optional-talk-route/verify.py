"""Audit 38 candidate records; exercise the installed rules only on a synthetic 67747 character."""
import ast
from collections import Counter,defaultdict
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import zipfile

HERE=Path(__file__).resolve().parent
HW=HERE.parent
WORK=HW.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HW/"optional-quests"))
import project as core
basecheck=core.module("optional_offline",HW/"optional-quests/verify.py")
sys.path.insert(0,str(HW/"optional-objectives"))
native=core.module("native_callback_audit",HW/"optional-objectives/audit.py")
BASE="f9594ae592c39f14c1702c6b751e9c0b72fa1dd8"
ROOT=core.ROOT
run=basecheck.run

def source(doc):
    subset=[q for q in doc["quests"] if len(q["steps"])==2]
    assert len(subset)==38
    rows={q["questId"]:q for q in subset}
    rows[67748]=next(q for q in doc["quests"] if q["questId"]==67748)
    paths=native.SCHEMA.parents[3]/"modules/quests/data"
    binds=defaultdict(list)
    for b in native.records(paths/"quest_script_bindings.jsonl.gz"):
        if b["kind"]=="quest" and b["quest_id"] in rows:binds[b["quest_id"]].append(b)
    hashes={b["raw_sha256"] for values in binds.values() for b in values}
    callbacks=defaultdict(dict)
    for r in native.records(paths/"quest_callback_contracts.jsonl.gz"):
        if r["raw_sha256"] in hashes:callbacks[r["raw_sha256"]][r["member"]]=r
    evidence={}
    for id_,q in rows.items():
        rawdoc=core.read(ROOT/f"data/story/quests/quests/{id_}.json")
        scene=core.read(ROOT/f"data/story/scenes/{id_}.json")
        fpath=(ROOT.parent/"nj4h96"/scene["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in fpath.parents
        raw=fpath.read_bytes();digest=sha256(raw).hexdigest()
        binding,=[b for b in binds[id_] if b["raw_sha256"]==digest and Path(b["logical_path"]).stem.lower()==q["nativeId"].lower()]
        funcs={p.path:p for p in native.iter_protos(native.parse(raw))}
        method_calls={};proofs={}
        for name in [x["handler"] for x in scene["scenes"]]+list(scene["hooks"]):
            present=native.registered(funcs,name)
            if not present:continue
            f,=present
            r=callbacks[digest][name];ops=list(map(native.decode_ins,f.code))
            assert (r["function_prototype_path"],r["instruction_bytes_sha256"])==(f.path.replace(".","/"),sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest())
            calls=[(pc,f.consts[c-256]) for pc,(op,a,b,c) in enumerate(ops) if op=="SELF" and c>=256]
            method_calls[name]=calls
            if name in ("OnScene00000","OnScene00001","OnScene00002","OnScene00003","IsQualified","IsAcceptEvent","GetEventItems","getNpcTradeItemInfo"):
                relevant=[c for c in calls if c[1] in ("QuestOffer","QuestAccepted","QuestReward","QuestCompleted","NpcTrade","SetNpcTradeItem","GetNumOfItems")]
                proofs[name]=dict(proto=f.path,ops=len(ops),calls=relevant)
        seen={v for vals in method_calls.values() for _,v in vals}
        hooks=set(scene["hooks"])
        req=q["requirements"]
        entry=dict(id=id_,name=q["name"],level=q["level"],allowedCategory=req["categoryName"],previous=req["previous"],join=req["previousJoin"],
                   locks=req["questLock"],acceptChecks=req["acceptChecks"],startClass=req["startClassJobId"],additionalClass=req["classJobCategory1"],
                   classJobRequired=req["classJobRequired"],grandCompany=req["grandCompany"],nativeQualificationCallback="IsQualified" in hooks,
                   nativeItemMethods=sorted(k for k in seen|hooks if any(n in k for n in ("NumOfItems","NpcTrade","EventItems","ListenItems"))),
                   battleDeclarations=rawdoc["content"]["questBattles"],instanceDeclarations=rawdoc["content"]["instanceContent"],
                   playsCutScene="PlayCutScene" in seen,endpoints={k:dict(id=rawdoc[k]["id"],kind=rawdoc[k]["kind"],name=rawdoc[k]["name"],
                       level=(rawdoc[k].get("placement") or {}).get("levelId")) for k in ("issuer","target")},
                   rawSHA256=digest,script=binding["logical_path"],steps=[(s["seq"],s["type"]) for s in q["steps"]])
        if id_ in (67279,67747,67748):
            entry["proofs"]=proofs
            entry["hooks"]=sorted(hooks)
            entry["todos"]=[(t["completesSeq"],t.get("text"),t["levels"]) for t in rawdoc["objectives"]["todos"]]
            entry["sceneDispatch"]=[(sc["scene"],[(s["method"],s.get("condition"),s.get("args")) for s in sc["steps"] if s["method"] in ("NpcTrade","SetNpcTradeItem","QuestOffer","QuestAccepted","QuestReward","QuestCompleted")]) for sc in scene["scenes"]]
        if id_==67747:
            assert req["previous"]==[67205] and req["categoryId"]==107 and q["level"]==60
            assert core.rows("ClassJobCategory",["PLD","GLA"],{107})[107]=={"PLD":True,"GLA":False}
            assert q["rewards"]["gil"]==1071 and not q["rewards"]["items"] and not q["rewards"]["optionalItems"]
            assert not entry["nativeItemMethods"] and not entry["nativeQualificationCallback"] and not entry["battleDeclarations"] and not entry["instanceDeclarations"]
            assert ("ret#56" in [s.get("condition") for sc in scene["scenes"] for s in sc["steps"] if s["method"]=="QuestCompleted"])
            f,=native.registered(funcs,"OnScene00002");ops=list(map(native.decode_ins,f.code))
            assert ops[230][0]=="SELF" and f.consts[ops[230][3]-256]=="QuestReward" and ops[236][0]=="SELF" and f.consts[ops[236][3]-256]=="QuestCompleted"
            assert ops[233][:3]==("CALL",5,4) and ops[234][0]=="TEST" and ops[234][1]==5 and ops[235][0]=="JMP" and 236+ops[235][2]>236
        if id_==67279:
            assert scene["defines"]["ITEM0"]["value"]==2001806 and "NpcTrade" in seen
            table=scene["hooks"]["getNpcTradeItemInfo"]["steps"][0]
            assert "1=ITEM0, 2=1" in str(table["args"]) and "SEQ_FINISH" in table["condition"] and "ACTOR1" in table["condition"]
            entry["trade"]=dict(eventItem=2001806,qty=1,receiver=1011952)
        evidence[id_]=entry
    return evidence

def availability(q,observed):
    # Invoke only the unchanged installed availability predicate (no UI or packet modules imported).
    code=run(["git","show",BASE+":work/original-client-run/event_flow.py"],ROOT).decode("utf-8-sig")
    treeAst=ast.parse(code)
    nodes=[n for n in treeAst.body if (isinstance(n,ast.FunctionDef) and n.name in {"unsupported_capabilities","_available"}) or
           (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SUPPORTED_CAPABILITIES" for t in n.targets))]
    assert len(nodes)==3
    env={"os":os};exec(compile(ast.Module(nodes,type_ignores=[]),"event_flow.py","exec"),env)
    plans=SimpleNamespace(get=lambda id_:q,aliases={},step=lambda id_,seq:next(v for v in q["steps"] if v["seq"]==seq))
    mirror=SimpleNamespace(level=60,active={},completed={67205})
    assert not env["_available"](plans,mirror,67747)
    methods=[n for klass in treeAst.body if isinstance(klass,ast.ClassDef) for n in klass.body if isinstance(n,ast.FunctionDef) and n.name in {"_route_Quest","_on_return"}]
    assert len(methods)==2
    exec(compile(ast.Module(methods,type_ignores=[]),"event_flow.py","exec"),env)
    calls=[]
    model=SimpleNamespace(plans=plans,mirror=mirror,scene_docs=None,_finish=lambda s,step:None,_play_next=lambda s,step:None,
                          _rules=lambda s,step,payload:calls.append(payload))
    step=SimpleNamespace(notes=[])
    session=SimpleNamespace(handler=67747,kind="Quest",ctx={"base":1013713},scenes=[])
    env["_route_Quest"](model,session,step)
    assert "not available" in step.notes[-1] and not calls
    # The fixture sends the actual snapshot taken after ordinary RunService.QuestAccept.
    logged,=observed["Active"]
    assert observed["Completed"]==[67205] and logged["Quest"]==67747
    mirror.active={logged["Quest"]:{"seq":logged["Seq"]}}
    session.ctx={"base":1016135}
    env["_route_Quest"](model,session,step)
    assert "has no mapped scene" in step.notes[-1] and not calls
    # Separate observations of how the existing return handler decodes a confirmed or declined reward.
    env["_on_return"](model,session,step,{"scene":2,"reward":True},[0])
    assert not calls
    env["_on_return"](model,session,step,{"scene":2,"reward":True},[1,0])
    assert calls==[{"type":"quest-op","op":"complete","questId":67747,"npc":1016135,"choice":0}]
    return dict(blockedCapabilities=sorted(env["unsupported_capabilities"](q)),notes=step.notes,
                confirmedConditionalRequest=calls[0],declineSentRequest=False)

def candidate_table(evidence):
    lines=["# 蒼天 38 個兩階段候選","","每列以 Quest 原生列、具名任務腳本與 R10 腳本雜湊核實。資格欄先列等級和職業類別，其後列明額外檢查。物品欄只反映已登錄方法中的查詢或交付，空白不代表排除伺服器端隱藏條件。此次僅 67747 經正式規則重播。","","| 任務 | 前置 | 等級／職業與額外檢查 | 物品查核 | 接取 → 回報端點 |","|---|---|---|---|---|"]
    for q,v in sorted(evidence.items(),key=lambda row:int(row[0])):
        if int(q)==67748:continue
        ids="、".join(map(str,v["previous"])) or "無"
        conditions=[v["allowedCategory"]]
        if v["nativeQualificationCallback"]:conditions.append("IsQualified")
        for key in ("locks","acceptChecks","additionalClass","classJobRequired","grandCompany","startClass"):
            if v[key]:conditions.append(key+"="+str(v[key]))
        actors=[f"{x['kind']} {x['id']}" for x in (v["endpoints"]["issuer"],v["endpoints"]["target"])]
        lines.append(f"| {q} {v['name']} | {ids} | {v['level']} {'；'.join(conditions)} | {'、'.join(v['nativeItemMethods']) or '未見'} | {' → '.join(actors)} |")
    (HERE/"candidates.md").write_text("\n".join(lines)+"\n",encoding="utf8")

def main():
    doc,_,_=core.build()
    e=source(doc)
    pair=[q for q in doc["quests"] if q["questId"] in (67747,67748)]
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        files=["src/Reimagined.Runs","data/jobs","data/original-client/quests/quest-exp.json","data/original-client/items","data/original-client/charamake-tc.json"]
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,*files],ROOT))) as z:z.extractall(tree)
        manifest=tree/"data/original-client/quests/fixture.json";core.write(manifest,dict(registered=False,quests=pair))
        shutil.copyfile(HERE/"Fixture.cs",tree/"src/Reimagined.Runs/Fixture.cs")
        probe=tree/"probe";probe.mkdir();shutil.copyfile(HERE/"Check.cs",probe/"Program.cs")
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        out=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree,manifest,sys.executable,HERE/"check_front.py"],probe,env)
        result=json.loads(out.decode().splitlines()[-1])
        denied=core.read(tree/"front.json")
    stats=Counter(",".join(t for _,t in v["steps"]) for q,v in e.items() if q!=67748)
    report=dict(base=BASE,twoStages=dict(stats),prioritized=67279,selected=67747,successor=67748,frontBlocked=denied,rulesReplay=result)
    for n,obj in [("verified.json",report),("sources.json",e)]:
        (HERE/n).write_text(json.dumps(obj,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    candidate_table(e)
    print(report)
if __name__=="__main__":main()
