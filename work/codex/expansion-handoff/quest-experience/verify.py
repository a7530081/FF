from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
import gzip
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"
sys.path.insert(0,str(WORK/"systems/solo-round2"))
from native import rows

def run(args,cwd,env=None):
    result=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode("utf8","replace")[-1800:])
    return result.stdout.decode("utf8","replace").strip()

def add(name,text):
    lines=text.splitlines()
    return f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines)

def load(p):
    return json.loads(p.read_bytes())

def main():
    base=run(["git","rev-parse","origin/main"],ROOT)
    r10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data/native_exp_cases.jsonl.gz"
    version={r["id"]:n for n in ("arr","hw","sb","shb","ew","dt") for r in load(WORK/(n+"-base")/("quest-status.json" if n=="arr" else "routes/main.json"))}
    assert len(version)==1258
    raw=rows("Quest",["ClassJobLevel[0]","QuestLevelOffset","ExpFactor","BeastTribe"],set(version))
    grow=rows("ParamGrow",["ExpToNext","ScaledQuestXP","QuestExpModifier"],set(range(1,101)))
    headers={k:hashlib.sha256((ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"/(k+".exh")).read_bytes()).hexdigest() for k in ("Quest","ParamGrow")}
    arrays={key:[grow[level][source] for level in range(1,101)] for key,source in (("ToNext","ExpToNext"),("Scaled","ScaledQuestXP"),("Modifier","QuestExpModifier"))}
    table="data/original-client/quests/quest-exp.json"
    original=json.loads(subprocess.check_output(["git","show",base+":"+table],cwd=ROOT))
    for key,field in (("ToNext","expToNext"),("Scaled","scaledQuestXp"),("Modifier","questExpModifier")):
        assert arrays[key][:60]==original[field]
    cases=[]
    profiles=defaultdict(set)
    with gzip.open(r10,"rt",encoding="utf8") as f:
        for line in f:
            c=json.loads(line)
            q=c["quest_id"]
            if q not in version:continue
            r=raw[q]
            level,offset,factor=r["ClassJobLevel[0]"],r["QuestLevelOffset"],r["ExpFactor"]
            lvl=level+offset
            assert 1<=lvl<=100 and not r["BeastTribe"]
            scaled,mod=grow[lvl]["ScaledQuestXP"],grow[lvl]["QuestExpModifier"]
            expected=factor*scaled*mod//100
            p=c["portable"]
            assert p["branches"]==["Quest level plus offset"] and p["effective_level"]==lvl and p["exp_factor"]==factor
            assert p["scaled_quest_xp"]==scaled and p["quest_exp_modifier"]==mod
            assert c["native_EXP"]==p["base_experience"]==p["experience"]==expected and c["passed"]
            assert c["table_accesses"]==[{"row":lvl,"table":"ParamGrow"}]
            player=c["current_class_level"]
            profiles[q].add((player,c["beast_rank_profile"]))
            # Reimagined.Runs' career curve is 100 * level. Round the exact rational independently.
            units=round(Fraction(expected*100*player,grow[player]["ExpToNext"]))
            cases.append(dict(q=q,v=version[q],l=level,f=factor,p=player,xp=expected,units=units))
    assert all(p=={(15,1),(60,4),(100,8)} for p in profiles.values()) and len(cases)==3*len(profiles)
    uncovered=sorted(set(version)-profiles.keys())
    assert all(raw[q]["ExpFactor"]==0 for q in uncovered)
    catalog=arrays|{"Quests":[dict(Quest=q,Level=raw[q]["ClassJobLevel[0]"],Offset=raw[q]["QuestLevelOffset"],Factor=raw[q]["ExpFactor"]) for q in sorted(profiles)]}
    prefix="proposals/fixed-quest-experience/"
    patch=HERE/"experience.patch"
    patch.write_text(add(prefix+"Quote.cs",(HERE/"Quote.cs").read_text("utf-8-sig"))+add(prefix+"native.json",json.dumps(catalog,separators=(",",":"))),encoding="utf8",newline="\n")
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        tree=Path(td)
        run(["git","init","--quiet"],tree)
        arc=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs",table],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(arc)) as z:z.extractall(tree)
        run(["git","apply","--check",patch],tree);run(["git","apply",patch],tree)
        source=json.loads(subprocess.check_output(["git","show",base+":data/original-client/quests/definitions-e25d.json"],cwd=ROOT))
        q70058,=[q for q in source["quests"] if q["questId"]==70058]
        fixture=tree/table
        quest=fixture.with_name("quest-70058.json")
        quest.write_text(json.dumps({"quests":[q70058]}),encoding="utf8")
        cs=tree/"probe";cs.mkdir()
        (cs/"Program.cs").write_bytes((HERE/"Check.cs").read_bytes())
        (cs/"Quote.cs").write_bytes((tree/prefix/"Quote.cs").read_bytes())
        (cs/"Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>',encoding="utf8")
        cfg=cs/"NuGet.Config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
        casefile=tree/"cases.json";casefile.write_text(json.dumps(cases),encoding="utf8")
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],cs,env)
        log=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/prefix/"native.json",quest,casefile],cs,env)
        result=json.loads(log.splitlines()[-1])
    report=dict(base=base,scope=len(version),questsWithCases=len(profiles),profilesPerQuest=3,
                casesByVersion=Counter(version[q] for q in profiles),zeroFactorWithoutCase=uncovered,
                zeroFactorByVersion=Counter(version[q] for q in uncovered),headers=headers,r10Sha256=hashlib.sha256(r10.read_bytes()).hexdigest(),**result)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(base,len(profiles),len(cases),result)
if __name__=="__main__":main()
