"""Audit R10's conditions against native TC sheets and the existing field catalogue, then exercise formal career state."""
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
sys.path.insert(0,str(CODEX/'sb-base/tools'))
from routes import scan
from exdio import EXD
def read(p):return json.loads(p.read_bytes())
def digest(data):return hashlib.sha256(data).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def run(cwd,*args,env=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode('utf8','replace')[-2600:])
    return p.stdout.decode('utf8').strip()
def native(config):
    ref=ROOT.parent/'FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/world_views/flight_current_conditions.jsonl.gz'
    with gzip.open(ref,'rt',encoding='utf8') as f:hints=[json.loads(s) for s in f if s.strip()]
    assert len(hints)==len({(r['group_id'],r['slot']) for r in hints})==303 and all(r['runtime_verified_here'] is False for r in hints)
    expected={(r['group_id'],r['slot']):(r['territory_id'],r['current_id'],r['quest_id']) for r in hints}
    territories=dict(scan('TerritoryType',[29,32,5,17,9]))
    intended=dict(scan('TerritoryIntendedUse',[8,11]))
    groups=dict(scan('AetherCurrentCompFlgSet',list(range(16))))
    currents=dict(scan('AetherCurrent',[0]))
    names=dict(scan('PlaceName',[0]))
    tasks=dict(scan('Quest',[0]))
    allCurrentIds={c for values in groups.values() for c in values[1:] if c}
    objects=defaultdict(list)
    for obj,(current,) in scan('EObj',[9]):
        if current in allCurrentIds:objects[current].append(obj)
    objectIds={obj for v in objects.values() for obj in v}
    levels=defaultdict(list)
    for lid,(zone,kind,obj,x,y,z) in scan('Level',[9,5,6,0,1,2]):
        if obj in objectIds:levels[zone,obj].append((lid,kind,[x,y,z]))
    cfg={g['id']:g for g in config['groups']}
    hw=read(CODEX/'hw-base/flight.json')['territories']
    hwMap={(g['territory'],s['id']):s for g in hw for s in g['slots'] if s['id']}
    source=[];seals=[];nativeKeys={};count=Counter()
    for group,(zone,*slots) in groups.items():
        if not any(slots):continue
        for index,c in enumerate(slots):
            if c:nativeKeys[group,index]=(zone,c,currents[c][0])
        version,back,place,mount,use=territories[zone]
        if version not in (1,2,3,4,5): continue
        assert back==group and cfg[group]['territories']==[dict(id=zone,name=names[place][0],exVersion=version)]
        by={c['id']:c for c in cfg[group]['currents']}
        assert len(by)==len(cfg[group]['currents']) and set(by)=={c for c in slots if c}
        added=[];canonical=[]
        for index,c in enumerate(slots):
            if not c:continue
            q=currents[c][0];b=by[c]
            r=dict(slot=index,current=c,quest=q)
            if q:
                assert tasks[q][0]==b['questName'] and b['questId']==q
                obj=lid=0;r['questName']=tasks[q][0]
            else:
                assert len(objects[c])==1
                obj,=objects[c]
                assert len(levels[zone,obj])==1
                lid,kind,point=levels[zone,obj][0]
                assert kind==45 and (obj,lid)==(b['eObjId'],b['levelId'])
                assert len(b['position'])==3 and all(abs(v-w)<0.001 for v,w in zip(point,b['position']))
                r.update(eobj=obj,level=lid,levelType=kind,position=point)
            if version==1:
                old=hwMap[zone,c];assert old['questId']==q and old.get('eObjId',0)==obj and old.get('levelId',0)==lid
            canonical.append((c,q,obj,lid));added.append(r);count[version,'quest' if q else 'ground']+=1
        seal=digest('\n'.join(','.join(map(str,line)) for line in sorted(canonical)).encode())
        pillion,canReturn=intended[use]
        seals.append(dict(zone=zone,group=group,exVersion=version,sha256=seal,name=names[place][0],mount=mount,pillion=pillion,canReturn=canReturn,intendedUse=use))
        source.append(dict(zone=zone,name=names[place][0],placeName=place,group=group,exVersion=version,currents=added))
    assert nativeKeys==expected and len(source)==30 and sum(count.values())==302
    assert len(hwMap)==50
    exempt=[dict(group=g,slot=i,zone=z,current=c,quest=q) for (g,i),(z,c,q) in expected.items() if g not in {s['group'] for s in seals}]
    assert len(exempt)==1 and exempt[0]['group']==19
    save(HERE/'seals.json',seals)
    headers={s:digest((EXD/(s+'.exh')).read_bytes()) for s in ('TerritoryType','AetherCurrentCompFlgSet','AetherCurrent','Quest','Level','EObj','PlaceName','TerritoryIntendedUse')}
    save(HERE/'native.json',dict(r10=dict(file='world_views/'+ref.name,sha256=digest(ref.read_bytes()),rows=len(expected),builds=sorted({r['source_game_build'] for r in hints}),excluded=exempt),nativeHeaders=headers,zones=source))
    return source

