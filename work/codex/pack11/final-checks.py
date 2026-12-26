from pathlib import Path
import subprocess,sys,json,hashlib,os
O=Path('work/codex/pack11').resolve();P=O/'proposed';R=O.parents[2]
p=P/'src/Reimagined.Combat/JobResources.cs';s=p.read_text(encoding='utf-8').replace('            if (maximum <= 0) continue;','            if (maximum <= 0 && actor.Gauge(r.Id) == 0) continue;').replace('var active = actor.Health > 0 && r.GenerationSeconds > 0','var active = maximum > 0 && actor.Health > 0 && r.GenerationSeconds > 0');p.write_text(s,encoding='utf-8')
p=P/'work/original-client-run/bridge_front.py';s=p.read_text(encoding='utf-8').replace('# E22: seconds a freed NpcSpawn index rests before reuse (implementation_choice; see r_spawn)\n\n# Codex proposal:', '# Codex proposal:');p.write_text(s,encoding='utf-8')
D=R/'work/engine_route/dotnet/dotnet.exe';env=os.environ.copy();env.update(DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(O/'dotnet-home'),TEMP=str(O/'tmp'),TMP=str(O/'tmp'),NUGET_PACKAGES=str(R/'work/engine_route/nuget'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_CLI_UI_LANGUAGE='en',MSBUILDDISABLENODEREUSE='1',MSBuildEnableWorkloadResolver='false');res=[]
def run(name,args):
 c=subprocess.run(list(map(str,args)),cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);out=c.stdout.decode('utf-8',errors='replace');(O/(name+'.local.log')).write_text(out,encoding='utf-8');res.append({'name':name,'exit':c.returncode,'tail':out.splitlines()[-5:]});print(name,c.returncode,flush=True)
 (O/'offline-results.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
 if c.returncode:print(out[-2200:]);raise SystemExit(c.returncode)
run('final-build',[D,'build',O/'checks/Checks.csproj','--configfile',O/'NuGet.Config','--artifacts-path',O/'out/final-clock','-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'])
run('final-front-build',[D,'build',P/'src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj','--configfile',O/'NuGet.Config','--artifacts-path',O/'out/final-clock','-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'])
run('final-combat',[D,O/'out/final-clock/bin/Checks/release/Checks.dll',P])
run('fifo-gauge',[sys.executable,'-B',O/'test_fifo_gauge.py'])
run('result-draft',[sys.executable,'-B',O/'test_effect_result_draft.py'])
run('numbers',[sys.executable,'-B',O/'collect-numbers.py'])
run('patch-audit',[sys.executable,'-B',O/'finish-audit.py'])
prev=json.loads((R/'work/lane-timing-audit/timing.json').read_text(encoding='utf-8'))
run('timing-reanalysis',[sys.executable,'-B',R/'work/lane-timing-audit/tools/timing_audit.py',R/'work/original-client-run/logs',O/'timing-reanalysis.local.json',*prev['summary']['runs']])
new=json.loads((O/'timing-reanalysis.local.json').read_text(encoding='utf-8'));same=prev['summary']==new['summary'];(O/'timing-comparison.json').write_text(json.dumps({'scope':'same 24 historical runs reanalysis; no new live measurement','identical_summary':same,'before':prev['summary'],'after':new['summary'],'new_recordings':0},ensure_ascii=False,indent=2),encoding='utf-8');print('historical summary identical',same,flush=True)
assert same,'Historical reanalysis changed; inspect before accepting'
