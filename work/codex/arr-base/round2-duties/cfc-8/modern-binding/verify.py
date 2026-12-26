"""Run on private data copies, using the isolated task-24 .NET source and existing collision fixture."""
import json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
area=here.parents[1]
repo=area.parents[3]
src=area/'local/tree'
temp=Path(tempfile.mkdtemp(prefix='cfc8-',dir=area/'local'))
def run(*args,env=None):
    return subprocess.check_output(list(map(str,args)),cwd=temp,env=env)
def place(path,base):
    dst=temp/path
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(base,dst)
place('data/original-client/spawns/encounters/1041.json',src/'data/original-client/spawns/encounters/1041.json')
dp='data/original-client/duties/'
place(dp+'cfc-8.json',area/'local/rebuilt/cfc-8.json')
place(dp+'result-contracts/8.json',here.parent/'result.json')
run('git','init','-q')
for opt in [['--check'],[]]:
    run('git','apply','--ignore-space-change',*opt,here/'cfc8-modern-binding.patch')
(temp/(dp+'index.json')).write_text('{"duties":[{"file":"cfc-8.json"}]}')
record,=[r for r in json.loads((src/'data/original-client/quests/definitions-e25d.json').read_bytes())['quests'] if r['questId']==66368]
(temp/'native-quest.json').write_text(json.dumps(dict(quests=[record],aliases={})),encoding='utf8')
place('DutyFinalBindings.cs',area/'final-binding/DutyFinalBindings.cs')
place('Program.cs',here/'Program.cs')
projrefs=''.join(f'<ProjectReference Include="{src}/src/Reimagined.{n}/Reimagined.{n}.csproj" />' for n in ['Server','Runs'])
(temp/'Probe.csproj').write_text(f'<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup>{projrefs}</ItemGroup></Project>')
cfg=temp/'NuGet.Config'
cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
sdk=repo/'work/engine_route/dotnet/dotnet.exe'
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(temp/'cli'),NUGET_PACKAGES=str(temp/'pkg'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
run(sdk,'restore','Probe.csproj','--configfile',cfg,'--disable-build-servers',env=env)
result=json.loads(run(sdk,'run','--project','Probe.csproj','--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',src,temp,env=env).decode().splitlines()[-1])
(here/'replay.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print(result)
