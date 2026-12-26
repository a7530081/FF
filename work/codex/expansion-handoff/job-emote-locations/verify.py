import json,os,subprocess,shutil,io,zipfile
from tempfile import TemporaryDirectory
from audit import HERE,HAND,ROOT,build,read,item,battle

def render(d):
    cases=[]
    for s in d["eligible"]:
        for n in s["nodes"]:
            b=n["predicate"]
            if not b or not n["listener"] or not n["slots"] or len(n["placements"])!=1:continue
            level,zone=n["placements"][0]
            cases.append([s["quest"],s["seq"],n["target"],zone,level,s.get("emote",0),b["threshold"],b["bit"]])
    assert len(cases)==21
    lines=["            [(%d,%d,%d)] = new(%d,%d,%d,%d,%d),"%tuple(r) for r in cases]
    src=(HERE/"template.cs.txt").read_text("utf-8-sig").replace("ROWS","\n".join(lines))
    return item.add("src/Reimagined.Runs/JobLocationGate.cs",src),cases

def run(args,tree,env=None):
    p=subprocess.run(list(map(str,args)),cwd=tree,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode("utf8","replace")[-2500:])
    return p.stdout.decode("utf8").strip()

def main():
    data=build()
    assert json.loads(json.dumps(data))==read(HERE/"evidence.json")
    patch,cases=render(data)
    (HERE/"locations.patch").write_text(patch,"utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as td:
        tree=HERE/td
        zipdata=subprocess.check_output(["git","archive","--format=zip",item.BASE,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(zipdata)) as z:z.extractall(tree)
        run(["git","init","--quiet"],tree);run(["git","apply",HERE/"locations.patch"],tree)
        run(["git","apply",HAND/"job-quests/job-quests.patch"],tree)
        (tree/"cases.json").write_text(json.dumps(cases),"utf8")
        probe=tree/"probe";probe.mkdir()
        shutil.copy(HERE/"Check.cs",probe/"Program.cs")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        proj=probe/"Check.csproj";proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe";env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=td,NUGET_PACKAGES=str(tree/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1")
        run([sdk,"restore",proj,"--configfile",cfg,"--disable-build-servers","-p:NuGetAudit=false"],tree,env)
        result=run([sdk,"run","--project",proj,"--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",tree],tree,env)
        (HERE/"verified.json").write_text(json.dumps(dict(base=item.BASE,**json.loads(result)),ensure_ascii=False,indent=1)+"\n","utf8")
        print(result)
if __name__=="__main__":main()
