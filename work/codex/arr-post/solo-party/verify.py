"""Apply both proposals in a private tree, compile the main duty classes and replay admission."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,sys,subprocess,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"work/codex/systems/solo-round2"))
from native import rows
def run(cmd,cwd,env=None):
    p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(p.stdout.decode("utf8","replace")[-2500:])
    return p.stdout.decode("utf8").strip()
base=run(["git","rev-parse","origin/main"],ROOT)
assert rows("ContentFinderCondition",["Content","TerritoryType","ContentMemberType"],{867})[867]=={"Content":5061,"TerritoryType":1052,"ContentMemberType":1}
assert rows("InstanceContent",["ContentFinderCondition"],{5061})[5061]=={"ContentFinderCondition":867}
assert rows("ContentMemberType",["MembersPerParty","PartyCount"],{1})[1]=={"MembersPerParty":1,"PartyCount":1}
with TemporaryDirectory(dir=HERE) as wd:
    td=Path(wd)
    run(["git","init","-q"],td)
    for p in (HERE.parent/"duty-867/cfc-867.patch",HERE/"solo-party.patch"):
        run(["git","apply",p],td)
    folder=td/"work/codex/arr-post/duty-867/proposal"
    raw=(folder/"cfc-867.json").read_bytes()
    assert json.loads(raw)["duty"]["totalPlayers"]==1
    (folder/"index.json").write_text('{"duties":[{"file":"cfc-867.json"}]}',encoding="utf8")
    src=td/"src/Reimagined.Runs"
    tracked="src/Reimagined.Runs/ClientDuties.cs"
    (src/"ClientDuties.cs").write_bytes(subprocess.check_output(["git","show",base+":"+tracked],cwd=ROOT))
    (src/"Program.cs").write_bytes((HERE/"Checks.cs").read_bytes())
    (src/"Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>',encoding="utf8")
    config=src/"NuGet.Config"
    config.write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding="utf8")
    sdk=ROOT/"work/engine_route/dotnet/dotnet.exe"
    env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(td/"cli"),NUGET_PACKAGES=str(td/"nuget"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    run([sdk,"restore","--configfile",config,"--disable-build-servers"],src,env)
    output=run([sdk,"run","--project",src/"Probe.csproj","--no-restore","--disable-build-servers","-p:UseSharedCompilation=false","--",folder],src,env)
    print(json.dumps(dict(base=base,definitionSha256=hashlib.sha256(raw).hexdigest(),loaderBlob=run(["git","rev-parse",base+":"+tracked],ROOT),result=output),indent=2))
