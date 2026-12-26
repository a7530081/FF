"""Offline audit of one quest. The projected row is quarantined until custody is measured."""
import copy
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
ROOT = WORK.parents[1]
BASE = "f9594ae592c39f14c1702c6b751e9c0b72fa1dd8"
Q = 67279

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded

def run(args, cwd, env=None):
    p = subprocess.run(list(map(str,args)), cwd=cwd, env=env, capture_output=True)
    if p.returncode:
        raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-2400:])
    return p.stdout

def sources():
    shared = module("maple_shared", WORK/"hw-base/optional-quests/project.py")
    audit = module("maple_bytecode", WORK/"expansion-handoff/job-item-steps/audit.py")
    raw = shared.read(ROOT/f"data/story/quests/quests/{Q}.json")
    n = shared.rows("Quest", shared.fields(), {Q})[Q]
    baseline = shared.check_and_project(Q,raw,n)
    params = {n[f"QuestParams[{i}].ScriptInstruction"]:n[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert [params[k] for k in ("ACTOR0","ITEM0","ACTOR1")]==[1012217,2001806,1011952]
    scenes = shared.read(ROOT/f"data/story/scenes/{Q}.json")
    binary = (Path("D:/Download/nj4h96")/scenes["source"]["raw"]).read_bytes()
    digest = hashlib.sha256(binary).hexdigest()
    assert digest=="48c63114f13fa27ab656d8761fd280878edb140117f942b7b5f1bd833095f736"
    fs = audit.functions(binary)
    assert fs["GetEventItems"].consts==["GetQuestId","GetQuestSequence","SEQ_FINISH","ITEM0","GetQuestUI8BH"]
    assert not any("SetQuestUI8BH" in f.consts for f in fs.values())
    methods = {s["scene"]:[step["method"] for step in s["steps"]] for s in scenes["scenes"]}
    assert methods[1][-2]=="QuestAccepted" and methods[2][2:6]==["getNpcTradeItemInfo","unpack","SetNpcTradeItem","NpcTrade"]
    assert methods[3][11:14]==["QuestReward","QuestCompleted","CancelNpcTrade"]
    slot = scenes["hooks"]["getNpcTradeItemInfo"]["steps"][0]
    assert "1=ITEM0, 2=1" in slot["args"][0]["expr"] and slot["condition"].endswith("p3 == ACTOR1")
    scoped = {}
    evidence = Path("D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data")
    for file,flag in (("quest_runtime_catalog","official_server_transition_verified"),("quest_progress_execution","official_server_progression_verified")):
        with gzip.open(evidence/(file+".jsonl.gz"),"rt",encoding="utf8") as stream:
            found=[row for line in stream if str(Q) in line and (row:=json.loads(line)).get("quest_id")==Q]
        row,=found
        assert row["name_tc"]==n["Name"] and row[flag] is False
        scoped[file]={flag:row[flag]}
    return baseline,dict(rawSha256=digest,quest=Q,r10=scoped)

def project(baseline):
    row=copy.deepcopy(baseline)
    step,=[s for s in row["steps"] if s["seq"]==255]
    assert not row["enabled"] and step["type"]=="report" and [t["enpcBaseId"] for t in step["targetEnpc"]]==[1011952]
    step["type"]="unresolved"
    row["openReasons"]+=["event-item-acquisition-unobserved","event-item-consumption-unobserved"]
    return row

def main():
    row,report=sources()
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tree=Path(folder)
        for name,entry in (("before",row),("guarded",project(row))):
            (tree/(name+".json")).write_text(json.dumps(dict(registered=False,quests=[entry]),ensure_ascii=False),encoding="utf8")
        with zipfile.ZipFile(io.BytesIO(run(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],ROOT))) as z:
            z.extractall(tree)
        probe=tree/"probe"
        probe.mkdir()
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        (probe/"Program.cs").write_bytes((HERE/"Check.cs").read_bytes())
        cfg=tree/"offline.config"
        cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        output=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/"before.json",tree/"guarded.json"],probe,env)
        report["replay"]=json.loads(output.decode("utf8").splitlines()[-1])
    report["baseline"]=BASE
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(report)

if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("--export", action="store_true", help="write a new disabled proposal in this folder")
    if cli.parse_args().export:
        row,_=sources()
        dest=HERE/"67279.candidate.json"
        with dest.open("x",encoding="utf8") as stream:
            json.dump(dict(registered=False,quests=[project(row)]),stream,ensure_ascii=False,indent=2)
            stream.write("\n")
        print(dest)
    else:
        main()


