from pathlib import Path
import os,sys,subprocess,json,re
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt';label=sys.argv[1];tag=label+'-corrected-quests';art=O/'out'/tag;tmp=O/'tmp/lane-events'/tag;tmp.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(O/'dotnet-home'),NUGET_PACKAGES=str(R/'work/engine_route/nuget'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',DOTNET_CLI_UI_LANGUAGE='en',MSBuildEnableWorkloadResolver='false',REIMAGINED_QUESTS_TMP=str(tmp),TEMP=str(O/'tmp'),TMP=str(O/'tmp'))
dot=R/'work/engine_route/dotnet/dotnet.exe'
cmd=[dot,'build',W/'tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj','--configfile',O/'NuGet.Config','--artifacts-path',art,'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false']
p=subprocess.run([str(x) for x in cmd],cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(tag+'-build.local.log')).write_bytes(p.stdout);assert p.returncode==0,p.stdout[-1500:]
p=subprocess.run([str(dot),str(art/'bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll')],cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(tag+'.local.log')).write_bytes(p.stdout);s=p.stdout.decode('utf-8',errors='replace');r={'name':'Quests','exit':p.returncode,'summary':[x for x in s.splitlines() if x.startswith(('FAIL ','QUEST CHECKS','  K1 walk:'))],'correction':'historical E25-C assertions separated from current front capability set'}
(O/(tag+'-result.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(r,ensure_ascii=False),flush=True)
if p.returncode:raise SystemExit(p.returncode)
pth=O/(label+'-results.json');rows=json.loads(pth.read_text(encoding='utf-8'));backup=O/(label+'-initial-results.json')
if not backup.exists():backup.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
rows=[r if x['name']=='Quests' else x for x in rows];pth.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