def main():
    nativeData=native(read(ROOT/'config/travel/flight.json'))
    from guide import render
    msq={r['id'] for tag in ('hw','sb','shb','ew','dt') for r in read(CODEX/(tag+'-base')/'routes/main.json')}
    render(HERE,nativeData,msq)
    base=run(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'rev-parse','origin/main')
    spec=[('CurrentFlight.cs','src/Reimagined.Runs/CurrentFlight.cs'),('seals.json','data/original-client/proposals/flight-currents/seals.json')]
    import difflib
    target='src/Reimagined.Runs/ClientTravel.cs'
    raw=run(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'show',base+':'+target)
    old=raw.splitlines(keepends=True)
    new=raw.replace('public sealed class TravelCatalog\n','public sealed partial class TravelCatalog\n').splitlines(keepends=True)
    assert old!=new
    patch=[s.rstrip('\n') for s in difflib.unified_diff(old,new,'a/'+target,'b/'+target)]
    patch.insert(0,f'diff --git a/{target} b/{target}')
    for file,target in spec:
        lines=(HERE/file).read_text(encoding='utf8').splitlines()
        patch.extend([f'diff --git a/{target} b/{target}','new file mode 100644','--- /dev/null','+++ b/'+target,f'@@ -0,0 +1,{len(lines)} @@',*['+'+s for s in lines]])
    pp=HERE/'flight-currents.patch';pp.write_bytes(('\n'.join(patch)+'\n').encode())
    with TemporaryDirectory(dir=HERE) as tmp:
        tree=Path(tmp)/'private'
        run(ROOT,'git','-c','safe.directory='+ROOT.as_posix(),'clone','--quiet','--shared','--no-checkout',ROOT,tree)
        run(tree,'git','sparse-checkout','set','--no-cone','/src/','/config/travel/flight.json','/data/original-client/travel/')
        run(tree,'git','checkout','--quiet','--detach',base)
        for flags in (['--check','--index'],['--index']):run(tree,'git','apply',*flags,pp)
        shutil.copyfile(HERE/'native.json',tree/'native.json')
        test=tree/'probe';test.mkdir();shutil.copyfile(HERE/'Check.cs',test/'Program.cs')
        proj=test/'Test.csproj';proj.write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>')
        cfg=test/'offline.config';cfg.write_text('<configuration><packageSources><clear/></packageSources></configuration>')
        sdk=ROOT/'work/engine_route/dotnet/dotnet.exe';env=dict(os.environ,DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=tmp,NUGET_PACKAGES=str(test/'packages'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',MSBUILDDISABLENODEREUSE='1')
        run(tree,sdk,'restore',proj,'--configfile',cfg,'--disable-build-servers','-p:NuGetAudit=false',env=env)
        run(tree,sdk,'run','--project',proj,'--no-restore','--disable-build-servers','-p:UseSharedCompilation=false','--',tree,env=env)
        save(HERE/'verified.json',dict(base=base,areas=len(nativeData),replay=read(tree/'result.json')))
if __name__=='__main__':main()
