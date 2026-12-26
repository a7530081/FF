from pathlib import Path
import os,subprocess,json,time,shutil
R=Path(__file__).resolve().parents[3];O=Path(__file__).resolve().parent;W=O/'wt'
for rel in ['work/e25c/out/playable-before-e25c.json','work/e24/quest-tools/out/playable.installed-before-e24.json']:
 src=R/rel
 if src.is_file():dst=W/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
(O/'NuGet.Config').write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding='utf-8')
def check(label):
 env=os.environ.copy();env.update({"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", 'DOTNET_CLI_HOME':str(O/'dotnet-home'),'NUGET_PACKAGES':str(R/'work/engine_route/nuget'),'DOTNET_SKIP_FIRST_TIME_EXPERIENCE':'1','DOTNET_CLI_TELEMETRY_OPTOUT':'1','MSBUILDDISABLENODEREUSE':'1','REIMAGINED_QUESTS_TMP':str(O/'tmp/lane-events'/label)})
 dot=str(R/'work/engine_route/dotnet/dotnet.exe');out=O/'out'/label;out.mkdir(parents=True,exist_ok=True)
 cmd=[dot,'build',str(W/'tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj'),'--configfile',str(O/'NuGet.Config'),'--artifacts-path',str(out),'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false']
 start=time.monotonic();p=subprocess.run(cmd,cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(label+'-build.local.log')).write_bytes(p.stdout)
 result={'build_exit':p.returncode,'seconds':round(time.monotonic()-start,2)}
 if not p.returncode:
  p=subprocess.run([dot,str(out/'bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll')],cwd=W,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(O/(label+'-checks.local.log')).write_bytes(p.stdout);result['checks_exit']=p.returncode;result['summary']=[x for x in p.stdout.decode(errors='replace').splitlines() if x.startswith(('QUEST CHECKS','FAIL '))]
 (O/(label+'-result.json')).write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))
if __name__=='__main__':check(__import__('sys').argv[1])
