from pathlib import Path
import os,sys,subprocess,json,time,re,shutil,hashlib
O=Path(__file__).resolve().parent;R=O.parents[2];W=O/'wt'; PY=R/'work/original-client-study/venv/Scripts/python.exe';DOT=R/'work/engine_route/dotnet/dotnet.exe'
FIX=['work/e25c/out/playable-before-e25c.json','work/e24/quest-tools/out/playable.installed-before-e24.json','work/e25d/out/playable-before-e25d.json','work/quest-data/cache/records.json']
for f in FIX:
 if (R/f).is_file(): (W/f).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/f,W/f)
(O/'NuGet.Config').write_text('<configuration><packageSources><clear/></packageSources></configuration>',encoding='utf-8')
label=sys.argv[1];out=O/'out'/label;out.mkdir(parents=True,exist_ok=False);tmp=O/'tmp'/label;tmp.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1',PYTHONPYCACHEPREFIX=str(tmp/'pycache'),TEMP=str(tmp),TMP=str(tmp),DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(O/'dotnet-home'),NUGET_PACKAGES=str(R/'work/engine_route/nuget'),DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',MSBUILDDISABLENODEREUSE='1',MSBuildEnableWorkloadResolver='false',DOTNET_CLI_UI_LANGUAGE='en')
results=[]
def save(): (O/(label+'-results.json')).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
def run(name,cmd,cwd=W,timeout=240):
 start=time.monotonic()
 try:
  p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);raw=p.stdout;rc=p.returncode
 except subprocess.TimeoutExpired as e:
  # standard subprocess timeout would terminate a test, forbidden: pre-screen avoid heavy suites; this should not be reached
  raw=e.stdout or b'';rc='TIMEOUT'
 txt=raw.decode('utf-8',errors='replace');(O/(label+'-'+name+'.local.log')).write_text(txt,encoding='utf-8')
 lines=[x for x in txt.splitlines() if re.search(r'(CHECKS |checks: |passed|failed|/\d+|FAIL|Error|Exception|SUMMARY|golden:|scenarios|OK$|Ran \d+)',x,re.I)]
 r=dict(name=name,exit=rc,seconds=round(time.monotonic()-start,2),summary=lines[-12:]);results.append(r);save();print(name,rc,' | '.join(lines[-2:]),flush=True);return rc

def skip(name,reason):results.append(dict(name=name,skipped=reason));save();print(name,'SKIP',reason,flush=True)
# No listeners, process/game/memory or any state/cache dependency. These are not failed tests.
skipped={'test_bridge.py':'啟動規則主機／監聽','test_charamake.py':'啟動規則主機／監聽','test_lobby_b.py':'大廳監聽','test_store_host.py':'HTTP監聽','test_e3.py':'含程序記憶體／Win32測試，避免觸及實機','test_zone_c.py':'含間接啟動ZoneServer監聽；基準誤納一次，後續排除'}
for missing,reason in [('test_store_host','HTTP監聽'),('test_store_overlay','啟動HTTP與桌面Edge視窗，並寫主線profile')]:
 if not (W/'work/original-client-run'/(missing+'.py')).exists():skip(missing,reason+'；本機未追蹤、副本無檔，已唯讀核對來源')
for p in sorted((W/'work/original-client-run').glob('test_*.py')):
 if p.name in skipped:skip(p.stem,skipped[p.name]);continue
 run(p.stem,[PY,'-B',p],cwd=p.parent)
skip('check_duty_data.py','需要state/test-work/story-schemas；基準確認缺檔，後續不跑')
for p in ['check_travel_data.py']:
 src=W/('tools/original-client/travel/'+p if p.startswith('check_travel') else 'tools/'+p);run(p,[PY,'-B',src])
if (W/'tools/claude/check_capabilities.py').exists():run('capabilities',[PY,'-B',W/'tools/claude/check_capabilities.py'])
# Readonly checks with synthetic saves only. State-dependent whole suites have no supported subtest selector.
for suite in ['Combat','Runs','Geometry','Server']:
 skip(suite,{'Combat':'TerritoryChecks.cs:86 讀state碰撞','Runs':'PersistenceChecks.cs:278 讀真實存檔；套件無選擇器','Geometry':'讀state碰撞與gate-input','Server':'HTTP/WebSocket監聽且讀state'}[suite])
skip('OriginalFront-self-test','依使用者較嚴格規則，不跑監聽主機')
for suite in ['Domain','JobEngine','JobQuests','Items','Quests','Travel','Duty','Store']:
 project=W/f'tests/Reimagined.{suite}.Checks/Reimagined.{suite}.Checks.csproj'
 if not project.exists():skip(suite,'無專案');continue
 art=out/suite
 rc=run('build-'+suite,[DOT,'build',project,'--configfile',O/'NuGet.Config','--artifacts-path',art,'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'])
 if rc:continue
 env['REIMAGINED_'+suite.upper()+'_TMP']=str(tmp/({'Items':'lane-items','Quests':'lane-events','Travel':'lane-travel','Duty':'duty','Store':'lane-store-impl'}.get(suite,suite))/'scratch')
 if suite=='Store':env['REIMAGINED_STORE_DATA']=str(W/'data/original-client/store/catalogue.json')
 (W/'evidence/jobs').mkdir(parents=True,exist_ok=True)
 args=[W] if suite in ['JobEngine','JobQuests','Store'] else [out/'domain.json'] if suite=='Domain' else []
 run(suite,[DOT,art/f'bin/Reimagined.{suite}.Checks/release/Reimagined.{suite}.Checks.dll',*args],timeout=600)
# build the integration graph without running it
run('build-OriginalFront',[DOT,'build',W/'src/Reimagined.OriginalFront/Reimagined.OriginalFront.csproj','--configfile',O/'NuGet.Config','--artifacts-path',out/'Front','-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'])
art=out/'JobSim'
if run('build-JobSim',[DOT,'build',W/'tests/Reimagined.JobSim/Reimagined.JobSim.csproj','--configfile',O/'NuGet.Config','--artifacts-path',art,'-c','Release','-m:1','--disable-build-servers','-p:UseSharedCompilation=false'])==0:
 for mode in ['golden','rotation','roles','starters']:
  args=[out/'golden.txt'] if mode=='golden' else []
  run('JobSim-'+mode,[DOT,art/'bin/Reimagined.JobSim/release/Reimagined.JobSim.dll',mode,W,*args])
hashes={}
for name,path in [('golden',out/'golden.txt'),('rotation',W/'evidence/jobs/rotation-golden-thm-blm.txt'),('roles',W/'evidence/jobs/rotation-golden-roles.txt'),('starters',W/'evidence/jobs/rotation-golden-starters.txt')]:
 if path.is_file():
  raw=path.read_bytes();hashes[name]={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
  if name!='golden':(out/(name+'-golden.txt')).write_bytes(raw)
(O/(label+'-golden-hashes.json')).write_text(json.dumps(hashes,indent=2),encoding='utf-8')
print('DONE',label,flush=True)

