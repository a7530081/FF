"""Rebuild and replay a disabled data proposal entirely inside this folder."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import io
import json
import os
import subprocess
import zipfile
from audit import HERE, HANDOFF, ROOT, audit, definition, module, read, write

def run(args,cwd,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-2200:])
    return p.stdout.decode("utf8").strip()

def add(name,source):
    lines=source.splitlines()
    return (f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"
            +"".join("+"+line+"\n" for line in lines))

def main():
    facts,unbound=audit()
    assert read(HERE/"evidence.json")==dict(stages=list(facts.values()),unbound=unbound)
    base=run(["git","rev-parse","870d82a"],ROOT)
    profile={q:{k:r[k] for k in ("sequence","family","content","scene","originalType","targets")} for q,r in facts.items()}
    local="proposals/job-battle-steps/"
    patch=HERE/"job-battle.patch"
    patch.write_text(add(local+"rule.py",(HERE/"rule.py").read_text("utf8"))+add(local+"bindings.json",json.dumps(profile,indent=1)),encoding="utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as temp:
        tree=Path(temp)
        run(["git","init","--quiet"],tree)
        run(["git","apply","--check",patch],tree)
        run(["git","apply",patch],tree)
        rule=module(tree/local/"rule.py","replay_job_battle")
        bindings={int(k):v for k,v in read(tree/local/"bindings.json").items()}
        doc=definition()
        assert rule.protect(doc,bindings) is doc
        guarded=rule.protect(doc,bindings,enabled=True)
        assert rule.protect(guarded,bindings,enabled=True)==guarded
        for q,b in bindings.items():
            s=b["sequence"];scene=b["scene"];family=b["family"];c=b["content"]
            assert rule.entry(bindings,q,s,scene,True) is None
            for bad in [(q,s,scene,False),(q,s,scene,None),(q,s,-1,True),(q,-1,scene,True),(-1,s,scene,True)]:
                assert rule.entry(bindings,*bad,enabled=True) is None
            prefix=rule.entry(bindings,q,s,scene,True,enabled=True)
            assert prefix==(q,s,family,c)
            active=(*prefix,"session-A")
            args=(bindings,q,s,active,active,family,c)
            assert not rule.recognize(*args)
            assert rule.recognize(*args,enabled=True)
            assert rule.recognize(*args,enabled=True)
            for a in [(q,s,active,(*prefix,"other"),family,c),(q,s,None,None,family,c),(q,s,active,active,"wrong",c),(q,-1,active,active,family,c)]:
                assert not rule.recognize(bindings,*a,enabled=True)
            uses_arg=facts[q]["resultReadsContent"]
            assert rule.recognize(bindings,q,s,active,active,family,None,enabled=True) is (not uses_arg)
            assert rule.recognize(bindings,q,s,active,active,family,c+1,enabled=True) is (not uses_arg)
        input_rows={q:dict(sequence=b["sequence"],actor=next(iter(b["targets"]),-2),level=0,originalType=b["originalType"]) for q,b in bindings.items()}
        write(tree/"rows.json",input_rows);write(tree/"before.json",doc);write(tree/"after.json",guarded)
        archive=subprocess.check_output(["git","archive","--format=zip",base,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(tree)
        probe=tree/"probe";probe.mkdir()
        check=HANDOFF/"solo-entry-progress/Checks.cs"
        (probe/"probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/><Compile Include="'+check.as_posix()+'" Link="Program.cs"/></ItemGroup></Project>',encoding="utf8")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
        env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(tree/"cli"),NUGET_PACKAGES=str(tree/"packages"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        result=run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree/"before.json",tree/"after.json",tree/"rows.json"],probe,env)
        observations=json.loads(result.splitlines()[-1])
    before=sum(r["beforeSequence"]!=r["seq"] for r in observations)
    after=sum(r["guardedSequence"]!=r["seq"] for r in observations)
    assert (len(observations),before,after)==(47,28,0)
    write(HERE/"verified.json",dict(base=base,chainQuests=153,chains=12,priorUnresolved=305,newStageEntryAndResultOnly=19,
                originalTalk=before,guardedTalkAdvanced=after,unmappedInstances=unbound,liveVictoriesVerified=0,
                jobs=Counter(x["job"] for x in facts.values()),observations=observations))
    print(before,after,len(observations))
if __name__=="__main__":main()
