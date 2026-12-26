"""Rebuild the data-only preview, apply its proposal, and compare the independent recorded outputs."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,hashlib,importlib.util,io,json,os,shutil,subprocess,zipfile
from audit import HERE,ROOT,WORK,audit,read

BASE="870d82a51661b860d715dbdb10ec96b18753f7b2"
spec=importlib.util.spec_from_file_location("prior_exp",HERE.parent/"quest-experience/verify.py")
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
def dump(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,separators=(",",":"))+"\n","utf8",newline="\n")
def main(export=None):
    if export:
        export=Path(export).resolve()
        if not export.is_relative_to(HERE) or export.suffix!=".json" or export.exists():raise ValueError("choose a new JSON path under this folder")
    data,cases,meta=audit()
    # Match the originally verified native level curve for every level and all old fixed identity rows.
    doc=(HERE.parent/"quest-experience/experience.patch").read_text("utf8")
    catalog,=[json.loads(s[1:]) for s in doc.splitlines() if s.startswith('+{"ToNext":')]
    qs={q["Id"]:q for q in data["Quests"]}
    assert all(catalog[a]==data[b] for a,b in [("ToNext","Next"),("Scaled","Scaled"),("Modifier","Mod")])
    for r in catalog["Quests"]:
        assert [qs[r["Quest"]][k] for k in ("Level","Offset","Factor")]==[r[k] for k in ("Level","Offset","Factor")]
    source="proposals/full-named-experience/NamedPreview.cs"
    patch=HERE/"experience.patch"
    patch.write_text(old.add(source,(HERE/"NamedPreview.cs").read_text("utf-8-sig")),encoding="utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as td:
        tree=Path(td);old.run(["git","init","--quiet"],tree)
        arc=subprocess.check_output(["git","archive","--format=zip",BASE,"src/Reimagined.Runs"],cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(arc)) as z:z.extractall(tree)
        old.run(["git","apply",patch],tree)
        native=tree/"native.json";dump(native,data);dump(tree/"cases.json",cases)
        probe=tree/"probe";probe.mkdir();shutil.copy(HERE/"Check.cs",probe/"Program.cs");shutil.copy(tree/source,probe/"NamedPreview.cs")
        cfg=tree/"offline.config";cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        proj=probe/"Check.csproj";proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        sdk=ROOT/"work/engine_route/dotnet/dotnet.exe";env=os.environ|dict(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=td,NUGET_PACKAGES=str(tree/"nuget"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1")
        old.run([sdk,"restore","--configfile",cfg,"--disable-build-servers"],probe,env)
        result=json.loads(old.run([sdk,"run","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",native,tree/"cases.json"],probe,env).splitlines()[-1])
        digest=hashlib.sha256(native.read_bytes()).hexdigest()
        if export:
            with export.open("xb") as f:f.write(native.read_bytes())
    family=Counter(" + ".join(c["Branches"]) for c in cases)
    report=dict(base=BASE,**result,**meta,previousFixedQuests=len(catalog["Quests"]),branchProfiles=family,
                versions={i:dict(named=sum(q["Version"]==i for q in qs.values()),withCase=sum(q["Version"]==i and q["Factor"]!=0 for q in qs.values())) for i in range(6)},
                sample=[r for r in cases if r["Id"] in (70058,67105,67707,68879)],datasetSha256=digest)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n","utf8")
    print(result)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--export");main(p.parse_args().export)
