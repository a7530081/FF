"""Run the B3 offline checks, regeneration and original-client route recount from a prepared private clone."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
if not root.is_relative_to(here) or not (root/'.git').is_dir():raise ValueError('private checkout required')
out=root/'verify'; stack=json.loads((out/'stack.json').read_bytes())
env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out/'cli'),NUGET_PACKAGES=str(out/'nuget'),DOTNET_NOLOGO='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',REIMAGINED_DUTY_TMP=str(out/'duty'),REIMAGINED_QUESTS_TMP=str(root/'lane-events/quests'),PYTHONUTF8='1')
sdk=here.parents[3]/'work/engine_route/dotnet/dotnet.exe'
def run(tag,*argv):
 p=subprocess.run(list(map(str,argv)),cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 text=p.stdout.decode('utf8',errors='replace');(out/(tag+'.log')).write_text(text,encoding='utf8')
 if p.returncode:raise RuntimeError(text[-3500:])
 return text
suites={}
for name,expected in [('Duty',11),('Quests',55)]:
 project=root/f'tests/Reimagined.{name}.Checks'
 run(name+'-restore',sdk,'restore',project,'--configfile',out/'NuGet.Config','-p:NuGetAudit=false','--disable-build-servers')
 t=run(name,sdk,'run','--project',project,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false')
 if f'CHECKS {expected}/{expected}' not in t:raise ValueError(t[-450:])
 suites[name]=t.strip().splitlines()[-1]
project=root/'field-check'
prop='-p:DutySource='+str(root)
run('field-restore',sdk,'restore',project,'--configfile',out/'NuGet.Config',prop,'-p:NuGetAudit=false','--disable-build-servers')
field=json.loads(run('field',sdk,'run','--project',project,'--no-restore','--disable-build-servers',prop,'-p:UseSharedCompilation=false','--',root).splitlines()[-1])
assert (field['total'],field['finalInstance'])==(72,3446839)
run('regenerate',sys.executable,'-X','utf8','-B',root/'work/e25d/tools/build_playable_e25d.py',out/'arr-build')
def targets(path):
 data=json.loads(path.read_bytes())
 return {(q['questId'],s['seq']):s['dutyClearCfcId'] for q in data['quests'] for s in q['steps'] if 'dutyClearCfcId' in s}
assert targets(out/'arr-build/definitions.json')==targets(root/'data/original-client/quests/definitions-e25d.json')=={(66050,2):1,(66050,3):0}
for fname in ('test_duty_flow.py','test_event_flow.py'):
 result=run(fname,sys.executable,'-X','utf8','-B',root/'work/original-client-run'/fname)
 suites[fname]=result.strip().splitlines()[-1]
route=json.loads(run('route',sys.executable,'-X','utf8','-B',here.parent/'08-eobj/recount.py',root))['after']
(here/'route.json').write_text(json.dumps(route,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for name,obj in [('test-results',dict(stack=stack,suites=suites,generatedBindings=[[66050,2,1],[66050,3,0]])),('field-result',field)]:
 (here/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(suites,flush=True)
