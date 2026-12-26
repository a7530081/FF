"""Reverse-check every native TerritoryType, and compare the production FlightSync path in a private checkout."""
from pathlib import Path
from tempfile import TemporaryDirectory
import difflib
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1];ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/'sb-base/tools'))
from routes import scan
from exdio import EXD
def read(p):return json.loads(p.read_bytes())
def save(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(cwd,*args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-2250:])
    return p.stdout.decode('utf8').strip()
def main():
    ref=ROOT.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/world_views/flight_current_conditions.jsonl.gz'
    with gzip.open(ref,'rt',encoding='utf8') as fp:rr=[v for s in fp if (v:=json.loads(s))['group_id']==19]
    assert len(rr)==1 and (rr[0]['territory_id'],rr[0]['slot'],rr[0]['current_id'],rr[0]['quest_id'])==(156,0,2818308,70058)
    tt=dict(scan('TerritoryType',[32,29,17,9,5]))
    allsets=dict(scan('AetherCurrentCompFlgSet',list(range(16))))
    assert allsets[19]==[156,2818308]+[0]*14
    assert dict(scan('AetherCurrent',[0]))[2818308]==[70058]
    assert dict(scan('MountFlyingCondition',[0]))[2]==[66060]
    pn=dict(scan('PlaceName',[0]));quest=dict(scan('Quest',[0,1]));assert quest[66060][0]==quest[70058][0] and quest[66060][1]!=quest[70058][1]
    zones=[dict(id=k,group=v[0],exVersion=v[1],mount=v[2],use=v[3],place=v[4],name=pn[v[4]][0]) for k,v in sorted(tt.items()) if v[0]==19]
    ids=[r['id'] for r in zones]
    assert len(ids)==17 and all(r['exVersion']==0 and r['mount'] is True and r['use']==1 for r in zones)
    source=read(ROOT/'data/original-client/travel/flight-e17.json');cfg=read(ROOT/'config/travel/flight.json')
    group=next(g for g in cfg['groups'] if g['id']==19)
    assert sorted(s['id'] for s in group['territories'])==ids
    assert len(group['currents'])==1 and group['currents'][0]['questId']==70058
    front=source['sets']['19']
    assert front['owner']==156 and sorted(front['territories'])==ids and front['currents']==[2818308]
    main=call(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'rev-parse','origin/main')
    output=[]
    for path,old,new in [
        ('src/Reimagined.Runs/ClientTravel.cs','public sealed class FlightData\n{','public sealed class FlightData\n{\n    public bool NativeArrCurrent { get; init; }'),
        ('src/Reimagined.Runs/RunService.Travel.cs','zones.Count > 0 ? FlightUnlock.FlyQuests(cat) : []','zones.Count > 0 ? ArrCurrentFlight.ReportMountQuests(cat, career.ClientQuests) : []')]:
        txt=call(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'show',main+':'+path)+'\n'
        assert txt.count(old)==1
        output.append(f'diff --git a/{path} b/{path}')
        output.extend(l.rstrip('\n') for l in difflib.unified_diff(txt.splitlines(keepends=True),txt.replace(old,new).splitlines(keepends=True),'a/'+path,'b/'+path))
    path='src/Reimagined.Runs/ArrCurrentFlight.cs'
    lines=(HERE/'ArrFlight.cs').read_text(encoding='utf8').splitlines()
    output.extend([f'diff --git a/{path} b/{path}','new file mode 100644','--- /dev/null','+++ b/'+path,f'@@ -0,0 +1,{len(lines)} @@',*['+'+line for line in lines]])
    pp=HERE/'arr-flight.patch';pp.write_bytes(('\n'.join(output)+'\n').encode())
    with TemporaryDirectory(dir=HERE) as tmp:
        tree=Path(tmp)/'private'
        call(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'clone','--quiet','--shared','--no-checkout',ROOT,tree)
        call(tree,'git','sparse-checkout','set','--no-cone','/src/','/data/jobs/','/data/original-client/travel/','/data/original-client/items/','/data/original-client/charamake-tc.json')
        call(tree,'git','checkout','--quiet','--detach',main)
        for flag in (['--check','--index'],['--index']):call(tree,'git','apply',*flag,pp)
        save(tree/'areas.json',ids)
        test=tree/'probe';test.mkdir();shutil.copyfile(HERE/'Check.cs',test/'Program.cs')
        proj=test/'Test.csproj';proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=test/'offline.config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe';env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=tmp,NUGET_PACKAGES=str(test/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1')
        call(tree,sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false',env=env)
        call(tree,sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',tree,env=env)
        save(HERE/'verified.json',dict(base=main,sourceRows=dict(r10=rr,territoriesScanned=len(tt),groupRow=allsets[19],currentQuest=70058,mountCondition2Quest=66060,quests={q:quest[q] for q in (70058,66060)}),nativeHeaderSHA256={k:sha(EXD/(k+'.exh')) for k in ['AetherCurrentCompFlgSet','AetherCurrent','TerritoryType','Quest','MountFlyingCondition','PlaceName']},r10SHA256=sha(ref),zones=zones,projectMilestones=source['milestones'],replay=read(tree/'result.json')))
if __name__=='__main__':main()
